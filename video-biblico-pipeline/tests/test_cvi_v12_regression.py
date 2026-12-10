import json
from pathlib import Path

from vbp.storyboard import (
    _description_is_valid,
    apply_llm_descriptions,
    classify_visual,
    deterministic_visual_description,
)


FIXTURE = Path(__file__).parent / "fixtures" / "dss001_cvi_v12.json"


def test_dss001_nineteen_scene_visual_classification_regression():
    scenes = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(scenes) == 19
    for scene in scenes:
        assert classify_visual(scene["texto"], documentary=True) == scene["expected"], scene["id"]


def test_dss001_all_categories_have_a_valid_deterministic_fallback():
    scenes = json.loads(FIXTURE.read_text(encoding="utf-8"))
    for item in scenes:
        description = deterministic_visual_description({
            "texto": item["texto"], "tipo_visual": item["expected"]
        })
        assert _description_is_valid(description, item["expected"]), item["id"]


def test_missing_llm_response_recovers_invalid_narration_description():
    board = {"cenas": [{
        "id": 11,
        "texto": "Os Manuscritos do Mar Morto incluem textos bíblicos e hinos.",
        "tipo_visual": "representacao_de_artefato",
        "descricao": "Os Manuscritos do Mar Morto incluem textos bíblicos e hinos.",
        "cvi": {
            "rule_type": "representacao_de_artefato",
            "rule_scores": {"representacao_de_artefato": 9},
        },
    }]}
    count = apply_llm_descriptions(board, {"cenas": []}, "estilo")
    scene = board["cenas"][0]
    assert count == 0
    assert scene["cvi"]["description_fallback"] is True
    assert _description_is_valid(scene["descricao"], scene["tipo_visual"])
    assert scene["descricao"] != scene["texto"]


def test_rejected_llm_description_uses_deterministic_fallback():
    board = {"cenas": [{
        "id": 8,
        "texto": "O Grande Rolo de Isaías preserva praticamente todo o livro.",
        "tipo_visual": "representacao_de_artefato",
        "descricao": "O Grande Rolo de Isaías preserva praticamente todo o livro.",
        "cvi": {
            "rule_type": "representacao_de_artefato",
            "rule_scores": {"representacao_de_artefato": 12},
        },
    }]}
    count = apply_llm_descriptions(board, {"cenas": [{
        "id": 8, "tipo_visual": "representacao_de_artefato",
        "confianca_semantica": 0.99,
        "descricao": "Uma imagem cinematográfica de acordo com a narração.",
    }]}, "estilo")
    scene = board["cenas"][0]
    assert count == 0
    assert scene["cvi"]["description_fallback"] is True
    assert _description_is_valid(scene["descricao"], scene["tipo_visual"])


def test_dss001_rejected_scenes_have_distinct_fallbacks():
    scenes = json.loads(FIXTURE.read_text(encoding="utf-8"))
    rejected_ids = {1, 8, 10, 11, 19}
    rejected = [item for item in scenes if item["id"] in rejected_ids]
    descriptions = [
        deterministic_visual_description({**item, "tipo_visual": item["expected"]})
        for item in rejected
    ]
    assert len(set(descriptions)) == len(rejected_ids)
    for item, description in zip(rejected, descriptions, strict=True):
        assert _description_is_valid(description, item["expected"], item["texto"])


def test_duplicate_and_non_integer_ids_and_secrets_are_rejected():
    board = {"cenas": [
        {"id": n, "tipo_visual": "representacao_de_artefato", "descricao": ""}
        for n in (1, 2, 3)
    ]}
    desc = "Manuscrito antigo em suporte com bordas preservadas."
    response = {"cenas": [
        {"id": 1, "descricao": desc}, {"id": 1, "descricao": desc},
        {"id": True, "descricao": desc}, {"id": 2.0, "descricao": desc},
        {"id": 3, "descricao": desc + " Bearer marcador-sintetico"},
    ]}
    assert apply_llm_descriptions(board, response, "") == 0
    assert all(scene["cvi"]["description_fallback"] for scene in board["cenas"])
    assert "marcador-sintetico" not in json.dumps(board)
