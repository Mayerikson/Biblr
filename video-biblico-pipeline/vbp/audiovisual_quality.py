"""Offline audiovisual review contract; no automated artistic approval."""
from collections.abc import Mapping
from hashlib import sha256
from decimal import Decimal
from .multimodal.contracts import decimal_amount

CRITERIA = ("lighting", "composition", "camera", "motion", "temporal_consistency",
            "narrative_fidelity", "visual_artifacts")
QUALITY_FIRST_CRITERIA = CRITERIA + ("visual_naturalness", "acting", "speech_prosody",
                                     "intelligibility", "audio_balance", "lip_sync")
IDENTITY = ("provider", "model", "technique", "case_id", "dataset_version", "prompt_sha256")

def review_audiovisual_output(row, review, media_bytes, *, profile="visual_v1", has_dialogue=None):
    if profile not in ("visual_v1", "quality_first_av_v1"):
        raise ValueError("unknown review profile")
    criteria = CRITERIA if profile == "visual_v1" else QUALITY_FIRST_CRITERIA
    if profile == "quality_first_av_v1":
        if has_dialogue is not None and not isinstance(has_dialogue, bool):
            raise ValueError("invalid dialogue applicability")
        if has_dialogue is False:
            criteria = tuple(k for k in criteria if k not in ("speech_prosody", "intelligibility", "lip_sync"))
    elif has_dialogue is not None:
        raise ValueError("dialogue applicability requires extended profile")
    if not isinstance(row, Mapping) or not isinstance(review, Mapping):
        raise ValueError("invalid review")
    if row.get("status") != "COMPLETED" or not isinstance(media_bytes, bytes) or not media_bytes:
        raise ValueError("completed media required")
    identity = {key: row.get(key) for key in IDENTITY}
    if any(not isinstance(v, str) or not v.strip() for v in identity.values()):
        raise ValueError("invalid benchmark identity")
    digest = sha256(media_bytes).hexdigest()
    if review.get("identity") != identity or review.get("output_sha256") != digest:
        raise ValueError("review does not match media")
    if profile == "quality_first_av_v1" and has_dialogue is False:
        if row.get("has_dialogue") is not False or review.get("has_dialogue") is not False:
            raise ValueError("dialogue applicability must match benchmark and review")
    checks = review.get("checks")
    if not isinstance(checks, Mapping) or set(checks) != set(criteria):
        raise ValueError("all audiovisual criteria required")
    for record in checks.values():
        if not isinstance(record, Mapping) or record.get("status") not in ("PASS","FAIL","UNKNOWN"):
            raise ValueError("invalid criterion status")
        if not isinstance(record.get("reason"), str) or not record["reason"].strip():
            raise ValueError("review reason required")
    duration = decimal_amount(row.get("duration_seconds"), field_name="duration_seconds")
    usable = decimal_amount(review.get("usable_seconds"), field_name="usable_seconds")
    if duration <= 0 or usable > duration:
        raise ValueError("invalid usable duration")
    cost = row.get("actual_cost_brl")
    cost = None if cost is None else decimal_amount(cost, field_name="actual_cost_brl")
    states = [r["status"] for r in checks.values()]
    status = "BLOCKED" if "FAIL" in states or usable == 0 else (
        "INSUFFICIENT_DATA" if "UNKNOWN" in states else "READY_FOR_HUMAN_REVIEW")
    return {**({"not_applicable": sorted(set(QUALITY_FIRST_CRITERIA) - set(criteria))} if profile == "quality_first_av_v1" else {}), **({"review_profile": profile} if profile != "visual_v1" else {}), "identity": identity, "output_sha256": digest, "status": status,
            "checks": {k: dict(v) for k,v in checks.items()},
            "usable_seconds": str(usable),
            "cost_per_usable_second_brl": str(cost / usable) if cost is not None and usable > 0 else None,
            "automated_approval": False, "production_authorized": False,
            "publication_eligible": False}
