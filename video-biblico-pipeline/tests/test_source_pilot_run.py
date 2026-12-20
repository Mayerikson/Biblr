import hashlib
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from vbp import cli, source_pilot_run as runner
from vbp.source_pilot import CROSSREF, WIKI, build_plan
from vbp.source_pilot_quota import PilotQuota, QuotaDenied
from vbp.state import State
from test_crossref_pilot import WORK, payload
from test_source_pilot import write_fixtures
from test_source_pilot_dispatch import AS_OF, NOW, simulator
from test_source_pilot_preflight import encoded, reviewed


class Clock:
    def __init__(self):
        self.now = NOW
        self.waits = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += timedelta(seconds=seconds)


def responses_for(tmp_path):
    write_fixtures(tmp_path)
    plan = build_plan(AS_OF, second_source=CROSSREF)
    return plan, [(200, (tmp_path / (r.id + ".json")).read_bytes()
                   if r.source_id == WIKI else payload([WORK]), None) for r in plan.requests]


def execute(state, fetcher, *, review=None, clock=None, confirm=True):
    data, digest = encoded(review if review is not None else reviewed())
    clock = clock or Clock()
    return runner._run_reviewed_round(
        state, as_of=AS_OF, review_bytes=data, trusted_review_sha256=digest,
        confirm_network=confirm, fetcher=fetcher, clock=clock, sleep=clock.sleep)


