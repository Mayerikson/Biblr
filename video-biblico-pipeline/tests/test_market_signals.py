import copy
import importlib.util
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

from vbp.research_discovery import FetchResult, ResearchDiscoveryError
from vbp.state import State

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("market_signals", ROOT / "scripts" / "market_signals.py")
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)
NOW = datetime(2026, 12, 25, 13, tzinfo=timezone.utc)
TEXT = (ROOT / "config" / "mercados" / "br-youtube-horizontal.toml").read_text(encoding="utf-8")
RSS = """<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>feliz natal</title>
<ht:approx_traffic>200+</ht:approx_traffic><pubDate>Fri, 25 Dec 2026 05:00:00 -0800</pubDate><ht:news_item>
<ht:news_item_title>Manchete alheia</ht:news_item_title><ht:news_item_url>https://x.example/a</ht:news_item_url></ht:news_item></item></channel></rss>"""


class Fake:
    """Imita os formatos das fontes. Os números são sintéticos."""

    def __init__(self, gdelt_error=None):
        self.gdelt_error, self.urls = gdelt_error, []

    def fetch(self, url):
        self.urls.append(url)
        parts = urlsplit(url)
        if parts.path == "/w/api.php":
            titles = parse_qs(parts.query)["titles"][0].split("|")
            pages = [{"title": t, **({"pageprops": {"disambiguation": ""}} if t == "Elias" else {}), **({"missing": True} if t == "Jericó" else {})} for t in titles]
            body = {"query": {"pages": pages + [{"title": "David"}], "redirects": [{"from": "Davi", "to": "David"}]}}
        elif "/per-article/" in url:
            bits = parts.path.split("/")
            start, end = (datetime.strptime(b, "%Y%m%d").date() for b in bits[-2:])
            body = {"items": [{"project": "pt.wikipedia", "article": unquote(bits[-4]), "granularity": "daily", "access": "all-access", "agent": "user",
                               "timestamp": f"{start + timedelta(days=i):%Y%m%d}00", "views": 10 + i} for i in range((end - start).days + 1)]}
        elif "/top-per-country/" in url:
            y, m, d = parts.path.split("/")[-3:]
            body = {"items": [{"country": parts.path.split("/")[-5], "access": "all-access", "year": y, "month": m, "day": d, "articles": [
                {"article": "Moisés", "project": "pt.wikipedia", "rank": 7, "views_ceil": 2000},
                {"article": "Natal", "project": "pt.wikipedia", "rank": 1, "views_ceil": 9000}]}]}
        else:
            if self.gdelt_error:
                raise ResearchDiscoveryError(self.gdelt_error)
            start = datetime.strptime(parse_qs(parts.query)["startdatetime"][0][:8], "%Y%m%d").date()
            body = {"timeline": [{"series": "Article Count", "data": [{"date": f"{start:%Y%m%d}T000000Z", "value": 3, "norm": 900}]}]}
        return FetchResult(url, "application/json", json.dumps(body).encode())


def run(tmp_path, profile, fake=None):
    recorder = ms.Recorder(profile["coleta"]["max_pedidos"], fetcher=fake or Fake(), rss=lambda geo: RSS.encode(), sleep=lambda s: None)
    state = State(tmp_path / "a.sqlite3")
    titles, snaps = ms.ingest(profile, state, recorder, NOW)
    return recorder, ms.summarize(profile, state, titles, snaps, recorder.rows, NOW)


def test_real_profile_is_the_approved_one_and_fits_the_limit():
    profile = ms.load_market("br-youtube-horizontal")
    assert profile["mercado"]["publico"] == "evangélicos adultos" and profile["mercado"]["formato"] == "horizontal"
    assert sum(ms.planned_requests(profile).values()) <= profile["coleta"]["max_pedidos"]


def test_saved_answers_rebuild_the_same_signals_without_network(tmp_path):
    profile = ms.load_market("br-youtube-horizontal")
    recorder, summary = run(tmp_path, profile)
    themes = {t["id"]: t for t in summary["temas"]}
    assert list(themes) == sorted(themes) and not any("score" in k or "nota" in k for t in summary["temas"] for k in t)
    assert themes["davi"]["artigo"] == "David" and themes["elias"]["artigo"] == "Elias (profeta)"
    assert summary["temas_sem_artigo"] == ["jerico"] and themes["jerico"]["wikipedia"] is None
    assert themes["moises"]["lista_do_pais"]["dias_na_lista"] == 28
    assert themes["jonas"]["lista_do_pais"]["maior_teto_diario"] is None  # fora da lista não é zero
    assert themes["moises"]["noticias"]["noticias_com_o_tema"] == 3
    assert [d["artigo"] for d in summary["descobertos_na_lista_do_pais"]] == ["Natal"]
    assert summary["buscas_em_alta"][0]["no_vocabulario"] is True
    folder = tmp_path / "coleta"
    ms.save(folder, TEXT, recorder.rows, summary)
    assert b"Manchete" not in ms.gzip.decompress((folder / "respostas.jsonl.gz").read_bytes())
    assert ms.replay("br-youtube-horizontal", folder, tmp_path / "b.sqlite3") == summary
    with pytest.raises(FileExistsError):
        ms.save(folder, TEXT, recorder.rows, summary)


