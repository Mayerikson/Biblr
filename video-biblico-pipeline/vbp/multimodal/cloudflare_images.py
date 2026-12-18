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


MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_PIXELS = 1920 * 1920
INTERNAL_PREVIEW_MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
INTERNAL_PREVIEW_OPERATION = "generate_internal_preview"
INTERNAL_PREVIEW_PROFILE = "dss001-internal-preview"
INTERNAL_PREVIEW_TASKS = frozenset(f"DSS001:cena_{i:03d}" for i in range(1, 5))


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
        internal_preview: bool = False,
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
        self.image_validator = image_validator
        if type(internal_preview) is not bool:
            raise ValueError("internal_preview must be a boolean")
        self.internal_preview = internal_preview
        if internal_preview and (
            provider_id != "cloudflare" or model_id != INTERNAL_PREVIEW_MODEL
            or grant.operation != INTERNAL_PREVIEW_OPERATION
            or grant.editorial_profile_id != INTERNAL_PREVIEW_PROFILE
            or grant.max_cost != 0 or grant.max_calls > 4
            or ledger.get_signed_grant(grant.grant_id) != grant
        ):
            raise ValueError("internal preview requires a signed zero-cost DSS001 grant")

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

        if self.internal_preview and (
            request.task_id not in INTERNAL_PREVIEW_TASKS
            or request.operation_id != INTERNAL_PREVIEW_OPERATION
            or request.editorial_profile_id != INTERNAL_PREVIEW_PROFILE
        ):
            raise ValueError("request is outside the four-scene internal preview scope")
        capability_request = CapabilityRequest(
            task_id=request.task_id,
            capability="image_generation",
            operation=INTERNAL_PREVIEW_OPERATION if self.internal_preview else "generate",
            editorial_profile_id=request.editorial_profile_id,
            mode=RouteMode.MANUAL,
            idempotency_key=request.idempotency_key,
            requested_provider=self.provider_id,
            requested_model=self.model_id,
            privacy_class="remote_allowed",
            require_commercial_use=not self.internal_preview,
        )

        def execute(mark_started):
            # This is the irreversible boundary: no external request precedes it.
            mark_started()
            payload = self.transport(
                self.__account_id, self.__api_token, self.model_id,
                request.prompt, request.width, request.height, request.seed,
            )
            # Built-in limits are mandatory and cannot be bypassed by an
            # injected validator. Custom validators may only add stricter checks.
            validate_image_payload(
                payload,
                expected_width=request.width,
                expected_height=request.height,
            )
            if self.image_validator is not None:
                self.image_validator(payload)
            return payload

        return dispatch_authorized(
            capability_request,
            self.registry,
            self.ledger,
            grant=self.grant,
            executor=execute,
        )


def _validate_png_chunks(payload: bytes) -> tuple[int, int]:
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
    width = height = 0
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
    return width, height


def validate_image_payload(
    payload: bytes,
    *,
    expected_width: int | None = None,
    expected_height: int | None = None,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> None:
    """Validate bounded JPEG/PNG payloads and enforce decoded dimensions.

    PNG framing and IHDR dimensions are checked without optional dependencies.
    JPEG requires Pillow for a real decoder; marker-only acceptance is unsafe.
    """
    if not isinstance(payload, bytes) or not payload:
        raise ImageAdapterError("provider returned an empty or non-byte image")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    if len(payload) > max_bytes:
        raise ImageAdapterError(f"provider image exceeds the {max_bytes}-byte limit")

    is_jpeg = payload.startswith(bytes.fromhex("ffd8ff")) and payload.endswith(bytes.fromhex("ffd9"))
    is_png = payload.startswith(bytes.fromhex("89504e470d0a1a0a"))
    if not (is_jpeg or is_png):
        raise ImageAdapterError("provider response is not a structurally complete JPEG/PNG image")

    dimensions = _validate_png_chunks(payload) if is_png else None
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(payload)) as image:
            actual_dimensions = image.size
            image.verify()
    except ImportError as exc:
        if is_jpeg:
            raise ImageAdapterError(
                "Pillow is required to validate JPEG payloads safely"
            ) from exc
        actual_dimensions = dimensions
    except Exception as exc:
        raise ImageAdapterError("provider returned a corrupt image payload") from exc

    if actual_dimensions is None:
        raise ImageAdapterError("provider image dimensions could not be verified")
    width, height = actual_dimensions
    if (
        isinstance(width, bool) or isinstance(height, bool)
        or not isinstance(width, int) or not isinstance(height, int)
        or width < 1 or height < 1
        or width > 1920 or height > 1920
        or width * height > MAX_IMAGE_PIXELS
    ):
        raise ImageAdapterError("provider image dimensions exceed the allowed bounds")
    if expected_width is not None and width != expected_width:
        raise ImageAdapterError("provider image width does not match the requested width")
    if expected_height is not None and height != expected_height:
        raise ImageAdapterError("provider image height does not match the requested height")


__all__ = ["CloudflareImageAdapter", "ImageAdapterError", "ImageRequest", "validate_image_payload"]

