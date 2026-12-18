"""Cloudflare image-generation adapter behind the shared authorization dispatcher.

This module contains no implicit network client. Callers inject the transport so
unit tests remain offline and production wiring stays explicit.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from .contracts import AuthorizationGrant, CapabilityRequest, RouteMode
from .dispatcher import DispatchReceipt, dispatch_authorized
from .ledger import AuthorizationLedger
from .registry import ProviderRegistry


class ImageAdapterError(RuntimeError):
    """The provider returned an invalid image payload."""


@dataclass(frozen=True)
class ImageRequest:
    task_id: str
    operation_id: str
    editorial_profile_id: str
    idempotency_key: str
    prompt: str
    width: int
    height: int
    seed: int


class CloudflareImageAdapter:
    """One-shot Cloudflare image dispatch with exact model and owner grant scope.

    The injected transport is called only after the ledger has reserved budget
    and `mark_started()` has been recorded. No retry or provider fallback is
    performed here. Credentials are held only by this adapter instance and are
    never copied into registry metadata, request contracts, or receipts.
    """

    def __init__(
        self,
        *,
        account_id: str,
        api_token: str,
        model_id: str,
        registry: ProviderRegistry,
        ledger: AuthorizationLedger,
        grant: AuthorizationGrant,
        transport: Callable[[str, str, str, str, int, int, int], bytes],
        provider_id: str = "cloudflare",
        image_validator: Callable[[bytes], None] | None = None,
    ) -> None:
        for name, value in (
            ("account_id", account_id), ("api_token", api_token),
            ("model_id", model_id), ("provider_id", provider_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not callable(transport):
            raise TypeError("transport must be callable")
        self.__account_id = account_id
        self.__api_token = api_token
        self.model_id = model_id
        self.provider_id = provider_id
        self.registry = registry
        self.ledger = ledger
        self.grant = grant
        self.transport = transport
        self.image_validator = image_validator or validate_image_payload

    def generate(self, request: ImageRequest) -> DispatchReceipt:
        if not isinstance(request, ImageRequest):
            raise TypeError("request must be an ImageRequest")
        if not request.prompt.strip():
            raise ValueError("image prompt is required")
        if (
            isinstance(request.width, bool) or not isinstance(request.width, int)
            or isinstance(request.height, bool) or not isinstance(request.height, int)
            or not 256 <= request.width <= 1920
            or not 256 <= request.height <= 1920
            or request.width % 16 or request.height % 16
        ):
            raise ValueError("image dimensions must be 256..1920 and multiples of 16")
        if isinstance(request.seed, bool) or not isinstance(request.seed, int):
            raise ValueError("image seed must be an integer")

        capability_request = CapabilityRequest(
            task_id=request.task_id,
            capability="image_generation",
            operation="generate",
            editorial_profile_id=request.editorial_profile_id,
            mode=RouteMode.MANUAL,
            idempotency_key=request.idempotency_key,
            requested_provider=self.provider_id,
            requested_model=self.model_id,
            privacy_class="remote_allowed",
            require_commercial_use=True,
        )

        def execute(mark_started):
            # This is the irreversible boundary: no external request precedes it.
            mark_started()
            payload = self.transport(
                self.__account_id, self.__api_token, self.model_id,
                request.prompt, request.width, request.height, request.seed,
            )
            self.image_validator(payload)
            return payload

        return dispatch_authorized(
            capability_request,
            self.registry,
            self.ledger,
            grant=self.grant,
            executor=execute,
        )


def _validate_png_chunks(payload: bytes) -> None:
    """Validate PNG chunk framing, ordering, CRCs and terminal IEND without Pillow."""
    import struct
    import zlib

    offset = 8
    seen_ihdr = False
    seen_idat = False
    seen_plte = False
    idat_closed = False
    idat_bytes = 0
    seen_iend = False
    color_type = None
    known_critical = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}
    while offset < len(payload):
        if len(payload) - offset < 12:
            raise ImageAdapterError("PNG contains a truncated chunk header")
        length = struct.unpack(">I", payload[offset:offset + 4])[0]
        chunk_type = payload[offset + 4:offset + 8]
        chunk_end = offset + 12 + length
        if chunk_end > len(payload):
            raise ImageAdapterError("PNG contains a truncated chunk payload")
        chunk_data = payload[offset + 8:offset + 8 + length]
        expected_crc = struct.unpack(">I", payload[offset + 8 + length:chunk_end])[0]
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ImageAdapterError("PNG chunk CRC mismatch")
        if not seen_ihdr:
            if chunk_type != b"IHDR" or length != 13:
                raise ImageAdapterError("PNG must begin with a valid IHDR chunk")
            width, height = struct.unpack(">II", chunk_data[:8])
            bit_depth, color_type, compression, filtering, interlace = chunk_data[8:13]
            valid_depths = {
                0: {1, 2, 4, 8, 16},
                2: {8, 16},
                3: {1, 2, 4, 8},
                4: {8, 16},
                6: {8, 16},
            }
            if width < 1 or height < 1:
                raise ImageAdapterError("PNG dimensions must be positive")
            if color_type not in valid_depths or bit_depth not in valid_depths[color_type]:
                raise ImageAdapterError("PNG IHDR has an invalid bit-depth/color-type combination")
            if compression != 0 or filtering != 0 or interlace not in (0, 1):
                raise ImageAdapterError("PNG IHDR has unsupported compression, filter or interlace method")
            seen_ihdr = True
        elif chunk_type == b"IHDR":
            raise ImageAdapterError("PNG must contain exactly one IHDR chunk")
        if len(chunk_type) != 4 or any(
            not (65 <= byte <= 90 or 97 <= byte <= 122) for byte in chunk_type
        ):
            raise ImageAdapterError("PNG contains an invalid chunk type")
        if chunk_type[2] & 0x20:
            raise ImageAdapterError("PNG chunk reserved bit must be zero")
        if chunk_type[0] & 0x20 == 0 and chunk_type not in known_critical:
            raise ImageAdapterError("PNG contains an unknown critical chunk")
        if chunk_type == b"PLTE":
            if (
                seen_plte or seen_idat or length == 0 or length % 3 or length > 768
                or color_type in (0, 4)
                or (color_type == 3 and length // 3 > (1 << bit_depth))
            ):
                raise ImageAdapterError("PNG PLTE chunk has invalid position, duplication or length")
            seen_plte = True
        if chunk_type == b"IDAT":
            if color_type == 3 and not seen_plte:
                raise ImageAdapterError("indexed-color PNG requires PLTE before IDAT")
            if idat_closed:
                raise ImageAdapterError("PNG IDAT chunks must be consecutive")
            seen_idat = True
            idat_bytes += length
        elif seen_idat and chunk_type != b"IEND":
            idat_closed = True
        if chunk_type == b"IEND":
            if length != 0 or not seen_idat or idat_bytes == 0 or chunk_end != len(payload):
                raise ImageAdapterError("PNG IEND must be empty, follow IDAT and end the file")
            seen_iend = True
            break
        offset = chunk_end
    if not (seen_ihdr and seen_idat and seen_iend):
        raise ImageAdapterError("PNG is missing IHDR, IDAT or IEND")


def validate_image_payload(payload: bytes) -> None:
    """Reject empty, unsupported, or structurally corrupt JPEG/PNG payloads."""
    if not isinstance(payload, bytes) or not payload:
        raise ImageAdapterError("provider returned an empty or non-byte image")
    is_jpeg = payload.startswith(bytes.fromhex("ffd8ff")) and payload.endswith(bytes.fromhex("ffd9"))
    is_png = payload.startswith(bytes.fromhex("89504e470d0a1a0a"))
    if is_png:
        _validate_png_chunks(payload)
    if not (is_jpeg or is_png):
        raise ImageAdapterError("provider response is not a structurally complete JPEG/PNG image")
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(payload)) as image:
            image.verify()
    except ImportError as exc:
        # PNG chunk framing is independently checked above. JPEG marker
        # framing alone is not a safe decoder: SOI/EOI can surround malformed
        # segments, so fail closed when Pillow is unavailable.
        if is_jpeg:
            raise ImageAdapterError(
                "JPEG validation requires Pillow; refusing marker-only validation"
            ) from exc
        return
    except Exception as exc:
        raise ImageAdapterError("provider returned a corrupt image payload") from exc


__all__ = ["CloudflareImageAdapter", "ImageAdapterError", "ImageRequest", "validate_image_payload"]
