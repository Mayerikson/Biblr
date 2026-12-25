#!/usr/bin/env python3
"""Coleta e guarda sinais públicos de um mercado. Não ordena temas nem recomenda.

    python scripts/market_signals.py plano  --mercado br-youtube-horizontal
    python scripts/market_signals.py coletar --mercado br-youtube-horizontal --confirm-network
    python scripts/market_signals.py resumir --mercado br-youtube-horizontal --data 2026-12-25     # sem rede

Reusa vbp.source_ingestion, vbp.wikimedia_country_discovery e vbp.trend_intelligence. O que este arquivo
acrescenta: o perfil por mercado, o intervalo entre pedidos e a guarda das respostas. `resumir` refaz o
SQLite a partir das respostas guardadas, então a sessão seguinte não precisa coletar de novo.
"""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import json
import re
import statistics
import sys
import tempfile
import time
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp import source_ingestion, trend_intelligence, wikimedia_country_discovery as pais  # noqa: E402
from vbp.research_discovery import FetchResult, ResearchDiscoveryError, SafeWebFetcher  # noqa: E402
from vbp.state import State  # noqa: E402

PROFILES, DATA = ROOT / "config" / "mercados", ROOT / "data" / "mercados"
SPACING = {"api.gdeltproject.org": 6.0}  # a GDELT pede um pedido a cada 5 s
FONTES = {
    "wikimedia.pageviews": {
        "mede": "visualizações diárias de um artigo da Wikipédia em português, por pessoas",
        "nao_mede": "país, religião, idade, busca, nem interesse por vídeo",
        "termos": "https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html"},
    "wikimedia.country_top": {
        "mede": "artigos mais vistos por quem acessa do país, com visualizações arredondadas para cima",
        "nao_mede": "artigos fora da lista (ausência não é zero), religião, idade, busca, nem vídeo",
        "termos": "https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html"},
    "gdelt.events": {
        "mede": "notícias de veículos do país que citam a consulta",
        "nao_mede": "procura do público; o filtro é o país do veículo, não do leitor",
        "termos": "https://www.gdeltproject.org/about.html#termsofuse"},
    "trends.rss": {
        "mede": "buscas em alta no Google no país, no momento da coleta",
        "nao_mede": "volume exato, buscas estáveis, nem buscas dentro do YouTube",
        "termos": "https://support.google.com/trends/answer/4365538"},
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_market(name: str, folder: Path = PROFILES, text: str | None = None) -> dict:
    if not re.fullmatch(r"[a-z0-9-]{3,60}", name):
        raise ValueError("id de mercado inválido")
    profile = tomllib.loads(text or (folder / f"{name}.toml").read_text(encoding="utf-8"))
    market, themes = profile["mercado"], profile["temas"]
    if profile["id"] != name or not profile.get("aprovado_por"):
        raise ValueError("perfil sem aprovação ou com id diferente do arquivo")
    if source_ingestion.TREND_LOCALES.get(market["pais"]) != market["idioma"]:
        raise ValueError("país sem idioma correspondente na coleta existente")
    if len({t["id"] for t in themes}) != len(themes) or sum(len(t["artigos"]) for t in themes) > 50:
        raise ValueError("tema repetido ou mais de 50 artigos candidatos")
    return profile


def titles_url(profile: dict) -> str:
    titles = [title for theme in profile["temas"] for title in theme["artigos"]]
    return f"https://{profile['coleta']['wikipedia']}.org/w/api.php?" + urlencode({
        "action": "query", "format": "json", "formatversion": "2", "redirects": "1", "prop": "pageprops",
        "ppprop": "disambiguation", "titles": "|".join(titles)})


def resolve_titles(profile: dict, payload: bytes) -> dict[str, str | None]:
    """Primeiro artigo candidato que existe e não é página de desambiguação, já sem redirecionamento."""
    query = json.loads(payload)["query"]
    moved = {row["from"]: row["to"] for key in ("normalized", "redirects") for row in query.get(key, [])}
    valid = {page["title"] for page in query["pages"]
             if not page.get("missing") and "disambiguation" not in page.get("pageprops", {})}
    chosen = {}
    for theme in profile["temas"]:
        chosen[theme["id"]] = None
        for title in theme["artigos"]:
            for _ in range(3):
                title = moved.get(title, title)
            if title in valid:
                chosen[theme["id"]] = title
                break
    return chosen


def country_days(profile: dict, now: datetime) -> list:
    last = now.astimezone(timezone.utc).date() - timedelta(days=pais.DAY_LAG)
    return [last - timedelta(days=i) for i in reversed(range(profile["coleta"]["dias_pais"]))]


def planned_requests(profile: dict) -> dict[str, int]:
    return {"títulos": 1, "wikimedia.pageviews": len(profile["temas"]),
            "wikimedia.country_top": profile["coleta"]["dias_pais"],
            "gdelt.events": sum("noticias" in t for t in profile["temas"]), "trends.rss": 1}


def minimal_rss(payload: bytes, geo: str) -> bytes:
    """Guarda só termo, faixa e hora. Manchetes, links e fotos são de terceiros e ficam de fora."""
    items = "".join(
        f"<item><title>{escape(row['title'])}</title><approx_traffic>{escape(row['traffic_label'] or '')}</approx_traffic>"
        f"<pubDate>{escape(row['published_at'] or '')}</pubDate></item>" for row in trend_intelligence.parse_rss(payload, geo))
    return f"<rss><channel>{items}</channel></rss>".encode("utf-8")


class Recorder:
    """Um pedido por vez, com teto, intervalo e parada da fonte em recusa. Guarda cada resposta."""

    def __init__(self, limit: int, fetcher=None, rss=None, sleep=time.sleep, clock=time.monotonic):
        self.fetcher = fetcher or SafeWebFetcher(timeout=40, max_bytes=2 * 1024 * 1024)
        self.rss_fetch, self.sleep, self.clock, self.limit = rss or trend_intelligence.fetch_rss, sleep, clock, limit
        self.rows, self.last, self.stopped = [], {}, set()

    def _run(self, url: str, call):
        host = urlsplit(url).hostname
        row = {"url": url, "status": "OK"}
        if host in self.stopped or len(self.rows) >= self.limit:
            row["status"] = "NAO_PEDIDO: fonte parada" if host in self.stopped else "NAO_PEDIDO: teto"
            self.rows.append(row)
            raise ResearchDiscoveryError(row["status"])
        wait = SPACING.get(host, 0.5) - (self.clock() - self.last.get(host, float("-inf")))
        if wait > 0:
            self.sleep(wait)
        row["pedido_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.rows.append(row)
        try:
            result, extra = call()
        except (ValueError, OSError) as exc:
            row["status"] = f"ERRO: {str(exc)[:160]}"
            if re.search(r"HTTP (403|429)", row["status"]):
                self.stopped.add(host)
            raise
        finally:
            self.last[host] = self.clock()
        row.update(extra, tipo=result.content_type, bytes=len(result.data), sha256=sha(result.data),
                   corpo=base64.b64encode(result.data).decode("ascii"))
        return result

    def fetch(self, url: str) -> FetchResult:
        return self._run(url, lambda: (self.fetcher.fetch(url), {}))

    def rss(self, geo: str) -> bytes:
        def call():
            raw = self.rss_fetch(geo)
            return FetchResult("", "application/rss+xml", minimal_rss(raw, geo)), {"sha256_original": sha(raw), "reduzido": True}
        return self._run(f"{trend_intelligence.RSS_URL}?geo={geo}", call).data


class Replay:
    """Devolve as respostas guardadas. Nunca usa a rede."""

    def __init__(self, rows: list[dict]):
        self.rows = {}
        for row in rows:
            if row["status"] == "OK":
                body = base64.b64decode(row["corpo"], validate=True)
                if sha(body) != row["sha256"]:
                    raise ValueError(f"resposta guardada foi alterada: {row['url']}")
                self.rows[row["url"]] = FetchResult(row["url"], row["tipo"], body)

    def fetch(self, url: str) -> FetchResult:
        if url not in self.rows:
            raise ResearchDiscoveryError("sem resposta guardada")
        return self.rows[url]

    def rss(self, geo: str) -> bytes:
        return self.fetch(f"{trend_intelligence.RSS_URL}?geo={geo}").data


def ingest(profile: dict, state: State, source, now: datetime) -> tuple[dict, list]:
    """Mesmo caminho para rede e repetição: usa a coleta e a persistência que já existem."""
    options, geo = profile["coleta"], profile["mercado"]["pais"]
    try:
        titles = resolve_titles(profile, source.fetch(titles_url(profile)).data)
    except (ValueError, OSError, KeyError):
        titles = {theme["id"]: None for theme in profile["temas"]}
    pages = [{"project": options["wikipedia"], "article": title} for title in dict.fromkeys(titles.values()) if title]
    for start in range(0, len(pages), source_ingestion.MAX_WIKI_PAGES):
        source_ingestion.collect(state, sources=["wikimedia.pageviews"], wiki_pages=pages[start:start + source_ingestion.MAX_WIKI_PAGES],
                                 window_days=options["dias_wikipedia"], network_authorized=True, fetcher=source, now=now)
    queries = [theme["noticias"] for theme in profile["temas"] if "noticias" in theme]
    for start in range(0, len(queries), source_ingestion.MAX_QUERIES):
        source_ingestion.collect(state, sources=["gdelt.events"], gdelt_queries=queries[start:start + source_ingestion.MAX_QUERIES],
                                 gdelt_locale=options["idioma_noticias"], gdelt_source_country=geo, window_days=options["dias_noticias"],
                                 network_authorized=True, fetcher=source, now=now)
    source_ingestion.collect(state, sources=["trends.rss"], geos=[geo], network_authorized=True, trend_fetcher=source.rss, now=now)
    snapshots = []
    for day in country_days(profile, now):
        try:
            snapshots.append(pais.convert(source.fetch(pais.build_url(geo, day)).data, country=geo, day=day, captured_at=now))
        except (ValueError, OSError):
            continue
    return titles, snapshots


def summarize(profile: dict, state: State, titles: dict, snapshots: list, rows: list[dict], now: datetime) -> dict:
    """Só fatos por tema, em ordem alfabética. Falta de dado fica nula, nunca zero."""
    options = profile["coleta"]
    with state.conn() as conn:
        stored = [dict(r) for r in conn.execute(
            "SELECT source_id,query,metric,window_start,value,details_json FROM source_ingestion_observations ORDER BY window_start")]
    project = options["wikipedia"]
    listed: dict[str, list] = {}
    for snap in snapshots:
        for row in snap.articles:
            if row.project == project:
                listed.setdefault(row.title, []).append({"dia": snap.day.isoformat(), "posicao": row.provider_rank, "ate": row.views_ceil})
    themes = []
    for theme in sorted(profile["temas"], key=lambda t: t["id"]):
        title, news = titles[theme["id"]], theme.get("noticias")
        views = [(r["window_start"], int(r["value"])) for r in stored if r["source_id"] == "wikimedia.pageviews" and r["query"] == title]
        effective = f"{news} sourcecountry:{source_ingestion.GDELT_SOURCE_COUNTRIES[profile['mercado']['pais']]}" if news else None
        found = [r for r in stored if r["source_id"] == "gdelt.events" and r["query"] == effective]
        months: dict[str, list] = {}
        for day, value in views:
            months.setdefault(day[:7], []).append(value)
        peak = max(views, key=lambda v: v[1]) if views else None
        appearances = listed.get(title, [])
        themes.append({
            "id": theme["id"], "nome": theme["nome"], "artigo": title,
            "wikipedia": {"dias_com_dado": len(views), "dias_pedidos": options["dias_wikipedia"],
                          "mediana_diaria": statistics.median(v for _, v in views), "pico": {"dia": peak[0], "visualizacoes": peak[1]},
                          "mediana_diaria_por_mes": {m: statistics.median(v) for m, v in sorted(months.items())}} if views else None,
            "lista_do_pais": {"dias_na_lista": len(appearances), "dias_coletados": len(snapshots),
                              "melhor_posicao": min((a["posicao"] for a in appearances), default=None),
                              "maior_teto_diario": max((a["ate"] for a in appearances), default=None)} if snapshots and title else None,
            "noticias": {"consulta": effective, "dias_com_dado": sum(r["metric"] == "matching_articles" for r in found),
                         "noticias_com_o_tema": int(sum(r["value"] for r in found if r["metric"] == "matching_articles")),
                         "noticias_monitoradas": int(sum(r["value"] for r in found if r["metric"] == "monitored_articles"))} if found else None,
        })
    words = re.compile("|".join(rf"(?<!\w){re.escape(w)}" for w in options["vocabulario"]), re.IGNORECASE)
    known = set(titles.values())
    trends = [{"termo": r["query"], "faixa": json.loads(r["details_json"])["traffic_label"],
               "publicado": json.loads(r["details_json"])["published_at"], "no_vocabulario": bool(words.search(r["query"]))}
              for r in stored if r["source_id"] == "trends.rss"]
    hosts = {"wikimedia.pageviews": "/per-article/", "wikimedia.country_top": "/top-per-country/", "gdelt.events": "gdeltproject", "trends.rss": "trends.google"}
    coverage = {}
    for name, mark in hosts.items():
        mine = [r for r in rows if mark in r["url"]]
        coverage[name] = {**FONTES[name], "pedidos_previstos": planned_requests(profile)[name],
                          "respostas_ok": sum(r["status"] == "OK" for r in mine),
                          "falhas": sorted({r["status"] for r in mine if r["status"] != "OK"})}
    return {
        "versao": 1, "mercado": profile["id"], "perfil": profile["mercado"], "coletado_em": now.isoformat(timespec="seconds"),
        "aviso": "Fatos por tema, em ordem alfabética. Não é ranking, recomendação nem prova de demanda por vídeo.",
        "cobertura": coverage,
        "temas_sem_artigo": sorted(k for k, v in titles.items() if v is None),
        "temas": themes,
        "descobertos_na_lista_do_pais": [
            {"artigo": title, "dias_na_lista": len(days), "melhor_posicao": min(d["posicao"] for d in days), "maior_teto_diario": max(d["ate"] for d in days)}
            for title, days in sorted(listed.items()) if title not in known and words.search(title)],
        "buscas_em_alta": trends,
    }


def save(folder: Path, profile_text: str, rows: list[dict], summary: dict) -> None:
    folder.mkdir(parents=True, exist_ok=False)  # uma coleta nunca sobrescreve outra
    (folder / "perfil.toml").write_text(profile_text, encoding="utf-8")  # o perfil pode mudar depois; a coleta não
    raw = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode("utf-8")
    (folder / "respostas.jsonl.gz").write_bytes(gzip.compress(raw, 9, mtime=0))
    (folder / "pedidos.json").write_text(json.dumps([{k: v for k, v in r.items() if k != "corpo"} for r in rows], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "sinais.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def replay(name: str, folder: Path, db: Path) -> dict:
    profile = load_market(name, text=(folder / "perfil.toml").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in gzip.decompress((folder / "respostas.jsonl.gz").read_bytes()).decode("utf-8").splitlines()]
    now = datetime.fromisoformat(json.loads((folder / "sinais.json").read_text(encoding="utf-8"))["coletado_em"])
    state = State(db)
    titles, snapshots = ingest(profile, state, Replay(rows), now)
    return summarize(profile, state, titles, snapshots, rows, now)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("acao", choices=("plano", "coletar", "resumir"))
    parser.add_argument("--mercado", required=True)
    parser.add_argument("--data", help="pasta da coleta, AAAA-MM-DD")
    parser.add_argument("--banco", type=Path, help="SQLite de destino em `resumir`; padrão: temporário")
    parser.add_argument("--gravar", action="store_true", help="em `resumir`, regrava sinais.json a partir das respostas")
    parser.add_argument("--confirm-network", action="store_true")
    args = parser.parse_args(argv)
    try:
        profile = load_market(args.mercado)
        plan = planned_requests(profile)
        if sum(plan.values()) > profile["coleta"]["max_pedidos"]:
            raise ValueError("o plano passa do teto de pedidos do perfil")
        if args.acao == "plano":
            print(json.dumps({"mercado": profile["id"], "pedidos": plan, "total": sum(plan.values()), "teto": profile["coleta"]["max_pedidos"], "custo_brl": 0}, ensure_ascii=False, indent=1))
            return 0
        if args.acao == "resumir":
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.data or ""):
                raise ValueError("informe --data AAAA-MM-DD")
            with tempfile.TemporaryDirectory() as tmp:
                print(json.dumps(summary := replay(args.mercado, DATA / args.mercado / args.data, args.banco or Path(tmp) / "e.sqlite3"), ensure_ascii=False, indent=1))
            if args.gravar:
                (DATA / args.mercado / args.data / "sinais.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return 0
        if not args.confirm_network:
            raise ValueError("a coleta real exige --confirm-network")
        now = datetime.now(timezone.utc).replace(microsecond=0)
        folder = DATA / args.mercado / now.date().isoformat()
        if folder.exists():
            raise ValueError("já existe coleta deste mercado hoje; use `resumir`")
        text = (PROFILES / f"{args.mercado}.toml").read_text(encoding="utf-8")
        recorder = Recorder(profile["coleta"]["max_pedidos"])
        with tempfile.TemporaryDirectory() as tmp:
            state = State(Path(tmp) / "e.sqlite3")
            try:
                titles, snapshots = ingest(profile, state, recorder, now)
                summary = summarize(profile, state, titles, snapshots, recorder.rows, now)
            except Exception as exc:  # guarda o que já veio: `resumir` refaz depois da correção, sem novo pedido
                save(folder, text, recorder.rows, {"coletado_em": now.isoformat(timespec="seconds"), "erro": f"{type(exc).__name__}: {str(exc)[:200]}"})
                raise ValueError("coleta guardada, mas o resumo falhou") from exc
        save(folder, text, recorder.rows, summary)
        print(json.dumps(summary["cobertura"], ensure_ascii=False, indent=1))
        return 0 if all(c["respostas_ok"] == c["pedidos_previstos"] for c in summary["cobertura"].values()) else 3
    except (ValueError, OSError, KeyError) as exc:
        print(f"market_signals: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
