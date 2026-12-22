from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import pytest
from vbp.multimodal.evidence_catalog import store_audiovisual_sample, load_evidence, MAX_RECORD_BYTES
from vbp.audiovisual_quality import IDENTITY, QUALITY_FIRST_CRITERIA

def fixture():
    media = b"synthetic media"
    identity = {k: "fixture" for k in IDENTITY}
    row = dict(identity, status="COMPLETED", duration_seconds="8", actual_cost_brl="0")
    review = dict(identity=identity, output_sha256=sha256(media).hexdigest(),
                  usable_seconds="6", checks={k: {"status":"PASS","reason":"fixture"} for k in QUALITY_FIRST_CRITERIA})
    return row, review, media

def test_concurrent_publication(tmp_path):
    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(lambda _: store_audiovisual_sample(tmp_path,*fixture()), range(12)))
    assert len(set(ids)) == 1
    assert load_evidence(tmp_path,ids[0])["sample"]["usable_seconds"] == "6"
    assert len(list(tmp_path.iterdir())) == 1

def test_oversized_record(tmp_path):
    data = b"x" * (MAX_RECORD_BYTES+1)
    digest = sha256(data).hexdigest()
    (tmp_path / (digest+".json")).write_bytes(data)
    with pytest.raises(ValueError, match="too large"):
        load_evidence(tmp_path,digest)
