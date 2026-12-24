"""Etapas IMAGENS, NARRACAO e RENDER (ffmpeg), legendas e thumbnail.

Provedores plugáveis, todos locais por padrão:
- imagens: placeholder (teste), externo (você gera em qualquer ferramenta e solta os arquivos), a1111 (API do
  Automatic1111/Forge rodando na sua máquina).
- narração: silencio (teste/tempo), externo (seus arquivos de áudio), piper (TTS local, se instalado),
  edge (pacote edge-tts; o texto é enviado a um serviço online — leia os termos antes de monetizar).
Cada cena tem SEU áudio → o vídeo e as legendas ficam sincronizados por construção.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from datetime import datetime, timezone
from pathlib import Path

from .assets import Manifest
from .budget import Budget
from .tts_providers import NEW_PROVIDERS, PROVIDERS, effective_identity
from .obs import StageResult
from .state import State, sha256_file, sha256_text
from .voice_authority import AudioStream, MAX_CHARON_AUDIO_BYTES, charon_wav_frames, read_charon_audio
from .storyboard import SUPPORTED_MOTIONS

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")
# A cota gratuita limita pedidos por minuto; o valor é conservador, não medido na conta.
FREE_CHARON_INTERVAL_S = 20
AUD_EXT = (".wav", ".mp3", ".m4a", ".ogg")


def require_ffmpeg() -> None:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise StageResult("BLOCKED", "ffmpeg/ffprobe não encontrados no PATH (veja README > Requisitos)")


def run(cmd: list[str], *, timeout_seconds: int | None = None) -> None:
    options = {} if timeout_seconds is None else {"timeout": timeout_seconds}
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, **options)
    except subprocess.TimeoutExpired as exc:
        raise StageResult("BLOCKED", "render command exceeded configured timeout") from exc
    if proc.returncode != 0:
        tail = (proc.stderr or "")[-600:]
        raise RuntimeError(f"comando falhou ({cmd[0]}): {tail}")


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=noprint_wrappers=1:nokey=1", str(path)], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError as exc:
        raise RuntimeError(f"não consegui medir a duração de {path.name}") from exc


def probe_video(path: Path) -> dict:
    """Inspeciona o artefato final; não considera sucesso apenas o exit code do renderer."""
    if not path.is_file() or path.stat().st_size <= 0:
        raise RuntimeError(f"vídeo final ausente ou vazio: {path.name}")
    require_ffmpeg()
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height", "-of", "json", str(path)],
        capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe não validou {path.name}: {(proc.stderr or '')[-400:]}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams", [])
    video = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise RuntimeError("vídeo final precisa conter ao menos uma stream de vídeo e uma de áudio")
    duration = float((data.get("format") or {}).get("duration") or 0)
    if duration <= 0:
        raise RuntimeError("duração do vídeo final inválida")
    return {
        "valid": True, "size_bytes": path.stat().st_size, "duration_seconds": round(duration, 3),
        "video": {"codec": video.get("codec_name"), "width": video.get("width"), "height": video.get("height")},
        "audio": {"codec": audio.get("codec_name")},
        "subtitle_streams": sum(1 for stream in streams if stream.get("codec_type") == "subtitle"),
    }


def scene_name(scene_id: int) -> str:
    return f"cena_{scene_id:03d}"


def _find(folder: Path, stem: str, exts: tuple[str, ...]) -> Path | None:
    for ext in exts:
        p = folder / f"{stem}{ext}"
        if p.exists():
            return p
    return None


# ------------------------------------------------------------------ imagens
def make_images(board: dict, ep_dir: Path, cfg, allow_paid: bool = False,
                scene_ids: list[int] | None = None) -> dict:
    folder = ep_dir / "imagens"
    folder.mkdir(parents=True, exist_ok=True)
    provider = cfg.get_path("imagens.provedor", "placeholder")
    manifest = [{"arquivo": scene_name(s["id"]) + ".png", "plano": s["plano"], "seed": s["seed"],
                 "prompt": s["prompt_imagem"]} for s in board["cenas"] if "native_clip" not in s]
    (folder / "prompts.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    w, h = int(cfg.get_path("video.largura")), int(cfg.get_path("video.altura"))
    made, reused = 0, 0
    missing = []
    files = Manifest(folder)
    all_scenes = board["cenas"]
    available_ids = {int(scene["id"]) for scene in all_scenes}
    selected_ids = None if scene_ids is None else {int(scene_id) for scene_id in scene_ids}
    if selected_ids is not None:
        unknown = sorted(selected_ids - available_ids)
        if unknown:
            raise StageResult("BLOCKED", f"cenas solicitadas inexistentes no storyboard: {unknown}")
        if not selected_ids:
            raise StageResult("BLOCKED", "nenhuma cena selecionada para geração de imagens")
    selected_scenes = all_scenes if selected_ids is None else [
        scene for scene in all_scenes if int(scene["id"]) in selected_ids
    ]

    native_scenes = [sc for sc in selected_scenes if "native_clip" in sc]
    for sc in native_scenes:
        if not cfg.get_path("video.continuous_shot_clock", False) or any(
            k in sc for k in ("layered_motion", "character_motion", "character_rigging", "multi_character_rigging")
        ):
            raise StageResult("BLOCKED", "native clip requires continuous clock and exclusive visual mode")
        from .native_clip import stage_native_clip
        with tempfile.TemporaryDirectory(prefix="biblr-native-preflight-") as staging:
            try:
                stage_native_clip(ep_dir, sc["native_clip"], Path(staging) / "native.mp4")
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                raise StageResult("BLOCKED", f"invalid native clip: {scene_name(sc['id'])}") from exc
    selected_scenes = [sc for sc in selected_scenes if "native_clip" not in sc]

    if provider not in ("placeholder", "externo", "a1111", "cloudflare"):
        raise StageResult("BLOCKED", f"provedor de imagens desconhecido: '{provider}'")

    jobs = []
    for sc in selected_scenes:
        stem = scene_name(sc["id"])
        key = sha256_text(provider, sc["prompt_imagem"], str(sc["seed"]), f"{w}x{h}",
                          str(cfg.get_path("imagens.cloudflare_model", "")) if provider == "cloudflare" else
                          # Changing the local model, size or steps makes a different picture.
                          "|".join(str(cfg.get_path(f"imagens.{k}", "")) for k in (
                              "a1111_modelo", "a1111_largura", "a1111_altura", "passos"))
                          if provider == "a1111" else "")
        found = _find(folder, stem, IMG_EXT)
        if found and files.reusable(stem, found, key):
            reused += 1
            continue
        if provider == "placeholder":
            _placeholder(folder / f"{stem}.png", w, h, f"Cena {sc['id']} - {sc['plano']}")
            files.record(stem, folder / f"{stem}.png", key, generated=True)
            made += 1
        elif provider == "a1111":
            from .frame_inspector import inspect
            # One redraw with another seed when the inspector finds a defect.
            for attempt in range(2):
                drawn = {**sc, "seed": sc["seed"] + 1000 * attempt}
                _a1111(folder / f"{stem}.png", drawn, cfg)
                seen = inspect(folder / f"{stem}.png", sc, cfg)
                made += 1
                if seen["status"] != "FAIL":
                    break
            (folder / f"{stem}.png.json").write_text(json.dumps({
                "provider": "local_a1111", "model": str(cfg.get_path("imagens.a1111_modelo", "") or "NAO_INFORMADO"),
                "license": str(cfg.get_path("imagens.a1111_licenca", "") or "NAO_REGISTRADA"),
                "seed": drawn["seed"], "tentativas": attempt + 1, "inspecao": seen, "prompt_sha256": sha256_text(sc["prompt_imagem"]),
                "image_sha256": sha256_file(folder / f"{stem}.png"),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            files.record(stem, folder / f"{stem}.png", key, generated=True)
        elif provider == "cloudflare":
            jobs.append((stem, sc, key))
        else:
            missing.append(f"{stem}.png")

    if provider == "cloudflare" and jobs:
        if not allow_paid:
            raise StageResult("BLOCKED", f"Cloudflare preparado: {len(jobs)} imagem(ns) pendente(s). "
                                         "Nenhuma chamada foi feita. Autorize explicitamente com --images-live.")
        max_episode = int(cfg.get_path("imagens.cloudflare_max_calls_episode", 3))
        max_day = int(cfg.get_path("imagens.cloudflare_max_calls_day", 3))
        if not 1 <= max_episode <= 20 or not 1 <= max_day <= 20:
            raise StageResult("BLOCKED", "limites Cloudflare inválidos: use valores entre 1 e 20 chamadas")
        account = _secret_from_config(cfg, "imagens.cloudflare_account_id_env", "CLOUDFLARE_ACCOUNT_ID")
        token = _secret_from_config(cfg, "imagens.cloudflare_api_token_env", "CLOUDFLARE_API_TOKEN")
        if not account or not token:
            raise StageResult("BLOCKED", "credenciais Cloudflare ausentes. Configure CLOUDFLARE_ACCOUNT_ID e "
                                         "CLOUDFLARE_API_TOKEN no .env; nenhuma chamada foi feita.")
        out_w = int(cfg.get_path("imagens.cloudflare_width", 1024))
        out_h = int(cfg.get_path("imagens.cloudflare_height", 576))
        if not (256 <= out_w <= 1920 and 256 <= out_h <= 1920 and out_w % 16 == 0 and out_h % 16 == 0):
            raise StageResult("BLOCKED", "dimensões Cloudflare devem ficar entre 256 e 1920 e ser múltiplas de 16")
        ledger = _cloudflare_usage_path(cfg)
        used = _read_cloudflare_daily_usage(ledger)
        episode_ledger = ep_dir / "cloudflare-image-usage.json"
        episode_used = _read_cloudflare_episode_usage(episode_ledger)
        episode_remaining = max_episode - episode_used
        day_remaining = max_day - used
        if episode_remaining <= 0:
            raise StageResult("BLOCKED", f"limite por episódio Cloudflare atingido ({episode_used}/{max_episode}).")
        if day_remaining <= 0:
            raise StageResult("BLOCKED", f"limite diário local Cloudflare atingido ({used}/{max_day}); "
                                         "aguarde a próxima data UTC.")
        batch = jobs[:min(len(jobs), episode_remaining, day_remaining)]
        # Reserve before network calls: interruption/failure cannot accidentally overspend on a retry.
        _write_cloudflare_daily_usage(ledger, used + len(batch))
        _write_cloudflare_daily_usage(episode_ledger, episode_used + len(batch))
        model = str(cfg.get_path("imagens.cloudflare_model", "@cf/black-forest-labs/flux-2-klein-4b"))
        for stem, sc, key in batch:
            target = folder / f"{stem}.jpg"
            tmp = target.with_suffix(".jpg.tmp")
            try:
                image_bytes = _cloudflare_generate(
                    account, token, model,
                    _cloudflare_prompt(sc, cfg), out_w, out_h, int(sc.get("seed", 0))
                )
                _validate_generated_image(image_bytes)
                tmp.write_bytes(image_bytes)
                tmp.replace(target)
                files.record(stem, target, key, generated=True)
                sidecar = {
                    "provider": "cloudflare_workers_ai", "model": model,
                    "width": out_w, "height": out_h, "seed": int(sc.get("seed", 0)),
                    "prompt_sha256": sha256_text(_cloudflare_prompt(sc, cfg)),
                    "image_sha256": sha256_file(target), "generated_at": datetime.now(timezone.utc).isoformat(),
                }
                target.with_suffix(".jpg.json").write_text(
                    json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")
                made += 1
            except Exception as exc:
                tmp.unlink(missing_ok=True)
                raise StageResult("FAIL", f"Cloudflare falhou ao gerar {stem}: {exc}. "
                                  "A reserva diária foi mantida por segurança; verifique o painel antes de tentar novamente.") from exc

        if len(batch) < len(jobs):
            raise StageResult("BLOCKED", f"Lote Cloudflare concluído: {made} imagem(ns) gerada(s), "
                                         f"{reused} reaproveitada(s). Restam {len(jobs) - len(batch)} imagem(ns); "
                                         "aguarde a renovação do limite diário UTC e execute novamente. "
                                         "As imagens concluídas serão reaproveitadas pelo cache.")
    if missing:
        raise StageResult("BLOCKED", f"provedor 'externo': gere as imagens a partir de imagens/prompts.json e salve "
                                     f"{len(missing)} arquivo(s) em {folder} (ex.: {missing[0]})")
    return {"provedor": provider, "geradas": made, "reaproveitadas": reused,
            "cenas_selecionadas": [int(scene["id"]) for scene in selected_scenes],
            "manifesto": str(folder / "prompts.json"),
            **({"native_clips": [sc["id"] for sc in native_scenes]} if native_scenes else {})}


def _secret_from_config(cfg, key_path: str, default_env: str) -> str:
    import os
    env_name = str(cfg.get_path(key_path, default_env) or default_env)
    return os.environ.get(env_name, "").strip()


def _cloudflare_usage_path(cfg) -> Path:
    return cfg.workspace / "cloudflare-image-usage.json"


def _read_cloudflare_daily_usage(path: Path) -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return max(0, int(data.get("date") == today and data.get("calls", 0) or 0))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0



def _read_cloudflare_episode_usage(path: Path) -> int:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return max(0, int(data.get("calls", 0)))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0

def _write_cloudflare_daily_usage(path: Path, calls: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"date": datetime.now(timezone.utc).date().isoformat(),
                               "calls": calls}, indent=2), encoding="utf-8")
    tmp.replace(path)


def _cloudflare_prompt(scene: dict, cfg) -> str:
    style = str(cfg.get_path("imagens.estilo", "")).strip()
    prompt = str(scene.get("prompt_imagem", "")).strip()
    return ", ".join(part for part in (prompt, style, "sem texto, sem letras, sem marca d'água") if part)


def _cloudflare_generate(account: str, token: str, model: str, prompt: str,
                         width: int, height: int, seed: int) -> bytes:
    """Call FLUX.2 Klein using Cloudflare's required multipart/form-data REST contract."""
    boundary = "----BiblrCloudflare" + os.urandom(12).hex()
    fields = {"prompt": prompt, "width": str(width), "height": str(height), "seed": str(seed)}
    chunks = []
    for name, value in fields.items():
        chunks.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n"
                       f"{value}\r\n").encode("utf-8"))
    body = b"".join(chunks) + f"--{boundary}--\r\n".encode("ascii")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
    req = urllib.request.Request(
        url, data=body,
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=int(180)) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"erro de conexão: {exc}") from exc
    if not payload.get("success", True):
        raise RuntimeError(json.dumps(payload.get("errors", payload), ensure_ascii=False)[:1200])
    encoded = (payload.get("result") or {}).get("image")
    if not isinstance(encoded, str) or not encoded:
        raise RuntimeError("resposta da API não contém result.image")
    try:
        return base64.b64decode(encoded, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise RuntimeError("imagem Base64 inválida na resposta") from exc


def _validate_generated_image(data: bytes) -> None:
    if not data or not (data.startswith(bytes.fromhex("ffd8ff")) or data.startswith(bytes.fromhex("89504e470d0a1a0a"))):
        raise RuntimeError("resposta não é JPEG/PNG válido")
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
    except ImportError:
        return
    except Exception as exc:
        raise RuntimeError(f"arquivo de imagem corrompido: {exc}") from exc

def _placeholder(path: Path, w: int, h: int, label: str) -> None:
    try:
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (w, h), (59, 47, 47))
        draw = ImageDraw.Draw(img)
        for y in range(h):  # degradê simples
            shade = int(40 + 60 * y / h)
            draw.line([(0, y), (w, y)], fill=(shade + 30, shade + 10, shade))
        draw.text((w // 3, h // 2), label, fill=(240, 220, 180))
        img.save(path)
    except ImportError:
        require_ffmpeg()
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x3b2f2f:s={w}x{h}",
             "-frames:v", "1", str(path)])


