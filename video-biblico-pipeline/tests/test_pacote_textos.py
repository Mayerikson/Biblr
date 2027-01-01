"""MVP12, tarefa 2: textos e ideias de capa vindos do modelo local, com um modelo de mentira no lugar dele."""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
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
        if prompt.startswith("Você escreve a frase da capa"):
            return {"capas": self.ideias.pop(0) if len(self.ideias) > 1 else self.ideias[0]}
        if prompt.startswith("Você escreve títulos"):
            return self.escritas.pop(0) if len(self.escritas) > 1 else self.escritas[0]
        if prompt.startswith("Um vídeo curto do YouTube diz"):
            return self.textos.pop(0) if len(self.textos) > 1 else self.textos[0]
        if prompt.startswith("Você é um conferente"):
            lines = [x.split(". ", 1) for x in prompt.split("FRASES:\n")[1].split("\n\n")[0].splitlines()]
            return {"frases": [{"numero": int(n), "cumpre": "sim", "portugues": "natural", "frase": FALAS[0], "porque": ""} | self.promessas.get(t, {}) for n, t in lines]}
        if prompt.startswith("Estes títulos"):
            return {"ordem": [2, 1], "motivo": "Abre uma dúvida."}
        if prompt.startswith("Descreva só"):
            return self.vistas.pop(0) if self.vistas else {"assunto": "polvo", "mostra": "um polvo", "cabeca": True, "nitida": True, "membros_estranhos": False}
        if prompt.startswith("Ache nesta"):
            return {"box_2d": list(self.caixa) if self.caixa else None}
        return self.notas.pop(0)


def resposta(titulos=TITULOS):
    return {"titulos": [{"titulo": t, "prova": p} for t, p in titulos]}


def texto(descricao=DESCRICAO):
    return {"descricao": descricao, "palavras_chave": ["polvo", "corações do polvo", "receita de bolo", "Polvo"], "hashtags": ["#Polvo", "#fundo do mar", "#viral", "#curiosidades"]}


