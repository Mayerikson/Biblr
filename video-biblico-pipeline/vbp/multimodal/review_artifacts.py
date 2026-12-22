"""Build evidence from the existing audiovisual review, not an asserted score."""
from ..audiovisual_quality import review_audiovisual_output

def audiovisual_sample(row, review, media_bytes, *, profile="quality_first_av_v1",
                       has_dialogue=None):
    result = review_audiovisual_output(row, review, media_bytes, profile=profile,
                                      has_dialogue=has_dialogue)
    return {
        "identity": result["identity"],
        "output_sha256": result["output_sha256"],
        "review_profile": profile,
        "status": result["status"],
        "checks": result["checks"],
        "not_applicable": result.get("not_applicable", []),
        "usable_seconds": result["usable_seconds"],
        "cost_per_usable_second_brl": result["cost_per_usable_second_brl"],
        "human_review_authenticated": False,
        "quality_score": None,
        "production_authorized": False,
    }
