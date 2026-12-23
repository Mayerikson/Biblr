"""AI video queue: package, return, owner's OK, overlay and fallbacks."""

import io
import json
import subprocess
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from PIL import Image

from tests.conftest import SpyProvider
from tests.test_autopilot import FIELDS, Voice
from tests.test_image_first_flow import needs_ffmpeg
from vbp import approval, gpu_queue, local_tts, media
from vbp.autopilot import one_pass
from vbp.colab_bridge import (
    MODEL_ID, WAN_MODEL_ID, build_i2v_request, build_request, canonical_sha256,
    file_sha256, validate_request, verify_result,
)
from vbp.demo import responder
from vbp.pipeline import Pipeline
from vbp.state import State

pytestmark = needs_ffmpeg


def model(model_id, **changes):
    now = datetime.now(timezone.utc)
    start, end = (now - timedelta(minutes=5)).isoformat(), (now + timedelta(days=60)).isoformat()
    return {"provider_id": "local_colab", "model_id": model_id, "enabled": True,
            "capabilities": ["video_production"], "operations": ["image_to_video"],
            "quality_score": 0.0, "commercial_use": True, "commercial_terms_source": "fixture",
            "commercial_terms_verified_at": start, "commercial_terms_valid_until": end,
            "price": {"estimated_cost": "0", "currency": "BRL", "unit": "clip", "source": "fixture",
                      "verified_at": start, "valid_until": end}, **changes}


def answer(prompt):
    if "ETAPA: direcao" not in prompt:
        return responder(prompt)
    return json.dumps({"cenas": [{"id": i, **{k: "Luz sobre a pedra" for k in FIELDS}} for i in range(1, 40)]})


@pytest.fixture
def world(cfg, tmp_path, monkeypatch, episode):
    pytest.importorskip("numpy")
    cfg["storyboard"]["direcao_cinematografica"] = True
    cfg["video"]["continuous_shot_clock"] = True
    cfg["narracao"]["provedor"] = "kokoro"
    cfg["imagens"].update(provedor="cloudflare", cloudflare_max_calls_day=20, cloudflare_max_calls_episode=20)
    cfg["multimodal"]["providers"] = {"ltx": model(MODEL_ID)}
    cfg["gpu_video"] = {
        "enabled": True, "max_cenas": 2, "esperar_horas": 24,
        "pasta_saida": str(tmp_path / "fila"), "pasta_retorno": str(tmp_path / "returns"),
        "licenca_imagens": "fixture", "evidencia_imagens": "fixture",
        "licenca_modelo": "fixture", "evidencia_modelo": "fixture"}
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "b")
    monkeypatch.setattr(local_tts, "prepare", lambda opts: Voice())

    def paint(account, token, name, prompt, width, height, seed):
        out = io.BytesIO()
        Image.effect_noise((width, height), 40 + seed % 60).convert("RGB").save(out, "JPEG")
        return out.getvalue()
    monkeypatch.setattr(media, "_cloudflare_generate", paint)
    state = State(cfg.workspace / "estado.sqlite3")
    state.add_episode(*episode)
    now, sent = [1000.0], []
    monkeypatch.setattr(gpu_queue.advance, "__defaults__", (lambda: now[0],))

    def go():
        return one_pass(cfg, state, lambda: Pipeline(cfg, providers=[SpyProvider(answer)], echo=False,
                                                     images_live=True),
                        notify=sent.append, clock=lambda: now[0])[-1]
    folder = cfg.workspace / "episodios" / "EP001"
    go()
    approval.approve(state, "EP001", folder, "owner")
    return {"cfg": cfg, "state": state, "dir": folder, "go": go, "now": now, "sent": sent, "tmp": tmp_path}


def queue(world):
    return gpu_queue.load(world["dir"])["scenes"]