IDEIAS = [
    {"capa": 1, "cena": 2, "prova": "ele prefere rastejar", "frases": ["Fundo do mar", "Rastejar?"], "apontar": ""},
    {"capa": 2, "cena": 1, "prova": "O polvo tem três corações", "frases": ["Ele tem três"], "apontar": "três corações"},
    {"capa": 3, "cena": 3, "prova": "para de bater quando ele nada", "frases": ["Para quando nada"], "apontar": "olho"},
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
    extra = ("O fundo do mar é onde o polvo rasteja", "ele prefere rastejar pelo fundo do mar")
    model = Modelo([resposta(), resposta([extra])], {bad: verdict})
    data = packaging.escrever_textos(dossie(), model)
    assert bad not in [t["titulo"] for t in data["titulos"]] and extra[0] in [t["titulo"] for t in data["titulos"]]
    assert any(reason in r["motivo"] and r["quem"] == "segunda pergunta" for r in data["recusados"])
    again = [p for p in model.perguntas if p.startswith("Você escreve títulos")][1]
    assert bad in again and TITULOS[0][0] in again      # o motivo e os aprovados voltam para o modelo


def test_gives_up_after_three_rounds_with_the_reason():
    model = Modelo([resposta(TITULOS[:2])])
    with pytest.raises(ValueError, match="passaram só 2 títulos"):
        packaging.escrever_textos(dossie(), model)
    assert sum(p.startswith("Você escreve títulos") for p in model.perguntas) == packaging.RODADAS


def test_compound_numbers_and_missing_subject():
    spoken = "O gato cai a noventa e sete quilômetros por hora."
    assert not any("número" in p for p in packaging.conferir_titulo("O gato cai a 97 por hora", spoken, spoken, [], "gato"))
    assert any("assunto" in p for p in packaging.conferir_titulo("Cai a noventa e sete por hora", spoken, spoken, [], "Como o gato cai"))


def test_description_is_the_narration_and_never_the_model():
    data = packaging.escrever_textos(dossie(), Modelo(textos=[texto("O polvo voa.")]))
    assert data["descricao"] == FALA
    assert len(packaging._da_narracao(FALA * 9)) <= 400


def test_why_question_needs_the_cause_in_the_proof():
    spoken = "O polvo tem três corações. O sangue do polvo tem cor azulada. O polvo rasteja para poupar energia."
    check = lambda title, proof: [p for p in packaging.conferir_titulo(title, proof, spoken, [], "Por que o polvo tem três corações?") if "porquê" in p]  # noqa: E731
    assert check("Por que o sangue do polvo é azul?", "O sangue do polvo tem cor azulada")
    assert not check("Por que o polvo rasteja no mar?", "O polvo rasteja para poupar energia")
    assert not check("Por que o polvo tem três corações?", "O polvo tem três corações")


def test_so_que_does_not_allow_so():
    assert packaging.exageros("Só rasteja", "Só que ele prefere rastejar.") and packaging.exageros("Vê tudo", "Ele usa a visão.")
    assert not packaging.exageros("Só rasteja", "Ele só rasteja.")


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
    cut = Image.new("RGBA", image.size)
    ImageDraw.Draw(cut).ellipse((image.width * .15, image.height * .1, image.width * .85, image.height * .9), fill=(220, 140, 60, 255))
    return cut


def sugerir(pasta, out, model, sem_cenas=frozenset(), titulo="O polvo e o sangue"):
    folder = pacote.Pasta(pasta)
    rows = pacote.recortar_cenas(folder, out, set(sem_cenas), recorte)
    return pacote.sugerir_capas(folder, titulo, rows, pacote.recortes_prontos(out), model)


def test_each_scene_gets_its_own_clean_frame(pasta):
    free = pacote.Pasta(pasta).livres
    assert list(free) == [0, 1, 2, 3]
    starts = [0, 1.13, 2.13, 3.13, 5]
    assert all(starts[n] <= t < starts[n + 1] for n, t in free.items())


def test_captions_that_do_not_match_the_script_give_no_frame():
    srt = "1\n00:00:00,250 --> 00:00:01,000\nO gato cai\n"
    assert pacote.quadros_por_cena(["O gato cai e gira"], srt, [0.1, 1.2], 2) == {}
    assert pacote.quadros_por_cena(["O gato cai", "e gira"], srt, [0.1, 1.2], 2) == {}


def test_scenes_refused_by_founder_or_with_body_defect_never_reach_the_covers(pasta, tmp_path):
    fine = {"assunto": "polvo", "mostra": "x", "cabeca": True, "nitida": True, "membros_estranhos": False}
    model = Modelo(vistas=[{**fine, "cabeca": False}, {**fine, "membros_estranhos": True}, {**fine, "assunto": "guepardo"}])
    folder = pacote.Pasta(pasta)
    rows = pacote.recortar_cenas(folder, tmp_path / "s", {1}, recorte)
    assert not (tmp_path / "s/recortes/0.png").exists()
    pacote.olhar_cenas(folder, rows, model)
    assert [r["recusada"] for r in rows] == ["proibida pelo Founder", "a IA viu: sem cabeça", "a IA viu: corpo estranho", "a IA viu: outro assunto"]
    assert sum(p.startswith("Descreva só") for p in model.perguntas) == 3
    with pytest.raises(ValueError, match="faltam cenas"):
        pacote.sugerir_capas(folder, "x", rows, {}, Modelo(vistas=[{**fine, "cabeca": False}] * 3))


@pytest.mark.parametrize("box, serves", [((96, 36, 544, 324), ["acao", "foco"]), ((0, 0, 639, 359), ["foco"]), ((260, 140, 380, 220), []),
                                         ((180, 80, 460, 270), ["acao"])])
def test_only_whole_and_big_subjects_become_covers(pasta, tmp_path, box, serves):
    def cut(image):
        out = Image.new("RGBA", image.size)
        ImageDraw.Draw(out).rectangle(box, fill=(200, 100, 50, 255))
        return out
    rows = pacote.recortar_cenas(pacote.Pasta(pasta), tmp_path / "s", set(), cut)
    assert all(r["serve"] == serves and bool(r["recusada"]) == (not serves) for r in rows)


def test_suggested_covers_are_built_judged_and_never_approved(pasta, tmp_path):
    out = tmp_path / "saida"
    ideas = sugerir(pasta, out, Modelo())["capas"]
    assert [i["tipo"] for i in ideas] == list(pacote.SEM_GIRO)
    assert ideas[1]["alvo"] == [.3, .2] and ideas[2]["alvo"] is None      # olho não está na frase nem na prova
    data = pacote.capas(pasta, ideas, out, recorte, prontos=pacote.recortes_prontos(out))
    assert [row["cena"] for row in data["capas"]] == [2, 1, 3] and all((out / row["original"]).is_file() for row in data["capas"])
    note = dict.fromkeys(pacote.JULGADOS, 5) | {"defeito": "", "motivo": "m"}
    data = pacote.julgar(out, "O polvo e o sangue", FALA, "modelo", Modelo(notas=[note, note | {"curiosidade": 10, "defeito": "sem um braço"}, note | {"curiosidade": 99}]), olhar=lambda *_: {"kind": "none"})
    assert any("sem um braço" in a for a in data["capas"][1]["avisos"])
    assert data["capas"][2]["pontos"]["falta_julgar"] == ["curiosidade"]      # nota fora da escala não vale
    assert data["capa_recomendada"] is None and data["capa_escolhida"] is None


def test_turning_story_gets_the_explanation_cover(pasta, tmp_path, monkeypatch):
    monkeypatch.setattr(pacote, "GIRO", {"nada"})
    assert [i["tipo"] for i in sugerir(pasta, tmp_path / "s", Modelo())["capas"]] == list(pacote.TIPOS)


@pytest.mark.parametrize("number, change, reason", [
    (1, {"cena": 9}, "não serve"), (1, {"cena": "2"}, "não serve"), (1, {"frases": ["Polvo e sangue"]}, "repete o título"),
    (1, {"frases": ["Ele sempre para"]}, "não diz 'sempre'"), (3, {"cena": 1}, "repete a cena"), (1, {"prova": "inventada"}, "não é um trecho"),
    (1, {"frases": ["Rastejar"]}, "de 2 a"), (1, {"frases": ["Rastejando devagar"]}, "letra fica pequena"),
])
def test_bad_suggestion_goes_back_and_then_gives_up(pasta, tmp_path, number, change, reason):
    bad = [{**i, **change} if i["capa"] == number else i for i in IDEIAS]
    model = Modelo(ideias=[bad, IDEIAS])
    assert len(sugerir(pasta, tmp_path / "s", model)["capas"]) == 3
    assert reason in [p for p in model.perguntas if p.startswith("Você escreve a frase")][1]
    with pytest.raises(ValueError, match="passaram 2 de 3 capas"):
        sugerir(pasta, tmp_path / "s", Modelo(ideias=[bad]))


def test_phrase_that_overpromises_is_refused(pasta, tmp_path):
    with pytest.raises(ValueError, match="exagera"):
        sugerir(pasta, tmp_path / "s", Modelo(promessas={"Ele tem três": {"cumpre": "exagera", "porque": "troca"}}))


@pytest.mark.parametrize("box", [None, (0, 0, 1000, 1000), (300, 300, 100, 100), (0, 0, 2000, 10)])
def test_doubtful_target_removes_the_arrow(box):
    image = Image.new("RGB", (640, 360))
    assert pacote._achar(image, "olho", Modelo(caixa=box)) is None
    assert thumbnail.cover_focus(image, None, "Olha", thumbnail.HORIZONTAL)[0].size == thumbnail.HORIZONTAL


# --- pacote.json e o ensaio do MVP13 ----------------------------------------------------------------------------

def montar(pasta, capas):
    texts = packaging.escrever_textos(json.loads((pasta / "dossie.json").read_text(encoding="utf-8")), Modelo())
    return texts, pacote.montar(pasta, pasta, texts, capas, "motivo da falha", pacote.horarios_da_pasta(pasta))


def test_rehearsal_accepts_the_package_and_only_founder_decisions_are_missing(pasta, monkeypatch):
    monkeypatch.setattr(ficha, "medir", lambda _: {"duracao_s": 5, "formato": "horizontal"})
    record = ficha.criar(pasta / "video.mp4", projeto="MVP7", metodo="motor", idioma="pt-BR", estilo_visual="fotos", voz="Thiago")
    ideas = sugerir(pasta, pasta, Modelo())["capas"]
    _, pack = montar(pasta, pacote.capas(pasta, ideas, pasta, recorte))
    assert set(pack) == set(json.loads((ROOT / "tests/fixtures/publicar/pacote.json").read_text(encoding="utf-8")))      # nenhum campo novo
    plan = publish.ensaiar(pasta)
    text = " | ".join(plan["faltas"])
    assert "título não escolhido" not in text and "capa não escolhida" in text and "defeito de corpo" in text and "ainda não foi aprovado" in text
    assert set(pack["pendencias"]) == {pacote.CONFERIR_CAPA, pacote.ACEITAR_HORARIO, pacote.CONFIRMAR_AVISO}
    assert not [f for f in plan["faltas"] if not f.startswith("pendência do pacote") and any(w in f for w in ("outro", "letras", "licença", "aviso de IA", "idioma", "descrição"))]
    assert plan["metadata"]["snippet"]["description"].count(CREDITO) == 1

    for name, value in {"canal": "teste", "tipo_de_gancho": "pergunta", "nota_do_founder": "4"}.items():
        ficha.anotar(record, name, value)
    ficha.salvar(pasta / ficha.NOME, record)
    # o horário sugerido vai como saiu: o MVP13 precisa aceitar
    pack |= {"titulo_escolhido": 1, "capa_escolhida": 2, "infantil": False, "pendencias": [], "aprovado_em": "2098-12-31T12:00:00-03:00"}
    (pasta / "pacote.json").write_text(json.dumps(pack), encoding="utf-8")
    plan = publish.ensaiar(pasta)
    assert plan["situacao"] == "PRONTO", plan["faltas"]


def test_without_covers_the_texts_still_go_out_with_the_pending_item(pasta):
    _, pack = montar(pasta, None)
    assert pack["capas"] == [] and pack["pendencias"] == ["capa sem o Claude: motivo da falha", pacote.ACEITAR_HORARIO, pacote.CONFIRMAR_AVISO] and len(pack["titulos"]) == 5


def test_cover_with_false_phrase_is_shown_but_stays_out_of_the_package(pasta):
    ideas = sugerir(pasta, pasta, Modelo())["capas"]
    ideas[1]["texto"] = "Vê tudo"
    data = pacote.capas(pasta, ideas, pasta, recorte)
    _, pack = montar(pasta, data)
    assert data["capas"][1]["vetada"] and pack["capas"] == ["capa-1.jpg", "capa-3.jpg"]


def test_page_shows_the_original_image_and_escapes_text(pasta):
    sys.path.insert(0, str(ROOT / "scripts"))
    import pacote as cli

    ideas = sugerir(pasta, pasta, Modelo())["capas"]
    covers = pacote.capas(pasta, ideas, pasta, recorte)
    texts, pack = montar(pasta, covers)
    texts["motivo_do_primeiro"] = "<b>x</b>"
    page = cli.pagina(pasta, pack, texts, covers)
    assert page.count("<img") == 3 and "Nenhuma capa escolhida" in page and "<b>x" not in page and CREDITO in page      # sem pontos, a régua não escolhe
    covers |= {"capa_recomendada": 1}
    covers["capas"][0]["pontos"]["total"] = 80
    page = cli.pagina(pasta, pack | {"capa_escolhida": "capa-1.jpg"}, texts, covers)
    assert page.count("<img") == 3 + 1 and "escolhida pela régua" in page and "80 de 100" in page and "veto a capa" in page


# --- horário ----------------------------------------------------------------------------------------------------

QUINTA = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)      # 9h em Brasília


