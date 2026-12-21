import copy
import hashlib
import json
from datetime import timedelta

import pytest

from vbp import cli, research_discovery, source_pilot_preflight as preflight
from vbp.source_pilot import CROSSREF, WIKI, build_plan
from vbp.source_pilot_dispatch import dispatch_reviewed_one
from vbp.source_pilot_quota import QuotaDenied
from vbp.state import State
from test_crossref_pilot import WORK, payload
from test_source_pilot_dispatch import AS_OF, NOW, simulator


def encoded(doc):
    data = json.dumps(doc).encode()
    return data, hashlib.sha256(data).hexdigest()


def reviewed():
    result = preflight.prepare(AS_OF)
    doc = result["review_template"]
    doc.update(approved=True, reviewed_at=(NOW - timedelta(hours=1)).isoformat(),
               valid_until=(NOW + timedelta(days=1)).isoformat())
    # Synthetic placeholders only: these are not real approval artifacts.
    for row in doc["sources"]:
        row.update({key: "a" * 64 for key in preflight.EVIDENCE_FIELDS})
    return doc


def check(doc, **kwargs):
    data, digest = encoded(doc)
    return preflight.check_review(data, expected_sha256=digest, as_of=AS_OF,
                                  now=kwargs.get("now", NOW))


def test_preflight_exact_plan_and_profile_no_authorization():
    result = preflight.prepare(AS_OF)
    assert result == preflight.prepare(AS_OF)
    assert result["profile"]["user_agent"] == research_discovery.FETCH_USER_AGENT
    assert result["profile"]["accept"] == research_discovery.FETCH_ACCEPT
    assert result["profile"]["credentials"] == "none"
    assert result["profile"]["max_total_attempts"] == 4
    assert [r["request_sha256"] for r in result["profile"]["requests"]] == [
        r.request_sha256 for r in build_plan(AS_OF, second_source=CROSSREF).requests]
    assert not result["live_authorized"] and not result["source_grants_issued"]
    assert result["review_template"]["approved"] is False
    # Report mutation must not alter the next generated profile.
    result["profile"]["sources"][0]["policy_urls"].append("untrusted")
    assert "untrusted" not in preflight.prepare(AS_OF)["profile"]["sources"][0]["policy_urls"]
    with pytest.raises(ValueError):
        check(result["review_template"])


def test_review_byte_pin_and_grant_limits():
    doc = reviewed()
    data, digest = encoded(doc)
    grants = check(doc)
    assert [g.source_id for g in grants] == [WIKI, CROSSREF]
    assert [g.min_spacing_seconds for g in grants] == [15, 2]
    assert all(g.evidence_sha256 == digest and g.cost_micros_brl == 0 for g in grants)
    with pytest.raises(ValueError, match="pinned bytes"):
        preflight.check_review(data + b" ", expected_sha256=digest, as_of=AS_OF, now=NOW)
    with pytest.raises(ValueError, match="binding"):
        preflight.check_review(data, expected_sha256=digest,
                               as_of=AS_OF + timedelta(days=1), now=NOW)


@pytest.mark.parametrize("mutate", [
    lambda d: d.update(approved=False),
    lambda d: d.update(approved=1),
    lambda d: d.update(schema_version=True),
    lambda d: d.update(plan_sha256="b" * 64),
    lambda d: d.update(profile_sha256="b" * 64),
    lambda d: d.update(valid_until=(NOW - timedelta(seconds=1)).isoformat()),
    lambda d: d.update(reviewed_at=(NOW + timedelta(seconds=1)).isoformat()),
    lambda d: d.update(valid_until=(NOW + timedelta(days=8)).isoformat()),
    lambda d: d.update(reviewed_at="2026-12-20T12:00:00"),
    lambda d: d.update(reviewed_at="2026-12-20T09:00:00-03:00"),
    lambda d: d["sources"].append(copy.deepcopy(d["sources"][0])),
    lambda d: d["sources"][1].update(source_id=WIKI),
    lambda d: d["sources"][1].update(source_id="gdelt.events"),
    lambda d: d["sources"][1].update(attempts=True),
    lambda d: d["sources"][1].update(attempts=3),
    lambda d: d["sources"][0].update(min_spacing_seconds=14),
    lambda d: d["sources"][1].update(min_spacing_seconds=1),
    lambda d: d["sources"][1].update(cost_micros_brl=1),
    lambda d: d["sources"][1].update(cost_micros_brl=False),
    lambda d: d["sources"][1].update(egress_evidence_sha256=None),
    lambda d: d["sources"][0].update(policy_evidence_sha256="wrong"),
    lambda d: d["sources"][0].update(token="unexpected"),
])
def test_review_fails_closed(mutate):
    doc = reviewed()
    mutate(doc)
    with pytest.raises(ValueError):
        check(doc)


