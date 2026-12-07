"""Tests for payload-bound, expiring, revocable, one-time action authorizations."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from vbp.action_authorization import (
    ActionAuthorizationStore,
    HumanPrincipal,
    action_digest,
)
from vbp.state import State


@pytest.fixture
def auth_store(tmp_path):
    return ActionAuthorizationStore(State(tmp_path / "state.sqlite3"))


@pytest.fixture
def principal():
    return HumanPrincipal("user:owner", "oidc", datetime.now(timezone.utc))


@pytest.fixture
def action():
    return {
        "episode_id": "EP001",
        "tool_id": "youtube.publish",
        "target": "youtube:channel-main",
        "payload": {
            "metadata": {"title": "Teste", "privacyStatus": "private"},
            "video_sha256": "a" * 64,
            "thumbnail_sha256": "b" * 64,
            "captions_sha256": None,
            "publish_at": None,
        },
    }


def issue(store, principal, action, ttl=timedelta(minutes=5)):
    return store.issue(**action, principal=principal, ttl=ttl)


def consume(store, authorization, action):
    return store.consume(
        authorization.authorization_id,
        episode_id=action["episode_id"],
        tool_id=action["tool_id"],
        target=action["target"],
        payload=action["payload"],
    )


def test_digest_is_deterministic_for_mapping_order(action):
    first = action_digest(action["tool_id"], action["target"], action["payload"])
    reordered = dict(reversed(list(action["payload"].items())))
    second = action_digest(action["tool_id"], action["target"], reordered)
    assert first == second


def test_digest_changes_when_any_action_parameter_changes(action):
    original = action_digest(action["tool_id"], action["target"], action["payload"])
    changed = {**action["payload"], "metadata": {"title": "Alterado"}}
    assert action_digest(action["tool_id"], action["target"], changed) != original
    assert action_digest(action["tool_id"], "youtube:other-channel", action["payload"]) != original


def test_issue_and_consume_once(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)
    assert authorization.status == "APPROVED"
    consumed = consume(auth_store, authorization, action)
    assert consumed.status == "CONSUMED"
    assert consumed.consumed_at
    with pytest.raises(PermissionError):
        consume(auth_store, authorization, action)


def test_changed_payload_is_rejected_without_consuming(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)
    changed = {**action["payload"], "metadata": {"title": "Alterado"}}
    with pytest.raises(PermissionError):
        auth_store.consume(
            authorization.authorization_id,
            episode_id=action["episode_id"], tool_id=action["tool_id"],
            target=action["target"], payload=changed,
        )
    assert auth_store.get(authorization.authorization_id).status == "APPROVED"


def test_wrong_episode_tool_or_target_is_rejected(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)
    with pytest.raises(PermissionError):
        auth_store.consume(authorization.authorization_id, episode_id="EP999",
                          tool_id=action["tool_id"], target=action["target"],
                          payload=action["payload"])
    assert auth_store.get(authorization.authorization_id).status == "APPROVED"


def test_revoked_authorization_cannot_be_consumed(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)
    assert auth_store.revoke(authorization.authorization_id, principal=principal, reason="cancelado")
    assert auth_store.get(authorization.authorization_id).status == "REVOKED"
    with pytest.raises(PermissionError):
        consume(auth_store, authorization, action)


def test_revoke_is_not_repeated(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)
    assert auth_store.revoke(authorization.authorization_id, principal=principal, reason="cancelado")
    assert not auth_store.revoke(authorization.authorization_id, principal=principal, reason="repetido")


def test_expired_authorization_is_rejected_and_marked(auth_store, principal, action):
    # Move the persisted deadline into the past instead of relying on sleep;
    # this keeps the expiry test deterministic on slow/virtualized CI runners.
    authorization = issue(auth_store, principal, action)
    expired_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(
        timespec="microseconds"
    )
    with auth_store.state.conn() as conn:
        conn.execute(
            "UPDATE action_authorizations SET expires_at=? WHERE authorization_id=?",
            (expired_at, authorization.authorization_id),
        )

    with pytest.raises(PermissionError):
        consume(auth_store, authorization, action)
    assert auth_store.get(authorization.authorization_id).status == "EXPIRED"


def test_invalid_ttl_and_missing_identity_are_rejected(auth_store, principal, action):
    with pytest.raises(ValueError):
        issue(auth_store, principal, action, ttl=timedelta(days=2))
    with pytest.raises(ValueError):
        auth_store.issue(**action, principal="owner")


def test_concurrent_replay_only_one_consumer_wins(auth_store, principal, action):
    authorization = issue(auth_store, principal, action)

    def attempt():
        try:
            consume(auth_store, authorization, action)
            return "CONSUMED"
        except PermissionError:
            return "REJECTED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sorted(results) == ["CONSUMED", "REJECTED"]
    assert auth_store.get(authorization.authorization_id).status == "CONSUMED"


def test_non_json_payload_is_rejected(action):
    with pytest.raises(ValueError):
        action_digest(action["tool_id"], action["target"], {"bad": object()})
    with pytest.raises(ValueError):
        action_digest(action["tool_id"], action["target"], {"bad": float("nan")})