def colab(world, damage=None):
    """What the Colab side produces, from the package alone."""
    package = Path(gpu_queue.load(world["dir"])["package"])
    returns = world["tmp"] / "returns"
    with zipfile.ZipFile(package) as archive:
        names = [n for n in archive.namelist() if n.startswith("pedidos/")
                 and n.endswith(".json") and "scene-binding" not in n]
        for index, name in enumerate(names):
            request = validate_request(json.loads(archive.read(name)))
            video = world["tmp"] / (request["request_id"] + ".mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                            f"testsrc2=size=768x448:rate=24,hue=h={index * 90}", "-frames:v", "121",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)], check=True, timeout=60)
            report = {**request, "sha256": file_sha256(video), "bytes": video.stat().st_size,
                      "generation_seconds": 20, "conditioning_evidence": {
                          "reference_sha256": request["reference_image"]["sha256"]}, **(damage or {})}
            with zipfile.ZipFile(returns / (request["request_id"] + "-RETURN.zip"), "w") as out:
                out.write(video, video.name)
                out.writestr(request["request_id"] + ".json", json.dumps(report))
    return names


def test_package_return_approval_and_render(world):
    waiting = world["go"]()
    assert waiting["situacao"] == "BLOCKED" and "aguardando GPU: 2" in waiting["detalhe"]
    assert not (world["dir"] / "video.mp4").exists()
    before = approval.content_hash(world["dir"])
    assert world["go"]()["situacao"] == "AGUARDANDO_NOVA_TENTATIVA"

    assert len(colab(world)) == 2
    review = world["go"]()  # a return wakes the engine without waiting an hour
    assert "aguardando seu OK em 2" in review["detalhe"]
    assert "/clipes EP001" in world["sent"][-1]
    assert not (world["dir"] / "video.mp4").exists()

    bot = approval.Telegram("t", {7})
    bot._call = lambda *a: {"result": [{"update_id": 1, "message": {"chat": {"id": 7}, "text": "/clipes EP001"}}]}
    handled = bot.poll_once(world["state"], world["cfg"].workspace, lambda e, d, who: gpu_queue.approve(
        world["state"], e, d, world["cfg"], who, "telegram"))
    assert "clipes aprovados" in handled[0]
    assert world["go"]()["situacao"] == "PRONTO"
    assert approval.content_hash(world["dir"]) == before
    report = json.loads((world["dir"] / "relatorio.json").read_text(encoding="utf-8"))
    videos = [f for f in report["procedencia"]["arquivos"] if f["arquivo"].startswith("videos/")]
    assert len(videos) == 2 and videos[0]["modelo"] == MODEL_ID
    assert "VIDEO_IA" in report["desempenho"]["etapas"]
    first = queue(world)[0]
    clip = world["dir"] / first["native_clip"]
    clip.write_bytes(clip.read_bytes() + b"x")
    board = json.loads((world["dir"] / "storyboard.json").read_text(encoding="utf-8"))
    with pytest.raises(media.StageResult, match="mudou"):
        gpu_queue.overlay(board, world["dir"])


def test_deadline_falls_back_to_pictures(world):
    world["go"]()
    world["now"][0] += 24 * 3600 + 1
    assert world["go"]()["situacao"] == "PRONTO"
    assert {r["status"] for r in queue(world)} == {"LOCAL"}
    assert queue(world)[0]["reason"] == "GPU não retornou no prazo"


def test_bad_return_is_reported_and_a_new_file_is_accepted(world):
    world["go"]()
    colab(world, {"seed": 7})
    result = world["go"]()
    assert "Retornos recusados" in result["detalhe"]
    assert queue(world)[0]["status"] == "REJECTED_RETURN"
    assert not list((world["dir"] / "videos").glob("*")) if (world["dir"] / "videos").exists() else True
    colab(world)
    world["now"][0] += 3601
    assert "aguardando seu OK" in world["go"]()["detalhe"]


def test_rejected_clips_use_pictures(world):
    world["go"]()
    colab(world)
    world["go"]()
    assert gpu_queue.reject(world["dir"]) == [1, 2]
    assert world["go"]()["situacao"] == "PRONTO"
    with pytest.raises(ValueError):
        gpu_queue.approve(world["state"], "EP001", world["dir"], world["cfg"], "owner")


def test_model_without_verified_terms_never_leaves_the_machine(world):
    world["cfg"]["multimodal"]["providers"] = {"ltx": model(MODEL_ID, commercial_use=False)}
    assert world["go"]()["situacao"] == "PRONTO"
    assert {r["status"] for r in queue(world)} == {"LOCAL"}
    assert not list((world["tmp"] / "fila").glob("*.zip"))


def test_missing_licence_statement_blocks(world):
    world["cfg"]["gpu_video"]["licenca_modelo"] = ""
    result = world["go"]()
    assert result["situacao"] == "BLOCKED" and "licenca_modelo" in result["detalhe"]


def test_wan_is_staged_only_when_the_owner_enables_it(world):
    world["cfg"]["multimodal"]["providers"] = {
        "ltx": model(MODEL_ID, enabled=False), "wan": model(WAN_MODEL_ID)}
    world["go"]()
    assert queue(world)[0]["model"] == WAN_MODEL_ID
    colab(world)
    assert "aguardando seu OK" in world["go"]()["detalhe"]


def test_disabled_step_changes_nothing(world):
    world["cfg"]["gpu_video"]["enabled"] = False
    assert world["go"]()["situacao"] == "PRONTO"
    assert not (world["dir"] / "gpu").exists()


# --- contract and Colab side -----------------------------------------------

def test_existing_ltx_requests_keep_their_hash(tmp_path):
    assert build_request("K", "p")["request_sha256"] == (
        "6269cc7aedf09aae828bdc7fae2a8af9862b88f3027f528b0b37695d012b2c99")
    path = tmp_path / "r.png"
    Image.new("RGB", (768, 448), (1, 2, 3)).save(path)
    request = build_i2v_request("K", "p", path)
    request["reference_image"].update(sha256="0" * 64, bytes=1)
    request.pop("request_sha256")
    assert canonical_sha256(request) == "b152d442de39a02cbb33ba6cb26fcf56925b368a428832d627557069769aa320"


def test_wan_contract_rejects_changes(tmp_path):
    request = build_request("W", "p", model=WAN_MODEL_ID)
    assert request["steps"] == 20 and "decode_timestep" not in request
    assert validate_request(request) == request
    with pytest.raises(ValueError):
        validate_request({**request, "steps": 8})
    with pytest.raises(ValueError):
        build_request("W", "p", model="other")
    with pytest.raises(ValueError, match="shift"):
        verify_result(request, {**request, "shift": 1.0}, tmp_path / "W.mp4")


def test_wan_workflow_is_connected(tmp_path):
    from scripts.colab_wan_worker import build_workflow, encode_frames

    path = tmp_path / "r.png"
    Image.new("RGB", (768, 448)).save(path)
    request = build_i2v_request("W", "p", path, model=WAN_MODEL_ID)
    flow = build_workflow(request)
    for item in flow.values():
        for value in item["inputs"].values():
            if isinstance(value, list):
                assert value[0] in flow
    assert flow["latent"]["inputs"]["start_image"] == ["reference", 0]
    assert flow["sampler"]["inputs"]["cfg"] == 5.0
    assert "reference" not in build_workflow(build_request("W", "p", model=WAN_MODEL_ID))

    folder = tmp_path / "frames"
    folder.mkdir()
    with pytest.raises(RuntimeError, match="121"):
        encode_frames(folder, tmp_path / "x.mp4", request)
    for i in range(121):
        Image.new("RGB", (768, 448), (i, 0, 0)).save(folder / f"frame_{i:05d}_.png")
    encode_frames(folder, tmp_path / "W.mp4", request)
    from vbp.colab_probe import validate_local_video
    video = tmp_path / "W.mp4"
    assert validate_local_video(request, {**request, "sha256": file_sha256(video),
                                          "bytes": video.stat().st_size}, video)["frames"] == 121


def test_wan_cache_must_be_pinned(tmp_path):
    from scripts import colab_execute as executor

    models = {k: {"repository": "x/y", "revision": "a" * 40} for k in ("unet", "text_encoder", "vae")}
    root = tmp_path / "root"
    (root / "checkpoints").mkdir(parents=True)
    files = []
    for name in sorted(executor.WAN_FILES):
        path = root / "models" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
        files.append({"file": name, "bytes": path.stat().st_size, "sha256": executor.model_sha256(path)})
    manifest = {"schema_version": "1.0", "status": "VERIFIED_LOCAL_CACHE", "models": models, "files": files,
                "total_bytes": sum(f["bytes"] for f in files), "production_authorized": False}
    target = root / "checkpoints/wan-cache-manifest.json"
    with pytest.raises(FileNotFoundError):
        executor.restore_models(root, tmp_path / "m", wan=True)
    target.write_text(json.dumps({**manifest, "models": {**models, "vae": {"repository": "x", "revision": "main"}}}))
    with pytest.raises(ValueError):
        executor.restore_models(root, tmp_path / "m", wan=True)
    target.write_text(json.dumps(manifest))
    executor.restore_models(root, tmp_path / "m", wan=True)
    assert (tmp_path / "m/wan/vae/wan2.2_vae.safetensors").is_file()


def test_package_runs_alone_and_never_retries(world):
    world["go"]()
    work = world["tmp"] / "colab"
    with zipfile.ZipFile(gpu_queue.load(world["dir"])["package"]) as archive:
        archive.extractall(work)
    for module in ("scripts.colab_queue", "scripts.colab_wan_worker", "scripts.colab_ltx_worker"):
        done = subprocess.run([sys.executable, "-m", module, "--help"], cwd=work, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr

    from scripts.colab_queue import run
    root, calls = world["tmp"] / "drive", []
    (root / "checkpoints").mkdir(parents=True)

    def runner(request, where, models):
        calls.append(request.stem)
        (root / "checkpoints" / (request.stem + ".started.json")).write_text("{}")
        raise RuntimeError("CUDA out of memory")
    assert all(r["outcome"].startswith("FALHOU") for r in run(work, root, "m", runner))
    assert {r["outcome"] for r in run(work, root, "m", runner)} == {"JA_TENTADO"}
    assert len(calls) == 2


def test_notebook_is_valid():
    root = Path(__file__).resolve().parents[1]
    notebook = json.loads((root / "notebooks/biblr_gpu.ipynb").read_text(encoding="utf-8"))
    for cell in notebook["cells"]:
        source = "".join(cell["source"])
        if cell["cell_type"] == "code" and not source.startswith("%"):
            compile(source, "cell", "exec")
