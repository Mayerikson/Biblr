"""AI video step: package scenes for a GPU, accept what returns, wait for the owner.

The engine never runs a model here. Selection, validation, registration and
authorization stay in image_first, route_binding and the authorization store.
Approved script and storyboard files are never modified: accepted clips are an
overlay applied only when rendering.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .asset_registry import add_asset, init_registry
from .colab_bridge import MODEL_ID, MODELS, canonical_sha256
from .config import ROOT
from .image_first import accept_image_first_return, plan_scene_execution
from .multimodal.catalog import registry_from_config
from .multimodal.contracts import CapabilityRequest
from .obs import StageResult
from .state import sha256_file

SCHEMA = "biblr.gpu-queue.v1"
RUNTIME = ("vbp/__init__.py", "vbp/colab_bridge.py", "vbp/colab_probe.py", "scripts/colab_execute.py",
           "scripts/colab_t5_worker.py", "scripts/colab_ltx_worker.py", "scripts/colab_wan_worker.py",
           "scripts/colab_queue.py")
VISUAL_MODES = ("native_clip", "layered_motion", "character_motion", "character_rigging",
                "multi_character_rigging")
PROFILES = {"representacao_de_artefato": "documentary_preservation",
            "representacao_de_conservacao": "documentary_preservation",
            "visualizacao_geografica": "information_explanation"}


def enabled(cfg) -> bool:
    return (cfg.get("gpu_video") or {}).get("enabled") is True


def settings(cfg) -> dict:
    opts = {"max_scenes": cfg.get_path("gpu_video.max_cenas", 4),
            "wait_hours": cfg.get_path("gpu_video.esperar_horas", 24)}
    if type(opts["max_scenes"]) is not int or not 1 <= opts["max_scenes"] <= 20:
        raise StageResult("BLOCKED", "gpu_video.max_cenas deve ficar entre 1 e 20")
    hours = opts["wait_hours"]
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or not 0 < hours <= 720:
        raise StageResult("BLOCKED", "gpu_video.esperar_horas deve ficar entre 0 e 720")
    for key, name in (("image_license", "licenca_imagens"), ("image_evidence", "evidencia_imagens"),
                      ("model_license", "licenca_modelo"), ("model_evidence", "evidencia_modelo")):
        value = str(cfg.get_path(f"gpu_video.{name}", "") or "").strip()
        if not value:
            raise StageResult("BLOCKED", f"gpu_video.{name} vazio: confira a licença e registre a evidência")
        opts[key] = value
    if cfg.get_path("video.continuous_shot_clock", False) is not True:
        raise StageResult("BLOCKED", "vídeo por IA exige video.continuous_shot_clock = true")
    for key, name in (("outbox", "pasta_saida"), ("inbox", "pasta_retorno")):
        folder = str(cfg.get_path(f"gpu_video.{name}", "") or "").strip()
        opts[key] = Path(folder) if folder else cfg.workspace / "gpu" / name.split("_")[1]
        opts[key].mkdir(parents=True, exist_ok=True)
    return opts


def _file(ep_dir: Path) -> Path:
    return ep_dir / "gpu" / "fila.json"


def load(ep_dir: Path) -> dict | None:
    path = _file(ep_dir)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise ValueError("fila de GPU incompatível")
    return data


def _save(ep_dir: Path, queue: dict) -> None:
    path = _file(ep_dir)
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _source_image(ep_dir: Path, scene_id: int) -> Path | None:
    return next((p for ext in (".png", ".jpg", ".jpeg", ".webp")
                 if (p := ep_dir / "imagens" / f"cena_{scene_id:03d}{ext}").is_file()), None)


def _reference(ep_dir: Path, scene_id: int, opts: dict) -> str | None:
    """Crop the approved scene picture to the model's size and register it."""
    from PIL import Image, ImageOps

    source = _source_image(ep_dir, scene_id)
    sidecar = source and source.with_suffix(source.suffix + ".json")
    if not source or not sidecar.is_file():
        return None  # test or untracked picture: no provenance, no AI video
    origin = json.loads(sidecar.read_text(encoding="utf-8"))
    if not origin.get("provider") or not origin.get("model"):
        return None
    relative = f"referencias/cena_{scene_id:03d}_{sha256_file(source)[:12]}.png"
    target = ep_dir / relative
    if not target.is_file():
        target.parent.mkdir(exist_ok=True)
        with Image.open(source) as image:
            ImageOps.fit(image.convert("RGB"), (768, 448), Image.Resampling.LANCZOS).save(target)
    if not any(a["file"] == relative for a in init_registry(ep_dir)["assets"]):
        add_asset(ep_dir, file=relative, kind="image", license_name=opts["image_license"],
                  evidence=f"{opts['image_evidence']} | source_sha256={sha256_file(source)}",
                  rights_status="GENERATED", generated_by=origin["provider"], model=origin["model"])
    return relative


