
from datetime import datetime, timedelta, timezone

import pytest

from vbp import route_binding
from vbp.action_authorization import (
    ActionAuthorizationStore,
    HumanPrincipal,
    action_digest,
)
from vbp.state import State


@pytest.fixture
def context(tmp_path, monkeypatch):
    episode = tmp_path / "EP001"
    episode.mkdir()

    store = ActionAuthorizationStore(
        State(tmp_path / "state.sqlite3")
    )

    principal = HumanPrincipal(
        "test:reviewer",
        "test-fixture",
        datetime.now(timezone.utc),
    )

    payload = {
        "episode_id": episode.name,
        "scene_id": 1,
        "scene_sha256": "a" * 64,
        "technique": "image_to_video",
        "provider_id": "local",
        "model_id": "fixture",
        "asset_file": "videos/cena_001.mp4",
        "asset_sha256": "b" * 64,
        "currency": "BRL",
        "estimated_cost": "0",
    }

    target = "EP001/scene/1"

    def preview(*args, **kwargs):
        return {
            "status": "READY_FOR_HUMAN_REVIEW",
            "target": target,
            "payload": dict(payload),
            "binding_sha256": action_digest(
                route_binding.TOOL_ID, target, payload
            ),
        }

    monkeypatch.setattr(
        route_binding, "build_native_binding", preview
    )

    authorization = store.issue(
        episode_id=episode.name,
        tool_id=route_binding.TOOL_ID,
        target=target,
        payload=payload,
        principal=principal,
    )

    def consume():
        return route_binding.consume_native_binding(
            store,
            authorization.authorization_id,
            {"id": 1},
            None,
            None,
            episode,
            "videos/cena_001.mp4",
        )

    return store, principal, authorization, payload, consume


def test_valid_binding(context):
    store, _, auth, _, consume = context

    result = consume()

    assert result["status"] == "BINDING_VERIFIED"
    assert result["approval_status"] == "CONSUMED"
    assert result["authorization_id"] == auth.authorization_id
    assert result["production_authorized"] is False
    assert result["dispatch_authorized"] is False
    assert result["publication_eligible"] is False

    assert store.get(auth.authorization_id).status == "CONSUMED"


def test_replay_blocked(context):
    _, _, _, _, consume = context

    consume()

    with pytest.raises(PermissionError):
        consume()


@pytest.mark.parametrize(
    "field,value",
    [
        ("scene_id", 2),
        ("scene_sha256", "c" * 64),
        ("provider_id", "other-provider"),
        ("model_id", "other-model"),
        ("technique", "text_to_video"),
        ("asset_file", "videos/other.mp4"),
        ("asset_sha256", "d" * 64),
        ("estimated_cost", "1"),
        ("currency", "USD"),
    ],
)
def test_modified_binding_blocked(context, field, value):
    store, _, auth, payload, consume = context

    payload[field] = value

    with pytest.raises(PermissionError):
        consume()

    assert store.get(auth.authorization_id).status == "APPROVED"


def test_revoked_binding_blocked(context):
    store, principal, auth, _, consume = context

    assert store.revoke(
        auth.authorization_id,
        principal=principal,
        reason="test revocation",
    )

    with pytest.raises(PermissionError):
        consume()


def test_expired_binding_blocked(context):
    store, _, auth, _, consume = context

    expired = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    ).isoformat(timespec="microseconds")

    with store.state.conn() as conn:
        conn.execute(
            "UPDATE action_authorizations "
            "SET expires_at=? WHERE authorization_id=?",
            (expired, auth.authorization_id),
        )

    with pytest.raises(PermissionError):
        consume()

    assert store.get(auth.authorization_id).status == "EXPIRED"


def test_blocked_preview_does_not_consume(context, monkeypatch):
    store, _, auth, _, consume = context

    monkeypatch.setattr(
        route_binding,
        "build_native_binding",
        lambda *args, **kwargs: {"status": "BLOCKED"},
    )

    with pytest.raises(PermissionError):
        consume()

    assert store.get(auth.authorization_id).status == "APPROVED"
