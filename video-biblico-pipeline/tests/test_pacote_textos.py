"""MVP12, tarefa 2: textos e ideias de capa vindos do modelo local, com um modelo de mentira no lugar dele."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from vbp import ficha, packaging, pacote, publish, thumbnail

ROOT = Path(__file__).resolve().parents[1]
FALAS = ["O polvo tem três corações.", "Dois levam o sangue até onde ele respira.", "O principal para de bater quando ele nada.",
         "Por isso ele prefere rastejar pelo fundo do mar."]
FALA = " ".join(FALAS)
TITULOS = [("Por que o polvo tem três corações?", FALAS[0]), ("O coração do polvo para quando ele nada", FALAS[2]),
           ("Polvo prefere rastejar a nadar", "ele prefere rastejar"), ("Onde o polvo respira, dois corações trabalham", FALAS[1]),
           ("Nadar para um dos corações do polvo", FALAS[2])]
DESCRICAO = "O polvo tem três corações, e o principal para de bater quando ele nada. Por isso, ele prefere rastejar pelo fundo do mar."
CREDITO = "Octopus — Ana — CC BY 4.0 — https://example.org/1"


@pytest.fixture(autouse=True)
def sem_dicionario(monkeypatch):
    monkeypatch.setattr("vbp.ptbr.unknown_words", lambda _: None)      # o hunspell existe só em algumas máquinas


def dossie(sha="x"):
    real = {"origem": "acervo", "situacao": "CC_BY", "licenca": "CC BY 4.0", "titulo": "Octopus", "autor": "Ana", "pagina": "https://example.org/1"}
    made = {"origem": "gerada", "situacao": "GENERATED", "licenca": "Apache-2.0"}
    return {"video_sha256": sha, "tema": "Por que o polvo tem três corações?",
            "roteiro": {"titulo": "O segredo", "tema": "Por que o polvo tem três corações?", "trechos": [{"fala": f} for f in FALAS],
                        "fontes": [{"titulo": "Octopus", "url": "https://en.wikipedia.org/wiki/Octopus"}]},
            "cenas": [{"trecho": n, "arquivo": f"trecho-{n:02d}.jpg", **(made if n == 3 else real)} for n in range(4)]}


class Modelo:
    """Responde pelo tipo de pergunta. As respostas de escrita saem na ordem dada."""

    def __init__(self, escritas=None, promessas=None, ideias=None, vistas=None, caixa=(100, 200, 300, 400), notas=None, textos=None):
        self.escritas, self.promessas, self.ideias = list(escritas or [resposta()]), promessas or {}, list(ideias or [IDEIAS])
        self.textos = list(textos or [texto()])
        self.vistas, self.caixa, self.notas, self.perguntas = list(vistas or []), caixa, list(notas or []), []

    def __call__(self, prompt, temperature=0, images=None, limit=0):
        self.perguntas.append(prompt)
        if prompt.startswith("Você escreve"):
            return self.escritas.pop(0) if len(self.escritas) > 1 else self.escritas[0]
        if prompt.startswith("Escreva o texto"):
            return self.textos.pop(0) if len(self.textos) > 1 else self.textos[0]
        if prompt.startswith("Você é um conferente"):
            lines = [x.split(". ", 1) for x in prompt.split("FRASES:\n")[1].split("\n\n")[0].splitlines()]
            return {"frases": [{"numero": int(n), "cumpre": "sim", "portugues": "natural", "frase": FALAS[0], "porque": ""} | self.promessas.get(t, {}) for n, t in lines]}
        if prompt.startswith("Estes títulos"):
            return {"ordem": [2, 1], "motivo": "Abre uma dúvida."}
        if prompt.startswith("Descreva só"):
            return self.vistas.pop(0) if self.vistas else {"assunto": "polvo", "mostra": "um polvo", "cabeca": True, "nitida": True, "membros_estranhos": False}
        if prompt.startswith("Você cria capas"):
            return {"capas": self.ideias.pop(0) if len(self.ideias) > 1 else self.ideias[0]}
        if prompt.startswith("Ache nesta"):
            return {"box_2d": list(self.caixa) if self.caixa else None}
        return self.notas.pop(0)


def resposta(titulos=TITULOS):
    return {"titulos": [{"titulo": t, "prova": p} for t, p in titulos]}


def texto(descricao=DESCRICAO):
    return {"descricao": descricao, "palavras_chave": ["polvo", "corações do polvo", "receita de bolo", "Polvo"], "hashtags": ["#Polvo", "#fundo do mar", "#viral", "#curiosidades"]}


IDEIAS = [
    {"tipo": "foco", "texto": "Ele para ao nadar", "prova": "para de bater quando ele nada", "cena": 2, "apontar": "olho"},
    {"tipo": "acao", "texto": "Prefere rastejar", "prova": "ele prefere rastejar", "cena": 1},
    {"tipo": "explicacao", "texto": "Dois levam o sangue", "prova": "Dois levam o sangue", "jeito": "sequencia", "cenas": [1, 2, 3]},
]


# --- textos ---------------------------------------------------------------------------------------------------

def test_five_checked_titles_in_recommended_order_with_credits_from_the_dossier():
    data = packaging.escrever_textos(dossie(), Modelo())
    assert [t["titulo"] for t in data["titulos"]][:2] == [TITULOS[1][0], TITULOS[0][0]] and len(data["titulos"]) == 5
    assert data["motivo_do_primeiro"] == "Abre uma dúvida."
    assert data["creditos"] == [CREDITO] and data["imagem_gerada"] is True
    assert data["palavras_chave"] == ["polvo", "corações do polvo"]            # sem relação e repetida saem
    assert data["hashtags"] == ["#Polvo", "#fundodomar", "#curiosidades"]


@pytest.mark.parametrize("title, proof, reason", [
    ("O polvo sempre tem três corações", FALAS[0], "não diz 'sempre'"),
    ("O polvo tem nove corações batendo", FALAS[0], "número 9"),
    ("O polvo tem 8 corações no corpo", FALAS[0], "número 8"),
    ("Por que o polvo tem três corações?", "tem três cérebros", "não é um trecho"),
    ("Por que o polvo tem três corações?", "", "não é um trecho"),
    ("O coracao do polvo para ao nadar", FALAS[2], "palavra"),
    ("Tubarão gigante ataca navio pirata", FALAS[0], "de fora"),
    ("O POLVO TEM TRÊS CORAÇÕES", FALAS[0], "maiúsculas"),
    ("Polvo", FALAS[0], "letras"),
    ("O polvo tem três corações e o principal para de bater quando ele nada", FALAS[2], "letras"),
    ("Os três corações que o polvo tem", FALAS[0], "parecido demais"),
])
def test_title_without_support_is_blocked(title, proof, reason, monkeypatch):
    monkeypatch.setattr("vbp.ptbr.unknown_words", lambda text: ["coracao"] if "coracao" in text else [])
    problems = packaging.conferir_titulo(title, proof, FALA, ["Por que o polvo tem três corações?"] if "parecido" in reason else [])
    assert any(reason in p for p in problems), problems


def test_only_one_secret_and_no_three_equal_beginnings():
    assert any("segredo" in p for p in packaging.conferir_titulo("O segredo do polvo que rasteja", "ele prefere rastejar", FALA, ["O segredo dos três corações"]))
    twice = ["Por que o polvo rasteja?", "Por que o sangue vai até onde ele respira?"]
    assert any("mesmo começo" in p for p in packaging.conferir_titulo("Por que o coração principal para?", FALAS[2], FALA, twice))


@pytest.mark.parametrize("verdict, reason", [
    ({"cumpre": "exagera", "porque": "generaliza"}, "exagera (generaliza)"),
    ({"cumpre": None}, "sem resposta"),
    ({"portugues": "estranho"}, "português estranho"),
    ({"frase": "trecho inventado"}, "não achou o trecho"),
])
def test_second_question_blocks_and_the_model_rewrites(verdict, reason):
    bad = TITULOS[4][0]
    extra = ("Por que o polvo prefere o fundo do mar?", "ele prefere rastejar pelo fundo do mar")
    model = Modelo([resposta(), resposta([extra])], {bad: verdict})
    data = packaging.escrever_textos(dossie(), model)
    assert bad not in [t["titulo"] for t in data["titulos"]] and extra[0] in [t["titulo"] for t in data["titulos"]]
    assert any(reason in r["motivo"] and r["quem"] == "segunda pergunta" for r in data["recusados"])
    again = [p for p in model.perguntas if p.startswith("Você escreve")][1]
    assert bad in again and TITULOS[0][0] in again      # o motivo e os aprovados voltam para o modelo


def test_gives_up_after_three_rounds_with_the_reason():
    model = Modelo([resposta(TITULOS[:2])])
    with pytest.raises(ValueError, match="passaram só 2 títulos"):
        packaging.escrever_textos(dossie(), model)
    assert sum(p.startswith("Você escreve") for p in model.perguntas) == packaging.RODADAS


def test_description_is_checked_sentence_by_sentence_without_redoing_titles():
    false = "Isso faz dele o animal mais forte do mar."
    model = Modelo(textos=[texto(DESCRICAO + " " + false), texto()], promessas={false: {"cumpre": "nao", "porque": "inventa"}})
    data = packaging.escrever_textos(dossie(), model)
    assert data["descricao"] == DESCRICAO and any(false in r["motivo"] for r in data["recusados"])
    assert sum(p.startswith("Você escreve") for p in model.perguntas) == 1
    with pytest.raises(ValueError, match="nenhuma descrição"):
        packaging.escrever_textos(dossie(), Modelo(textos=[texto("Curta.")]))


@pytest.mark.parametrize("text", [DESCRICAO + " #polvo", DESCRICAO + " Inscreva-se!", "Curta.", DESCRICAO + " São 9 cérebros."])
def test_bad_description_is_blocked(text):
    assert packaging.conferir_descricao(text, FALA)


# --- capas ----------------------------------------------------------------------------------------------------

@pytest.fixture
def pasta(tmp_path):
    folder = tmp_path / "video"
    folder.mkdir()
    # quatro cenas de 1 s, com um respiro sem legenda no fim de cada uma
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=5", str(folder / "video.mp4")], check=True)
    cues = [f"{n + 1}\n00:00:0{n},250 --> 00:00:0{n},900\n{f}\n" for n, f in enumerate(FALAS)]
    (folder / "legendas.srt").write_text("\n".join(cues), encoding="utf-8")
    (folder / "dossie.json").write_text(json.dumps(dossie(publish.sha256_file(folder / "video.mp4"))), encoding="utf-8")
    return folder


def recorte(image):
    cut = Image.new("RGBA", (400, 240))
    ImageDraw.Draw(cut).ellipse((0, 0, 399, 239), fill=(220, 140, 60, 255))
    return cut


def test_each_scene_gets_its_own_clean_frame(pasta):
    free = pacote.Pasta(pasta).livres
    assert list(free) == [0, 1, 2, 3]
    starts = [0, 1.13, 2.13, 3.13, 5]
    assert all(starts[n] <= t < starts[n + 1] for n, t in free.items())


def test_captions_that_do_not_match_the_script_give_no_frame():
    srt = "1\n00:00:00,250 --> 00:00:01,000\nO gato cai\n"
    assert pacote.quadros_por_cena(["O gato cai e gira"], srt, [0.1, 1.2], 2) == {}
    assert pacote.quadros_por_cena(["O gato cai", "e gira"], srt, [0.1, 1.2], 2) == {}


def test_scenes_refused_by_founder_or_with_body_defect_never_reach_the_model(pasta):
    fine = {"assunto": "polvo", "mostra": "x", "cabeca": True, "nitida": True, "membros_estranhos": False}
    model = Modelo(vistas=[fine, {**fine, "cabeca": False}, {**fine, "membros_estranhos": True}])
    rows = pacote.olhar_cenas(pacote.Pasta(pasta), {1}, model)
    assert [r["recusada"] for r in rows] == ["proibida pelo Founder", None, "a IA viu: sem cabeça", "a IA viu: corpo estranho"]


def test_suggested_covers_are_built_judged_and_never_approved(pasta, tmp_path):
    out = tmp_path / "saida"
    folder = pacote.Pasta(pasta)
    ideas = pacote.sugerir_capas(folder, "O polvo e o sangue", set(), Modelo())["capas"]
    assert [i["tipo"] for i in ideas] == list(pacote.TIPOS) and ideas[1]["alvo"] == [.3, .2]
    data = pacote.capas(pasta, ideas, out, recorte)
    assert data["capas"][2]["cenas"] == [1, 2, 3] and len(data["capas"][2]["originais"]) == 3
    assert all((out / name).is_file() for row in data["capas"] for name in row["originais"])
    note = dict.fromkeys(pacote.JULGADOS, 5) | {"defeito": "", "motivo": "m"}
    data = pacote.julgar(out, "O polvo e o sangue", FALA, "modelo", Modelo(notas=[note, note | {"curiosidade": 10, "defeito": "sem um braço"}, note | {"curiosidade": 99}]))
    assert any("sem um braço" in a for a in data["capas"][1]["avisos"])
    assert data["capas"][2]["pontos"]["falta_julgar"] == ["curiosidade"]      # nota fora da escala não vale
    assert data["capa_recomendada"] is None and data["capa_escolhida"] is None


@pytest.mark.parametrize("change, reason", [
    ({"cena": 9}, "fora da lista"), ({"cena": "2"}, "fora da lista"), ({"texto": "Polvo e sangue"}, "repete o título"),
    ({"texto": "Ele sempre para"}, "não diz 'sempre'"), ({"cena": 1}, "mesma cena"), ({"prova": "inventada"}, "não é um trecho"),
])
def test_bad_suggestion_goes_back_and_then_gives_up(pasta, change, reason):
    bad = [{**IDEIAS[0], **change}, *IDEIAS[1:]]
    folder, title = pacote.Pasta(pasta), "O polvo e o sangue"
    model = Modelo(ideias=[bad, IDEIAS])
    assert len(pacote.sugerir_capas(folder, title, set(), model)["capas"]) == 3
    assert reason in [p for p in model.perguntas if p.startswith("Você cria")][1]
    with pytest.raises(ValueError, match="não chegou a três capas"):
        pacote.sugerir_capas(folder, title, set(), Modelo(ideias=[bad]))


@pytest.mark.parametrize("box", [None, (0, 0, 1000, 1000), (300, 300, 100, 100), (0, 0, 2000, 10)])
def test_doubtful_target_removes_the_arrow(box):
    image = Image.new("RGB", (640, 360))
    assert pacote._achar(image, "olho", Modelo(caixa=box)) is None
    assert thumbnail.cover_focus(image, None, "Olha", thumbnail.HORIZONTAL)[0].size == thumbnail.HORIZONTAL


# --- pacote.json e o ensaio do MVP13 ----------------------------------------------------------------------------

def montar(pasta, capas):
    texts = packaging.escrever_textos(json.loads((pasta / "dossie.json").read_text(encoding="utf-8")), Modelo())
    return texts, pacote.montar(pasta, pasta, texts, capas, "motivo da falha")


def test_rehearsal_accepts_the_package_and_only_founder_decisions_are_missing(pasta, monkeypatch):
    monkeypatch.setattr(ficha, "medir", lambda _: {"duracao_s": 5, "formato": "horizontal"})
    record = ficha.criar(pasta / "video.mp4", projeto="MVP7", metodo="motor", idioma="pt-BR", estilo_visual="fotos", voz="Thiago")
    ideas = pacote.sugerir_capas(pacote.Pasta(pasta), "O polvo e o sangue", set(), Modelo())["capas"]
    _, pack = montar(pasta, pacote.capas(pasta, ideas, pasta, recorte))
    assert set(pack) == set(json.loads((ROOT / "tests/fixtures/publicar/pacote.json").read_text(encoding="utf-8")))      # nenhum campo novo
    plan = publish.ensaiar(pasta)
    text = " | ".join(plan["faltas"])
    assert "título não escolhido" in text and "defeito de corpo" in text and "ainda não foi aprovado" in text
    assert not [f for f in plan["faltas"] if any(w in f for w in ("outro", "letras", "licença", "aviso de IA", "idioma", "descrição"))]
    assert plan["metadata"]["snippet"]["description"].count(CREDITO) == 1

    for name, value in {"canal": "teste", "tipo_de_gancho": "pergunta", "nota_do_founder": "4"}.items():
        ficha.anotar(record, name, value)
    ficha.salvar(pasta / ficha.NOME, record)
    pack |= {"titulo_escolhido": 1, "capa_escolhida": 2, "infantil": False, "pendencias": [],
             "horario_sugerido": "2099-01-06T19:00:00-03:00", "aprovado_em": "2098-12-31T12:00:00-03:00"}
    (pasta / "pacote.json").write_text(json.dumps(pack), encoding="utf-8")
    plan = publish.ensaiar(pasta)
    assert plan["situacao"] == "PRONTO", plan["faltas"]


def test_without_covers_the_texts_still_go_out_with_the_pending_item(pasta):
    _, pack = montar(pasta, None)
    assert pack["capas"] == [] and pack["pendencias"] == ["capa sem o Claude: motivo da falha"] and len(pack["titulos"]) == 5


def test_page_shows_the_original_image_and_escapes_text(pasta):
    sys.path.insert(0, str(ROOT / "scripts"))
    import pacote as cli

    ideas = pacote.sugerir_capas(pacote.Pasta(pasta), "O polvo e o sangue", set(), Modelo())["capas"]
    covers = pacote.capas(pasta, ideas, pasta, recorte)
    texts, pack = montar(pasta, covers)
    texts["motivo_do_primeiro"] = "<b>x</b>"
    page = cli.pagina(pasta, pack, texts, covers)
    assert page.count("<img") == 3 + 5 and "<b>x" not in page and CREDITO in page and "Recomendado" in page
