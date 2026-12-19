"""Canonical editorial topic registry with exact, ambiguity-safe resolution."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from typing import Any, Mapping

SCHEMA_VERSION = "biblr.topic_registry.v1"
TOPIC_ID = re.compile(r"^[a-z][a-z0-9.-]{2,95}$")
PROFILE_ID = re.compile(r"^[a-z][a-z0-9-]{1,62}$")
LOCALE = re.compile(r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
MARKET = re.compile(r"^[A-Z]{2}$")
STATUSES = {"ACTIVE", "DRAFT", "RETIRED"}


class TopicRegistryError(ValueError):
    """Invalid canonical topic or ambiguous resolution."""


def normalize_alias(value: str) -> str:
    if not isinstance(value, str):
        raise TopicRegistryError("alias deve ser texto")
    return " ".join(unicodedata.normalize("NFC", value.casefold()).split())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def validate_topic(record: Mapping[str, Any]) -> dict[str, Any]:
    required = {"schema_version", "topic_id", "canonical_title", "editorial_profile_id", "status", "aliases"}
    if not isinstance(record, Mapping):
        raise TopicRegistryError("tópico deve ser um objeto")
    missing = required - record.keys()
    if missing:
        raise TopicRegistryError(f"campos ausentes: {', '.join(sorted(missing))}")
    result = dict(record)
    if result["schema_version"] != SCHEMA_VERSION:
        raise TopicRegistryError("schema_version incompatível")
    for field, pattern in (("topic_id", TOPIC_ID), ("editorial_profile_id", PROFILE_ID)):
        value = result[field]
        if not isinstance(value, str) or not pattern.fullmatch(value):
            raise TopicRegistryError(f"{field} inválido")
    if not isinstance(result["canonical_title"], str) or not result["canonical_title"].strip() or len(result["canonical_title"]) > 300:
        raise TopicRegistryError("canonical_title inválido")
    if result["status"] not in STATUSES:
        raise TopicRegistryError("status inválido")
    aliases = result["aliases"]
    if not isinstance(aliases, list) or not aliases:
        raise TopicRegistryError("aliases deve conter ao menos o título canônico ou um alias")
    normalized = set()
    clean_aliases = []
    for alias in aliases:
        if isinstance(alias, str):
            alias = {"value": alias}
        if not isinstance(alias, Mapping) or not isinstance(alias.get("value"), str):
            raise TopicRegistryError("cada alias deve ser texto ou objeto com value")
        value = alias["value"].strip()
        if not value or len(value) > 300:
            raise TopicRegistryError("alias vazio ou acima de 300 caracteres")
        key = normalize_alias(value)
        if not key or key in normalized:
            raise TopicRegistryError("aliases duplicados dentro do mesmo tópico")
        normalized.add(key)
        locale = alias.get("locale")
        market = alias.get("market")
        if locale is not None and (not isinstance(locale, str) or not LOCALE.fullmatch(locale)):
            raise TopicRegistryError("locale deve usar formato language ou language-COUNTRY")
        if market is not None and (not isinstance(market, str) or not MARKET.fullmatch(market)):
            raise TopicRegistryError("market deve usar ISO alpha-2 em maiúsculas")
        disambiguation = alias.get("disambiguation", "")
        if not isinstance(disambiguation, str) or len(disambiguation) > 500:
            raise TopicRegistryError("disambiguation inválida")
        clean_aliases.append({
            "value": value, "normalized": key, "locale": locale,
            "market": market, "disambiguation": disambiguation.strip(),
        })
    canonical_key = normalize_alias(result["canonical_title"])
    if canonical_key not in normalized:
        clean_aliases.insert(0, {
            "value": result["canonical_title"].strip(), "normalized": canonical_key,
            "locale": None, "market": None, "disambiguation": "",
        })
    result["canonical_title"] = result["canonical_title"].strip()
    result["aliases"] = clean_aliases
    notes = result.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 2000:
        raise TopicRegistryError("notes inválido")
    result["notes"] = notes.strip()
    return result


SCHEMA = """
CREATE TABLE IF NOT EXISTS topic_registry_revisions (
    topic_id TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision > 0),
    editorial_profile_id TEXT NOT NULL,
    status TEXT NOT NULL,
    record_json TEXT NOT NULL,
    record_sha256 TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(topic_id, revision)
);
CREATE INDEX IF NOT EXISTS idx_topic_registry_profile
ON topic_registry_revisions(editorial_profile_id, status, topic_id, revision);
CREATE TRIGGER IF NOT EXISTS topic_registry_no_update
BEFORE UPDATE ON topic_registry_revisions
BEGIN SELECT RAISE(ABORT, 'topic registry revisions are append-only'); END;
CREATE TRIGGER IF NOT EXISTS topic_registry_no_delete
BEFORE DELETE ON topic_registry_revisions
BEGIN SELECT RAISE(ABORT, 'topic registry revisions are append-only'); END;
"""


def initialize(state) -> None:
    with state.conn() as conn:
        conn.executescript(SCHEMA)


def register_topic(state, record: Mapping[str, Any]) -> dict[str, Any]:
    clean = validate_topic(record)
    payload = json.dumps(clean, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    initialize(state)
    with state.conn() as conn:
        conn.execute("BEGIN IMMEDIATE")
        latest = conn.execute(
            """SELECT revision, record_sha256 FROM topic_registry_revisions
               WHERE topic_id=? ORDER BY revision DESC LIMIT 1""",
            (clean["topic_id"],),
        ).fetchone()
        if latest and latest["record_sha256"] == digest:
            return {"topic_id": clean["topic_id"], "revision": latest["revision"], "created": False}
        revision = latest["revision"] + 1 if latest else 1
        conn.execute(
            "INSERT INTO topic_registry_revisions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (clean["topic_id"], revision, clean["editorial_profile_id"], clean["status"],
             payload, digest, _now()),
        )
    return {"topic_id": clean["topic_id"], "revision": revision, "created": True}


def _latest(state, *, profile_id: str | None = None, status: str | None = "ACTIVE") -> list[dict[str, Any]]:
    if profile_id is not None and (not isinstance(profile_id, str) or not PROFILE_ID.fullmatch(profile_id)):
        raise TopicRegistryError("editorial_profile_id inválido")
    if status is not None and status not in STATUSES:
        raise TopicRegistryError("status inválido")
    initialize(state)
    with state.conn() as conn:
        rows = conn.execute(
            """SELECT r.* FROM topic_registry_revisions r
               JOIN (SELECT topic_id, MAX(revision) revision
                     FROM topic_registry_revisions GROUP BY topic_id) latest
                 ON latest.topic_id=r.topic_id AND latest.revision=r.revision
               ORDER BY r.topic_id"""
        ).fetchall()
    records = [
        {**json.loads(row["record_json"]), "revision": row["revision"],
         "record_sha256": row["record_sha256"], "recorded_at": row["recorded_at"]}
        for row in rows
    ]
    return [item for item in records
            if (profile_id is None or item["editorial_profile_id"] == profile_id)
            and (status is None or item["status"] == status)]


def list_topics(state, *, profile_id: str | None = None, status: str | None = "ACTIVE") -> list[dict[str, Any]]:
    return _latest(state, profile_id=profile_id, status=status)


def get_topic(state, topic_id: str) -> dict[str, Any] | None:
    if not isinstance(topic_id, str) or not TOPIC_ID.fullmatch(topic_id):
        raise TopicRegistryError("topic_id inválido")
    items = _latest(state, status=None)
    return next((item for item in items if item["topic_id"] == topic_id), None)


def resolve_topic(state, query: str, *, profile_id: str | None = None) -> dict[str, Any]:
    key = normalize_alias(query)
    if not key or len(key) > 300:
        raise TopicRegistryError("consulta vazia ou acima de 300 caracteres")
    matches = []
    for topic in _latest(state, profile_id=profile_id, status="ACTIVE"):
        for alias in topic["aliases"]:
            if alias["normalized"] == key:
                matches.append({
                    "topic_id": topic["topic_id"], "canonical_title": topic["canonical_title"],
                    "editorial_profile_id": topic["editorial_profile_id"],
                    "revision": topic["revision"], "matched_alias": alias["value"],
                    "locale": alias.get("locale"), "market": alias.get("market"),
                    "disambiguation": alias.get("disambiguation", ""),
                })
                break
    if len(matches) == 1:
        return {"status": "MATCHED", "match": matches[0], "matches": matches}
    if len(matches) > 1:
        return {"status": "AMBIGUOUS", "match": None, "matches": matches}
    return {"status": "NOT_FOUND", "match": None, "matches": []}
