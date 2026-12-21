from datetime import date, datetime, timedelta, timezone
from email.message import Message
from io import BytesIO
from urllib.request import HTTPSHandler, ProxyHandler, build_opener
from urllib.response import addinfourl

import pytest

from vbp import research_discovery, source_pilot
from vbp.source_pilot_dispatch import dispatch_one
from vbp.source_pilot_quota import QuotaDenied, SourceGrant
from vbp.state import State
from test_source_pilot import write_fixtures

AS_OF = date(2026, 12, 20)
NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)


def grant(source):
    return SourceGrant(source, "a" * 64, NOW - timedelta(days=1),
                       NOW + timedelta(days=1), 2, 1, 0, True)


def simulator(monkeypatch, state, responses):
    calls = []
    class FakeHTTPS(HTTPSHandler):
        def https_open(self, req):
            calls.append(req.full_url)
            # The committed reservation must already be visible to a separate connection.
            with State(state.db_path).conn() as conn:
                assert conn.execute("SELECT count(*) FROM source_pilot_attempts").fetchone()[0] == len(calls)
            status, payload, location = responses.pop(0)
            headers = Message()
            headers["Content-Type"] = "application/json"
            if location:
                headers["Location"] = location
            result = addinfourl(BytesIO(payload), headers, req.full_url, status)
            result.msg = "simulated"
            return result
    monkeypatch.setattr(research_discovery, "build_opener",
                        lambda *handlers: build_opener(ProxyHandler({}), FakeHTTPS(), *handlers))
    fetcher = research_discovery.SafeWebFetcher(
        max_redirects=0, max_bytes=source_pilot.MAX_FIXTURE_BYTES,
        resolver=lambda host, port: ["8.8.8.8"],
    )
    return fetcher, calls


def test_four_real_client_simulations_reserve_before_io_and_never_retry(tmp_path, monkeypatch):
    plan = write_fixtures(tmp_path)
    state = State(tmp_path / "isolated.sqlite3")
    responses = [(200, (tmp_path / (r.id + ".json")).read_bytes(), None) for r in plan.requests]
    fetcher, calls = simulator(monkeypatch, state, responses)
    for i, req in enumerate(plan.requests):
        result = dispatch_one(state, AS_OF, req.id, grant(req.source_id), fetcher=fetcher,
                              clock=lambda: NOW + timedelta(seconds=i * 2))
        assert result["outcome"] == "ok" and result["missing_days"] == 0
        assert not result["source_homologated"] and not result["ranking_authorized"]
    assert calls == [r.url for r in plan.requests]
    with pytest.raises(QuotaDenied, match="no retry"):
        dispatch_one(State(state.db_path), AS_OF, plan.requests[0].id, grant(plan.requests[0].source_id),
                     fetcher=fetcher, clock=lambda: NOW + timedelta(minutes=1))
    assert len(calls) == 4


@pytest.mark.parametrize("status,expected", [
    (302, "unknown"), (307, "unknown"), (402, "billing"),
    (403, "forbidden"), (429, "rate_limited"), (200, "invalid"),
])
def test_redirect_failure_and_billing_never_trigger_second_request(tmp_path, monkeypatch, status, expected):
    plan = write_fixtures(tmp_path)
    state = State(tmp_path / "isolated.sqlite3")
    req, other, same, _ = plan.requests
    fetcher, calls = simulator(monkeypatch, state, [
        (status, b"{}", "https://redirect.example.org/" if status in (302, 307) else None),
        (200, (tmp_path / (other.id + ".json")).read_bytes(), None),
    ])
    assert dispatch_one(state, AS_OF, req.id, grant(req.source_id), fetcher=fetcher,
                        clock=lambda: NOW)["outcome"] == expected
    with pytest.raises(QuotaDenied):
        dispatch_one(state, AS_OF, same.id, grant(same.source_id), fetcher=fetcher,
                     clock=lambda: NOW + timedelta(seconds=3))
    assert calls == [req.url]
    if status == 402:
        with pytest.raises(QuotaDenied, match="billing"):
            dispatch_one(state, AS_OF, other.id, grant(other.source_id), fetcher=fetcher, clock=lambda: NOW)
        assert len(calls) == 1
    else:
        assert dispatch_one(state, AS_OF, other.id, grant(other.source_id), fetcher=fetcher,
                            clock=lambda: NOW)["outcome"] == "ok"
        assert calls == [req.url, other.url]


def test_invalid_grant_request_and_redirect_configuration_prevent_io(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    req = source_pilot.build_plan(AS_OF).requests[0]
    fetcher, calls = simulator(monkeypatch, state, [])
    with pytest.raises(QuotaDenied):
        dispatch_one(state, AS_OF, req.id, None, fetcher=fetcher, clock=lambda: NOW)
    with pytest.raises(QuotaDenied):
        dispatch_one(state, AS_OF, "unplanned", grant(req.source_id), fetcher=fetcher, clock=lambda: NOW)
    with pytest.raises(QuotaDenied):
        dispatch_one(state, AS_OF, req.id, grant(req.source_id),
                     fetcher=research_discovery.SafeWebFetcher(), clock=lambda: NOW)
    assert calls == []


def test_interrupted_transport_leaves_pending_reservation_on_restart(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    req, other, *_ = source_pilot.build_plan(AS_OF).requests
    fetcher, calls = simulator(monkeypatch, state, [])

    def interrupted(url):
        calls.append(url)
        raise KeyboardInterrupt

    monkeypatch.setattr(fetcher, "fetch", interrupted)
    with pytest.raises(KeyboardInterrupt):
        dispatch_one(state, AS_OF, req.id, grant(req.source_id), fetcher=fetcher, clock=lambda: NOW)
    with pytest.raises(QuotaDenied, match="unsettled"):
        dispatch_one(State(state.db_path), AS_OF, other.id, grant(other.source_id),
                     fetcher=fetcher, clock=lambda: NOW + timedelta(days=0, seconds=10))
    assert calls == [req.url]