def _a1111(path: Path, scene: dict, cfg) -> None:
    url = cfg.get_path("imagens.a1111_url", "http://127.0.0.1:7860").rstrip("/") + "/sdapi/v1/txt2img"
    body = {"prompt": scene["prompt_imagem"], "seed": scene["seed"], "steps": int(cfg.get_path("imagens.passos", 28)),
            "width": int(cfg.get_path("imagens.a1111_largura", 1344)),
            "height": int(cfg.get_path("imagens.a1111_altura", 768)),
            "negative_prompt": "texto, letras, marca d'água, deformado, sangue, violência gráfica, anacronismo"}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=int(cfg.get_path("imagens.a1111_timeout_s", 600))) as resp:
        data = json.loads(resp.read().decode())
    image = base64.b64decode(data["images"][0])
    _validate_generated_image(image)
    path.write_bytes(image)


# ------------------------------------------------------------------ narração
def spoken_for_tts(scene: dict, dictionary: dict) -> str:
    """Texto enviado à VOZ. A legenda continua usando scene['texto'].

    Prioridade: campo `pronuncia` da cena no storyboard.json; senão o dicionário [pronuncia] do TOML
    (palavra inteira, respeitando maiúsculas — nomes bíblicos são o caso comum).
    """
    if str(scene.get("pronuncia") or "").strip():
        return str(scene["pronuncia"]).strip()
    text = scene["texto"]
    if not dictionary:
        return text
    words = sorted(dictionary, key=len, reverse=True)
    pattern = rf"(?<!\w)({'|'.join(map(re.escape, words))})(?!\w)"
    return re.sub(pattern, lambda mt: str(dictionary[mt.group(1)]), text)


