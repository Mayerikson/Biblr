"""Read-only champion/challenger evidence comparison; no routing or dispatch."""
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal
from .contracts import decimal_amount

CONTEXT = ("capability", "operation", "dataset_version", "protocol_version", "review_profile")
IDENTITY = ("provider_id", "model_id", "model_version")

def compare_task_evidence(registry, champion, challenger, *, now, minimum_samples=3,
                          quality_margin="0.05"):
    """Compare reviewed aggregate samples, never promote automatically."""
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("timezone-aware evaluation time required")
    if type(minimum_samples) is not int or minimum_samples < 2:
        raise ValueError("minimum_samples must be at least two")
    margin = decimal_amount(quality_margin, field_name="quality_margin")
    if margin > 1:
        raise ValueError("quality margin exceeds scale")
    def validate(record):
        if not isinstance(record, Mapping):
            raise ValueError("invalid evidence")
        if any(not isinstance(record.get(k), str) or not record[k].strip() for k in CONTEXT + IDENTITY):
            raise ValueError("missing evidence identity")
        item = registry.get(record["provider_id"], record["model_id"])
        if item is None or not item.enabled or record["capability"] not in item.capabilities or record["operation"] not in item.operations:
            raise ValueError("model not registered for task")
        expires = record.get("valid_until")
        if not isinstance(expires, datetime) or expires.utcoffset() is None:
            raise ValueError("invalid evidence expiry")
        samples = record.get("samples")
        if not isinstance(samples, Mapping) or not samples:
            raise ValueError("sample evidence required")
        scores = {}
        for key, sample in samples.items():
            if not isinstance(key, str) or not key.strip() or not isinstance(sample, Mapping):
                raise ValueError("invalid sample")
            digest = sample.get("output_sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise ValueError("invalid output digest")
            score = decimal_amount(sample.get("quality"), field_name="quality")
            if score > 1:
                raise ValueError("quality exceeds scale")
            scores[key] = score
        return scores, expires > now and record.get("review_status") == "HUMAN_REVIEWED"
    a, valid_a = validate(champion)
    b, valid_b = validate(challenger)
    if any(champion[k] != challenger[k] for k in CONTEXT) or set(a) != set(b):
        raise ValueError("benchmark conditions differ")
    if all(champion[k] == challenger[k] for k in IDENTITY):
        raise ValueError("distinct model identities required")
    result = {"status": "INSUFFICIENT_DATA", "sample_count": len(a),
              "quality_delta": None, "automatic_promotion": False,
              "dispatch_authorized": False}
    if not valid_a or not valid_b or len(a) < minimum_samples:
        return result
    delta = sum((b[k] - a[k] for k in a), Decimal(0)) / len(a)
    result["quality_delta"] = str(delta)
    result["status"] = ("CHALLENGER_QUALITY_ADVANTAGE" if delta > margin else
                        "CHAMPION_QUALITY_ADVANTAGE" if delta < -margin else "WITHIN_MARGIN")
    return result