def _profile(scene: dict) -> str:
    people = len(scene.get("personagens") or [])
    if people > 1:
        return "character_interaction"
    return "character_continuity" if people else PROFILES.get(scene.get("tipo_visual"), "environment_exploration")


def _prompt(scene: dict) -> str:
    direction = scene["cinematic_direction"]
    text = ". ".join(str(part).strip(" .") for part in (
        direction["subject_action"], scene.get("descricao", ""), direction["camera_motivation"]) if part)
    return text[:400]


def _request(ep_id: str, scene_id: int) -> CapabilityRequest:
    task = f"{ep_id}-scene-{scene_id}"
    return CapabilityRequest(task, "video_production", "image_to_video", "neutral",
                             "automatic", f"{task}-image_to_video")


def _prepare(ep_id: str, ep_dir: Path, board: dict, cfg, opts: dict, seconds: dict, clock) -> dict:
    registry = registry_from_config(cfg)
    rows, staged = [], 0
    root = ep_dir / "gpu" / "pedidos"
    for scene in board["cenas"]:
        row = {"scene_id": scene["id"], "status": "LOCAL", "reason": ""}
        rows.append(row)
        if staged >= opts["max_scenes"]:
            row["reason"] = "limite de cenas por episódio"
            continue
        if any(key in scene for key in VISUAL_MODES) or "cinematic_direction" not in scene:
            row["reason"] = "cena sem direção cinematográfica ou com técnica própria"
            continue
        reference = _reference(ep_dir, scene["id"], opts)
        if reference is None:
            row["reason"] = "imagem da cena sem procedência registrada"
            continue
        digest = canonical_sha256({"scene": scene, "reference": reference})[:10]
        request_id = f"{re.sub(r'[^A-Za-z0-9_-]', '-', ep_id)[:40]}-S{scene['id']:03d}-{digest}"
        shutil.rmtree(root / request_id, ignore_errors=True)  # leftover of an interrupted preparation
        plan = plan_scene_execution(
            scene, [_request(ep_id, scene["id"])], registry, narrative_profile=_profile(scene),
            episode_dir=ep_dir, output_dir=root, reference_file=reference, request_id=request_id,
            prompt=_prompt(scene), scene_seconds=seconds[scene["id"]],
            # Enabling this step is the owner's statement that a GPU will run the package.
            gpu_available=True)
        if plan["status"] != "STAGED_FOR_HUMAN_REVIEW":
            rejected = plan["rejected_routes"]
            row["reason"] = rejected[0]["reason"] if rejected else next(
                (c["reason"] for c in plan["recommendation"]["candidates"]
                 if c["status"] != "READY_FOR_HUMAN_REVIEW"), plan["reason"])
            continue
        staged += 1
        row.update(status="STAGED", request_id=request_id, model=plan["staged"]["request"]["model"],
                   stage=f"gpu/pedidos/{request_id}")
    queue = {"schema": SCHEMA, "episode_id": ep_id, "created_at": clock(), "scenes": rows}
    if staged:
        queue["package"] = _package(ep_id, ep_dir, rows, opts)
    _save(ep_dir, queue)
    return queue


