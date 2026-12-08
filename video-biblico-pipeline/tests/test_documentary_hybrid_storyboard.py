from vbp.storyboard import build_storyboard, classify_visual, image_prompt


class _Config:
    def __init__(self, documentary=True):
        self.documentary = documentary

    def get_path(self, path, default=None):
        values = {
            "video.palavras_por_cena": 35,
            "imagens.estilo": "pintura digital cinematográfica, paleta terrosa",
            "roteiro.tipo_conteudo": "documental" if self.documentary else "biblico",
            "personagens": {},
        }
        return values.get(path, default)


def test_documentary_visual_types_distinguish_artifact_reconstruction_and_conservation():
    assert classify_visual("O Grande Rolo de Isaías preserva um texto antigo.", True) == "representacao_de_artefato"
    assert classify_visual("A comunidade judaica copiava textos no período do Segundo Templo.", True) == "reconstrucao_artistica"
    assert classify_visual("Pesquisadores usam imagem multiespectral para conservação.", True) == "representacao_de_conservacao"


def test_non_documentary_storyboard_keeps_narrative_illustration_default():
    assert classify_visual("O rei atravessou o vale com seu exército.", False) == "ilustracao_narrativa"


def test_artifact_prompt_does_not_force_human_subject():
    scene = {
        "plano": "wide",
        "tipo_visual": "representacao_de_artefato",
        "descricao": "Rolos antigos dispostos sobre uma mesa de conservação.",
        "personagens": [],
    }
    prompt = image_prompt(scene, "estilo documental")
    assert "personagem pequeno no quadro" not in prompt
    assert "artefato antigo" in prompt
    assert "não inserir escrita legível inventada" in prompt


def test_storyboard_persists_visual_type_for_documentary_scenes():
    script = {
        "titulo": "Manuscritos",
        "texto_thumbnail": "TEXTOS ANTIGOS",
        "gancho": "Uma descoberta revelou manuscritos antigos no deserto.",
        "secoes": [
            {"texto": "Pesquisadores usam técnicas de conservação científica.", "referencias": ["Fonte A"]},
        ],
        "conclusao": "Os manuscritos seguem relevantes.",
    }
    board, explain = build_storyboard(script, _Config())
    assert all("tipo_visual" in scene for scene in board["cenas"])
    assert any(scene["tipo_visual"] == "representacao_de_artefato" for scene in board["cenas"])
    assert any(scene["tipo_visual"] == "representacao_de_conservacao" for scene in board["cenas"])
    assert all("tipo_visual" in decision for decision in explain["decisoes"])
