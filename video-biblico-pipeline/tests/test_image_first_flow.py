"""Recommendation -> staged request -> return -> registry -> render."""

import json
import shutil
import subprocess
import wave
import zipfile
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from PIL import Image

from vbp.asset_registry import add_asset, load_registry, registry_path
from vbp.colab_bridge import MODEL_ID, file_sha256
from vbp.image_first import accept_image_first_return, plan_scene_execution
from vbp.multimodal.contracts import (
    CapabilityRequest, PriceQuote, ProviderCapability,
)
from vbp.multimodal.registry import ProviderRegistry
from vbp.storyboard import apply_cinematic_direction

RIGHTS = {
    "model_license": "Synthetic fixture licence",
    "license_evidence": "Local test only",
}

needs_ffmpeg = pytest.mark.skipif(
    not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
    reason="FFmpeg unavailable",
)


def provider(operation, provider_id, model_id, **changes):
    now = datetime.now(timezone.utc)
    start, end = now - timedelta(minutes=5), now + timedelta(days=1)
    return replace(ProviderCapability(
        provider_id, model_id, {"video_production"}, {operation},
        PriceQuote(Decimal("0"), "BRL", "operation", "fixture", start, end),
        quality_score=0.8, commercial_use=True,
        commercial_terms_source="fixture",
        commercial_terms_verified_at=start,
        commercial_terms_valid_until=end,
    ), **changes)


def request(operation):
    return CapabilityRequest(
        "scene-4", "video_production", operation, "neutral",
        "automatic", "flow-" + operation,
    )


@pytest.fixture
def flow(tmp_path):
    episode = tmp_path / "EP-FLOW"
    (episode / "imagens").mkdir(parents=True)
    Image.new("RGB", (768, 448), (40, 80, 120)).save(
        episode / "imagens" / "ref.png"
    )
    add_asset(
        episode, file="imagens/ref.png", kind="image",
        license_name="CC BY 2.5", evidence="fixture", rights_status="CC_BY",
        source_url="https://example.org/ref", creator="Fixture Author",
    )
    scene = apply_cinematic_direction(
        {"id": 4, "texto": "Teste.", "plano": "medio", "movimento": "static"},
        {key: "fixture" for key in (
            "narrative_intent", "subject_action", "emotion",
            "gaze", "reaction", "camera_motivation",
        )},
    )
    ltx = provider("image_to_video", "local_colab", MODEL_ID)
    local = provider("layered_2d", "biblr", "layered")
    kwargs = dict(
        narrative_profile="environment_exploration",
        episode_dir=episode, output_dir=tmp_path / "requests",
        reference_file="imagens/ref.png", request_id="FLOW-001",
        prompt="Slow push across the landscape", available=["layers"],
        gpu_available=True,
    )
    return {
        "scene": scene, "episode": episode, "ltx": ltx, "local": local,
        "requests": [request("image_to_video"), request("layered_2d")],
        "registry": ProviderRegistry([ltx, local]), "kwargs": kwargs,
        "tmp": tmp_path,
    }


def plan(flow, **changes):
    return plan_scene_execution(
        flow["scene"], flow["requests"], flow["registry"],
        **{**flow["kwargs"], **changes},
    )


def package_return(flow, staged, *, report_changes=None, extra=None):
    req = staged["request"]
    work = flow["tmp"] / "colab"
    work.mkdir(exist_ok=True)
    video = work / (req["request_id"] + ".mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
         "testsrc2=size=768x448:rate=24", "-frames:v", "121",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(video)],
        check=True, timeout=60,
    )
    report = {
        **req, "sha256": file_sha256(video), "bytes": video.stat().st_size,
        "generation_seconds": 1.0, "peak_gpu_gib": 0.0,
        "conditioning_evidence": {
            "reference_sha256": req["reference_image"]["sha256"],
        },
        **(report_changes or {}),
    }
    package = work / (req["request_id"] + "-RETURN.zip")
    with zipfile.ZipFile(package, "w") as archive:
        archive.write(video, video.name)
        archive.writestr(req["request_id"] + ".json", json.dumps(report))
        for name in extra or ():
            archive.writestr(name, "x")
    return package


def assert_untouched(flow):
    assert not list((flow["episode"]).glob("videos/*"))
    assert len(load_registry(flow["episode"])["assets"]) == 1


def test_gpu_route_is_staged_without_dispatch(flow):
    result = plan(flow)
    assert result["status"] == "STAGED_FOR_HUMAN_REVIEW"
    assert result["staged"]["binding"]["scene_id"] == 4
    assert result["evidence_status"] == "INSUFFICIENT_DATA"
    for key in ("dispatch_authorized", "production_authorized",
                "publication_eligible", "automatic_promotion"):
        assert result[key] is False


