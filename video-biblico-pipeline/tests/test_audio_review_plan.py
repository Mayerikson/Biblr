from vbp.audio_review_plan import plan_audio_review


def test_missing_evidence():
    result = plan_audio_review({})
    assert "ORIGINAL_PEAK_UNAVAILABLE" in result["flags"]
    assert "SPECTRUM_UNAVAILABLE" in result["flags"]
    assert not result["effects_authorized"]


def test_peak_and_full_scale():
    result = plan_audio_review({"original": {"status": "MEASURED", "true_peak_dbtp": -1},
                                "normalized_pcm": {"full_scale_samples": 3},
                                "spectrum": {"status": "MEASURED"}})
    assert result["flags"] == ["REVIEW_PEAK_HEADROOM", "REVIEW_NORMALIZED_FULL_SCALE"]
    assert "clipping" in result["unassessed"]
    assert result["recommended_action"] == "PRESERVE_PENDING_REVIEW"
    assert not result["effects_authorized"]
