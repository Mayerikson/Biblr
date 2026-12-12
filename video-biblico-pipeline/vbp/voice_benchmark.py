"""Offline comparison of already captured, explicitly supplied TTS samples."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

from . import voices
from .state import sha256_file
from .tts_providers import PROVIDERS, effective_identity

PROFILE_ID = "m-documentario-45"
TEXT = ("Os registros antigos ajudam a reconstruir a história. "
        "Ao comparar as fontes, podemos distinguir os fatos das interpretações "
        "e compreender por que essa descoberta ainda importa.")
TEXT_DIGEST = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
REVIEW_FIELDS = ("naturalidade_ptbr", "emocao", "aderencia", "limpeza", "consistencia")


def _metric(value: object, field: str) -> float | None:
    if value is None:
        return None
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or value < 0):
        raise ValueError(f"{field} inválido")
    return float(value)


def _read_capture(root: Path, provider: str, expected: dict, output: Path) -> dict:
    name = provider + PROVIDERS[provider].extension
    sample = root / name
    descriptor = root / (name + ".json")
    for path in (sample, descriptor):
        if path.resolve().parent != root or path.is_symlink() or not path.is_file():
            raise FileNotFoundError("captura ou sidecar indisponível")
    if descriptor.stat().st_size > 65_536 or not 0 < sample.stat().st_size <= 30_000_000:
        raise ValueError("captura ou sidecar fora do limite de tamanho")
    data = json.loads(descriptor.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or (
        data.get("provider") != provider or data.get("text_sha256") != TEXT_DIGEST
        or data.get("language_code") != "pt-BR" or data.get("voice") != expected["voice"]
        or data.get("model") != expected["model"] or data.get("configuration") != expected
    ):
        raise ValueError("metadados não correspondem ao texto, idioma e vínculo do benchmark")
    version = data.get("model_version")
    if version is not None and (not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", version)):
        raise ValueError("versão de modelo inválida")
    latency = _metric(data.get("latency_ms"), "latência")
    effective = _metric(data.get("effective_cost_usd"), "custo efetivo")

    final = output / f"{provider}.wav"
    with tempfile.TemporaryDirectory(dir=output) as work:
        stage = Path(work)
        original = stage / name
        original.write_bytes(sample.read_bytes())
        digest = sha256_file(original)
        if data.get("audio_sha256") != digest:
            raise ValueError("SHA-256 da captura diverge do sidecar")
        normalized = stage / "normalized.wav"
        proc = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
             "-f", "wav" if original.suffix == ".wav" else "mp3", "-i", str(original),
             "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s24le", str(normalized)],
            capture_output=True, timeout=60,
        )
        if proc.returncode:
            raise RuntimeError("FFmpeg não conseguiu normalizar a captura")
        voices._validate_wav(normalized)
        normalized_sha256 = sha256_file(normalized)
        normalized.replace(final)
    return {"status": "PASS", "original": name, "original_sha256": digest,
            "normalized": final.name, "normalized_sha256": normalized_sha256,
            "normalized_format": "wav_pcm_s24le_mono_48000",
            "model_version": version, "latency_ms": latency, "effective_cost_usd": effective,
            "metrics_origin": "captura informada pelo operador"}


def benchmark(voice_root: Path, captures: Path | None = None, output: Path | None = None) -> dict:
    if (captures is None) != (output is None):
        raise ValueError("informe --captures e --output juntos")
    profile = voices._profile(voice_root, PROFILE_ID)
    if captures is not None:
        captures = captures.resolve(strict=True)
        output = output.resolve()
        if not captures.is_dir() or output.is_relative_to(captures) or output.is_relative_to(voice_root.resolve()):
            raise ValueError("use um diretório de saída novo, fora das capturas e da biblioteca")
        output.mkdir(exist_ok=False)
    rows = {}
    for provider in PROVIDERS:
        row = {"status": "NOT_RUN", "review": dict.fromkeys(REVIEW_FIELDS), "latency_ms": None,
               "effective_cost_usd": None, "model_version": None}
        try:
            settings = voices._effective_settings(profile, provider)
            spec = PROVIDERS[provider]
            binding = profile.get("provider_overrides", {}).get(provider, {}).get(spec.binding)
            if not binding:
                raise ValueError("benchmark exige voz vinculada explicitamente ao perfil documental")
            identity = effective_identity(provider, settings)
            row["configuration"] = identity
            row["estimated_cost_usd"] = voices._estimate_job_cost(TEXT, settings)
        except (ValueError, OSError, TypeError):
            row.update(status="BLOCKED", reason="configuração, vínculo ou tarifa indisponível")
        else:
            if captures is not None:
                try:
                    row.update(_read_capture(captures, provider, identity, output))
                except FileNotFoundError:
                    row["reason"] = "captura, sidecar ou FFmpeg indisponível"
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, EOFError):
                    row.update(status="FAIL", reason="captura inválida ou falha de normalização")
        if output is not None:
            (output / f"{provider}.json").write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
        rows[provider] = row
    report = {"profile": PROFILE_ID, "language_code": "pt-BR", "text": TEXT, "text_sha256": TEXT_DIGEST,
              "status": "OFFLINE", "providers": rows, "human_review_required": True}
    if output is not None:
        (output / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