@pytest.mark.parametrize("gpu", [False, None])
def test_local_alternative_without_gpu(flow, gpu):
    result = plan(flow, gpu_available=gpu)
    assert result["status"] == "LOCAL_ROUTE_READY_FOR_HUMAN_REVIEW"
    assert result["technique"] == "layered_2d"
    assert result["recommendation"]["fallback_used"] is True
    assert not (flow["tmp"] / "requests").exists()


def test_clip_shorter_than_scene_uses_local_route(flow):
    result = plan(flow, scene_seconds=5.2)
    assert result["technique"] == "layered_2d"
    assert result["rejected_routes"][0]["reason"] == (
        "generated_clip_shorter_than_scene"
    )
    assert plan(flow, scene_seconds=5)["technique"] == "image_to_video"


def test_model_without_executor_is_not_staged(flow):
    flow["registry"] = ProviderRegistry([
        replace(flow["ltx"], model_id="wan2.2-ti2v-5b"), flow["local"],
    ])
    result = plan(flow)
    assert result["technique"] == "layered_2d"
    assert result["rejected_routes"][0]["reason"] == (
        "no_operational_executor_for_model"
    )


def test_no_route_reports_every_reason(flow):
    flow["registry"] = ProviderRegistry([
        replace(flow["ltx"], commercial_use=False),
    ])
    result = plan(flow)
    assert result["status"] == "BLOCKED"
    assert result["reason"] == "no_eligible_route"
    assert {c["technique"]: c["status"]
            for c in result["recommendation"]["candidates"]} == {
        "image_to_video": "BLOCKED", "layered_2d": "BLOCKED",
    }


def test_reference_cannot_be_merely_declared(flow):
    with pytest.raises(ValueError, match="registered file"):
        plan(flow, available=["reference_image"])


def test_altered_reference_blocks_planning(flow):
    Image.new("RGB", (768, 448)).save(flow["episode"] / "imagens/ref.png")
    with pytest.raises(ValueError, match="SHA256"):
        plan(flow)


def test_evidence_is_attached_but_never_decides(flow):
    from hashlib import sha256
    from vbp.audiovisual_quality import QUALITY_FIRST_CRITERIA
    from vbp.multimodal.evidence_catalog import store_audiovisual_sample

    media = b"synthetic"
    identity = dict(
        provider="local_colab", model=MODEL_ID, technique="image_to_video",
        case_id="K", dataset_version="v1", prompt_sha256="fixture",
    )
    digest = store_audiovisual_sample(
        flow["tmp"] / "evidence",
        dict(identity, status="COMPLETED", duration_seconds="5",
             actual_cost_brl="0"),
        dict(identity=identity, output_sha256=sha256(media).hexdigest(),
             usable_seconds="0",
             checks={k: {"status": "FAIL", "reason": "fixture"}
                     for k in QUALITY_FIRST_CRITERIA}),
        media,
    )
    result = plan(flow, evidence_root=flow["tmp"] / "evidence",
                  evidence_digests=[digest], dataset_version="v1")
    assert result["evidence_status"] == "ADVISORY_ONLY"
    assert result["evidence"][0]["status"] == "BLOCKED"
    assert result["technique"] == "image_to_video"


@needs_ffmpeg
def test_full_flow_reaches_the_renderer(flow, cfg):
    from vbp import media
    from vbp.action_authorization import ActionAuthorizationStore, HumanPrincipal
    from vbp.route_binding import (
        TOOL_ID, build_native_binding, consume_native_binding,
    )
    from vbp.state import State

    staged = plan(flow)["staged"]
    episode = flow["episode"]
    accepted = accept_image_first_return(
        flow["scene"], episode, staged["directory"],
        package_return(flow, staged), **RIGHTS,
    )
    assert accepted["status"] == "REGISTERED_FOR_HUMAN_REVIEW"
    assert accepted["native_clip"] == "videos/cena_004_FLOW-001.mp4"
    assert accepted["production_authorized"] is False
    assert "native_clip" not in flow["scene"]
    entry = load_registry(episode)["assets"][1]
    assert entry["model"] == MODEL_ID
    assert "Fixture Author" in entry["evidence"]

    args = (flow["scene"], flow["requests"][0], flow["registry"], episode,
            accepted["native_clip"])
    extra = {"available": ["reference_image"]}
    binding = build_native_binding(*args, **extra)
    store = ActionAuthorizationStore(State(flow["tmp"] / "s.sqlite3"))
    grant = store.issue(
        episode_id=episode.name, tool_id=TOOL_ID, target=binding["target"],
        payload=binding["payload"],
        principal=HumanPrincipal("test:reviewer", "fixture",
                                 datetime.now(timezone.utc)),
    )
    bound = consume_native_binding(
        store, grant.authorization_id, *args, **extra,
    )

    cfg["video"].update(largura=320, altura=180, fps=25,
                        continuous_shot_clock=True)
    cfg["narracao"].update(provedor="silencio")
    (episode / "audio").mkdir()
    with wave.open(str(episode / "audio/cena_004.wav"), "wb") as audio:
        audio.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(96000))
    result = media.render({"cenas": [bound["scene"]]}, episode, cfg)
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i",
                    result["video"], "-f", "null", "-"],
                   check=True, timeout=30)


