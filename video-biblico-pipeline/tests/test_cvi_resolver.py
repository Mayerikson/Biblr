from vbp.cvi import resolve_visual_type
from vbp.storyboard import apply_llm_descriptions, classify_visual_with_evidence


def test_cvi_preserves_strong_rule_classification_when_llm_disagrees():
    rule = classify_visual_with_evidence(
        "Às margens do Mar Morto, falésias e cavernas formam uma paisagem árida.", True
    )
    result = resolve_visual_type(
        rule["tipo_visual"], rule["scores"], "representacao_de_artefato", 0.99
    )
    assert result["decision"] == "paisagem_historica"
    assert result["semantic_accepted"] is False
    assert "predominante" in result["reason"]


def test_cvi_accepts_semantic_proposal_when_rules_are_ambiguous():
    result = resolve_visual_type(
        "ilustracao_narrativa",
        {"paisagem_historica": 3, "representacao_de_artefato": 2,
         "representacao_de_conservacao": 0, "visualizacao_geografica": 0,
         "reconstrucao_artistica": 0, "ilustracao_narrativa": 0},
        "representacao_de_artefato", 0.96,
    )
    assert result["decision"] == "representacao_de_artefato"
    assert result["semantic_accepted"] is True


def test_cvi_rejects_low_confidence_semantic_proposal():
    result = resolve_visual_type(
        "paisagem_historica", {"paisagem_historica": 8, "representacao_de_artefato": 5},
        "representacao_de_artefato", 0.62,
    )
    assert result["decision"] == "paisagem_historica"
    assert result["semantic_accepted"] is False


def test_cvi_rejects_invalid_category_and_invalid_confidence():
    result = resolve_visual_type(
        "paisagem_historica", {"paisagem_historica": 8},
        "fotografia_historica", 1.7,
    )
    assert result["decision"] == "paisagem_historica"
    assert result["semantic_type"] is None
    assert result["semantic_confidence"] == 0.0


def test_cvi_records_agreement():
    result = resolve_visual_type(
        "representacao_de_artefato", {"representacao_de_artefato": 9},
        "representacao_de_artefato", 0.91,
    )
    assert result["decision"] == "representacao_de_artefato"
    assert result["semantic_accepted"] is True


def test_cvi_does_not_allow_llm_to_change_structural_fields():
    board = {"cenas": [{
        "id": 1, "texto": "O manuscrito foi preservado.", "plano": "wide",
        "movimento": "pan_right", "tipo_visual": "representacao_de_artefato",
        "referencias": ["Fonte original"], "personagens": [],
        "seed": 1001, "descricao": "Manuscrito antigo preservado.",
        "cvi": {"rule_type": "representacao_de_artefato",
                "rule_scores": {"representacao_de_artefato": 8}},
    }]}
    apply_llm_descriptions(board, {"cenas": [{
        "id": 1, "descricao": "Um manuscrito antigo repousa sobre uma superfície de conservação.",
        "tipo_visual": "paisagem_historica", "confianca_semantica": 0.99,
        "plano": "close_up", "movimento": "zoom_in",
        "referencias": ["Fonte inventada"], "personagens": [{"id": "novo"}],
        "seed": 9999, "texto": "narração adulterada",
    }]}, "estilo")
    scene = board["cenas"][0]
    assert scene["plano"] == "wide"
    assert scene["movimento"] == "pan_right"
    assert scene["referencias"] == ["Fonte original"]
    assert scene["personagens"] == []
    assert scene["seed"] == 1001
    assert scene["texto"] == "O manuscrito foi preservado."
    assert scene["tipo_visual"] == "representacao_de_artefato"


def test_cvi_ignores_missing_or_malformed_scene_proposals():
    board = {"cenas": [{
        "id": 1, "plano": "wide", "tipo_visual": "paisagem_historica",
        "descricao": "Descrição determinística original.",
        "cvi": {"rule_type": "paisagem_historica", "rule_scores": {"paisagem_historica": 8}},
    }]}
    count = apply_llm_descriptions(board, {"cenas": [None, {"id": "x"}, {"id": 1, "tipo_visual": [], "descricao": []}]}, "estilo")
    assert count == 0
    scene = board["cenas"][0]
    assert scene["tipo_visual"] == "paisagem_historica"
    assert scene["cvi"]["description_fallback"] is True
    assert scene["descricao"] != "Descrição determinística original."
    assert 5 <= len(scene["descricao"].split()) <= 35