DOCUMENTARY_AUDIO_PRESET = "charon-documentary-v1"
DOCUMENTARY_AUDIO_PROFILE_ID = "m-documentario-charon"
DOCUMENTARY_AUDIO_FILTER = (
    "highpass=f=70,"
    "equalizer=f=140:t=o:w=1:g=1.5,"
    "equalizer=f=300:t=o:w=1:g=-1.5,"
    "equalizer=f=3000:t=o:w=1:g=1.5,"
    "acompressor=threshold=0.125:ratio=2.5:attack=15:release=100,"
    "loudnorm=I=-16:TP=-1.5:LRA=11"
)


def _apply_documentary_mastering(source: Path, target: Path) -> None:
    """Create the approved Charon Documentary master without modifying source."""
    run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
        "-af", DOCUMENTARY_AUDIO_FILTER, "-ar", "48000", "-ac", "1",
        "-c:a", "pcm_s24le", "-f", "wav", str(target),
    ])
    if not target.is_file() or target.stat().st_size <= 44:
        raise RuntimeError("FFmpeg não produziu um master Documentary válido")


def _normalize_gemini_wav(source: Path, target: Path, *, speaking_rate: float = 1.0) -> None:
    """Normalize non-Documentary Gemini profiles to the production WAV contract."""
    run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
        *(["-af", f"atempo={speaking_rate}"] if speaking_rate != 1.0 else []),
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", "-f", "wav", str(target),
    ])
    if not target.is_file() or target.stat().st_size <= 44:
        raise RuntimeError("FFmpeg não produziu um WAV normalizado válido")


def _make_paid_tts_narration(board: dict, folder: Path, cfg, texts: dict,
                             files: Manifest, allow_paid: bool, provider: str,
                             *, observer_run_id: str | None = None, budget: Budget | None = None,
                             retry_reviewer: str | None = None) -> dict:
    from . import voices

    profile_id = str(cfg.get_path("narracao.voice_profile", "")).strip()
    if not profile_id:
        raise StageResult("BLOCKED", "narracao.voice_profile não configurado")
    try:
        context = voices.prepare_selected_voice(cfg.voice_library, profile_id, provider)
    except (ValueError, OSError, RuntimeError) as exc:
        raise StageResult("BLOCKED", f"Voice Lab não está pronto: {exc}") from exc

    try:
        max_cost = float(cfg.get_path("narracao.max_cost_usd", 2.0))
        max_calls = int(cfg.get_path("narracao.max_calls", 60))
    except (TypeError, ValueError) as exc:
        raise StageResult("BLOCKED", "limites de TTS inválidos em [narracao]") from exc
    free_charon = voices.is_charon_developer_free(context)
    if not math.isfinite(max_cost) or max_cost < 0 or (max_cost == 0 and not free_charon) or not 1 <= max_calls <= 120:
        raise StageResult("BLOCKED", "narracao.max_cost_usd inválido; zero exige rota Charon Developer Free e max_calls deve ficar entre 1 e 120")
    if free_charon:
        max_cost = 0.0
    if retry_reviewer is not None and (not free_charon or not allow_paid or len(board["cenas"]) != 1
            or retry_reviewer != context.get("charon_authorization", {}).get("reviewer")):
        raise StageResult("BLOCKED", "recuperação exige Charon gratuito, uma cena e o revisor da autorização vigente")

    settings = context["settings"]
    model = str(settings.get("model", ""))
    is_gemini = provider == "gemini"
    spec = PROVIDERS[provider]
    is_wav = spec.extension == ".wav"
    voice_identity = context.get(spec.binding)
    output_format = "wav_pcm_s24le_48000" if is_wav else str(settings.get("output_format", "mp3_44100_128"))
    language_code = "pt-BR" if is_gemini else str(settings.get("language_code", spec.default_language))
    extra_identity = [effective_identity(provider, settings)] if provider in NEW_PROVIDERS else []
    if free_charon:
        extra_identity.append("developer-free")
    preset = DOCUMENTARY_AUDIO_PRESET if is_gemini and profile_id == DOCUMENTARY_AUDIO_PROFILE_ID else "none"
    reference_hash = context["reference_sha256"]
    style = context.get("style", "")
    jobs, reused = [], 0
    completed_artifacts = {}

    for scene in board["cenas"]:
        stem, text = scene_name(scene["id"]), texts[scene["id"]]
        try:
            voices.validate_charon_text(text, context)
        except voices.TTSProductionBlocked as exc:
            raise StageResult("BLOCKED", str(exc)) from None
        input_hash = sha256_text(json.dumps([
            provider, profile_id, voice_identity, model, output_format,
            language_code, style, text, preset, reference_hash, *extra_identity,
        ], ensure_ascii=False, separators=(",", ":")))
        entry = files.data.get(stem, {})
        if entry.get("gerado") is True and isinstance(entry.get("entrada"), str):
            try:
                prior, recorded_digest = _render_audio_source(files, stem, "")
                prior_size = prior.stat().st_size
            except (StageResult, OSError):
                prior_size = None
            if prior_size is not None and profile_id == voices.CHARON_PROFILE and prior_size > MAX_CHARON_AUDIO_BYTES:
                raise StageResult("BLOCKED", f"áudio Charon em cache excedeu o limite da {stem}")
            try:
                intact = prior_size is not None and prior.is_file() and recorded_digest == sha256_file(prior)
            except OSError:
                intact = False
            if intact:
                if profile_id == voices.CHARON_PROFILE:
                    try:
                        cached_audio, _ = read_charon_audio(AudioStream(prior.open("rb"), "audio/wav"))
                        charon_wav_frames(cached_audio)
                    except (OSError, ValueError) as exc:
                        raise StageResult("BLOCKED", f"áudio Charon em cache inválido da {stem}") from exc
                if entry["entrada"] == input_hash and prior.suffix == spec.extension:
                    reused += 1
                    continue
                completed_artifacts[stem] = entry["entrada"]
        try:
            estimate = voices.estimate_selected_voice_cost(text, context)
        except (TypeError, ValueError) as exc:
            raise StageResult("BLOCKED", f"estimativa de custo {provider} inválida: {exc}") from exc
        if not math.isfinite(estimate) or estimate < 0:
            raise StageResult("BLOCKED", f"estimativa de custo {provider} inválida")
        jobs.append({"stem": stem, "text": text, "input_hash": input_hash, "estimate": estimate})

    estimated_total = sum(job["estimate"] for job in jobs)
    def microusd(value: float, rounding) -> int:
        return int((Decimal(str(value)) * 1_000_000).to_integral_value(rounding=rounding))

    ceiling = microusd(max_cost, ROUND_FLOOR)
    costs = [(job["stem"], job["input_hash"], microusd(job["estimate"], ROUND_CEILING)) for job in jobs]
    if max(ceiling, sum(cost for _, _, cost in costs)) >= 2**63:
        raise StageResult("BLOCKED", "estimativa ou teto de TTS excede o formato do orçamento")
    status, reason = "RESERVED", None
    if len(jobs) > max_calls:
        status, reason = "BLOCKED", f"TTS exigiria {len(jobs)} chamadas; limite por episódio: {max_calls}"
    elif not math.isfinite(estimated_total) or estimated_total > max_cost:
        status, reason = "BLOCKED", "estimativa de TTS excede teto do episódio"
    elif not jobs:
        status = "PASS"
    elif not allow_paid:
        status, reason = "DRY_RUN", f"{provider} preparado: {len(jobs)} chamadas, estimativa US${estimated_total:.4f}. Confirme com --tts-live"
    elif profile_id != voices.CHARON_PROFILE and spec.key_env and not context.get("api_key"):
        env_name = context.get("api_key_env") or spec.key_env
        status, reason = "BLOCKED", f"variável {env_name} ausente"

    state = State(cfg.workspace / "estado.sqlite3")
    tariff = None
    retry_check = None
    if retry_reviewer is not None and jobs:
        require_ffmpeg()
        from .voice_authority import get_authority
        retry_check = get_authority().charon_operation_status
    if provider == "fish" and jobs:
        try:
            with voices.current_voice(context) as current:
                tariff = voices.fish_tariff(current["settings"])
                if any(voices.estimate_selected_voice_cost(job["text"], current) != job["estimate"] for job in jobs):
                    raise ValueError("tarifa Fish mudou durante o planejamento")
                execution_id, status, reason = state.plan_tts(
                    folder.parent.name, provider, observer_run_id, costs, ceiling, status, reason,
                    model=model, tariff=tariff, completed_artifacts=completed_artifacts,
                    validate_tariff=lambda: voices.confirm_fish_tariff(current, tariff),
                )
        except (ValueError, RuntimeError, OSError) as exc:
            raise StageResult("BLOCKED", f"reserva Fish bloqueada: {exc}") from None
        context["reserved_tariff"] = tariff
    else:
        execution_id, status, reason = state.plan_tts(
            folder.parent.name, provider, observer_run_id, costs, ceiling, status, reason, model=model,
            completed_artifacts=completed_artifacts, retry_reviewer=retry_reviewer, retry_check=retry_check,
        )
    if status in ("BLOCKED", "DRY_RUN"):
        raise StageResult("BLOCKED", f"{reason}; nenhuma chamada foi feita (TTS {execution_id})")

    try:
        if jobs:
            require_ffmpeg()
        made = _render_tts_jobs(jobs, folder, Manifest(folder), provider, context, profile_id,
                                model, voice_identity, output_format, language_code, preset,
                                state, execution_id, budget, retry_reviewed=retry_reviewer is not None,
                                interval=FREE_CHARON_INTERVAL_S if free_charon else 0)
    except BaseException as exc:
        final_status = exc.status if isinstance(exc, StageResult) else (
            "CANCELLED" if isinstance(exc, KeyboardInterrupt) else "FAIL"
        )
        state.finish_tts(execution_id, final_status, "execução interrompida antes da conclusão")
        raise
    else:
        state.finish_tts(execution_id, "PASS", None)

    return {"provedor": provider, "perfil": profile_id, "geradas": made,
            "reaproveitadas": reused, "chamadas": len(jobs), "tts_execution_id": execution_id,
            "custo_estimado_usd": round(estimated_total, 6), "custo_confirmado": False,
            "audio_preset": preset}