@pytest.mark.parametrize("language, kind, now, expected", [
    ("pt-BR", "longo", QUINTA, ["2027-01-01T15:00:00-03:00", "2027-01-03T10:00:00-03:00"]),
    ("pt_br", "short", QUINTA, ["2027-01-01T12:00:00-03:00", "2027-01-01T18:00:00-03:00"]),
    ("en-US", "longo", QUINTA, ["2027-01-01T15:00:00-05:00", "2027-01-03T10:00:00-05:00"]),
    ("en-US", "longo", datetime(2027, 7, 1, 12, tzinfo=timezone.utc), ["2027-07-02T15:00:00-04:00", "2027-07-04T10:00:00-04:00"]),      # verão lá
    ("en-US", "longo", datetime(2027, 3, 12, 21, tzinfo=timezone.utc), ["2027-03-14T10:00:00-04:00", "2027-03-15T15:00:00-04:00"]),      # muda no dia 14
    ("zh-TW", "longo", datetime(2027, 1, 1, 20, tzinfo=timezone.utc), ["2027-01-03T10:00:00+08:00", "2027-01-04T15:00:00+08:00"]),      # lá já é sábado
    ("pt-BR", "longo", datetime(2026, 12, 31, 18, tzinfo=timezone.utc), ["2027-01-01T15:00:00-03:00", "2027-01-03T10:00:00-03:00"]),      # 24 h exatas
    ("pt-BR", "longo", datetime(2026, 12, 31, 18, 1, tzinfo=timezone.utc), ["2027-01-03T10:00:00-03:00", "2027-01-04T15:00:00-03:00"]),
])
def test_times_come_from_the_table_in_the_audience_zone(language, kind, now, expected):
    assert pacote.sugerir_horarios(language, kind, now)["opcoes"] == expected


