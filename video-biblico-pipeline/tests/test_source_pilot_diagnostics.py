import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

import pytest

from vbp import cli, source_pilot_diagnostics as diagnostics
from vbp import source_pilot_run as runner
from vbp.config import Config
from vbp.state import State
from vbp.source_pilot import WIKI, CROSSREF
from test_source_pilot_dispatch import AS_OF, NOW, simulator
from test_source_pilot_preflight import encoded, reviewed
from test_source_pilot_run import execute, responses_for


def test_doctor_missing_state_does_not_create_any_files(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "getproxies", lambda: {})
    path = tmp_path / "workspace" / "estado.sqlite3"
    report = diagnostics.diagnose(AS_OF, db_path=path, now=NOW)
    assert report["status"] == "BLOCKED"
    assert report["next_action"] == "LOCATE_EXISTING_CANONICAL_BIBLR_STATE"
    assert report["ledger"]["status"] == "STATE_NOT_FOUND"
    assert report["network_requests"] == 0 and not report["live_authorized"]
    assert not path.parent.exists()
    assert str(path) not in json.dumps(report)


def test_doctor_proxy_is_sanitized_and_absence_does_not_verify_egress(tmp_path, monkeypatch):
    state = State(tmp_path / "estado.sqlite3")
    monkeypatch.setattr(runner, "getproxies", lambda: {"https": "https://private.example/proxy"})
    result = diagnostics.diagnose(AS_OF, db_path=state.db_path, now=NOW)
    assert result["status"] == "BLOCKED" and result["egress"] == "PROXY_CONFIGURED_BLOCKED"
    assert result["ledger"]["status"] == "LEDGER_UNUSED"
    assert "private.example" not in json.dumps(result)
    monkeypatch.setattr(runner, "getproxies", lambda: {"no": "localhost"})
    result = diagnostics.diagnose(AS_OF, db_path=state.db_path, now=NOW)
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["egress"] == "NO_PROXY_DETECTED_EGRESS_UNVERIFIED"
    assert not result["external_approval_verified"]
    with state.conn() as conn:
        assert conn.execute("SELECT count(*) FROM sqlite_master WHERE name='source_pilot_round'").fetchone()[0] == 0


def test_doctor_valid_review_is_still_not_authorization(tmp_path, monkeypatch):
    state = State(tmp_path / "estado.sqlite3")
    monkeypatch.setattr(runner, "getproxies", lambda: {})
    data, digest = encoded(reviewed())
    path = tmp_path / "review.json"
    path.write_bytes(data)
    result = diagnostics.diagnose(AS_OF, db_path=state.db_path, now=NOW,
                                  review_path=path, review_sha256=digest)
    assert result["status"] == "LOCAL_CHECKS_PASS"
    assert result["review"] == "REVIEW_CONTRACT_PASS"
    assert not result["live_authorized"] and not result["source_grants_issued"]
    result = diagnostics.diagnose(AS_OF, db_path=state.db_path, now=NOW,
                                  review_path=path, review_sha256="b" * 64)
    assert result["review"] == "INVALID_OR_EXPIRED_REVIEW"


def test_doctor_unrelated_db_and_artifact_dir_do_not_enable_round(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "getproxies", lambda: {})
    path = tmp_path / "estado.sqlite3"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE unrelated (x)")
    result = diagnostics.diagnose(AS_OF, db_path=path, now=NOW)
    assert result["ledger"]["status"] == "STATE_UNREADABLE_OR_INVALID"
    directory = tmp_path / runner.ARTIFACT_DIRECTORY
    directory.mkdir()
    assert diagnostics.diagnose(AS_OF, db_path=path, now=NOW)["next_action"] == (
        "PRESERVE_LEDGER_AND_VERIFY_EXISTING_RECEIPT")


def simulated_round(tmp_path, monkeypatch, *, one_each=False, failure=False):
    state = State(tmp_path / "estado.sqlite3")
    plan, responses = responses_for(tmp_path)
    if failure:
        responses = responses[:1] + [(429, b"{}", None)]
    elif one_each:
        responses = responses[:2]
    fetcher, calls = simulator(monkeypatch, state, responses)
    review = reviewed()
    if one_each:
        for source in review["sources"]:
            source["attempts"] = 1
    report = execute(state, fetcher, review=review)
    return state, plan, report, tmp_path / runner.ARTIFACT_DIRECTORY, calls


