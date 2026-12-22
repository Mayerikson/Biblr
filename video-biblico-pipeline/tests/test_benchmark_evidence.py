from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
import pytest
from vbp.multimodal.benchmark_evidence import compare_task_evidence

NOW = datetime(2026, 12, 22, tzinfo=timezone.utc)

class Registry:
    def get(self, provider, model):
        if provider == "fixture" and model in ("a", "b"):
            return SimpleNamespace(enabled=True, capabilities={"voice"}, operations={"narration"})

def record(model, score):
    return dict(provider_id="fixture", model_id=model, model_version="1",
                capability="voice", operation="narration", dataset_version="1",
                protocol_version="1", review_profile="voice", review_status="HUMAN_REVIEWED",
                valid_until=NOW + timedelta(days=1),
                samples={str(i): {"quality": score, "output_sha256": str(i)*64} for i in range(3)})

def compare(a,b):
    return compare_task_evidence(Registry(), a,b,now=NOW)

@pytest.mark.parametrize("score,status", [("0.9","CHALLENGER_QUALITY_ADVANTAGE"),
    ("0.71","WITHIN_MARGIN"),("0.5","CHAMPION_QUALITY_ADVANTAGE")])
def test_comparison(score,status):
    result = compare(record("a","0.7"),record("b",score))
    assert result["status"] == status
    assert not result["automatic_promotion"]
    assert not result["dispatch_authorized"]

def test_stale():
    b = record("b","0.9")
    b["valid_until"] = NOW
    assert compare(record("a","0.7"),b)["status"] == "INSUFFICIENT_DATA"

def test_different_cases():
    b = record("b","0.9")
    b["samples"]["other"] = b["samples"].pop("0")
    with pytest.raises(ValueError):
        compare(record("a","0.7"),b)

def test_unreviewed():
    b = record("b","0.9")
    b["review_status"] = "UNKNOWN"
    assert compare(record("a","0.7"),b)["status"] == "INSUFFICIENT_DATA"

def test_small_sample():
    a,b = record("a","0.7"),record("b","0.9")
    for r in (a,b):
        r["samples"].pop("0")
    assert compare(a,b)["status"] == "INSUFFICIENT_DATA"
