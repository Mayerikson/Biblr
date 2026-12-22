"""Narrative review priorities; no automatic effects or provider selection."""
from .audio_benchmark_cases import plan_audio_benchmark
from .audio_treatment import plan_treatment

_PRIORITIES = {
    "documentary": ("clarity", "natural_timbre", "steady_presence"),
    "suspense": ("preserve_pauses", "dynamic_contrast", "natural_timbre"),
    "warmth": ("emotional_nuance", "natural_timbre", "gentle_dynamics"),
    "dialogue": ("speaker_distinction", "turn_balance", "natural_timbre"),
    "instruction": ("intelligibility", "pacing", "consistent_presence"),
}


def treatment_profile(case_id: str) -> dict:
    cases = {case["case_id"]: case for case in plan_audio_benchmark()["cases"]}
    if case_id not in cases or case_id not in _PRIORITIES:
        raise ValueError("unknown narrative case")
    case = cases[case_id]
    return {"profile_version": "narrative-treatment-v1", "case_id": case_id,
            "direction": case["direction"], "priorities": list(_PRIORITIES[case_id]),
            "review_fields": case["review_fields"] + case["additional_review_fields"],
            "default_treatment": plan_treatment(), "saturation": "NOT_ASSESSED",
            "requires_per_speaker_review": case_id == "dialogue",
            "human_review_required": True, "production_approved": False}
