from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import wave

import pytest

from vbp import cli, local_piper_voice


def _model(tmp_path: Path) -> Path:
    model = tmp_path / "pt_BR-test.onnx"
    model.write_bytes(b"fake-onnx-model")
    Path(str(model) + ".json").write_text(
        json.dumps({"audio": {"sample_rate": 22050}}), encoding="utf-8"
    )
    return model


def _wav(path: Path) -> None:
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(22050)
        audio.writeframes(b"\x00\x00" * 2205)


def test_voice_cli_supports_local_piper_bind_synthesize_score_select(tmp_path, monkeypatch, capsys):
    voice_root = tmp_path / "voices"
    voice_root.mkdir()
    monkeypatch.setattr(cli, "load_config", lambda _: SimpleNamespace(voice_library=voice_root))
    model = _model(tmp_path)
    output = tmp_path / "sample.wav"

    assert cli.main(["voice", "bind", "--profile", "pilot", "--provider", "piper",
                     "--model-path", str(model)]) == 0
    monkeypatch.setattr(local_piper_voice.shutil, "which", lambda _: "/usr/bin/piper")

    def fake_run(command, **kwargs):
        _wav(Path(command[command.index("--output_file") + 1]))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(local_piper_voice.subprocess, "run", fake_run)
    assert cli.main(["voice", "piper-synthesize", "--profile", "pilot", "--text", "Amostra de teste.",
                     "--output", str(output)]) == 0
    assert output.is_file()
    assert output.with_suffix(".wav.receipt.json").is_file()

    assert cli.main(["voice", "score", "--profile", "pilot", "--provider", "piper",
                     "--naturalness", "4", "--emotion", "4", "--style-match", "5",
                     "--cleanliness", "4", "--auditor", "editor", "--source", str(output)]) == 0
    result = json.loads(capsys.readouterr().out.splitlines()[-1]) if False else None

    with pytest.raises(ValueError, match="confirm-rights"):
        cli.main(["voice", "select", "--profile", "pilot", "--provider", "piper",
                  "--reviewer", "editor", "--rights-evidence", "license:pilot"])
    assert cli.main(["voice", "select", "--profile", "pilot", "--provider", "piper",
                     "--reviewer", "editor", "--rights-evidence", "license:pilot",
                     "--confirm-rights"]) == 0
