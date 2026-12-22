import pytest
from vbp import voice_benchmark as vb
from vbp.audio_benchmark_cases import plan_audio_benchmark

def test_case_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(vb.voices, "_profile", lambda *args: {})
    monkeypatch.setattr(vb.voices, "_effective_settings", lambda *args: {})
    report = vb.benchmark(tmp_path, case_id="suspense")
    case = next(c for c in plan_audio_benchmark()["cases"] if c["case_id"] == "suspense")
    assert report["text_sha256"] == case["text_sha256"]
    assert report["text"] == case["text"]
    assert report["human_review_required"]
    assert vb.benchmark(tmp_path)["text_sha256"] == vb.TEXT_DIGEST

@pytest.mark.parametrize("case_id", ["unknown", "dialogue"])
def test_unsupported_case(tmp_path, case_id):
    with pytest.raises(ValueError):
        vb.benchmark(tmp_path, case_id=case_id)
