"""Offline internal preview authorization and artifact isolation."""
import importlib.util
import struct
import zlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from vbp.assets import Manifest
from vbp.multimodal import AuthorizationGrant, AuthorizationLedger, PriceQuote, ProviderCapability, ProviderRegistry
from vbp.multimodal.cloudflare_images import CloudflareImageAdapter, ImageRequest

spec = importlib.util.spec_from_file_location(
    "dss001_preview", Path(__file__).resolve().parents[1] / "scripts" / "dss001-internal-preview.py")
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


def png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 256, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes((1 + 256 * 3) * 256)))
            + chunk(b"IEND", b""))


def registry(expiry):
    now = datetime.now(timezone.utc)
    return ProviderRegistry([ProviderCapability(
        provider_id="cloudflare", model_id=preview.MODEL,
        capabilities=frozenset({"image_generation"}), operations=frozenset({preview.OPERATION}),
        commercial_use=False, price=PriceQuote(Decimal("0"), "USD", "preview", "test", now, expiry),
    )])


def request(scene, operation=preview.OPERATION, profile=preview.PROFILE):
    return ImageRequest(
        task_id=f"DSS001:cena_{scene:03d}", operation_id=operation,
        editorial_profile_id=profile, idempotency_key=f"scene-{scene}", prompt="test",
        width=256, height=256, seed=1,
    )


def test_owner_signed_preview_not_commercial_and_daily_cap(tmp_path):
    directory = tmp_path / "internal-previews" / "DSS001"
    directory.mkdir(parents=True)
    ledger, grant = preview.signed_owner_grant(SimpleNamespace(workspace=tmp_path), directory, "owner", "a" * 32)
    assert ledger.get_signed_grant(grant.grant_id) == grant
    assert grant.operation == preview.OPERATION and grant.max_cost == 0 and grant.max_calls == 4
    assert not list(directory.rglob("*.pem"))
    calls = []
    adapter = CloudflareImageAdapter(
        account_id="a" * 32, api_token="fake", model_id=preview.MODEL, registry=registry(grant.expires_at),
        ledger=ledger, grant=grant, transport=lambda *args: calls.append(1) or png(),
        internal_preview=True)
    with pytest.raises(ValueError):
        adapter.generate(request(5))
    with pytest.raises(ValueError):
        adapter.generate(request(1, operation="generate"))
    regular = CloudflareImageAdapter(
        account_id="a" * 32, api_token="fake", model_id=preview.MODEL, registry=registry(grant.expires_at),
        ledger=ledger, grant=grant, transport=lambda *args: calls.append(1) or png())
    with pytest.raises(PermissionError):
        regular.generate(request(1))
    assert not calls
    for scene in (1, 2, 3):
        assert adapter.generate(request(scene)).reservation_status == "SETTLED_ESTIMATED"
    with pytest.raises(PermissionError, match="daily or total call limit"):
        adapter.generate(request(4))
    assert len(calls) == 3
    assert preview.signed_owner_grant(SimpleNamespace(workspace=tmp_path), directory, "owner", "a" * 32)[1] == grant


def test_internal_preview_refuses_unsigned_grant(tmp_path):
    now = datetime.now(timezone.utc)
    grant = AuthorizationGrant("unsigned", "cloudflare", preview.MODEL, "image_generation",
                               preview.OPERATION, Decimal("0"), "USD", "owner", now,
                               now + timedelta(days=1), 4, preview.PROFILE)
    ledger = AuthorizationLedger(tmp_path / "ledger.sqlite3")
    ledger._persist_grant(grant)
    with pytest.raises(ValueError, match="signed zero-cost"):
        CloudflareImageAdapter(
            account_id="a" * 32, api_token="fake", model_id=preview.MODEL, registry=registry(grant.expires_at),
            ledger=ledger, grant=grant, transport=lambda *args: pytest.fail("no dispatch"),
            internal_preview=True)


def test_internal_image_provenance_is_not_commercial(tmp_path):
    manifest = Manifest(tmp_path)
    filename = tmp_path / "cena_001.png"
    manifest.publish_cloudflare("cena_001", filename, "key", png(), {
        "provider": "cloudflare_workers_ai", "model": preview.MODEL,
        "reservation_id": "preview", "reservation_status": "SETTLED_ESTIMATED",
        "width": 256, "height": 256, "seed": 1, "prompt_sha256": "a" * 64,
        "generated_at": datetime.now(timezone.utc).isoformat(), "usage_scope": "internal_preview",
    })
    assert manifest.cloudflare_provenance_valid("cena_001", filename, usage_scope="internal_preview")
    assert manifest.reusable("cena_001", filename, "key", usage_scope="internal_preview")
    assert not manifest.cloudflare_provenance_valid("cena_001", filename)
    assert not manifest.reusable("cena_001", filename, "key")
