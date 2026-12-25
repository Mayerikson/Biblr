"""Bounded local Piper synthesis primitives for Voice Lab.

This module never downloads models, contacts remote providers, or decides licensing.
A caller must retain the returned model identity with its human review record.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

MAX_SAMPLE_TEXT_CHARS = 3000
MAX_SAMPLE_BYTES = 30_000_000
MAX_SYNTHESIS_SECONDS = 300

@dataclass(frozen=True)
class PiperModelIdentity:
    model_path: str
    metadata_path: str
    model_sha256: str
    metadata_sha256: str
    sample_rate: int

    def as_dict(self) -> dict:
        return asdict(self)

def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def inspect_model(model_path: str | Path) -> PiperModelIdentity:
    """Validate a local ONNX + Piper JSON pair and pin both byte identities."""
    model = Path(model_path).expanduser()
    metadata = Path(str(model) + ".json")
    try:
        if (model.suffix.lower() != ".onnx" or model.is_symlink() or metadata.is_symlink()
                or not model.is_file() or not metadata.is_file()
                or model.stat().st_size <= 0 or metadata.stat().st_size <= 0):
            raise ValueError("Piper exige ONNX e .onnx.json regulares, não vazios e sem symlink")
        raw = metadata.read_bytes()
        if len(raw) > 1_000_000:
            raise ValueError("metadados Piper excedem 1 MB")
        config = json.loads(raw.decode("utf-8"))
        audio = config.get("audio") if isinstance(config, dict) else None
        rate = audio.get("sample_rate") if isinstance(audio, dict) else None
        if isinstance(rate, bool) or not isinstance(rate, int) or not 8000 <= rate <= 192000:
            raise ValueError("metadados Piper precisam declarar audio.sample_rate válido")
        return PiperModelIdentity(str(model.resolve()), str(metadata.resolve()),
                                  _sha256(model), _sha256(metadata), rate)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("modelo Piper ausente ou metadados ilegíveis/inválidos") from exc

def _validate_wav(path: Path, expected_rate: int) -> None:
    if not path.is_file() or path.is_symlink() or path.stat().st_size <= 44:
        raise ValueError("Piper não produziu WAV válido")
    if path.stat().st_size > MAX_SAMPLE_BYTES:
        raise ValueError("amostra Piper excede 30 MB")
    try:
        with wave.open(str(path), "rb") as audio:
            channels, width = audio.getnchannels(), audio.getsampwidth()
            rate, frames = audio.getframerate(), audio.getnframes()
            if channels not in (1, 2) or width not in (1, 2, 3, 4):
                raise ValueError("WAV Piper usa PCM não suportado")
            if rate != expected_rate or frames <= 0:
                raise ValueError("WAV Piper vazio ou com sample rate divergente")
            if len(audio.readframes(frames)) != frames * channels * width:
                raise ValueError("WAV Piper truncado")
    except (EOFError, OSError, wave.Error) as exc:
        raise ValueError("WAV Piper corrompido ou ilegível") from exc

def synthesize_sample(model_path: str | Path, text: str, destination: str | Path, *,
                      executable: str = "piper", timeout_seconds: int = MAX_SYNTHESIS_SECONDS) -> dict:
    """Synthesize atomically; reject model mutation and invalid/oversized WAVs."""
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_SAMPLE_TEXT_CHARS:
        raise ValueError("texto de amostra deve conter de 1 a 3000 caracteres")
    if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= MAX_SYNTHESIS_SECONDS:
        raise ValueError("timeout Piper deve estar entre 1 e 300 segundos")
    identity = inspect_model(model_path)
    binary = shutil.which(executable)
    if not binary:
        raise RuntimeError("executável Piper não encontrado no PATH")
    target = Path(destination).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        raise FileExistsError("destino de amostra já existe; não será sobrescrito")
    fd, temporary_name = tempfile.mkstemp(prefix=".piper-", suffix=".wav", dir=target.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    temporary.unlink(missing_ok=True)
    try:
        try:
            result = subprocess.run([binary, "--model", identity.model_path, "--output_file", str(temporary)],
                                    input=text, text=True, encoding="utf-8", capture_output=True,
                                    timeout=timeout_seconds, check=False)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Piper excedeu {timeout_seconds} segundos") from exc
        except OSError as exc:
            raise RuntimeError("não foi possível iniciar o executável Piper") from exc
        if result.returncode != 0:
            raise RuntimeError(f"Piper encerrou com código {result.returncode}")
        _validate_wav(temporary, identity.sample_rate)
        if inspect_model(model_path) != identity:
            raise RuntimeError("modelo Piper ou metadados foram alterados durante a síntese")
        # Atomic no-clobber publication: unlike Path.replace(), os.link fails
        # if another process creates the destination after our earlier check.
        # The temporary file is created in the destination directory, so both
        # names are on the same filesystem.
        try:
            os.link(temporary, target)
        except FileExistsError:
            raise FileExistsError("destino de amostra foi criado durante a síntese; não será sobrescrito")
        temporary.unlink()
        return {"status": "SAMPLE_CREATED", "path": str(target), "sample_sha256": _sha256(target),
                "model": identity.as_dict(), "synthesis": {"provider": "piper", "mode": "local",
                "timeout_seconds": timeout_seconds}, "rights_status": "NOT_VERIFIED",
                "human_review_status": "NOT_REVIEWED"}
    finally:
        temporary.unlink(missing_ok=True)
