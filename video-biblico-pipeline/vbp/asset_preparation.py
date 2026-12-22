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


def prepare_existing_character_assets(technique, scene, episode_dir, frames):
    """Delegate to existing loaders, preserving their native result."""
    from . import character_motion, character_rigging
    handlers = {
        "character_2d": character_motion.prepare_character_assets,
        "rigged_2d": character_rigging.prepare_rig_assets,
        "multi_rig_2d": character_rigging.prepare_multi_rig_assets,
    }
    if not isinstance(technique, str) or technique not in handlers:
        raise ValueError("technique has no character asset preparer")
    return handlers[technique](scene, episode_dir, frames)


def apply_existing_mask(image, mask):
    """Combine an authorized supplied mask with existing alpha, without segmentation."""
    from PIL import ImageChops
    if image.size != mask.size or mask.mode != "L":
        raise ValueError("mask must be grayscale and match image dimensions")
    if image.width * image.height > 16_777_216:
        raise ValueError("asset exceeds pixel limit")
    result = image.convert("RGBA")
    result.putalpha(ImageChops.multiply(result.getchannel("A"), mask))
    return result


def masked_asset_identity(source_sha256, mask_sha256):
    """Deterministic cache identity; does not grant derivative rights."""
    import hashlib
    import re
    for digest in (source_sha256, mask_sha256):
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("invalid source or mask hash")
    return hashlib.sha256(
        f"pillow-alpha-multiply-v1:{source_sha256}:{mask_sha256}".encode("ascii")
    ).hexdigest()
