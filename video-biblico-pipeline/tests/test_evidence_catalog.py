from hashlib import sha256
import pytest
from vbp.audiovisual_quality import IDENTITY, QUALITY_FIRST_CRITERIA
from vbp.multimodal.evidence_catalog import store_audiovisual_sample, load_evidence

def fixture():
    media = b"synthetic media"
    identity = {k: "fixture" for k in IDENTITY}
    row = dict(identity, status="COMPLETED", duration_seconds="8", actual_cost_brl="0")
    review = dict(identity=identity, output_sha256=sha256(media).hexdigest(),
                  usable_seconds="6", checks={k: {"status":"PASS","reason":"fixture"} for k in QUALITY_FIRST_CRITERIA})
    return row, review, media

def test_roundtrip(tmp_path):
    digest = store_audiovisual_sample(tmp_path,*fixture())
    record = load_evidence(tmp_path,digest)
    assert record["sample"]["usable_seconds"] == "6"
    assert record["sample"]["quality_score"] is None

def test_deduplication(tmp_path):
    assert store_audiovisual_sample(tmp_path,*fixture()) == store_audiovisual_sample(tmp_path,*fixture())
    assert len(list(tmp_path.glob("*.json"))) == 1

def test_corruption(tmp_path):
    digest = store_audiovisual_sample(tmp_path,*fixture())
    (tmp_path / (digest+".json")).write_text("corrupted")
    with pytest.raises(ValueError):
        load_evidence(tmp_path,digest)
    with pytest.raises(ValueError):
        store_audiovisual_sample(tmp_path,*fixture())

def test_invalid_digest(tmp_path):
    with pytest.raises(ValueError):
        load_evidence(tmp_path,"../outside")

def test_changed_media(tmp_path):
    row,review,media = fixture()
    with pytest.raises(ValueError):
        store_audiovisual_sample(tmp_path,row,review,media+b"changed")
