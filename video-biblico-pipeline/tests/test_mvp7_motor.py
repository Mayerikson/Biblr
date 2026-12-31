"""Motor do MVP 7: regras de fato, licença, tempo de fala e procedência. Sem rede e sem modelo."""
import hashlib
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
    monkeypatch.setattr(texto, "draft", lambda theme, listed, extra, heat, way, angle, plan: script(GOOD) | {"jeito": way, "angulo": angle})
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


# ---------------------------------------------------------------- prévia, storyboard e aprovação
PREVIA = {"o_que_e": "O polvo tem três corações. Dois mandam sangue para as brânquias.", "para_quem": "Quem gosta de bicho estranho.", "angulo": "Um corpo que precisa de ajuda para nadar.",
          "gancho": "Nadar quase para um coração.", "imagens": [{"mostrar": f"octopus {n}", "buscas": ["octopus"], "legenda": f"polvo {n}"} for n in ("a", "b", "c")]}


def test_previa_confere_gancho_numeros_e_tres_imagens():
    from vbp.motor import previa
    facts = [{"fato": "O polvo tem três corações, e dois servem às brânquias", "trecho": "three hearts"}]
    assert previa.conferir(PREVIA, facts) == []
    assert any("9 palavras" in e for e in previa.conferir(PREVIA | {"gancho": "uma frase comprida demais para abrir o vídeo de hoje aqui."}, facts))
    assert any("não estão nos fatos" in e for e in previa.conferir(PREVIA | {"o_que_e": "Ele tem nove cérebros."}, facts))
    assert any("faltam imagens" in e for e in previa.conferir(PREVIA | {"imagens": PREVIA["imagens"][:2]}, facts))
    assert any("diferentes" in e for e in previa.conferir(PREVIA | {"imagens": [PREVIA["imagens"][0]] * 3}, facts))
    assert previa.conferir({"gancho": "x"}, facts)


def test_roteiro_usa_o_gancho_e_as_fontes_aprovadas_na_previa(monkeypatch):
    asked = []
    monkeypatch.setattr(texto, "research", lambda theme: pytest.fail("não pesquisa de novo"))
    monkeypatch.setattr(texto, "find_facts", lambda theme, pages, known=None: asked.append([p["url"] for p in pages]) or [])
    monkeypatch.setattr(texto, "write_script", lambda theme, facts, way, angle, plan: {"trechos": [], "plano": plan["gancho"]})
    monkeypatch.setattr(texto, "direct", lambda data: data)
    ready = PREVIA | {"paginas": [{"titulo": "A", "url": "a"}, {"titulo": "B", "url": "b"}], "fatos": [{"id": 1, "fato": "x", "trecho": "y", "fonte": "A", "url": "a"}]}
    assert texto.make("polvo", preview=ready)["plano"] == PREVIA["gancho"] and asked == [["b"]]
    monkeypatch.setattr(texto, "ask", lambda *a, **k: {"titulo": "t", "passos": {"gancho": "Outro gancho.", "resposta": "O mar."}})
    assert texto.draft("polvo", "", plan_ok=ready)["trechos"][0]["fala"] == PREVIA["gancho"]


def folha_pronta(tmp_path):
    from PIL import Image
    from vbp.motor import previa
    (tmp_path / "miniaturas").mkdir()
    for n in range(4):
        Image.new("RGB", (448, 252), (40 * n, 90, 160)).save(tmp_path / "miniaturas" / f"q{n}.jpg")
    row = lambda n, kind="video", title=None: {"id": f"c{n}", "tipo": kind, "titulo": title or f"Sky {'abcd'[n]}.webm", "autor": "Ana", "licenca": "CC0", "pagina": "https://c", "em": 3, "quadro": f"q{n}.jpg", "miniatura": "https://c/t.jpg"}
    data = {"titulo": "Céu", "tema": "O céu vermelho", "trechos": [{"fala": f, "mostrar": "sky"} for f in ("O azul foi embora.", "Sobrou o vermelho.", "E ninguém viu.")]}
    options = [[row(0), row(1)], [row(2, "image", "Sunset 12.jpg"), row(3, "image", "Sunset 13.jpg")], []]
    views = {"q0.jpg": {"fit": 3, "beauty": 9}, "q1.jpg": {"fit": 8, "beauty": 8}, "q2.jpg": {"fit": 6, "beauty": 8}, "q3.jpg": {"fit": 2, "beauty": 2}}
    board = previa.montar(data, options, tmp_path, lambda part, theme, image: views[image.name], hook="Outro gancho.")
    for name, content in (("roteiro.json", data), ("candidatas.json", options), ("storyboard.json", board)):
        (tmp_path / name).write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return previa, board, options


