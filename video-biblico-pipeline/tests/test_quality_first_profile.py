from hashlib import sha256
import pytest
from vbp.audiovisual_quality import (
    CRITERIA, QUALITY_FIRST_CRITERIA, IDENTITY, review_audiovisual_output,
)

def fixture(criteria):
    media = b"synthetic fixture, not decoded media"
    identity = {k: "fixture" for k in IDENTITY}
    row = dict(identity, status="COMPLETED", duration_seconds="8", actual_cost_brl="0")
    review = dict(identity=identity, output_sha256=sha256(media).hexdigest(),
                  usable_seconds="8", checks={k: {"status": "PASS", "reason": "synthetic"} for k in criteria})
    return row, review, media

def test_legacy_unchanged():
    result = review_audiovisual_output(*fixture(CRITERIA))
    assert "review_profile" not in result
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"

def test_extended_profile():
    result = review_audiovisual_output(*fixture(QUALITY_FIRST_CRITERIA), profile="quality_first_av_v1")
    assert result["review_profile"] == "quality_first_av_v1"
    assert not result["production_authorized"]
    assert not result["publication_eligible"]

@pytest.mark.parametrize("state,expected", [("FAIL","BLOCKED"),("UNKNOWN","INSUFFICIENT_DATA")])
def test_audio_gate(state, expected):
    row, review, media = fixture(QUALITY_FIRST_CRITERIA)
    review["checks"]["audio_balance"]["status"] = state
    assert review_audiovisual_output(row, review, media, profile="quality_first_av_v1")["status"] == expected

def test_missing_extended_criteria():
    with pytest.raises(ValueError):
        review_audiovisual_output(*fixture(CRITERIA), profile="quality_first_av_v1")

def test_unknown_profile():
    with pytest.raises(ValueError):
        review_audiovisual_output(*fixture(CRITERIA), profile="unknown")


def test_no_dialogue():
    omitted = {"speech_prosody", "intelligibility", "lip_sync"}
    row, review, media = fixture(tuple(k for k in QUALITY_FIRST_CRITERIA if k not in omitted))
    row["has_dialogue"] = review["has_dialogue"] = False
    result = review_audiovisual_output(row, review, media, profile="quality_first_av_v1", has_dialogue=False)
    assert set(result["not_applicable"]) == omitted
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"

def test_no_dialogue_requires_matching_evidence():
    row, review, media = fixture(QUALITY_FIRST_CRITERIA)
    row["has_dialogue"] = False
    review["has_dialogue"] = True
    with pytest.raises(ValueError):
        review_audiovisual_output(row, review, media, profile="quality_first_av_v1", has_dialogue=False)

def test_dialogue_requires_full_criteria():
    row, review, media = fixture(CRITERIA)
    with pytest.raises(ValueError):
        review_audiovisual_output(row, review, media, profile="quality_first_av_v1", has_dialogue=True)
