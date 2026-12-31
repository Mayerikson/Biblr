import importlib.util
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("radar", ROOT / "scripts" / "radar.py")
radar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(radar)
NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)
KEY = "chave-de-teste-nao-real"


class Wiki:
    """Respostas sintéticas no formato da Wikimedia. A formiga é forte lá e fraca aqui; o leão, o contrário."""

    def __init__(self, down=()):
        self.down, self.cfg = down, radar.config()
        self.order = [t["artigos"][0] for t in self.cfg["lista"]]

    def views(self, project, title):
        place, last = self.order.index(title.split(":")[-1]), len(self.order)
        if title.endswith("Formiga"):
            return 50 if project == "pt" else 9000
        if title.endswith("Morcego"):   # forte só no grupo de aposta
            return 8000 if project in ("ko", "ja", "tr", "id") else 60
        if title.endswith("Leão"):
            return 9000 if project == "pt" else 50
        return 1000 + 10 * (last - place)

    def __call__(self, url):
        part, query = urlsplit(url), {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if any(d in url for d in self.down):
            raise radar.market.ResearchDiscoveryError("HTTP 503")
        if "/aggregate/" in url or "/per-article/" in url:
            bits = part.path.split("/")
            start, end = (datetime.strptime(b[:8], "%Y%m%d").date() for b in bits[-2:])
            value = 10_000_000 if "/aggregate/" in url else self.views(bits[bits.index("per-article") + 1][:2], unquote(bits[-4]))
            return {"items": [{"timestamp": f"{start + timedelta(days=i):%Y%m%d}00", "views": value} for i in range((end - start).days + 1)]}
        if "/top-per-country/" in url:
            code = part.path.split("/")[-5]
            project = next(self.cfg["idiomas"][p["idioma"]]["projeto"] for p in self.cfg["paises"] if p["codigo"] == code)
            return {"items": [{"articles": [{"article": "Ornitorrinco", "project": project, "rank": 7}, {"article": "Pessoa_X", "project": project, "rank": 1}]}]}
        names = query["titles"].split("|")
        if query["prop"] == "langlinks":
            return {"query": {"pages": [{"title": n, "langlinks": [{"title": f"{query['lllang']}:{n}"}]} for n in names]}}
        if query["prop"] == "info":
            return {"query": {"pages": [{"title": n, "varianttitles": {"zh-tw": "TW" + n}} for n in names]}}
        if "description" in query["prop"]:
            return {"query": {"pages": [{"title": n, "description": "Species of mammal" if n == "Ornitorrinco" else "American actor", "pageprops": {"wikibase_item": "Q1" + n}} for n in names]}}
        return {"query": {"pages": [{"title": n, "pageprops": {"disambiguation": ""}} if n == "es:Elefante" else {"title": n} for n in names]}}


def source(down=(), trends=None):
    wiki = Wiki(down)

    class Fetch:
        def fetch(self, url):
            return radar.market.FetchResult(url, "application/json", json.dumps(wiki(url)).encode())

    rss = trends or (lambda geo: f"<rss><channel><item><title>{'en:Formiga gigante' if geo == 'AU' else 'futebol'}</title><approx_traffic>500+</approx_traffic></item></channel></rss>".encode())
    return radar.market.Recorder(radar.MAX_REQUESTS, fetcher=Fetch(), rss=rss, sleep=lambda s: None)


def many(query, kind, limit):
    return [{"id": str(i)} for i in range(40)]


def test_radar_brings_what_is_strong_abroad_and_takes_what_is_strong_here(tmp_path):
    src = source()
    data = radar.run(radar.config(), tmp_path / "r", NOW, src, many)
    first = data["sugestoes"][0]
    assert (first["tema"], first["tipo"], first["la"]["posicao"], first["aqui"]["posicao"]) == ("formiga", "trazer", 1, 30)
    assert [r["tema"] for r in data["sugestoes"] if r["tipo"] == "levar"] == ["leao"]
    bets = [r for r in data["sugestoes"] if r["tipo"] == "aposta"]
    assert [r["tema"] for r in bets] == ["morcego"] and radar.config()["idiomas"][bets[0]["idioma"]]["grupo"] == "aposta"
    assert len({r["tema"] for r in data["sugestoes"]}) == len(data["sugestoes"])
    assert len(src.rows) < radar.MAX_REQUESTS and data["pedidos"]["falhas"] == 0
    page = (tmp_path / "r" / "radar.md").read_text(encoding="utf-8")
    assert "Austrália (“en:Formiga gigante”, 500+)" in page and "Ornitorrinco" in page and "Pessoa X" not in page
    assert "falta a chave" in page and not (tmp_path / "r" / "youtube").exists()


def test_themes_already_made_or_without_free_footage_are_never_suggested(tmp_path):
    cfg = radar.config()
    cfg["ja_feitos"] = ["formiga"]
    data = radar.run(cfg, tmp_path / "a", NOW, source(), lambda q, k, n: [] if q == "lion" else many(q, k, n))
    assert not {"formiga", "leao"} & {r["tema"] for r in data["sugestoes"]}
    assert data["filmagens"]["leao"] == 0


def test_silent_archive_is_not_counted_as_zero_footage(tmp_path):
    def busy(*args):
        raise RuntimeError("ocupado")
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(), busy)
    assert data["sugestoes"] == [] and all("sem resposta" in str(v) for v in data["filmagens"].values())
    assert "Sem sugestão nesta semana" in (tmp_path / "a" / "radar.md").read_text(encoding="utf-8")


