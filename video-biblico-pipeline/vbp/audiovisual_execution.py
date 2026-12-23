"""Controlled audiovisual execution through the existing dispatcher."""

from dataclasses import replace
from decimal import Decimal

from .audiovisual_feasibility import preview_audiovisual
from .multimodal.contracts import RouteMode
from .multimodal.dispatcher import dispatch_authorized


NATIVE_OPERATIONS = frozenset({
    "text_to_video",
    "image_to_video",
    "stock_video",
})


def execute_audiovisual(
    request,
    registry,
    ledger,
    *,
    executor,
    available=(),
    now=None,
):
    """Execute one selected zero-cost native audiovisual route.

    The executor is supplied by a trusted application adapter.
    This function does not load arbitrary plugins or credentials.

    A returned result is not artistic acceptance, asset approval,
    production authorization or publication authorization.
    """

    if request.operation not in NATIVE_OPERATIONS:
        raise ValueError("Unsupported native audiovisual operation")

    if not callable(executor):
        raise TypeError("Audiovisual executor must be callable")

    available = tuple(available)

    preview = preview_audiovisual(
        request,
        registry,
        available=available,
        now=now,
    )

    if preview["status"] != "READY_FOR_HUMAN_REVIEW":
        raise PermissionError(
            f"Audiovisual route blocked: {preview.get('reason', preview['status'])}"
        )

    provider_id = preview["provider_id"]
    model_id = preview["model_id"]

    provider = registry.get(provider_id, model_id)

    if (
        provider is None
        or provider.price is None
        or provider.price.currency != "BRL"
        or provider.price.estimated_cost != Decimal("0")
    ):
        raise PermissionError("Verified zero-cost route required")

    selected = replace(
        request,
        mode=RouteMode.MANUAL,
        requested_provider=provider_id,
        requested_model=model_id,
        currency="BRL",
        require_commercial_use=True,
        allow_verified_zero_cost=True,
    )

    def run(mark_started):
        return executor(
            selected,
            provider,
            mark_started,
        )

    receipt = dispatch_authorized(
        selected,
        registry,
        ledger,
        executor=run,
        now=now,
       )

    if receipt.reservation_status == "OVERRUN":
        raise PermissionError(
            "Audiovisual execution exceeded the zero-cost ceiling"
        )
    return {
        "status": "EXECUTED_UNVERIFIED",
        "task_id": request.task_id,
        "idempotency_key": request.idempotency_key,
        "technique": request.operation,
        "provider_id": receipt.decision.provider_id,
        "model_id": receipt.decision.model_id,
        "adapter_version": provider.adapter_version,
        "reservation_id": receipt.reservation_id,
        "reservation_status": receipt.reservation_status,
        "estimated_cost_brl": "0",
        "result": receipt.value,
        "asset_status": "NOT_VERIFIED",
        "artistic_status": "NOT_ASSESSED",
        "production_authorized": False,
        "publication_eligible": False,
    }