def _package(ep_id: str, ep_dir: Path, rows: list[dict], opts: dict) -> str:
    """One self-contained ZIP: runtime files plus every staged request."""
    requests = [r["request_id"] for r in rows if r["status"] == "STAGED"]
    digest = hashlib.sha256("".join(requests).encode()).hexdigest()[:8]
    target = opts["outbox"] / f"{re.sub(r'[^A-Za-z0-9_-]', '-', ep_id)[:40]}-{digest}-GPU.zip"
    with tempfile.NamedTemporaryFile(dir=opts["outbox"], suffix=".tmp", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in RUNTIME:
                archive.write(ROOT / name, name)
            for request_id in requests:
                for path in sorted((ep_dir / "gpu" / "pedidos" / request_id).iterdir()):
                    archive.write(path, f"pedidos/{request_id}/{path.name}")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return str(target)


def _receive(ep_dir: Path, board: dict, queue: dict, opts: dict) -> None:
    scenes = {scene["id"]: scene for scene in board["cenas"]}
    for row in queue["scenes"]:
        if row["status"] not in ("STAGED", "REJECTED_RETURN"):
            continue
        package = opts["inbox"] / f"{row['request_id']}-RETURN.zip"
        if not package.is_file():
            continue
        digest = sha256_file(package)
        if row.get("return_sha256") == digest:
            continue  # the same bad file is not tried twice
        row["return_sha256"] = digest
        try:
            result = accept_image_first_return(
                scenes[row["scene_id"]], ep_dir, ep_dir / row["stage"], package,
                model_license=opts["model_license"], license_evidence=opts["model_evidence"])
        except Exception as exc:
            row.update(status="REJECTED_RETURN", reason=f"{type(exc).__name__}: {exc}"[:300])
        else:
            row.update(status="REGISTERED", reason="", native_clip=result["native_clip"],
                       video_sha256=result["video_sha256"], generation_seconds=result["generation_seconds"])
        _save(ep_dir, queue)


def advance(ep_id: str, ep_dir: Path, board: dict, cfg, clock=time.time) -> dict:
    """Move the queue forward; raise BLOCKED while a GPU or the owner is awaited."""
    from .media import probe_duration

    opts = settings(cfg)
    queue = load(ep_dir)
    fresh = queue and queue.get("board_sha256") == canonical_sha256(board)
    if not fresh:
        seconds = {}
        for scene in board["cenas"]:
            audio = ep_dir / "audio" / f"cena_{scene['id']:03d}.wav"
            if not audio.is_file():
                raise StageResult("BLOCKED", "vídeo por IA exige narração WAV pronta")
            seconds[scene["id"]] = probe_duration(audio)
        queue = _prepare(ep_id, ep_dir, board, cfg, opts, seconds, clock)
        queue["board_sha256"] = canonical_sha256(board)
        _save(ep_dir, queue)
    _receive(ep_dir, board, queue, opts)
    waiting = [r for r in queue["scenes"] if r["status"] in ("STAGED", "REJECTED_RETURN")]
    if waiting and clock() - queue["created_at"] >= opts["wait_hours"] * 3600:
        for row in waiting:
            row.update(status="LOCAL", reason=row["reason"] or "GPU não retornou no prazo")
        _save(ep_dir, queue)
        waiting = []
    if waiting:
        left = opts["wait_hours"] - (clock() - queue["created_at"]) / 3600
        problems = "; ".join(f"cena {r['scene_id']}: {r['reason']}" for r in waiting if r["reason"])
        raise StageResult("BLOCKED", f"aguardando GPU: {len(waiting)} clipe(s). Pacote: {queue['package']}. "
                          f"Retorno em: {opts['inbox']}. Sem retorno em {math.ceil(left)} h, segue com as imagens."
                          + (f" Retornos recusados: {problems}" if problems else ""))
    review = [r for r in queue["scenes"] if r["status"] == "REGISTERED"]
    if review:
        clips = ", ".join(str(ep_dir / r["native_clip"]) for r in review)
        raise StageResult("BLOCKED", f"aguardando seu OK em {len(review)} clipe(s) de IA: {clips}. "
                          f"Aprove com /clipes {ep_id} ou `gpu approve {ep_id}`")
    return {"clipes": sum(r["status"] == "AUTHORIZED" for r in queue["scenes"]),
            "locais": sum(r["status"] == "LOCAL" for r in queue["scenes"])}


def approve(state, ep_id: str, ep_dir: Path, cfg, approver: str, method: str = "cli",
            scene_ids: list[int] | None = None) -> list[int]:
    """Owner's OK: issue and consume one exact authorization per clip."""
    from .action_authorization import ActionAuthorizationStore, HumanPrincipal
    from .route_binding import TOOL_ID, build_native_binding, consume_native_binding

    queue = load(ep_dir)
    rows = [r for r in (queue or {"scenes": []})["scenes"] if r["status"] == "REGISTERED"
            and (scene_ids is None or r["scene_id"] in scene_ids)]
    if not rows:
        raise ValueError("nenhum clipe aguardando aprovação")
    subject = re.sub(r"[^A-Za-z0-9_.:-]+", "-", approver.strip()).strip("-")
    if not subject:
        raise ValueError("informe quem aprova")
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    scenes = {scene["id"]: scene for scene in board["cenas"]}
    registry, store = registry_from_config(cfg), ActionAuthorizationStore(state)
    principal = HumanPrincipal(subject, method, datetime.now(timezone.utc))
    done = []
    for row in rows:
        scene = scenes[row["scene_id"]]
        args = (scene, _request(ep_id, scene["id"]), registry, ep_dir, row["native_clip"])
        extra = {"available": ["reference_image"]}
        binding = build_native_binding(*args, **extra)
        if binding["status"] != "READY_FOR_HUMAN_REVIEW":
            raise ValueError(f"cena {scene['id']}: rota não é mais elegível")
        grant = store.issue(episode_id=ep_dir.name, tool_id=TOOL_ID, target=binding["target"],
                            payload=binding["payload"], principal=principal)
        used = consume_native_binding(store, grant.authorization_id, *args, **extra)
        row.update(status="AUTHORIZED", authorization_id=used["authorization_id"],
                   binding_sha256=used["binding_sha256"], scene_sha256=canonical_sha256(scene))
        _save(ep_dir, queue)
        done.append(scene["id"])
    return done


def reject(ep_dir: Path, scene_ids: list[int] | None = None) -> list[int]:
    """Send clips back to the still-image route without deleting them."""
    queue, done = load(ep_dir), []
    for row in (queue or {"scenes": []})["scenes"]:
        if row["status"] in ("REGISTERED", "AUTHORIZED") and (scene_ids is None or row["scene_id"] in scene_ids):
            row.update(status="LOCAL", reason="clipe recusado na revisão")
            done.append(row["scene_id"])
    if not done:
        raise ValueError("nenhum clipe para recusar")
    _save(ep_dir, queue)
    return done


def overlay(board: dict, ep_dir: Path) -> dict:
    """Board used for rendering: authorized clips only, re-verified every time."""
    queue = load(ep_dir)
    if queue is None:
        return board
    clips = {r["scene_id"]: r for r in queue["scenes"] if r["status"] == "AUTHORIZED"}
    scenes = []
    for scene in board["cenas"]:
        row = clips.get(scene["id"])
        if row:
            path = ep_dir / row["native_clip"]
            if (row["scene_sha256"] != canonical_sha256(scene) or not path.is_file()
                    or sha256_file(path) != row["video_sha256"]):
                raise StageResult("BLOCKED", f"clipe autorizado da cena {scene['id']} mudou; revise de novo")
            scene = {**scene, "native_clip": row["native_clip"]}
        scenes.append(scene)
    return {**board, "cenas": scenes}


def signal(cfg, ep_dir: Path) -> str:
    """Changes when a return arrives or the owner decides, so the autopilot wakes up."""
    if not enabled(cfg):
        return ""
    folder = str(cfg.get_path("gpu_video.pasta_retorno", "") or "").strip()
    inbox = Path(folder) if folder else cfg.workspace / "gpu" / "retorno"
    queue = load(ep_dir) or {"scenes": []}
    parts = []
    for row in queue["scenes"]:
        package = inbox / f"{row.get('request_id', '-')}-RETURN.zip"
        info = package.stat() if package.is_file() else None
        parts.append([row["scene_id"], row["status"], info and [info.st_size, info.st_mtime_ns]])
    return json.dumps(parts)
