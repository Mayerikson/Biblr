
"""Estado do pipeline em SQLite (fonte de verdade; o chat/IA não é).

- episodes: um registro por episódio, com status atual.
- events: histórico append-only (nunca UPDATE/DELETE) — auditoria e linha do tempo.
- artifacts: hash das entradas de cada etapa → idempotência e invalidação.
- approvals: histórico de aprovações humanas.
- llm_cache: respostas de LLM por hash do prompt.
- kv: offsets do Telegram e afins.

O SQLite é compartilhado com as extensões do Biblr, incluindo Research Store.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from uuid import uuid4
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator

from .obs import now_iso


# Ordem do fluxo. AJUSTE_SOLICITADO e BLOQUEADO são estados laterais.
STAGES = [
    "PAUTA",
    "ROTEIRO",
    "STORYBOARD",
    "AGUARDANDO_APROVACAO",
    "APROVADO",
    "IMAGENS",
    "NARRACAO",
    "RENDER",
    "PRONTO",
    "PUBLICADO",
]


SCHEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS episodes (
    id TEXT PRIMARY KEY,
    titulo TEXT NOT NULL,
    tema TEXT NOT NULL,
    referencias TEXT NOT NULL,
    personagens TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'PAUTA',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    run_id TEXT,
    episode_id TEXT,
    stage TEXT,
    event TEXT NOT NULL,
    status TEXT,
    data TEXT
);

CREATE TRIGGER IF NOT EXISTS events_no_update
BEFORE UPDATE ON events
BEGIN
    SELECT RAISE(ABORT, 'events e append-only');
END;

CREATE TRIGGER IF NOT EXISTS events_no_delete
BEFORE DELETE ON events
BEGIN
    SELECT RAISE(ABORT, 'events e append-only');
END;

CREATE TABLE IF NOT EXISTS artifacts (
    episode_id TEXT NOT NULL,
    stage TEXT NOT NULL,
    path TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (episode_id, stage)
);

CREATE TABLE IF NOT EXISTS approvals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL,
    decision TEXT NOT NULL
        CHECK (decision IN ('APROVADO', 'AJUSTE_SOLICITADO')),
    approver TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    note TEXT,
    ts TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS llm_cache (
    key TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    response TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS kv (
    k TEXT PRIMARY KEY,
    v TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tts_runs (
    id TEXT PRIMARY KEY,
    episode_id TEXT NOT NULL,
    provider TEXT NOT NULL,
    observer_run_id TEXT,
    created_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    reason TEXT,
    estimated_microusd INTEGER NOT NULL,
    ceiling_microusd INTEGER NOT NULL,
    planned_calls INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS tts_runs_episode ON tts_runs(episode_id);
CREATE TABLE IF NOT EXISTS tts_jobs (
    run_id TEXT NOT NULL REFERENCES tts_runs(id),
    scene TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    estimated_microusd INTEGER NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (run_id, scene)
);

CREATE TABLE IF NOT EXISTS tts_reviewed_retries (
    original_run_id TEXT NOT NULL,
    scene TEXT NOT NULL,
    retry_run_id TEXT NOT NULL UNIQUE,
    original_operation_id TEXT NOT NULL UNIQUE,
    retry_operation_id TEXT NOT NULL UNIQUE,
    reviewer TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (original_run_id, scene),
    FOREIGN KEY (original_run_id, scene) REFERENCES tts_jobs(run_id, scene),
    FOREIGN KEY (retry_run_id, scene) REFERENCES tts_jobs(run_id, scene)
);
CREATE TRIGGER IF NOT EXISTS tts_reviewed_retries_no_update
BEFORE UPDATE ON tts_reviewed_retries BEGIN SELECT RAISE(ABORT, 'reviewed retries append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_reviewed_retries_no_delete
BEFORE DELETE ON tts_reviewed_retries BEGIN SELECT RAISE(ABORT, 'reviewed retries append-only'); END;

CREATE TABLE IF NOT EXISTS tts_run_models (
    run_id TEXT PRIMARY KEY REFERENCES tts_runs(id),
    model TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tts_receipts (
    run_id TEXT NOT NULL,
    scene TEXT NOT NULL,
    provider TEXT NOT NULL,
    receipt_id TEXT NOT NULL,
    evidence_sha256 TEXT NOT NULL,
    effective_microusd INTEGER NOT NULL CHECK (effective_microusd >= 0),
    recorded_at TEXT NOT NULL,
    PRIMARY KEY (run_id, scene),
    UNIQUE (provider, receipt_id),
    UNIQUE (provider, evidence_sha256),
    FOREIGN KEY (run_id, scene) REFERENCES tts_jobs(run_id, scene)
);
CREATE TRIGGER IF NOT EXISTS tts_receipts_no_update
BEFORE UPDATE ON tts_receipts BEGIN SELECT RAISE(ABORT, 'tts_receipts append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_receipts_no_delete
BEFORE DELETE ON tts_receipts BEGIN SELECT RAISE(ABORT, 'tts_receipts append-only'); END;

CREATE TABLE IF NOT EXISTS tts_run_tariffs (
    run_id TEXT PRIMARY KEY REFERENCES tts_runs(id),
    quote TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS tts_tariffs_no_update
BEFORE UPDATE ON tts_run_tariffs BEGIN SELECT RAISE(ABORT, 'tts_run_tariffs append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_tariffs_no_delete
BEFORE DELETE ON tts_run_tariffs BEGIN SELECT RAISE(ABORT, 'tts_run_tariffs append-only'); END;
CREATE TABLE IF NOT EXISTS voice_capture_evidence (
    capture_id TEXT PRIMARY KEY,
    audio_sha256 TEXT NOT NULL UNIQUE,
    receipt_sha256 TEXT NOT NULL,
    external_sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tts_transitions (
    id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES tts_runs(id),
    scene TEXT,
    previous TEXT,
    status TEXT NOT NULL,
    ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER IF NOT EXISTS capture_no_update
BEFORE UPDATE ON voice_capture_evidence BEGIN SELECT RAISE(ABORT, 'capture evidence append-only'); END;
CREATE TRIGGER IF NOT EXISTS capture_no_delete
BEFORE DELETE ON voice_capture_evidence BEGIN SELECT RAISE(ABORT, 'capture evidence append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_transitions_no_update
BEFORE UPDATE ON tts_transitions BEGIN SELECT RAISE(ABORT, 'tts transitions append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_transitions_no_delete
BEFORE DELETE ON tts_transitions BEGIN SELECT RAISE(ABORT, 'tts transitions append-only'); END;
CREATE TRIGGER IF NOT EXISTS tts_run_created AFTER INSERT ON tts_runs
BEGIN
    INSERT INTO tts_transitions(run_id, status) VALUES (NEW.id, NEW.status);
END;
CREATE TRIGGER IF NOT EXISTS tts_run_transition AFTER UPDATE OF status ON tts_runs
WHEN NEW.status != OLD.status
BEGIN
    INSERT INTO tts_transitions(run_id, previous, status) VALUES (NEW.id, OLD.status, NEW.status);
END;
CREATE TRIGGER IF NOT EXISTS tts_job_created AFTER INSERT ON tts_jobs
BEGIN
    INSERT INTO tts_transitions(run_id, scene, status) VALUES (NEW.run_id, NEW.scene, NEW.status);
END;
CREATE TRIGGER IF NOT EXISTS tts_job_transition AFTER UPDATE OF status ON tts_jobs
WHEN NEW.status != OLD.status
BEGIN
    INSERT INTO tts_transitions(run_id, scene, previous, status)
    VALUES (NEW.run_id, NEW.scene, OLD.status, NEW.status);
END;

CREATE VIEW IF NOT EXISTS tts_job_costs AS
SELECT j.run_id, j.scene, r.episode_id, r.provider, m.model, j.status,
       j.estimated_microusd, p.effective_microusd,
       p.effective_microusd - j.estimated_microusd AS delta_microusd,
       p.receipt_id, p.evidence_sha256, p.recorded_at
FROM tts_jobs j JOIN tts_runs r ON r.id = j.run_id
LEFT JOIN tts_run_models m ON m.run_id = r.id
LEFT JOIN tts_receipts p ON p.run_id = j.run_id AND p.scene = j.scene;

"""


