import pytest
from vbp.storyboard import apply_cinematic_direction


def direction():
    return {"narrative_intent": "Reveal a decision", "subject_action": "Turns toward companion", "emotion": "Concern", "gaze": "Toward companion", "reaction": "Brief hesitation", "camera_motivation": "Reveal emotional response"}


def test_direction_preserves_structure():
    scene = {"id": 1, "plano": "close_up", "movimento": "static", "texto": "Dialogue", "personagens": [], "referencias": []}
    result = apply_cinematic_direction(scene, direction())
    assert all(result[k] == v for k, v in scene.items())
    assert "cinematic_direction" not in scene
    assert result["cinematic_direction"]["review_status"] == "NOT_ASSESSED"


@pytest.mark.parametrize("field", list(direction()))
def test_missing_direction_field(field):
    item = direction()
    del item[field]
    with pytest.raises(ValueError):
        apply_cinematic_direction({}, item)


@pytest.mark.parametrize("value", [None, True, 1, "", "   ", "x" * 501])
def test_invalid_direction_value(value):
    item = direction()
    item["emotion"] = value
    with pytest.raises(ValueError):
        apply_cinematic_direction({}, item)


def test_direction_cannot_override_shot():
    item = direction()
    item["plano"] = "wide"
    with pytest.raises(ValueError):
        apply_cinematic_direction({"plano": "close_up"}, item)



def test_direction_reaches_image_prompt():
    from vbp.storyboard import direct_storyboard_scene, image_prompt
    scene = {"id": 1, "plano": "close_up", "descricao": "Two companions", "personagens": [{"id": "A", "descricao": "Blue coat"}], "prompt_imagem": "old prompt"}
    result = direct_storyboard_scene(scene, direction(), "cinematic")
    prompt = result["prompt_imagem"]
    assert all(value in prompt for value in direction().values())
    assert "Blue coat" in prompt
    assert "RESTRI" in prompt
    assert result["plano"] == scene["plano"]
    assert scene["prompt_imagem"] == "old prompt"
    assert result["cinematic_direction"]["review_status"] == "NOT_ASSESSED"
    assert "DIRECAO CINEMATOGRAFICA" not in image_prompt(scene, "cinematic")


def test_image_prompt_rejects_invalid_direction():
    from vbp.storyboard import image_prompt
    with pytest.raises(ValueError):
        image_prompt({"cinematic_direction": {"emotion": "Concern"}}, "cinematic")



def test_direct_complete_storyboard():
    from vbp.storyboard import direct_storyboard
    board = {"estilo": "cinematic", "cenas": [{"id": 1, "plano": "close_up"}, {"id": 2, "plano": "medium"}, {"id": 3}]}
    second = dict(direction(), emotion="Relief")
    result = direct_storyboard(board, {1: direction(), 2: second})
    assert "Concern" in result["cenas"][0]["prompt_imagem"]
    assert "Relief" in result["cenas"][1]["prompt_imagem"]
    assert result["cenas"][2] == board["cenas"][2]
    assert "cinematic_direction" not in board["cenas"][0]
    assert result["cenas"][0]["plano"] == "close_up"


@pytest.mark.parametrize("directions", [{99: direction()}, {True: direction()}, {"1": direction()}])
def test_invalid_directed_scene(directions):
    from vbp.storyboard import direct_storyboard
    with pytest.raises(ValueError):
        direct_storyboard({"cenas": [{"id": 1}]}, directions)


def test_duplicate_directed_scene():
    from vbp.storyboard import direct_storyboard
    with pytest.raises(ValueError):
        direct_storyboard({"cenas": [{"id": 1}, {"id": 1}]}, {1: direction()})
