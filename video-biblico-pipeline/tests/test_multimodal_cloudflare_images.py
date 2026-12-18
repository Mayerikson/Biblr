from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from vbp.multimodal import (
    AuthorizationGrant, AuthorizationLedger, PriceQuote, ProviderCapability,
    ProviderRegistry,
)
from vbp.multimodal.cloudflare_images import (
    CloudflareImageAdapter, ImageAdapterError, ImageRequest, validate_image_payload,
)


# Synthetic grants must be current when the adapter uses the real UTC clock.
NOW = datetime.now(timezone.utc)
JPEG = bytes.fromhex("ffd8ff") + b"offline-test-image" + bytes.fromhex("ffd9")


def quote():
    return PriceQuote(
        estimated_cost=Decimal("0.04"), currency="USD", unit="image",
        source="approved test tariff", verified_at=NOW - timedelta(hours=1),
        valid_until=NOW + timedelta(days=1),
    )


def grant(*, max_cost="0.20", max_calls=3, model="flux-test", provider="cloudflare"):
    return AuthorizationGrant(
        grant_id="image-grant", provider_id=provider, model_id=model,
        capability="image_generation", operation="generate",
        max_cost=Decimal(max_cost), currency="USD", approved_by="owner",
        approved_at=NOW - timedelta(hours=1), expires_at=NOW + timedelta(days=1),
        max_calls=max_calls, editorial_profile_id="biblr-biblical",
    )


def registry(*, enabled=True, model="flux-test", provider="cloudflare"):
    return ProviderRegistry([ProviderCapability(
        provider_id=provider, model_id=model,
        capabilities=frozenset({"image_generation"}),
        operations=frozenset({"generate"}), price=quote(),
        quality_score=0.9, enabled=enabled,
        privacy_classes=frozenset({"remote_allowed"}),
        commercial_use=True, commercial_terms_source="approved test terms",
        commercial_terms_verified_at=NOW - timedelta(hours=1),
        commercial_terms_valid_until=NOW + timedelta(days=1),
    )])


def request(key="episode-1-scene-1"):
    return ImageRequest(
        task_id="episode-1-scene-1", operation_id="scene-1",
        editorial_profile_id="biblr-biblical", idempotency_key=key,
        prompt="documentary scene", width=1024, height=576, seed=42,
    )


def adapter(tmp_path, transport, *, providers=None, owner_grant=None, validator=None):
    owner = owner_grant or grant()
    ledger = AuthorizationLedger(tmp_path / "multimodal.sqlite3")
    ledger._persist_grant(owner)
    return CloudflareImageAdapter(
        account_id="account-test", api_token="secret-test",
        model_id="flux-test", registry=providers or registry(),
        ledger=ledger, grant=owner, transport=transport,
        image_validator=validator,
    )


def test_authorized_image_dispatch_marks_start_and_settles_estimate(tmp_path):
    calls = []
    payload = _solid_png(1024, 576)
    item = adapter(tmp_path, lambda *args: calls.append(args) or payload)
    receipt = item.generate(request())
    assert len(calls) == 1
    assert calls[0][0:3] == ("account-test", "secret-test", "flux-test")
    assert receipt.reservation_status == "SETTLED_ESTIMATED"
    assert receipt.value == payload


def test_disabled_provider_never_calls_transport(tmp_path):
    calls = []
    item = adapter(tmp_path, lambda *args: calls.append(args), providers=registry(enabled=False))
    with pytest.raises(PermissionError):
        item.generate(request())
    assert calls == []


def test_missing_or_mismatched_grant_never_calls_transport(tmp_path):
    calls = []
    item = adapter(tmp_path, lambda *args: calls.append(args),
                   owner_grant=grant(model="different-model"))
    with pytest.raises(PermissionError):
        item.generate(request())
    assert calls == []


def test_invalid_dimensions_are_rejected_before_reservation_or_transport(tmp_path):
    calls = []
    item = adapter(tmp_path, lambda *args: calls.append(args))
    invalid = ImageRequest(
        task_id="task", operation_id="scene", editorial_profile_id="biblr-biblical",
        idempotency_key="invalid-dimensions", prompt="scene",
        width=1001, height=576, seed=1,
    )
    with pytest.raises(ValueError, match="multiples of 16"):
        item.generate(invalid)
    assert calls == []


def test_transport_failure_after_start_is_not_retried_and_is_unknown(tmp_path):
    calls = []

    def transport(*args):
        calls.append(1)
        raise TimeoutError("response lost")

    item = adapter(tmp_path, transport)
    with pytest.raises(TimeoutError):
        item.generate(request())
    assert calls == [1]
    # Replaying the same idempotency key is blocked by the shared dispatcher.
    with pytest.raises(PermissionError, match="idempotency_key_already_used"):
        item.generate(request())
    assert calls == [1]


