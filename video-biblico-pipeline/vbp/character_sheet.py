"""Technique-neutral character sheet planning; no model calls or visual approval."""
from .visual_bible import validate_character_bible, VisualBibleError

REQUIRED_VIEWS = ("face_front", "body_front", "body_profile", "body_back",
                  "face_three_quarter", "expression_neutral", "expression_joy",
                  "expression_concern")


def plan_character_sheet(characters: list) -> dict:
    identities = validate_character_bible(characters)
    slots = []
    for entity_id, identity in identities.items():
        for view in REQUIRED_VIEWS:
            slots.append({
                "entity_id": entity_id,
                "identity_version": identity["identity_version"],
                "wardrobe_version": identity["wardrobe_version"],
                "view": view,
                "prompt": f"{identity['appearance']}; {identity['wardrobe']}; "
                          f"reference view: {view.replace('_', ' ')}; "
                          "preserve identity and proportions; plain background",
            })
    return {"schema_version": "biblr.character_sheet.v1", "slots": slots,
            "generation_status": "NOT_RUN", "artistic_status": "NOT_ASSESSED",
            "publication_eligible": False}


def validate_sheet_coverage(characters: list, references: dict) -> dict:
    """Validate declared view coverage only; asset integrity is a separate gate."""
    identities = validate_character_bible(characters)
    if not isinstance(references, dict) or set(references) != set(identities):
        raise VisualBibleError("character sheet identity coverage mismatch")
    missing = {}
    for entity_id, refs in references.items():
        if not isinstance(refs, list):
            raise VisualBibleError("invalid sheet references")
        views = set()
        for ref in refs:
            if not isinstance(ref, dict) or ref.get("view") not in REQUIRED_VIEWS:
                raise VisualBibleError("invalid sheet view")
            view = ref["view"]
            if view in views:
                raise VisualBibleError("duplicate sheet view")
            views.add(view)
            for key in ("identity_version", "wardrobe_version"):
                if ref.get(key) != identities[entity_id][key]:
                    raise VisualBibleError("sheet version mismatch")
        missing[entity_id] = sorted(set(REQUIRED_VIEWS) - views)
    return {"coverage_status": "PASS" if not any(missing.values()) else "NOT_ASSESSED",
            "missing_views": missing, "artistic_status": "NOT_ASSESSED",
            "publication_eligible": False}


def validate_character_sheet(ep_dir, characters: list, references: dict) -> dict:
    """Combine coverage with existing registry integrity; never approve pixels."""
    from .character_assets import validate_character_assets

    coverage = validate_sheet_coverage(characters, references)
    integrity = validate_character_assets(ep_dir, characters, references)
    return {**coverage, "asset_integrity_status": integrity["status"],
            "status": "PASS" if coverage["coverage_status"] == "PASS" else "NOT_ASSESSED"}


def character_sheet_board(characters: list) -> dict:
    """Adapt sheet slots to the existing media.make_images board contract."""
    import hashlib

    plan = plan_character_sheet(characters)
    scenes = []
    for index, slot in enumerate(plan["slots"], 1):
        seed_key = slot["entity_id"] + ":" + slot["identity_version"]
        seed = int(hashlib.sha256(seed_key.encode()).hexdigest()[:8], 16) & 0x7fffffff
        scenes.append({"id": index, "plano": "close" if slot["view"].startswith(
            ("face", "expression")) else "full",
            "seed": seed, "prompt_imagem": slot["prompt"], "character_sheet_slot": slot})
    return {"cenas": scenes, "schema_version": plan["schema_version"]}