def _render_tts_jobs(jobs, folder, files, provider, context, profile_id,
                     model, voice_identity, output_format, language_code, preset,
                     state, execution_id, budget: Budget | None, *, retry_reviewed: bool = False,
                     interval: float = 0) -> int:
    from . import voices

    spec = PROVIDERS[provider]
    is_wav = spec.extension == ".wav"
    reference_hash = context["reference_sha256"]
    made = 0
    for number, job in enumerate(jobs):
        if interval and number:
            time.sleep(interval)
        if budget is not None:
            budget.check_time()
        ext = spec.extension
        target = folder / f"{job['stem']}{ext}"
        tmp = target.with_suffix(target.suffix + ".tmp")
        raw_target = folder / f"{job['stem']}.source.wav" if is_wav else None
        raw_tmp = raw_target.with_suffix(raw_target.suffix + ".tmp") if raw_target else None
        try:
            state.mark_tts_job(execution_id, job["stem"], "RESERVED", "STARTED")
            try:
                started = time.monotonic()
                dispatch_context = context
                if profile_id == voices.CHARON_PROFILE:
                    operation_id = sha256_text(folder.parent.name, job["stem"], job["input_hash"])
                    if retry_reviewed:
                        operation_id = sha256_text(operation_id, "reviewed-retry-v1")
                    dispatch_context = {**context, "charon_operation_id": operation_id}
                audio, mime = voices.synthesize_selected_voice(job["text"], dispatch_context)
                if profile_id == voices.CHARON_PROFILE:
                    read_charon_audio((audio, mime))
                    if mime == "audio/wav" or audio.startswith(b"RIFF"):
                        charon_frames, charon_rate = charon_wav_frames(audio)
                    else:
                        if len(audio) % 2 or len(audio) + 44 > MAX_CHARON_AUDIO_BYTES:
                            raise ValueError("PCM Charon tem quadro incompleto ou excede o limite do WAV")
                        charon_frames, charon_rate = len(audio) // 2, 24_000
                latency_ms = round((time.monotonic() - started) * 1000)
            except voices.TTSProductionBlocked as exc:
                state.mark_tts_job(execution_id, job["stem"], "STARTED", "RELEASED")
                raise StageResult("BLOCKED", str(exc)) from None
            except Exception:
                # Provider responses and exceptions can echo credentials or request data.
                raise StageResult("FAIL", f"falha no provedor TTS {provider}") from None
            state.mark_tts_job(execution_id, job["stem"], "STARTED", "COMMITTED")
            if not isinstance(audio, bytes) or not audio:
                raise RuntimeError(f"{provider} retornou áudio vazio ou inválido")
            if is_wav:
                if provider == "gemini":
                    voices._write_gemini_wav(audio, raw_tmp)
                else:
                    if mime != "audio/wav" or not audio.startswith(b"RIFF"):
                        raise RuntimeError(f"{provider} retornou áudio fora do contrato WAV")
                    raw_tmp.write_bytes(audio)
                voices._validate_wav(raw_tmp)
                if profile_id == voices.CHARON_PROFILE:
                    if charon_frames * 144_000 > (MAX_CHARON_AUDIO_BYTES - 44) * charon_rate:
                        raise ValueError("áudio Charon excederia o limite na normalização")
                if preset == DOCUMENTARY_AUDIO_PRESET:
                    _apply_documentary_mastering(raw_tmp, tmp)
                elif provider == "google_cloud":
                    _normalize_gemini_wav(raw_tmp, tmp, speaking_rate=context["settings"].get("speaking_rate", 1.0))
                else:
                    _normalize_gemini_wav(raw_tmp, tmp)
                if profile_id == voices.CHARON_PROFILE:
                    if tmp.stat().st_size > MAX_CHARON_AUDIO_BYTES:
                        raise ValueError("master Charon excedeu o limite de áudio")
                    master, _ = read_charon_audio(AudioStream(tmp.open("rb"), "audio/wav"))
                    master_frames, master_rate = charon_wav_frames(master)
                    if abs(master_frames * charon_rate - charon_frames * master_rate) * 50 > master_rate * charon_rate:
                        raise ValueError("duração do master Charon diverge da origem")
                voices._validate_wav(tmp)
                if probe_duration(tmp) <= 0:
                    raise RuntimeError("Gemini/FFmpeg produziu master sem duração válida")
            else:
                tmp.write_bytes(audio)
                if probe_duration(tmp) <= 0:
                    raise RuntimeError("ElevenLabs retornou áudio sem duração válida")
            # Render searches the supported extensions in order. Archive older
            # alternatives too, so a provider switch cannot render a stale WAV.
            for suffix in AUD_EXT:
                prior = folder / f"{job['stem']}{suffix}"
                if prior.exists():
                    files._archive(prior)
                prior_sidecar = prior.with_suffix(prior.suffix + ".json")
                if prior_sidecar.exists():
                    files._archive(prior_sidecar)
            previous_source = folder / f"{job['stem']}.source.wav"
            if previous_source.exists():
                files._archive(previous_source)
            if raw_tmp:
                raw_tmp.replace(raw_target)
            tmp.replace(target)
        except BaseException:
            tmp.unlink(missing_ok=True)
            if raw_tmp:
                raw_tmp.unlink(missing_ok=True)
            raise

        sidecar = {
            "provider": provider, "profile_id": profile_id,
            spec.binding: voice_identity,
            "model": model, "output_format": output_format, "language_code": language_code,
            "reference_sha256": reference_hash, "input_sha256": job["input_hash"],
            "tts_execution_id": execution_id,
            "text_sha256": sha256_text(job["text"]), "audio_sha256": sha256_file(target),
            "mime_type": "audio/wav" if is_wav else "audio/mpeg",
            "latency_ms": latency_ms, "effective_cost_usd": None,
            "estimated_cost_usd": round(job["estimate"], 6), "cost_confirmed": False,
            "audio_preset": preset,
            "source_audio": raw_target.name if raw_target else None,
            "source_audio_sha256": sha256_file(raw_target) if raw_target else None,
        }
        if provider in NEW_PROVIDERS:
            sidecar["provider_settings"] = effective_identity(provider, context["settings"])
        target.with_suffix(target.suffix + ".json").write_text(
            json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")
        files.record(job["stem"], target, job["input_hash"], generated=True)
        made += 1

    return made


def _make_elevenlabs_narration(board: dict, folder: Path, cfg, texts: dict,
                               files: Manifest, allow_paid: bool) -> dict:
    """Compatibility wrapper retained for existing integrations and tests."""
    return _make_paid_tts_narration(board, folder, cfg, texts, files, allow_paid, "elevenlabs")


def make_narration(board: dict, ep_dir: Path, cfg, allow_paid: bool = False,
                   *, observer_run_id: str | None = None, budget: Budget | None = None,
                   retry_reviewer: str | None = None) -> dict:
    folder = ep_dir / "audio"
    folder.mkdir(parents=True, exist_ok=True)
    provider = cfg.get_path("narracao.provedor", "silencio")
    wpm = float(cfg.get_path("video.palavras_por_minuto", 140))
    dictionary = cfg.get_path("pronuncia", {}) or {}
    made, reused, missing = 0, 0, []
    if retry_reviewer is not None and provider != "gemini":
        raise StageResult("BLOCKED", "recuperação exclusiva para Charon Developer Free")
    if provider not in ("silencio", "piper", "edge", "externo", "kokoro", *PROVIDERS):
        raise StageResult("BLOCKED", f"provedor de narração desconhecido: '{provider}'")
    exe = {"piper": "piper", "edge": "edge-tts"}.get(provider)
    if exe and not shutil.which(exe):
        raise StageResult("BLOCKED", f"provedor '{provider}' escolhido mas o executável '{exe}' não está no PATH")
    texts = {sc["id"]: spoken_for_tts(sc, dictionary) for sc in board["cenas"]}
    ext = PROVIDERS[provider].extension if provider in PROVIDERS else (".mp3" if provider == "edge" else ".wav")
    (folder / "textos.json").write_text(json.dumps(
        [{"arquivo": scene_name(s["id"]) + ext, "texto": texts[s["id"]]} for s in board["cenas"]],
        ensure_ascii=False, indent=2), encoding="utf-8")
    files = Manifest(folder)
    if provider in PROVIDERS:
        return _make_paid_tts_narration(board, folder, cfg, texts, files, allow_paid, provider,
                                         observer_run_id=observer_run_id, budget=budget, retry_reviewer=retry_reviewer)

    kokoro = engine = None
    if provider == "kokoro":
        from . import local_tts
        try:
            kokoro = local_tts.options(cfg, board.get("tom"))
        except local_tts.LocalVoiceUnavailable as exc:
            raise StageResult("BLOCKED", str(exc)) from None
    voice = local_tts.identity(kokoro) if kokoro else {"piper": cfg.get_path("narracao.piper_modelo", ""),
             "edge": cfg.get_path("narracao.edge_voz", "pt-BR-AntonioNeural")}.get(provider, "")
    for sc in board["cenas"]:
        stem, text = scene_name(sc["id"]), texts[sc["id"]]
        key = sha256_text(provider, str(voice), text, str(wpm) if provider == "silencio" else "")
        found = _find(folder, stem, AUD_EXT)
        if found and files.reusable(stem, found, key):
            reused += 1
            continue
        target = folder / f"{stem}.{'mp3' if provider == 'edge' else 'wav'}"
        if provider == "silencio":
            require_ffmpeg()
            dur = max(1.0, len(text.split()) / wpm * 60)
            run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                 "-t", f"{dur:.2f}", str(target)])
        elif provider == "piper":
            proc = subprocess.run(["piper", "--model", voice, "--output_file", str(target)],
                                  input=text, text=True, encoding="utf-8", capture_output=True)
            if proc.returncode != 0:
                target.unlink(missing_ok=True)
                raise RuntimeError(f"piper falhou: {proc.stderr[-300:]}")
        elif provider == "kokoro":
            if budget is not None:
                budget.check_time()
            try:
                engine = engine or local_tts.prepare(kokoro)
            except local_tts.LocalVoiceUnavailable as exc:
                raise StageResult("BLOCKED", str(exc)) from None
            local_tts.synthesize(text, target, kokoro, engine)
            target.with_suffix(".wav.json").write_text(json.dumps({
                "provider": "kokoro_local", "model": "kokoro-v1.0", "voice": kokoro["voice"],
                "license": local_tts.LICENSE, "audio_sha256": sha256_file(target),
                "text_sha256": sha256_text(text), "estimated_cost_usd": 0.0,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        elif provider == "edge":
            try:
                run(["edge-tts", "--voice", str(voice), f"--text={text}", "--write-media", str(target)])
            except RuntimeError:
                target.unlink(missing_ok=True)  # não deixar áudio pela metade
                raise
        else:
            missing.append(f"{stem}.wav")
            continue
        files.record(stem, target, key, generated=True)
        made += 1
    if missing:
        raise StageResult("BLOCKED", f"provedor 'externo': grave/gere a narração a partir de audio/textos.json e salve "
                                     f"{len(missing)} arquivo(s) em {folder} (ex.: {missing[0]})")
    return {"provedor": provider, "geradas": made, "reaproveitadas": reused}


# ------------------------------------------------------------------ legendas
def _fmt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def caption_chunks(words: list[str], max_words: int) -> list[list[str]]:
    """Captions follow sentences and split evenly, so no word flashes alone on screen."""
    sentences, current = [], []
    for word in words:
        current.append(word)
        if word.rstrip("\"'”’)»")[-1:] in tuple(".!?…"):
            sentences.append(current)
            current = []
    if current:
        sentences.append(current)
    merged: list[list[str]] = []
    for sentence in sentences:
        if merged and min(len(sentence), len(merged[-1])) < 4 and len(sentence) + len(merged[-1]) <= max_words:
            merged[-1] = merged[-1] + sentence
        else:
            merged.append(sentence)
    chunks = []
    for sentence in merged:
        parts, start = math.ceil(len(sentence) / max_words), 0
        for part in range(1, parts + 1):
            end = round(len(sentence) * part / parts)
            if part < parts:  # prefer a pause near the even split
                near = [i for i in (end, end - 1, end + 1, end - 2, end + 2)
                        if start < i <= start + max_words and len(sentence) - i <= (parts - part) * max_words
                        and sentence[i - 1][-1:] in tuple(",;:—")]
                end = near[0] if near else end
            chunks.append(sentence[start:end])
            start = end
    return chunks


def build_srt(scenes_with_duration: list[tuple[str, float]], max_words: int = 12) -> str:
    """Legenda determinística: o tempo de cada bloco é proporcional às palavras dentro da cena."""
    out, idx, t = [], 1, 0.0
    for text, dur in scenes_with_duration:
        words = text.split()
        chunks = caption_chunks(words, max_words) or [[""]]
        total = sum(len(c) for c in chunks) or 1
        for chunk in chunks:
            seg = dur * len(chunk) / total
            out.append(f"{idx}\n{_fmt_ts(t)} --> {_fmt_ts(t + seg)}\n{' '.join(chunk)}\n")
            idx, t = idx + 1, t + seg
    return "\n".join(out)


# ------------------------------------------------------------------ render
WHOLE_ZOOM = 1.08


def _whole_picture_filter(motion: str, frames: int, w: int, h: int, fps: int, color: str) -> str:
    """A imagem inteira sobre cor lisa. A aproximação é lenta e termina antes de cortar a borda."""
    known = motion[:-7] if motion.endswith("_smooth") else motion
    if known not in SUPPORTED_MOTIONS and known != "fixo":
        raise ValueError(f"movimento de câmera não suportado: {motion}")
    d, still = max(frames, 1), known in ("static", "fixo")
    inner = 1 if still else WHOLE_ZOOM
    t = f"(on/{max(d - 1, 1)})"
    if motion.endswith("_smooth"):
        t = f"({t}*{t}*(3-2*{t}))"
    zoom = "1" if still else f"{WHOLE_ZOOM}-{WHOLE_ZOOM - 1:.2f}*{t}" if known.startswith("zoom_out") else f"1+{WHOLE_ZOOM - 1:.2f}*{t}"
    box = f"{int(w * 2 / inner) // 2 * 2}:{int(h * 2 / inner) // 2 * 2}"
    return (f"scale={box}:force_original_aspect_ratio=decrease,pad={w * 2}:{h * 2}:(ow-iw)/2:(oh-ih)/2:color={color},"
            f"setsar=1,zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={d}:s={w}x{h}:fps={fps},format=yuv420p")


def _motion_filter(motion: str, frames: int, w: int, h: int, fps: int) -> str:
    d = max(frames, 1)
    # Legacy workspaces used the Portuguese alias "fixo" for a static camera.
    if motion == "fixo":
        motion = "static"
    smooth = motion.endswith("_smooth")
    if smooth:
        motion = motion[:-7]
        if motion not in {"zoom_in", "zoom_out", "zoom_in_slow", "zoom_out_slow", "pan_left", "pan_right", "tilt_up"}:
            raise ValueError("unsupported smooth camera motion")
    if motion not in SUPPORTED_MOTIONS:
        raise ValueError(f"movimento de câmera não suportado: {motion}")
    center = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    zooms = {
        "zoom_in": f"z='1+0.15*on/{d}':{center}",
        "zoom_in_slow": f"z='1+0.08*on/{d}':{center}",
        "zoom_out": f"z='1.15-0.15*on/{d}':{center}",
        "zoom_out_slow": f"z='1.08-0.08*on/{d}':{center}",
        "pan_right": f"z='1.12':x='(iw-iw/zoom)*on/{d}':y='ih/2-(ih/zoom/2)'",
        "pan_left": f"z='1.12':x='(iw-iw/zoom)*(1-on/{d})':y='ih/2-(ih/zoom/2)'",
        "static": f"z='1':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        "tilt_up": f"z='1.12':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*(1-on/{d})'",
    }
    pre = f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2}"
    if motion == "dutch":
        pre += ",rotate=4*PI/180:fillcolor=black"
        z = f"z='1.18+0.04*on/{d}':{center}"
    else:
        z = zooms[motion]
    if smooth:
        t = f"(on/{max(d-1,1)})"
        z = z.replace(f"on/{d}", f"({t}*{t}*(3-2*{t}))")
    return f"{pre},zoompan={z}:d={d}:s={w}x{h}:fps={fps},format=yuv420p"


def _render_audio_source(manifest: Manifest, stem: str, provider: str) -> tuple[Path, str]:
    entry = manifest.data.get(stem)
    if entry is None:
        if manifest.path.exists() or provider in PROVIDERS:
            raise StageResult("BLOCKED", f"manifesto sem áudio validado da {stem}")
        # Legacy local render workspaces can contain a single untracked audio.
        matches = [manifest.folder / (stem + suffix) for suffix in AUD_EXT
                   if (manifest.folder / (stem + suffix)).is_file()]
        if len(matches) != 1:
            raise StageResult("BLOCKED", f"áudio ausente ou ambíguo da {stem}")
        return matches[0], sha256_file(matches[0])

    name = entry.get("arquivo") if isinstance(entry, dict) else None
    digest = entry.get("arquivo_hash") if isinstance(entry, dict) else None
    if name not in [stem + suffix for suffix in AUD_EXT] or not isinstance(digest, str):
        raise StageResult("BLOCKED", f"manifesto de áudio inválido da {stem}")
    if provider in PROVIDERS:
        extension = PROVIDERS[provider].extension
        if name != stem + extension or entry.get("gerado") is not True:
            raise StageResult("BLOCKED", f"áudio da {stem} incompatível com {provider}")
    return manifest.folder / name, digest


def _valid_render_cache(out: Path, stamp: Path, key: str) -> bool:
    try:
        if out.is_symlink() or stamp.is_symlink() or not out.is_file() or not stamp.is_file():
            return False
        if out.stat().st_size <= 0 or stamp.stat().st_size > 256:
            return False
        return stamp.read_text() == key + "\n" + sha256_file(out)
    except (OSError, UnicodeError):
        return False


def render(board: dict, ep_dir: Path, cfg) -> dict:
    with tempfile.TemporaryDirectory(prefix="biblr-continuous-audio-") as staging:
        return _render_impl(board, ep_dir, cfg, Path(staging))


def _render_impl(board: dict, ep_dir: Path, cfg, audio_staging: Path) -> dict:
    require_ffmpeg()
    timeout = cfg.get_path("compute.render_command_timeout_seconds", None)
    threads = cfg.get_path("compute.encoder_threads", None)
    for value, maximum in ((timeout, 86400), (threads, 64)):
        if value is not None and (type(value) is not int or not 1 <= value <= maximum):
            raise ValueError("invalid render command bound")
    def render_run(cmd):
        if threads is not None and "libx264" in cmd:
            index = cmd.index("libx264") + 1
            cmd = cmd[:index] + ["-threads:v", str(threads)] + cmd[index:]
        if timeout is None:
            run(cmd)
        else:
            run(cmd, timeout_seconds=timeout)
    w, h = int(cfg.get_path("video.largura")), int(cfg.get_path("video.altura"))
    fps, crf = int(cfg.get_path("video.fps", 25)), str(cfg.get_path("video.crf", 23))
    preset = cfg.get_path("video.preset", "veryfast")
    framing = cfg.get_path("video.enquadramento", "cortar")
    background = str(cfg.get_path("video.cor_fundo", "#101010"))
    burn = cfg.get_path("video.legenda_gravada", False)
    if framing not in ("cortar", "inteira") or not re.fullmatch(r"#[0-9a-fA-F]{6}", background) or type(burn) is not bool:
        raise StageResult("BLOCKED", "use video.enquadramento 'cortar' ou 'inteira', video.cor_fundo '#RRGGBB' "
                                     "e video.legenda_gravada true ou false")
    clips = ep_dir / "clipes"
    clips.mkdir(parents=True, exist_ok=True)
    durations: list[tuple[str, float]] = []
    audio_inputs = {}
    manifest = Manifest(ep_dir / "audio")
    provider = cfg.get_path("narracao.provedor", "silencio")
    charon = provider == "gemini" and cfg.get_path("narracao.voice_profile") == DOCUMENTARY_AUDIO_PROFILE_ID
    timeline_enabled = cfg.get_path("video.continuous_shot_clock", False)
    if type(timeline_enabled) is not bool:
        raise ValueError("invalid continuous shot clock flag")
    cumulative_samples = 0
    clock_rate = None
    pcm_parts = []
    for sc in board["cenas"]:
        stem = scene_name(sc["id"])
        img = _find(ep_dir / "imagens", stem, IMG_EXT)
        source, digest = _render_audio_source(manifest, stem, provider)
        native = "native_clip" in sc
        if native and (not timeline_enabled or any(k in sc for k in ("layered_motion", "character_motion", "character_rigging", "multi_character_rigging"))):
            raise StageResult("BLOCKED", "native clip requires continuous clock and exclusive visual mode")
        if not img and not native:
            raise StageResult("BLOCKED", f"faltando imagem da {stem}")
        # Feed FFmpeg the actual bytes validated by SHA-256. Validating a
        # path and letting FFmpeg reopen that path allows an intervening swap.
        with tempfile.TemporaryDirectory(prefix="biblr-render-audio-") as staging:
            aud = Path(staging) / source.name
            try:
                if source.is_symlink() or not source.is_file():
                    raise OSError("áudio ausente ou simbólico")
                if charon:
                    audio, _ = read_charon_audio(AudioStream(source.open("rb"), "audio/wav"))
                    charon_wav_frames(audio)
                    aud.write_bytes(audio)
                else:
                    shutil.copyfile(source, aud)
            except (OSError, ValueError) as exc:
                raise StageResult("BLOCKED", f"não foi possível ler áudio validado da {stem}") from exc
            if sha256_file(aud) != digest:
                raise StageResult("BLOCKED", f"SHA-256 do áudio da {stem} diverge do manifesto")
            audio_inputs[stem] = {"arquivo": source.name, "sha256": digest}
            dur = probe_duration(aud)
            durations.append((sc["texto"], dur))
            out = clips / f"{stem}.mp4"
            motion = "dutch" if sc["plano"] == "dutch_angle" else sc["movimento"]
            key = sha256_text("ffmpeg-builtin-1", ("native" if native else sha256_file(img)), digest, motion,
                              f"{w}x{h}", str(fps), crf, str(preset))
            if framing == "inteira" and not native and "layered_motion" not in sc:
                key = sha256_text("whole-picture-v1", key, background)
            frames = max(1,math.ceil(dur * fps))
            if timeline_enabled:
                import wave
                from .shot_timeline import allocate_shot_frames
                try:
                    with wave.open(str(aud), "rb") as pcm:
                        rate, samples = pcm.getframerate(), pcm.getnframes()
                    if clock_rate is not None and rate != clock_rate:
                        raise ValueError("mixed sample rates")
                    clock_rate = rate
                    end = cumulative_samples + samples
                    cuts = [0, end] if cumulative_samples == 0 else [0, cumulative_samples, end]
                    frames = allocate_shot_frames(cuts, sample_rate=rate, fps=fps,
                                                  total_samples=end)[-1]["frames"]
                    cumulative_samples = end
                    part = audio_staging / f"{len(pcm_parts):06d}.wav"
                    shutil.copyfile(aud, part)
                    pcm_parts.append(part)
                except (OSError, EOFError, wave.Error, ValueError) as exc:
                    raise StageResult("BLOCKED", f"invalid PCM shot clock: {stem}") from exc
                key = sha256_text("continuous-shot-clock-v2", key, str(frames))
            if native:
                from .native_clip import stage_native_clip
                native_path = Path(staging) / "native.mp4"
                try:
                    clip_info = stage_native_clip(ep_dir, sc["native_clip"], native_path)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    raise StageResult("BLOCKED", f"invalid native clip: {stem}") from exc
                if clip_info["duration_seconds"] < frames / fps:
                    raise StageResult("BLOCKED", f"native clip shorter than shot clock: {stem}")
                key = sha256_text("native-clip-v1", key, clip_info["sha256"])
            layered = "layered_motion" in sc
            if layered:
                from .layered_motion import prepare_layered_scene
                try:
                    visual_inputs, graph, identity = prepare_layered_scene(sc,ep_dir,staging,w,h,fps,frames)
                except (OSError,ValueError) as exc:
                    raise StageResult("BLOCKED", f"invalid layered scene: {stem}") from exc
                key = sha256_text("ffmpeg-layered-1",identity,digest,crf,str(preset))
                if timeline_enabled:
                    key = sha256_text("continuous-shot-clock-v2", key, str(frames))
            rigged = "character_rigging" in sc
            multi_rigged = "multi_character_rigging" in sc
            modes = sum(name in sc for name in ("character_motion","character_rigging","multi_character_rigging"))
            if modes>1:
                raise StageResult("BLOCKED", "mixed character modes not supported")
            animated = modes==1
            if animated:
                if not layered:
                    raise StageResult("BLOCKED", "character motion requires layered scene")
                from .character_motion import encode_character_layer
                from .asset_preparation import prepare_existing_character_assets
                from .layered_motion import layered_motion_filter
                try:
                    if multi_rigged:
                        rigs, assets, character_identity = prepare_existing_character_assets("multi_rig_2d",sc,ep_dir,frames)
                    elif rigged:
                        parts, assets, character_identity = prepare_existing_character_assets("rigged_2d",sc,ep_dir,frames)
                    else:
                        characters, character_identity = prepare_existing_character_assets("character_2d",sc,ep_dir,frames)
                    if frames>fps*120:
                        raise ValueError("character scene exceeds duration limit")
                    spec = sc["layered_motion"]
                    graph = layered_motion_filter(w,h,fps,frames,spec["overscan"],spec["offsets"],characters=True)
                    key = sha256_text("ffmpeg-characters-1",key,character_identity,graph)
                except (OSError,ValueError) as exc:
                    raise StageResult("BLOCKED", f"invalid character scene: {stem}") from exc
            stamp = clips / f"{stem}.hash"
            if _valid_render_cache(out, stamp, key):
                continue  # clipe íntegro com as mesmas entradas
            stamp.unlink(missing_ok=True)
            if native:
                render_run(["ffmpeg", "-y", "-loglevel", "error", "-xerror", "-i", str(native_path),
                            "-map", "0:v:0", "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p",
                            "-frames:v", str(frames), "-c:v", "libx264", "-preset", preset, "-crf", crf, "-an", str(out)])
                count = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "default=nw=1:nk=1", str(out)], capture_output=True, text=True, timeout=30, check=True)
                if count.stdout.strip() != str(frames):
                    raise StageResult("BLOCKED", f"native clip frame count mismatch: {stem}")
            elif layered:
                audio_index = 3
                if animated:
                    target = Path(staging) / "characters.mkv"
                    try:
                        if multi_rigged:
                            from .character_rigging import encode_multi_rig_layer
                            encode_multi_rig_layer(target,w,h,fps,frames,rigs,assets)
                        elif rigged:
                            from .character_rigging import encode_rig_layer
                            encode_rig_layer(target,w,h,fps,frames,parts,assets)
                        else:
                            encode_character_layer(target,w,h,fps,frames,characters)
                    except (OSError,ValueError) as exc:
                        raise StageResult("BLOCKED", f"character encoding failed: {stem}") from exc
                    visual_inputs.extend(["-i",str(target)])
                    audio_index = 4
                if timeline_enabled:
                    render_run(["ffmpeg","-y","-loglevel","error",*visual_inputs,
                                "-filter_complex",graph,"-map","[v]","-frames:v",str(frames),
                                "-c:v","libx264","-preset",preset,"-crf",crf,"-r",str(fps),"-an",str(out)])
                else:
                    render_run(["ffmpeg","-y","-loglevel","error",*visual_inputs,"-i",str(aud),"-filter_complex",graph,"-map","[v]","-map",f"{audio_index}:a","-frames:v",str(frames),"-c:v","libx264","-preset",preset,"-crf",crf,"-r",str(fps),"-c:a","aac","-b:a","128k","-ar","44100","-shortest",str(out)])
            else:
                vf = (_whole_picture_filter(motion, frames, w, h, fps, "0x" + background[1:]) if framing == "inteira"
                      else _motion_filter(motion, frames if timeline_enabled else math.ceil(dur * fps), w, h, fps))
                if timeline_enabled:
                    render_run(["ffmpeg","-y","-loglevel","error","-i",str(img),
                                "-filter_complex",f"[0:v]{vf}[v]","-map","[v]","-frames:v",str(frames),
                                "-c:v","libx264","-preset",preset,"-crf",crf,"-r",str(fps),"-an",str(out)])
                else:
                    render_run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(img), "-i", str(aud),
                     "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "1:a",
                     "-c:v", "libx264", "-preset", preset, "-crf", crf, "-r", str(fps),
                     "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-shortest", str(out)])
            stamp.write_text(key + "\n" + sha256_file(out))
    concat_list = clips / "lista.txt"
    concat_list.write_text("".join(f"file '{scene_name(s['id'])}.mp4'\n" for s in board["cenas"]), encoding="utf-8")
    raw = ep_dir / "video_sem_legenda.mp4"
    render_run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-c", "copy", str(raw)])
    srt = ep_dir / "legendas.srt"
    subtitle_digest = None
    if timeline_enabled and "asr_subtitles_sha256" in board:
        from .shot_timeline import read_verified_srt
        try:
            subtitle_digest = board["asr_subtitles_sha256"]
            subtitle_bytes = read_verified_srt(ep_dir / "audio" / "transcript.srt",
                                               subtitle_digest, cumulative_samples, clock_rate)
        except (OSError, ValueError) as exc:
            raise StageResult("BLOCKED", "invalid verified ASR subtitles") from exc
        srt.write_bytes(subtitle_bytes)
    else:
        srt.write_text(build_srt(durations), encoding="utf-8")
    final = ep_dir / "video.mp4"
    if timeline_enabled:
        from .shot_timeline import concatenate_pcm
        continuous = audio_staging / "continuous.wav"
        try:
            concatenate_pcm(pcm_parts, continuous)
        except (OSError, ValueError) as exc:
            raise StageResult("BLOCKED", "incompatible continuous PCM audio") from exc
        if cfg.get_path("audio.ambiente", False) is True:
            from .sound_bed import filter_graph
            mixed = audio_staging / "mixed.wav"
            graph = filter_graph(board, sum(d for _, d in durations), float(cfg.get_path("audio.ambiente_db", 0)))
            render_run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(continuous), "-filter_complex", graph,
                        "-map", "[mix]", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", str(mixed)])
            continuous = mixed
    burned = 0
    if burn:
        burned = _burn_captions(srt, raw, continuous if timeline_enabled else None, final, audio_staging,
                                (w, h, fps, preset, crf), render_run)
    elif timeline_enabled:
        render_run(["ffmpeg","-y","-loglevel","error","-i",str(raw),"-i",str(continuous),
                    "-i",str(srt),"-map","0:v","-map","1:a","-map","2:s",
                    "-c:v","copy","-c:a","aac","-b:a","192k","-c:s","mov_text",
                    "-metadata:s:s:0","language=por",str(final)])
    else:
        render_run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-i", str(srt), "-map", "0", "-map", "1",
         "-c", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=por", str(final)])
    thumb = make_thumbnail(board, ep_dir)
    total = sum(d for _, d in durations)
    return {"video": str(final), "legendas": str(srt), "thumbnail": thumb, "duracao_s": round(total, 2),
            "cenas": len(durations), "preset": preset, "crf": crf, "audio_inputs": audio_inputs,
            **({"legenda_gravada_blocos": burned} if burn else {}),
            **({"asr_subtitles_sha256": subtitle_digest} if subtitle_digest else {})}