def test_storyboard_escolhe_avisa_e_desenha_a_folha(tmp_path):
    previa, board, _ = folha_pronta(tmp_path)
    first, second, third = board["cenas"]
    assert first["escolhida"] == "c1" and not first["avisos"]
    assert second["escolhida"] == "c2" and any("combina pouco" in a for a in second["avisos"]) and "Foto parada." in second["avisos"]
    assert third["escolhida"] is None and "desenhar" in third["avisos"][0]
    assert any("gancho mudou" in a for a in board["avisos"]) and any("imagem parada" in a for a in board["avisos"])
    assert previa.folha_storyboard(board, tmp_path).stat().st_size > 5_000
    page = previa.resumo(tmp_path, 4.2, "99")
    assert "origem **99**" in page and "Sobrou o vermelho." in page and page.count("<img") == 2


def test_parte_pesada_so_roda_com_aprovacao_do_mesmo_conteudo(tmp_path, monkeypatch):
    previa, board, _ = folha_pronta(tmp_path)
    monkeypatch.setattr("sys.argv", ["mvp7_motor.py", "voz", str(tmp_path)])
    with pytest.raises(ValueError, match="sem aprovação"):
        cli.main()
    assert previa.aprovar(tmp_path, "Mayerikson")["por"] == "Mayerikson"
    options = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in options[0]] == ["c1", "c0"] and options[0][0]["aprovada"] and options[2] == []
    previa.exigir(tmp_path)
    script_ = json.loads((tmp_path / "roteiro.json").read_text(encoding="utf-8"))
    script_["trechos"][0]["fala"] = "Outra frase."
    (tmp_path / "roteiro.json").write_text(json.dumps(script_), encoding="utf-8")
    with pytest.raises(ValueError, match="aprove de novo"):
        previa.exigir(tmp_path)
    with pytest.raises(ValueError, match="mudou depois do storyboard"):
        previa.aprovar(tmp_path, "Mayerikson")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_cena_aprovada_pelo_founder_nao_e_trocada_pela_ia(monkeypatch, tmp_path):
    source = camera(tmp_path / "origem.mp4", 0, 240)
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: pytest.fail("a IA não opina em cena aprovada"))
    row = {"id": "commons:x", "tipo": "video", "arquivo": str(source), "duracao": 8.0, "em": 4.0, "aprovada": True}
    got = cenas.pick({"tema": "x", "trechos": [{"fala": "a", "mostrar": "b"}]}, [[row, row | {"id": "outra"}]], 0, tmp_path / "cenas", 3.0)
    assert got["id"] == "commons:x" and got["olhadas"][0]["por"].startswith("Founder")


def test_fluxo_para_em_cada_etapa():
    flow = (cli.ROOT.parent / ".github/workflows/motor-mvp7.yml").read_text(encoding="utf-8")
    assert "default: previa" in flow and "if: inputs.etapa == 'video'" in flow
    heavy = flow[flow.index("  voz:\n"):flow.index("  cenas:\n")]
    assert "needs: aprovacao" in heavy and "needs: voz" in flow


def test_fotos_da_previa_param_no_primeiro_acervo_que_basta(monkeypatch, tmp_path):
    asked = []
    row = lambda n: {"id": f"o{n}", "miniatura": "u", "tipo": "image"}

    def fast(query, kind):
        asked.append(("openverse", query))
        return [row(f"{query}{n}") for n in range(3 if query == "a" else 1)]

    def slow(query, kind):
        asked.append(("commons", query))
        raise cenas.Busy("cheio")
    fast.__name__, slow.__name__ = "openverse", "commons"
    monkeypatch.setattr(cenas, "openverse", fast)
    monkeypatch.setattr(cenas, "commons", slow)
    monkeypatch.setattr(cenas, "fetch", lambda url, limit=0: b"x")
    rows = cenas.photos({"trechos": [{"buscas": ["a", "b"]}, {"buscas": ["c", "d"]}]}, tmp_path, enough=3)
    assert asked == [("openverse", "a"), ("openverse", "c"), ("commons", "c"), ("openverse", "d"), ("commons", "d")] and len(rows) == 5


