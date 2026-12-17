"""Governed, exact-match translation memory for Biblr.

Only explicitly human-reviewed pairs are stored as reusable translations.
No fuzzy matching, provider calls, automatic approval, or publication occurs.
"""
from __future__ import annotations

import hashlib
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .editorial_profiles import EditorialProfileError, load_profile
from .localization import LANGUAGES, TARGET_LANGUAGES, SAFE_ID


SCHEMA_VERSION = 1
MAX_TEXT_LENGTH = 50_000


class TranslationMemoryError(ValueError):
    """Invalid or conflicting translation-memory operation."""


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split()).casefold()


def _digest(text: str) -> str:
    return hashlib.sha256(_normalize(text).encode("utf-8")).hexdigest()


def _validate_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_TEXT_LENGTH:
        raise TranslationMemoryError(f"{field} deve ser texto não vazio de até {MAX_TEXT_LENGTH} caracteres")
    return value.strip()


def _validate_scope(profile_id: str, source_language: str, target_language: str) -> None:
    if not isinstance(profile_id, str) or not SAFE_ID.fullmatch(profile_id):
        raise TranslationMemoryError("editorial_profile_id inválido")
    try:
        profile = load_profile(profile_id, require_active=True)
    except EditorialProfileError as exc:
        raise TranslationMemoryError(str(exc)) from exc
    if source_language not in LANGUAGES or LANGUAGES[source_language]["role"] != "source":
        raise TranslationMemoryError("source_language não suportado")
    if profile.language != source_language:
        raise TranslationMemoryError("source_language diverge do idioma do perfil editorial")
    if target_language not in TARGET_LANGUAGES:
        raise TranslationMemoryError("target_language não suportado")


def _connect(database: Path) -> sqlite3.Connection:
    database = Path(database)
    database.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version not in (0, SCHEMA_VERSION):
        conn.close()
        raise TranslationMemoryError(f"versão de banco incompatível: {version}")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS translation_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            editorial_profile_id TEXT NOT NULL,
            source_language TEXT NOT NULL,
            target_language TEXT NOT NULL,
            source_text TEXT NOT NULL,
            normalized_source TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            translated_text TEXT NOT NULL,
            reviewer TEXT NOT NULL,
            evidence_reference TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status='APPROVED'),
            created_at TEXT NOT NULL,
            UNIQUE(editorial_profile_id, source_language, target_language, source_sha256)
        );
    """)
    conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
    return conn


def add_entry(
    database: Path,
    *,
    editorial_profile_id: str,
    source_language: str,
    target_language: str,
    source_text: str,
    translated_text: str,
    reviewer: str,
    evidence_reference: str,
) -> dict:
    """Persist a human-approved exact translation pair with immutable provenance."""
    _validate_scope(editorial_profile_id, source_language, target_language)
    source = _validate_text(source_text, "source_text")
    translated = _validate_text(translated_text, "translated_text")
    reviewer = _validate_text(reviewer, "reviewer")
    evidence = _validate_text(evidence_reference, "evidence_reference")
    if len(reviewer) > 200 or len(evidence) > 2000:
        raise TranslationMemoryError("reviewer/evidence_reference excede o limite")
    digest = _digest(source)
    normalized = _normalize(source)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    with _connect(database) as conn:
        existing = conn.execute(
            """SELECT * FROM translation_memory
               WHERE editorial_profile_id=? AND source_language=? AND target_language=?
               AND source_sha256=?""",
            (editorial_profile_id, source_language, target_language, digest),
        ).fetchone()
        if existing:
            if existing["translated_text"] != translated:
                raise TranslationMemoryError("já existe tradução aprovada diferente para este segmento; revisão explícita necessária")
            return {"status": "already_exists", "entry_id": existing["id"], "source_sha256": digest}
        cursor = conn.execute(
            """INSERT INTO translation_memory
               (editorial_profile_id, source_language, target_language, source_text,
                normalized_source, source_sha256, translated_text, reviewer,
                evidence_reference, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'APPROVED', ?)""",
            (editorial_profile_id, source_language, target_language, source,
             normalized, digest, translated, reviewer, evidence, now),
        )
        return {
            "status": "stored",
            "entry_id": cursor.lastrowid,
            "source_sha256": digest,
            "review_status": "APPROVED_BY_NAMED_REVIEWER",
            "release_authorized": False,
        }


def lookup(
    database: Path,
    *,
    editorial_profile_id: str,
    source_language: str,
    target_language: str,
    source_text: str,
) -> dict:
    """Return only an exact normalized match in the same editorial/locale scope."""
    _validate_scope(editorial_profile_id, source_language, target_language)
    source = _validate_text(source_text, "source_text")
    with _connect(database) as conn:
        row = conn.execute(
            """SELECT id, translated_text, reviewer, evidence_reference, source_sha256, created_at
               FROM translation_memory
               WHERE editorial_profile_id=? AND source_language=? AND target_language=?
               AND source_sha256=? AND status='APPROVED'""",
            (editorial_profile_id, source_language, target_language, _digest(source)),
        ).fetchone()
    if row is None:
        return {"status": "miss", "exact_match": False, "translation": None}
    return {
        "status": "hit",
        "exact_match": True,
        "entry_id": row["id"],
        "translation": row["translated_text"],
        "reviewer": row["reviewer"],
        "evidence_reference": row["evidence_reference"],
        "source_sha256": row["source_sha256"],
        "created_at": row["created_at"],
        "release_authorized": False,
    }


def list_entries(
    database: Path,
    *,
    editorial_profile_id: str | None = None,
    target_language: str | None = None,
    limit: int = 100,
) -> dict:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
        raise TranslationMemoryError("limit deve estar entre 1 e 500")
    if editorial_profile_id is not None and (
        not isinstance(editorial_profile_id, str) or not SAFE_ID.fullmatch(editorial_profile_id)
    ):
        raise TranslationMemoryError("editorial_profile_id inválido")
    if target_language is not None and target_language not in TARGET_LANGUAGES:
        raise TranslationMemoryError("target_language não suportado")
    clauses, params = ["status='APPROVED'"], []
    if editorial_profile_id:
        clauses.append("editorial_profile_id=?")
        params.append(editorial_profile_id)
    if target_language:
        clauses.append("target_language=?")
        params.append(target_language)
    with _connect(database) as conn:
        rows = conn.execute(
            f"""SELECT id, editorial_profile_id, source_language, target_language,
                       source_text, translated_text, reviewer, evidence_reference,
                       source_sha256, created_at
                FROM translation_memory WHERE {' AND '.join(clauses)}
                ORDER BY id DESC LIMIT ?""",
            (*params, limit),
        ).fetchall()
    return {"status": "ok", "count": len(rows), "entries": [dict(row) for row in rows]}
