import importlib.util
import json
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tema_da_semana", ROOT / "scripts" / "tema_da_semana.py")
tema = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tema)
KEY, NOW = "chave-de-teste-nao-real", datetime(2027, 1, 4, 12, tzinfo=timezone.utc)
VAZIO = {"schema": "biblr.radar2.memoria.v1", "semanas": {}, "feitos": [], "vetados": []}


def ideia(n, entrada="ideia"):
    return {"pergunta": f"Ideia {n}?", "artigo": f"Artigo {n} (planeta)", "en": f"Thing {n}", "area": f"a{n}", "clique": "x", "entrada": entrada, "ideia": {"titulo": f"Why {n}?"} if entrada == "ideia" else None}


def radar(**extra):
    return {"schema": "biblr.radar2.v2", "data": "2027-01-04", "temas": [ideia(0, "modelo"), *map(ideia, range(1, 5))], **extra}


def alta(*temas, quando="2027-01-04T11:00+00:00", estado="respondeu"):
    return {"schema": "biblr.radar-quente.v1", "funcao": "sugerir", "coletado_em": quando, "examinados": 60, "fontes": {"Google Trends": {"estado": estado}},
            "temas": [{"tema": t, "resposta": "faça", "motivo": "m", "prazo": "hoje", "prova": [{"texto": "p", "link": "https://x"}]} for t in temas]}


def fake(inscritos=900, falha=None):
    def get(url, key):
        assert key == KEY and KEY not in url
        q, kind = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}, urlsplit(url).path.rsplit("/", 1)[1]
        if kind == "search":
            if falha:
                raise tema.yt.Stop(falha)
            return json.dumps({"items": [{"id": {"videoId": v}} for v in ("grande1", "pequeno", "semnums", "poucos1")]}).encode()
        if kind == "videos":
            views = {"grande1": "9000000", "pequeno": "705000", "poucos1": "99999"}
            return json.dumps({"items": [{"id": i, "snippet": {"title": "A | <b> eclipse solar", "channelId": "G" if i == "grande1" else "P", "channelTitle": "C", "publishedAt": "2026-01-01T00:00:00Z"},
                                          "statistics": {"viewCount": views[i]} if i in views else {}} for i in q["id"].split(",")]}).encode()
        return json.dumps({"items": [{"id": "G", "snippet": {}, "statistics": {"subscriberCount": "4000000"}}, {"id": "P", "snippet": {}, "statistics": {"subscriberCount": str(inscritos)}}]}).encode()
    return get


def rodar(quente=None, past=VAZIO, now=NOW, get=None, canal="turma-do-polvo", **extra):
    return tema.run(canal, quente, radar(**extra), past, now, tema.yt.Api(KEY, 40, 80, get) if get else None, 0)


@pytest.fixture
def sem_fila(monkeypatch):
    monkeypatch.setattr(tema, "queue", lambda canal, past: [])


def test_fila_do_calendario_vem_antes_das_ideias_soltas_e_obedece_ao_veto():
    fila = [q["tema"] for q in tema.queue("turma-do-polvo", VAZIO)]
    data = rodar(now=datetime(2027, 4, 20, 12, tzinfo=timezone.utc), data="2027-04-19")
    assert [r["tema"] for r in data["escolha"]] == fila and len(fila) == 3 and "calendário" in tema.page(data).lower()
    assert fila[0] not in [q["tema"] for q in tema.queue("turma-do-polvo", {**VAZIO, "vetados": fila[:1]})] and tema.queue("outro", VAZIO) == []
    assert len([t for t in data["temas"] if t["origem"] != "época"]) <= 10


def test_em_alta_vem_antes_da_epoca_e_a_reserva_e_ideia(sem_fila):
    got = [(r["papel"], r["origem"], r["tema"]) for r in rodar(alta("Baleia na praia"))["escolha"]]
    assert got == [("FAZER", "em alta", "Baleia na praia"), ("TESTAR", "época", "Por que o Sol some no meio do dia?"), ("RESERVA", "ideia", "Ideia 1?")]


def test_sem_nada_quente_entram_as_ideias_recomendadas(sem_fila):
    data = rodar(alta(), now=datetime(2027, 4, 20, 12, tzinfo=timezone.utc), data="2027-04-19")
    assert [r["tema"] for r in data["escolha"]] == ["Ideia 1?", "Ideia 2?", "Ideia 3?"]      # a de modelo nunca é recomendada


