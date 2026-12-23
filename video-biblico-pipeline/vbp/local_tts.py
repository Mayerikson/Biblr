"""Local Kokoro narration: no key, no network at synthesis time, no charge.

Model files are fetched once, on request, from a pinned release and verified by
SHA-256 before every process uses them.
"""
from __future__ import annotations

import math
import os
import shutil
import subprocess
import urllib.request
import wave
from functools import lru_cache
from pathlib import Path

from .state import sha256_file

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {
    "kokoro-v1.0.onnx": (
        325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (
        28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
VOICES = ("pm_alex", "pm_santa", "pf_dora")  # pt-BR
# Starting point by narrative tone: voice, speed, pause. A hypothesis until someone
# compares the voices by ear (docs/AUTONOMY.md); every choice is recorded.
TONES = {
    "intimo": ("pm_alex", 0.88, 0.6), "tenso": ("pm_alex", 0.96, 0.35),
    "epico": ("pm_santa", 0.90, 0.6), "terno": ("pf_dora", 0.90, 0.55),
}
LICENSE = "Apache-2.0 (hexgrad/Kokoro-82M)"
TARGET_RMS = 10 ** (-17 / 20)
PEAK_LIMIT = 10 ** (-1.5 / 20)


class LocalVoiceUnavailable(RuntimeError):
    """The local voice is not installed or is misconfigured."""


def options(cfg, tone: str | None = None) -> dict:
    voice = cfg.get_path("narracao.kokoro_voz", "pm_alex")
    speed = cfg.get_path("narracao.kokoro_velocidade", 0.9)
    pause = cfg.get_path("narracao.kokoro_pausa_s", 0.5)
    if voice == "auto":
        voice, speed, pause = TONES.get(str(tone), TONES["intimo"])
    if voice not in VOICES:
        raise LocalVoiceUnavailable(f"kokoro_voz deve ser auto ou uma de {', '.join(VOICES)}")
    for name, value, low, high in (("kokoro_velocidade", speed, 0.5, 2.0),
                                   ("kokoro_pausa_s", pause, 0.0, 5.0)):
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or not low <= value <= high):
            raise LocalVoiceUnavailable(f"{name} deve ficar entre {low} e {high}")
    configured = str(cfg.get_path("narracao.kokoro_dir", "") or "").strip()
    folder = Path(configured) if configured else cfg.workspace / "modelos" / "kokoro"
    return {"voice": voice, "speed": float(speed), "pause": float(pause), "folder": folder}


def identity(opts: dict) -> str:
    """Everything that changes the audio, so cached scenes are invalidated."""
    return "|".join(["kokoro-v1", opts["voice"], str(opts["speed"]), str(opts["pause"]),
                     *(digest for _, digest in FILES.values())])


def _verified(path: Path, size: int, digest: str) -> bool:
    return (not path.is_symlink() and path.is_file()
            and path.stat().st_size == size and sha256_file(path) == digest)


def install(folder: Path, opener=urllib.request.urlopen) -> list[str]:
    """Download missing files; an existing valid file is never fetched again."""
    folder.mkdir(parents=True, exist_ok=True)
    fetched = []
    for name, (size, digest) in FILES.items():
        target = folder / name
        if _verified(target, size, digest):
            continue
        if shutil.disk_usage(folder).free < size * 1.1:
            raise LocalVoiceUnavailable("espaço em disco insuficiente para a voz local")
        temporary = target.with_name(name + ".partial")
        try:
            remaining = size
            with opener(RELEASE + name, timeout=60) as response, temporary.open("wb") as out:
                while chunk := response.read(1024 * 1024):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise LocalVoiceUnavailable(f"{name}: tamanho inesperado")
                    out.write(chunk)
            if not _verified(temporary, size, digest):
                raise LocalVoiceUnavailable(f"{name}: SHA-256 inesperado; arquivo descartado")
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        fetched.append(name)
    return fetched


@lru_cache(maxsize=1)
def _engine(folder: Path):
    for name, (size, digest) in FILES.items():
        if not _verified(folder / name, size, digest):
            raise LocalVoiceUnavailable(
                "voz local ausente ou alterada; rode `vbp voice setup-kokoro`")
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        raise LocalVoiceUnavailable(
            'instale a voz local: pip install -e ".[voz-local]"') from None
    return Kokoro(str(folder / "kokoro-v1.0.onnx"), str(folder / "voices-v1.0.bin"))


def prepare(opts: dict):
    return _engine(opts["folder"].resolve())


def synthesize(text: str, target: Path, opts: dict, engine) -> None:
    """Write one mono PCM16 WAV with even loudness and a closing pause."""
    import numpy as np

    samples, rate = engine.create(
        text, voice=opts["voice"], speed=opts["speed"], lang="pt-br")
    samples = np.asarray(samples, dtype=np.float32).reshape(-1)
    if not samples.size or not np.isfinite(samples).all():
        raise RuntimeError("Kokoro retornou áudio vazio ou inválido")
    rms = float(np.sqrt(np.mean(samples ** 2)))
    if rms < 1e-4:
        raise RuntimeError("Kokoro retornou áudio silencioso")
    samples = np.concatenate([samples, np.zeros(round(opts["pause"] * rate), np.float32)])
    raw = target.with_name(target.stem + ".raw.tmp")
    temporary = target.with_name(target.name + ".tmp")
    try:
        with wave.open(str(raw), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(int(rate))
            out.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
        # Raise to an even level; the look-ahead limiter only holds the peaks.
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "wav", "-i", str(raw), "-af",
             f"volume={TARGET_RMS / rms:.6f}:precision=float,"
             f"alimiter=limit={PEAK_LIMIT:.4f}:attack=5:release=60:level=disabled:latency=1",
             "-ar", str(int(rate)), "-ac", "1", "-c:a", "pcm_s16le", "-f", "wav", str(temporary)],
            check=True, capture_output=True, timeout=120)
        os.replace(temporary, target)
    finally:
        raw.unlink(missing_ok=True)
        temporary.unlink(missing_ok=True)