@pytest.mark.parametrize("raw", [
    b'{"schema_version":1,"schema_version":1}', b'{"x": NaN}',
    b"\xff", b"x" * (preflight.MAX_REVIEW_BYTES + 1),
])
def test_invalid_review_bytes(raw):
    with pytest.raises(ValueError):
        preflight.check_review(raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                               as_of=AS_OF, now=NOW)


def test_cli_is_offline_and_requires_separate_digest(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("offline CLI touched config, state or network")
    monkeypatch.setattr(cli, "load_config", forbidden)
    monkeypatch.setattr(cli, "_state", forbidden)
    monkeypatch.setattr(research_discovery.SafeWebFetcher, "fetch", forbidden)
    args = ["sources", "pilot-preflight", "--as-of", AS_OF.isoformat()]
    assert cli.main(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "REVIEW_REQUIRED"
    doc = reviewed()
    # CLI uses real UTC clock; make the test review current independently of AS_OF.
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    doc.update(reviewed_at=(now - timedelta(minutes=1)).isoformat(),
               valid_until=(now + timedelta(minutes=1)).isoformat())
    data, digest = encoded(doc)
    path = tmp_path / "review.json"
    path.write_bytes(data)
    assert cli.main(args + ["--review", str(path)]) == 2
    capsys.readouterr()
    assert cli.main(args + ["--review", str(path), "--review-sha256", digest]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "REVIEW_CONTRACT_PASS"
    assert not result["external_approval_verified"] and not result["live_authorized"]
    assert result["live_requests"] == 0 and not result["source_grants_issued"]
    with pytest.raises(SystemExit, match="2"):
        cli.main(args + ["--confirm-network"])


def test_reviewed_dispatch_blocks_before_io_and_links_grant(tmp_path, monkeypatch):
    state = State(tmp_path / "isolated.sqlite3")
    fetcher, calls = simulator(monkeypatch, state, [(200, payload([WORK]), None)])
    doc = reviewed()
    data, digest = encoded(doc)
    req = build_plan(AS_OF, second_source=CROSSREF).requests[1]
    kwargs = dict(review_bytes=data, trusted_review_sha256=digest, fetcher=fetcher,
                  clock=lambda: NOW)
    with pytest.raises(QuotaDenied, match="authorization"):
        dispatch_reviewed_one(state, AS_OF, req.id, **kwargs)
    with pytest.raises(ValueError, match="pinned"):
        dispatch_reviewed_one(state, AS_OF, req.id, **{**kwargs, "trusted_review_sha256": "b"*64},
                              separately_authorized=True)
    with pytest.raises(QuotaDenied, match="not in reviewed"):
        dispatch_reviewed_one(state, AS_OF, "gdelt-rute-noemi", **kwargs, separately_authorized=True)
    fetcher.timeout = 20.0
    with pytest.raises(QuotaDenied, match="profile"):
        dispatch_reviewed_one(state, AS_OF, req.id, **kwargs, separately_authorized=True)
    fetcher.timeout = research_discovery.DEFAULT_FETCH_TIMEOUT
    assert not calls
    result = dispatch_reviewed_one(state, AS_OF, req.id, **kwargs, separately_authorized=True)
    assert result["outcome"] == "ok" and result["review_sha256"] == digest
    assert result["bibliographic_records"] == 1 and not result["ranking_authorized"]
    with state.conn() as conn:
        assert conn.execute("SELECT evidence_sha256 FROM source_pilot_attempts").fetchone()[0] == digest
    assert calls == [req.url]
