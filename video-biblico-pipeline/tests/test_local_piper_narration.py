from __future__ import annotations

import wave
from pathlib import Path

import pytest

from vbp import media


class Config:
    def __init__(self, model: str):
        self.workspace = Path("workspace-test")

        def get_path(key, default=None):
            return {
                "narracao.provedor": "piper",
                "narracao.piper_modelo": model,
                "video.palavras_por_minuto": 140,
                "pronuncia": {},
            }.get(key, default)

        self.get_path = get_path


class MemoryManifest:
    def __init__(self, folder):
        self.data = {}

    def reusable(self, stem, path, key):
        return False

    def record(self, stem, path, key, generated=True):
        self.data[stem] = {"gerado": generated, "entrada": key}


def _board():
    return {"cenas": [{"id": 1, "texto": "Uma narração de teste."}]}


def _install_local_fakes(monkeypatch):
    monkeypatch.setattr(media.shutil, "which", lambda name: "piper" if name == "piper" else None)
    monkeypatch.setattr(media, "_find", lambda *args: None)
    monkeypatch.setattr(media, "Manifest", MemoryManifest)


def _write_valid_wav(path: Path):
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(22050)
        audio.writeframes(b"\x00\x00" * 2205)


def test_piper_requires_existing_onnx_model_and_config(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    called = False

    def fake_run(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(media.subprocess, "run", fake_run)

    with pytest.raises(media.StageResult, match="modelo .onnx não vazio"):
        media.make_narration(_board(), tmp_path / "episode", Config(""))

    assert called is False


def test_piper_validates_generated_wav_before_recording(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text('{"audio": {"sample_rate": 22050}}', encoding="utf-8")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        _write_valid_wav(output)

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    result = media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert result["geradas"] == 1
    assert (tmp_path / "episode" / "audio" / "cena_001.wav").is_file()


def test_piper_discards_corrupt_wav_output(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text('{"audio": {"sample_rate": 22050}}', encoding="utf-8")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        output.write_bytes(b"not-a-wav")

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="WAV"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_timeout_removes_partial_output(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text('{"audio": {"sample_rate": 22050}}', encoding="utf-8")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        output.write_bytes(b"partial")
        raise media.subprocess.TimeoutExpired(command, 300)

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="300 segundos"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_nonzero_exit_removes_partial_output(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text('{"audio": {"sample_rate": 22050}}', encoding="utf-8")

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        output.write_bytes(b"partial")

        class Result:
            returncode = 2
            stderr = "private diagnostic"

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="código 2") as error:
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert "private diagnostic" not in str(error.value)
    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_blocks_invalid_model_metadata_before_process_start(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text("{invalid", encoding="utf-8")
    called = False

    def fake_run(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(media.StageResult, match="JSON do modelo Piper"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert called is False


def test_piper_model_identity_changes_when_model_or_metadata_changes(tmp_path):
    model = tmp_path / "pt_BR-test.onnx"
    metadata = Path(str(model) + ".json")
    model.write_bytes(b"model-v1")
    metadata.write_text('{"audio": {"sample_rate": 22050}}', encoding="utf-8")

    first_path, first_model_hash, first_config_hash, first_rate = media._piper_model_identity(str(model))
    assert first_path == model
    assert first_rate == 22050
    model.write_bytes(b"model-v2")
    _, second_model_hash, second_config_hash, second_rate = media._piper_model_identity(str(model))
    assert second_model_hash != first_model_hash
    assert second_config_hash == first_config_hash
    assert second_rate == first_rate

    metadata.write_text('{"audio": {"sample_rate": 24000}}', encoding="utf-8")
    _, third_model_hash, third_config_hash, third_rate = media._piper_model_identity(str(model))
    assert third_model_hash == second_model_hash
    assert third_config_hash != second_config_hash
    assert third_rate == 24000


def test_piper_rejects_wav_with_rate_different_from_model_metadata(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text(
        '{"audio": {"sample_rate": 24000}}', encoding="utf-8"
    )

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        _write_valid_wav(output)  # fixture emits 22050 Hz

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="taxa diferente"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_rejects_metadata_without_audio_sample_rate(tmp_path):
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_text("{}", encoding="utf-8")

    with pytest.raises(media.StageResult, match="audio.sample_rate"):
        media._piper_model_identity(str(model))


def test_piper_discards_output_if_model_changes_during_synthesis(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model-v1")
    Path(str(model) + ".json").write_text(
        '{"audio": {"sample_rate": 22050}}', encoding="utf-8"
    )

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        _write_valid_wav(output)
        model.write_bytes(b"model-v2")

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="alterados durante a síntese"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_discards_output_if_model_disappears_during_synthesis(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model-v1")
    Path(str(model) + ".json").write_text(
        '{"audio": {"sample_rate": 22050}}', encoding="utf-8"
    )

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        _write_valid_wav(output)
        model.unlink()

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="desapareceram durante a síntese"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_discards_output_if_assets_disappear_before_manifest_commit(tmp_path, monkeypatch):
    _install_local_fakes(monkeypatch)
    model = tmp_path / "pt_BR-test.onnx"
    metadata = Path(str(model) + ".json")
    model.write_bytes(b"model-v1")
    metadata.write_text(
        '{"audio": {"sample_rate": 22050}}', encoding="utf-8"
    )
    original_validate = media._validate_piper_wav

    def validate_then_remove_assets(path, expected_rate=None):
        original_validate(path, expected_rate=expected_rate)
        model.unlink()
        metadata.unlink()

    monkeypatch.setattr(media, "_validate_piper_wav", validate_then_remove_assets)

    def fake_run(command, **kwargs):
        output = Path(command[command.index("--output_file") + 1])
        _write_valid_wav(output)

        class Result:
            returncode = 0
            stderr = ""

        return Result()

    monkeypatch.setattr(media.subprocess, "run", fake_run)
    with pytest.raises(RuntimeError, match="desapareceram antes do registro"):
        media.make_narration(_board(), tmp_path / "episode", Config(str(model)))

    assert not (tmp_path / "episode" / "audio" / "cena_001.wav").exists()


def test_piper_rejects_empty_model_metadata_file(tmp_path):
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"model")
    Path(str(model) + ".json").write_bytes(b"")

    with pytest.raises(media.StageResult, match="modelo .onnx não vazio"):
        media._piper_model_identity(str(model))
