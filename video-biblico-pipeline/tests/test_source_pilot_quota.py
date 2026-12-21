import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest

from vbp.source_pilot_quota import GDELT, WIKI, PilotQuota, QuotaDenied, SourceGrant
from vbp.state import State

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
CROSSREF = "crossref.works"
A, B, C, D, E = (letter * 64 for letter in "abcde")
PLAN = {WIKI: (A, B), CROSSREF: (C, D)}


def grant(source=WIKI, **changes):
    policy = SourceGrant(source, E, NOW - timedelta(days=1), NOW + timedelta(days=1),
                         2, 2, 0, True)
    return replace(policy, **changes)


@pytest.fixture
def state(tmp_path):
    return State(tmp_path / "isolated.sqlite3")


@pytest.mark.parametrize("policy", [
    None, grant(authorized=False), grant(cost_micros_brl=1), grant(cost_micros_brl=False),
    grant(attempts=3), grant(min_spacing_seconds=0), grant(evidence_sha256="unknown"),
    grant(valid_until=NOW), grant(verified_at=NOW + timedelta(seconds=1)),
    grant(valid_until=NOW + timedelta(days=31)), grant(GDELT),
])
def test_denies_unverified_expired_or_paid_before_creating_ledger(state, policy):
    q = PilotQuota(state, PLAN)
    with pytest.raises(QuotaDenied):
        q.reserve(WIKI, A, policy, now=NOW)
    with state.conn() as conn:
        assert conn.execute("SELECT count(*) FROM sqlite_master WHERE name = 'source_pilot_attempts'").fetchone()[0] == 0


def test_one_shot_cap_and_plan_survive_restart(state):
    q = PilotQuota(state, PLAN)
    attempts = [(WIKI, A), (CROSSREF, C), (WIKI, B), (CROSSREF, D)]
    for i, (source, key) in enumerate(attempts):
        now = NOW + timedelta(seconds=3 * i)
        number = q.reserve(source, key, grant(source), now=now)
        assert number == i + 1
        q = PilotQuota(State(state.db_path), PLAN)
        q.record_outcome(number, "ok", now=now)
    later = NOW + timedelta(minutes=1)
    with pytest.raises(QuotaDenied, match="no retry"):
        q.reserve(WIKI, A, grant(), now=later)
    with pytest.raises(QuotaDenied, match="already pinned"):
        PilotQuota(state, {WIKI: (A, E), CROSSREF: (C, D)}).reserve(WIKI, E, grant(), now=later)
    with sqlite3.connect(state.db_path) as conn:
        assert conn.execute("SELECT count(*) FROM source_pilot_attempts").fetchone()[0] == 4


def test_source_lower_allowance_is_not_refunded_or_widened(state):
    q = PilotQuota(state, PLAN)
    number = q.reserve(WIKI, A, grant(attempts=1), now=NOW)
    q.record_outcome(number, "ok", now=NOW)
    with pytest.raises(QuotaDenied, match="attempt limit"):
        q.reserve(WIKI, B, grant(), now=NOW + timedelta(seconds=3))


def test_honors_stricter_spacing_from_last_outcome(state):
    q = PilotQuota(state, PLAN)
    number = q.reserve(WIKI, A, grant(min_spacing_seconds=5), now=NOW)
    finished = NOW + timedelta(seconds=8)
    q.record_outcome(number, "ok", now=finished)
    with pytest.raises(QuotaDenied, match="spacing"):
        q.reserve(WIKI, B, grant(), now=finished + timedelta(seconds=4))
    assert q.reserve(WIKI, B, grant(), now=finished + timedelta(seconds=5)) == 2


@pytest.mark.parametrize("outcome", ["rate_limited", "forbidden", "invalid", "unknown"])
def test_failed_source_stops_without_refunding_other_source_can_progress(state, outcome):
    q = PilotQuota(state, PLAN)
    attempt = q.reserve(WIKI, A, grant(), now=NOW)
    q.record_outcome(attempt, outcome, now=NOW)
    with pytest.raises(QuotaDenied, match="source stopped"):
        q.reserve(WIKI, B, grant(), now=NOW + timedelta(seconds=5))
    with pytest.raises(QuotaDenied, match="already recorded"):
        q.record_outcome(attempt, "ok", now=NOW)
    assert q.reserve(CROSSREF, C, grant(CROSSREF), now=NOW) == 2


def test_billing_stops_entire_pilot_and_unsettled_survives_restart(state):
    q = PilotQuota(state, PLAN)
    attempt = q.reserve(WIKI, A, grant(), now=NOW)
    q = PilotQuota(State(state.db_path), PLAN)
    with pytest.raises(QuotaDenied, match="unsettled"):
        q.reserve(CROSSREF, C, grant(CROSSREF), now=NOW + timedelta(hours=4))
    q.record_outcome(attempt, "billing", now=NOW + timedelta(hours=4))
    with pytest.raises(QuotaDenied, match="billing"):
        q.reserve(CROSSREF, C, grant(CROSSREF), now=NOW + timedelta(hours=4))


def test_concurrent_workers_cannot_both_reserve(state):
    barrier = Barrier(2, timeout=5)

    def race(source, key):
        q = PilotQuota(state, PLAN)
        barrier.wait()
        try:
            return q.reserve(source, key, grant(source), now=NOW)
        except QuotaDenied as exc:
            return str(exc)

    with ThreadPoolExecutor(max_workers=2) as workers:
        a = workers.submit(race, WIKI, A)
        b = workers.submit(race, CROSSREF, C)
    assert {a.result(), b.result()} == {1, "unsettled attempt; no automatic restart"}


def test_plan_rejects_third_source_and_duplicate_keys(state):
    with pytest.raises(QuotaDenied):
        PilotQuota(state, {**PLAN, GDELT: (E,)})
    with pytest.raises(QuotaDenied, match="duplicate"):
        PilotQuota(state, {WIKI: (A, B), CROSSREF: (A, C)})