@pytest.mark.parametrize("seconds, expected", [
    (60, ["2027-01-02T11:00:00-03:00", "2027-01-05T10:00:00-03:00"]), (180, ["2027-01-02T11:00:00-03:00", "2027-01-05T10:00:00-03:00"]),
    (355, ["2027-01-05T12:00:00-03:00", "2027-01-05T13:00:00-03:00"]), (600, ["2027-01-05T12:00:00-03:00", "2027-01-07T10:00:00-03:00"]),
    (1800, ["2027-01-05T12:00:00-03:00", "2027-01-08T10:00:00-03:00"])])
def test_channel_with_a_study_uses_the_length_of_the_video(seconds, expected):
    now = QUINTA + timedelta(hours=8)
    found = pacote.sugerir_horarios("pt-BR", "longo", now, "turma do polvo", seconds)
    assert found["opcoes"] == expected and found["estudo_em"]
    other = pacote.sugerir_horarios("pt-BR", "longo", now, "Outro canal", seconds)
    assert other["estudo_em"] is None and other["opcoes"] == pacote.sugerir_horarios("pt-BR", "longo", now)["opcoes"]


def test_study_reaches_the_package_by_the_record(pasta):
    (pasta / "ficha.json").write_text('{"idioma": "pt-BR", "canal": "Turma do Polvo"}', encoding="utf-8")
    assert pacote.horarios_da_pasta(pasta)["estudo_em"]


