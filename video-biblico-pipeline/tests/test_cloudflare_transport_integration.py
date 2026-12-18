"""End-to-end offline contract tests for the governed Cloudflare image path."""
import base64
import json
import struct
import zlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.multimodal import (
    AuthorizationGrant,
    AuthorizationLedger,
    CloudflareImageAdapter,
    CloudflareWorkersAITransport,
    ImageRequest,
    PriceQuote,
    ProviderCapability,
    ProviderRegistry,
)
from vbp.multimodal.cloudflare_transport import CloudflareTransportError


# Synthetic grants must be current when the adapter uses the real UTC clock.
NOW = datetime.now(timezone.utc)
ACCOUNT = "a" * 32
TOKEN = "offline-test-token"
MODEL = "@cf/black-forest-labs/flux-2-klein-4b"


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def _solid_png(width: int, height: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    scanline = bytes([0]) + bytes(width * 3)
    raw = scanline * height
    return (
        bytes.fromhex("89504e470d0a1a0a")
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw))
        + _chunk(b"IEND", b"")
    )


class FakeResponse:
    def __init__(self, body: bytes, *, status: int = 200):
        self.status = status
        self.headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Content-Length": str(len(body)),
        }
        self.body = body
        self.read_calls = 0

    def read(self, size: int) -> bytes:
        self.read_calls += 1
        result, self.body = self.body[:size], self.body[size:]
        return result


class FakeConnection:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.host = None
        self.timeout = None
        self.request_args = None
        self.closed = False

    def request(self, method, path, *, body, headers):
        self.request_args = (method, path, body, headers)

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


def _build_adapter(tmp_path, connection):
    quote = PriceQuote(
        estimated_cost=Decimal("0.01"),
        currency="USD",
        unit="synthetic-test-operation",
        source="synthetic fixture only; not a production tariff",
        verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1),
    )
    provider = ProviderCapability(
        provider_id="cloudflare",
        model_id=MODEL,
        capabilities=frozenset({"image_generation"}),
        operations=frozenset({"generate"}),
        price=quote,
        enabled=True,
        privacy_classes=frozenset({"remote_allowed"}),
        commercial_use=True,
        commercial_terms_source="synthetic test fixture only",
        commercial_terms_verified_at=NOW - timedelta(hours=1),
        commercial_terms_valid_until=NOW + timedelta(days=1),
    )
    registry = ProviderRegistry([provider])
    grant = AuthorizationGrant(
        grant_id="offline-transport-test-grant",
        provider_id="cloudflare",
        model_id=MODEL,
        capability="image_generation",
        operation="generate",
        max_cost=Decimal("0.02"),
        currency="USD",
        approved_by="test-owner",
        approved_at=NOW - timedelta(hours=1),
        expires_at=NOW + timedelta(days=1),
        max_calls=2,
        editorial_profile_id="biblr-biblical",
    )
    ledger = AuthorizationLedger(tmp_path / "multimodal.sqlite3")
    # Seed the synthetic fixture through the private persistence primitive;
    # public grant issuance intentionally remains fail-closed.
    ledger._persist_grant(grant)

    def factory(host, *, timeout):
        connection.host = host
        connection.timeout = timeout
        return connection

    transport = CloudflareWorkersAITransport(
        timeout=2.0,
        connection_factory=factory,
    )
    adapter = CloudflareImageAdapter(
        account_id=ACCOUNT,
        api_token=TOKEN,
        model_id=MODEL,
        registry=registry,
        ledger=ledger,
        grant=grant,
        transport=transport,
    )
    return adapter, ledger


def _request(key="offline-transport-e2e"):
    return ImageRequest(
        task_id="DSS001:scene-001",
        operation_id="scene-001",
        editorial_profile_id="biblr-biblical",
        idempotency_key=key,
        prompt="A documentary landscape at dawn",
        width=1024,
        height=576,
        seed=17,
    )


def test_real_transport_is_wired_through_governed_adapter_without_network(tmp_path):
    image = _solid_png(1024, 576)
    body = json.dumps({
        "success": True,
        "errors": [],
        "messages": [],
        "result": {"image": base64.b64encode(image).decode("ascii")},
    }).encode("utf-8")
    response = FakeResponse(body)
    connection = FakeConnection(response)
    adapter, ledger = _build_adapter(tmp_path, connection)

    receipt = adapter.generate(_request())

    assert receipt.value == image
    assert receipt.reservation_status == "SETTLED_ESTIMATED"
    assert connection.host == "api.cloudflare.com"
    assert connection.timeout == 2.0
    method, path, request_body, headers = connection.request_args
    assert method == "POST"
    assert path == f"/client/v4/accounts/{ACCOUNT}/ai/run/{MODEL}"
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert b'name="prompt"' in request_body
    assert b"A documentary landscape at dawn" in request_body
    assert response.read_calls >= 1
    assert connection.closed
    assert ledger.list_reservations(limit=1)[0]["status"] == "SETTLED_ESTIMATED"


def test_provider_error_after_dispatch_is_unknown_and_idempotently_blocked(tmp_path):
    response = FakeResponse(b"provider error must not be read or exposed", status=429)
    connection = FakeConnection(response)
    adapter, ledger = _build_adapter(tmp_path, connection)

    with pytest.raises(CloudflareTransportError, match="HTTP 429") as error:
        adapter.generate(_request("offline-transport-error"))
    assert TOKEN not in str(error.value)
    assert response.read_calls == 0
    assert connection.closed
    reservation = ledger.list_reservations(limit=1)[0]
    assert reservation["status"] == "UNKNOWN"

    with pytest.raises(PermissionError, match="idempotency_key_already_used"):
        adapter.generate(_request("offline-transport-error"))
    assert response.read_calls == 0
    assert ledger.list_reservations(limit=1)[0]["status"] == "UNKNOWN"
