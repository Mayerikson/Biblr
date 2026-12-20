import json
from dataclasses import replace
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest

from vbp import crossref_bibliography as crossref, source_pilot
from vbp.source_pilot_dispatch import dispatch_one
from vbp.source_pilot_quota import QuotaDenied
from vbp.state import State
from test_source_pilot import write_fixtures
from test_source_pilot_dispatch import AS_OF, NOW, grant, simulator


WORK = {"DOI": "10.1234/example", "title": ["Synthetic title"], "type": "journal-article"}


def payload(items):
    return json.dumps({"status": "ok", "message-type": "work-list",
                       "message": {"total-results": 9000, "items": items}}).encode()


def test_candidate_metadata_never_translates_into_demand():
    rows, audit = crossref.convert(payload([WORK]))
    assert rows == [{"doi": WORK["DOI"], "title": WORK["title"][0], "type": WORK["type"]}]
    assert audit["bibliographic_records"] == 1 and audit["market"] == "UNAVAILABLE"
    assert not audit["ranking_authorized"] and not audit["source_homologated"]
    assert "observations" not in audit and "total-results" not in audit
    assert crossref.convert(payload([]))[1]["bibliographic_records"] == 0


@pytest.mark.parametrize("items", [
    [WORK] * 4,
    [WORK, {**WORK, "DOI": WORK["DOI"].upper()}],
    [{**WORK, "abstract": "not selected"}],
    [{**WORK, "DOI": "https://example.com/"}],
    [{**WORK, "title": "not a list"}],
    [{**WORK, "title": ["x" * 1001]}],
    [{**WORK, "type": "invalid type"}],
    [None],
])
def test_rejects_invalid_or_unrequested_metadata(items):
    with pytest.raises(ValueError):
        crossref.convert(payload(items))


@pytest.mark.parametrize("raw", [
    b"{}", b'{"status":"ok","status":"error"}', b'{"x": NaN}',
    b"x" * (crossref.MAX_BYTES + 1), b"\xff",
])
def test_rejects_bad_envelope_and_oversized_payload(raw):
    with pytest.raises(ValueError):
        crossref.convert(raw)


def test_explicit_alternative_plan_is_not_fallback_and_preserves_default():
    default = source_pilot.build_plan(AS_OF).report()
    alternative = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
    assert alternative.report()["plan_sha256"] != default["plan_sha256"]
    assert alternative.report()["window_applies_to"] == [source_pilot.WIKI]
    assert alternative.report()["planned_requests"] == 4
    assert not alternative.report()["dispatch_enabled"]
    requests = [r for r in alternative.requests if r.source_id == source_pilot.CROSSREF]
    assert len(requests) == 2
    for request in requests:
        parsed = urlsplit(request.url)
        assert parsed.netloc == "api.crossref.org" and parsed.path == "/works"
        assert parse_qs(parsed.query) == {
            "query.bibliographic": [request.term], "rows": ["3"], "select": ["DOI,title,type"]
        }
        assert request.publisher_country is None
    with pytest.raises(ValueError):
        source_pilot.build_plan(AS_OF, second_source="other")


def test_four_simulated_attempts_distinct_signals_and_no_plan_switch(tmp_path, monkeypatch):
    write_fixtures(tmp_path)
    plan = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
    state = State(tmp_path / "isolated.sqlite3")
    responses = [(200, (tmp_path / (r.id + ".json")).read_bytes()
                  if r.source_id == source_pilot.WIKI else payload([WORK]), None)
                 for r in plan.requests]
    fetcher, calls = simulator(monkeypatch, state, responses)
    for i, req in enumerate(plan.requests):
        policy = replace(grant(req.source_id), min_spacing_seconds=15)
        result = dispatch_one(state, AS_OF, req.id, policy, fetcher=fetcher,
                              clock=lambda: NOW + timedelta(seconds=i * 15),
                              second_source=source_pilot.CROSSREF)
        assert result["outcome"] == "ok"
        assert not result["ranking_authorized"] and not result["source_homologated"]
        if req.source_id == source_pilot.CROSSREF:
            assert result["bibliographic_records"] == 1 and "observations" not in result
        else:
            assert result["missing_days"] == 0
    gdelt = source_pilot.build_plan(AS_OF).requests[1]
    with pytest.raises(QuotaDenied, match="another plan"):
        dispatch_one(state, AS_OF, gdelt.id, grant(gdelt.source_id), fetcher=fetcher,
                     clock=lambda: NOW + timedelta(minutes=3))
    assert calls == [r.url for r in plan.requests]


def test_local_spacing_floor_and_bad_crossref_response_stop_source(tmp_path, monkeypatch):
    plan = source_pilot.build_plan(AS_OF, second_source=source_pilot.CROSSREF)
    state = State(tmp_path / "isolated.sqlite3")
    first, second, third, fourth = plan.requests
    fetcher, calls = simulator(monkeypatch, state, [(200, b"{}", None)])
    for req in (first, second):
        with pytest.raises(QuotaDenied, match="spacing"):
            dispatch_one(state, AS_OF, req.id, grant(req.source_id), fetcher=fetcher,
                         clock=lambda: NOW, second_source=source_pilot.CROSSREF)
    assert not calls
    policy = replace(grant(second.source_id), min_spacing_seconds=2)
    result = dispatch_one(state, AS_OF, second.id, policy, fetcher=fetcher,
                          clock=lambda: NOW, second_source=source_pilot.CROSSREF)
    assert result["outcome"] == "invalid"
    with pytest.raises(QuotaDenied, match="source stopped"):
        dispatch_one(state, AS_OF, fourth.id, policy, fetcher=fetcher,
                     clock=lambda: NOW + timedelta(seconds=20),
                     second_source=source_pilot.CROSSREF)
    assert calls == [second.url]