@pytest.mark.parametrize("one_each", [False, True])
def test_verify_complete_receipt_against_ledger_and_capture(tmp_path, monkeypatch, one_each):
    state, _, report, _, calls = simulated_round(tmp_path, monkeypatch, one_each=one_each)
    result = diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert result["status"] == "RECEIPT_PASS"
    assert result["verified_successful_captures"] == len(calls) == (2 if one_each else 4)
    assert verified_wiki(result) and all(not row["raw_payload_reverified"]
        for row in result["captures"] if row["source_id"] == CROSSREF)
    assert result["ledger_chronology_verified"] is True
    assert not result["live_transport_attested"] and not result["ranking_authorized"]
    assert result["network_requests"] == 0
    doctor = diagnostics.diagnose(AS_OF, db_path=state.db_path, now=NOW)
    assert doctor["ledger"]["status"] == "ROUND_ALREADY_USED"
    assert doctor["next_action"] == "PRESERVE_LEDGER_AND_VERIFY_EXISTING_RECEIPT"


def verified_wiki(result):
    return all(row["raw_payload_reverified"] for row in result["captures"] if row["source_id"] == WIKI)


def test_partial_round_receipt_preserves_failure_and_does_not_retry(tmp_path, monkeypatch):
    state, _, report, _, calls = simulated_round(tmp_path, monkeypatch, failure=True)
    result = diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert result["status"] == "RECEIPT_PARTIAL"
    assert result["verified_successful_captures"] == 1 and result["reserved_attempts"] == 2
    assert result["ledger_chronology_verified"] is True
    assert len(calls) == 2 and result["network_requests"] == 0


@pytest.mark.parametrize("mutation", ["payload", "normalized_wiki", "bibliography",
                                      "receipt", "request", "raw_crossref", "missing_capture", "valid_bibliography_change"])
def test_receipt_tampering_or_missing_evidence_fails_closed(tmp_path, monkeypatch, mutation):
    state, plan, _, directory, calls = simulated_round(tmp_path, monkeypatch)
    wiki = plan.requests[0].id
    crossref = plan.requests[1].id
    if mutation == "payload":
        path = directory / f"{wiki}.payload.json"
        path.write_bytes(path.read_bytes() + b" ")
    elif mutation == "raw_crossref":
        (directory / f"{crossref}.payload.json").write_text("{}")
    elif mutation == "missing_capture":
        (directory / f"{wiki}.evidence.json").unlink()
    else:
        if mutation in {"receipt", "request"}:
            path = directory / "round-report.json"
            doc = json.loads(path.read_text())
            if mutation == "receipt":
                doc["reserved_attempts_returned"] = 3
            else:
                doc["results"][0]["request_sha256"] = "b" * 64
        elif mutation == "normalized_wiki":
            path = directory / f"{wiki}.evidence.json"
            doc = json.loads(path.read_text())
            doc["converted"]["observations"][0]["value"] += 1
        else:
            path = directory / f"{crossref}.evidence.json"
            doc = json.loads(path.read_text())
            doc["converted"][0]["doi"] = ("10.1234/different" if mutation == "valid_bibliography_change" else "invalid")
        path.write_text(json.dumps(doc))
    with pytest.raises((ValueError, OSError)):
        diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert len(calls) == 4


@pytest.mark.parametrize("table,field,row_id,value,error", [
    ("source_pilot_round", "started_at", 1, (NOW + timedelta(seconds=1)).isoformat(), "chronology"),
    ("source_pilot_round", "started_at", 1, NOW.replace(tzinfo=None).isoformat(), "UTC-aware"),
    ("source_pilot_attempts", "reserved_at", 3, (NOW + timedelta(seconds=14)).isoformat(), "spacing"),
    ("source_pilot_attempts", "reserved_at", 4, (NOW + timedelta(seconds=13)).isoformat(), "chronology"),
    ("source_pilot_attempts", "min_spacing_seconds", 1, 14, "grant bounds"),
    ("source_pilot_attempts", "min_spacing_seconds", 2, 61, "grant bounds"),
    ("source_pilot_attempts", "min_spacing_seconds", 3, 16, "grant bounds"),
    ("source_pilot_attempts", "source_attempt_limit", 1, 1, "grant bounds"),
    ("source_pilot_outcomes", "finished_at", 1, (NOW - timedelta(seconds=1)).isoformat(), "chronology"),
])
def test_receipt_rejects_invalid_recorded_chronology_or_bounds(tmp_path, monkeypatch,
                                                              table, field, row_id, value, error):
    state, _, _, _, calls = simulated_round(tmp_path, monkeypatch)
    # Deliberately corrupt an isolated test fixture, never a real State.
    trigger = {"source_pilot_round": "source_pilot_round_no_update",
               "source_pilot_attempts": "source_pilot_attempts_no_update",
               "source_pilot_outcomes": "source_pilot_outcomes_no_update"}[table]
    pk = {"source_pilot_round": "singleton", "source_pilot_attempts": "id",
          "source_pilot_outcomes": "attempt_id"}[table]
    with state.conn() as conn:
        conn.execute(f"DROP TRIGGER {trigger}")
        conn.execute(f"UPDATE {table} SET {field}=? WHERE {pk}=?", (value, row_id))
    with pytest.raises(ValueError, match=error):
        diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert len(calls) == 4


