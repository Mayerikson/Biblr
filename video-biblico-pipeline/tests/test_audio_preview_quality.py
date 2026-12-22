from vbp.audio_preview_quality import compare_preview


def test_regression():
    result = compare_preview({"samples": 100, "full_scale_samples": 0},
                             {"samples": 100, "full_scale_samples": 2},
                             {"integrated_lufs": -23, "true_peak_dbtp": -3},
                             {"integrated_lufs": -20, "true_peak_dbtp": -1})
    assert result["flags"] == ["FULL_SCALE_INCREASE", "REVIEW_PEAK_HEADROOM", "LOUDNESS_MISMATCH"]
    assert result["deltas"]["integrated_lufs"] == 3
    assert not result["production_approved"]


def test_missing():
    result = compare_preview({}, {}, {}, {})
    assert result["loudness_within_half_lu"] is None
    assert "LOUDNESS_COMPARISON_UNAVAILABLE" in result["flags"]
    assert not result["perceptual_quality_assessed"]
