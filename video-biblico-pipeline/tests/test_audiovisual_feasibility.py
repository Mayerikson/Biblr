from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest
from vbp.audiovisual_feasibility import preview_audiovisual
from vbp.multimodal.contracts import CapabilityRequest, ProviderCapability, PriceQuote
from vbp.multimodal.registry import ProviderRegistry

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def request(operation="text_to_video", capability="video_production"):
    return CapabilityRequest("scene-1", capability, operation, "neutral",
                             "automatic", "synthetic-1")

def candidate(operation="text_to_video", cost=0, commercial=True, enabled=True):
    return ProviderCapability("synthetic", "model", {"video_production"}, {operation},
        None if cost is None else PriceQuote(Decimal(cost), "BRL", "operation",
            "synthetic fixture", NOW, NOW+timedelta(days=1)),
        quality_score=0.8, enabled=enabled, commercial_use=commercial,
        commercial_terms_source="synthetic fixture" if commercial else None,
        commercial_terms_verified_at=NOW if commercial else None,
        commercial_terms_valid_until=NOW+timedelta(days=1) if commercial else None)

def test_zero_cost_preview_never_authorizes():
    result = preview_audiovisual(request(), ProviderRegistry([candidate()]), now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["assets"]["required"] == []
    assert result["quota_status"] == result["artistic_status"] == "NOT_ASSESSED"
    assert not result["dispatch_authorized"] and not result["publication_eligible"]

@pytest.mark.parametrize("kwargs", [{"cost":None},{"commercial":False},{"enabled":False}])
def test_ineligible_candidates(kwargs):
    result = preview_audiovisual(request(), ProviderRegistry([candidate(**kwargs)]), now=NOW)
    assert result["status"] == "BLOCKED"
    assert not result["dispatch_authorized"]

def test_paid_candidate_not_authorized():
    result = preview_audiovisual(request(), ProviderRegistry([candidate(cost=1)]), now=NOW)
    assert result["status"] != "READY_FOR_HUMAN_REVIEW"
    assert not result["dispatch_authorized"]

def test_reference_required_only_for_image_to_video():
    op = "image_to_video"
    registry = ProviderRegistry([candidate(op)])
    assert preview_audiovisual(request(op), registry, now=NOW)["reason"] == "missing_asset_declarations"
    result = preview_audiovisual(request(op), registry, available=["reference_image"], now=NOW)
    assert result["status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["assets"]["validation_status"] == "NOT_RUN"

def test_deadline_and_stale_quote():
    registry = ProviderRegistry([candidate()])
    assert preview_audiovisual(request(), registry, now=NOW, deadline_seconds=5,
        workload_seconds={("synthetic","model"):10})["status"] == "BLOCKED"
    assert preview_audiovisual(request(), registry, now=NOW+timedelta(days=2))["status"] == "BLOCKED"

def test_invalid_capability():
    with pytest.raises(ValueError):
        preview_audiovisual(request(capability="text"), ProviderRegistry(), now=NOW)