def test_storyboard_generation_does_not_mutate_source_script():
    from copy import deepcopy
    from vbp.storyboard import build_storyboard

    class Config:
        def get_path(self, path, default=None):
            values = {
                "video.palavras_por_cena": 35,
                "imagens.estilo": "estilo de teste",
                "roteiro.tipo_conteudo": "documental",
                "personagens": {},
            }
            return values.get(path, default)

    source = {
        "titulo": "Teste CVI", "texto_thumbnail": "TESTE",
        "gancho": "Pesquisadores examinam um manuscrito antigo.",
        "secoes": [{"texto": "Um escriba copiava textos no período do Segundo Templo.",
                    "referencias": ["Fonte preservada"]}],
        "conclusao": "O artefato foi preservado.",
    }
    before = deepcopy(source)
    board, _ = build_storyboard(source, Config())
    assert source == before
    assert all(scene["referencias"] == ["Fonte preservada"] or scene["origem"] != "secao_1"
               for scene in board["cenas"])

def test_cvi_rejeita_descricao_de_artefato_em_cena_classificada_como_paisagem():
    board = {"cenas": [{
        "id": 1, "plano": "wide", "tipo_visual": "paisagem_historica",
        "descricao": "Falésias áridas junto ao Mar Morto.",
        "cvi": {"rule_type": "paisagem_historica",
                "rule_scores": {"paisagem_historica": 12, "representacao_de_artefato": 0}},
    }]}
    count = apply_llm_descriptions(board, {"cenas": [{
        "id": 1,
        "descricao": "Fragmentos de pergaminho antigo repousam sobre uma mesa de pedra.",
        "tipo_visual": "representacao_de_artefato",
        "confianca_semantica": 0.99,
    }]}, "estilo")
    scene = board["cenas"][0]
    assert count == 0
    assert scene["tipo_visual"] == "paisagem_historica"
    assert scene["descricao"] == "Falésias áridas junto ao Mar Morto."
    assert scene["cvi"]["description_accepted"] is False


def test_cvi_aceita_descricao_coerente_com_paisagem_historica():
    board = {"cenas": [{
        "id": 1, "plano": "wide", "tipo_visual": "paisagem_historica",
        "descricao": "Descrição original da paisagem histórica.",
        "cvi": {"rule_type": "paisagem_historica",
                "rule_scores": {"paisagem_historica": 10}},
    }]}
    count = apply_llm_descriptions(board, {"cenas": [{
        "id": 1,
        "descricao": "Falésias claras dominam o horizonte árido junto ao Mar Morto.",
        "tipo_visual": "paisagem_historica",
        "confianca_semantica": 0.97,
    }]}, "estilo")
    assert count == 1
    assert board["cenas"][0]["descricao"].startswith("Falésias claras")
    assert board["cenas"][0]["cvi"]["description_accepted"] is True


def test_cvi_reverte_categoria_semantica_quando_descricao_a_contradiz():
    board = {"cenas": [{
        "id": 1, "plano": "wide", "tipo_visual": "paisagem_historica",
        "descricao": "Falésias áridas junto ao Mar Morto.",
        "cvi": {"rule_type": "paisagem_historica",
                "rule_scores": {"paisagem_historica": 3, "representacao_de_artefato": 2}},
    }]}
    apply_llm_descriptions(board, {"cenas": [{
        "id": 1,
        "descricao": "Falésias áridas dominam o horizonte sobre o Mar Morto.",
        "tipo_visual": "representacao_de_artefato",
        "confianca_semantica": 0.99,
    }]}, "estilo")
    scene = board["cenas"][0]
    assert scene["tipo_visual"] == "paisagem_historica"
    assert scene["descricao"].startswith("Falésias áridas")



def test_cvi_rejects_invalid_confidence_even_for_agreement():
    for invalid in (float("nan"), float("inf"), True, "0.99", 10**500):
        rule = "representacao_de_artefato"
        result = resolve_visual_type(rule, {rule: 10**500}, rule, invalid)
        assert result["decision"] == rule
        assert result["semantic_confidence"] == 0.0
        assert result["semantic_accepted"] is False


def test_semantic_conservation_requires_evidence_in_narration():
    rule = classify_visual_with_evidence("Pesquisadores discutem a origem dos textos.", True)
    result = resolve_visual_type(
        rule["tipo_visual"], rule["scores"], "representacao_de_conservacao", 0.99,
    )
    assert result["semantic_accepted"] is False
    assert result["decision"] == rule["tipo_visual"]
    assert "evidência" in result["reason"]