def test_wikipedia_ocupada_ganha_nova_chance(monkeypatch):
    answers = iter([{"error": {"code": "cirrussearch-too-busy-error"}}, {"query": {"search": []}}])
    monkeypatch.setattr(texto, "get_json", lambda url: next(answers))
    monkeypatch.setattr(texto.time, "sleep", lambda s: None)
    assert texto.wiki("pt", "polvo") == []
    monkeypatch.setattr(texto, "get_json", lambda url: {"error": {"code": "busy"}})
    with pytest.raises(RuntimeError, match="não respondeu"):
        texto.wiki("pt", "polvo")


def test_storyboard_avisa_astro_trocado_mesma_gravacao_e_barra_preta(tmp_path):
    from PIL import Image
    from vbp.motor import previa
    assert previa.estranha({"titulo": "Full Moon at KSC"}, "orange clouds at sunset") == "a Lua"
    assert not previa.estranha({"titulo": "Full Moon at KSC"}, "the Moon over the sea")
    assert previa.serie({"titulo": "Sun sets on Full Artemis II Stack at Launch Pad 39B"}) == previa.serie({"titulo": "Sun sets on Full Artemis II Stack at Launch Pad 39 (2)"})
    assert previa.serie({"titulo": "What's Up: May 2021"}) != previa.serie({"titulo": "What's Up: July 2021"})
    image = Image.new("RGB", (448, 252), (120, 90, 140))
    image.save(tmp_path / "a.png")
    image.paste((0, 0, 0), (0, 0, 24, 252))
    image.paste((0, 0, 0), (424, 0, 448, 252))
    image.save(tmp_path / "b.png")
    Image.new("RGB", (448, 252), (4, 4, 8)).save(tmp_path / "noite.png")
    assert [previa.barras(tmp_path / n) for n in ("a.png", "b.png", "noite.png")] == [False, True, False]


# ---------------------------------------------------------------- trocar só a cena recusada
class OlhosFalsos:
    """Compara pela cor média, para o teste não baixar modelo."""

    def images(self, files):
        import numpy as np
        from PIL import Image
        rows = np.array([np.asarray(Image.open(f).convert("RGB")).reshape(-1, 3).mean(axis=0) for f in files]) - 100
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)

    def texts(self, lines):
        import numpy as np
        return np.array([[1.0, 0, 0] if line == "sky" else [0, 0, 0] for line in lines])


def folha_para_trocar(tmp_path):
    from PIL import Image
    previa, board, options = folha_pronta(tmp_path)
    paint = lambda name, color: Image.new("RGB", (448, 252), color).save(tmp_path / "miniaturas" / name)
    for name, color in (("c0009-5.0.jpg", (2, 2, 2)), ("c0009-9.5.jpg", (250, 120, 90)), ("q8.jpg", (240, 100, 100)), ("q7.jpg", (1, 1, 1))):
        paint(name, color)
    extra = lambda n, title, frame: {"id": n, "tipo": "video", "titulo": title, "autor": "Ana", "licenca": "CC0", "pagina": "https://c", "em": 5.0, "quadro": frame, "miniatura": "https://c/t.jpg"}
    options[2] += [extra("lua", "Full Moon rising", "q8.jpg"), extra("preta", "Night", "q7.jpg"), extra("boa", "Red dusk", "c0009-5.0.jpg")]
    board["opcoes_sha256"] = previa.marca(options)
    for name, content in (("candidatas.json", options), ("storyboard.json", board)):
        (tmp_path / name).write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return previa


BOA = {"fit": 9, "beauty": 8}


