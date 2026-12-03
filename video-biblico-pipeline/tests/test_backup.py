import json
import sqlite3

import pytest

from vbp.backup import (
    BackupError, create_backup, list_backups, prune_backups,
    restore_backup, verify_backup,
)


def make_database(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE records (id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("INSERT INTO records(value) VALUES ('persistir')")
    conn.commit()
    return conn


def test_backup_is_consistent_with_wal_and_verifiable(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.execute("INSERT INTO records(value) VALUES ('wal-data')")
    conn.commit()
    manifest = create_backup(source, tmp_path / "backups")
    result = verify_backup(tmp_path / "backups", manifest["backup_id"])
    assert result["verified"] is True
    assert result["integrity_check"] == "ok"
    assert result["foreign_key_violations"] == 0
    with sqlite3.connect(tmp_path / "backups" / manifest["database_file"]) as check:
        assert check.execute("SELECT value FROM records ORDER BY id").fetchall() == [
            ("persistir",), ("wal-data",)
        ]
    conn.close()


def test_restore_creates_separate_database_without_touching_source(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifest = create_backup(source, backup_dir)
    destination = tmp_path / "restore" / "restored.sqlite3"
    result = restore_backup(backup_dir, manifest["backup_id"], destination)
    assert result["verified"] is True
    with sqlite3.connect(destination) as restored:
        assert restored.execute("SELECT value FROM records").fetchone()[0] == "persistir"
    with sqlite3.connect(source) as original:
        assert original.execute("SELECT count(*) FROM records").fetchone()[0] == 1


def test_restore_refuses_to_overwrite_source_database(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifest = create_backup(source, backup_dir)
    with pytest.raises(BackupError, match="banco de origem"):
        restore_backup(backup_dir, manifest["backup_id"], source, overwrite=True)


def test_restore_requires_explicit_overwrite_for_existing_target(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifest = create_backup(source, backup_dir)
    destination = tmp_path / "existing.sqlite3"
    destination.write_bytes(b"keep-me")
    with pytest.raises(BackupError, match="Destino já existe"):
        restore_backup(backup_dir, manifest["backup_id"], destination)
    assert destination.read_bytes() == b"keep-me"


def test_verify_detects_tampered_backup(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifest = create_backup(source, backup_dir)
    db_path = backup_dir / manifest["database_file"]
    db_path.write_bytes(db_path.read_bytes() + b"tamper")
    with pytest.raises(BackupError, match="Tamanho"):
        verify_backup(backup_dir, manifest["backup_id"])


def test_verify_detects_manifest_hash_mismatch(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifest = create_backup(source, backup_dir)
    manifest_path = backup_dir / f"{manifest['backup_id']}.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["sha256"] = "0" * 64
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(BackupError, match="SHA-256 divergente"):
        verify_backup(backup_dir, manifest["backup_id"])


def test_list_returns_created_backups(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    first = create_backup(source, backup_dir)
    second = create_backup(source, backup_dir)
    rows = list_backups(backup_dir)
    assert {row["backup_id"] for row in rows} == {first["backup_id"], second["backup_id"]}


def test_prune_keeps_requested_number_of_verified_backups(tmp_path):
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    backup_dir = tmp_path / "backups"
    manifests = [create_backup(source, backup_dir) for _ in range(3)]
    result = prune_backups(backup_dir, keep_last=1)
    assert result["kept_valid"] == 1
    assert len(result["removed"]) == 2
    remaining = list_backups(backup_dir)
    assert len(remaining) == 1
    assert remaining[0]["backup_id"] in {m["backup_id"] for m in manifests}


def test_prune_requires_at_least_one_backup_to_keep(tmp_path):
    with pytest.raises(ValueError, match="pelo menos 1"):
        prune_backups(tmp_path / "backups", keep_last=0)


def test_invalid_manifest_is_reported_and_not_pruned(tmp_path):
    backup_dir = tmp_path / "backups"
    backup_dir.mkdir()
    invalid = backup_dir / "not-a-backup.json"
    invalid.write_text("{}", encoding="utf-8")
    result = prune_backups(backup_dir, keep_last=1)
    assert result["invalid_retained_for_inspection"] == ["not-a-backup"]
    assert invalid.exists()


def test_restore_rejects_path_traversal_backup_id(tmp_path):
    with pytest.raises(BackupError, match="Identificador"):
        verify_backup(tmp_path / "backups", "../state")


def test_policy_dry_run_never_deletes_backups(tmp_path):
    from vbp.backup import prune_backups_policy
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    folder = tmp_path / "backups"
    one = create_backup(source, folder)
    two = create_backup(source, folder)
    result = prune_backups_policy(folder, daily_days=1, weekly_weeks=1,
                                  monthly_months=1, max_bytes=1, dry_run=True)
    assert result["dry_run"]
    assert (folder / one["database_file"]).exists()
    assert (folder / two["database_file"]).exists()


def test_policy_apply_preserves_latest_and_invalid_manifest(tmp_path):
    from datetime import datetime, timezone, timedelta
    from vbp.backup import prune_backups_policy
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    folder = tmp_path / "backups"
    old = create_backup(source, folder)
    mp = folder / (old["backup_id"] + ".json")
    data = json.loads(mp.read_text(encoding="utf-8"))
    data["created_at"] = (datetime.now(timezone.utc) - timedelta(days=500)).isoformat()
    mp.write_text(json.dumps(data), encoding="utf-8")
    newest = create_backup(source, folder)
    invalid = folder / "broken.json"
    invalid.write_text("{}", encoding="utf-8")
    result = prune_backups_policy(folder, daily_days=1, weekly_weeks=1,
                                  monthly_months=1, max_bytes=1, dry_run=False)
    assert old["backup_id"] in result["removed"]
    assert (folder / newest["database_file"]).exists()
    assert invalid.exists()
    assert "broken" in result["invalid_retained_for_inspection"]


def test_policy_rejects_invalid_parameters(tmp_path):
    from vbp.backup import prune_backups_policy
    with pytest.raises(ValueError):
        prune_backups_policy(tmp_path / "backups", daily_days=0)
    with pytest.raises(ValueError):
        prune_backups_policy(tmp_path / "backups", max_bytes=0)


def test_policy_reports_protected_storage_overage(tmp_path):
    from vbp.backup import prune_backups_policy
    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    folder = tmp_path / "backups"
    create_backup(source, folder)
    result = prune_backups_policy(folder, daily_days=1, weekly_weeks=1,
                                  monthly_months=1, max_bytes=1, dry_run=True)
    assert result["protected_backups"]
    assert result["over_limit_bytes"] > 0



def test_policy_removes_expired_backups_even_below_storage_limit(tmp_path):
    from datetime import datetime, timezone, timedelta
    from vbp.backup import prune_backups_policy

    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    folder = tmp_path / "backups"
    expired = create_backup(source, folder)
    manifest_path = folder / f"{expired['backup_id']}.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["created_at"] = (datetime.now(timezone.utc) - timedelta(days=500)).isoformat()
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    latest = create_backup(source, folder)

    result = prune_backups_policy(
        folder, daily_days=7, weekly_weeks=4, monthly_months=12,
        max_bytes=5 * 1024**3, dry_run=True,
    )

    assert expired["backup_id"] in result["would_remove"]
    assert latest["backup_id"] in result["protected_backups"]
    assert result["over_limit_bytes"] == 0
    # Dry-run reports the candidate but never deletes it.
    assert (folder / expired["database_file"]).exists()
    assert manifest_path.exists()


def test_policy_apply_removes_expired_backups_but_never_protected_ones(tmp_path):
    from datetime import datetime, timezone, timedelta
    from vbp.backup import prune_backups_policy

    source = tmp_path / "state.sqlite3"
    conn = make_database(source)
    conn.close()
    folder = tmp_path / "backups"
    expired = create_backup(source, folder)
    manifest_path = folder / f"{expired['backup_id']}.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    data["created_at"] = (datetime.now(timezone.utc) - timedelta(days=500)).isoformat()
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    latest = create_backup(source, folder)

    result = prune_backups_policy(
        folder, daily_days=7, weekly_weeks=4, monthly_months=12,
        max_bytes=1, dry_run=False,
    )

    assert expired["backup_id"] in result["removed"]
    assert not (folder / expired["database_file"]).exists()
    assert not manifest_path.exists()
    assert (folder / latest["database_file"]).exists()
    assert (folder / f"{latest['backup_id']}.json").exists()
    assert result["over_limit_bytes"] > 0
    assert "nenhum backup protegido será removido" in result["limit_note"]
