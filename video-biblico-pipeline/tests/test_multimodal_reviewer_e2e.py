"""Offline integration of the operator CLI, reviewer CLI and persisted ledger."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from vbp import cli
from vbp.multimodal import AuthorizationLedger
from vbp.multimodal import reviewer_signing
from vbp.multimodal.reviewer_proof import TRUST_SCHEMA


@pytest.mark.parametrize("decision", ["APPROVE", "REJECT"])
def test_offline_review_recovers_from_sqlite_failure(tmp_path, monkeypatch, capsys, decision):
    workspace = tmp_path / "workspace"
    reviewer_dir = tmp_path / "reviewer"
    reviewer_dir.mkdir()
    trust_path = tmp_path / "admin-trust.json"
    private = reviewer_dir / "private.pem"
    public = reviewer_dir / "public.json"
    snapshot = reviewer_dir / "snapshot.json"
    envelope = reviewer_dir / "envelope.json"
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=workspace))
    monkeypatch.setattr(reviewer_signing, "_passphrase",
                        lambda **kwargs: "ephemeral-integration-test-passphrase")

    now = datetime.now(timezone.utc)
    assert cli.main([
        "multimodal", "request", "--provider", "cloudflare", "--model", "flux-test",
        "--capability", "image_generation", "--operation", "generate",
        "--max-cost", "0.25", "--currency", "USD", "--max-calls", "2",
        "--requested-by", "producer", "--expires-at", (now + timedelta(days=1)).isoformat(),
    ]) == 0
    request_id = json.loads(capsys.readouterr().out)["request_id"]
    assert cli.main(["multimodal", "snapshot", "--request-id", request_id,
                     "--output", str(snapshot)]) == 0
    capsys.readouterr()
    assert json.loads(snapshot.read_text(encoding="utf-8"))["request_id"] == request_id

    assert reviewer_signing.main([
        "keygen", "--private-key", str(private), "--public-metadata", str(public),
        "--key-id", "test-reviewer-key", "--subject", "test-reviewer",
    ]) == 0
    capsys.readouterr()
    metadata = json.loads(public.read_text(encoding="utf-8"))
    trust = {"schema": TRUST_SCHEMA, "keys": [{
        **{key: metadata[key] for key in ("key_id", "subject", "role", "public_key")},
        "scopes": [{"provider_id": "cloudflare", "model_id": "flux-test",
                    "capability": "image_generation", "operation": "generate",
                    "currency": "USD", "max_cost": "0.25", "max_calls": 2}],
        "not_before": (now - timedelta(days=1)).isoformat(),
        "expires_at": (now + timedelta(days=2)).isoformat(),
        "revoked": False,
    }]}
    trust_path.write_text(json.dumps(trust), encoding="utf-8")
    assert reviewer_signing.main(["trust-check", "--trust-store", str(trust_path)]) == 0
    capsys.readouterr()

    sign_args = [
        "sign", "--request-snapshot", str(snapshot), "--private-key", str(private),
        "--key-id", "test-reviewer-key", "--subject", "test-reviewer",
        "--decision", decision, "--output", str(envelope),
    ]
    if decision == "REJECT":
        sign_args.extend(["--reason", "synthetic review test"])
    assert reviewer_signing.main(sign_args) == 0
    capsys.readouterr()
    assert reviewer_signing.main([
        "verify", "--request-snapshot", str(snapshot), "--trust-store", str(trust_path),
        "--envelope", str(envelope),
    ]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "VALID_PROOF_NOT_APPLIED"

    db = workspace / "multimodal.sqlite3"

    def ledger():
        return AuthorizationLedger(db, trust_store_path=trust_path)

    def assert_pending():
        state = ledger()
        assert state.list_grant_requests(status="PENDING")[0]["request_id"] == request_id
        assert state.list_grants() == []
        assert state.list_reviewer_decisions() == []

    assert_pending()
    apply_args = ["multimodal", "apply-signed-decision", "--request-id", request_id,
                  "--envelope", str(envelope), "--trust-store", str(trust_path)]

    # Change the administrator trust store after offline verification.
    trust["keys"][0]["revoked"] = True
    trust_path.write_text(json.dumps(trust), encoding="utf-8")
    assert cli.main(apply_args) == 2
    capsys.readouterr()
    assert_pending()
    trust["keys"][0]["revoked"] = False
    trust_path.write_text(json.dumps(trust), encoding="utf-8")

    # Abort the last transaction write after grant/audit rows have been inserted.
    with sqlite3.connect(db) as conn:
        conn.execute("""
            CREATE TRIGGER test_abort_decision BEFORE UPDATE ON multimodal_grant_requests
            BEGIN SELECT RAISE(ABORT, 'synthetic decision failure'); END
        """)
    assert cli.main(apply_args) == 2
    capsys.readouterr()
    assert_pending()
    with sqlite3.connect(db) as conn:
        conn.execute("DROP TRIGGER test_abort_decision")

    # Reopen and submit the exact same signed envelope: rollback must not consume it.
    assert cli.main(apply_args) == 0
    result = json.loads(capsys.readouterr().out)
    status = "APPROVED" if decision == "APPROVE" else "REJECTED"
    assert result["status"] == status
    state = ledger()
    assert state.list_grant_requests(status=status)[0]["request_id"] == request_id
    assert len(state.list_grants()) == (1 if decision == "APPROVE" else 0)
    audit = state.list_reviewer_decisions()
    assert len(audit) == 1
    assert audit[0]["decision_id"] == result["decision_id"]
    assert audit[0]["grant_id"] == result["grant_id"]

    assert cli.main(apply_args) == 2
    capsys.readouterr()
    assert ledger().list_reviewer_decisions() == audit
    assert len(ledger().list_grants()) == (1 if decision == "APPROVE" else 0)
