from dataclasses import replace
from datetime import date, timedelta
import json
from urllib.parse import parse_qs, urlsplit

import pytest

from vbp import cli, source_pilot

AS_OF = date(2026, 12, 20)


def write_fixtures(path, *, days=source_pilot.WINDOW_DAYS):
    plan = source_pilot.build_plan(AS_OF)
    stamps = [plan.start + timedelta(days=i) for i in range(days)]
    for request in plan.requests:
        if request.source_id == source_pilot.WIKI:
            doc = {"items": [{
                "project": "pt.wikipedia.org", "article": request.term.replace(" ", "_"),
                "granularity": "daily", "timestamp": stamp.strftime("%Y%m%d00"),
                "access": "all-access", "agent": "user", "views": 5,
            } for stamp in stamps]}
        else:
            doc = {"timeline": [{"series": "Article Count", "data": [{
                "date": stamp.strftime("%Y%m%dT000000Z"), "value": 2, "norm": 40,
            } for stamp in stamps]}]}
        (path / (request.id + ".json")).write_text(json.dumps(doc), encoding="utf-8")
    return plan


def test_plan_fixes_inputs_and_distinguishes_geography_and_language():
    plan = source_pilot.build_plan(AS_OF)
    report = plan.report()
    assert report == source_pilot.build_plan(AS_OF).report()
    assert report["plan_sha256"] != source_pilot.build_plan(AS_OF + timedelta(days=1)).report()["plan_sha256"]
    assert plan.start == date(2026, 12, 6) and plan.end == date(2026, 12, 19)
    assert len({r.request_sha256 for r in plan.requests}) == report["planned_requests"] == 4
    assert report["observed_audience_market"] is None and report["editorial_locale"] == "pt-BR"
    for req in plan.requests:
        if req.source_id == source_pilot.WIKI:
            assert req.publisher_country is None and req.edition == "pt.wikipedia" and req.locale == "pt"
        else:
            assert req.publisher_country == "BR" and req.edition is None and req.locale == "en"
            query = parse_qs(urlsplit(req.url).query)["query"][0]
            assert query.endswith(" sourcecountry:brazil")
    assert report["live_requests"] == 0 and not report["dispatch_enabled"]
    assert not report["ranking_authorized"]


def test_reservation_blocks_duplicates_and_limits_before_io():
    plan = source_pilot.build_plan(AS_OF)
    budget = source_pilot.ReplayBudget()
    first, second, third, fourth = plan.requests
    budget.reserve(first)
    with pytest.raises(ValueError, match="duplicate"):
        budget.reserve(first)
    with pytest.raises(ValueError, match="not in"):
        budget.reserve(replace(first, source_id="unapproved"))
    budget.reserve(third)
    with pytest.raises(ValueError, match="limit"):
        budget.reserve(replace(first, url=first.url + "-variant"))
    budget.reserve(second)
    budget.reserve(fourth)
    with pytest.raises(ValueError, match="limit"):
        budget.reserve(replace(second, url=second.url + "-variant"))
    assert budget.attempted == 4


def test_offline_replay_reports_payloads_without_approving_sources(tmp_path):
    write_fixtures(tmp_path)
    result = source_pilot.replay(AS_OF, tmp_path)
    assert result["status"] == "PASS"
    assert result["fixture_attempts"] == 4 and result["live_requests"] == 0
    assert not result["source_homologated"] and not result["ranking_authorized"]
    assert {row["observations"] for row in result["fixture_results"]} == {14, 28}
    assert all(row["missing_days"] == 0 and len(row["payload_sha256"]) == 64
               for row in result["fixture_results"])


def test_invalid_fixture_stops_only_that_provider_without_retry(tmp_path):
    plan = write_fixtures(tmp_path)
    (tmp_path / (plan.requests[0].id + ".json")).write_bytes(b"x" * (source_pilot.MAX_FIXTURE_BYTES + 1))
    result = source_pilot.replay(AS_OF, tmp_path)
    assert result["status"] == "PARTIAL" and result["fixture_attempts"] == 3
    assert [r["status"] for r in result["fixture_results"]] == [
        "FIXTURE_INVALID", "PASS", "SKIPPED_SOURCE_STOPPED", "PASS",
    ]


def test_missing_days_not_synthesized(tmp_path):
    write_fixtures(tmp_path, days=1)
    result = source_pilot.replay(AS_OF, tmp_path)
    assert result["status"] == "PARTIAL"
    assert all(r["status"] == "PARTIAL_COVERAGE" and r["missing_days"] == 13
               for r in result["fixture_results"])


def test_missing_fixture_partial_returns_nonzero_and_no_runtime(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("pilot loaded runtime, state or transport")
    monkeypatch.setattr(cli, "load_config", forbidden)
    monkeypatch.setattr(cli, "_state", forbidden)
    monkeypatch.setattr(source_pilot.source_ingestion, "collect", forbidden)
    cli_args = ["sources", "pilot-plan", "--as-of", "2026-12-20"]
    assert cli.main(cli_args) == 0
    assert json.loads(capsys.readouterr().out)["planned_requests"] == 4
    assert cli.main(cli_args + ["--replay-dir", str(tmp_path)]) == 3
    replay = json.loads(capsys.readouterr().out)
    assert replay["fixture_attempts"] == 2 and replay["live_requests"] == 0
    assert [r["status"] for r in replay["fixture_results"]] == [
        "FIXTURE_UNAVAILABLE", "FIXTURE_UNAVAILABLE",
        "SKIPPED_SOURCE_STOPPED", "SKIPPED_SOURCE_STOPPED",
    ]
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("value", ["20261220", "2026-W51-7", "not-a-date", "0001-01-01"])
def test_cli_rejects_invalid_dates(value, capsys):
    assert cli.main(["sources", "pilot-plan", "--as-of", value]) == 2
    assert "sources pilot-plan:" in capsys.readouterr().err


def test_pilot_command_has_no_network_opt_in():
    with pytest.raises(SystemExit, match="2"):
        cli.main(["sources", "pilot-plan", "--as-of", "2026-12-20", "--confirm-network"])