def test_round_captures_actual_normalized_source_values_and_cadence(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    plan, responses = responses_for(tmp_path)
    fetcher, calls = simulator(monkeypatch, state, responses)
    clock = Clock()
    report = execute(state, fetcher, clock=clock)
    assert calls == [r.url for r in plan.requests]
    assert clock.waits == [15.0]
    assert report["reserved_attempts_returned"] == 4 and report["status"] == "PASS"
    assert not report["ranking_authorized"] and report["actual_audience_market"] is None
    directory = tmp_path / runner.ARTIFACT_DIRECTORY
    for request in plan.requests:
        artifact = json.loads((directory / f"{request.id}.evidence.json").read_text())
        if request.source_id == WIKI:
            raw = (directory / f"{request.id}.payload.json").read_bytes()
            assert artifact["metadata"]["payload_sha256"] == hashlib.sha256(raw).hexdigest()
            assert artifact["converted"]["observations"][0]["country"] == "ZZ"
        else:
            assert not (directory / f"{request.id}.payload.json").exists()
            assert artifact["converted"][0]["doi"] == WORK["DOI"]
    assert json.loads((directory / "round-report.json").read_text()) == report
    # Deleting the output directory must not make the ledger restartable.
    import shutil
    shutil.rmtree(directory)
    with pytest.raises(QuotaDenied, match="already"):
        execute(State(state.db_path), fetcher)
    assert len(calls) == 4


@pytest.mark.parametrize("status,expected", [(402, "billing"), (403, "forbidden"),
    (429, "rate_limited"), (302, "unknown"), (200, "invalid")])
def test_any_failed_attempt_stops_entire_round(tmp_path, monkeypatch, status, expected):
    state = State(tmp_path / "isolated.sqlite3")
    fetcher, calls = simulator(monkeypatch, state, [
        (status, b"{}", "https://example.com" if status == 302 else None)])
    report = execute(state, fetcher)
    assert len(calls) == 1 and report["status"] == "PARTIAL_OR_BLOCKED"
    assert report["results"][0]["outcome"] == expected
    assert all(r["status"] == "SKIPPED_ROUND_STOPPED" for r in report["results"][1:])
    directory = tmp_path / runner.ARTIFACT_DIRECTORY
    assert [p.name for p in directory.iterdir()] == ["round-report.json"]
    plan = build_plan(AS_OF, second_source=CROSSREF)
    quota = PilotQuota(state, {source: tuple(r.request_sha256 for r in plan.requests
                                           if r.source_id == source)
                               for source in (WIKI, CROSSREF)})
    from vbp.source_pilot_preflight import check_review
    data, digest = encoded(reviewed())
    grants = check_review(data, expected_sha256=digest, as_of=AS_OF, now=NOW)
    with pytest.raises(QuotaDenied, match="stopped"):
        quota.reserve(CROSSREF, plan.requests[1].request_sha256, grants[1], now=NOW)


def test_round_honors_lower_grant_and_never_selects_country_top(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    plan, responses = responses_for(tmp_path)
    fetcher, calls = simulator(monkeypatch, state, responses[:2])
    review = reviewed()
    for source in review["sources"]:
        source["attempts"] = 1
    report = execute(state, fetcher, review=review)
    assert calls == [r.url for r in plan.requests[:2]]
    assert report["max_allowed_attempts"] == 2
    assert report["status"] == "PASS"
    assert all(row["status"] == "SKIPPED_REVIEW_LIMIT" for row in report["results"][2:])


def test_round_denies_without_explicit_confirmation_or_review(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    fetcher, calls = simulator(monkeypatch, state, [])
    with pytest.raises(QuotaDenied, match="confirmation"):
        execute(state, fetcher, confirm=False)
    review = reviewed()
    review["approved"] = False
    with pytest.raises(ValueError, match="approval"):
        execute(state, fetcher, review=review)
    review = reviewed()
    review["sources"][0]["min_spacing_seconds"] = 61
    with pytest.raises(QuotaDenied, match="wait"):
        execute(state, fetcher, review=review)
    assert not calls and not (tmp_path / runner.ARTIFACT_DIRECTORY).exists()


def test_capture_write_failure_stops_and_no_retry(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    _, responses = responses_for(tmp_path)
    fetcher, calls = simulator(monkeypatch, state, responses[:1])
    def fail(*args):
        raise OSError("simulated local disk failure")
    monkeypatch.setattr(runner, "_capture", fail)
    report = execute(state, fetcher)
    assert report["results"][0]["outcome"] == "unknown" and len(calls) == 1
    with state.conn() as conn:
        assert conn.execute("SELECT result FROM source_pilot_outcomes").fetchone()[0] == "unknown"


def test_interruption_consumes_round_before_any_network_resume(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    fetcher, calls = simulator(monkeypatch, state, [])
    def interrupted(url):
        calls.append(url)
        raise KeyboardInterrupt
    monkeypatch.setattr(fetcher, "fetch", interrupted)
    with pytest.raises(KeyboardInterrupt):
        execute(state, fetcher)
    assert len(calls) == 1
    with pytest.raises(QuotaDenied):
        execute(State(state.db_path), fetcher)
    with state.conn() as conn:
        assert conn.execute("SELECT count(*) FROM source_pilot_round").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM source_pilot_attempts").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM source_pilot_outcomes").fetchone()[0] == 0


def test_round_ledger_immutable(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    _, responses = responses_for(tmp_path)
    fetcher, calls = simulator(monkeypatch, state, responses)
    execute(state, fetcher)
    for table in ("source_pilot_round", "source_pilot_attempts", "source_pilot_outcomes"):
        with pytest.raises(sqlite3.IntegrityError), state.conn() as conn:
            conn.execute(f"DELETE FROM {table}")
    assert len(calls) == 4


def test_proxy_block_without_attempt_or_transport(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    doc = reviewed()
    now = datetime.now(timezone.utc)
    doc.update(reviewed_at=(now - timedelta(minutes=1)).isoformat(),
               valid_until=(now + timedelta(minutes=1)).isoformat())
    data, digest = encoded(doc)
    monkeypatch.setattr(runner, "getproxies", lambda: {"https": "https://example.invalid"})
    def forbidden(*args, **kwargs):
        pytest.fail("proxy block must happen before creating transport")
    monkeypatch.setattr(runner, "SafeWebFetcher", forbidden)
    with pytest.raises(QuotaDenied, match="proxy"):
        runner.run_operator_round(state, as_of=AS_OF, review_bytes=data,
            trusted_review_sha256=digest, confirm_network=True)
    assert not (tmp_path / runner.ARTIFACT_DIRECTORY).exists()


def test_cli_missing_confirmation_blocks_before_config_and_network(tmp_path, monkeypatch, capsys):
    doc = reviewed()
    now = datetime.now(timezone.utc)
    doc.update(reviewed_at=(now - timedelta(minutes=1)).isoformat(),
               valid_until=(now + timedelta(minutes=1)).isoformat())
    data, digest = encoded(doc)
    path = tmp_path / "review.json"
    path.write_bytes(data)
    def forbidden(*args, **kwargs):
        pytest.fail("unconfirmed CLI should not touch runtime config or State")
    monkeypatch.setattr(cli, "load_config", forbidden)
    monkeypatch.setattr(cli, "_state", forbidden)
    args = ["sources", "pilot-run", "--as-of", AS_OF.isoformat(),
            "--review", str(path), "--review-sha256", digest]
    assert cli.main(args) == 2
    assert "blocked" in capsys.readouterr().err


def test_cli_reviewed_entry_uses_existing_state_not_a_supplied_ledger(tmp_path, monkeypatch, capsys):
    doc = reviewed()
    now = datetime.now(timezone.utc)
    doc.update(reviewed_at=(now - timedelta(minutes=1)).isoformat(),
               valid_until=(now + timedelta(minutes=1)).isoformat())
    data, digest = encoded(doc)
    path = tmp_path / "review.json"
    path.write_bytes(data)
    marker = object()
    monkeypatch.setattr(runner, "getproxies", lambda: {})
    monkeypatch.setattr(cli, "load_config", lambda _: marker)
    monkeypatch.setattr(cli, "_state", lambda cfg: cfg)
    def simulated_entry(state, **kwargs):
        assert state is marker
        assert kwargs["confirm_network"] is True and kwargs["trusted_review_sha256"] == digest
        return {"status": "PASS", "reserved_attempts_returned": 4}
    monkeypatch.setattr(runner, "run_operator_round", simulated_entry)
    args = ["sources", "pilot-run", "--as-of", AS_OF.isoformat(),
            "--review", str(path), "--review-sha256", digest, "--confirm-network"]
    assert cli.main(args) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"
