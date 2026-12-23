
"""Integration tests for native audiovisual route authorization."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from test_pilot_native import native_manifest

from vbp.action_authorization import (
    ActionAuthorizationStore,
    HumanPrincipal,
)
from vbp.multimodal.contracts import (
    CapabilityRequest,
    ProviderCapability,
    PriceQuote,
)
from vbp.multimodal.registry import ProviderRegistry
from vbp.pilot_native import import_native_manifest
from vbp.route_binding import (
    build_native_binding,
    consume_native_binding,
    TOOL_ID,
)
from vbp.state import State
from vbp.storyboard import apply_cinematic_direction


@pytest.fixture
def integrated(tmp_path, native_manifest):
    manifest, entry = native_manifest
    episode = tmp_path / "EP001"

    imported = import_native_manifest(manifest, episode)
    relative = imported[2]["file"]

    now = datetime.now(timezone.utc)
    start = now - timedelta(minutes=5)
    end = now + timedelta(days=1)

    provider = ProviderCapability(
        "ffmpeg",
        "testsrc2",
        {"video_production"},
        {"text_to_video"},
        PriceQuote(
            Decimal("0"),
            "BRL",
            "operation",
            "Local synthetic fixture",
            start,
            end,
        ),
        quality_score=0.8,
        commercial_use=True,
        commercial_terms_source="Synthetic fixture only",
        commercial_terms_verified_at=start,
        commercial_terms_valid_until=end,
    )

    registry = ProviderRegistry([provider])

    request = CapabilityRequest(
        "scene-2",
        "video_production",
        "text_to_video",
        "neutral",
        "automatic",
        "native-integration-2",
    )

    scene = apply_cinematic_direction(
        {"id": 2, "texto": "Synthetic integration fixture"},
        {
            "narrative_intent": "Technical verification",
            "subject_action": "Test pattern movement",
            "emotion": "Neutral",
            "gaze": "Not applicable",
            "reaction": "Not applicable",
            "camera_motivation": "Fixed technical framing",
        },
    )

    store = ActionAuthorizationStore(
        State(tmp_path / "state.sqlite3")
    )

    principal = HumanPrincipal(
        "test:reviewer",
        "test-fixture",
        now,
    )

    args = (scene, request, registry, episode, relative)

    binding = build_native_binding(*args)

    assert binding["status"] == "READY_FOR_HUMAN_REVIEW"
    assert binding["payload"]["asset_sha256"] == entry["sha256"]
    assert binding["payload"]["provider_id"] == "ffmpeg"
    assert binding["payload"]["model_id"] == "testsrc2"
    assert binding["approval_status"] == "NOT_APPROVED"

    authorization = store.issue(
        episode_id=episode.name,
        tool_id=TOOL_ID,
        target=binding["target"],
        payload=binding["payload"],
        principal=principal,
    )

    return {
        "args": args,
        "store": store,
        "authorization": authorization,
        "binding": binding,
        "provider": provider,
    }


def consume(context, args=None):
    return consume_native_binding(
        context["store"],
        context["authorization"].authorization_id,
        *(context["args"] if args is None else args),
    )


def assert_unconsumed(context):
    auth = context["authorization"]
    assert context["store"].get(
        auth.authorization_id
    ).status == "APPROVED"


def test_real_native_binding(integrated):
    result = consume(integrated)

    assert result["status"] == "BINDING_VERIFIED"
    assert result["approval_status"] == "CONSUMED"
    assert result["binding_sha256"] == (
        integrated["binding"]["binding_sha256"]
    )
    assert result["scene"]["native_clip"] == (
        "videos/cena_002.mp4"
    )
    assert result["production_authorized"] is False
    assert result["dispatch_authorized"] is False
    assert result["publication_eligible"] is False

    with pytest.raises(PermissionError):
        consume(integrated)


def test_real_asset_tampering(integrated):
    _, _, _, episode, relative = integrated["args"]

    with (episode / relative).open("ab") as handle:
        handle.write(b"tampered")

    with pytest.raises((ValueError, PermissionError)):
        consume(integrated)

    assert_unconsumed(integrated)


def test_real_scene_changed(integrated):
    args = list(integrated["args"])
    args[0] = {**args[0], "texto": "Changed scene"}

    with pytest.raises(PermissionError):
        consume(integrated, args)

    assert_unconsumed(integrated)


def test_real_model_changed(integrated):
    args = list(integrated["args"])
    provider = replace(
        integrated["provider"],
        model_id="different-model",
    )
    args[2] = ProviderRegistry([provider])

    with pytest.raises((ValueError, PermissionError)):
        consume(integrated, args)

    assert_unconsumed(integrated)


def test_real_provider_changed(integrated):
    args = list(integrated["args"])
    provider = replace(
        integrated["provider"],
        provider_id="different-provider",
    )
    args[2] = ProviderRegistry([provider])

    with pytest.raises((ValueError, PermissionError)):
        consume(integrated, args)

    assert_unconsumed(integrated)


@pytest.mark.parametrize("fault", [
    "paid",
    "unknown_price",
    "disabled",
    "expired_price",
    "commercial_rights",
])
def test_real_ineligible_route(integrated, fault):
    args = list(integrated["args"])
    provider = integrated["provider"]

    if fault == "paid":
        provider = replace(
            provider,
            price=replace(
                provider.price,
                estimated_cost=Decimal("1"),
            ),
        )
    elif fault == "unknown_price":
        provider = replace(provider, price=None)
    elif fault == "disabled":
        provider = replace(provider, enabled=False)
    elif fault == "expired_price":
        now = datetime.now(timezone.utc)
        provider = replace(
            provider,
            price=replace(
                provider.price,
                verified_at=now - timedelta(days=2),
                valid_until=now - timedelta(days=1),
            ),
        )
    elif fault == "commercial_rights":
        provider = replace(
            provider,
            commercial_use=False,
        )

    args[2] = ProviderRegistry([provider])

    with pytest.raises(PermissionError):
        consume(integrated, args)

    assert_unconsumed(integrated)


def test_real_request_changed(integrated):
    args = list(integrated["args"])

    args[1] = replace(
        args[1],
        min_quality=0.5,
    )

    with pytest.raises(PermissionError):
        consume(integrated, args)

    assert_unconsumed(integrated)
