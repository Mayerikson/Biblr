from vbp.audio_artifact_indicators import artifact_indicators


def test_missing_and_low_indicators():
    for measurements in ({}, {"normalized_pcm": {"full_scale_samples": 0},
                              "spectrum": {"band_fraction": {"high": 0.01},
                                           "quiet_nonzero_rms_dbfs_median": -70}}):
        result = artifact_indicators(measurements)
        assert all(result[k]["status"] == "NOT_ASSESSED" for k in ("noise", "sibilance", "clipping"))
        assert not result["effects_authorized"]


def test_review_indicators():
    result = artifact_indicators({"normalized_pcm": {"full_scale_samples": 4},
                                  "spectrum": {"band_fraction": {"high": 0.3},
                                               "quiet_nonzero_rms_dbfs_median": -50}})
    assert all(result[k]["status"] == "REVIEW" for k in ("noise", "sibilance", "clipping"))
    assert not result["thresholds_calibrated"]
    assert result["human_review_required"]
