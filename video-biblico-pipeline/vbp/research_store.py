"""Persistent editorial research store backed by the Biblr SQLite database."""
from __future__ import annotations

import json
import re
from typing import Any

from .research_contracts import (
    validate_references,
)


STORE_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS research_store_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_sources (
    source_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    accessed_at TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    canonical_url TEXT,
    content_sha256 TEXT,
    record_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_source_scopes (
    source_id TEXT PRIMARY KEY,
    editorial_profile_id TEXT NOT NULL,
    FOREIGN KEY (source_id)
        REFERENCES research_sources(source_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS research_claims (
    claim_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    text TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    record_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_source_claims (
    source_id TEXT NOT NULL,
    claim_id TEXT NOT NULL,
    PRIMARY KEY (source_id, claim_id),
    FOREIGN KEY (source_id)
        REFERENCES research_sources(source_id) ON DELETE RESTRICT,
    FOREIGN KEY (claim_id)
        REFERENCES research_claims(claim_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS research_evidences (
    evidence_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    source_id TEXT NOT NULL,
    locator_type TEXT NOT NULL,
    locator_value TEXT NOT NULL,
    excerpt TEXT NOT NULL,
    excerpt_sha256 TEXT NOT NULL,
    captured_at TEXT,
    record_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (evidence_id, source_id),
    FOREIGN KEY (source_id)
        REFERENCES research_sources(source_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS research_citations (
    citation_id TEXT PRIMARY KEY,
    schema_version TEXT NOT NULL,
    claim_id TEXT NOT NULL,
    evidence_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    record_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (claim_id)
        REFERENCES research_claims(claim_id) ON DELETE RESTRICT,
    FOREIGN KEY (evidence_id, source_id)
        REFERENCES research_evidences(evidence_id, source_id)
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_research_evidence_source
ON research_evidences(source_id);

CREATE INDEX IF NOT EXISTS idx_research_citations_claim
ON research_citations(claim_id);

CREATE INDEX IF NOT EXISTS idx_research_citations_evidence
ON research_citations(evidence_id);

CREATE VIRTUAL TABLE IF NOT EXISTS research_fts USING fts5(
    evidence_id UNINDEXED,
    source_id UNINDEXED,
    locator_value,
    excerpt,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS research_evidence_fts_insert
AFTER INSERT ON research_evidences
BEGIN
    INSERT INTO research_fts(
        evidence_id, source_id, locator_value, excerpt
    )
    VALUES (
        new.evidence_id, new.source_id, new.locator_value, new.excerpt
    );
END;

CREATE TRIGGER IF NOT EXISTS research_evidence_fts_update
AFTER UPDATE ON research_evidences
BEGIN
    DELETE FROM research_fts
    WHERE evidence_id = old.evidence_id;

    INSERT INTO research_fts(
        evidence_id, source_id, locator_value, excerpt
    )
    VALUES (
        new.evidence_id, new.source_id, new.locator_value, new.excerpt
    );
END;

CREATE TRIGGER IF NOT EXISTS research_evidence_fts_delete
AFTER DELETE ON research_evidences
BEGIN
    DELETE FROM research_fts
    WHERE evidence_id = old.evidence_id;
END;
"""


class ResearchStoreError(ValueError):
    """Research Store operation failed."""


class ResearchStore:
    """Research persistence using the existing Biblr State connection."""

    def __init__(self, state):
        if not hasattr(state, "conn"):
            raise TypeError("state deve fornecer o método conn()")

        self.state = state
        self.initialize()

    def initialize(self) -> None:
        """Create the Research Store schema without replacing existing tables."""
        with self.state.conn() as conn:
            conn.executescript(SCHEMA)

            # Migração compatível: atribui fontes antigas ao perfil bíblico
            # sem alterar o conteúdo histórico dos registros existentes.
            source_rows = conn.execute(
                "SELECT source_id, record_json FROM research_sources"
            ).fetchall()
            for source_row in source_rows:
                try:
                    source_record = json.loads(source_row["record_json"])
                except (TypeError, json.JSONDecodeError):
                    source_record = {}
                profile_id = source_record.get("editorial_profile_id", "biblr-biblical")
                if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", profile_id):
                    profile_id = "biblr-biblical"
                conn.execute(
                    "INSERT OR IGNORE INTO research_source_scopes(source_id, editorial_profile_id) VALUES (?, ?)",
                    (source_row["source_id"], profile_id),
                )

            # Migração compatível: amplia o índice FTS5 sem alterar evidências.
            fts_columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(research_fts)")
            }
            if "locator_value" not in fts_columns:
                conn.executescript("""
                    BEGIN IMMEDIATE;
                    DROP TRIGGER IF EXISTS research_evidence_fts_insert;
                    DROP TRIGGER IF EXISTS research_evidence_fts_update;
                    DROP TRIGGER IF EXISTS research_evidence_fts_delete;
                    DROP TABLE IF EXISTS research_fts;

                    CREATE VIRTUAL TABLE research_fts USING fts5(
                        evidence_id UNINDEXED,
                        source_id UNINDEXED,
                        locator_value,
                        excerpt,
                        tokenize='unicode61 remove_diacritics 2'
                    );

                    INSERT INTO research_fts(
                        evidence_id, source_id, locator_value, excerpt
                    )
                    SELECT
                        evidence_id, source_id, locator_value, excerpt
                    FROM research_evidences;

                    CREATE TRIGGER research_evidence_fts_insert
                    AFTER INSERT ON research_evidences
                    BEGIN
                        INSERT INTO research_fts(
                            evidence_id, source_id, locator_value, excerpt
                        )
                        VALUES (
                            new.evidence_id, new.source_id,
                            new.locator_value, new.excerpt
                        );
                    END;

                    CREATE TRIGGER research_evidence_fts_update
                    AFTER UPDATE ON research_evidences
                    BEGIN
                        DELETE FROM research_fts
                        WHERE evidence_id = old.evidence_id;

                        INSERT INTO research_fts(
                            evidence_id, source_id, locator_value, excerpt
                        )
                        VALUES (
                            new.evidence_id, new.source_id,
                            new.locator_value, new.excerpt
                        );
                    END;

                    CREATE TRIGGER research_evidence_fts_delete
                    AFTER DELETE ON research_evidences
                    BEGIN
                        DELETE FROM research_fts
                        WHERE evidence_id = old.evidence_id;
                    END;
                    COMMIT;
                """)

            row = conn.execute(
                """
                SELECT value FROM research_store_meta WHERE key = ?
                """,
                ("schema_version",),
            ).fetchone()

            if row is None:
                conn.execute(
                    """
                    INSERT INTO research_store_meta(key, value)
                    VALUES (?, ?)
                    """,
                    ("schema_version", str(STORE_VERSION)),
                )
            elif int(row["value"]) != STORE_VERSION:
                raise ResearchStoreError(
                    "versão do Research Store incompatível"
                )

    @staticmethod
    def _json(record: dict) -> str:
        return json.dumps(
            record,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    def save_bundle(
        self,
        sources: list[dict],
        evidences: list[dict],
        claims: list[dict],
        citations: list[dict],
        *,
        replace_evidence_sources: set[str] | None = None,
    ) -> dict:
        """Validate and persist a research bundle atomically.

        When replace_evidence_sources is supplied, the evidence set for each
        listed source is reconciled with the supplied bundle. Obsolete evidence
        without citations is deleted. Obsolete evidence referenced by citations
        is retained to preserve referential integrity and research history.
        """

        validate_references(
            sources,
            evidences,
            claims,
            citations,
        )

        if replace_evidence_sources is None:
            replace_evidence_sources = set()

        if not isinstance(replace_evidence_sources, set):
            raise ResearchStoreError(
                "replace_evidence_sources deve ser um conjunto"
            )

        if not all(
            isinstance(source_id, str) and source_id.strip()
            for source_id in replace_evidence_sources
        ):
            raise ResearchStoreError(
                "source_id inválido em replace_evidence_sources"
            )

        bundle_source_ids = {source["source_id"] for source in sources}
        if not replace_evidence_sources.issubset(bundle_source_ids):
            raise ResearchStoreError(
                "reconciliação exige fontes presentes no bundle"
            )

        evidence_source_ids = {
            evidence["source_id"] for evidence in evidences
        }
        if not replace_evidence_sources.issubset(evidence_source_ids):
            raise ResearchStoreError(
                "reconciliação exige evidências para cada fonte"
            )

        from .obs import now_iso

        timestamp = now_iso()

        # State.conn() commits only after this block exits successfully.
        # Any exception causes SQLite to roll back when the connection closes.
        with self.state.conn() as conn:
            for claim in claims:
                payload = self._json(claim)
                existing = conn.execute(
                    """
                    SELECT record_json
                    FROM research_claims
                    WHERE claim_id = ?
                    """,
                    (claim["claim_id"],),
                ).fetchone()

                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO research_claims(
                            claim_id, schema_version, text, claim_type,
                            record_json, created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            claim["claim_id"],
                            claim["schema_version"],
                            claim["text"],
                            claim["claim_type"],
                            payload,
                            timestamp,
                            timestamp,
                        ),
                    )
                elif existing["record_json"] != payload:
                    cited = conn.execute(
                        """
                        SELECT 1 FROM research_citations
                        WHERE claim_id = ? LIMIT 1
                        """,
                        (claim["claim_id"],),
                    ).fetchone()
                    if cited is not None:
                        raise ResearchStoreError(
                            "claim citada não pode ser modificada"
                        )
                    conn.execute(
                        """
                        UPDATE research_claims
                        SET schema_version = ?, text = ?, claim_type = ?,
                            record_json = ?, updated_at = ?
                        WHERE claim_id = ?
                        """,
                        (
                            claim["schema_version"],
                            claim["text"],
                            claim["claim_type"],
                            payload,
                            timestamp,
                            claim["claim_id"],
                        ),
                    )

            for source in sources:
                conn.execute(
                    """
                    INSERT INTO research_sources(
                        source_id, schema_version, title, source_type,
                        accessed_at, verification_status, canonical_url,
                        content_sha256, record_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_id) DO UPDATE SET
                        schema_version = excluded.schema_version,
                        title = excluded.title,
                        source_type = excluded.source_type,
                        accessed_at = excluded.accessed_at,
                        verification_status = excluded.verification_status,
                        canonical_url = excluded.canonical_url,
                        content_sha256 = excluded.content_sha256,
                        record_json = excluded.record_json,
                        updated_at = excluded.updated_at
                    """,
                    (
                        source["source_id"],
                        source["schema_version"],
                        source["title"],
                        source["source_type"],
                        source["accessed_at"],
                        source["verification_status"],
                        source.get("canonical_url"),
                        source.get("content_sha256"),
                        self._json(source),
                        timestamp,
                        timestamp,
                    ),
                )

                profile_id = source.get("editorial_profile_id", "biblr-biblical")
                if not isinstance(profile_id, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", profile_id):
                    raise ResearchStoreError("editorial_profile_id inválido")
                prior_scope = conn.execute(
                    "SELECT editorial_profile_id FROM research_source_scopes WHERE source_id = ?",
                    (source["source_id"],),
                ).fetchone()
                if prior_scope is not None and prior_scope["editorial_profile_id"] != profile_id:
                    raise ResearchStoreError("uma fonte não pode migrar implicitamente entre perfis editoriais")
                conn.execute(
                    "INSERT OR IGNORE INTO research_source_scopes(source_id, editorial_profile_id) VALUES (?, ?)",
                    (source["source_id"], profile_id),
                )

                conn.execute(
                    "DELETE FROM research_source_claims WHERE source_id = ?",
                    (source["source_id"],),
                )

                for claim_id in source.get("claim_ids", []):
                    conn.execute(
                        """
                        INSERT INTO research_source_claims(
                            source_id, claim_id
                        )
                        VALUES (?, ?)
                        """,
                        (source["source_id"], claim_id),
                    )

            for evidence in evidences:
                locator = evidence["locator"]
                payload = self._json(evidence)
                existing = conn.execute(
                    """
                    SELECT record_json
                    FROM research_evidences
                    WHERE evidence_id = ?
                    """,
                    (evidence["evidence_id"],),
                ).fetchone()

                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO research_evidences(
                            evidence_id, schema_version, source_id,
                            locator_type, locator_value, excerpt,
                            excerpt_sha256, captured_at, record_json,
                            created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            evidence["evidence_id"],
                            evidence["schema_version"],
                            evidence["source_id"],
                            locator["type"],
                            locator["value"],
                            evidence["excerpt"],
                            evidence["excerpt_sha256"],
                            evidence.get("captured_at"),
                            payload,
                            timestamp,
                            timestamp,
                        ),
                    )
                elif existing["record_json"] != payload:
                    cited = conn.execute(
                        """
                        SELECT 1 FROM research_citations
                        WHERE evidence_id = ? LIMIT 1
                        """,
                        (evidence["evidence_id"],),
                    ).fetchone()
                    if cited is not None:
                        raise ResearchStoreError(
                            "evidência citada não pode ser modificada"
                        )
                    conn.execute(
                        """
                        UPDATE research_evidences
                        SET schema_version = ?, source_id = ?,
                            locator_type = ?, locator_value = ?,
                            excerpt = ?, excerpt_sha256 = ?, captured_at = ?,
                            record_json = ?, updated_at = ?
                        WHERE evidence_id = ?
                        """,
                        (
                            evidence["schema_version"],
                            evidence["source_id"],
                            locator["type"],
                            locator["value"],
                            evidence["excerpt"],
                            evidence["excerpt_sha256"],
                            evidence.get("captured_at"),
                            payload,
                            timestamp,
                            evidence["evidence_id"],
                        ),
                    )

            for citation in citations:
                payload = self._json(citation)
                existing = conn.execute(
                    """
                    SELECT record_json
                    FROM research_citations
                    WHERE citation_id = ?
                    """,
                    (citation["citation_id"],),
                ).fetchone()

                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO research_citations(
                            citation_id, schema_version, claim_id,
                            evidence_id, source_id, record_json, created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            citation["citation_id"],
                            citation["schema_version"],
                            citation["claim_id"],
                            citation["evidence_id"],
                            citation["source_id"],
                            payload,
                            timestamp,
                        ),
                    )
                elif existing["record_json"] != payload:
                    raise ResearchStoreError(
                        "citação existente não pode ser modificada"
                    )

            # Reconcile only explicitly selected sources. Cited evidence is
            # retained; the foreign key remains the final integrity safeguard.
            for source_id in sorted(replace_evidence_sources):
                current_ids = {
                    evidence["evidence_id"]
                    for evidence in evidences
                    if evidence["source_id"] == source_id
                }

                old_rows = conn.execute(
                    """
                    SELECT evidence_id
                    FROM research_evidences
                    WHERE source_id = ?
                    """,
                    (source_id,),
                ).fetchall()

                for row in old_rows:
                    evidence_id = row["evidence_id"]
                    if evidence_id in current_ids:
                        continue

                    citation = conn.execute(
                        """
                        SELECT 1
                        FROM research_citations
                        WHERE evidence_id = ?
                        LIMIT 1
                        """,
                        (evidence_id,),
                    ).fetchone()

                    if citation is None:
                        conn.execute(
                            """
                            DELETE FROM research_evidences
                            WHERE evidence_id = ? AND source_id = ?
                            """,
                            (evidence_id, source_id),
                        )

        return {
            "sources": len(sources),
            "evidences": len(evidences),
            "claims": len(claims),
            "citations": len(citations),
        }

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        source_id: str | None = None,
        match: str = "all",
        editorial_profile_id: str | None = None,
    ) -> list[dict]:
        """Search evidence excerpts using FTS5 relevance ranking."""

        if not isinstance(query, str) or not query.strip():
            raise ResearchStoreError("consulta vazia")

        if isinstance(limit, bool) or not isinstance(limit, int):
            raise ResearchStoreError("limit deve ser inteiro")

        if not 1 <= limit <= 100:
            raise ResearchStoreError("limit deve estar entre 1 e 100")

        if source_id is not None and (
            not isinstance(source_id, str) or not source_id.strip()
        ):
            raise ResearchStoreError("source_id inválido")

        if not isinstance(match, str) or match not in ("all", "any"):
            raise ResearchStoreError("match deve ser 'all' ou 'any'")
        if editorial_profile_id is not None and (
            not isinstance(editorial_profile_id, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]{1,62}", editorial_profile_id)
        ):
            raise ResearchStoreError("editorial_profile_id inválido")

        terms = list(dict.fromkeys(
            re.findall(r"\w+", query, flags=re.UNICODE)
        ))
        if not terms:
            raise ResearchStoreError("consulta sem termos pesquisáveis")

        operator = " AND " if match == "all" else " OR "
        expression = operator.join(
            '"' + term.replace('"', '""') + '"'
            for term in terms
        )

        sql = """
            SELECT
                f.evidence_id,
                f.source_id,
                e.excerpt,
                e.locator_type,
                e.locator_value,
                e.excerpt_sha256,
                s.title AS source_title,
                s.canonical_url AS source_url,
                s.source_type AS source_type,
                s.verification_status AS source_verification_status,
                scope.editorial_profile_id AS editorial_profile_id,
                bm25(research_fts) AS relevance
            FROM research_fts AS f
            JOIN research_evidences AS e
                ON e.evidence_id = f.evidence_id
            JOIN research_sources AS s
                ON s.source_id = f.source_id
            LEFT JOIN research_source_scopes AS scope
                ON scope.source_id = f.source_id
            WHERE research_fts MATCH ?
        """

        params: list[Any] = [expression]

        if source_id is not None:
            sql += " AND f.source_id = ?"
            params.append(source_id)
        if editorial_profile_id is not None:
            sql += """ AND EXISTS (
                SELECT 1 FROM research_source_scopes AS scope
                WHERE scope.source_id = f.source_id
                AND scope.editorial_profile_id = ?
            )"""
            params.append(editorial_profile_id)

        sql += " ORDER BY relevance LIMIT ?"
        params.append(limit)

        with self.state.conn() as conn:
            rows = conn.execute(sql, params).fetchall()

        results = [dict(row) for row in rows]
        if results:
            # Keep the append-only human source-review ledger visible beside
            # every retrieved excerpt. A stale review is never shown as valid.
            from .source_review import latest_source_reviews

            reviews = latest_source_reviews(
                self, list(dict.fromkeys(row["source_id"] for row in results))
            )
            for row in results:
                review = reviews.get(row["source_id"])
                row["source_review_decision"] = (
                    review["decision"] if review else "UNREVIEWED"
                )
                row["source_review_reviewer"] = (
                    review.get("reviewer") if review else None
                )
                row["source_review_rationale"] = (
                    review.get("rationale") if review else None
                )
                row["source_reviewed_at"] = (
                    review.get("reviewed_at") if review else None
                )
        return results

    def get_source(self, source_id: str) -> dict | None:
        with self.state.conn() as conn:
            row = conn.execute(
                """
                SELECT record_json
                FROM research_sources
                WHERE source_id = ?
                """,
                (source_id,),
            ).fetchone()

        return json.loads(row["record_json"]) if row else None

    def get_evidence(self, evidence_id: str) -> dict | None:
        with self.state.conn() as conn:
            row = conn.execute(
                """
                SELECT record_json
                FROM research_evidences
                WHERE evidence_id = ?
                """,
                (evidence_id,),
            ).fetchone()

        return json.loads(row["record_json"]) if row else None

    def get_claim(self, claim_id: str) -> dict | None:
        with self.state.conn() as conn:
            row = conn.execute(
                """
                SELECT record_json
                FROM research_claims
                WHERE claim_id = ?
                """,
                (claim_id,),
            ).fetchone()

        return json.loads(row["record_json"]) if row else None

    def get_citation(self, citation_id: str) -> dict | None:
        with self.state.conn() as conn:
            row = conn.execute(
                """
                SELECT record_json
                FROM research_citations
                WHERE citation_id = ?
                """,
                (citation_id,),
            ).fetchone()

        return json.loads(row["record_json"]) if row else None

    def save_claim(self, claim: dict) -> bool:
        """Insert a claim; identical records are idempotent, conflicting IDs fail."""
        from .research_contracts import validate_claim
        from .obs import now_iso

        validate_claim(claim)
        payload = self._json(claim)
        timestamp = now_iso()

        with self.state.conn() as conn:
            row = conn.execute(
                "SELECT record_json FROM research_claims WHERE claim_id = ?",
                (claim["claim_id"],),
            ).fetchone()
            if row is not None:
                if row["record_json"] == payload:
                    return False
                raise ResearchStoreError(
                    "claim_id já existe com conteúdo diferente; use update_claim"
                )
            conn.execute(
                """
                INSERT INTO research_claims(
                    claim_id, schema_version, text, claim_type,
                    record_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    claim["claim_id"], claim["schema_version"], claim["text"],
                    claim["claim_type"], payload, timestamp, timestamp,
                ),
            )
        return True

    def update_claim(self, claim: dict) -> None:
        """Update an existing claim only while it has no citations."""
        from .research_contracts import validate_claim
        from .obs import now_iso

        validate_claim(claim)
        payload = self._json(claim)
        with self.state.conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM research_claims WHERE claim_id = ?",
                (claim["claim_id"],),
            ).fetchone()
            if row is None:
                raise ResearchStoreError("claim inexistente")
            cited = conn.execute(
                "SELECT 1 FROM research_citations WHERE claim_id = ? LIMIT 1",
                (claim["claim_id"],),
            ).fetchone()
            if cited is not None:
                raise ResearchStoreError(
                    "claim possui citações; atualização bloqueada"
                )
            conn.execute(
                """
                UPDATE research_claims
                SET schema_version = ?, text = ?, claim_type = ?,
                    record_json = ?, updated_at = ?
                WHERE claim_id = ?
                """,
                (
                    claim["schema_version"], claim["text"], claim["claim_type"],
                    payload, now_iso(), claim["claim_id"],
                ),
            )

    def list_claims(
        self,
        *,
        claim_type: str | None = None,
        source_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List claims with optional type/source filters and pagination."""
        if claim_type is not None and (
            not isinstance(claim_type, str) or not claim_type.strip()
        ):
            raise ResearchStoreError("claim_type inválido")
        if source_id is not None and (
            not isinstance(source_id, str) or not source_id.strip()
        ):
            raise ResearchStoreError("source_id inválido")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ResearchStoreError("limit deve estar entre 1 e 100")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ResearchStoreError("offset deve ser inteiro não negativo")

        sql = """
            SELECT DISTINCT c.record_json
            FROM research_claims AS c
        """
        params: list[Any] = []
        if source_id is not None:
            sql += """
                LEFT JOIN research_source_claims AS sc
                    ON sc.claim_id = c.claim_id
                LEFT JOIN research_citations AS ci
                    ON ci.claim_id = c.claim_id
            """
        conditions = []
        if claim_type is not None:
            conditions.append("c.claim_type = ?")
            params.append(claim_type)
        if source_id is not None:
            conditions.append("(sc.source_id = ? OR ci.source_id = ?)")
            params.extend([source_id, source_id])
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY c.claim_id LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.state.conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [json.loads(row["record_json"]) for row in rows]

    def save_citation(self, citation: dict) -> bool:
        """Insert a citation after validating its persisted relationships."""
        from .research_contracts import validate_citation
        from .obs import now_iso

        validate_citation(citation)
        payload = self._json(citation)
        with self.state.conn() as conn:
            row = conn.execute(
                "SELECT record_json FROM research_citations WHERE citation_id = ?",
                (citation["citation_id"],),
            ).fetchone()
            if row is not None:
                if row["record_json"] == payload:
                    return False
                raise ResearchStoreError(
                    "citation_id já existe com conteúdo diferente"
                )

            claim = conn.execute(
                "SELECT 1 FROM research_claims WHERE claim_id = ?",
                (citation["claim_id"],),
            ).fetchone()
            if claim is None:
                raise ResearchStoreError("claim inexistente")

            evidence = conn.execute(
                "SELECT source_id FROM research_evidences WHERE evidence_id = ?",
                (citation["evidence_id"],),
            ).fetchone()
            if evidence is None:
                raise ResearchStoreError("evidência inexistente")
            if evidence["source_id"] != citation["source_id"]:
                raise ResearchStoreError(
                    "fonte da citação diverge da fonte da evidência"
                )

            conn.execute(
                """
                INSERT INTO research_citations(
                    citation_id, schema_version, claim_id, evidence_id,
                    source_id, record_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    citation["citation_id"], citation["schema_version"],
                    citation["claim_id"], citation["evidence_id"],
                    citation["source_id"], payload, now_iso(),
                ),
            )
        return True

    def list_citations(
        self,
        *,
        claim_id: str | None = None,
        evidence_id: str | None = None,
        source_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List citations with optional relationship filters."""
        filters = {
            "claim_id": claim_id,
            "evidence_id": evidence_id,
            "source_id": source_id,
        }
        for field, value in filters.items():
            if value is not None and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ResearchStoreError(f"{field} inválido")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ResearchStoreError("limit deve estar entre 1 e 100")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ResearchStoreError("offset deve ser inteiro não negativo")

        conditions = []
        params: list[Any] = []
        for field, value in filters.items():
            if value is not None:
                conditions.append(f"{field} = ?")
                params.append(value)
        sql = "SELECT record_json FROM research_citations"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY citation_id LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        with self.state.conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [json.loads(row["record_json"]) for row in rows]

    def counts(self) -> dict:
        """Return persisted record counts."""
        tables = {
            "sources": "research_sources",
            "evidences": "research_evidences",
            "claims": "research_claims",
            "citations": "research_citations",
        }

        with self.state.conn() as conn:
            return {
                name: conn.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
                for name, table in tables.items()
            }