def _burn_captions(srt: Path, raw: Path, audio: Path | None, final: Path, staging: Path, video: tuple, render_run) -> int:
    """Grava o SRT na imagem. A faixa separada sai do MP4 para o texto não aparecer duas vezes; o SRT continua."""
    from . import captions
    w, h, fps, preset, crf = video
    folder = staging / "legendas"
    folder.mkdir()
    try:
        track, top, count = captions.overlay_track(srt.read_text(encoding="utf-8-sig"), w, h, folder)
    except ImportError as exc:
        raise StageResult("BLOCKED", "video.legenda_gravada precisa do Pillow: pip install -e .[imagens]") from exc
    except ValueError as exc:
        raise StageResult("BLOCKED", str(exc)) from exc
    sound = ["-i", str(audio)] if audio else []
    render_run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-f", "concat", "-safe", "0", "-i", str(track), *sound,
                "-filter_complex", f"[0:v][1:v]overlay=0:{top}:shortest=1,format=yuv420p[v]", "-map", "[v]",
                "-map", "2:a" if audio else "0:a", "-c:v", "libx264", "-preset", preset, "-crf", crf, "-r", str(fps),
                *(["-c:a", "aac", "-b:a", "192k"] if audio else ["-c:a", "copy"]), str(final)])
    return count


