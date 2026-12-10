import hashlib
import json
from copy import deepcopy

import pytest

from vbp import cli
from vbp.art_review import review_storyboard


def test_adjacent_repetition_reports_both_ids_and_preserves_scene_fields():
    board = {"cenas": [
        {"id": 8, "descricao": "Rólo sobre suporte.", "plano": "wide", "movimento": "pan_right", "seed": 12},
        {"id": 3, "descricao": "rolo sobre suporte!", "plano": "wide", "movimento": "pan_right", "seed": 19},
        {"id": 9, "descricao": "Paisagem ao longe.", "plano": "wide", "movimento": "zoom_in"},
    ]}
    original = deepcopy(board)
    result = review_storyboard(board)
    assert [(item["criterio"], item["cenas"]) for item in result] == [
        ("composicao_repetida", [8, 3]), ("camera_repetida", [8, 3]),
    ]
    assert board == original
    assert review_storyboard(board) == result


@pytest.mark.parametrize(("shot", "description", "criteria"), [
    ("wide", "Macro do relevo junto à borda", {"conflito_de_plano"}),
    ("medium", "Close-up do detalhe do manuscrito", {"conflito_de_plano"}),
    ("close_up", "Plano geral da paisagem", {"conflito_de_plano"}),
    ("wide", "Fragmento em primeiro plano e caverna ao fundo", set()),
    ("wide", "Fotografia histórica autêntica com inscrição legível inventada", {"risco_historico"}),
    ("wide", "Mostrar a posição arqueológica exata do objeto", {"risco_historico"}),
    ("wide", "Fac-símile do manuscrito", {"referencia_visual_externa"}),
    ("wide", "Ilustração genérica do manuscrito 1QIsaᵃ", set()),
    ("wide", "Sem fotografia histórica autêntica e sem fac-símile", set()),
    ("wide", "Evite macro. Use uma reprodução idêntica.", {"referencia_visual_externa"}),
])
def test_flags_explicit_editorial_cues(shot, description, criteria):
    result = review_storyboard({"cenas": [{"id": 1, "plano": shot, "descricao": description}]})
    assert {item["criterio"] for item in result} == criteria


@pytest.mark.parametrize("board", [
    {"cenas": []}, {"cenas": [{"id": True}]}, {"cenas": [{"id": 1}, {"id": 1}]},
])
def test_invalid_storyboards_are_rejected(board):
    with pytest.raises(ValueError):
        review_storyboard(board)


def test_cli_audits_an_explicit_file_without_loading_config_or_writing(tmp_path, monkeypatch, capsys):
    path = tmp_path / "storyboard.json"
    original = b'{"cenas":[{"id":1,"plano":"wide","descricao":"Solicitar macro"}]}'
    path.write_bytes(original)
    monkeypatch.setattr(cli, "load_config", lambda *_: pytest.fail("config carregada"))
    assert cli.main(["review-art", str(path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["storyboard_sha256"] == hashlib.sha256(original).hexdigest()
    assert result["indicios"][0]["criterio"] == "conflito_de_plano"
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
    assert cli.main(["review-art", str(tmp_path / "ausente.json")]) == 2