@pytest.mark.parametrize("capture_time", [
    (NOW - timedelta(seconds=1)).isoformat(),
    (NOW + timedelta(seconds=1)).isoformat(),
    NOW.replace(tzinfo=None).isoformat(),
])
def test_receipt_rejects_capture_outside_attempt_even_with_matching_digest(tmp_path, monkeypatch, capture_time):
    state, plan, report, directory, calls = simulated_round(tmp_path, monkeypatch)
    request = plan.requests[1]  # Crossref capture with no retained raw envelope
    evidence_path = directory / f"{request.id}.evidence.json"
    evidence = json.loads(evidence_path.read_text())
    evidence["metadata"]["captured_at"] = capture_time
    content = json.dumps(evidence).encode()
    evidence_path.write_bytes(content)
    report["results"][1]["capture_sha256"] = hashlib.sha256(content).hexdigest()
    (directory / "round-report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="capture time|UTC-aware"):
        diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert len(calls) == 4


@pytest.mark.parametrize("field,value", [("actual_audience_market", "BR"), ("ranking_authorized", True)])
def test_receipt_cannot_assert_market_or_ranking(tmp_path, monkeypatch, field, value):
    state, _, report, directory, calls = simulated_round(tmp_path, monkeypatch)
    report[field] = value
    (directory / "round-report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="round report"):
        diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert len(calls) == 4


def test_receipt_requires_consistent_stop_sequence(tmp_path, monkeypatch):
    state, _, report, directory, calls = simulated_round(tmp_path, monkeypatch, failure=True)
    report["results"][2]["status"] = "BLOCKED_REVIEW_OR_QUOTA"
    (directory / "round-report.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="stop sequence"):
        diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert len(calls) == 2


def test_cli_doctor_is_read_only_and_never_calls_state(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "getproxies", lambda: {})
    cfg = Config({"geral": {"workspace": str(tmp_path)}})
    monkeypatch.setattr(cli, "load_config", lambda _: cfg)
    def forbidden(*args, **kwargs):
        pytest.fail("diagnostic must not create State or run transport")
    monkeypatch.setattr(cli, "_state", forbidden)
    monkeypatch.setattr(runner, "run_operator_round", forbidden)
    assert cli.main(["sources", "pilot-doctor", "--as-of", AS_OF.isoformat()]) == 3
    assert json.loads(capsys.readouterr().out)["ledger"]["status"] == "STATE_NOT_FOUND"
    with pytest.raises(SystemExit):
        cli.main(["sources", "pilot-doctor", "--as-of", AS_OF.isoformat(), "--confirm-network"])
    assert not (tmp_path / "estado.sqlite3").exists()


def test_verified_pilot_projection_feeds_two_way_brief_without_new_dispatch(tmp_path, monkeypatch):
    from vbp import country_opportunities, source_pilot
    from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry, SourceRegistry
    from vbp.registry_reporting import RegistryManifest
    from test_country_opportunities import article, write_fixture

    state, plan, _, _, calls = simulated_round(tmp_path, monkeypatch)
    original_calls = list(calls)
    summary = diagnostics.verify_receipt(AS_OF, db_path=state.db_path)
    assert all("evidence" not in row for row in summary["captures"])
    wiki = plan.requests[0]
    manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
        CanonicalTopic("synthetic-review", "Test identity", (
            Alias("pt-BR", wiki.term), Alias("pt-BR", "Synthetic owner alias"),
        ), "synthetic test"),
    ]), "a" * 64)
    write_fixture(tmp_path, "BR", [article(wiki.term.replace(" ", "_"), "pt.wikipedia", 1, 2000)])
    report = country_opportunities.replay_briefs(
        AS_OF, ["BR"], tmp_path, captured_at=NOW, manifest=manifest,
        topic="Synthetic owner alias", pilot_db=state.db_path, pilot_as_of=AS_OF)
    evidence = report["owner_proposal"]["research_evidence"]
    assert evidence == report["discovery"]["cards"][0]["research_evidence"]
    assert evidence["bibliographic_candidate_count"] > 0
    assert evidence["bibliography"][0]["verification"] == "NORMALIZED_RECEIPT_VERIFIED_RAW_NOT_RETAINED"
    temporal = evidence["temporal_series"][0]
    assert temporal["period_count"] == source_pilot.WINDOW_DAYS
    assert temporal["comparability"] == "STRUCTURALLY_COMPARABLE"
    assert temporal["verification"] == "RAW_RECEIPT_REVERIFIED"
    assert temporal["country"] == "ZZ"
    assert evidence["demand"] == "UNKNOWN"
    assert report["owner_proposal"]["assessment"]["opportunity_score"] is None
    assert not report["ranking_authorized"]
    assert report["network_requests"] == 0
    assert calls == original_calls
    review = country_opportunities.pilot_briefs(
        AS_OF, db_path=state.db_path, manifest=manifest, topic="Synthetic owner alias")
    assert review["receipt_status"] == "RECEIPT_PASS"
    assert review["geographic_discovery"] == "NOT_RUN"
    assert review["verified_successful_captures"] == 4
    assert review["owner_proposal"]["linked_pilot_subject_ids"] == ["pilot:" + wiki.topic_id]
    assert review["pilot_subjects"][0]["pilot_evidence"][0]["observations"] == 14
    assert review["pilot_subjects"][0]["pilot_evidence"][1]["bibliographic_records"] > 0
    assert not review["ranking_authorized"]
    assert calls == original_calls