def test_troca_so_a_cena_pedida_com_o_que_ja_foi_baixado(tmp_path):
    from vbp.motor import troca
    previa = folha_para_trocar(tmp_path)
    previa.aprovar(tmp_path, "Mayerikson")
    # a aprovação reordena as candidatas; a folha volta a ser a de antes dela, como na execução de origem
    board = json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8"))
    board["opcoes_sha256"] = previa.marca(json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8")))
    options = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))
    options[2] = [{"id": "boa", "tipo": "video", "titulo": "Red dusk", "autor": "Ana", "licenca": "CC0", "pagina": "https://c", "em": 5.0, "quadro": "c0009-5.0.jpg", "miniatura": "https://c/t.jpg"}]
    board["opcoes_sha256"] = previa.marca(options)
    (tmp_path / "candidatas.json").write_text(json.dumps(options), encoding="utf-8")
    (tmp_path / "storyboard.json").write_text(json.dumps(board), encoding="utf-8")
    marks, words = troca.impressao(tmp_path), (tmp_path / "roteiro.json").read_bytes()
    done = troca.trocar(tmp_path, "1", "99", "", OlhosFalsos(), lambda *a: dict(BOA), lambda *a: pytest.fail("não busca se a baixada serve"))
    new = json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8"))
    assert done["trocadas"] == [1] == done["das_baixadas"]
    assert new["cenas"][0]["escolhida"] == "boa" and new["cenas"][0]["em"] == 9.5   # o quadro preto perdeu para outro do mesmo vídeo
    assert new["cenas"][1:] == board["cenas"][1:] and (tmp_path / "roteiro.json").read_bytes() == words
    assert troca.impressao(tmp_path)[1:] == marks[1:] and troca.impressao(tmp_path)[0] != marks[0]
    assert not (tmp_path / "aprovacao.json").exists()   # o sim antigo caiu
    with pytest.raises(ValueError, match="sem aprovação"):
        previa.exigir(tmp_path)
    assert previa.folha_storyboard(new, tmp_path).is_file() and troca.folha(new, tmp_path).stat().st_size > 5_000
    page = previa.resumo(tmp_path, 8, "100")
    assert page.count("| igual |") == 2 and page.count("| trocada |") == 1 and "Roteiro: igual" in page
    previa.aprovar(tmp_path, "Mayerikson")   # a folha nova aceita aprovação própria, com a cena nova na frente
    previa.exigir(tmp_path)
    kept = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))[0]
    assert kept[0]["id"] == "boa" and "c1" not in [r["id"] for r in kept]   # a recusada não volta como reserva


