from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest
from vbp.audiovisual_feasibility import preview_audiovisual
from vbp.multimodal.contracts import CapabilityRequest, ProviderCapability, PriceQuote
from vbp.multimodal.registry import ProviderRegistry

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def request(operation="text_to_video", capability="video_production"):
    return CapabilityRequest("scene-1", capability, operation, "neutral",
                             "automatic", "synthetic-1")

def candidate(operation="text_to_video", cost=0, commercial=True, enabled=True):
    return ProviderCapability("synthetic", "model", {"video_production"}, {operation},
        None if cost is None else PriceQuote(Decimal(cost), "BRL", "operation",
            "synthetic fixture", NOW, NOW+timedelta(days=1)),
        quality_score=0.8, enabled=enabled, commercial_use=commercial,
        commercial_terms_source="synthetic fixture" if commercial else None,
        commercial_terms_verified_at=NOW if commercial else None,
        commercial_terms_valid_until=NOW+timedelta(days=1) if commercial else None)

def test_zero_cost_preview_never_authorizes():
    result = preview_audiovisual(request(), ProviderRegistry([candidate()]), now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["assets"]["required"] == []
    assert result["quota_status"] == result["artistic_status"] == "NOT_ASSESSED"
    assert not result["dispatch_authorized"] and not result["publication_eligible"]

@pytest.mark.parametrize("kwargs", [{"cost":None},{"commercial":False},{"enabled":False}])
def test_ineligible_candidates(kwargs):
    result = preview_audiovisual(request(), ProviderRegistry([candidate(**kwargs)]), now=NOW)
    assert result["status"] == "BLOCKED"
    assert not result["dispatch_authorized"]

def test_paid_candidate_not_authorized():
    result = preview_audiovisual(request(), ProviderRegistry([candidate(cost=1)]), now=NOW)
    assert result["status"] != "READY_FOR_HUMAN_REVIEW"
    assert not result["dispatch_authorized"]

def test_reference_required_only_for_image_to_video():
    op = "image_to_video"
    registry = ProviderRegistry([candidate(op)])
    assert preview_audiovisual(request(op), registry, now=NOW)["reason"] == "missing_asset_declarations"
    result = preview_audiovisual(request(op), registry, available=["reference_image"], now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["assets"]["validation_status"] == "NOT_RUN"

def test_deadline_and_stale_quote():
    registry = ProviderRegistry([candidate()])
    assert preview_audiovisual(request(), registry, now=NOW, deadline_seconds=5,
        workload_seconds={("synthetic","model"):10})["status"] == "BLOCKED"
    assert preview_audiovisual(request(), registry, now=NOW+timedelta(days=2))["status"] == "BLOCKED"

def test_invalid_capability():
    with pytest.raises(ValueError):
        preview_audiovisual(request(capability="text"), ProviderRegistry(), now=NOW)


@pytest.mark.parametrize("model,accepted", [("model", True), ("other", False)])
def test_native_scene_route_binding(tmp_path, monkeypatch, model, accepted):
    from vbp.audiovisual_feasibility import prepare_native_scene
    from vbp.asset_registry import add_asset
    from vbp.state import sha256_file
    (tmp_path / "videos").mkdir()
    source = tmp_path / "videos" / "shot.mp4"
    source.write_bytes(b"fixture")
    add_asset(tmp_path, file="videos/shot.mp4", kind="video",
              license_name="fixture", evidence="fixture", rights_status="GENERATED",
              generated_by="synthetic", model=model)
    monkeypatch.setattr("vbp.native_clip.stage_native_clip",
                        lambda *a: {"sha256": sha256_file(source)})
    scene = {"id": 1, "texto": "fixture"}
    args = (scene, request(), ProviderRegistry([candidate()]), tmp_path, "videos/shot.mp4")
    if not accepted:
        with pytest.raises(ValueError, match="provider and model"):
            prepare_native_scene(*args, now=NOW)
    else:
        result = prepare_native_scene(*args, now=NOW)
        assert result["scene"]["native_clip"] == "videos/shot.mp4"
        assert not result["dispatch_authorized"] and not result["publication_eligible"]
    assert "native_clip" not in scene


def test_blocked_route_does_not_stage(tmp_path):
    from vbp.audiovisual_feasibility import prepare_native_scene
    result = prepare_native_scene({"id": 1}, request(),
        ProviderRegistry([candidate(cost=1)]), tmp_path, "videos/missing.mp4", now=NOW)
    assert result["scene"] is None
    assert not result["dispatch_authorized"]


def test_directed_scene_comparison():
    from vbp.audiovisual_feasibility import preview_directed_scene
    from vbp.storyboard import apply_cinematic_direction
    scene = apply_cinematic_direction({"id": 1}, {
        k: "fixture" for k in ("narrative_intent", "subject_action", "emotion",
                               "gaze", "reaction", "camera_motivation")})
    registry = ProviderRegistry([candidate()])
    result = preview_directed_scene(scene, [request(), request("image_to_video")],
                                    registry, now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert [c["status"] for c in result["candidates"]] == ["READY_FOR_HUMAN_REVIEW", "BLOCKED"]
    assert result["selected_technique"] is None
    assert not result["dispatch_authorized"]
    with pytest.raises(ValueError, match="duplicate"):
        preview_directed_scene(scene, [request(), request()], registry, now=NOW)
    with pytest.raises(ValueError, match="direction"):
        preview_directed_scene({"id": 1}, [request()], registry, now=NOW)


def test_episode_route_plan():
    from vbp.audiovisual_feasibility import preview_episode_routes
    from vbp.storyboard import apply_cinematic_direction
    direction = {k: "fixture" for k in ("narrative_intent", "subject_action",
                 "emotion", "gaze", "reaction", "camera_motivation")}
    board = {"cenas": [apply_cinematic_direction({"id": i}, direction) for i in (2, 1)]}
    registry = ProviderRegistry([candidate()])
    result = preview_episode_routes(board, {2: [request()], 1: [request("image_to_video")]},
                                    registry, now=NOW)
    assert [p["scene_id"] for p in result["scenes"]] == [2, 1]
    assert result["blocked_scene_ids"] == [1]
    assert result["status"] == "BLOCKED"
    assert not result["dispatch_authorized"]
    assert result["aggregate_budget_status"] == "NOT_ASSESSED"
    with pytest.raises(ValueError, match="coverage"):
        preview_episode_routes(board, {2: [request()]}, registry, now=NOW)
    result = preview_episode_routes(board, {2: [request()], 1: [request()]}, registry, now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert not result["publication_eligible"]
def directed_fixture():
    from vbp.storyboard import apply_cinematic_direction

    return apply_cinematic_direction(
        {"id": 1},
        {
            k: "fixture"
            for k in (
                "narrative_intent",
                "subject_action",
                "emotion",
                "gaze",
                "reaction",
                "camera_motivation",
            )
        },
    )


@pytest.mark.parametrize(
    "gpu,expected",
    [
        (True, "image_to_video"),
        (False, "layered_2d"),
        (None, "layered_2d"),
    ],
)
def test_narrative_recommendation_gpu(gpu, expected):
    from dataclasses import replace
    from vbp.audiovisual_feasibility import (
        recommend_directed_scene,
    )

    registry = ProviderRegistry([
        candidate("image_to_video"),
        replace(
            candidate("layered_2d"),
            model_id="local-2d",
        ),
    ])

    result = recommend_directed_scene(
        directed_fixture(),
        [
            request("image_to_video"),
            request("layered_2d"),
        ],
        registry,
        narrative_profile="environment_exploration",
        available=["reference_image", "layers"],
        gpu_available=gpu,
        now=NOW,
    )

    assert result["preferred_technique"] == "image_to_video"
    assert result["recommended_technique"] == expected
    assert result["selected_technique"] is None
    assert not result["dispatch_authorized"]
    assert not result["production_authorized"]
    assert not result["publication_eligible"]


def test_narrative_preservation():
    from dataclasses import replace
    from vbp.audiovisual_feasibility import (
        recommend_directed_scene,
    )

    registry = ProviderRegistry([
        candidate("image_to_video"),
        replace(
            candidate("layered_2d"),
            model_id="local-2d",
        ),
    ])

    result = recommend_directed_scene(
        directed_fixture(),
        [
            request("image_to_video"),
            request("layered_2d"),
        ],
        registry,
        narrative_profile="documentary_preservation",
        available=["reference_image", "layers"],
        gpu_available=True,
        now=NOW,
    )

    assert result["recommended_technique"] == "layered_2d"
    assert not result["fallback_used"]


def test_recommendation_respects_commercial_gate():
    from vbp.audiovisual_feasibility import (
        recommend_directed_scene,
    )

    result = recommend_directed_scene(
        directed_fixture(),
        [request("image_to_video")],
        ProviderRegistry([
            candidate("image_to_video", commercial=False)
        ]),
        narrative_profile="character_continuity",
        available=["reference_image"],
        gpu_available=True,
        now=NOW,
    )

    assert result["preferred_technique"] == "image_to_video"
    assert result["recommended_technique"] is None
    assert not result["dispatch_authorized"]


def test_recommendation_missing_reference():
    from vbp.audiovisual_feasibility import (
        recommend_directed_scene,
    )

    result = recommend_directed_scene(
        directed_fixture(),
        [request("image_to_video")],
        ProviderRegistry([candidate("image_to_video")]),
        narrative_profile="environment_exploration",
        gpu_available=True,
        now=NOW,
    )

    assert result["recommended_technique"] is None


def test_unknown_narrative_profile():
    from vbp.audiovisual_feasibility import (
        recommend_directed_scene,
    )

    with pytest.raises(ValueError, match="narrative profile"):
        recommend_directed_scene(
            directed_fixture(),
            [request()],
            ProviderRegistry([candidate()]),
            narrative_profile="unknown",
            now=NOW,
        )
