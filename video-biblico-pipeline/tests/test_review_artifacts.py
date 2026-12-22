from hashlib import sha256
import pytest
from vbp.audiovisual_quality import IDENTITY, QUALITY_FIRST_CRITERIA
from vbp.multimodal.review_artifacts import audiovisual_sample

def fixture():
    media = b"synthetic media"
    identity = {k: "fixture" for k in IDENTITY}
    row = dict(identity, status="COMPLETED", duration_seconds="8", actual_cost_brl="0")
    review = dict(identity=identity, output_sha256=sha256(media).hexdigest(),
                  usable_seconds="6", checks={k: {"status":"PASS","reason":"fixture"} for k in QUALITY_FIRST_CRITERIA})
    return row, review, media

def test_bound_sample():
    row, review, media = fixture()
    result = audiovisual_sample(row, review, media)
    assert result["output_sha256"] == sha256(media).hexdigest()
    assert result["usable_seconds"] == "6"
    assert result["cost_per_usable_second_brl"] == "0"
    assert result["quality_score"] is None
    assert not result["human_review_authenticated"]
    assert not result["production_authorized"]

def test_changed_media():
    row, review, media = fixture()
    with pytest.raises(ValueError):
        audiovisual_sample(row, review, media+b"changed")

@pytest.mark.parametrize("state,expected", [("FAIL","BLOCKED"),("UNKNOWN","INSUFFICIENT_DATA")])
def test_review_status(state,expected):
    row, review, media = fixture()
    review["checks"]["audio_balance"]["status"] = state
    assert audiovisual_sample(row,review,media)["status"] == expected

def test_silent_scene():
    row,review,media = fixture()
    row["has_dialogue"] = review["has_dialogue"] = False
    for key in ("speech_prosody","intelligibility","lip_sync"):
        del review["checks"][key]
    result = audiovisual_sample(row,review,media,has_dialogue=False)
    assert set(result["not_applicable"]) == {"speech_prosody","intelligibility","lip_sync"}