def test_troca_recusa_escura_e_lua_e_so_busca_quando_falta(tmp_path):
    from vbp.motor import troca
    folha_para_trocar(tmp_path)
    looked, searched = [], []

    def look(part, theme, image):
        looked.append(image.name)
        return {"fit": 9, "beauty": 8, "wrong_subject": True, "other_world": True}

    done = troca.trocar(tmp_path, "3", "99", "", OlhosFalsos(), look, lambda script, n, folder, turn, queries, skip, kinds: searched.append((n, queries, "c1" in skip)) or [], lambda part, theme: ["red sky"])
    assert "q8.jpg" not in looked and "q7.jpg" not in looked and "c0009-9.5.jpg" in looked and searched == [(2, ["red sky"], True)]
    assert done["trocadas"] == [] and all(a == b for a, b in done["prova"]["cenas"].values())
    assert "não achei cena melhor para 3" in "\n".join(troca.texto_resumo(json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8"))))


def test_troca_para_se_algo_mais_mudar_ou_se_o_numero_nao_existe(tmp_path, monkeypatch):
    from vbp.motor import troca
    previa = folha_para_trocar(tmp_path)
    assert troca.numeros("3, 7 e 12", 13) == [2, 6, 11]
    for bad in ("", "tudo", "0", "14", "3-7", "$(ls)"):
        with pytest.raises(ValueError):
            troca.numeros(bad, 13)
    honest = previa.cena

    def careless(n, part, row, view, theme, folder):
        (folder / "miniaturas" / "q2.jpg").write_bytes(b"outra")   # estraga a miniatura da cena 2
        return honest(n, part, row, view, theme, folder)
    monkeypatch.setattr(previa, "cena", careless)
    with pytest.raises(ValueError, match="não devia"):
        troca.trocar(tmp_path, "1", "99", "", OlhosFalsos(), lambda *a: dict(BOA), lambda *a: [])


def test_segunda_troca_nao_repete_recusada_e_compara_com_a_folha_original(tmp_path):
    from vbp.motor import troca
    folha_para_trocar(tmp_path)
    marks = troca.impressao(tmp_path)
    go = lambda which, look: troca.trocar(tmp_path, which, "99", "", OlhosFalsos(), look, lambda *a: [], lambda *a: ["x"])
    bad = go("3", lambda *a: {"fit": 2, "beauty": 8})
    assert [r["titulo"] for r in bad["recusadas"]["3"]] == ["Red dusk"]
    assert go("3", lambda *a: pytest.fail("esta já foi olhada e recusada"))["trocadas"] == []
    assert go("1", lambda *a: dict(BOA))["trocadas"] == [1]
    total = troca.acumulado(json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8")))
    assert total["pedidas"] == [1, 3] and total["trocadas"] == [1] and total["antes"][1]["escolhida"] == "c1"
    assert [a == b for a, b in total["prova"].values()] == [False, True, True] and total["prova"]["1"][0] == marks[0]


def test_fluxo_da_troca_nao_refaz_nada_e_derruba_a_folha_antiga():
    flow = (cli.ROOT.parent / ".github/workflows/motor-mvp7.yml").read_text(encoding="utf-8")
    swap = flow[flow.index("  trocar:\n"):flow.index("  folha:\n")]
    assert "mvp7_motor.py trocar" in swap and "needs:" not in swap and not any(f"mvp7_motor.py {x}" in swap for x in ("roteiro", "buscar", "voz", "aprovar"))
    assert "substitui-${{ env.ORIGEM }}" in swap
    gate = flow[flow.index("  aprovacao:\n"):flow.index("  voz:\n")]
    assert gate.index("substitui-$vale") < gate.index("mvp7_motor.py aprovar")


def test_pedido_do_founder_vira_busca_corte_ou_desenho(monkeypatch):
    from vbp.motor import troca
    got = troca.pedidos('7: "orange sunset sky timelapse", "sunset over sea", senão desenhar; 13: cortar', [6, 12])
    assert got == {6: {"termos": ["orange sunset sky timelapse", "sunset over sea"], "cortar": False, "desenhar": True}, 12: {"termos": [], "cortar": True, "desenhar": False}}
    assert troca.pedidos("céu azul", [2])[2]["termos"] == ["céu azul"] and troca.pedidos("", [2]) == {}
    for bad, asked in (("céu azul", [1, 2]), ("9: mar", [2])):
        with pytest.raises(ValueError):
            troca.pedidos(bad, asked)
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: {"buscas": ["blue sky"]})
    assert troca.ingles(["céu azul"]) == ["blue sky"]
    monkeypatch.setattr(cenas, "ask", lambda *a, **k: pytest.fail("inglês vai como foi escrito"))
    assert troca.ingles(["sunset clouds horizon"]) == ["sunset clouds horizon"]
    assert troca.FEITO.search("Raindrop Sizes: Animation") and troca.FEITO.search("Full Moon at KSC") and not troca.FEITO.search("Sunset clouds")


def test_pedido_corta_barra_busca_o_que_ele_disse_e_desenha_se_falhar(tmp_path):
    from PIL import Image
    from vbp.motor import troca
    previa = folha_para_trocar(tmp_path)
    bars = Image.new("RGB", (448, 252), (0, 0, 0))
    bars.paste((90, 120, 200), (24, 0, 424, 252))
    bars.save(tmp_path / "miniaturas" / "q1.jpg", quality=95)
    marks, words, searched, judged = troca.impressao(tmp_path), (tmp_path / "roteiro.json").read_bytes(), [], []

    def search(script, n, folder, turn, queries, skip, kinds):
        searched.append((n, queries, kinds))
        Image.new("RGB", (448, 252), (240, 110, 90)).save(folder / "miniaturas" / "c0001-2.0.jpg")
        return [{"id": "nova", "tipo": "video", "titulo": "Fake dusk", "autor": "Ana", "licenca": "CC0", "pagina": "https://c", "em": 2.0, "quadro": "c0001-2.0.jpg", "miniatura": ""}]

    def look(part, theme, image):
        judged.append(part["mostrar"])
        return {"fit": 9, "beauty": 8, "wrong_subject": True, "animated": True}
    done = troca.trocar(tmp_path, "1, 3", "99", "1: cortar; 3: red sky, senão desenhar", OlhosFalsos(), look, search)
    assert done["cortadas"] == [1] == done["trocadas"] and done["desenhar"] == [3] and done["achadas"] == {"3": 1}
    assert searched == [(2, ["red sky"], ("video", "image"))] and "red sky" in judged[0]   # julgada pelo pedido, não pelo plano do roteiro
    row = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))[0][0]
    assert row["id"] == "c1" and .05 <= row["corte"][0] <= .07 and .93 <= row["corte"][2] <= .95 and row["corte"][1::2] == [0.0, 1.0]
    assert troca.faixas(tmp_path / "miniaturas" / row["quadro"]) is None

    def draw(script, n, folder):
        assert script["trechos"][n]["mostrar"] == "red sky"
        Image.new("RGB", (1152, 640), (230, 80, 60)).save(folder / "trecho-02.png")
        return {"trecho": n, "origem": "gerada", "tipo": "image", "arquivo": "trecho-02.png", "sha256": hashlib.sha256((folder / "trecho-02.png").read_bytes()).hexdigest(), "situacao": "GENERATED", "licenca": "x", "modelo": "m", "aprovada": True, "vistas": [dict(BOA)]}
    drawn = troca.desenhar(tmp_path, draw)
    assert drawn["trocadas"] == [1, 3] and drawn["desenhadas"] == [3] and drawn["desenhar"] == []
    now = troca.impressao(tmp_path)
    assert now[1] == marks[1] and now[0] != marks[0] and now[2] != marks[2] and (tmp_path / "roteiro.json").read_bytes() == words
    assert [a == b for a, b in drawn["prova"]["cenas"].values()] == [False, True, False]
    board = json.loads((tmp_path / "storyboard.json").read_text(encoding="utf-8"))
    assert "Desenho da IA, parado." in board["cenas"][2]["avisos"] and troca.folha(board, tmp_path).is_file() and "desenho da IA" in previa.resumo(tmp_path, 1, "5")
    previa.aprovar(tmp_path, "Mayerikson")
    options = json.loads((tmp_path / "candidatas.json").read_text(encoding="utf-8"))
    got = cenas.pick(json.loads(words), options, 2, tmp_path / "cenas", 3.0)   # o desenho aprovado é o que vai para o vídeo
    assert got["origem"] == "gerada" and got["sha256"] == options[2][0]["sha256"] and (tmp_path / "cenas" / got["arquivo"]).is_file()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_corte_da_barra_vale_tambem_no_video(tmp_path):
    source, still = tmp_path / "barras.mp4", tmp_path / "f.png"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x5080c8:s=1140x720:r=30:d=6", "-vf", "noise=alls=40:allf=t,pad=1280:720:70:0:black", "-c:v", "libx264", str(source)], check=True)
    row = {"tipo": "video", "arquivo": str(source), "duracao": 6.0, "em": 3.0, "corte": [.06, 0, .94, 1]}
    file = cenas.download(row, tmp_path / "t", 2.0)
    assert cenas.frame(str(file), 1, still, 448)
    from vbp.motor import troca
    assert troca.faixas(still) is None and file.stat().st_size > 20_000


