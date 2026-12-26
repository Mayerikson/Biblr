"""Offline OI character preflight, adapted from e833ecc/modeljutsu-lab/characters.py."""

from pathlib import Path

from vbp.asset_registry import RIGHTS, load_registry, validate_registry


def check_characters(ep_dir: Path, records: list) -> dict:
    """Check parsed declarations against a trusted, stable episode directory."""
    if not isinstance(records, list) or not 1 <= len(records) <= 4:
        raise ValueError("Expected one to four characters")
    assets = {}
    for asset in load_registry(ep_dir)["assets"]:
        key = asset.get("asset_id")
        if not isinstance(key, str) or not key.strip() or key in assets:
            raise ValueError("Missing or duplicate asset ID")
        assets[key] = asset

    result = []
    seen = set()
    for record in records:
        if not isinstance(record, dict) or record.get("authorized") is not True:
            raise ValueError("Explicit authorization required")
        key = record.get("id")
        if not isinstance(key, str) or not key.strip() or key != key.strip() or key in seen:
            raise ValueError("Invalid or duplicate character ID")
        seen.add(key)
        name = record.get("image")
        if (not isinstance(name, str) or Path(name).name != name or "\\" in name
                or ":" in name or Path(name).suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}
                or (ep_dir / name).is_symlink()):
            raise ValueError("Expected a direct image file")
        asset_id = record.get("asset_id")
        asset = assets.get(asset_id) if isinstance(asset_id, str) else None
        if not asset or asset.get("file") != name or asset.get("kind") != "image":
            raise ValueError("Image not bound to registry entry")
        if (asset.get("rights_status") not in RIGHTS - {"NOT_CONFIRMED"}
                or any(not isinstance(asset.get(k), str) or not asset[k].strip()
                       for k in ("license", "evidence"))):
            raise ValueError("Missing rights evidence")
        if record.get("sha256") != asset.get("sha256"):
            raise ValueError("Manifest hash mismatch")
        result.append({"id": key, "image": name, "sha256": asset["sha256"]})

    valid, errors = validate_registry(ep_dir)
    if not valid:
        raise ValueError("; ".join(errors))
    return {"characters": result, "artistic_status": "NOT_ASSESSED", "publication_eligible": False}
