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
PAGES = {"Bandeira do Brasil": "bandeira nacional do Brasil", "Cane corso": "raça canina", "XVideos": "site pornográfico", "Caso Xis": "crime ocorrido em 2026",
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
    assert [t["pergunta"] for t in topics] == ["Por que a bandeira do Brasil tem essas cores?", "Como é um dia na vida do Cane corso?"]
    assert out == {"impróprio, crime ou morte": 3, "não vira pergunta infantil": 1}


def test_portuguese_is_right_or_the_topic_is_left_out():
    assert [radar2.gender(n, f) for n, f in (("Natal", "Natal ou Dia de Natal é"), ("Estação Espacial Internacional", ""), ("Código QR", "Código QR (sigla"), ("El Niño", "O El Niño é"), ("Halloween", ""))] == ["o", "a", "o", "o", None]
    assert radar2.phrase("Como se toma banho {no}?", "Estação Espacial Internacional", "a") == "Como se toma banho na Estação Espacial Internacional?"


def test_new_ideas_skip_jargon():
    good = ["Why can horsehair worms untie themselves?", "Do fish ever get thirsty in the sea?"]
    bad = ["How much ΔΔG can a single methyl offer at most?", "What is the term for the study of archaea?", "Is spatial-temporal clustering appropriate for earthquake analysis?", "Why did NASA stop?"]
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
    assert data["temas"] == [] and "Sem temas hoje" in (tmp_path / "saida" / "radar2.md").read_text(encoding="utf-8")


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


def test_new_marks_only_with_a_previous_page(tmp_path):
    assert not any(t["novo"] for t in run(tmp_path)["temas"])
    data = radar2.run(radar2.config(), KEY, tmp_path / "b", NOW, source=source(Web()), before={"temas": [{"artigo": "Cebola"}]})
    assert [t["novo"] for t in data["temas"]].count(False) == 1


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
    assert all(radar2.due(cfg, date(2027, 1, d)) == [KEY] for d in range(1, 8))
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