def test_pedido_de_azul_recusa_por_do_sol_e_ceu_cinza(tmp_path):
    from PIL import Image
    from vbp.motor import troca
    sky = Image.new("RGB", (448, 252), (70, 130, 210))
    sky.paste((240, 240, 245), (0, 0, 448, 100))   # nuvem branca não atrapalha
    dusk = Image.new("RGB", (448, 252), (70, 130, 210))
    dusk.paste((250, 150, 60), (0, 0, 448, 60))
    for name, image in (("azul", sky), ("tarde", dusk), ("cinza", Image.new("RGB", (448, 252), (140, 145, 155))), ("noite", Image.new("RGB", (448, 252), (10, 20, 60)))):
        image.save(tmp_path / f"{name}.png")
    assert [troca.azul(tmp_path / f"{n}.png") for n in ("azul", "tarde", "cinza", "noite")] == [True, False, False, False]
    (tmp_path / "miniaturas").mkdir()
    dusk.save(tmp_path / "miniaturas" / "d.png")
    row = {"id": "d", "tipo": "image", "titulo": "Sea Sky", "quadro": "d.png"}
    assert troca.ordenar({"mostrar": "x", "alvos": ["blue sky"]}, "céu", [row], [], tmp_path, None) == []


def test_camera_calma_na_foto_e_nenhum_zoom_na_filmagem():
    """Notas de 30/12/2026: gato e polvo com 3,5, por zoom e deslocamento o tempo todo."""
    from vbp.motor import montagem
    steps = [1 / montagem.move(k / 89, True) for k in range(90)]
    assert steps[0] == 1 and steps[-1] == pytest.approx(1.04) and all(0 < b - a < .001 for a, b in zip(steps, steps[1:]))   # um sentido só e nenhum salto
    assert {montagem.move(k / 89, False) for k in range(90)} == {1.0}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="precisa do FFmpeg")
