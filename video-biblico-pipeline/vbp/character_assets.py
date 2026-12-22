"""Read-only character reference validation using the existing asset registry."""
from pathlib import Path

from .asset_registry import RIGHTS, load_registry, validate_registry
from .visual_bible import VisualBibleError, validate_character_bible


def validate_character_assets(ep_dir: Path, characters: list, references: dict) -> dict:
    """Check pinned image assets without granting artistic or publication approval."""
    identities = validate_character_bible(characters)
    valid, errors = validate_registry(ep_dir)
    if not valid:
        raise VisualBibleError("; ".join(errors))
    registry = load_registry(ep_dir)
    assets = {}
    for asset in registry["assets"]:
        asset_id = asset.get("asset_id")
        if not isinstance(asset_id, str) or not asset_id or asset_id in assets:
            raise VisualBibleError("asset_id invalid or duplicate")
        assets[asset_id] = asset
    if not isinstance(references, dict) or set(references) != set(identities):
        raise VisualBibleError("character reference coverage mismatch")
    for entity_id, refs in references.items():
        if not isinstance(refs, list) or not refs:
            raise VisualBibleError(f"{entity_id}: missing references")
        seen = set()
        for ref in refs:
            if not isinstance(ref, dict) or not isinstance(ref.get("asset_id"), str):
                raise VisualBibleError("invalid character reference")
            asset_id = ref["asset_id"]
            asset = assets.get(asset_id)
            if asset_id in seen or asset is None or asset.get("kind") != "image":
                raise VisualBibleError("duplicate or missing image reference")
            seen.add(asset_id)
            if asset.get("rights_status") not in RIGHTS - {"NOT_CONFIRMED"}:
                raise VisualBibleError("invalid reference rights")
            if ref.get("sha256") != asset.get("sha256"):
                raise VisualBibleError("reference hash mismatch")
            for key in ("identity_version", "wardrobe_version"):
                if ref.get(key) != identities[entity_id][key]:
                    raise VisualBibleError(f"reference {key} mismatch")
    return {"status": "PASS", "character_count": len(identities),
            "artistic_status": "NOT_ASSESSED", "publication_eligible": False}
