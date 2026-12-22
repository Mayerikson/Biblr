import pytest

from vbp.storyboard import characters_in, image_prompt


class Config:
    def __init__(self, declared=None):
        self.values = {"personagens": {"robot": {"nomes": ["Robot"], "descricao": "legacy", "seed": 7}}}
        if declared is not None:
            self.values["character_bible"] = declared

    def get_path(self, key, default=None):
        return self.values.get(key, default)


def identity():
    return dict(entity_id="robot", identity_version="1", appearance="Oval metal body",
                wardrobe_version="2", wardrobe="Blue shell")


def test_canonical_identity_reaches_prompt():
    chars = characters_in("Robot walks.", Config([identity()]))
    assert chars[0]["identity_version"] == "1"
    assert chars[0]["wardrobe_version"] == "2"
    assert chars[0]["seed"] == 7
    prompt = image_prompt({"personagens": chars}, "")
    assert "Oval metal body; Blue shell" in prompt
    assert "legacy" not in prompt


def test_legacy_character_unchanged():
    assert characters_in("Robot walks.", Config()) == [
        {"id": "robot", "descricao": "legacy", "seed": 7}]


def test_missing_canonical_identity_rejected():
    other = dict(identity(), entity_id="other")
    with pytest.raises(ValueError, match="missing identity"):
        characters_in("Robot walks.", Config([other]))
