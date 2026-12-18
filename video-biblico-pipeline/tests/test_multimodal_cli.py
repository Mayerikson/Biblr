import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from vbp import cli


def test_multimodal_audit_cli_uses_configured_workspace(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    assert cli.main(["multimodal", "audit"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["grants_total"] == 0
    assert result["grant_requests_by_status"] == {}
    assert (tmp_path / "multimodal.sqlite3").exists()


def test_multimodal_request_cli_creates_pending_only(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    expires_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat().replace("+00:00", "Z")
    code = cli.main([
        "multimodal", "request",
        "--provider", "cloudflare", "--model", "flux-test",
        "--capability", "image_generation", "--operation", "generate",
        "--max-cost", "0.25", "--currency", "USD",
        "--requested-by", "producer", "--expires-at", expires_at,
        "--max-calls", "2",
    ])
    assert code == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PENDING"
    assert "nenhuma autorização foi emitida" in result["message"]


def test_multimodal_approval_cli_requires_explicit_confirmation(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    code = cli.main([
        "multimodal", "approve-request",
        "--request-id", "missing", "--approved-by", "reviewer",
    ])
    assert code == 2
    assert "--confirm" in capsys.readouterr().err


def test_multimodal_rejection_cli_requires_explicit_confirmation(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    code = cli.main([
        "multimodal", "reject-request",
        "--request-id", "missing", "--rejected-by", "reviewer",
        "--reason", "scope not approved",
    ])
    assert code == 2
    assert "--confirm" in capsys.readouterr().err

def test_multimodal_approval_cli_fails_closed_even_with_confirmation(tmp_path, monkeypatch, capsys):
    from vbp.multimodal import AuthorizationLedger

    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    ledger = AuthorizationLedger(tmp_path / "multimodal.sqlite3")
    request_id = ledger.request_grant(
        provider_id="cloudflare", model_id="flux-test",
        capability="image_generation", operation="generate",
        max_cost="0.25", currency="USD", requested_by="producer",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )

    code = cli.main([
        "multimodal", "approve-request",
        "--request-id", request_id, "--approved-by", "different-name", "--confirm",
    ])

    assert code == 2
    assert "authenticated reviewer proof" in capsys.readouterr().err
    assert ledger.list_grant_requests(status="PENDING")[0]["request_id"] == request_id
    assert ledger.list_grants() == []

def test_multimodal_rejection_cli_fails_closed_even_with_confirmation(tmp_path, monkeypatch, capsys):
    from vbp.multimodal import AuthorizationLedger

    monkeypatch.setattr(cli, "load_config", lambda _path: SimpleNamespace(workspace=tmp_path))
    ledger = AuthorizationLedger(tmp_path / "multimodal.sqlite3")
    request_id = ledger.request_grant(
        provider_id="cloudflare", model_id="flux-test",
        capability="image_generation", operation="generate",
        max_cost="0.25", currency="USD", requested_by="producer",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )

    code = cli.main([
        "multimodal", "reject-request",
        "--request-id", request_id, "--rejected-by", "different-name",
        "--reason", "policy review", "--confirm",
    ])

    assert code == 2
    assert "authenticated reviewer proof" in capsys.readouterr().err
    assert ledger.list_grant_requests(status="PENDING")[0]["request_id"] == request_id
    assert ledger.list_grant_requests(status="REJECTED") == []


def test_image_grant_requires_explicit_provider_consent(cfg):
    import pytest
    with pytest.raises(ValueError, match="--images-live"):
        cli._configured_image_adapter(cfg, SimpleNamespace(image_grant_id="g", images_live=False))


def test_image_grant_does_not_enable_disabled_multimodal(cfg):
    import pytest
    cfg["imagens"]["provedor"] = "cloudflare"
    with pytest.raises(ValueError, match="desabilitado"):
        cli._configured_image_adapter(cfg, SimpleNamespace(image_grant_id="g", images_live=True))


def test_unsigned_grant_cannot_be_used_by_cli(tmp_path):
    from vbp.multimodal import AuthorizationLedger
    from vbp.multimodal.contracts import AuthorizationGrant
    ledger = AuthorizationLedger(tmp_path / "multimodal.sqlite3")
    now = datetime.now(timezone.utc)
    grant = AuthorizationGrant(
        grant_id="synthetic-unsigned", provider_id="cloudflare", model_id="flux-test",
        capability="image_generation", operation="generate", max_cost="0.25",
        currency="USD", approved_by="fixture", approved_at=now,
        expires_at=now + timedelta(days=1),
    )
    ledger._persist_grant(grant)  # synthetic legacy fixture, not production authorization
    assert ledger.get_grant(grant.grant_id) is not None
    assert ledger.get_signed_grant(grant.grant_id) is None



def test_selected_sample_blocked_returns_nonzero(monkeypatch):
    pipe = SimpleNamespace(
        run=lambda *a, **kw: {"status": "BLOCKED", "run_id": "synthetic"},
        obs=SimpleNamespace(dir=__import__("pathlib").Path("synthetic")),
    )
    monkeypatch.setattr(cli, "_pipeline", lambda *a: pipe)
    args = SimpleNamespace(episode="DSS001", until="RENDER", image_scenes=[1, 2, 3, 4],
                           live=False, publicar_em=None, rebuild_storyboard=False)
    assert cli.cmd_run(None, args) == 1