def test_video_montado_nao_da_tranco_no_corte(tmp_path):
    import cv2
    import numpy as np
    from vbp.motor import montagem
    files = []
    for n in range(2):
        wall = np.random.default_rng(n).integers(0, 255, (27, 48, 3), dtype=np.uint8)
        files.append(tmp_path / f"{n}.png")
        cv2.imwrite(str(files[-1]), cv2.resize(wall, (1920, 1080), interpolation=cv2.INTER_CUBIC))
    word = lambda text, at: {"palavra": text, "inicio": at, "fim": at + .3}
    done = montagem.render({"trechos": [{"fala": "um"}, {"fala": "dois"}]}, {"palavras": [[word("um", 0)], [word("dois", 1.2)]], "duracao": 1.6}, files, tmp_path / "v.mp4")
    clip, frames = cv2.VideoCapture(str(tmp_path / "v.mp4")), []
    while (got := clip.read())[0]:
        frames.append(cv2.cvtColor(got[1][:700], cv2.COLOR_BGR2GRAY).astype(np.float32))
    cut = done["cortes"][1]
    change = [float(np.abs(b - a).mean()) for a, b in zip(frames[cut:cut + 14], frames[cut + 1:cut + 15])]
    assert max(change[:3]) < 3 * float(np.median(change[8:]))   # mesmo passo do resto da cena; o tranco antigo dava 19 vezes, e a compressão oscila até 1,5


def test_puck_muda_so_a_voz_e_nao_repete_pedido_que_falhou(tmp_path):
    import base64
    asked = []

    def ask(body, key):
        asked.append((body, key))
        if len(asked) == 2:
            raise RuntimeError("cota")
        return {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": base64.b64encode(bytes(4800)).decode()}]}], "usage": {"total_tokens": 7}}
    takes, used = voz.speak_puck(script(GOOD), "segredo", tmp_path, 3, ask)
    body = asked[0][0]
    assert [t.name for t in takes] == ["tomada-1.wav"] and len(asked) == 2 and used == [{"total_tokens": 7}]
    assert takes[0].read_bytes()[:4] == b"RIFF" and "segredo" not in json.dumps(body)
    assert body["input"][0]["content"][0]["text"] == voz.text_of(script(GOOD)) and body["generation_config"]["speech_config"] == [{"voice": "Puck"}]
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        voz.speak_puck(script(GOOD), "", tmp_path, 1, ask)


def test_chave_do_gemini_so_aparece_no_passo_da_puck():
    flow = (cli.ROOT.parent / ".github/workflows/motor-mvp7.yml").read_text(encoding="utf-8")
    assert flow.count("secrets.") == 1 and "default: Thiago" in flow
    step = flow[flow.index("      - name: Narrar com a Puck\n"):]
    assert "if: env.VOZ == 'Puck'" in step[:120] and "secrets.GEMINI_API_KEY" in step[:200]