def test_invalid_image_after_transport_is_unknown_and_not_retried(tmp_path):
    calls = []
    item = adapter(
        tmp_path, lambda *args: calls.append(1) or b"not-an-image",
        validator=lambda data: (_ for _ in ()).throw(ImageAdapterError("invalid image")),
    )
    with pytest.raises(ImageAdapterError):
        item.generate(request())
    assert calls == [1]
    with pytest.raises(PermissionError, match="idempotency_key_already_used"):
        item.generate(request())
    assert calls == [1]


def test_actual_transport_credentials_are_not_exposed_in_receipt(tmp_path):
    payload = _solid_png(1024, 576)
    item = adapter(tmp_path, lambda *args: payload)
    receipt = item.generate(request())
    assert "secret-test" not in repr(receipt)
    assert "account-test" not in repr(receipt)


def test_image_request_replay_with_changed_payload_is_not_a_second_dispatch(tmp_path):
    calls = []
    payload = _solid_png(1024, 576)
    item = adapter(tmp_path, lambda *args: calls.append(1) or payload)
    item.generate(request())
    changed = ImageRequest(
        task_id="episode-1-scene-1", operation_id="scene-1",
        editorial_profile_id="biblr-biblical", idempotency_key="episode-1-scene-1",
        prompt="different prompt", width=1024, height=576, seed=43,
    )
    with pytest.raises(PermissionError, match="idempotency_key_already_used"):
        item.generate(changed)
    assert calls == [1]



def test_adapter_enforces_grant_call_limit_under_concurrent_dispatch(tmp_path):
    calls = []
    owner = grant(max_calls=1)
    payload = _solid_png(1024, 576)
    item = adapter(tmp_path, lambda *args: calls.append(1) or payload, owner_grant=owner)

    def run(index):
        try:
            item.generate(request(f"parallel-scene-{index}"))
            return "SETTLED"
        except PermissionError:
            return "BLOCKED"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(run, (1, 2)))

    assert sorted(outcomes) == ["BLOCKED", "SETTLED"]
    assert calls == [1]


@pytest.mark.parametrize("payload", [
    b"",
    bytes.fromhex("ffd8ff") + b"truncated-jpeg",
    bytes.fromhex("89504e470d0a1a0a") + b"truncated-png",
    b"GIF89a" + b"not-supported",
])
def test_structural_image_validation_rejects_truncated_or_unsupported_payloads(payload):
    with pytest.raises(ImageAdapterError):
        validate_image_payload(payload)



def _png_chunk(kind: bytes, data: bytes) -> bytes:
    import struct
    import zlib

    return (
        struct.pack(">I", len(data)) + kind + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def _valid_one_pixel_png() -> bytes:
    import struct
    import zlib

    signature = bytes.fromhex("89504e470d0a1a0a")
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes([0, 255, 0, 0]))
    return signature + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")

def _solid_png(width: int, height: int) -> bytes:
    import struct
    import zlib

    signature = bytes.fromhex("89504e470d0a1a0a")
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    scanline = bytes([0]) + bytes(width * 3)
    raw = scanline * height
    return signature + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", zlib.compress(raw)) + _png_chunk(b"IEND", b"")


def test_adapter_default_validator_checks_dimensions_and_png_integrity(tmp_path):
    payload = _solid_png(256, 256)
    item = adapter(tmp_path, lambda *args: payload)
    request_256 = ImageRequest(
        task_id="episode-1-scene-1", operation_id="scene-1",
        editorial_profile_id="biblr-biblical", idempotency_key="png-256",
        prompt="scene", width=256, height=256, seed=42,
    )
    receipt = item.generate(request_256)
    assert receipt.value == payload
    assert receipt.reservation_status == "SETTLED_ESTIMATED"


def test_adapter_dimension_mismatch_is_unknown_and_not_retried(tmp_path):
    calls = []
    validator_calls = []
    payload = _solid_png(256, 256)
    item = adapter(
        tmp_path,
        lambda *args: calls.append(1) or payload,
        validator=lambda data: validator_calls.append(True),
    )
    mismatch = ImageRequest(
        task_id="episode-1-scene-1", operation_id="scene-1",
        editorial_profile_id="biblr-biblical", idempotency_key="png-mismatch",
        prompt="scene", width=512, height=256, seed=42,
    )
    with pytest.raises(ImageAdapterError, match="width"):
        item.generate(mismatch)
    assert calls == [1]
    assert validator_calls == []  # custom validator cannot bypass core validation
    reservation = item.ledger.list_reservations(limit=1)[0]
    assert reservation["status"] == "UNKNOWN"


def test_png_validator_accepts_complete_crc_checked_png():
    validate_image_payload(_valid_one_pixel_png())

def test_image_payload_rejects_oversized_bytes():
    with pytest.raises(ImageAdapterError, match="byte limit"):
        validate_image_payload(_valid_one_pixel_png(), max_bytes=8)


def test_png_validator_enforces_expected_dimensions():
    payload = _valid_one_pixel_png()
    validate_image_payload(payload, expected_width=1, expected_height=1)
    with pytest.raises(ImageAdapterError, match="width"):
        validate_image_payload(payload, expected_width=2, expected_height=1)