def test_no_suggestion_is_ever_less_than_a_day_away():
    for language in pacote.FUSOS:
        for kind in pacote.HORARIOS:
            for hour in range(0, 24 * 365, 7):
                now = QUINTA + timedelta(hours=hour)
                for value in pacote.sugerir_horarios(language, kind, now)["opcoes"]:
                    assert timedelta(hours=24) <= datetime.fromisoformat(value) - now <= timedelta(days=9), (language, kind, now, value)


@pytest.mark.parametrize("language, kind", [("en", "longo"), ("fr-FR", "longo"), ("pt-BR", None)])
def test_unknown_audience_or_format_is_not_guessed(language, kind):
    assert pacote.sugerir_horarios(language, kind) is None


def test_language_without_country_leaves_the_time_empty_and_pending(pasta):
    (pasta / "ficha.json").write_text('{"idioma": "en"}', encoding="utf-8")
    _, pack = montar(pasta, None)
    assert pack["horario_sugerido"] is None and any("não diz o país" in p for p in pack["pendencias"])


def test_page_shows_both_zones_and_says_it_is_a_hypothesis():
    sys.path.insert(0, str(ROOT / "scripts"))
    import pacote as cli

    text = cli.quadro_de_horario(pacote.sugerir_horarios("en-US", "longo", QUINTA))
    assert "sexta, 01/01/2027 às 15:00" in text and "Em Brasília: sexta, 01/01/2027 às 17:00" in text and "(-05:00)" in text
    assert "Hipótese" in text and "Quem decide é você" in text and "discordam entre si" in text
    assert text.count("Confira se é feriado") == 2 and "Shorts" not in text
    assert "só do SocialPilot" in cli.quadro_de_horario(pacote.sugerir_horarios("pt-BR", "short", QUINTA))
    assert "Sem sugestão" in cli.quadro_de_horario(None)
