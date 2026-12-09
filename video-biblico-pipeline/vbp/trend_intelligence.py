"""Trend Intelligence V1: Google Trends RSS snapshots and historical CSV analysis.

The collector uses Google's public Trending Now RSS feed. Historical interest
is imported from user-exported Google Trends CSV files; no undocumented
Explore endpoint, scraper, API key, LLM call, or second database is required.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode

RSS_URL = "https://trends.google.com/trending/rss"
DEFAULT_GEOS = ("BR", "US", "GB", "CA", "AU", "IN", "JP")
SCHEMA = """
CREATE TABLE IF NOT EXISTS trend_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    geo TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    source_url TEXT NOT NULL,
    item_count INTEGER NOT NULL,
    payload_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trend_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_id TEXT NOT NULL,
    geo TEXT NOT NULL,
    title TEXT NOT NULL,
    traffic_label TEXT,
    published_at TEXT,
    news_json TEXT NOT NULL,
    normalized_title TEXT NOT NULL,
    FOREIGN KEY(snapshot_id) REFERENCES trend_snapshots(snapshot_id)
);
CREATE INDEX IF NOT EXISTS idx_trend_items_title
ON trend_items(normalized_title);
CREATE INDEX IF NOT EXISTS idx_trend_items_geo
ON trend_items(geo);
CREATE TABLE IF NOT EXISTS trend_history (
    geo TEXT NOT NULL,
    term TEXT NOT NULL,
    normalized_term TEXT NOT NULL,
    period TEXT NOT NULL,
    interest REAL NOT NULL,
    imported_at TEXT NOT NULL,
    PRIMARY KEY(geo, normalized_term, period)
);
CREATE INDEX IF NOT EXISTS idx_trend_history_term
ON trend_history(normalized_term, period);
"""


class TrendIntelligenceError(ValueError):
    """Invalid Trend Intelligence input or source data."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    value = value or _now()
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def normalize_term(value: str) -> str:
    import unicodedata
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_rss(xml_data: bytes, geo: str) -> list[dict]:
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise TrendIntelligenceError(f"RSS inválido para {geo}: {exc}") from exc
    items = []
    for node in root.iter():
        if _local_name(node.tag) != "item":
            continue
        fields = {_local_name(child.tag): child for child in list(node)}
        title = (fields.get("title").text or "").strip() if fields.get("title") is not None else ""
        if not title:
            continue
        news = []
        for child in list(node):
            if _local_name(child.tag) != "news_item":
                continue
            news_fields = {_local_name(x.tag): x for x in list(child)}
            def val(key):
                item = news_fields.get(key)
                return (item.text or "").strip() if item is not None else ""
            news.append({
                "title": val("news_item_title"),
                "url": val("news_item_url"),
                "source": val("news_item_source"),
            })
        pub = fields.get("pubDate")
        items.append({
            "geo": geo,
            "title": title,
            "traffic_label": (
                (fields.get("approx_traffic").text or "").strip()
                if fields.get("approx_traffic") is not None else None
            ),
            "published_at": (pub.text or "").strip() if pub is not None else None,
            "news": news,
            "normalized_title": normalize_term(title),
        })
    return items


