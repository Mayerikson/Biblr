"""Consistent SQLite backups, verification and isolated restore for Biblr."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import uuid
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

MANIFEST_VERSION = 1
_BACKUP_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}$")


class BackupError(RuntimeError):
    """Raised when a backup operation cannot be completed safely."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _connect_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)


def _check_database(path: Path) -> dict[str, Any]:
    try:
        with closing(_connect_readonly(path)) as conn:
            integrity_rows = [row[0] for row in conn.execute("PRAGMA integrity_check")]
            foreign_key_rows = [tuple(row) for row in conn.execute("PRAGMA foreign_key_check")]
            journal_mode = str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
    except sqlite3.Error as exc:
        raise BackupError(f"Não foi possível validar o SQLite: {exc}") from exc
    if integrity_rows != ["ok"]:
        raise BackupError(f"SQLite integrity_check falhou: {integrity_rows[:10]}")
    if foreign_key_rows:
        raise BackupError(f"SQLite foreign_key_check encontrou violações: {foreign_key_rows[:10]}")
    return {"integrity_check": "ok", "foreign_key_violations": 0, "journal_mode": journal_mode}


def _read_manifest(backup_dir: Path, backup_id: str) -> tuple[dict[str, Any], Path]:
    if not _BACKUP_ID_RE.fullmatch(backup_id):
        raise BackupError("Identificador de backup inválido.")
    manifest_path = backup_dir / f"{backup_id}.json"
    if not manifest_path.is_file():
        raise BackupError(f"Manifesto não encontrado: {backup_id}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BackupError(f"Manifesto inválido: {exc}") from exc
    if manifest.get("schema_version") != MANIFEST_VERSION or manifest.get("backup_id") != backup_id:
        raise BackupError("Versão ou identificador do manifesto não corresponde.")
    filename = manifest.get("database_file")
    if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(".sqlite3"):
        raise BackupError("Nome do arquivo de banco inválido no manifesto.")
    db_path = backup_dir / filename
    if db_path.parent.resolve() != backup_dir.resolve():
        raise BackupError("Caminho de backup fora do diretório permitido.")
    return manifest, db_path


def create_backup(db_path: Path, backup_dir: Path) -> dict[str, Any]:
    """Create a transactionally consistent SQLite backup, including WAL contents."""
    source = Path(db_path).resolve()
    target_dir = Path(backup_dir).resolve()
    if not source.is_file():
        raise BackupError(f"Banco de origem não encontrado: {source}")
    target_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_id = f"{timestamp}-{uuid.uuid4().hex[:8]}"
    final_db = target_dir / f"{backup_id}.sqlite3"
    final_manifest = target_dir / f"{backup_id}.json"
    fd, temp_name = tempfile.mkstemp(prefix=f".{backup_id}-", suffix=".sqlite3.tmp", dir=target_dir)
    os.close(fd)
    temp_db = Path(temp_name)
    temp_manifest = target_dir / f".{backup_id}.json.tmp"
    try:
        with closing(sqlite3.connect(source, timeout=30)) as src:
            with closing(sqlite3.connect(temp_db, timeout=30)) as dst:
                src.backup(dst, pages=256, sleep=0.05)
                dst.commit()
        checks = _check_database(temp_db)
        manifest: dict[str, Any] = {
            "schema_version": MANIFEST_VERSION,
            "backup_id": backup_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source_path": str(source),
            "database_file": final_db.name,
            "size_bytes": temp_db.stat().st_size,
            "sha256": _sha256(temp_db),
            **checks,
        }
        os.replace(temp_db, final_db)
        with temp_manifest.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_manifest, final_manifest)
        return manifest
    except Exception:
        temp_db.unlink(missing_ok=True)
        temp_manifest.unlink(missing_ok=True)
        if not final_manifest.exists():
            final_db.unlink(missing_ok=True)
        raise


