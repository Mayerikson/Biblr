import pytest
from vbp.audio_treatment_profiles import treatment_profile


@pytest.mark.parametrize("case", ["documentary", "suspense", "warmth", "dialogue", "instruction"])
def test_profile(case):
    result = treatment_profile(case)
    assert result["case_id"] == case
    assert result["default_treatment"]["status"] == "BYPASS"
    assert not result["production_approved"]
    assert result["requires_per_speaker_review"] == (case == "dialogue")


def test_unknown():
    with pytest.raises(ValueError):
        treatment_profile("unknown")
