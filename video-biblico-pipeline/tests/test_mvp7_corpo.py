"""Corpo nas imagens geradas: a IA descreve, o código decide, e um defeito só vale com dois olhares. Sem rede e sem modelo."""
import pytest

from vbp.motor import corpo

CAT = {"kind": "domestic cat", "body": [200, 200, 800, 800], "eyes": 2, "ears": 2, "muzzle": True, "head": [200, 600, 400, 800], "heads": 1, "legs": 4, "tails": 1, "merged": False}
LOST = CAT | {"eyes": 0, "ears": 0, "muzzle": False, "head": None, "heads": 0}


@pytest.fixture
def picture(tmp_path):
    from PIL import Image
    Image.new("RGB", (1152, 640), "gray").save(tmp_path / "a.png")
    return tmp_path / "a.png"


def judge(path, *answers):
    left, asked = list(answers), []
    got = corpo.conferir(path, lambda question, image: asked.append(question) or left.pop(0))
    assert not left, "sobrou resposta"
    return got | {"perguntas": asked}


def test_corpo_certo_passa_com_dois_olhares(picture):
    got = judge(picture, CAT, {"parts": ["head", "ears"]})
    assert got["situacao"] == corpo.OK and len(got["perguntas"]) == 2


def test_gato_sem_cabeca_e_defeito(picture):
    assert judge(picture, LOST, LOST)["motivos"] == ["a cabeça não aparece"]
    got = judge(picture, CAT, {"parts": ["paw", "fur"]}, CAT, {"parts": ["leg"]})   # a IA jura que há cabeça, e o pedaço que ela aponta é uma pata
    assert got["situacao"] == corpo.DEFEITO


def test_de_costas_ou_cortado_nao_e_defeito(picture):
    back = CAT | {"eyes": 0, "muzzle": False}
    assert judge(picture, back, {"parts": ["head", "ear", "back"]})["situacao"] == corpo.OK
    assert judge(picture, LOST | {"body": [100, 0, 900, 700]}, LOST)["situacao"] == corpo.OK


def test_um_olhar_so_nao_reprova(picture):
    assert judge(picture, CAT | {"legs": 5}, {"parts": ["face"]}, CAT)["situacao"] == corpo.OK
    assert judge(picture, CAT | {"legs": 5}, {"parts": ["face"]}, CAT | {"legs": 5})["motivos"] == ["5 patas; o possível é até 4"]
    twice = CAT | {"tails": 2, "heads": 2, "merged": True}
    assert len(judge(picture, twice, {"parts": ["face"]}, twice)["motivos"]) == 3


def test_cada_bicho_tem_o_seu_limite(picture):
    octopus = LOST | {"kind": "octopus", "legs": 8, "tails": 0}
    assert judge(picture, octopus)["situacao"] == corpo.OK                       # oito braços, e a cabeça nem sempre se reconhece
    assert corpo.tipo("barn owl") == (2, True) and corpo.tipo("snake") == (0, True) and corpo.tipo("dragon") == (None, False) and corpo.tipo("a woman") == (4, True)


def test_sem_bicho_ou_sem_resposta(picture):
    assert judge(picture, {"kind": "none"})["situacao"] == corpo.SEM_CORPO
    assert judge(picture, None)["situacao"] == judge(picture, LOST, None)["situacao"] == corpo.NAO_CONFERIDO


def test_pergunta_nao_conta_o_que_se_espera():
    for words in (corpo.PARTES, corpo.PERTO):
        assert not any(w in words.lower() for w in ("cat", "missing", "headless", "four", "defect", "error", "wrong", "should"))
