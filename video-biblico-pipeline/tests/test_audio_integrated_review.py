import math
import json
import shutil
import wave
import pytest
from vbp.audio_integrated_review import technical_gate, run_audio_review


def test_gate():
    preview = {"comparison": {"flags": ["LOUDNESS_MISMATCH"]},
               "peak_protection_verified": True, "original_sha256": "a", "preview_sha256": "b"}
    listening = {"matched_verified": True, "copies": [{"source_sha256": "a"}, {"source_sha256": "b"}]}
    assert technical_gate(preview, listening)["status"] == "READY_FOR_HUMAN_REVIEW"
    assert not technical_gate(preview, listening)["production_approved"]
    assert technical_gate({}, {})["status"] == "BLOCKED"
    listening["copies"][0]["source_sha256"] = "wrong"
    assert technical_gate(preview, listening)["status"] == "BLOCKED"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg unavailable")
def test_integrated(tmp_path):
    source = tmp_path / "source.wav"
    with wave.open(str(source), "wb") as wav:
        wav.setparams((1, 3, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(int(1000000 * math.sin(2*math.pi*1000*i/48000)).to_bytes(
            3, "little", signed=True) for i in range(48000*4)))
    original = source.read_bytes()
    result = run_audio_review(source, tmp_path / "review", case_id="documentary")
    assert result["gate"]["status"] == "READY_FOR_HUMAN_REVIEW"
    assert json.loads((tmp_path / "review" / "review.json").read_text(encoding="utf-8")) == result
    assert source.read_bytes() == original
    assert not result["gate"]["production_approved"]
