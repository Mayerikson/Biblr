from vbp.audio_match import plan_loudness_match


def measured(lufs, peak):
    return {"status": "MEASURED", "integrated_lufs": lufs, "true_peak_dbtp": peak}


def test_match():
    result = plan_loudness_match(measured(-23, -3), measured(-20, -1))
    assert result["gain_a_db"] == 0
    assert result["gain_b_db"] == -3
    assert not result["matched_verified"]


def test_peak_headroom():
    result = plan_loudness_match(measured(-23, -1), measured(-23, -3))
    assert result["gain_a_db"] == result["gain_b_db"] == -1


def test_unavailable_and_limit():
    assert plan_loudness_match({}, measured(-23, -3))["reason"] == "MEASUREMENT_UNAVAILABLE"
    assert plan_loudness_match(measured(-40, -20), measured(-20, -3))["reason"] == "ATTENUATION_LIMIT"
