import json
from vbp.audio_analysis import parse_loudness


def test_measured_input_not_filter_output():
    data = {"input_i": "-30.2", "input_tp": "-4.1", "input_lra": "5.2",
            "output_i": "-23"}
    assert parse_loudness("log\n" + json.dumps(data)) == {
        "status": "MEASURED", "integrated_lufs": -30.2,
        "true_peak_dbtp": -4.1, "loudness_range_lu": 5.2}


def test_silence_is_not_finite_measurement():
    result = parse_loudness('{"input_i":"-inf","input_tp":"-inf","input_lra":"0"}')
    assert result["status"] == "REVIEW"
    assert result["integrated_lufs"] is None


def test_missing_metrics_are_unavailable():
    assert parse_loudness("invalid") == {"status": "UNAVAILABLE"}
