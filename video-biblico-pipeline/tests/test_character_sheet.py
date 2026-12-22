import pytest
from vbp.character_sheet import plan_character_sheet, validate_sheet_coverage, REQUIRED_VIEWS
from vbp.visual_bible import VisualBibleError


def characters():
    return [dict(entity_id=name, identity_version="1", appearance=name,
                 wardrobe_version="1", wardrobe="original")
            for name in ("explorer", "robot")]


def references():
    return {c["entity_id"]: [s for s in plan_character_sheet(characters())["slots"]
                            if s["entity_id"] == c["entity_id"]] for c in characters()}


def test_plan_is_deterministic_and_neutral():
    plan = plan_character_sheet(characters())
    assert plan == plan_character_sheet(characters())
    assert len(plan["slots"]) == 2 * len(REQUIRED_VIEWS)
    assert plan["generation_status"] == "NOT_RUN"


def test_complete_coverage_not_artistic_approval():
    report = validate_sheet_coverage(characters(), references())
    assert report["coverage_status"] == "PASS"
    assert report["artistic_status"] == "NOT_ASSESSED"
    assert not report["publication_eligible"]


def test_missing_view():
    refs = references()
    refs["robot"].pop()
    assert validate_sheet_coverage(characters(), refs)["coverage_status"] == "NOT_ASSESSED"


@pytest.mark.parametrize("field,value", [("view", "unknown"), ("identity_version", "2"),
                                         ("wardrobe_version", "2")])
def test_invalid_reference(field, value):
    refs = references()
    refs["robot"][0][field] = value
    with pytest.raises(VisualBibleError):
        validate_sheet_coverage(characters(), refs)


def test_duplicate_view():
    refs = references()
    refs["robot"].append(refs["robot"][0])
    with pytest.raises(VisualBibleError):
        validate_sheet_coverage(characters(), refs)


def test_sheet_registry_integrity(tmp_path):
    from vbp.asset_registry import add_asset
    from vbp.character_sheet import validate_character_sheet

    refs = references()
    for entity_id, slots in refs.items():
        for slot in slots:
            name = entity_id + "_" + slot["view"] + ".png"
            # Synthetic bytes: test registry integrity, not image quality.
            (tmp_path / name).write_bytes(name.encode())
            asset = add_asset(tmp_path, file=name, kind="image", license_name="fixture",
                              evidence="synthetic test", rights_status="OWNED",
                              generated_by="test")
            slot.update(asset_id=asset["asset_id"], sha256=asset["sha256"])
    report = validate_character_sheet(tmp_path, characters(), refs)
    assert report["status"] == "PASS"
    assert report["asset_integrity_status"] == "PASS"
    assert report["artistic_status"] == "NOT_ASSESSED"
    refs["robot"][0]["sha256"] = "bad"
    with pytest.raises(VisualBibleError):
        validate_character_sheet(tmp_path, characters(), refs)


def test_sheet_board_reuses_media_contract():
    from vbp.character_sheet import character_sheet_board
    board = character_sheet_board(characters())
    assert board == character_sheet_board(characters())
    scenes = board["cenas"]
    assert len(scenes) == 16
    assert len({s["id"] for s in scenes}) == 16
    for scene in scenes:
        assert scene["prompt_imagem"] == scene["character_sheet_slot"]["prompt"]
    assert len({s["seed"] for s in scenes[:8]}) == 1
    assert scenes[0]["seed"] != scenes[8]["seed"]


def test_sheet_runs_existing_media_pipeline_offline(tmp_path):
    from vbp.character_sheet import character_sheet_board
    from vbp.media import make_images

    class Config:
        def get_path(self, key, default=None):
            return {"imagens.provedor": "placeholder", "video.largura": 320,
                    "video.altura": 180}.get(key, default)

    board = character_sheet_board(characters())
    first = make_images(board, tmp_path, Config())
    assert first["geradas"] == 16
    second = make_images(board, tmp_path, Config())
    assert second["reaproveitadas"] == 16
    assert second["geradas"] == 0
