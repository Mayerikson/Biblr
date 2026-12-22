from hashlib import sha256
import pytest
from vbp.audiovisual_quality import CRITERIA, IDENTITY, review_audiovisual_output

def fixture():
    media = b"synthetic bytes, not a real video"
    identity = {k: "synthetic-"+k for k in IDENTITY}
    row = {**identity, "status":"COMPLETED", "duration_seconds":10, "actual_cost_brl":2}
    review = {"identity":identity, "output_sha256":sha256(media).hexdigest(),
              "usable_seconds":5, "checks":{k:{"status":"PASS","reason":"synthetic"} for k in CRITERIA}}
    return row, review, media

def test_cost_and_no_approval():
    result = review_audiovisual_output(*fixture())
    assert result["cost_per_usable_second_brl"] == "0.4"
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert not result["production_authorized"] and not result["publication_eligible"]

@pytest.mark.parametrize("state,expected",[("FAIL","BLOCKED"),("UNKNOWN","INSUFFICIENT_DATA")])
def test_quality_gate(state,expected):
    row,review,media = fixture()
    review["checks"]["lighting"]["status"] = state
    assert review_audiovisual_output(row,review,media)["status"] == expected

@pytest.mark.parametrize("cost,expected",[(None,None),(0,"0")])
def test_unknown_not_zero(cost,expected):
    row,review,media = fixture()
    row["actual_cost_brl"] = cost
    assert review_audiovisual_output(row,review,media)["cost_per_usable_second_brl"] == expected

def test_media_binding():
    row,review,media = fixture()
    with pytest.raises(ValueError):
        review_audiovisual_output(row,review,media+b"changed")

def test_duration():
    row,review,media = fixture()
    review["usable_seconds"] = 11
    with pytest.raises(ValueError):
        review_audiovisual_output(row,review,media)

def test_zero_usable():
    row,review,media = fixture()
    review["usable_seconds"] = 0
    result = review_audiovisual_output(row,review,media)
    assert result["status"] == "BLOCKED"
    assert result["cost_per_usable_second_brl"] is None
