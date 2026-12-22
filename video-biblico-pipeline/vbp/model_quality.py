import json
from hashlib import sha256
from collections.abc import Mapping


CRITERIA = ("factual_accuracy", "evidence_fidelity", "task_quality", "unsupported_claims", "rights_claims")
TASKS = ("evidence-bound-facts", "documentary-narration", "hybrid-storyboard")


def review_model_output(row, review):
    if not isinstance(row, Mapping) or not isinstance(review, Mapping):
        raise ValueError("Invalid benchmark review")
    raw = row.get("raw_output")
    if row.get("status") != "COMPLETED" or not isinstance(raw, str) or not raw.strip():
        raise ValueError("Completed output required")
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid JSON output") from exc
    if not isinstance(payload, dict):
        raise ValueError("JSON object required")
    digest = sha256(raw.encode("utf-8")).hexdigest()
    identity = {key: row.get(key) for key in ("provider", "model", "case_id", "dataset_version", "prompt_sha256")}
    if any(not isinstance(v, str) or not v.strip() for v in identity.values()) or identity["case_id"] not in TASKS:
        raise ValueError("Invalid benchmark identity")
    if review.get("output_sha256") != digest or review.get("identity") != identity:
        raise ValueError("Review does not match output")
    checks = review.get("checks")
    if not isinstance(checks, Mapping) or set(checks) != set(CRITERIA):
        raise ValueError("All quality criteria required")
    for record in checks.values():
        if not isinstance(record, Mapping) or record.get("status") not in ("PASS", "FAIL", "UNKNOWN"):
            raise ValueError("Invalid quality status")
        if not isinstance(record.get("reason"), str) or not record["reason"].strip():
            raise ValueError("Review reason required")
    states = [record["status"] for record in checks.values()]
    status = "BLOCKED" if "FAIL" in states else "INSUFFICIENT_DATA" if "UNKNOWN" in states else "READY_FOR_HUMAN_REVIEW"
    return {"identity": identity, "output_sha256": digest, "status": status, "checks": {k: dict(v) for k,v in checks.items()}, "automated_approval": False, "selected_model": None, "production_authorized": False}


def review_model_production(topic, checks, row, review):
    from .editorial_opportunity import review_production_feasibility
    if not isinstance(checks, Mapping) or "quality" in checks:
        raise ValueError("Quality gate must be derived from model review")
    quality = review_model_output(row, review)
    status = {"BLOCKED": "FAIL", "INSUFFICIENT_DATA": "UNKNOWN", "READY_FOR_HUMAN_REVIEW": "PASS"}[quality["status"]]
    gates = dict(checks)
    gates["quality"] = {"status": status, "evidence_ids": ["sha256:" + quality["output_sha256"]]}
    result = review_production_feasibility(topic, gates)
    result["model_quality_review"] = quality
    return result