def make_thumbnail(board: dict, ep_dir: Path) -> str | None:
    """Compose up to three distinct candidates from the episode's own pictures."""
    from . import thumbnail
    from .obs import Observer
    try:
        from PIL import Image
    except ImportError:
        sources = [_find(ep_dir / "imagens", scene_name(s["id"]), IMG_EXT) for s in board["cenas"]]
        source = next((path for path in sources if path), None)
        return str(shutil.copy(source, ep_dir / "thumbnail.png")) if source else None

    target = ep_dir / "thumbnail.png"
    frames = []
    with tempfile.TemporaryDirectory(prefix="biblr-thumbnail-") as staging:
        for scene in board["cenas"]:
            stem = scene_name(scene["id"])
            source = _find(ep_dir / "imagens", stem, IMG_EXT)
            if "native_clip" in scene:
                # Use the already rendered shot, not an unrelated still or provider call.
                source = Path(staging) / f"{stem}.png"
                run(["ffmpeg", "-y", "-loglevel", "error", "-xerror", "-i",
                     str(ep_dir / "clipes" / f"{stem}.mp4"), "-map", "0:v:0", "-frames:v", "1",
                     "-threads", "1", str(source)], timeout_seconds=30)
            if source is None:
                continue
            with Image.open(source) as image:
                image.thumbnail((1920, 1920))
                frames.append({"scene_id": scene["id"], "shot": scene["plano"],
                               "image": image.convert("RGB")})
    if not frames:
        return None
    folder = ep_dir / "thumbnails"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("candidata_*.png"):
        old.unlink()
    candidates = []
    for index, row in enumerate(thumbnail.rank(frames), 1):
        picture, layout = thumbnail.compose(row["image"], board.get("texto_thumbnail"))
        path = folder / f"candidata_{index}.png"
        picture.save(path)
        candidates.append({"arquivo": f"thumbnails/{path.name}", "cena": row["scene_id"],
                           "medidas": row["facts"], **layout})
    shutil.copyfile(folder / "candidata_1.png", target)
    Observer.explain(target, {"etapa": "THUMBNAIL", "escolhida": candidates[0]["arquivo"],
                              "candidatas": candidates, "ctr": "NOT_ASSESSED",
                              "nota": "medidas de legibilidade; não preveem CTR"})
    return str(target)