def fetch_rss(geo: str, *, timeout: int = 20) -> bytes:
    url = f"{RSS_URL}?{urlencode({'geo': geo})}"
    request = urllib.request.Request(
        url, headers={"User-Agent": "Biblr-TrendIntelligence/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(2_000_001)
    except Exception as exc:
        raise TrendIntelligenceError(f"falha ao consultar Google Trends {geo}: {exc}") from exc


def initialize(state) -> None:
    with state.conn() as conn:
        conn.executescript(SCHEMA)


def collect(state, geos=DEFAULT_GEOS, *, fetcher: Callable[[str], bytes] | None = None,
            fetched_at: str | None = None) -> dict:
    if not isinstance(geos, (list, tuple)) or not geos:
        raise TrendIntelligenceError("informe ao menos um código geográfico")
    normalized_geos = []
    for geo in geos:
        if not isinstance(geo, str) or not re.fullmatch(r"[A-Za-z]{2}", geo):
            raise TrendIntelligenceError(f"código geográfico inválido: {geo!r}")
        code = geo.upper()
        if code not in normalized_geos:
            normalized_geos.append(code)
    initialize(state)
    fetcher = fetcher or fetch_rss
    timestamp = fetched_at or _iso()
    summary = {"fetched_at": timestamp, "countries": [], "items": 0, "errors": []}
    with state.conn() as conn:
        for geo in normalized_geos:
            try:
                payload = fetcher(geo)
                if not isinstance(payload, bytes) or len(payload) > 2_000_000:
                    raise TrendIntelligenceError("resposta RSS inválida ou acima de 2 MB")
                rows = parse_rss(payload, geo)
                digest = hashlib.sha256(payload).hexdigest()
                snapshot_id = hashlib.sha256(
                    f"{geo}|{timestamp}|{digest}".encode("utf-8")
                ).hexdigest()[:24]
                inserted = conn.execute(
                    """INSERT OR IGNORE INTO trend_snapshots
                    (snapshot_id, geo, fetched_at, source_url, item_count, payload_sha256)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (snapshot_id, geo, timestamp, f"{RSS_URL}?geo={geo}", len(rows), digest),
                ).rowcount
                if inserted:
                    conn.executemany(
                        """INSERT INTO trend_items
                        (snapshot_id, geo, title, traffic_label, published_at, news_json, normalized_title)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        [(snapshot_id, geo, row["title"], row["traffic_label"],
                          row["published_at"], json.dumps(row["news"], ensure_ascii=False),
                          row["normalized_title"]) for row in rows],
                    )
                summary["countries"].append({"geo": geo, "snapshot_id": snapshot_id, "items": len(rows)})
                summary["items"] += len(rows)
            except Exception as exc:
                summary["errors"].append({"geo": geo, "error": str(exc)})
    summary["status"] = "partial" if summary["errors"] and summary["countries"] else (
        "error" if summary["errors"] else "ok"
    )
    return summary


def _parse_period(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%Y-%m", "%m/%d/%Y", "%d/%m/%Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()[:7]
        except ValueError:
            pass
    return None


def import_history_csv(state, path: Path, *, geo: str = "BR") -> dict:
    """Import a Google Trends CSV export (date column + one or more term columns)."""
    if not isinstance(geo, str) or not re.fullmatch(r"[A-Za-z]{2}", geo):
        raise TrendIntelligenceError("geo deve ser um código de duas letras")
    path = Path(path)
    if not path.is_file():
        raise TrendIntelligenceError(f"arquivo não encontrado: {path}")
    if path.stat().st_size > 10_000_000:
        raise TrendIntelligenceError("CSV excede o limite de 10 MB")
    raw = path.read_text(encoding="utf-8-sig")
    sample = raw[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(raw), dialect)
    rows = list(reader)
    first_data_index = next((i for i, row in enumerate(rows)
                             if row and _parse_period(row[0]) is not None), None)
    if first_data_index is None or first_data_index == 0:
        raise TrendIntelligenceError("não encontrei cabeçalho e linhas de data no CSV exportado pelo Google Trends")
    header_index = first_data_index - 1
    header = rows[header_index]
    if len(header) < 2 or _parse_period(header[0]) is not None:
        raise TrendIntelligenceError("CSV precisa conter cabeçalho de data e ao menos um termo")
    terms = [cell.strip() for cell in header[1:]]
    imported_at = _iso()
    records = []
    for row in rows[first_data_index:]:
        if len(row) < 2:
            continue
        period = _parse_period(row[0])
        if not period:
            continue
        for index, term in enumerate(terms, start=1):
            if not term or index >= len(row):
                continue
            value = row[index].strip().replace(",", ".")
            if value in ("", "<1", "0", "0.0"):
                number = 0.0
            else:
                try:
                    number = float(value)
                except ValueError:
                    continue
            if not 0 <= number <= 100:
                raise TrendIntelligenceError(f"índice fora de 0–100 em {period}: {value}")
            records.append((geo.upper(), term, normalize_term(term), period, number, imported_at))
    if not records:
        raise TrendIntelligenceError("nenhuma observação válida encontrada no CSV")
    initialize(state)
    with state.conn() as conn:
        conn.executemany(
            """INSERT INTO trend_history
            (geo, term, normalized_term, period, interest, imported_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(geo, normalized_term, period) DO UPDATE SET
              term=excluded.term, interest=excluded.interest, imported_at=excluded.imported_at""",
            records,
        )
    periods = [record[3] for record in records]
    return {
        "status": "ok", "geo": geo.upper(), "terms": len(set(r[2] for r in records)),
        "observations": len(records), "first_period": min(periods),
        "last_period": max(periods), "source_file": path.name,
    }


def _traffic_score(label: str | None) -> float:
    if not label:
        return 0.0
    match = re.search(r"([\d,.]+)\s*([KMB]?)", label.upper())
    if not match:
        return 0.0
    try:
        value = float(match.group(1).replace(",", ""))
    except ValueError:
        return 0.0
    value *= {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(match.group(2), 1)
    return min(25.0, max(0.0, math.log10(max(value, 1)) * 5))


def report(state, *, target_month: str = "2027-01", limit: int = 10) -> dict:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", target_month):
        raise TrendIntelligenceError("target_month deve usar YYYY-MM")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise TrendIntelligenceError("limit deve estar entre 1 e 100")
    initialize(state)
    month_number = int(target_month[5:7])
    with state.conn() as conn:
        current = conn.execute(
            """SELECT ti.*, ts.fetched_at FROM trend_items ti
            JOIN trend_snapshots ts USING(snapshot_id)
            WHERE ts.fetched_at = (
              SELECT MAX(ts2.fetched_at) FROM trend_snapshots ts2 WHERE ts2.geo=ti.geo
            )
            ORDER BY ts.fetched_at DESC, ti.id DESC"""
        ).fetchall()
        history = conn.execute(
            """SELECT normalized_term, term, geo, period, interest
            FROM trend_history"""
        ).fetchall()
        snapshot_count = conn.execute("SELECT COUNT(*) FROM trend_snapshots").fetchone()[0]
    history_by_term = defaultdict(list)
    for row in history:
        history_by_term[row["normalized_term"]].append(dict(row))
    grouped = {}
    for row in current:
        key = row["normalized_title"]
        item = grouped.setdefault(key, {
            "topic": row["title"], "countries": set(), "traffic": [],
            "news": [], "latest": row["fetched_at"],
        })
        item["countries"].add(row["geo"])
        if row["traffic_label"]:
            item["traffic"].append(row["traffic_label"])
        try:
            item["news"].extend(json.loads(row["news_json"]))
        except (TypeError, json.JSONDecodeError):
            pass
    candidates = []
    for key, item in grouped.items():
        observations = history_by_term.get(key, [])
        seasonal = [r for r in observations if int(r["period"][5:7]) == month_number]
        years = sorted({r["period"][:4] for r in seasonal})
        seasonal_avg = (sum(r["interest"] for r in seasonal) / len(seasonal)) if seasonal else None
        live_score = max((_traffic_score(label) for label in item["traffic"]), default=0.0)
        geo_score = min(20.0, 5.0 + max(0, len(item["countries"]) - 1) * 5.0)
        season_score = (seasonal_avg / 100 * 20) if seasonal_avg is not None else 0.0
        recurrence_score = min(10.0, len(years) / 15 * 10)
        news_score = min(10.0, len({n.get("url") for n in item["news"] if n.get("url")}) * 3.0)
        source_score = 10.0 if item["news"] else 0.0
        score = round(live_score + geo_score + season_score + recurrence_score + news_score + source_score, 2)
        candidates.append({
            "topic": item["topic"], "score": score,
            "score_type": "preliminary_signal_score_not_audience_forecast",
            "countries": sorted(item["countries"]),
            "present_in_brazil": "BR" in item["countries"],
            "international_signal": any(g != "BR" for g in item["countries"]),
            "traffic_labels": sorted(set(item["traffic"])),
            "news": item["news"][:10],
            "seasonality": {
                "target_month": target_month, "average_interest": round(seasonal_avg, 2) if seasonal_avg is not None else None,
                "years_observed": years, "years_covered": len(years),
                "available": bool(seasonal),
            },
            "score_components": {
                "traffic_proxy_max_25": round(live_score, 2),
                "cross_country_max_20": round(geo_score, 2),
                "target_month_history_max_20": round(season_score, 2),
                "recurrence_max_10": round(recurrence_score, 2),
                "news_links_max_10": round(news_score, 2),
                "news_presence_max_10": round(source_score, 2),
            },
            "editorial_review_required": True,
            "trend_snapshot_at": item["latest"],
        })
    candidates.sort(key=lambda x: (x["score"], len(x["countries"]), len(x["news"])), reverse=True)
    return {
        "report_version": 1, "generated_at": _iso(), "target_month": target_month,
        "markets": ["BR", "US", "GB", "CA", "AU", "IN", "JP"],
        "historical_window_requested_years": 15,
        "historical_data_is_user_imported": True,
        "snapshots_collected": snapshot_count,
        "history_observations": len(history),
        "history_coverage": {
            "first_period": min((r["period"] for r in history), default=None),
            "last_period": max((r["period"] for r in history), default=None),
        },
        "candidate_count": len(candidates),
        "candidates": candidates[:limit],
        "limitations": [
            "Google Trends RSS fornece tendências atuais e tráfego aproximado, não série histórica nem crescimento percentual.",
            "Sazonalidade só é calculada para termos presentes no CSV histórico importado.",
            "O índice Google Trends é relativo (0–100), não volume absoluto de buscas.",
            "A pontuação ordena sinais disponíveis; não prevê visualizações nem substitui avaliação editorial.",
            "O RSS apresenta um conjunto limitado de tendências por país; ausência não significa ausência de interesse.",
        ],
    }


def status(state) -> dict:
    initialize(state)
    with state.conn() as conn:
        snapshots = conn.execute("SELECT COUNT(*) FROM trend_snapshots").fetchone()[0]
        items = conn.execute("SELECT COUNT(*) FROM trend_items").fetchone()[0]
        history = conn.execute("SELECT COUNT(*) FROM trend_history").fetchone()[0]
        geos = [r["geo"] for r in conn.execute("SELECT DISTINCT geo FROM trend_snapshots ORDER BY geo")]
    return {"snapshots": snapshots, "live_items": items, "historical_observations": history, "countries_collected": geos}
