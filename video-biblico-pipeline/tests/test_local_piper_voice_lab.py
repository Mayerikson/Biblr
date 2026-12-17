from __future__ import annotations
import json
from pathlib import Path
import wave
import pytest
from vbp import local_piper_voice as piper

def _model(tmp_path: Path) -> Path:
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"onnx-placeholder")
    Path(str(model) + ".json").write_text(json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8")
    return model

def _wav(path: Path, rate: int = 22050) -> None:
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1); audio.setsampwidth(2); audio.setframerate(rate)
        audio.writeframes(b"\x00\x00" * 2205)

def test_inspect_model_pins_model_and_metadata(tmp_path):
    model = _model(tmp_path); first = piper.inspect_model(model)
    model.write_bytes(b"onnx-placeholder-v2"); second = piper.inspect_model(model)
    assert first.model_sha256 != second.model_sha256
    assert first.metadata_sha256 == second.metadata_sha256

def test_inspect_model_rejects_missing_or_invalid_metadata(tmp_path):
    model = tmp_path / "missing.onnx"; model.write_bytes(b"model")
    with pytest.raises(ValueError, match="ONNX"): piper.inspect_model(model)
    Path(str(model) + ".json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="sample_rate"): piper.inspect_model(model)

def test_synthesis_creates_a_valid_sample_atomically(tmp_path, monkeypatch):
    model = _model(tmp_path); monkeypatch.setattr(piper.shutil, "which", lambda _: "/usr/bin/piper")
    def fake_run(command, **kwargs):
        _wav(Path(command[command.index("--output_file") + 1]))
        class Result: returncode = 0
        return Result()
    monkeypatch.setattr(piper.subprocess, "run", fake_run)
    target = tmp_path / "profile" / "amostras" / "piper.wav"
    result = piper.synthesize_sample(model, "Texto de teste.", target)
    assert result["status"] == "SAMPLE_CREATED"
    assert result["rights_status"] == "NOT_VERIFIED"
    assert result["human_review_status"] == "NOT_REVIEWED" and target.is_file()

def test_synthesis_rejects_sample_if_model_changes_mid_run(tmp_path, monkeypatch):
    model = _model(tmp_path); monkeypatch.setattr(piper.shutil, "which", lambda _: "/usr/bin/piper")
    def fake_run(command, **kwargs):
        _wav(Path(command[command.index("--output_file") + 1])); model.write_bytes(b"changed-model")
        class Result: returncode = 0
        return Result()
    monkeypatch.setattr(piper.subprocess, "run", fake_run)
    target = tmp_path / "profile" / "piper.wav"
    with pytest.raises(RuntimeError, match="alterados durante"): piper.synthesize_sample(model, "Texto.", target)
    assert not target.exists() and not list(target.parent.glob(".piper-*.wav"))

def test_synthesis_removes_partial_output_on_timeout(tmp_path, monkeypatch):
    model = _model(tmp_path); monkeypatch.setattr(piper.shutil, "which", lambda _: "/usr/bin/piper")
    def fake_run(command, **kwargs):
        Path(command[command.index("--output_file") + 1]).write_bytes(b"partial")
        raise piper.subprocess.TimeoutExpired(command, 300)
    monkeypatch.setattr(piper.subprocess, "run", fake_run)
    target = tmp_path / "profile" / "piper.wav"
    with pytest.raises(RuntimeError, match="300 segundos"): piper.synthesize_sample(model, "Texto.", target)
    assert not target.exists() and not list(target.parent.glob(".piper-*.wav"))

def test_synthesis_rejects_invalid_wav_and_existing_destination(tmp_path, monkeypatch):
    model = _model(tmp_path); monkeypatch.setattr(piper.shutil, "which", lambda _: "/usr/bin/piper")
    def bad_run(command, **kwargs):
        Path(command[command.index("--output_file") + 1]).write_bytes(b"not-wav")
        class Result: returncode = 0
        return Result()
    monkeypatch.setattr(piper.subprocess, "run", bad_run)
    target = tmp_path / "profile" / "piper.wav"
    with pytest.raises(ValueError, match="WAV"): piper.synthesize_sample(model, "Texto.", target)
    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(b"keep")
    with pytest.raises(FileExistsError): piper.synthesize_sample(model, "Texto.", target)
    assert target.read_bytes() == b"keep"


def test_synthesis_does_not_clobber_destination_created_during_publish(tmp_path, monkeypatch):
    model = _model(tmp_path)
    monkeypatch.setattr(piper.shutil, "which", lambda _: "/usr/bin/piper")

    def fake_run(command, **kwargs):
        _wav(Path(command[command.index("--output_file") + 1]))
        class Result:
            returncode = 0
        return Result()

    monkeypatch.setattr(piper.subprocess, "run", fake_run)
    target = tmp_path / "profile" / "piper.wav"
    real_link = piper.os.link

    def competing_link(source, destination):
        Path(destination).write_bytes(b"created-by-another-process")
        return real_link(source, destination)

    monkeypatch.setattr(piper.os, "link", competing_link)
    with pytest.raises(FileExistsError, match="não será sobrescrito"):
        piper.synthesize_sample(model, "Texto.", target)
    assert target.read_bytes() == b"created-by-another-process"
    assert not list(target.parent.glob(".piper-*.wav"))
