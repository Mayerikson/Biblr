import hashlib

from vbp.audio_benchmark_cases import plan_audio_benchmark
from vbp.voice_benchmark import TEXT_DIGEST, REVIEW_FIELDS

def test_protocol_reuses_legacy_and_binds_text():
    plan = plan_audio_benchmark()
    assert plan["status"] == "NOT_RUN"
    assert plan["dispatch_authorized"] is False
    assert len({case["case_id"] for case in plan["cases"]}) == 5
    assert plan["cases"][0]["text_sha256"] == TEXT_DIGEST
    for case in plan["cases"]:
        assert case["text_sha256"] == hashlib.sha256(case["text"].encode("utf-8")).hexdigest()
        assert case["review_fields"] == list(REVIEW_FIELDS)

def test_plan_is_independent():
    plan = plan_audio_benchmark()
    plan["cases"][0]["review_fields"].clear()
    assert plan_audio_benchmark()["cases"][0]["review_fields"] == list(REVIEW_FIELDS)
