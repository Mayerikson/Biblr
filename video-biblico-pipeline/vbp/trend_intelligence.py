"""Trend Intelligence V1: Google Trends RSS snapshots and historical CSV analysis.

The collector uses Google's public Trending Now RSS feed. Historical interest
is imported from user-exported Google Trends CSV files; no undocumented
Explore endpoint, scraper, API key, LLM call, or second database is required.
"""
from __future__ import annotations

import csv
import hashlib
from http.client import HTTPException
import io
import json
import math
import re
import sqlite3
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode, urlsplit

RSS_URL = "https://trends.google.com/trending/rss"
DEFAULT_GEOS = ("BR", "US", "GB", "CA", "AU", "IN", "JP")
MAX_RSS_BYTES = 2_000_000
MAX_CSV_BYTES = 10_000_000
ISO_GEOS = frozenset("""
AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN
BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ
DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL
GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM
JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME
MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP
NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD
SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO
TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
""".split())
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
CREATE TABLE IF NOT EXISTS trend_current (
    geo TEXT PRIMARY KEY,
    snapshot_id TEXT NOT NULL REFERENCES trend_snapshots(snapshot_id),
    observed_at TEXT NOT NULL
);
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
CREATE INDEX IF NOT EXISTS idx_trend_snapshots_market_payload
ON trend_snapshots(geo, payload_sha256);
CREATE INDEX IF NOT EXISTS idx_trend_snapshots_market_time
ON trend_snapshots(geo, fetched_at);
CREATE TABLE IF NOT EXISTS trend_history_verified (
    geo TEXT NOT NULL,
    normalized_term TEXT NOT NULL,
    period TEXT NOT NULL,
    source_sha256 TEXT NOT NULL,
    original_header TEXT NOT NULL,
    qualifier TEXT NOT NULL,
    PRIMARY KEY(geo, normalized_term, period),
    FOREIGN KEY(geo, normalized_term, period) REFERENCES trend_history(geo, normalized_term, period)
);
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
    # Preserve accents, punctuation and non-Latin scripts; canonical forms match.
    return " ".join(unicodedata.normalize("NFC", value.casefold()).split())