@needs_ffmpeg
def test_missing_licence_blocks_and_can_be_retried(flow):
    staged = plan(flow)["staged"]
    package = package_return(flow, staged)
    args = (flow["scene"], flow["episode"], staged["directory"], package)
    result = accept_image_first_return(*args)
    assert result["status"] == "BLOCKED"
    assert result["technical_status"] == "TECHNICAL_PASS"
    assert_untouched(flow)
    assert accept_image_first_return(*args, **RIGHTS)["asset_id"]
    with pytest.raises(FileExistsError):
        accept_image_first_return(*args, **RIGHTS)
    assert (flow["episode"] / "videos/cena_004_FLOW-001.mp4").is_file()


@needs_ffmpeg
@pytest.mark.parametrize("fault", [
    "scene", "other_scene_id", "provenance", "request_file", "binding",
])
def test_changes_after_staging_are_rejected(flow, fault):
    staged = plan(flow)["staged"]
    package = package_return(flow, staged)
    scene = dict(flow["scene"])
    if fault == "scene":
        scene["texto"] = "Outro texto."
    elif fault == "other_scene_id":
        scene["id"] = 3
    elif fault == "provenance":
        path = registry_path(flow["episode"])
        path.write_text(path.read_text().replace("CC BY 2.5", "CC BY-NC"))
    else:
        from pathlib import Path
        path = Path(staged["request_file" if fault == "request_file"
                           else "binding_file"])
        path.write_text(path.read_text().replace("Slow push", "Fast push"))
    with pytest.raises(ValueError):
        accept_image_first_return(
            scene, flow["episode"], staged["directory"], package, **RIGHTS,
        )
    assert_untouched(flow)


@needs_ffmpeg
@pytest.mark.parametrize("changes,extra", [
    ({"seed": 7}, None),
    ({"sha256": "0" * 64}, None),
    ({"conditioning_evidence": None}, None),
    ({"production_authorized": True}, None),
    (None, ["../escape.txt"]),
])
def test_invalid_returns_are_rejected(flow, changes, extra):
    staged = plan(flow)["staged"]
    package = package_return(flow, staged, report_changes=changes, extra=extra)
    with pytest.raises((ValueError, PermissionError)):
        accept_image_first_return(
            flow["scene"], flow["episode"], staged["directory"], package,
            **RIGHTS,
        )
    assert_untouched(flow)


def test_corrupted_package_is_rejected(flow):
    staged = plan(flow)["staged"]
    package = flow["tmp"] / "broken.zip"
    package.write_bytes(b"not a zip")
    with pytest.raises(ValueError, match="Corrupted"):
        accept_image_first_return(
            flow["scene"], flow["episode"], staged["directory"], package,
            **RIGHTS,
        )
    assert_untouched(flow)


@needs_ffmpeg
def test_command_line_round_trip(flow, capsys):
    from scripts.image_first import main

    now = datetime.now(timezone.utc)
    start = (now - timedelta(minutes=5)).isoformat()
    end = (now + timedelta(days=1)).isoformat()
    config = flow["tmp"] / "providers.toml"
    config.write_text(f'''
[multimodal.providers.ltx]
provider_id = "local_colab"
model_id = "{MODEL_ID}"
capabilities = ["video_production"]
operations = ["image_to_video"]
enabled = true
quality_score = 0.5
commercial_use = true
commercial_terms_source = "fixture"
commercial_terms_verified_at = "{start}"
commercial_terms_valid_until = "{end}"
[multimodal.providers.ltx.price]
estimated_cost = "0"
currency = "BRL"
unit = "clip"
source = "fixture"
verified_at = "{start}"
valid_until = "{end}"
''', encoding="utf-8")
    board = flow["tmp"] / "storyboard.json"
    board.write_text(json.dumps({"cenas": [flow["scene"]]}), encoding="utf-8")
    common = ["--storyboard", str(board), "--scene", "4",
              "--episode", str(flow["episode"])]
    planning = ["plan", *common, "--config", str(config),
                "--profile", "environment_exploration",
                "--output", str(flow["tmp"] / "requests"),
                "--reference", "imagens/ref.png",
                "--request-id", "FLOW-CLI", "--prompt", "Slow push"]

    assert main(planning) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "BLOCKED"
    assert main([*planning, "--gpu"]) == 0
    staged = json.loads(capsys.readouterr().out)["staged"]
    package = package_return(flow, staged)
    accepting = ["accept", *common, "--stage", staged["directory"],
                 "--package", str(package)]
    assert main(accepting) == 2
    capsys.readouterr()
    assert main([*accepting, "--model-license", "fixture",
                 "--license-evidence", "fixture"]) == 0
    assert json.loads(capsys.readouterr().out)["native_clip"] == (
        "videos/cena_004_FLOW-CLI.mp4"
    )