def list_backups(backup_dir: Path) -> list[dict[str, Any]]:
    directory = Path(backup_dir)
    if not directory.exists():
        return []
    rows: list[dict[str, Any]] = []
    for manifest_path in directory.glob("*.json"):
        backup_id = manifest_path.stem
        try:
            manifest, db_path = _read_manifest(directory, backup_id)
            rows.append({"backup_id": backup_id, "created_at": manifest.get("created_at"),
                         "size_bytes": manifest.get("size_bytes"), "database_file": db_path.name})
        except BackupError as exc:
            rows.append({"backup_id": backup_id, "status": "INVALID_MANIFEST", "error": str(exc)})
    return sorted(rows, key=lambda row: str(row.get("created_at", "")), reverse=True)


def verify_backup(backup_dir: Path, backup_id: str) -> dict[str, Any]:
    directory = Path(backup_dir).resolve()
    manifest, db_path = _read_manifest(directory, backup_id)
    if not db_path.is_file():
        raise BackupError("Arquivo de banco do backup não encontrado.")
    actual_size = db_path.stat().st_size
    if actual_size != manifest.get("size_bytes"):
        raise BackupError("Tamanho do backup não corresponde ao manifesto.")
    actual_hash = _sha256(db_path)
    expected_hash = manifest.get("sha256")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise BackupError("Hash SHA-256 ausente ou inválido no manifesto.")
    if actual_hash != expected_hash:
        raise BackupError("SHA-256 divergente: backup adulterado ou corrompido.")
    checks = _check_database(db_path)
    return {"backup_id": backup_id, "verified": True, "size_bytes": actual_size,
            "sha256": actual_hash, **checks}


