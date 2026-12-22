import pytest

from vbp.asset_registry import add_asset
from vbp.character_assets import validate_character_assets
from vbp.visual_bible import VisualBibleError


@pytest.fixture
def episode(tmp_path):
    characters = []
    references = {}
    for name in ("explorer", "robot"):
        file = name + ".png"
        (tmp_path / file).write_bytes(name.encode())
        asset = add_asset(tmp_path, file=file, kind="image", license_name="fixture",
                          evidence="synthetic test", rights_status="OWNED",
                          generated_by="test")
        characters.append(dict(entity_id=name, identity_version="1",
                               appearance=name, wardrobe_version="1", wardrobe="original"))
        references[name] = [dict(asset_id=asset["asset_id"], sha256=asset["sha256"],
                                 identity_version="1", wardrobe_version="1")]
    return tmp_path, characters, references


def test_registered_character_assets(episode):
    result = validate_character_assets(*episode)
    assert result["status"] == "PASS"
    assert result["publication_eligible"] is False
    assert result["artistic_status"] == "NOT_ASSESSED"


@pytest.mark.parametrize("field,value", [("sha256", "bad"), ("asset_id", "missing"),
                                          ("wardrobe_version", "2")])
def test_reference_mismatch(episode, field, value):
    episode[2]["robot"][0][field] = value
    with pytest.raises(VisualBibleError):
        validate_character_assets(*episode)


def test_changed_file(episode):
    (episode[0] / "robot.png").write_bytes(b"changed")
    with pytest.raises(VisualBibleError, match="hash mudou"):
        validate_character_assets(*episode)


def test_missing_character_reference(episode):
    del episode[2]["robot"]
    with pytest.raises(VisualBibleError):
        validate_character_assets(*episode)
