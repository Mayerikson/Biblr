"""Offline comparison of already captured, explicitly supplied TTS samples."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import wave

from . import voices
from .audio_analysis import measure_loudness
from .pcm_analysis import analyze_pcm
from .audio_pauses import analyze_quiet_intervals
from .audio_spectrum import analyze_spectrum
from .audio_review_plan import plan_audio_review
from .audio_short_term import measure_short_term
from .audio_artifact_indicators import artifact_indicators
from .state import sha256_file
from .local_files import pinned_directory
from .voice_capture import CaptureLedgerError, _document, capture_origin
from .tts_providers import PROVIDERS, effective_identity

PROFILE_ID = "m-documentario-45"
TEXT = ("Os registros antigos ajudam a reconstruir a história. "
        "Ao comparar as fontes, podemos distinguir os fatos das interpretações "
        "e compreender por que essa descoberta ainda importa.")
TEXT_DIGEST = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()
MAX_SAMPLE_BYTES = 30_000_000
MAX_BATCH_BYTES = 60_000_000
MAX_SAMPLE_SECONDS = 45
MAX_BATCH_SECONDS = 120
REVIEW_FIELDS = ("naturalidade_ptbr", "emocao", "aderencia", "limpeza", "consistencia")


def _metric(value: object, field: str) -> float | None:
    if value is None:
        return None
    maximum = {"latency_ms": 300_000, "effective_cost_usd": 100}[field]
    if type(value) not in (int, float) or not 0 <= value <= maximum:
        raise ValueError(f"{field} inválido")
    return float(value)


def _read_capture(root: Path, provider: str, expected: dict, output: Path, accepted: list[dict],
                  *, voice_root: Path | None = None, text_digest: str = TEXT_DIGEST) -> dict:
    name = provider + PROVIDERS[provider].extension
    with pinned_directory(root) as directory:
        audio = directory.read(name, limit=MAX_SAMPLE_BYTES)
        descriptor = directory.read(name + ".json", limit=65_536)
        attestation = directory.read(name + ".origin.json", limit=65_536)
        receipt = directory.read(name + ".receipt.json", limit=65_536)
    if not audio or descriptor is None:
        raise FileNotFoundError("captura ou sidecar indisponível")
    if len(audio) + sum(row["input_bytes"] for row in accepted) > MAX_BATCH_BYTES:
        raise ValueError("lote excede limite de tamanho")
    data = _document(descriptor)
    if not isinstance(data, dict) or (
        data.get("provider") != provider or data.get("text_sha256") != text_digest
        or data.get("language_code") != "pt-BR" or data.get("voice") != expected["voice"]
        or data.get("model") != expected["model"] or data.get("configuration") != expected
    ):
        raise ValueError("metadados não correspondem ao texto, idioma e vínculo do benchmark")
    version = data.get("model_version")
    if version is not None and (not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", version)):
        raise ValueError("versão de modelo inválida")
    latency = _metric(data.get("latency_ms"), "latency_ms")
    effective = _metric(data.get("effective_cost_usd"), "effective_cost_usd")

    final = output / f"{provider}.wav"
    with tempfile.TemporaryDirectory(dir=output) as work:
        stage = Path(work)
        original = stage / name
        original.write_bytes(audio)
        digest = hashlib.sha256(audio).hexdigest()
        if data.get("audio_sha256") != digest:
            raise ValueError("SHA-256 da captura diverge do sidecar")
        if any(row["original_sha256"] == digest for row in accepted):
            raise ValueError("captura binária duplicada")
        origin = {"status": "UNKNOWN"}
        if attestation is not None or receipt is not None:
            origin = capture_origin(attestation, receipt, digest, expected, text_sha256=text_digest)
            if voice_root is not None:
                origin.update(voices._capture_trust(
                    voice_root, origin["receipt_sha256"], origin["capture_id"], digest, expected))
            if any(row["origin"].get("capture_id") == origin["capture_id"] for row in accepted):
                raise ValueError("identificador de captura duplicado")
        normalized = stage / "normalized.wav"
        proc = subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file",
             "-f", "wav" if original.suffix == ".wav" else "mp3", "-i", str(original),
             "-map", "0:a:0", "-t", str(MAX_SAMPLE_SECONDS + 1), "-ac", "1", "-ar", "48000",
             "-af", "loudnorm=I=-23:TP=-2:LRA=7", "-c:a", "pcm_s24le", str(normalized)],
            capture_output=True, timeout=60,
        )
        if proc.returncode:
            raise RuntimeError("FFmpeg não conseguiu normalizar a captura")
        with wave.open(str(normalized), "rb") as wav:
            if (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) != (1, 48000, 3):
                raise ValueError("normalização retornou formato PCM inesperado")
            duration = wav.getnframes() / 48000
            if not 0 < duration <= MAX_SAMPLE_SECONDS or duration + sum(
                    row["duration_s"] for row in accepted) > MAX_BATCH_SECONDS:
                raise ValueError("duração excede limite por captura ou por lote")
        normalized_sha256 = sha256_file(normalized)
        if any(row["normalized_sha256"] == normalized_sha256 for row in accepted):
            raise ValueError("captura normalizada duplicada")
        measurements = {"original": measure_loudness(original),
                        "normalized": measure_loudness(normalized),
                        "normalized_pcm": analyze_pcm(normalized),
                        "quiet_intervals": analyze_quiet_intervals(normalized),
                        "spectrum": analyze_spectrum(normalized),
                        "short_term_loudness": measure_short_term(normalized)}
        measurements["artifact_indicators"] = artifact_indicators(measurements)
        normalized.replace(final)
    return {"status": "PASS", "original": name, "original_sha256": digest,
            "normalized": final.name, "normalized_sha256": normalized_sha256,
            "normalized_format": "wav_pcm_s24le_mono_48000", "loudness_target_lufs": -23,
            "true_peak_target_dbtp": -2, "origin": origin, "input_bytes": len(audio), "duration_s": duration,
            "model_version": version, "latency_ms": latency, "effective_cost_usd": effective,
            "metrics_origin": "captura informada pelo operador",
            "audio_measurements": measurements, "audio_review_plan": plan_audio_review(measurements)}


def benchmark(voice_root: Path, captures: Path | None = None, output: Path | None = None,
              *, case_id: str = "documentary") -> dict:
    from .audio_benchmark_cases import plan_audio_benchmark
    plan = plan_audio_benchmark()
    case = next((row for row in plan["cases"] if row["case_id"] == case_id), None)
    if case is None or case_id == "dialogue":
        raise ValueError("unknown or unsupported multi-speaker benchmark case")
    text = case["text"]
    text_digest = case["text_sha256"]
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
            row["estimated_cost_usd"] = voices.estimate_selected_voice_cost(text, {"provider": provider, "settings": settings})
        except (ValueError, OSError, TypeError):
            row.update(status="BLOCKED", reason="configuração, vínculo ou tarifa indisponível")
        else:
            if captures is not None:
                try:
                    row.update(_read_capture(captures, provider, identity, output,
                                             [item for item in rows.values() if item["status"] == "PASS"],
                                             voice_root=voice_root, text_digest=text_digest))
                except CaptureLedgerError as exc:
                    row.update(status="FAIL", reason=str(exc), error_code="CAPTURE_LEDGER")
                except FileNotFoundError:
                    row["reason"] = "captura, sidecar ou FFmpeg indisponível"
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, EOFError, wave.Error, OverflowError) as exc:
                    row.update(status="FAIL", reason=f"captura inválida ou falha de normalização ({type(exc).__name__})")
        if output is not None:
            (output / f"{provider}.json").write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
        rows[provider] = row
    report = {"profile": PROFILE_ID, "language_code": "pt-BR", "text": text, "text_sha256": text_digest,
              "case_id": case_id, "protocol_version": plan["protocol_version"],
              "status": "OFFLINE", "providers": rows, "human_review_required": True}
    if captures is not None:
        processed = [name for name, row in rows.items() if row["status"] == "PASS"]
        rejected = [name for name, row in rows.items() if row["status"] == "FAIL"]
        report.update(completion="COMPLETE" if all(
            row["status"] == "PASS" and row["origin"]["status"] == "verified_external"
            for row in rows.values()
        ) else "PARTIAL", processed=processed, rejected=rejected)
    if output is not None:
        (output / "benchmark.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