def restore_backup(backup_dir: Path, backup_id: str, destination: Path, *, overwrite: bool = False) -> dict[str, Any]:
    """Restore to a separate target path; never replace the recorded source database."""
    directory = Path(backup_dir).resolve()
    manifest, source_db = _read_manifest(directory, backup_id)
    verification = verify_backup(directory, backup_id)
    target = Path(destination).expanduser().resolve()
    original_source = Path(manifest.get("source_path", "")).expanduser()
    if original_source and target == original_source.resolve():
        raise BackupError("Restauração direta sobre o banco de origem é bloqueada.")
    if target == source_db.resolve():
        raise BackupError("O destino não pode ser o próprio arquivo de backup.")
    if target.exists() and not overwrite:
        raise BackupError(f"Destino já existe; use --overwrite após confirmar: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}-restore-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    temp_target = Path(temp_name)
    try:
        shutil.copyfile(source_db, temp_target)
        _check_database(temp_target)
        if target.exists() and not overwrite:
            raise BackupError(f"Destino passou a existir durante a restauração: {target}")
        os.replace(temp_target, target)
    except Exception:
        temp_target.unlink(missing_ok=True)
        raise
    return {"backup_id": backup_id, "restored_to": str(target), "verified": True,
            "sha256": verification["sha256"], "integrity_check": "ok"}


def prune_backups(backup_dir: Path, *, keep_last: int = 10) -> dict[str, Any]:
    """Remove only older verified backups; invalid artifacts are retained for inspection."""
    if keep_last < 1:
        raise ValueError("keep_last deve ser pelo menos 1.")
    directory = Path(backup_dir).resolve()
    entries = list_backups(directory)
    valid: list[tuple[str, str]] = []
    invalid: list[str] = []
    for entry in entries:
        backup_id = entry["backup_id"]
        if entry.get("status") == "INVALID_MANIFEST":
            invalid.append(backup_id)
            continue
        try:
            verify_backup(directory, backup_id)
            valid.append((str(entry.get("created_at") or ""), backup_id))
        except BackupError:
            invalid.append(backup_id)
    valid.sort(reverse=True)
    removed: list[str] = []
    for _created_at, backup_id in valid[keep_last:]:
        _manifest, db_path = _read_manifest(directory, backup_id)
        db_path.unlink(missing_ok=True)
        (directory / f"{backup_id}.json").unlink(missing_ok=True)
        removed.append(backup_id)
    return {"kept_valid": min(len(valid), keep_last), "removed": removed,
            "invalid_retained_for_inspection": invalid}


def prune_backups_policy(
    backup_dir: Path,
    *,
    daily_days: int = 7,
    weekly_weeks: int = 4,
    monthly_months: int = 12,
    max_bytes: int = 5 * 1024**3,
    dry_run: bool = True,
) -> dict[str, Any]:
    if min(daily_days, weekly_weeks, monthly_months) < 1:
        raise ValueError("Todos os períodos devem ser pelo menos 1.")
    if max_bytes < 1:
        raise ValueError("max_bytes deve ser positivo.")

    directory = Path(backup_dir).resolve()
    valid, invalid = [], []
    for entry in list_backups(directory):
        bid = entry["backup_id"]
        if entry.get("status") == "INVALID_MANIFEST":
            invalid.append(bid)
            continue
        try:
            result = verify_backup(directory, bid)
            manifest, db_path = _read_manifest(directory, bid)
            created = datetime.fromisoformat(str(manifest["created_at"]).replace("Z", "+00:00"))
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            valid.append({
                "backup_id": bid,
                "created": created.astimezone(timezone.utc),
                "size": int(result["size_bytes"]),
            })
        except (BackupError, KeyError, TypeError, ValueError, OSError):
            invalid.append(bid)

    valid.sort(key=lambda x: (x["created"], x["backup_id"]), reverse=True)
    now = datetime.now(timezone.utc)
    today = now.date()
    daily_start = today - timedelta(days=daily_days - 1)
    week_start = today - timedelta(days=today.weekday())
    weekly_start = week_start - timedelta(weeks=weekly_weeks - 1)
    current_month = now.year * 12 + now.month - 1
    monthly_start = current_month - monthly_months + 1

    protected, seen_days, seen_weeks, seen_months = set(), set(), set(), set()
    for item in valid:
        day = item["created"].date()
        if daily_start <= day <= today and day not in seen_days:
            protected.add(item["backup_id"])
            seen_days.add(day)
    for item in valid:
        day = item["created"].date()
        week = day.isocalendar()[:2]
        if weekly_start <= day <= today and week not in seen_weeks:
            protected.add(item["backup_id"])
            seen_weeks.add(week)
    for item in valid:
        dt = item["created"]
        month_num = dt.year * 12 + dt.month - 1
        month = (dt.year, dt.month)
        if monthly_start <= month_num <= current_month and month not in seen_months:
            protected.add(item["backup_id"])
            seen_months.add(month)
    if valid:
        protected.add(valid[0]["backup_id"])

    total = sum(x["size"] for x in valid)
    # Retention is temporal: every verified backup outside all retention windows
    # is eligible for removal, even when the storage cap has not been reached.
    # The storage cap is an alert/diagnostic only; protected backups are never
    # sacrificed to satisfy it.
    selected = [x for x in valid if x["backup_id"] not in protected]
    protected_bytes = sum(x["size"] for x in valid if x["backup_id"] in protected)

    removed = []
    if not dry_run:
        for item in selected:
            # Re-verify immediately before deletion to avoid acting on a backup
            # that changed after the planning pass.
            verify_backup(directory, item["backup_id"])
            _manifest, db_path = _read_manifest(directory, item["backup_id"])
            db_path.unlink()
            (directory / (item["backup_id"] + ".json")).unlink()
            removed.append(item["backup_id"])

    excess = max(0, protected_bytes - max_bytes)
    return {
        "policy": "daily-weekly-monthly",
        "dry_run": dry_run,
        "daily_days": daily_days,
        "weekly_weeks": weekly_weeks,
        "monthly_months": monthly_months,
        "max_bytes": max_bytes,
        "verified_backups": len(valid),
        "verified_bytes": total,
        "projected_bytes_after_policy": protected_bytes,
        "protected_bytes": protected_bytes,
        "protected_backups": sorted(protected),
        "would_remove": [x["backup_id"] for x in selected],
        "removed": removed,
        "invalid_retained_for_inspection": invalid,
        "over_limit_bytes": excess,
        "limit_note": (
            "Limite excedido pelos backups protegidos; nenhum backup protegido será removido."
            if excess else None
        ),
    }