def test_um_so_quente_deixa_duas_ideias():
    data = rodar(alta("Baleia"), now=datetime(2027, 4, 20, 12, tzinfo=timezone.utc), data="2027-04-19")
    assert [r["papel"] for r in data["escolha"]] == ["FAZER", "TESTAR"] + ["RESERVA"] and data["avisos"][0].startswith("modo quente: a página é de outro dia")


def test_quente_de_ontem_nao_vale_e_fonte_caida_aparece():
    assert tema.trending(alta("x", quando="2027-01-03T11:00+00:00"), date(2027, 1, 4))[0] == []
    assert "fora do ar" in rodar(alta(estado="caiu"))["avisos"][0]
    assert "não rodou" in rodar(None)["avisos"][0]


def test_epoca_abre_no_aviso_e_fecha_sem_tempo_de_fazer():
    cfg = {"preparo_dias": 5}
    row = {"nome": "N", "tema": "T", "avisar": date(2027, 1, 10), "limite": date(2027, 1, 20), "pt": "b"}
    opened = lambda day, **x: bool(tema.seasons(cfg, [{**row, **x}], date(2027, 1, day)))
    assert [opened(9), opened(10), opened(15), opened(16)] == [False, True, True, False] and not opened(12, feito=True)


def test_feito_e_vetado_saem(sem_fila):
    data = rodar(past={**VAZIO, "feitos": ["Ideia 1?"], "vetados": ["Ideia 2?"]})
    assert data["escolha"][-1]["tema"] == "Ideia 3?" and not {"Ideia 1?", "Ideia 2?"} & {t["tema"] for t in data["temas"]}


def test_prova_so_mostra_canal_pequeno_muito_visto_sem_mudar_a_ordem():
    sem, com = rodar(alta("Baleia")), rodar(alta("Baleia"), get=fake())
    assert [r["tema"] for r in sem["escolha"]] == [r["tema"] for r in com["escolha"]]
    assert set(com["prova"]["videos"]) == {"pequeno"} and com["prova"]["videos"]["pequeno"]["inscritos"] == 900
    text = tema.page(com)
    assert "705.000" in text and "<b>" not in text and "não mudou a ordem" in text and "Apagar até 2027-01-29" in text
    assert "nenhum vídeo passou no corte" in tema.page(rodar(get=fake(inscritos=100001)))


def test_titulo_de_outro_assunto_sai():
    assert tema.about("eclipse solar para niños", "Eclipse Mágico") and not tema.about("por que a areia esquenta para crianças", "Pipoca salgada")
    assert not tema.about("Por que o começo do balão é o mais difícil de encher", "Festa com balão") and tema.about("Por que o começo do balão é o mais difícil de encher", "Como encher balão")


def test_limite_do_youtube_nao_derruba_a_pagina():
    data = rodar(get=fake(falha="HTTP 429: rateLimitExceeded"))
    assert len(data["escolha"]) == 3 and "rateLimitExceeded" in data["avisos"][-1] and "não consultada" in tema.page(data)


def test_ficha_ligada_e_calendario_de_verdade():
    assert tema.quente.load("turma-do-polvo")[1]["quente"] is True
    cfg, rows = tema.config("turma-do-polvo")
    assert all(r["pt"] and r["en"] and r["es"] and not tema.radar2.blocked(tema.radar2.config(), r["tema"]) for r in rows)
    assert (10 + 3) * 3 <= cfg["videos"]["max_buscas"]


def test_main_grava_fora_do_git_e_nao_mostra_titulo_no_log(tmp_path, monkeypatch, capsys):
    (tmp_path / "radar2.json").write_text(json.dumps(radar()), encoding="utf-8")
    (tmp_path / "historico.json").write_text(json.dumps(VAZIO), encoding="utf-8")
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    base = ["--canal", "turma-do-polvo", "--radar2", str(tmp_path), "--confirm-network", "--saida"]
    assert tema.main([*base, str(ROOT / "nao-pode")], fake()) == 2
    assert tema.main([*base, str(tmp_path / "s")], fake()) == 0
    log = capsys.readouterr().out
    assert "705000" not in log and "A |" not in log and (tmp_path / "s" / "tema.md").is_file()
    with pytest.raises(AssertionError):
        fake()("https://x/search?q=a", "outra")
