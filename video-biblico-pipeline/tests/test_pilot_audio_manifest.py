import hashlib
import json
import subprocess
import sys
import wave
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "multi_character_pilot.py"

@pytest.mark.parametrize("fault,expected", [
    ("digest", "Audio digest mismatch"),
    ("path", "Expected local WAV filename"),
    ("duplicate", "Invalid or duplicate scene"),
    ("duration", "Expected four-second"),
    ("oversize", "Manifest exceeds pilot limit"),
])
def test_invalid_audio_manifest(tmp_path, fault, expected):
    wav = tmp_path / "sample.wav"
    with wave.open(str(wav), "wb") as audio:
        audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(352800 if fault != "duration" else 88200))
    digest = hashlib.sha256(wav.read_bytes()).hexdigest()
    entries = [dict(scene=i, text="Teste", wav=wav.name, sha256=digest)
               for i in (1, 2, 3)]
    if fault == "digest":
        entries[0]["sha256"] = "0" * 64
    elif fault == "path":
        entries[0]["wav"] = "../sample.wav"
    elif fault == "duplicate":
        entries[1]["scene"] = 1
    manifest = tmp_path / "manifest.json"
    manifest.write_text(" " * 16385 if fault == "oversize" else json.dumps(entries))
    result = subprocess.run([sys.executable, str(SCRIPT), "--audio-manifest", str(manifest)],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode != 0
    assert expected in result.stderr
