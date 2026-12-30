"""Motor do MVP 7: regras de fato, licença, tempo de fala e procedência. Sem rede e sem modelo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import mvp7_motor as cli
from vbp import asset_registry
from vbp.motor import cenas, revisor, texto, voz

FACTS = [{"id": 1, "fato": "O polvo tem três corações", "trecho": "Octopuses have three hearts and blue blood", "fonte": "Octopus", "url": "https://x"}]


def script(lines):
    return {"tema": "polvo", "titulo": "Polvo", "trechos": [{"fala": x} for x in lines]}


GOOD = ["O polvo tem três corações.", "E dois deles param de bater", "sempre que ele resolve nadar.", "Por isso ele prefere andar", "devagar pelo fundo do mar,", "usando os braços macios.",
        "O sangue dele também surpreende:", "é azul como tinta de caneta.", "E quem deixa o sangue azul?", "O cobre, um metal comum.", "Ele carrega o ar pelo corpo", "melhor do que o ferro faria",
        "na água muito gelada e escura.", "No fim, nadar cansa tanto o polvo", "que o coração prefere descansar."]


def test_fato_precisa_existir_na_fonte():
    page = {"texto": "Octopuses have three hearts and blue blood, says the text."}
    facts = [{"fato": "certo", "trecho": "Octopuses have three hearts and blue blood"}, {"fato": "inventado", "trecho": "Octopuses can live for five hundred years"}, {"fato": "curto", "trecho": "three hearts"}]
    assert [f["fato"] for f in texto.grounded(facts, [page])] == ["certo"]
    assert texto.grounded("nada", [page]) == []


def test_fonte_que_responde_ao_tema_vem_primeiro():
    filler = "Texto geral sem relação com a pergunta, repetido para dar tamanho ao parágrafo da página. " * 4
    pages = [{"titulo": t, "url": f"https://{lang}.wikipedia.org/{t}", "texto": filler + "\n" + body} for t, lang, body in
             (("Anatomia", "pt", "O coração bombeia o sangue pelo corpo humano o tempo todo, segundo os livros."), ("Polvo", "pt", "O polvo é um molusco marinho que vive no fundo do mar e tem braços."),
              ("Octopus", "en", "Octopuses have three hearts: a systemic heart and two others that pump blood through the gills."))]
    got = texto.order(pages, {"heart", "blood", "gill", "octopus", "coracao", "polvo", "sangue"})
    assert got[0]["titulo"] == "Octopus" and "three hearts" in got[0]["resumo"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_cena_real_baixada_e_vista_e_aceita(monkeypatch, tmp_path):
    source = tmp_path / "origem.mp4"
    camera(source, 0, 240)
    monkeypatch.setattr(cenas, "picture", lambda path: str(path.stat().st_size))
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: {"fit": 9, "beauty": 8, "text": False, "face": False, "wrong_subject": False})
    row = {"id": "commons:x", "tipo": "video", "arquivo": str(source), "duracao": 8.0, "em": 4.0, "situacao": "CC0", "licenca": "CC0", "pagina": "https://c"}
    data = {"tema": "x", "trechos": [{"fala": "a", "mostrar": "b"}]}
    got = cenas.pick(data, [[row]], 0, tmp_path / "cenas", 3.0)
    assert got["origem"] == "acervo" and (tmp_path / "cenas" / got["arquivo"]).stat().st_size > 20_000 and got["usado"][1] - got["usado"][0] == 3.0
    from PIL import Image
    Image.new("CMYK", (1600, 900), (90, 20, 10, 0)).save(tmp_path / "foto.jpg")
    monkeypatch.setattr(cenas, "fetch", lambda url: (tmp_path / "foto.jpg").read_bytes())
    photo = row | {"id": "commons:foto", "tipo": "image", "arquivo": "https://x/foto.jpg", "em": 0}
    assert cenas.pick(data, [[photo]], 0, tmp_path / "cenas", 3.0)["arquivo"] == "trecho-00.jpg"
    marks = iter([6, 9])
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: {"fit": 8, "beauty": next(marks), "text": False, "face": False, "wrong_subject": False})
    best = cenas.pick(data, [[photo, photo | {"id": "commons:bonita"}]], 0, tmp_path / "cenas", 3.0)
    assert best["id"] == "commons:bonita" and len(best["olhadas"]) == 2
    assert cenas.pick(data, [[]], 0, tmp_path / "cenas", 3.0)["origem"] == "gerar"


def test_video_que_combina_vem_antes_da_foto(tmp_path):
    np = pytest.importorskip("numpy")

    class Row(np.ndarray):
        def max(self, dim=None, **k):
            return type("V", (), {"values": np.asarray(self).max(axis=dim)})()

    class Column(np.ndarray):
        clamp = lambda self, min=0: np.maximum(np.asarray(self), min)

    class Seen:
        def __init__(self, value): self.value = value
        def __matmul__(self, other):
            return np.full((1, 1), self.value) if other == "alvo" else type("P", (), {"max": lambda s, dim: type("V", (), {"values": np.zeros(1).view(Column)})()})()

    class Eyes:
        def texts(self, lines): return type("T", (), {"T": "alvo" if lines == ["sea"] else "contra"})()
        def images(self, files): return Seen({"a.jpg": .15, "b.jpg": .12, "c.jpg": .05}[files[0].name])
    rows = [{"id": n, "tipo": kind, "trechos": [0], "quadros": [{"em": 1, "arquivo": n + ".jpg"}]} for n, kind in (("a", "image"), ("b", "video"), ("c", "video"))]
    got = cenas.rank({"trechos": [{"mostrar": "sea"}]}, rows, tmp_path, Eyes())
    assert [g["id"] for g in got[0]] == ["b", "a", "c"]


def test_acervo_que_pede_para_parar_nao_e_chamado_de_novo(monkeypatch, tmp_path):
    import urllib.error
    calls = []

    def full(query, kind):
        calls.append(query)
        raise urllib.error.HTTPError("u", 429, "x", {}, None)
    full.__name__ = "openverse"
    for name in ("commons", "nasa", "inaturalist"):
        monkeypatch.setattr(cenas, name, lambda q, k: [])
    monkeypatch.setattr(cenas, "openverse", full)
    assert cenas.gather({"trechos": [{"buscas": ["octopus reef", "sea"]}]}, tmp_path) == []
    assert len(calls) == 1


def test_trecho_escondido_em_paragrafo_longo_e_encontrado():
    long = "Frase comum sobre a vida marinha em geral. " * 60 + "Octopuses have three hearts that pump blue blood. " + "Outra frase comum sobre o mar. " * 60
    assert "three hearts" in texto.excerpt("Abertura da página com tamanho suficiente para contar como parágrafo.\n" + long, {"octopus", "heart", "blood"}, 1500)


def test_numero_do_tema_sem_prova_para_a_producao(monkeypatch):
    monkeypatch.setattr(texto, "ask", lambda *a, **k: {"fatos": []})
    with pytest.raises(RuntimeError, match="número do tema"):
        texto.find_facts("Por que o polvo tem três corações?", [{"titulo": "x", "url": "u", "texto": "t", "resumo": "t"}])


def test_passos_viram_trechos_na_ordem_e_repeticao_e_recusada(monkeypatch):
    steps = {name: f"frase {i} sobre o mar." for i, (name, *_) in enumerate(texto.PASSOS)} | {"explica_2": ""}
    monkeypatch.setattr(texto, "ask", lambda *a, **k: {"titulo": "T", "passos": steps, "palavras_fortes": ["mar"]})
    data = texto.draft("x", "")
    assert len(data["trechos"]) == len(texto.PASSOS) - 1 and data["trechos"][0]["passo"] == "gancho" and data["trechos"][0]["destaque"] == "mar."
    twice = script(GOOD[:8] + ["Eles bombeiam sangue pelas brânquias.", "Eles bombeiam sangue pelo lugar das brânquias."] + GOOD[10:])
    assert any("ideia repetida" in e for e in texto.check_script(twice, FACTS))


def test_exemplo_da_lua_cumpre_a_retencao_e_resposta_cedo_e_recusada():
    data = {"titulo": "A Lua está indo embora", "trechos": [{"passo": name, "fala": example} for name, _, _, example in texto.PASSOS]}
    assert texto.retained(data) == []
    early = data | {"trechos": [data["trechos"][0], *data["trechos"][7:11], *data["trechos"][1:7], *data["trechos"][11:]]}
    assert any("a resposta aparece em" in e for e in texto.retained(early))


def test_so_o_trecho_errado_e_reescrito(monkeypatch):
    facts = FACTS + [{"id": 2, "fato": "dois corações param", "trecho": "two hearts stop", "fonte": "x", "url": "x"}]
    data = script(GOOD)
    data["trechos"][3]["fala"] = "Por isso ele nasceu verde."
    replies = [{"erros": [{"trecho": 4, "motivo": "inventado", "grave": True}, {"trecho": 2, "motivo": "sinônimo", "grave": False}]},
               {"trocas": [{"trecho": 4, "fala": "E ele prefere andar assim,"}, {"trecho": 1, "fala": "não era para mexer"}]}, {"erros": []}]
    monkeypatch.setattr(texto, "ask", lambda *a, **k: replies.pop(0))
    fixed, left = texto.repair(data, facts, "")
    assert left == [] and fixed["trechos"][3]["fala"] == "E ele prefere andar assim," and fixed["trechos"][0]["fala"] == GOOD[0]


def test_trecho_que_insiste_no_erro_sai_do_texto(monkeypatch):
    facts = FACTS + [{"id": 2, "fato": "dois corações param", "trecho": "two hearts stop", "fonte": "x", "url": "x"}]
    bad, fixed = {"erros": [{"trecho": 9, "motivo": "inventado", "grave": True}]}, {"trocas": []}
    replies = [bad, fixed, bad, fixed, bad, fixed, bad, {"erros": []}]
    monkeypatch.setattr(texto, "ask", lambda *a, **k: replies.pop(0))
    lean, left = texto.repair(script(GOOD), facts, "")
    assert left == [] and len(lean["trechos"]) == len(GOOD) - 1 and GOOD[8] not in [p["fala"] for p in lean["trechos"]]


def test_numeros_por_extenso_e_arredondados():
    assert texto.numbers("trinta e cinco e depois dois mil e quinhentos, 3,8 cm, 2.500 e um polvo") == {35, 2500, 3, 4}
    assert texto.numbers("um polvo e uma onda") == set()


def test_roteiro_bom_passa_e_numero_solto_e_recusado():
    facts = FACTS + [{"id": 2, "fato": "dois corações param", "trecho": "two hearts stop", "fonte": "x", "url": "x"}]
    assert texto.check_script(script(GOOD), facts) == []
    assert any("não estão nos fatos: 2" in e for e in texto.check_script(script(GOOD), FACTS))
    assert any("por extenso" in e for e in texto.check_script(script(["O polvo tem 3 corações."] + GOOD[1:]), facts))
    assert any("gancho" in e for e in texto.check_script(script(["O polvo é um bicho muito estranho que vive no mar."] + GOOD[1:]), facts))
    assert texto.check_script({"trechos": "x"}, facts)


@pytest.mark.parametrize("name,limits,expected", [
    ("CC0", "", "CC0"), ("Public domain", "", "PUBLIC_DOMAIN"), ("CC BY 4.0", "", "CC_BY"), ("CC BY-SA 4.0", "", None), ("CC BY-NC 2.0", "", None), ("CC BY-ND 2.0", "", None),
    ("GFDL", "", None), ("Copyrighted free use", "", None), ("CC BY 2.0", "personality", None), ("", "", None)])
def test_so_entra_licenca_que_permite_monetizar(name, limits, expected):
    got = cenas.licence({"LicenseShortName": {"value": name}, "Restrictions": {"value": limits}})
    assert (got[0] if got else None) == expected


def test_olho_recusa_texto_rosto_e_assunto_errado():
    good = {"fit": 8, "beauty": 6, "text": False, "face": False, "wrong_subject": False}
    assert cenas.accepted(good)
    for change in ({"fit": 5}, {"beauty": 3}, {"text": True}, {"face": True}, {"wrong_subject": True}, {"fit": "alto"}):
        assert not cenas.accepted(good | change)
    assert not cenas.accepted({})


def test_cada_palavra_recebe_tempo_mesmo_quando_ouvida_diferente():
    spoken = script(["O mar sobe.", "A Lua puxa forte."])
    heard = [{"palavra": w, "inicio": i * .5, "fim": i * .5 + .4} for i, w in enumerate("o mar sobe a rua puxa forte".split())]
    rows = voz.align(spoken, heard, 3.6)
    assert [len(r) for r in rows] == [3, 4]
    flat = [w for r in rows for w in r]
    assert flat[4]["palavra"] == "Lua" and flat[3]["fim"] <= flat[4]["inicio"] < flat[4]["fim"] <= flat[5]["inicio"]
    assert all(a["inicio"] <= b["inicio"] for a, b in zip(flat, flat[1:]))
    assert voz.match(spoken, heard) > .8


def test_maquinas_dividem_todos_os_trechos():
    assert sorted(sum((cli.share(14, f"{i}/4") for i in range(4)), [])) == list(range(14))
    with pytest.raises(ValueError):
        cli.share(4, "4/4")


def test_credito_e_relatorio_dizem_o_que_e_gerado():
    real = {"origem": "acervo", "titulo": "Octopus", "autor": "Ana", "licenca": "CC BY 4.0", "pagina": "https://c"}
    data = script(["O mar.", "O polvo."]) | {"fatos": FACTS}
    for part in data["trechos"]:
        part["mostrar"] = "sea"
    text = cli.report(data, {"nome": "Thiago"}, [real, {"origem": "gerada", "aprovada": False}], {"direitos": "ok"})
    assert "1 reais e 1 geradas" in text and "Ana — CC BY 4.0" in text and "não aprovou" in text and "sintético" in text
    assert cli.srt([[0.25, 1.5, "Oi"]]).startswith("1\n00:00:00,250 --> 00:00:01,500\nOi")


def test_dossie_do_acervo_aceita_a_situacao_de_cada_origem():
    assert {"CC0", "CC_BY", "PUBLIC_DOMAIN", "GENERATED"} <= asset_registry.RIGHTS


def test_legenda_e_cortes_seguem_a_fala():
    pytest.importorskip("cv2")
    from vbp.motor import montagem
    data = script(["O mar sobe.", "A Lua puxa a água com muita força, todo santo dia."])
    words = [w for p in data["trechos"] for w in p["fala"].split()]
    heard = [{"palavra": w, "inicio": i * .4, "fim": i * .4 + .35} for i, w in enumerate(words)]
    spoken = {"duracao": len(words) * .4, "palavras": voz.align(data, heard, len(words) * .4)}
    line = montagem.timeline(data, spoken)
    assert line["inicios"][0] == 0 and abs(line["inicios"][1] - (montagem.LEAD + 1.2 - .12)) < .01
    assert abs(sum(montagem.needs(data, spoken)) - line["total"]) < .05
    rows = montagem.captions(data, spoken)
    assert " ".join(w for r in rows for w, _ in r["palavras"]) == " ".join(words)
    assert all(a["fim"] <= b["inicio"] + 1e-6 for a, b in zip(rows, rows[1:]))
    assert json.dumps(rows)


def test_acervo_ocupado_nao_vira_zero_filmagem(monkeypatch):
    """Em 30/12/2026 a busca ocupada era lida como "não existe vídeo" e o motor caía em foto."""
    page = {"index": 1, "title": "File:Flamingo.webm", "videoinfo": [{"width": 1920, "height": 1080, "duration": 9, "url": "https://x/f.webm", "descriptionurl": "https://c/f",
            "extmetadata": {"LicenseShortName": {"value": "CC0"}}, "derivatives": [{"height": 1080, "type": "video/webm", "src": "https://x/f1080.webm"}]}]}
    busy, replies = {"error": {"code": "cirrussearch-too-busy-error"}}, []
    monkeypatch.setattr(cenas, "get_json", lambda url: replies.pop(0))
    monkeypatch.setattr(cenas.time, "sleep", lambda s: None)
    monkeypatch.setitem(cenas.patience, "resta", 1500.0)
    replies[:] = [busy, {"query": {"pages": {"1": page}}}, {"batchcomplete": ""}]
    assert [r["titulo"] for r in cenas.commons("flamingo", "video")] == ["Flamingo.webm"]
    replies[:] = [busy] * 20
    with pytest.raises(cenas.Busy):
        cenas.commons("flamingo", "video")


@pytest.mark.parametrize("way", texto.JEITOS)
def test_exemplo_de_cada_jeito_cumpre_as_regras(way):
    steps, _ = texto.JEITOS[way]
    data = {"titulo": " ".join(steps[0][3].split()[:4]), "trechos": [{"passo": name, "fala": example} for name, _, _, example in steps]}
    assert {"pergunta", "resposta", "explica", "explica_2"} <= {name for name, *_ in steps}
    assert all(len(example.split()) <= limit for _, limit, _, example in steps)
    # O exemplo da Lua fala "quatro", número que os fatos de um vídeo real trariam.
    assert texto.check_script(data, [{"fato": "4 centímetros", "trecho": "4 centimetres"}]) == []


def test_jeito_e_angulo_chegam_ao_modelo_e_o_padrao_nao_muda(monkeypatch):
    asked = []
    monkeypatch.setattr(texto, "ask", lambda prompt, *a, **k: asked.append(prompt) or {"titulo": "T", "passos": {"gancho": "O mar é salgado."}})
    old, new = texto.draft("x", ""), texto.draft("x", "", way="mito", angle="A natureza cuida em silêncio")
    assert "sobre a Lua" in asked[0] and "olhar do autor" not in asked[0] and (old["jeito"], old["angulo"]) == ("misterio", "")
    assert "sobre o avestruz" in asked[1] and "A natureza cuida em silêncio" in asked[1] and "crenca" in asked[1]
    assert (new["jeito"], new["angulo"]) == ("mito", "A natureza cuida em silêncio")
    monkeypatch.setattr(texto, "ask", lambda prompt, *a, **k: asked.append(prompt) or {"erros": []})
    texto.doubts(script(GOOD), FACTS)
    texto.doubts(script(GOOD) | {"angulo": "opinião minha"}, FACTS)
    assert "opinião do autor" not in asked[2] and "opinião minha" in asked[3]


def test_roteiro_final_guarda_jeito_e_angulo_e_o_relatorio_mostra(monkeypatch):
    monkeypatch.setattr(texto, "draft", lambda theme, listed, extra, heat, way, angle: script(GOOD) | {"jeito": way, "angulo": angle})
    monkeypatch.setattr(texto, "check_script", lambda data, facts: [])
    monkeypatch.setattr(texto, "better", lambda theme, options: options[0])
    monkeypatch.setattr(texto, "repair", lambda data, facts, listed: (data, []))
    got = texto.write_script("polvo", FACTS, way="analogia", angle="minha visão")
    assert (got["jeito"], got["angulo"]) == ("analogia", "minha visão")
    page = cli.report(got | {"trechos": [], "fatos": []}, {"nome": "Thiago"}, [], {})
    assert "analogia" in page and "minha visão" in page
    assert "pode parecer genérico" in cli.report({"titulo": "T", "tema": "x", "trechos": [], "fatos": []}, {"nome": "Thiago"}, [], {})


# ---------------------------------------------------------------- revisor
GUEPARDO = Path(__file__).parent / "fixtures/motor-guepardo"   # vídeo real do motor, 30/12/2026: 12 imagens paradas e um guepardo no lugar do gato


def test_revisor_reprova_o_video_do_guepardo(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["mvp7_motor.py", "revisar", str(GUEPARDO)])
    assert cli.main() == 1
    review = json.loads(capsys.readouterr().out)
    assert review["assunto"] == ["gato"] and any("guepardo" in m for m in review["motivos"]) and any("imagem parada" in m for m in review["motivos"])


def test_revisor_aprova_gato_filmado_e_separa_bichos_parecidos():
    data = {"tema": "Por que o gato sempre cai em pé?", "trechos": []}
    cat = {"id": "a", "origem": "acervo", "tipo": "video", "titulo": "Black Cat walking.webm", "descricao": "My cat"}
    assert revisor.revisar(data, [cat] * 4, [3.0] * 4)["aprovado"]
    still = cat | {"tipo": "image"}
    assert revisor.revisar(data, [cat, still, cat, cat], [3.0] * 4)["aprovado"]          # um pouco de foto pode
    assert not revisor.revisar(data, [cat, still, still, cat], [3.0] * 4)["aprovado"]    # metade parada não
    for text, wanted in (("Two sea lions on a beach", {"foca"}), ("Wild cat in the forest", {"gato-selvagem"}), ("A domestic cat and a dog", {"gato", "cachorro"}), ("Uma onça-pintada", {"onca"}),
                         ("Cat's Eye Nebula", set()), ("Caterpillar eating", set()), ("Kittens playing", {"gato"}), ("Um dia de sol", set())):
        assert revisor.bichos(text) == wanted, text
    assert revisor.conferir_cena({"gato"}, {"titulo": "A cat and a dog.webm"}) == ""
    assert "olhar cego" in revisor.conferir_cena({"gato"}, {"titulo": "IMG_2031.webm"}, {"shows": "an animal running"}, {"animais": ["cheetah"], "certeza": True})
    assert revisor.assunto({"tema": "Por que o céu é azul?", "titulo": "O azul"}) == set()   # sem animal, só a imagem parada é conferida


def test_motor_nem_baixa_arquivo_de_outro_animal(monkeypatch, tmp_path):
    monkeypatch.setattr(cenas, "download", lambda *a: pytest.fail("não deveria baixar"))
    row = json.loads((GUEPARDO / "dossie.json").read_text(encoding="utf-8"))["cenas"][7]
    got = cenas.pick({"tema": "Por que o gato sempre cai em pé?", "trechos": [{"fala": "a", "mostrar": "b"}]}, [[row]], 0, tmp_path, 3.0)
    assert got["origem"] == "gerar" and "guepardo" in got["olhadas"][0]["recusa"]


# ---------------------------------------------------------------- um animal só e imagem firme
def camera(path, jitter, length=60):
    """Filme de teste: textura fixa vista por uma câmera que passeia devagar e treme o quanto for pedido."""
    import cv2
    import numpy as np
    rng = np.random.default_rng(3)
    wall = cv2.resize(rng.integers(0, 255, (90, 150, 3), dtype=np.uint8), (1500, 900), interpolation=cv2.INTER_CUBIC)
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30, (960, 540))
    for n in range(length):
        dx, dy = rng.normal(0, jitter, 2) if jitter else (0, 0)
        x, y = int(200 + n * min(2, 300 / length) + dx), int(180 + dy)
        out.write(wall[y:y + 540, x:x + 960])
    out.release()
    return path


def test_tremido_separa_passeio_suave_de_mao_tremendo(tmp_path):
    from vbp.motor import firme
    smooth, shaky = firme.tremido(camera(tmp_path / "a.mp4", 0)), firme.tremido(camera(tmp_path / "b.mp4", 6))
    assert smooth < firme.LEVE < firme.MAX_TREMIDO < shaky


def test_estabilizar_nao_mexe_no_que_ja_esta_firme_nem_quebra_sem_o_filtro(tmp_path, monkeypatch):
    from vbp.motor import firme
    clip = camera(tmp_path / "a.mp4", 0)
    before = clip.read_bytes()
    assert not firme.estabilizar(clip)["estabilizada"] and clip.read_bytes() == before
    monkeypatch.setattr(firme, "tremido", lambda path: 9.0)
    monkeypatch.setattr(firme.subprocess, "run", lambda *a, **k: type("R", (), {"returncode": 1})())
    assert firme.estabilizar(clip) == {"antes": 9.0, "depois": 9.0, "estabilizada": False} and clip.read_bytes() == before


def test_revisor_reprova_troca_de_animal_e_tremido(tmp_path):
    data = {"tema": "A gata que manda na casa", "trechos": []}
    cat = {"id": "a", "origem": "acervo", "tipo": "video", "titulo": "Cat.webm", "elenco": "Ana / preta"}
    assert revisor.revisar(data, [cat] * 3, [3.0] * 3)["aprovado"]
    other = revisor.revisar(data, [cat, cat | {"elenco": "Ana / laranja"}, {"origem": "gerada", "tipo": "video"}], [3.0] * 3)
    assert sum("não é o mesmo animal" in m for m in other["motivos"]) == 2
    camera(tmp_path / "t.mp4", 6)
    assert any("tremida" in m for m in revisor.revisar(data, [cat | {"arquivo": "t.mp4"}], [2.0], tmp_path)["motivos"])


def test_elenco_fica_com_um_animal_so_e_para_quando_falta_filmagem():
    from vbp.motor import elenco
    row = lambda n, coat, gap=.02, author="Ana": {"id": f"{coat}{n}", "autor": author, "pelagem": coat, "folga": gap, "quadros": [{"em": 5}, {"em": 15}, {"em": 25}]}
    rows = [row(n, "preta") for n in range(6)] + [row(n, "laranja") for n in range(5)] + [row(9, "preta", .001), row(8, "preta", author="Rui")]
    got = elenco.escolher(rows, 9)
    assert {g["elenco"] for g in got} == {"Ana / preta"} and len(got) == 18 and all(len(g["quadros"]) == 1 for g in got)
    with pytest.raises(ValueError, match="animal só"):
        elenco.escolher(rows, 10)


def test_elenco_espera_quando_o_acervo_pede_e_corta_momentos_espacados(monkeypatch, tmp_path):
    import urllib.error
    from vbp.motor import elenco
    answers = iter([urllib.error.HTTPError("u", 429, "x", {"Retry-After": "7"}, None), b"video"])
    slept = []

    def fetch(url):
        got = next(answers)
        if isinstance(got, Exception):
            raise got
        return got
    monkeypatch.setattr(cenas, "fetch", fetch)
    monkeypatch.setattr(elenco.time, "sleep", slept.append)
    monkeypatch.setattr(cenas, "frame", lambda source, at, target: True)
    shots = elenco.fatias({"leve": "u", "duracao": 33.0}, tmp_path, 0)
    assert slept == [7, elenco.PAUSA] and len(shots) == 4 and all(b["em"] - a["em"] >= 8 for a, b in zip(shots, shots[1:]))
