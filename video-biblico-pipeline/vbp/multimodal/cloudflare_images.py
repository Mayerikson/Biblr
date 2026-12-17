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


def validate_image_payload(payload: bytes) -> None:
    """Reject empty, unsupported, or structurally corrupt JPEG/PNG payloads."""
    if not isinstance(payload, bytes) or not payload:
        raise ImageAdapterError("provider returned an empty or non-byte image")
    is_jpeg = payload.startswith(bytes.fromhex("ffd8ff")) and payload.endswith(bytes.fromhex("ffd9"))
    is_png = (
        payload.startswith(bytes.fromhex("89504e470d0a1a0a"))
        and len(payload) >= 20
        and payload[-8:] == b"\\x00\\x00\\x00\\x00IEND\\xaeB\\x60\\x82"
    )
    if not (is_jpeg or is_png):
        raise ImageAdapterError("provider response is not a structurally complete JPEG/PNG image")
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(payload)) as image:
            image.verify()
    except ImportError:
        return
    except Exception as exc:
        raise ImageAdapterError("provider returned a corrupt image payload") from exc


__all__ = ["CloudflareImageAdapter", "ImageAdapterError", "ImageRequest", "validate_image_payload"]
