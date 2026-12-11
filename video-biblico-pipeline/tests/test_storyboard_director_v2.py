from vbp.storyboard import classify_visual, apply_llm_descriptions


def test_landscape_wins_over_incidental_cave_or_research_mentions():
    text = "Às margens do Mar Morto, no Deserto da Judeia, falésias e cavernas formam uma paisagem árida."
    assert classify_visual(text, True) == "paisagem_historica"


def test_conservation_requires_specific_conservation_method():
    text = "Pesquisadores usam imagem multiespectral para examinar o pergaminho."
    assert classify_visual(text, True) == "representacao_de_conservacao"


def test_scribe_activity_is_historical_reconstruction():
    text = "Um escriba antigo enrola o pergaminho e o guarda em um jarro."
    assert classify_visual(text, True) == "reconstrucao_artistica"


def test_llm_can_propose_type_but_cannot_change_structural_fields():
    board = {"cenas": [{
        "id": 1, "texto": "Falésias junto ao Mar Morto.", "plano": "wide",
        "movimento": "pan_right", "tipo_visual": "paisagem_historica",
        "referencias": ["Fonte original"], "personagens": [],
        "descricao": "Paisagem árida junto ao mar.",
    }]}
    count = apply_llm_descriptions(board, {"cenas": [{
        "id": 1,
        "descricao": "Falésias claras dominam o horizonte, com a entrada escura de uma caverna.",
        "tipo_visual": "representacao_de_artefato",
        "plano": "close_up", "referencias": ["Fonte inventada"],
        "personagens": [{"id": "inventado"}],
    }]}, "estilo")
    scene = board["cenas"][0]
    assert count == 1
    assert scene["plano"] == "wide"
    assert scene["movimento"] == "pan_right"
    assert scene["referencias"] == ["Fonte original"]
    assert scene["personagens"] == []
    assert scene["tipo_visual"] == "paisagem_historica"
    assert scene["cvi"]["semantic_type"] == "representacao_de_artefato"
    assert scene["cvi"]["semantic_accepted"] is False


def test_generic_llm_description_is_rejected():
    board = {"cenas": [{
        "id": 1, "texto": "Uma caverna no deserto.", "plano": "wide",
        "movimento": "pan_right", "tipo_visual": "paisagem_historica",
        "referencias": [], "personagens": [], "descricao": "Descrição original específica.",
    }]}
    count = apply_llm_descriptions(board, {"cenas": [{
        "id": 1, "descricao": "Uma imagem cinematográfica de acordo com a narração."
    }]}, "estilo")
    assert count == 0
    scene = board["cenas"][0]
    assert scene["cvi"]["description_fallback"] is True
    assert scene["descricao"] != "Descrição original específica."
    assert 5 <= len(scene["descricao"].split()) <= 35