def test_refusal_stops_the_source_and_missing_data_stays_null(tmp_path):
    fake = Fake(gdelt_error="HTTP 429 Too Many Requests")
    _, summary = run(tmp_path, ms.load_market("br-youtube-horizontal"), fake)
    assert sum("gdeltproject" in u for u in fake.urls) == 1
    assert all(t["noticias"] is None for t in summary["temas"])
    assert summary["cobertura"]["gdelt.events"]["respostas_ok"] == 0


def test_spacing_limit_and_tampering(tmp_path):
    waits = []
    recorder = ms.Recorder(2, fetcher=Fake(), sleep=waits.append, clock=lambda: 100.0)
    url = ms.source_ingestion.build_gdelt_url("x", date(2026, 12, 1), date(2026, 12, 10))
    recorder.fetch(url)
    recorder.fetch(url)
    assert waits == [6.0]
    with pytest.raises(ResearchDiscoveryError):
        recorder.fetch(url)
    broken = copy.deepcopy(recorder.rows[:1])
    broken[0]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        ms.Replay(broken)


def test_another_market_needs_only_another_file(tmp_path):
    text = (ROOT / "config" / "mercados" / "br-youtube-horizontal.toml").read_text(encoding="utf-8")
    text = (text.replace('id = "br-youtube-horizontal"', 'id = "mx-teste"').replace('pais = "BR"', 'pais = "MX"')
            .replace('idioma = "pt-BR"', 'idioma = "es"').replace("pt.wikipedia", "es.wikipedia"))
    (tmp_path / "mx-teste.toml").write_text(text, encoding="utf-8")
    fake = Fake()
    run(tmp_path, ms.load_market("mx-teste", tmp_path), fake)
    assert any("/top-per-country/MX/" in u for u in fake.urls) and any("geo=" not in u and "es.wikipedia" in u for u in fake.urls)
    (tmp_path / "xx-errado.toml").write_text(text.replace("mx-teste", "xx-errado").replace('idioma = "es"', 'idioma = "en"'), encoding="utf-8")
    with pytest.raises(ValueError):
        ms.load_market("xx-errado", tmp_path)


def test_collection_needs_explicit_confirmation(capsys):
    assert ms.main(["coletar", "--mercado", "br-youtube-horizontal"]) == 2


def test_answers_survive_a_failure_in_the_summary(tmp_path, monkeypatch):
    monkeypatch.setattr(ms, "DATA", tmp_path)
    monkeypatch.setattr(ms, "SafeWebFetcher", lambda **_: Fake())
    monkeypatch.setattr(ms.trend_intelligence, "fetch_rss", lambda geo: RSS.encode())
    monkeypatch.setattr(ms.time, "sleep", lambda s: None)
    monkeypatch.setattr(ms, "SPACING", {})
    monkeypatch.setattr(ms.Recorder.__init__, "__defaults__", (None, None, lambda s: None, ms.time.monotonic))
    summarize = ms.summarize
    monkeypatch.setattr(ms, "summarize", lambda *a: 1 / 0)
    assert ms.main(["coletar", "--mercado", "br-youtube-horizontal", "--confirm-network"]) == 2
    monkeypatch.setattr(ms, "summarize", summarize)
    folder = next((tmp_path / "br-youtube-horizontal").iterdir())
    assert len(ms.replay("br-youtube-horizontal", folder, tmp_path / "c.sqlite3")["temas"]) == 30
    assert ms.main(["coletar", "--mercado", "br-youtube-horizontal", "--confirm-network"]) == 2


def test_committed_collection_rebuilds_the_committed_signals(tmp_path):
    folder = ms.DATA / "br-youtube-horizontal" / "2026-12-25"
    summary = ms.replay("br-youtube-horizontal", folder, tmp_path / "d.sqlite3")
    assert summary == json.loads((folder / "sinais.json").read_text(encoding="utf-8"))
    assert summary["temas"][0]["lista_do_pais"]["dias_coletados"] == 28