def validate_geo(value: str) -> str:
    if not isinstance(value, str) or value.upper() not in ISO_GEOS:
        raise TrendIntelligenceError("código geográfico ISO alpha-2 inválido")
    return value.upper()


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_rss(xml_data: bytes, geo: str) -> list[dict]:
    geo = validate_geo(geo)
    if not isinstance(xml_data, bytes) or not 0 < len(xml_data) <= MAX_RSS_BYTES:
        raise TrendIntelligenceError("resposta RSS vazia, inválida ou acima de 2 MB")
    try:
        xml = xml_data.decode("utf-8-sig")
        if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml, re.IGNORECASE):
            raise TrendIntelligenceError("RSS com declaração XML proibida")
        root = ET.fromstring(xml)
    except (ET.ParseError, UnicodeError) as exc:
        raise TrendIntelligenceError(f"RSS inválido para {geo}") from exc
    channel = next((node for node in root if _local_name(node.tag) == "channel"), None)
    if _local_name(root.tag) != "rss" or channel is None:
        raise TrendIntelligenceError("estrutura RSS inválida")
    items = []
    for node in channel:
        if _local_name(node.tag) != "item":
            continue
        fields = {_local_name(child.tag): child for child in list(node)}
        title = (fields.get("title").text or "").strip() if fields.get("title") is not None else ""
        if not title or len(title) > 500:
            raise TrendIntelligenceError("item RSS com título vazio ou acima de 500 caracteres")
        news = []
        for child in list(node):
            if _local_name(child.tag) != "news_item":
                continue
            news_fields = {_local_name(x.tag): x for x in list(child)}
            def val(key):
                item = news_fields.get(key)
                return (item.text or "").strip() if item is not None else ""
            url = val("news_item_url")
            if not _valid_news_url(url):
                continue
            news.append({
                "title": val("news_item_title"),
                "url": url,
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
    if not items:
        raise TrendIntelligenceError("RSS sem itens")
    return items


def _valid_news_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        return (len(url) <= 2048 and parsed.scheme in {"http", "https"}
                and bool(parsed.hostname) and parsed.username is None)
    except ValueError:
        return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_rss(geo: str, *, timeout: int = 20) -> bytes:
    geo = validate_geo(geo)
    if not 0 < timeout <= 60:
        raise TrendIntelligenceError("timeout RSS deve estar entre 0 e 60 segundos")
    url = f"{RSS_URL}?{urlencode({'geo': geo})}"
    request = urllib.request.Request(
        url, headers={"User-Agent": "Biblr-TrendIntelligence/1.0"}
    )
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=timeout) as response:
            return response.read(MAX_RSS_BYTES + 1)
    except (OSError, HTTPException) as exc:
        raise TrendIntelligenceError(f"falha ao consultar Google Trends {geo}: {type(exc).__name__}") from exc


def initialize(state) -> None:
    with state.conn() as conn:
        conn.executescript(SCHEMA)


def collect(state, geos=DEFAULT_GEOS, *, fetcher: Callable[[str], bytes] | None = None,
            fetched_at: str | None = None) -> dict:
    if not isinstance(geos, (list, tuple)) or not geos:
        raise TrendIntelligenceError("informe ao menos um código geográfico")
    normalized_geos = list(dict.fromkeys(validate_geo(geo) for geo in geos))
    if len(normalized_geos) > 32:
        raise TrendIntelligenceError("limite de 32 mercados por coleta")
    try:
        timestamp = _iso(datetime.fromisoformat(fetched_at)) if fetched_at is not None else _iso()
    except (TypeError, ValueError) as exc:
        raise TrendIntelligenceError("timestamp de coleta inválido") from exc
    initialize(state)
    fetcher = fetcher or fetch_rss
    summary = {"fetched_at": timestamp, "countries": [], "items": 0, "errors": []}
    for geo in normalized_geos:
        try:
            payload = fetcher(geo)
            rows = parse_rss(payload, geo)
            digest = hashlib.sha256(payload).hexdigest()
            with state.conn() as conn:
                conn.execute("BEGIN IMMEDIATE")
                existing = conn.execute(
                    """SELECT snapshot_id FROM trend_snapshots
                       WHERE geo=? AND payload_sha256=? AND item_count>0
                       ORDER BY fetched_at DESC, snapshot_id DESC LIMIT 1""",
                    (geo, digest),
                ).fetchone()
                snapshot_id = existing["snapshot_id"] if existing else hashlib.sha256(
                    f"{geo}|{digest}".encode("utf-8")
                ).hexdigest()[:24]
                if not existing:
                    conn.execute(
                        """INSERT INTO trend_snapshots VALUES (?, ?, ?, ?, ?, ?)""",
                        (snapshot_id, geo, timestamp, f"{RSS_URL}?geo={geo}", len(rows), digest),
                    )
                    conn.executemany(
                        """INSERT INTO trend_items
                        (snapshot_id, geo, title, traffic_label, published_at, news_json, normalized_title)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        [(snapshot_id, geo, row["title"], row["traffic_label"],
                          row["published_at"], json.dumps(row["news"], ensure_ascii=False),
                          row["normalized_title"]) for row in rows],
                    )
                conn.execute(
                    """INSERT INTO trend_current
                       SELECT ?, ?, ? WHERE ? >= COALESCE((
                          SELECT MAX(fetched_at) FROM trend_snapshots WHERE geo=? AND item_count>0
                       ), ?)
                       ON CONFLICT(geo) DO UPDATE SET snapshot_id=excluded.snapshot_id,
                       observed_at=excluded.observed_at
                       WHERE (excluded.observed_at, excluded.snapshot_id) >
                             (trend_current.observed_at, trend_current.snapshot_id)
                         AND excluded.observed_at >= COALESCE((
                              SELECT MAX(s.fetched_at) FROM trend_snapshots s
                              WHERE s.geo=excluded.geo AND s.item_count>0
                         ), excluded.observed_at)""",
                    (geo, snapshot_id, timestamp, timestamp, geo, timestamp),
                )
            summary["countries"].append({"geo": geo, "snapshot_id": snapshot_id,
                                         "items": len(rows), "reused": existing is not None})
            summary["items"] += len(rows)
        except (TrendIntelligenceError, OSError, sqlite3.Error) as exc:
            reason = str(exc) if isinstance(exc, TrendIntelligenceError) else type(exc).__name__
            summary["errors"].append({"geo": geo, "error": reason})
    summary["status"] = "partial" if summary["errors"] and summary["countries"] else (
        "error" if summary["errors"] else "ok"
    )
    return summary


DATE_HEADERS = {"month", "week", "day", "date", "mês", "semana", "dia", "data"}
MARKET_LABELS = {
    "brazil": "BR", "brasil": "BR", "united states": "US", "estados unidos": "US",
    "united kingdom": "GB", "reino unido": "GB", "canada": "CA", "canadá": "CA",
    "australia": "AU", "austrália": "AU", "india": "IN", "índia": "IN",
    "japan": "JP", "japão": "JP", "worldwide": None, "mundo": None,
}


def _parse_period(value: str) -> str:
    value = value.strip()
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        return datetime.strptime(value, "%Y-%m").date().isoformat()[:7]
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
    if re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}", value):
        first, second, _ = [int(part) for part in value.split("/")]
        if first <= 12 and second <= 12 and first != second:
            raise ValueError("data com dia e mês ambíguos; use ISO")
        return datetime.strptime(value, "%d/%m/%Y" if first > 12 else "%m/%d/%Y").date().isoformat()
    if re.fullmatch(r"[A-Za-z]{3} [0-9]{1,2}, [0-9]{4}", value):
        return datetime.strptime(value, "%b %d, %Y").date().isoformat()
    raise ValueError("formato de data inválido")


def _csv_header(raw: str) -> tuple[str, int, list[str]]:
    for index, line in enumerate(io.StringIO(raw, newline=""), start=1):
        if not line.strip() or re.match(r"^\s*\"?(?:category|categoria)\s*:", line, re.I):
            continue
        for delimiter in (",", ";", "\t"):
            try:
                cells = next(csv.reader([line], delimiter=delimiter, strict=True))
            except csv.Error:
                continue
            if len(cells) >= 2 and normalize_term(cells[0]) in DATE_HEADERS:
                return delimiter, index, cells
        break
    raise TrendIntelligenceError("cabeçalho CSV inválido: use Month/Week/Day/Date ou equivalente em português")


def _history_market_suffix(header: str):
    """Return a recognized explicit market suffix, not a guessed geography."""
    match = re.fullmatch(r"(.+):\s*\(([^()]+)\)", header.strip())
    if match:
        label = normalize_term(match[2])
        if label in MARKET_LABELS or label.upper() in ISO_GEOS:
            return match, MARKET_LABELS.get(label, label.upper())
    return None, None


def _history_term(header: str, geo: str) -> str:
    term = header.strip()
    match, market = _history_market_suffix(term)
    if match:
        if market != geo:
            raise TrendIntelligenceError("mercado no cabeçalho diverge de --geo")
        term = match[1].strip()
    if not term or len(term) > 500:
        raise TrendIntelligenceError("termo CSV vazio ou acima de 500 caracteres")
    return term


def parse_history_csv(payload: bytes, geo: str) -> dict:
    """Parse an export without opening SQLite; preserve legacy validation."""
    geo = validate_geo(geo)
    if not isinstance(payload, bytes) or len(payload) > MAX_CSV_BYTES:
        raise TrendIntelligenceError("CSV excede o limite de 10 MB")
    digest = hashlib.sha256(payload).hexdigest()
    try:
        raw = payload.decode("utf-8-sig")
    except UnicodeError as exc:
        raise TrendIntelligenceError("CSV deve usar UTF-8") from exc
    if "\x00" in raw:
        raise TrendIntelligenceError("CSV contém bytes NUL")
    delimiter, offset, header = _csv_header(raw)
    terms = [_history_term(cell, geo) for cell in header[1:]]
    keys = [normalize_term(term) for term in terms]
    if len(terms) > 100 or len(set(keys)) != len(keys):
        raise TrendIntelligenceError("CSV com mais de 100 termos ou cabeçalhos repetidos")
    stream = io.StringIO(raw, newline="")
    category_preamble = []
    for _ in range(offset):
        line = stream.readline().strip()
        if re.match(r'^\s*"?(?:category|categoria)\s*:', line, re.I):
            category_preamble.append(line)
    reader = csv.reader(stream, delimiter=delimiter, strict=True)
    records = {}
    missing = 0
    granularity = None
    periods = set()
    duplicate_period_rows = 0
    try:
        for row in reader:
            line = offset + reader.line_num
            if not row or all(not cell.strip() for cell in row):
                continue
            if len(row) != len(header):
                raise TrendIntelligenceError(f"linha {line}: quantidade incorreta de colunas")
            try:
                period = _parse_period(row[0])
            except ValueError as exc:
                raise TrendIntelligenceError(f"linha {line}: data inválida ou ambígua ({exc})") from exc
            if granularity is None:
                granularity = len(period)
            if granularity != len(period):
                raise TrendIntelligenceError(f"linha {line}: granularidade mista")
            if period in periods:
                duplicate_period_rows += 1
            periods.add(period)
            for column, (term, key, original) in enumerate(zip(terms, keys, header[1:]), start=1):
                value = row[column].strip()
                if value.casefold() in {"", "-", "na", "n/a", "null"}:
                    missing += 1
                    continue
                qualifier = "below_one" if value == "<1" else "exact"
                if qualifier == "below_one":
                    number = 0.5  # midpoint of the reported interval, never stored as zero
                else:
                    if not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", value):
                        raise TrendIntelligenceError(f"linha {line}, coluna {column + 1}: índice inválido")
                    number = float(value.replace(",", "."))
                    if not 0 <= number <= 100:
                        raise TrendIntelligenceError(f"linha {line}, coluna {column + 1}: índice fora de 0–100")
                key_period = (key, period)
                observation = (term, number, original, qualifier)
                if key_period in records and records[key_period] != observation:
                    raise TrendIntelligenceError(f"linha {line}: observações conflitantes para o mesmo período")
                records[key_period] = observation
                if len(records) > 250_000:
                    raise TrendIntelligenceError("CSV excede o limite de 250 mil observações")
    except csv.Error as exc:
        raise TrendIntelligenceError(f"linha {offset + reader.line_num}: CSV malformado") from exc
    if not records:
        raise TrendIntelligenceError("nenhuma observação válida no CSV")

    return {"terms": terms, "records": records, "missing": missing,
            "header": normalize_term(header[0]), "sha256": digest,
            "header_markets": [_history_market_suffix(cell)[1] for cell in header[1:]],
            "category_preamble": category_preamble, "periods": sorted(periods),
            "duplicate_period_rows": duplicate_period_rows}


def import_history_csv(state, path: Path, *, geo: str = "BR") -> dict:
    """Validate the full export and atomically append observations."""
    geo = validate_geo(geo)
    path = Path(path)
    with path.open("rb") as source:
        parsed = parse_history_csv(source.read(MAX_CSV_BYTES + 1), geo)
    terms, records, missing, digest = (parsed[key] for key in ("terms", "records", "missing", "sha256"))
    initialize(state)
    imported_at = _iso()
    changed = 0
    verified = 0
    with state.conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for (key, period), (term, number, original, qualifier) in records.items():
            prior = conn.execute(
                """SELECT h.interest, h.term, v.qualifier FROM trend_history h
                   LEFT JOIN trend_history_verified v USING (geo, normalized_term, period)
                   WHERE h.geo=? AND h.normalized_term=? AND h.period=?""",
                (geo, key, period),
            ).fetchone()
            if prior and (normalize_term(prior["term"]) != key or prior["interest"] != number
                          or prior["qualifier"] not in (None, qualifier)):
                raise TrendIntelligenceError(f"conflito com observação existente em {period}; importação revertida")
            if not prior:
                conn.execute("INSERT INTO trend_history VALUES (?, ?, ?, ?, ?, ?)",
                             (geo, term, key, period, number, imported_at))
                changed += 1
            verified += conn.execute(
                "INSERT OR IGNORE INTO trend_history_verified VALUES (?, ?, ?, ?, ?, ?)",
                (geo, key, period, digest, original, qualifier),
            ).rowcount
    periods = [period for _, period in records]
    return {
        "status": "ok", "geo": geo, "terms": len(terms), "observations": len(records),
        "inserted": changed, "verified": verified, "missing_cells": missing,
        "below_one": sum(row[3] == "below_one" for row in records.values()),
        "first_period": min(periods), "last_period": max(periods),
        "source_file": path.name, "source_sha256": digest,
    }


def _seasonality(observations: list[dict], target: str) -> tuple[dict, float]:
    # Exports have independent 0–100 scales. Describe each series separately.
    slices = defaultdict(list)
    for row in observations:
        if row["period"][:7] < target and row["period"][5:7] == target[5:7]:
            slices[(row["geo"], row["source_sha256"])].append(row)
    series = []
    years = set()
    strength = 0
    for (geo, digest), rows in sorted(slices.items()):
        by_year = defaultdict(list)
        for row in rows:
            by_year[row["period"][:4]].append(row)
        means = [sum(row["interest"] for row in entries) / len(entries) for entries in by_year.values()]
        years.update(by_year)
        sufficient = len(means) >= 3 and all(
            any(len(row["period"]) == 7 for row in entries) for entries in by_year.values()
        )
        if sufficient:
            strength = max(strength, sum(mean > 0 for mean in means) / len(means))
        series.append({"geo": geo, "source_sha256": digest, "years_observed": sorted(by_year),
                       "observations": len(rows), "average_interest": round(sum(means) / len(means), 2),
                       "below_one_observations": sum(row["qualifier"] == "below_one" for row in rows),
                       "sufficient": sufficient})
    return {
        "target_month": target, "average_interest": series[0]["average_interest"] if len(series) == 1 else None,
        "years_observed": sorted(years), "years_covered": len(years), "available": bool(series),
        "coverage_status": "sufficient" if any(row["sufficient"] for row in series) else (
            "insufficient" if series else "missing"
        ),
        "series": series,
    }, 30 * strength


def report(state, *, target_month: str = "2027-01", limit: int = 10) -> dict:
    try:
        valid_month = isinstance(target_month, str) and _parse_period(target_month) == target_month and len(target_month) == 7
    except ValueError:
        valid_month = False
    if not valid_month:
        raise TrendIntelligenceError("target_month deve usar YYYY-MM")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise TrendIntelligenceError("limit deve estar entre 1 e 100")
    initialize(state)
    with state.conn() as conn:
        conn.execute("BEGIN")
        snapshots = [dict(row) for row in conn.execute(
            """SELECT s.*, COALESCE(c.observed_at, s.fetched_at) AS observed_at
               FROM trend_snapshots s LEFT JOIN trend_current c ON c.geo=s.geo
               WHERE s.item_count > 0 AND s.snapshot_id=COALESCE(c.snapshot_id, (
                    SELECT snapshot_id FROM trend_snapshots latest
                    WHERE latest.geo=s.geo AND latest.item_count>0
                    ORDER BY fetched_at DESC, snapshot_id DESC LIMIT 1
               ))
               ORDER BY s.geo"""
        )]
        current = []
        for snapshot in snapshots:
            rows = conn.execute(
                "SELECT * FROM trend_items WHERE snapshot_id=? ORDER BY id", (snapshot["snapshot_id"],)
            ).fetchall()
            if len(rows) != snapshot["item_count"] or any(row["geo"] != snapshot["geo"] for row in rows):
                raise TrendIntelligenceError("snapshot inconsistente com seus itens")
            current.extend((row, snapshot) for row in rows)
        history = [dict(row) for row in conn.execute(
            """SELECT h.*, v.source_sha256, v.original_header, v.qualifier
               FROM trend_history h JOIN trend_history_verified v USING (geo, normalized_term, period)
               ORDER BY h.geo, h.normalized_term, h.period"""
        )]
        history_count = conn.execute("SELECT COUNT(*) FROM trend_history").fetchone()[0]
        snapshot_count = conn.execute("SELECT COUNT(*) FROM trend_snapshots").fetchone()[0]

    history_by_term = defaultdict(list)
    for row in history:
        try:
            valid = (_parse_period(row["period"]) == row["period"]
                     and math.isfinite(row["interest"]) and 0 <= row["interest"] <= 100)
        except (ValueError, TypeError):
            valid = False
        if not valid:
            raise TrendIntelligenceError("histórico verificado contém observação inconsistente")
        history_by_term[row["normalized_term"]].append(row)

    grouped = {}
    for row, snapshot in current:
        key = normalize_term(row["title"])
        item = grouped.setdefault(key, {"titles": set(), "markets": {}, "news": {}})
        item["titles"].add(row["title"])
        market = item["markets"].setdefault(row["geo"], {"snapshot_id": snapshot["snapshot_id"],
                                                       "observed_at": snapshot["observed_at"], "traffic_labels": set()})
        if row["traffic_label"]:
            market["traffic_labels"].add(row["traffic_label"])
        try:
            news = json.loads(row["news_json"])
        except (TypeError, ValueError) as exc:
            raise TrendIntelligenceError("notícias de snapshot inválidas") from exc
        if not isinstance(news, list) or any(not isinstance(n, dict) for n in news):
            raise TrendIntelligenceError("notícias de snapshot inválidas")
        for entry in news:
            url = entry.get("url")
            if isinstance(url, str) and _valid_news_url(url):
                parsed = urlsplit(url)
                identity = (parsed.hostname, parsed.path.rstrip("/"))
                item["news"].setdefault(identity, entry)

    candidates = []
    for key, item in grouped.items():
        countries = sorted(item["markets"])
        brazil = "BR" in countries
        international_count = len(countries) - int(brazil)
        international = international_count > 0
        seasonal, season_points = _seasonality(
            [row for row in history_by_term[key] if row["geo"] in item["markets"]], target_month
        )
        components = {
            "international_breadth_max_40": 10 * min(4, max(0, international_count - 1)),
            "brazil_and_international_max_20": 20 if brazil and international else 0,
            "historical_recurrence_max_30": round(season_points, 2),
            "distinct_news_max_10": 2 * min(5, len(item["news"])),
        }
        signals = {geo: {**signal, "traffic_labels": sorted(signal["traffic_labels"])}
                   for geo, signal in item["markets"].items()}
        candidates.append({
            "topic": min(item["titles"]), "original_titles": sorted(item["titles"]),
            "score": round(sum(components.values()), 2),
            "score_type": "preliminary_signal_score_not_audience_forecast",
            "countries": countries, "present_in_brazil": brazil, "international_signal": international,
            "traffic_labels": sorted({label for signal in signals.values() for label in signal["traffic_labels"]}),
            "market_signals": signals, "news": list(item["news"].values())[:10],
            "seasonality": seasonal, "score_components": components, "editorial_review_required": True,
            "trend_snapshot_at": max(signal["observed_at"] for signal in signals.values()),
        })
    candidates.sort(key=lambda row: (-row["score"], normalize_term(row["topic"]), row["topic"]))
    periods = sorted({row["period"] for row in history})
    market_periods = defaultdict(set)
    for observation in history:
        market_periods[observation["geo"]].add(observation["period"])
    return {
        "report_version": 2, "generated_at": _iso(), "target_month": target_month,
        "status": "ok" if snapshots else "no_data",
        "markets": [row["geo"] for row in snapshots], "snapshots_used": snapshots,
        "historical_data_is_user_imported": True, "snapshots_collected": snapshot_count,
        "history_observations": len(history), "legacy_history_unverified": history_count - len(history),
        "history_coverage": {"first_period": periods[0] if periods else None,
                             "last_period": periods[-1] if periods else None,
                             "markets": sorted(market_periods), "distinct_periods": len(periods),
                             "by_market": {
                                 geo: {"first_period": min(values), "last_period": max(values),
                                       "distinct_periods": len(values)}
                                 for geo, values in sorted(market_periods.items())
                             }},
        "candidate_count": len(candidates), "candidates": candidates[:limit],
        "limitations": [
            "RSS é uma lista limitada por mercado; ausência não equivale a interesse zero.",
            "Tráfego do RSS é aproximado e exibido sem pesos. Os mercados podem ter coletas em momentos diferentes.",
            "Histórico é índice relativo por exportação, sem comparação de magnitude entre escalas.",
            "Recorrência exige pelo menos três anos mensais no mesmo mercado e arquivo; amostras diárias ou semanais são descritivas.",
            "A pontuação é preliminar e requer revisão editorial; não prevê visualizações.",
        ],
    }


def status(state) -> dict:
    initialize(state)
    with state.conn() as conn:
        snapshots = conn.execute("SELECT COUNT(*) FROM trend_snapshots").fetchone()[0]
        items = conn.execute("SELECT COUNT(*) FROM trend_items").fetchone()[0]
        history = conn.execute("SELECT COUNT(*) FROM trend_history").fetchone()[0]
        geos = [r["geo"] for r in conn.execute(
            "SELECT DISTINCT geo FROM trend_snapshots WHERE item_count>0 ORDER BY geo"
        )]
    return {"snapshots": snapshots, "live_items": items, "historical_observations": history, "countries_collected": geos}

def classify_verified_history(state, *, term, geo, as_of_month):
    """Classify verified monthly history without mixing export scales."""
    from .temporal_classification import classify_temporal

    geo = validate_geo(geo)

    if not isinstance(term, str) or not normalize_term(term):
        raise TrendIntelligenceError("Invalid term")

    if (
        not isinstance(as_of_month, str)
        or len(as_of_month) != 7
        or _parse_period(as_of_month) != as_of_month
    ):
        raise TrendIntelligenceError("Expected YYYY-MM")

    initialize(state)

    with state.conn() as conn:
        rows = [
            dict(row)
            for row in conn.execute(
                """
                SELECT h.period, h.interest,
                       v.source_sha256, v.original_header,
                       v.qualifier
                FROM trend_history h
                JOIN trend_history_verified v
                USING (geo, normalized_term, period)
                WHERE h.geo = ?
                  AND h.normalized_term = ?
                  AND substr(h.period, 1, 7) < ?
                ORDER BY h.period
                """,
                (geo, normalize_term(term), as_of_month),
            )
        ]

    groups = defaultdict(list)

    for row in rows:
        digest = row["source_sha256"]

        if not isinstance(digest, str) or not re.fullmatch(
            r"[a-f0-9]{64}", digest
        ):
            raise TrendIntelligenceError("Invalid source digest")

        groups[(digest, row["original_header"])].append(row)

    series = []

    for (digest, header), observations in sorted(groups.items()):
        monthly = [
            row for row in observations
            if len(row["period"]) == 7
        ]

        market_match, header_market = _history_market_suffix(header)

        reason = None

        if market_match is None or header_market != geo:
            reason = "MARKET_NOT_VERIFIED"
        elif len(monthly) != len(observations):
            reason = "UNSUPPORTED_GRANULARITY"
        elif any(row["qualifier"] != "exact" for row in monthly):
            reason = "CENSORED_OR_UNKNOWN_VALUES"
        elif any(
            not math.isfinite(row["interest"])
            or not 0 <= row["interest"] <= 100
            for row in monthly
        ):
            reason = "INVALID_INTEREST"

        if reason:
            series.append({
                "source_id": digest,
                "status": "INSUFFICIENT_DATA",
                "reason": reason,
                "classifications": [],
            })
            continue

        result = classify_temporal(
            [(row["period"], row["interest"]) for row in monthly],
            source_id=digest,
            market=geo,
            term=term,
        )

        result["first_period"] = monthly[0]["period"]
        result["last_period"] = monthly[-1]["period"]

        year, month = map(int, as_of_month.split("-"))
        previous_month = (
            f"{year - 1:04d}-12"
            if month == 1
            else f"{year:04d}-{month - 1:02d}"
        )

        if result["last_period"] != previous_month:
            result["status"] = "INSUFFICIENT_DATA"
            result["reason"] = "STALE_HISTORY"
            result["classifications"] = []

        series.append(result)

    return {
        "schema_version": "biblr.temporal_review.v1",
        "term": term,
        "market": geo,
        "as_of_month": as_of_month,
        "status": (
            "ASSESSABLE"
            if any(s["status"] == "ASSESSABLE" for s in series)
            else "INSUFFICIENT_DATA"
        ),
        "series": series,
        "series_combined": False,
        "predicted_views": None,
        "recommendation": None,
    }