def test_verified_receipt_and_synthetic_rss_share_market_cards_without_new_dispatch(tmp_path, monkeypatch):
    from vbp import market_opportunities, source_ingestion
    from vbp.intelligence_registry import Alias, CanonicalTopic, CanonicalTopicRegistry, SourceRegistry
    from vbp.registry_reporting import RegistryManifest

    state, plan, _, _, calls = simulated_round(tmp_path, monkeypatch)
    original_calls = list(calls)
    manifest = RegistryManifest(SourceRegistry([]), CanonicalTopicRegistry([
        CanonicalTopic("synthetic-review", "Test identity", (
            Alias("pt-BR", plan.requests[0].term), Alias("pt-BR", "Synthetic owner alias"),
        ), "synthetic test"),
    ]), "a" * 64)
    requested = []

    def synthetic_rss(country):
        requested.append(country)
        assert country == "BR"
        return b"<rss><channel><item><title>Synthetic owner alias</title></item></channel></rss>"

    result = source_ingestion.collect(state, sources=["trends.rss"], geos=["BR"],
                                      network_authorized=True, trend_fetcher=synthetic_rss, now=NOW)
    assert result["status"] == "ok"
    assert requested == ["BR"]
    before = state.db_path.read_bytes()

    def unexpected(*args, **kwargs):
        raise AssertionError("report must not use the network or collect")

    monkeypatch.setattr("socket.create_connection", unexpected)
    monkeypatch.setattr(source_ingestion, "collect", unexpected)
    report = market_opportunities.review(
        AS_OF, ["BR"], db_path=state.db_path, manifest=manifest,
        topic="Synthetic owner alias", pilot_as_of=AS_OF)
    owner = report["owner_proposal"]
    evidence = owner["research_evidence"]
    assert evidence == report["discovery"]["cards"][0]["research_evidence"]
    assert owner["trend_evidence"] == report["discovery"]["cards"][0]["trend_evidence"]
    assert owner["temporal_presence"][0]["listing_day_count"] == 1
    assert evidence["bibliographic_candidate_count"] > 0
    assert evidence["bibliography"][0]["verification"] == "NORMALIZED_RECEIPT_VERIFIED_RAW_NOT_RETAINED"
    assert evidence["temporal_series"][0]["country"] == "ZZ"
    assert evidence["temporal_series"][0]["verification"] == "RAW_RECEIPT_REVERIFIED"
    assert evidence["temporal_series"][0]["period_count"] == 14
    assert report["research_evidence_summary"]["pilot_receipt_status"] == "RECEIPT_PASS"
    assert report["research_evidence_summary"]["pilot_captures"] == 4
    assert report["market_demand"] == evidence["demand"] == "UNKNOWN"
    assert report["network_requests"] == 0 and not report["ranking_authorized"]
    assert owner["assessment"]["opportunity_score"] is None
    assert calls == original_calls and requested == ["BR"]
    assert state.db_path.read_bytes() == before
