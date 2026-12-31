"""Corpo nas imagens geradas: a IA descreve, o código decide, e um defeito só vale com dois olhares. Sem rede e sem modelo."""
import pytest

from vbp.motor import cenas, corpo, previa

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


# ---------------------------------------------------------------- ligação com o motor
BAD = {"situacao": corpo.DEFEITO, "motivos": ["a cabeça não aparece"], "olhares": [{"kind": "cat"}]}
FINE = {"situacao": corpo.OK, "motivos": [], "olhares": [{"kind": "cat"}]}
GOOD_VIEW, UGLY = {"fit": 9, "beauty": 9}, {"fit": 4, "beauty": 8}
STORY = {"tema": "Por que o gato cai em pé?", "titulo": "Gato", "trechos": [{"fala": "O corpo dobra.", "mostrar": "a cat"}, {"fala": "Ele cai.", "mostrar": "a cat"}]}


def studio(monkeypatch, bodies, views):
    """Um desenhista de mentira: cada pedido devolve uma imagem diferente."""
    import base64
    import io
    import json
    count, left, looks = [], list(bodies), list(views)

    def reply(request, timeout):
        count.append(json.loads(request.data)["seed"])
        return io.BytesIO(json.dumps({"images": [base64.b64encode(f"imagem {len(count)}".encode()).decode()]}).encode())
    monkeypatch.setattr(cenas.urllib.request, "urlopen", reply)
    monkeypatch.setattr(cenas, "approve", lambda *a: looks.pop(0))
    return count, lambda path: left.pop(0)


def test_desenho_com_defeito_e_refeito_no_maximo_duas_vezes(monkeypatch, tmp_path):
    seeds, body = studio(monkeypatch, [BAD, FINE], [GOOD_VIEW] * 2)
    got = cenas.draw(STORY, 0, tmp_path, body=body)
    assert seeds == [11, 12] and got["aprovada"] and not corpo.defeito(got) and (tmp_path / got["arquivo"]).read_bytes() == b"imagem 2"
    seeds, body = studio(monkeypatch, [BAD] * 3, [GOOD_VIEW] * 3)
    got = cenas.draw(STORY, 0, tmp_path, body=body)
    assert len(seeds) == 3 and not got["aprovada"] and corpo.defeito(got) == "a cabeça não aparece"    # encaixe 9 e beleza 9 não salvam


def test_desenho_inteiro_nao_e_trocado_por_um_defeituoso(monkeypatch, tmp_path):
    seeds, body = studio(monkeypatch, [FINE, BAD, BAD], [UGLY, GOOD_VIEW, GOOD_VIEW])
    got = cenas.draw(STORY, 0, tmp_path, body=body)
    assert (tmp_path / got["arquivo"]).read_bytes() == b"imagem 1" and not corpo.defeito(got) and got["vistas"][-1] == UGLY
    seeds, body = studio(monkeypatch, [FINE, FINE], [UGLY, UGLY])
    assert not cenas.draw(STORY, 0, tmp_path, body=body)["aprovada"] and len(seeds) == 2               # só feio: duas chances, como antes


def row(name, title, **extra):
    return {"id": name, "titulo": title, "descricao": "", "tipo": "video", "quadro": f"{name}.jpg", "autor": "x", "licenca": "CC0", "pagina": "https://c", "situacao": "CC0", "em": 1.0} | extra


def test_cena_real_cobre_o_desenho_defeituoso(monkeypatch, tmp_path):
    options = [[], [row("usada", "Cat on wall", aprovada=True), row("a", "Dog running"), row("b", "Kitten playing"), row("c", "Cat asleep")]]
    part, first = cenas.reservas(STORY, options, 0, "cat")
    assert [r["id"] for r in first] == ["b"] and [r["id"] for r in cenas.reservas(STORY, options, 1, "cat")[1]] == ["c"] and "real cat" in part["mostrar"]
    drawn = {"arquivo": "trecho-00.png", "corpo": BAD, "origem": "gerada"}
    (tmp_path / "trecho-00.png").write_bytes(b"x")
    monkeypatch.setattr(cenas, "pick", lambda *a: {"origem": "gerar"})
    assert cenas.cobrir(STORY, options, 0, tmp_path, 3, drawn) is drawn and (tmp_path / "trecho-00.png").is_file()
    monkeypatch.setattr(cenas, "pick", lambda *a: {"origem": "acervo", "arquivo": "trecho-00.mp4"})
    got = cenas.cobrir(STORY, options, 0, tmp_path, 3, drawn)
    assert got["origem"] == "acervo" and got["no_lugar_do_desenho"] == "a cabeça não aparece" and not (tmp_path / "trecho-00.png").exists()
    assert cenas.cobrir(STORY, options, 0, tmp_path, 3, drawn | {"corpo": FINE})["corpo"] is FINE


def test_sem_saida_a_cena_vai_marcada_na_folha_e_a_montagem_para(tmp_path):
    from PIL import Image
    from scripts import mvp7_motor as cli
    (tmp_path / "miniaturas").mkdir()
    Image.new("RGB", (640, 360), "gray").save(tmp_path / "miniaturas/d.jpg")
    drawn = row("gerada:1", "Desenho da IA", tipo="image", quadro="d.jpg", gerada={"corpo": BAD})
    assert previa.cena(0, STORY["trechos"][0], drawn, GOOD_VIEW, STORY["tema"], tmp_path)["avisos"][0].startswith("DESENHO COM DEFEITO: a cabeça não aparece")
    broken = {"corpo": BAD, "aprovada": False}
    with pytest.raises(ValueError, match=r"DEFEITO: cena 1: a cabeça não aparece\. Rode a etapa trocar"):
        cli.barrar_defeito([broken, broken | {"aprovada": True}])                                      # a 2 o Founder já aprovou na folha
    cli.barrar_defeito([broken | {"aprovada": True}, {"corpo": FINE, "aprovada": False}, {}])


@pytest.mark.parametrize("real", [False, True])
def test_troca_marca_o_defeito_ou_usa_a_cena_real(tmp_path, monkeypatch, real):
    import hashlib
    import json
    from PIL import Image
    from test_mvp7_motor import BOA, OlhosFalsos, folha_para_trocar
    from vbp.motor import troca
    folha_para_trocar(tmp_path)
    troca.trocar(tmp_path, "3", "99", "3: senão desenhar", OlhosFalsos())
    spare = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))[1][0] | {"id": "reserva", "titulo": "Cat walking"}
    monkeypatch.setattr(cenas, "reservas", lambda script, options, n, kind: ({"fala": "x", "mostrar": f"A real {kind}"}, [spare] if real else []))

    def draw(script, n, folder):
        Image.new("RGB", (1152, 640), (230, 80, 60)).save(folder / "trecho-02.png")
        return {"trecho": n, "origem": "gerada", "arquivo": "trecho-02.png", "sha256": hashlib.sha256((folder / "trecho-02.png").read_bytes()).hexdigest(), "situacao": "GENERATED", "licenca": "x", "aprovada": False, "vistas": [dict(BOA)], "corpo": BAD}
    done = troca.desenhar(tmp_path, draw, lambda part, theme, image: dict(BOA))
    scene = json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8"))["cenas"][2]
    assert (done["cobertas"], done["desenhadas"]) == (([3], []) if real else ([], [3])) and done["trocadas"] == [3]
    assert scene["escolhida"] == "reserva" if real else scene["avisos"][0].startswith("DESENHO COM DEFEITO")
    assert not real or any("Cena real no lugar do desenho" in a for a in scene["avisos"])
