"""Technique-neutral preparation planning; no rendering or provider calls."""
TECHNIQUES = {
    "text_to_video": (),
    "image_to_video": ("reference_image",),
    "layered_2d": ("layers",),
    "character_2d": ("character_assets",),
    "rigged_2d": ("rig_assets",),
    "multi_rig_2d": ("multi_rig_assets",),
    "3d": ("scene_3d",),
    "motion_graphics": (),
    "stock_video": ("video_asset",),
}

def plan_asset_preparation(technique, available=()):
    """Describe missing inputs without treating declarations as validated assets."""
    if not isinstance(technique, str) or technique not in TECHNIQUES:
        raise ValueError("unknown production technique")
    if not isinstance(available, (tuple, list)) or any(
        not isinstance(item, str) for item in available
    ):
        raise ValueError("invalid available asset declarations")
    required = TECHNIQUES[technique]
    return {
        "technique": technique,
        "required": list(required),
        "reuse_candidates": [item for item in required if item in available],
        "missing": [item for item in required if item not in available],
        "validation_status": "NOT_RUN",
        "publication_eligible": False,
    }
