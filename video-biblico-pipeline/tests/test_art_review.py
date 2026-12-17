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
    result = review_storyboard({"cenas": [{"id": 1, "plano": shot, "movimento": "pan_right", "descricao": description}]})
    assert {item["criterio"] for item in result} == criteria


@pytest.mark.parametrize("board", [
    {"cenas": []}, {"cenas": [{"id": True}]}, {"cenas": [{"id": 1}, {"id": 1}]},
])
def test_invalid_storyboards_are_rejected(board):
    with pytest.raises(ValueError):
        review_storyboard(board)


def test_cli_dry_run_preserves_sources_and_avoids_config_pipeline_and_network(tmp_path, monkeypatch, capsys):
    path = tmp_path / "storyboard.json"
    original = b'{"cenas":[{"id":1,"plano":"wide","descricao":"Solicitar macro"}]}'
    path.write_bytes(original)
    roteiro = tmp_path / "roteiro.json"
    roteiro.write_bytes(b'{"gancho":"Texto editorial preservado"}')
    sources = {file.name: file.read_bytes() for file in tmp_path.iterdir()}
    import socket

    monkeypatch.setattr(socket, "socket", lambda *_a, **_k: pytest.fail("rede acionada"))
    monkeypatch.setattr(cli, "Pipeline", lambda *_a, **_k: pytest.fail("pipeline acionado"))
    monkeypatch.setattr(cli, "load_config", lambda *_: pytest.fail("config carregada"))
    assert cli.main(["review-art", str(path)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["storyboard_sha256"] == hashlib.sha256(original).hexdigest()
    assert result["modo"] == "DRY_RUN"
    assert any(item["criterio"] == "conflito_de_plano" for item in result["indicios"])
    assert {file.name: file.read_bytes() for file in tmp_path.iterdir()} == sources
    assert cli.main(["review-art", str(tmp_path / "ausente.json")]) == 2


def test_same_camera_with_distinct_subjects_reports_camera_only():
    board = {"cenas": [
        {"id": 9, "plano": "medium", "movimento": "zoom_in_slow", "descricao": "Dois manuscritos comparados"},
        {"id": 10, "plano": "medium", "movimento": "zoom_in_slow", "descricao": "Um pergaminho isolado"},
    ]}
    assert [finding["criterio"] for finding in review_storyboard(board)] == ["camera_repetida"]


def test_intentional_motif_at_distance_is_reported_separately_from_adjacent_repetition():
    board = {"cenas": [
        {"id": 1, "plano": "wide", "movimento": "pan_right", "descricao": "Fragmento contra o horizonte"},
        {"id": 2, "plano": "medium", "movimento": "zoom_in_slow", "descricao": "Rolo sobre suporte"},
        {"id": 19, "plano": "wide", "movimento": "pan_right", "descricao": "Fragmento contra o horizonte"},
    ]}
    findings = review_storyboard(board)
    assert [(item["criterio"], item["cenas"]) for item in findings] == [("motivo_recorrente", [1, 19])]


def test_incomplete_scene_is_reported_and_cannot_imply_coverage():
    board = {"cenas": [{"id": 4, "plano": [], "descricao": "   "}]}
    assert review_storyboard(board) == [{
        "criterio": "cena_incompleta", "cenas": [4], "evidencia": "descricao, plano, movimento",
    }]


@pytest.mark.parametrize("content", [b'{"cenas":', b'\xff', b'{"cenas": [1]}', b'null'])
def test_cli_rejects_malformed_source_and_preserves_bytes(tmp_path, capsys, content):
    path = tmp_path / "storyboard.json"
    path.write_bytes(content)
    assert cli.main(["review-art", str(path)]) == 2
    assert not capsys.readouterr().out
    assert path.read_bytes() == content


def test_textual_sources_do_not_satisfy_external_visual_reference():
    board = {"cenas": [{
        "id": 8, "plano": "wide", "movimento": "pan_right",
        "descricao": "Reprodução exata do rolo", "referencias": ["Artigo sobre o manuscrito"],
    }]}
    assert review_storyboard(board)[0]["criterio"] == "referencia_visual_externa"


def test_historical_risk_is_lexical_and_respects_contrast():
    scene = {"id": 1, "plano": "wide", "movimento": "pan_right",
             "descricao": "Sem fac-símile, mas mostrar posição arqueológica exata"}
    assert [f["criterio"] for f in review_storyboard({"cenas": [scene]})] == ["risco_historico"]



@pytest.mark.parametrize(("shot", "movement"), [
    ("wide", "pan_left"),
    ("medium", "pan_right"),
    ("medium", "pan_left"),
    ("close_up", "static"),
    ("close_up", "zoom_in_slow"),
])
def test_all_supported_storyboard_camera_moves_are_not_flagged_incomplete(shot, movement):
    board = {"cenas": [{
        "id": 1, "plano": shot, "movimento": movement,
        "descricao": "Composição de teste para movimento de câmera.",
    }]}
    assert review_storyboard(board) == []