def sha256_text(*parts: str) -> str:
    """Calcula SHA-256 de uma sequência de textos."""
    h = hashlib.sha256()

    for part in parts:
        h.update(part.encode("utf-8"))
        h.update(b"\x00")

    return h.hexdigest()


def sha256_file(path: Path) -> str:
    """Calcula SHA-256 de um arquivo sem carregá-lo inteiro na memória."""
    h = hashlib.sha256()

    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)

    return h.hexdigest()


class State:
    """Gerencia o estado persistente do pipeline em SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        with self.conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def conn(self) -> Iterator[sqlite3.Connection]:
        """Abre uma conexão SQLite com integridade referencial habilitada.

        Cada conexão SQLite precisa habilitar foreign_keys individualmente.
        A configuração não é herdada do schema nem de outras conexões.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row

        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def plan_tts(self, episode_id: str, provider: str, observer_run_id: str | None,
                 jobs: list[tuple[str, str, int]], ceiling: int,
                 status: str, reason: str | None, *, model: str = "", tariff: dict | None = None,
                 validate_tariff: Callable[[], None] | None = None,
                 completed_artifacts: dict[str, str] | None = None,
                 retry_reviewer: str | None = None,
                 retry_check: Callable[[str], str | None] | None = None) -> tuple[str, str, str | None]:
        """Record an estimate and atomically reserve eligible work."""
        run_id = uuid4().hex
        estimate = sum(cost for _, _, cost in jobs)
        with self.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if validate_tariff is not None:
                validate_tariff()
            history = conn.execute(
                """SELECT j.scene, j.input_hash, j.status, r.status AS run_status,
                          r.id AS original_run_id, r.provider, m.model,
                          j.estimated_microusd, MAX(j.estimated_microusd, COALESCE(p.effective_microusd, 0)) AS booked_microusd
                   FROM tts_jobs j JOIN tts_runs r ON r.id = j.run_id
                   LEFT JOIN tts_run_models m ON m.run_id = r.id
                   LEFT JOIN tts_receipts p ON p.run_id = j.run_id AND p.scene = j.scene
                   WHERE r.episode_id = ? AND j.status IN ('RESERVED', 'STARTED', 'COMMITTED')
                   ORDER BY r.rowid""",
                (episode_id,),
            ).fetchall()
            retry_link = None
            active = status in ("RESERVED", "DRY_RUN", "PASS") and conn.execute(
                "SELECT 1 FROM tts_runs WHERE episode_id = ? AND status = 'RESERVED'",
                (episode_id,),
            ).fetchone()
            if active:
                status, reason = "BLOCKED", "episódio com reserva TTS ativa ou interrompida"
            elif status in ("RESERVED", "DRY_RUN"):
                if sum(row["booked_microusd"] for row in history) + estimate > ceiling:
                    status, reason = "BLOCKED", "estimativa cumulativa de TTS excede teto do episódio"
                elif retry_reviewer is not None:
                    # Explicit one-time recovery; retain the original STARTED row and all booked cost.
                    if (status != "RESERVED" or provider != "gemini" or model != "gemini-3.8-flash-tts"
                            or ceiling != 0 or estimate != 0 or len(jobs) != 1
                            or not isinstance(retry_reviewer, str) or not 0 < len(retry_reviewer.strip()) <= 120
                            or retry_check is None):
                        status, reason = "BLOCKED", "recuperação exige uma cena Charon gratuita, revisor e consulta remota"
                    else:
                        scene, key, _ = jobs[0]
                        prior = [row for row in history if row["scene"] == scene]
                        if (len(prior) != 1 or prior[0]["status"] != "STARTED"
                                or prior[0]["run_status"] != "FAIL" or prior[0]["input_hash"] != key
                                or prior[0]["provider"] != provider or prior[0]["model"] != model
                                or prior[0]["estimated_microusd"] != 0):
                            status, reason = "BLOCKED", "recuperação exige tentativa original incerta com mesmo conteúdo e modelo"
                        else:
                            old = prior[0]["original_run_id"]
                            original_op = sha256_text(episode_id, scene, key)
                            retry_op = sha256_text(original_op, "reviewed-retry-v1")
                            if conn.execute("SELECT 1 FROM tts_reviewed_retries WHERE original_run_id=? AND scene=?",
                                            (old, scene)).fetchone():
                                status, reason = "BLOCKED", "recuperação já autorizada; não repetir"
                            elif retry_check(original_op) != "UNCERTAIN" or retry_check(retry_op) is not None:
                                status, reason = "BLOCKED", "autoridade remota não confirma recuperação elegível"
                            else:
                                retry_link = (old, scene, run_id, original_op, retry_op, retry_reviewer.strip(), now_iso())
                elif {scene for scene, _, _ in jobs} & {
                    row["scene"] for row in history
                    if row["status"] == "STARTED" or (row["status"] == "COMMITTED" and row["run_status"] != "PASS")
                }:
                    status, reason = "BLOCKED", "tentativa anterior interrompida para a mesma cena; verifique a reconciliação"
                elif {(scene, key) for scene, key, _ in jobs} & {
                    (row["scene"], row["input_hash"]) for row in history
                }:
                    status, reason = "BLOCKED", "tentativa anterior sem cache verificável; reconciliação necessária"
                else:
                    # Episode and scene identify the operation across hashes and providers. A new
                    # revision needs the artifact of the latest normally completed operation.
                    completed = {row["scene"]: row["input_hash"] for row in history if row["status"] == "COMMITTED"}
                    artifacts = completed_artifacts or {}
                    if any(scene in completed and completed[scene] != artifacts.get(scene) for scene, _, _ in jobs):
                        status, reason = "BLOCKED", "cena já comprometida sem artefato anterior verificável"
            now = now_iso()
            conn.execute(
                """INSERT INTO tts_runs
                   (id, episode_id, provider, observer_run_id, created_at, finished_at, status, reason,
                    estimated_microusd, ceiling_microusd, planned_calls)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (run_id, episode_id, provider, observer_run_id, now, None if status == "RESERVED" else now,
                 status, reason, estimate, ceiling, len(jobs)),
            )
            if model:
                conn.execute("INSERT INTO tts_run_models VALUES (?, ?)", (run_id, model))
            if tariff is not None:
                conn.execute("INSERT INTO tts_run_tariffs VALUES (?, ?)", (run_id, json.dumps(tariff, sort_keys=True)))
            if status == "RESERVED":
                conn.executemany(
                    """INSERT INTO tts_jobs (run_id, scene, input_hash, estimated_microusd, status)
                       VALUES (?, ?, ?, ?, 'RESERVED')""",
                    [(run_id, scene, key, cost) for scene, key, cost in jobs],
                )
                if retry_link is not None:
                    conn.execute("INSERT INTO tts_reviewed_retries VALUES (?, ?, ?, ?, ?, ?, ?)", retry_link)
        return run_id, status, reason

    def record_capture(self, capture_id: str, digest: str, receipt_hash: str, external_hash: str) -> None:
        record = (capture_id, digest, receipt_hash, external_hash)
        with self.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            rows = conn.execute(
                "SELECT * FROM voice_capture_evidence WHERE capture_id = ? OR audio_sha256 = ?",
                (capture_id, digest),
            ).fetchall()
            if not rows:
                conn.execute("INSERT INTO voice_capture_evidence VALUES (?, ?, ?, ?)", record)
            elif len(rows) != 1 or tuple(rows[0]) != record:
                raise ValueError("ID de captura ou áudio já vinculado a outra evidência")

    def recover_tts(self, run_id: str, reviewer: str) -> dict:
        """Close abandoned work under the same episode lock as the pipeline."""
        from .local_files import lock_episode

        if not isinstance(reviewer, str) or not 0 < len(reviewer.strip()) <= 120:
            raise ValueError("revisor de recuperação obrigatório")
        with self.conn() as conn:
            row = conn.execute("SELECT episode_id FROM tts_runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            raise ValueError("reserva inexistente")
        with lock_episode(self.db_path.parent, row["episode_id"]), self.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            status = conn.execute("SELECT status FROM tts_runs WHERE id = ?", (run_id,)).fetchone()[0]
            if status == "RESERVED":
                conn.execute("UPDATE tts_jobs SET status = 'RELEASED' WHERE run_id = ? AND status = 'RESERVED'",
                             (run_id,))
                status = self._recovery_status(conn, run_id)
                conn.execute("UPDATE tts_runs SET status = ?, reason = ?, finished_at = ? WHERE id = ?",
                             (status, f"recuperação manual por {reviewer.strip()}", now_iso(), run_id))
            elif status not in ("RECOVERY_REQUIRED", "RECOVERED"):
                raise ValueError("reserva já finalizada pelo fluxo normal")
        return {"run_id": run_id, "status": status}

    @staticmethod
    def _recovery_status(conn, run_id: str) -> str:
        pending = conn.execute(
            """SELECT 1 FROM tts_jobs j LEFT JOIN tts_receipts p
               ON j.run_id = p.run_id AND j.scene = p.scene
               WHERE j.run_id = ? AND j.status IN ('STARTED', 'COMMITTED') AND p.receipt_id IS NULL""",
            (run_id,),
        ).fetchone()
        return "RECOVERY_REQUIRED" if pending else "RECOVERED"

    def reconcile_tts(self, run_id: str, scene: str, provider: str, model: str,
                      receipt_id: str, effective_microusd: int, evidence_sha256: str) -> dict:
        """Record one observed charge per attempt. Reimport of identical evidence is idempotent."""
        if (not isinstance(receipt_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", receipt_id)
                or type(effective_microusd) is not int or not 0 <= effective_microusd < 2**63
                or not isinstance(evidence_sha256, str) or not re.fullmatch(r"[a-f0-9]{64}", evidence_sha256)):
            raise ValueError("comprovante TTS inválido")
        with self.conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            job = conn.execute(
                """SELECT j.estimated_microusd, r.provider, m.model
                   FROM tts_jobs j JOIN tts_runs r ON r.id = j.run_id
                   JOIN tts_run_models m ON m.run_id = r.id
                   WHERE j.run_id = ? AND j.scene = ? AND j.status IN ('STARTED', 'COMMITTED')
                     AND r.status <> 'RESERVED'""", (run_id, scene),
            ).fetchone()
            if job is None or (job["provider"], job["model"]) != (provider, model):
                raise ValueError("tentativa TTS encerrada com provedor/modelo correspondente não encontrada")
            receipt = (provider, receipt_id, evidence_sha256, effective_microusd)
            previous = conn.execute(
                """SELECT provider, receipt_id, evidence_sha256, effective_microusd
                   FROM tts_receipts WHERE run_id = ? AND scene = ?""", (run_id, scene),
            ).fetchone()
            if previous is None:
                duplicate = conn.execute(
                    """SELECT 1 FROM tts_receipts WHERE provider = ?
                       AND (receipt_id = ? OR evidence_sha256 = ?)""", (provider, receipt_id, evidence_sha256),
                ).fetchone()
                if duplicate:
                    raise ValueError("comprovante já usado em outra tentativa")
                conn.execute("INSERT INTO tts_receipts VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (run_id, scene, *receipt, now_iso()))
            elif tuple(previous) != receipt:
                raise ValueError("tentativa já reconciliada com outro comprovante")
            if self._recovery_status(conn, run_id) == "RECOVERED":
                conn.execute("UPDATE tts_runs SET status = 'RECOVERED' WHERE id = ? AND status = 'RECOVERY_REQUIRED'",
                             (run_id,))
        estimate = job["estimated_microusd"]
        return {"run_id": run_id, "scene": scene, "provider": provider, "model": model,
                "estimated_microusd": estimate, "effective_microusd": effective_microusd,
                "delta_microusd": effective_microusd - estimate, "evidence_sha256": evidence_sha256}

    def mark_tts_job(self, run_id: str, scene: str, previous: str, status: str) -> None:
        with self.conn() as conn:
            updated = conn.execute(
                "UPDATE tts_jobs SET status = ? WHERE run_id = ? AND scene = ? AND status = ?",
                (status, run_id, scene, previous),
            )
            if updated.rowcount != 1:
                raise RuntimeError("transição inválida no orçamento TTS")

    def finish_tts(self, run_id: str, status: str, reason: str | None) -> None:
        with self.conn() as conn:
            conn.execute(
                "UPDATE tts_jobs SET status = 'RELEASED' WHERE run_id = ? AND status = 'RESERVED'",
                (run_id,),
            )
            conn.execute(
                """UPDATE tts_runs SET status = ?, reason = ?, finished_at = ?
                   WHERE id = ? AND status = 'RESERVED'""",
                (status, reason, now_iso(), run_id),
            )

    # ---- episódios -----------------------------------------------------

    def add_episode(
        self,
        ep_id: str,
        titulo: str,
        tema: str,
        referencias: str,
        personagens: str = "",
    ) -> bool:
        """Insere episódio de forma idempotente.

        Retorna True quando inserido e False quando o ID já existe.
        """
        ts = now_iso()

        with self.conn() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO episodes (
                    id, titulo, tema, referencias,
                    personagens, status, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, 'PAUTA', ?, ?)
                """,
                (
                    ep_id,
                    titulo,
                    tema,
                    referencias,
                    personagens,
                    ts,
                    ts,
                ),
            )

            return cur.rowcount == 1

    def episode(self, ep_id: str) -> dict | None:
        with self.conn() as conn:
            row = conn.execute(
                "SELECT * FROM episodes WHERE id = ?",
                (ep_id,),
            ).fetchone()

        return dict(row) if row else None

    def episodes(self) -> list[dict]:
        with self.conn() as conn:
            rows = conn.execute(
                "SELECT * FROM episodes ORDER BY id"
            )

            return [dict(row) for row in rows]

    def set_status(self, ep_id: str, status: str) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                UPDATE episodes
                SET status = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, now_iso(), ep_id),
            )

    # ---- eventos (sink do Observer) -----------------------------------

    def append_event(self, record: dict) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                INSERT INTO events (
                    ts, run_id, episode_id,
                    stage, event, status, data
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.get("ts"),
                    record.get("run_id"),
                    record.get("episode"),
                    record.get("stage"),
                    record.get("event"),
                    record.get("status"),
                    json.dumps(
                        record.get("data", {}),
                        ensure_ascii=False,
                    ),
                ),
            )

    def timeline(
        self,
        ep_id: str,
        limit: int = 200,
    ) -> list[dict]:
        with self.conn() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM events
                WHERE episode_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (ep_id, limit),
            )

            return [dict(row) for row in rows][::-1]

    # ---- artefatos / idempotência -------------------------------------

    def artifact(
        self,
        ep_id: str,
        stage: str,
    ) -> dict | None:
        with self.conn() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM artifacts
                WHERE episode_id = ? AND stage = ?
                """,
                (ep_id, stage),
            ).fetchone()

        return dict(row) if row else None

    def save_artifact(
        self,
        ep_id: str,
        stage: str,
        path: Path,
        input_hash: str,
    ) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                INSERT INTO artifacts (
                    episode_id, stage, path, input_hash, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(episode_id, stage)
                DO UPDATE SET
                    path = excluded.path,
                    input_hash = excluded.input_hash,
                    created_at = excluded.created_at
                """,
                (
                    ep_id,
                    stage,
                    str(path),
                    input_hash,
                    now_iso(),
                ),
            )

    def is_fresh(
        self,
        ep_id: str,
        stage: str,
        input_hash: str,
    ) -> bool:
        artifact = self.artifact(ep_id, stage)

        return bool(
            artifact
            and artifact["input_hash"] == input_hash
            and Path(artifact["path"]).exists()
        )

    # ---- aprovação humana ---------------------------------------------

    def record_approval(
        self,
        ep_id: str,
        decision: str,
        approver: str,
        content_hash: str,
        note: str = "",
    ) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                INSERT INTO approvals (
                    episode_id, decision, approver,
                    content_hash, note, ts
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    ep_id,
                    decision,
                    approver,
                    content_hash,
                    note,
                    now_iso(),
                ),
            )

    def latest_approval(self, ep_id: str) -> dict | None:
        with self.conn() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM approvals
                WHERE episode_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (ep_id,),
            ).fetchone()

        return dict(row) if row else None

    # ---- cache de LLM --------------------------------------------------

    def cache_get(self, key: str) -> str | None:
        with self.conn() as conn:
            row = conn.execute(
                "SELECT response FROM llm_cache WHERE key = ?",
                (key,),
            ).fetchone()

        return row["response"] if row else None

    def cache_put(
        self,
        key: str,
        provider: str,
        model: str,
        response: str,
    ) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO llm_cache (
                    key, provider, model, response, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    key,
                    provider,
                    model,
                    response,
                    now_iso(),
                ),
            )

    def cache_delete(self, key: str) -> None:
        with self.conn() as conn:
            conn.execute(
                "DELETE FROM llm_cache WHERE key = ?",
                (key,),
            )

    # ---- detecção de duplicidade --------------------------------------

    def find_duplicate(
        self,
        titulo: str,
        referencias: str,
    ) -> str | None:
        """Localiza episódio com título ou referências equivalentes."""

        def norm(text: str) -> str:
            text = unicodedata.normalize("NFD", text.lower())

            normalized = "".join(
                char
                for char in text
                if unicodedata.category(char) != "Mn"
            )

            return " ".join(re.findall(r"\w+", normalized))

        def refs(text: str) -> list[str]:
            return sorted(
                norm(ref)
                for ref in text.split(";")
                if norm(ref)
            )

        for ep in self.episodes():
            if (
                norm(ep["titulo"]) == norm(titulo)
                or (
                    refs(referencias)
                    and refs(ep["referencias"]) == refs(referencias)
                )
            ):
                return ep["id"]

        return None

    # ---- kv ------------------------------------------------------------

    def kv_get(
        self,
        k: str,
        default: Any = None,
    ) -> Any:
        with self.conn() as conn:
            row = conn.execute(
                "SELECT v FROM kv WHERE k = ?",
                (k,),
            ).fetchone()

        return json.loads(row["v"]) if row else default

    def kv_set(self, k: str, v: Any) -> None:
        with self.conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO kv (k, v)
                VALUES (?, ?)
                """,
                (k, json.dumps(v)),
            )
