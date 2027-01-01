import gzip
import importlib.util
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar2", ROOT / "scripts" / "radar2.py")
radar2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar2)
NOW = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
KEY = "curiosidades-6-9"
PAGES = {"Bandeira do Brasil": "bandeira nacional do Brasil", "Jaguatirica": "espécie de mamífero", "Cane corso": "raça canina", "XVideos": "site pornográfico", "Caso Xis": "crime ocorrido em 2026",
         "Cantora Fulana": "cantora brasileira", "Vulva": "órgão genital feminino"}


class Web:
    """Respostas sintéticas no formato de cada fonte."""

    def __init__(self, down=(), gdelt="ok"):
        self.down, self.gdelt, self.urls = down, gdelt, []

    def body(self, url):
        part, q = urlsplit(url), {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if "/top/pt.wikipedia/" in url:
            return {"items": [{"articles": [{"article": t.replace(" ", "_"), "views": 900 - n, "rank": n + 1} for n, t in enumerate(["Wikipédia:Página principal", *PAGES])]}]}
        if "/top-per-country/" in url:
            year, month, day = part.path.split("/")[-3:]
            return {"items": [{"country": "BR", "access": "all-access", "year": year, "month": month, "day": day,
                               "articles": [{"article": "Cebola", "project": "pt.wikipedia", "views_ceil": 900, "rank": 7}]}]}
        if "/per-article/" in url:
            bits = part.path.split("/")
            start, end = (datetime.strptime(b, "%Y%m%d").date() for b in bits[-2:])
            name = unquote(bits[-4])
            return {"items": [{"timestamp": f"{start + timedelta(days=i):%Y%m%d}00", "views": 5000 if name.endswith("Cebola") else 100 + len(name)} for i in range((end - start).days + 1)]}
        if part.hostname == "pt.wikipedia.org":
            names = q["titles"].split("|")
            if q["prop"] == "extracts":
                return {"query": {"pages": [{"title": n, "extract": f"A {n} é" if n.startswith("Bandeira") else f"O {n} é"} for n in names]}}
            return {"query": {"pages": [{"title": n, "description": PAGES.get(n, "coisa"), "langlinks": [{"title": "en " + n}]} for n in names]}}
        if part.hostname == "api.stackexchange.com":
            row = lambda i, title, **k: {"question_id": i, "title": title, "score": 9, "view_count": 1000 + i % 997, "creation_date": 1500000000, "content_license": "CC BY-SA 4.0", "owner": {"display_name": "Ana | @dev"}} | k
            ids = part.path.split("/")[-1]
            return {"items": [row(int(i), "Original") for i in ids.split(";")] if ids != "questions" else
                    [row(1, "Why do [dogs] sneeze | a lot?"), row(2, "Why do people die?"), row(3, "Compute $x$"), row(4, "Why is mud brown?", score=1)]}
        raise AssertionError(url)

    def fetch(self, url):
        self.urls.append(url)
        host = urlsplit(url).hostname
        if host in self.down:
            raise radar2.market.ResearchDiscoveryError("HTTP 403 Forbidden")
        if host == "api.gdeltproject.org":
            if self.gdelt != "ok":
                return radar2.market.FetchResult(url, "text/html", b"Please limit requests to one every 5 seconds")
            day = parse_qs(urlsplit(url).query)["startdatetime"][0][:8]
            return radar2.market.FetchResult(url, "application/json", json.dumps({"timeline": [{"series": "Article Count", "data": [{"date": day + "T000000Z", "value": 5, "norm": 1000}]}]}).encode())
        return radar2.market.FetchResult(url, "application/json", json.dumps(self.body(url)).encode())


def source(web, rss=None):
    feed = rss or (lambda geo: f"<rss><channel><item><title>{'cebola' if geo == 'BR' else 'cebola de cristal'}</title><approx_traffic>500+</approx_traffic></item></channel></rss>".encode())
    return radar2.market.Recorder(radar2.MAX_REQUESTS, fetcher=web, rss=feed, sleep=lambda s: None)


def run(tmp_path, web=None, **more):
    return radar2.run(radar2.config(), KEY, tmp_path / "saida", NOW, source=source(web or Web(), more.pop("rss", None)), **more)


def test_page_has_ten_topics_with_origin_credit_and_no_search_volume_claim(tmp_path):
    data = run(tmp_path)
    text = (tmp_path / "saida" / "radar2.md").read_text(encoding="utf-8")
    assert len(data["temas"]) == 10 and "não é busca" in text and "volume de busca" not in text and "ATENÇÃO" not in text
    first = data["temas"][0]
    assert first["artigo"] == "Cebola" and first["concordam"][:1] == ["wikipedia"] and "trends" in first["concordam"]
    assert [h["pais"] for h in first["em_alta"]] == ["BR"]   # "cebola de cristal" é outra busca
    assert "Sinal: Brasil e língua portuguesa; a ideia é só em inglês" in text and "CC BY-SA 4.0" in text and "https://biology.stackexchange.com/q/59688" in text
    assert max(list(map(lambda t: t["area"], data["temas"])).count(a) for a in {t["area"] for t in data["temas"]}) <= 3


def test_improper_crime_and_done_topics_never_reach_the_page(tmp_path):
    run(tmp_path)
    whole = (tmp_path / "saida" / "radar2.md").read_text(encoding="utf-8") + (tmp_path / "saida" / "radar2.json").read_text(encoding="utf-8")
    assert not re.search(r"XVideos|Caso Xis|Vulva|Fulana|people die|gato", whole)


def test_popular_portuguese_page_becomes_a_question_with_the_right_article():
    cfg = radar2.config()
    web = source(Web())
    known = radar2.describe(web, list(PAGES))
    topics, out = radar2.discover(cfg, cfg["assuntos"][KEY], web, list(PAGES), known)
    assert [t["pergunta"] for t in topics] == ["Por que a bandeira do Brasil tem essas cores?", "Como é um dia na vida do Jaguatirica?"]
    assert out == {"impróprio, crime ou morte": 3, "não vira pergunta infantil": 2}


def test_portuguese_is_right_or_the_topic_is_left_out():
    assert [radar2.gender(n, f) for n, f in (("Natal", "Natal ou Dia de Natal é"), ("Estação Espacial Internacional", ""), ("Código QR", "Código QR (sigla"), ("El Niño", "O El Niño é"), ("Halloween", ""))] == ["o", "a", "o", "o", None]
    assert radar2.phrase("Como se toma banho {no}?", "Estação Espacial Internacional", "a") == "Como se toma banho na Estação Espacial Internacional?"


def test_new_ideas_skip_jargon():
    good = ["Why can horsehair worms untie themselves?", "Do fish ever get thirsty in the sea?"]
    bad = ["How much ΔΔG can a single methyl offer at most?", "What is the term for the study of archaea?", "Is spatial-temporal clustering appropriate for earthquake analysis?", "Why did NASA stop?", "How do I give a cat a pill?", "Why does my cat bring me her toy?"]
    assert radar2.blocked(radar2.config(), "Can a woman give birth to twins with different fathers?")
    assert all(map(radar2.simple, good)) and not any(map(radar2.simple, bad))


@pytest.mark.parametrize("host,name", [("wikimedia.org", "wikipedia"), ("api.stackexchange.com", "stackexchange")])
def test_source_down_is_announced_and_never_becomes_zero(tmp_path, host, name):
    hosts = ("wikimedia.org", "pt.wikipedia.org") if name == "wikipedia" else (host,)
    data = run(tmp_path, Web(down=hosts))
    text = (tmp_path / "saida" / "radar2.md").read_text(encoding="utf-8")
    assert data["fontes"][name]["estado"] == "caiu" and f"ATENÇÃO: {radar2.FONTES[name]} caiu" in text
    assert all(name not in t["posicoes"] and t["confianca"] == "baixa" for t in data["temas"])
    assert not re.search(r"(?<![\d.])0 visitas", text)


def test_everything_down_gives_no_list(tmp_path):
    def dead(geo):
        raise OSError("sem rede")
    data = run(tmp_path, Web(down=("wikimedia.org", "pt.wikipedia.org", "api.stackexchange.com", "api.gdeltproject.org")), rss=dead)
    assert data["temas"] == [] and "Sem temas nesta semana" in (tmp_path / "saida" / "radar2.md").read_text(encoding="utf-8")


def test_gdelt_text_refusal_counts_as_failure_and_does_not_change_the_order(tmp_path):
    cfg = radar2.config()
    assert run(tmp_path)["fontes"]["gdelt"] == {"pedidos": 0, "falhas": 0, "estado": "desligada", "motivos": []}
    cfg["gdelt_temas"] = 15
    bad = radar2.run(cfg, KEY, tmp_path / "ruim", NOW, source=source(Web(gdelt="recusa")))
    good = radar2.run(cfg, KEY, tmp_path / "outra", NOW, source=source(Web()))
    assert bad["fontes"]["gdelt"]["estado"] == "caiu" and good["fontes"]["gdelt"]["estado"] == "respondeu"
    assert [t["pergunta"] for t in bad["temas"]] == [t["pergunta"] for t in good["temas"]]
    assert [t["confianca"] for t in bad["temas"]] == [t["confianca"] for t in good["temas"]]


def test_positions_are_compared_and_scale_does_not_matter():
    cfg = radar2.config()
    state = {n: {"estado": "respondeu"} for n in radar2.FONTES}
    def rows(scale):
        return [{"pergunta": f"p{i:02}", "artigo": str(i), "area": "x", "pt": {"por_dia": (20 - i) * scale}, "ingles": None, "ideia": {"visitas_por_dia": 20 - i}, "em_alta": []} for i in range(12)]
    small, big = radar2.rank(cfg, rows(1), state), radar2.rank(cfg, rows(10_000), state)
    assert [r["meio"] for r in small] == [r["meio"] for r in big] and small[0]["concordam"] == ["wikipedia", "stackexchange"] and small[0]["confianca"] == "média"


def test_youtube_is_outside_the_score(tmp_path):
    def get(url, key):
        if "/search" in url:
            return json.dumps({"items": [{"id": {"videoId": "abcdefgh123"}}]}).encode()
        return json.dumps({"items": []}).encode()
    plain = run(tmp_path)
    seen = radar2.run(radar2.config(), KEY, tmp_path / "com", NOW, source=source(Web()), token="chave-de-teste", get=get)
    assert plain["temas"] == seen["temas"] and (tmp_path / "com" / "youtube" / "youtube.html").exists()
    assert "abcdefgh123" not in (tmp_path / "com" / "radar2.json").read_text(encoding="utf-8")


def weeks(tmp_path, n, past, start=date(2027, 1, 4)):
    return [radar2.run(radar2.config(), KEY, tmp_path / f"s{i}", datetime(start.year, start.month, start.day, 9, tzinfo=timezone.utc) + timedelta(days=7 * i), source=source(Web()), past=past) for i in range(n)]


def test_four_weeks_give_forty_topics_and_none_repeats(tmp_path):
    past = radar2.memory(None)
    pages = weeks(tmp_path, 4, past)
    rows = [t for p in pages for t in p["temas"]]
    shown = {t["artigo"] for w in radar2.config()["assuntos"][KEY]["mostrados"] for t in w["temas"]}
    assert [len(p["temas"]) for p in pages] == [10] * 4
    assert len({t["pergunta"] for t in rows}) == len({t["artigo"] for t in rows}) == 40 and not {t["artigo"] for t in rows} & shown
    models = [t["modelo"] for t in rows if t.get("modelo")]
    assert len(models) == len(set(models))
    assert all(len(p["recomendados"]) == 3 and p["proximo"] == p["recomendados"][0] for p in pages)
    text = radar2.simulate(radar2.config(), KEY, pages[0], radar2.memory(None), 4)
    assert text.startswith("40 temas em 4 semanas; 0 perguntas repetidas e 0 assuntos repetidos.")


def test_shown_topic_returns_after_90_days_and_done_never():
    cfg = radar2.config()
    cfg["assuntos"][KEY]["mostrados"] = []
    past = radar2.memory(None)
    rows = [{"pergunta": "A?", "artigo": "a"}, {"pergunta": "B?", "artigo": "b"}, {"pergunta": "Outra sobre a?", "artigo": "a"}]
    radar2.remember(past, rows[:2], date(2027, 1, 4))
    past["feitos"].append("B?")
    left = lambda days: [r["pergunta"] for r in radar2.rested(cfg, cfg["assuntos"][KEY], past, rows, date(2027, 1, 4) + timedelta(days=days))]
    assert left(1) == left(89) == [] and left(90) == ["A?", "Outra sobre a?"] and "B?" not in left(5000)


def test_veto_promotes_the_second_and_same_week_keeps_the_page(tmp_path, monkeypatch):
    past = radar2.memory(None)
    now = datetime.now(timezone.utc)
    data = radar2.run(radar2.config(), KEY, tmp_path / "a", now, source=source(Web()), past=past)
    first, second = data["recomendados"][:2]
    monkeypatch.setattr(radar2, "run", lambda *a, **k: pytest.fail("não pode coletar de novo na mesma semana"))
    at = [t["pergunta"] for t in data["temas"]].index(first) + 1
    base = ["--assunto", KEY, "--memoria"]
    assert radar2.main([*base, str(tmp_path / "a"), "--saida", str(tmp_path / "b"), "--marcar", f"vetar {at}"]) == 0
    assert radar2.main([*base, str(tmp_path / "b"), "--saida", str(tmp_path / "c"), "--confirm-network"]) == 0
    page = json.loads((tmp_path / "c" / "radar2.json").read_text(encoding="utf-8"))
    assert page["proximo"] == second and [t["pergunta"] for t in page["temas"]] == [t["pergunta"] for t in data["temas"]]
    text = (tmp_path / "c" / "radar2.md").read_text(encoding="utf-8")
    assert f"Próximo tema: {second}" in text and f"{first}** (vetado)" in text
    for bad in ("vetar 11", "feito 0", "apagar 1", "feito"):
        assert radar2.main([*base, str(tmp_path / "c"), "--saida", str(tmp_path / "d"), "--marcar", bad]) == 2


def test_lost_memory_stops_instead_of_repeating(tmp_path):
    (tmp_path / "m").mkdir()
    for body in (None, "{}", "quebrado"):
        if body:
            (tmp_path / "m" / "historico.json").write_text(body, encoding="utf-8")
        assert radar2.main(["--assunto", KEY, "--saida", str(tmp_path / "x"), "--memoria", str(tmp_path / "m"), "--confirm-network"]) == 2


def test_warns_below_twenty_new_questions_and_runs_out_without_repeating(tmp_path):
    pages = weeks(tmp_path, 12, radar2.memory(None))
    for i, data in enumerate(pages):
        text = (tmp_path / f"s{i}" / "radar2.md").read_text(encoding="utf-8")
        assert (f"restam {data['novas']} perguntas novas" in text) is (data["novas"] < 20)
        assert "## Ideias a reescrever" in text
    asks = [t["pergunta"] for p in pages for t in p["temas"]]
    assert len(asks) == len(set(asks)) and pages[-1]["novas"] == 0 and len(pages[-1]["temas"]) < 10


def test_third_party_text_is_cleaned(tmp_path):
    fresh = run(tmp_path)["ideias_novas"]
    assert fresh and {q["titulo"] for q in fresh} == {"Why do dogs sneeze a lot?"} and fresh[0]["autor"] == "Ana dev"


def test_waits_on_rate_limit_then_gives_up_and_opens_gzip():
    naps, calls = [], []

    class Busy:
        def fetch(self, url):
            calls.append(url)
            if len(calls) < 3:
                raise radar2.market.ResearchDiscoveryError("HTTP 429 Too Many Requests")
            return radar2.market.FetchResult(url, "application/json", gzip.compress(b"{}"))
    assert radar2.Patient(Busy(), naps.append).fetch("https://x").data == b"{}" and naps == [61, 61]

    class Never:
        def fetch(self, url):
            raise radar2.market.ResearchDiscoveryError("HTTP 429 Too Many Requests")
    with pytest.raises(ValueError):
        radar2.Patient(Never(), naps.append, budget=100).fetch("https://x")
    assert len(naps) == 3


def test_subjects_have_their_own_frequency_and_sport_is_off(tmp_path):
    cfg = radar2.config()
    assert [d for d in range(1, 8) if radar2.due(cfg, date(2027, 1, d)) == [KEY]] == [4]   # só na segunda
    assert cfg["assuntos"]["esporte"]["ligado"] is False
    with pytest.raises(ValueError, match="desligado"):
        radar2.run(cfg, "esporte", tmp_path / "x", NOW, source=source(Web()))
    cfg["assuntos"]["esporte"]["ligado"] = True
    assert [d for d in range(1, 8) if "esporte" in radar2.due(cfg, date(2027, 1, d))] == [4]   # 04/01/2027 é segunda


def test_every_calendar_question_is_blocked():
    text = (ROOT / "docs" / "produto" / "MVP11-CALENDARIO-TURMA-DO-POLVO.md").read_text(encoding="utf-8")
    asked = re.findall(r"^\*\*Pergunta:\*\* (.+)$", text, re.M)
    cfg = radar2.config()
    assert len(asked) == 10 and [q for q in asked if not radar2.blocked(cfg, q)] == []


def test_bank_is_child_friendly_and_unique():
    cfg = radar2.config()
    bank = cfg["assuntos"][KEY]["perguntas"]
    assert len({(q["site"], q["id"]) for q in bank}) == len(bank) and {q["site"] for q in bank} <= set(cfg["assuntos"][KEY]["sites"])
    assert all(len(q["pergunta"]) <= 75 and q["pergunta"].endswith("?") for q in bank)
    assert [q["pergunta"] for q in bank if radar2.blocked(cfg, q["pergunta"])] == ["Por que o gato não gosta de andar de carro?"]


def test_search_suggestions_are_not_used():
    code = (ROOT / "scripts" / "radar2.py").read_text(encoding="utf-8") + (ROOT / "config" / "radar2.toml").read_text(encoding="utf-8")
    assert not re.search(r"suggestqueries|duckduckgo|osjson|api/suggest", code)