def test_ambiguous_article_is_dropped_instead_of_looking_unpopular(tmp_path):
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(), many)
    assert "es" not in data["nomes"]["elefante"] and "en" in data["nomes"]["elefante"]


def test_general_fall_is_not_a_risk_but_falling_more_than_the_others_is():
    cfg, view = radar.config(), {"posicao": 1, "por_milhao": 1, "mudanca": -30}
    row = {"tipo": "trazer", "aqui": view, "la": view | {"frente_aos_outros": -2}}
    assert radar.risks(cfg, row, 40) == []
    row["la"]["frente_aos_outros"] = -25
    assert "mais do que os outros" in radar.risks(cfg, row, 40)[0]


def test_missing_sources_are_reported_and_do_not_stop_the_rest(tmp_path):
    def rss(geo):
        if geo == "TW":
            raise ValueError("fora do ar")
        return b"<rss><channel><item><title>futebol</title></item></channel></rss>"
    data = radar.run(radar.config(), tmp_path / "a", NOW, source(down=("zh.wikipedia/",), trends=rss), many)
    page = (tmp_path / "a" / "radar.md").read_text(encoding="utf-8")
    assert data["sugestoes"] and "zh" not in data["temas_comparados"]
    assert "Taiwan:** Google Trends, sem resposta" in page and "chinês:** 0 de 30" in page


def test_youtube_is_separate_raw_and_never_changes_the_choice(tmp_path):
    urls = []

    def get(url, key):
        assert key == KEY and KEY not in url
        urls.append(url)
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        kind = urlsplit(url).path.rsplit("/", 1)[1]
        if kind == "search":
            return json.dumps({"items": [{"id": {"videoId": "video00001"}}]}).encode()
        if kind == "videos":
            return json.dumps({"items": [{"id": "video00001", "snippet": {"title": "<b>x</b>", "channelId": "c", "channelTitle": "C", "publishedAt": "2026-12-01T00:00:00Z"}, "statistics": {"viewCount": "98765"}}]}).encode()
        return json.dumps({"items": [{"id": "c", "snippet": {"title": "C"}, "statistics": {"subscriberCount": "432"}}]}).encode()

    plain = radar.run(radar.config(), tmp_path / "a", NOW, source(), many)
    full = radar.run(radar.config(), tmp_path / "b", NOW, source(), many, KEY, get)
    assert full["sugestoes"] == plain["sugestoes"] and len(urls) == 12 * len(full["sugestoes"]) + 2
    text = (tmp_path / "b" / "radar.json").read_text(encoding="utf-8") + (tmp_path / "b" / "radar.md").read_text(encoding="utf-8")
    clips = (tmp_path / "b" / "youtube" / "youtube.html").read_text(encoding="utf-8")
    assert "98765" not in text and KEY not in text + clips
    assert "98765" in clips and "432" in clips and "<b>x" not in clips and "Apague até 2027-01-24" in clips
    taiwan = next(u for u in urls if "regionCode=TW" in u)
    assert "zh-Hant" in taiwan and "TWzh" in unquote(taiwan)


@pytest.mark.parametrize("text,animal", [("Species of mammal", True), ("espécie de peixe", True), ("especie de pez", True), ("raza de perro", True),
                                         ("American actor", False), ("family of professional wrestlers", False), ("2026 film about birds", False)])
def test_only_animals_become_discoveries(text, animal):
    assert bool(radar.ANIMAL.search(text)) is animal


@pytest.mark.parametrize("name,text,found", [("アリ", "アリの巣", True), ("アリ", "アリーナ 公演", False), ("코끼리", "아기코끼리", True), ("Ant", "Giant", False), ("Ants", "ants", True), ("Leão", "leões", False)])
def test_names_match_whole_words_in_each_script(name, text, found):
    assert bool(radar.re.search(radar.word(name), text, radar.re.I)) is found


def test_network_needs_explicit_permission_and_a_new_folder(tmp_path):
    assert radar.main(["--saida", str(tmp_path / "x")]) == 2
    assert radar.main(["--saida", str(tmp_path), "--confirm-network"]) == 2
