from types import SimpleNamespace
import pytest
from vbp.multimodal import evidence_preview as module

def setup(monkeypatch, capability="video_production", status="PASS"):
    request = SimpleNamespace(capability=capability, operation="text_to_video")
    decision = SimpleNamespace(provider_id="p", model_id="m", status=status)
    monkeypatch.setattr(module, "decide_route", lambda *a, **k: decision)
    sample = {"identity": {"provider":"p","model":"m","technique":"text_to_video",
                           "dataset_version":"v1","case_id":"case"}, "status":"READY_FOR_HUMAN_REVIEW"}
    monkeypatch.setattr(module, "load_evidence", lambda *a: {"sample":sample})
    return request, decision, sample

def test_advisory_only(monkeypatch):
    request, decision, _ = setup(monkeypatch)
    result = module.preview_with_evidence(request,None,None,["a","a"],dataset_version="v1")
    assert result["decision"] is decision
    assert len(result["evidence"]) == 1
    assert result["evidence"][0]["freshness_status"] == "NOT_VERIFIED"
    assert not result["quality_override"]
    assert not result["dispatch_authorized"]

def test_no_cross_dataset(monkeypatch):
    request, _, _ = setup(monkeypatch)
    assert module.preview_with_evidence(request,None,None,["a"],dataset_version="v2")["evidence"] == []

def test_no_cross_model(monkeypatch):
    request, _, sample = setup(monkeypatch)
    sample["identity"]["model"] = "other"
    assert module.preview_with_evidence(request,None,None,["a"],dataset_version="v1")["evidence"] == []

def test_no_cross_capability(monkeypatch):
    request, _, _ = setup(monkeypatch, capability="voice")
    assert module.preview_with_evidence(request,None,None,["a"],dataset_version="v1")["evidence"] == []

def test_no_approval_override(monkeypatch):
    request, decision, _ = setup(monkeypatch,status="NEEDS_APPROVAL")
    result = module.preview_with_evidence(request,None,None,["a"],dataset_version="v1")
    assert result["decision"] is decision
    assert not result["dispatch_authorized"]

def test_bounded_lookup(monkeypatch):
    request, _, _ = setup(monkeypatch)
    with pytest.raises(ValueError):
        module.preview_with_evidence(request,None,None,["a"]*101,dataset_version="v1")