def test_jpeg_marker_pair_alone_is_not_accepted_as_a_valid_image():
    # This fixture has SOI and EOI markers but no valid JPEG segment stream.
    with pytest.raises(ImageAdapterError):
        validate_image_payload(JPEG)


def test_png_validator_rejects_corrupt_chunk_crc():
    payload = bytearray(_valid_one_pixel_png())
    payload[29] ^= 0x01  # First byte of the IHDR CRC.
    with pytest.raises(ImageAdapterError, match="CRC"):
        validate_image_payload(bytes(payload))


def test_png_validator_rejects_trailing_bytes_after_iend():
    with pytest.raises(ImageAdapterError, match="IEND"):
        validate_image_payload(_valid_one_pixel_png() + b"trailing")


def test_png_validator_rejects_nonconsecutive_idat_chunks():
    import struct
    import zlib

    payload = _valid_one_pixel_png()
    offset = 8
    chunks = []
    while offset < len(payload):
        length = struct.unpack(">I", payload[offset:offset + 4])[0]
        end = offset + 12 + length
        chunks.append((payload[offset + 4:offset + 8], payload[offset + 8:offset + 8 + length]))
        offset = end
    idat = next(data for kind, data in chunks if kind == b"IDAT")
    split = max(1, len(idat) // 2)
    malformed = (
        bytes.fromhex("89504e470d0a1a0a")
        + _png_chunk(b"IHDR", next(data for kind, data in chunks if kind == b"IHDR"))
        + _png_chunk(b"IDAT", idat[:split])
        + _png_chunk(b"tEXt", b"Comment\\x00interrupted")
        + _png_chunk(b"IDAT", idat[split:])
        + _png_chunk(b"IEND", b"")
    )
    with pytest.raises(ImageAdapterError, match="consecutive"):
        validate_image_payload(malformed)


def test_png_validator_rejects_unknown_critical_chunk():
    payload = _valid_one_pixel_png()
    ihdr = payload[8:33]
    idat_start = 33
    length = int.from_bytes(payload[idat_start:idat_start + 4], "big")
    idat_end = idat_start + 12 + length
    idat = payload[idat_start:idat_end]
    iend = payload[idat_end:]
    unknown = _png_chunk(b"ABCD", b"unsupported")
    with pytest.raises(ImageAdapterError, match="unknown critical"):
        validate_image_payload(payload[:8] + ihdr + unknown + idat + iend)


def test_png_validator_rejects_nonzero_reserved_chunk_type_bit():
    payload = _valid_one_pixel_png()
    ihdr = payload[8:33]
    idat_start = 33
    length = int.from_bytes(payload[idat_start:idat_start + 4], "big")
    idat_end = idat_start + 12 + length
    idat = payload[idat_start:idat_end]
    iend = payload[idat_end:]
    invalid_type = _png_chunk(b"tEaT", b"reserved-bit")
    with pytest.raises(ImageAdapterError, match="reserved bit"):
        validate_image_payload(payload[:8] + ihdr + invalid_type + idat + iend)


def test_png_validator_rejects_invalid_ihdr_bit_depth_color_pair():
    import struct

    payload = _valid_one_pixel_png()
    ihdr_data = struct.pack(">IIBBBBB", 1, 1, 4, 2, 0, 0, 0)
    idat_start = 33
    length = int.from_bytes(payload[idat_start:idat_start + 4], "big")
    idat_end = idat_start + 12 + length
    malformed = (
        payload[:8] + _png_chunk(b"IHDR", ihdr_data)
        + payload[idat_start:idat_end] + payload[idat_end:]
    )
    with pytest.raises(ImageAdapterError, match="bit-depth/color-type"):
        validate_image_payload(malformed)


def test_png_validator_requires_palette_for_indexed_color():
    import struct

    payload = _valid_one_pixel_png()
    ihdr_data = struct.pack(">IIBBBBB", 1, 1, 8, 3, 0, 0, 0)
    idat_start = 33
    length = int.from_bytes(payload[idat_start:idat_start + 4], "big")
    idat_end = idat_start + 12 + length
    malformed = (
        payload[:8] + _png_chunk(b"IHDR", ihdr_data)
        + payload[idat_start:idat_end] + payload[idat_end:]
    )
    with pytest.raises(ImageAdapterError, match="requires PLTE"):
        validate_image_payload(malformed)



def test_jpeg_fails_closed_when_pillow_is_unavailable(monkeypatch):
    import builtins

    malformed_jpeg = bytes.fromhex("ffd8ff00ffd9")
    real_import = builtins.__import__

    def without_pillow(name, *args, **kwargs):
        if name == "PIL" or name.startswith("PIL."):
            raise ImportError("Pillow intentionally unavailable in test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_pillow)
    with pytest.raises(ImageAdapterError, match="Pillow is required"):
        validate_image_payload(malformed_jpeg)
