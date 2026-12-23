"""Operational audiovisual execution tests."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import shutil
import subprocess

import pytest

from vbp.audiovisual_execution import execute_audiovisual
from vbp.multimodal import (
    AuthorizationLedger,
    CapabilityRequest,
    DispatchBlocked,
    DispatchOutcome,
    PriceQuote,
    ProviderCapability,
    ProviderRegistry,
)
from vbp.pilot_native import import_native_manifest


@pytest.fixture
def context(tmp_path):
    now = datetime.now(timezone.utc)

    provider = ProviderCapability(
        provider_id="ffmpeg",
        model_id="testsrc2",
        capabilities={"video_production"},
        operations={"text_to_video"},
        price=PriceQuote(
            Decimal("0"),
            "BRL",
            "operation",
            "Local synthetic fixture",
            now - timedelta(minutes=5),
            now + timedelta(days=1),
        ),
        quality_score=0.8,
        commercial_use=True,
        commercial_terms_source="Synthetic fixture only",
        commercial_terms_verified_at=now - timedelta(minutes=5),
        commercial_terms_valid_until=now + timedelta(days=1),
    )

    request = CapabilityRequest(
        "scene-2",
        "video_production",
        "text_to_video",
        "neutral",
        "automatic",
        "execution-scene-2",
    )

    return {
        "now": now,
        "provider": provider,
        "request": request,
        "ledger": AuthorizationLedger(
            tmp_path / "ledger.sqlite3"
        ),
    }


def execute(context, executor, provider=None, request=None):
    return execute_audiovisual(
        request or context["request"],
        ProviderRegistry([
            provider or context["provider"]
        ]),
        context["ledger"],
        executor=executor,
        now=context["now"],
    )


def test_selected_route_execution(context):
    calls = []

    def executor(request, provider, start):
        assert request.requested_provider == "ffmpeg"
        assert request.requested_model == "testsrc2"
        assert request.currency == "BRL"

        start()
        calls.append(provider.model_id)

        return DispatchOutcome(
            {"ok": True},
            Decimal("0"),
        )

    result = execute(context, executor)

    assert calls == ["testsrc2"]
    assert result["status"] == "EXECUTED_UNVERIFIED"
    assert result["reservation_status"] == "SETTLED"
    assert result["estimated_cost_brl"] == "0"
    assert result["publication_eligible"] is False
    assert result["production_authorized"] is False
    assert result["asset_status"] == "NOT_VERIFIED"


def test_replay_blocked(context):
    calls = []

    def executor(request, provider, start):
        start()
        calls.append(True)
        return DispatchOutcome("done", Decimal("0"))

    execute(context, executor)

    with pytest.raises(DispatchBlocked):
        execute(context, executor)

    assert calls == [True]


@pytest.mark.parametrize("fault", [
    "paid",
    "unknown_price",
    "disabled",
    "commercial_rights",
    "expired_price",
])
def test_ineligible_route_never_executes(context, fault):
    provider = context["provider"]
    calls = []

    if fault == "paid":
        provider = replace(
            provider,
            price=replace(
                provider.price,
                estimated_cost=Decimal("1"),
            ),
        )
    elif fault == "unknown_price":
        provider = replace(provider, price=None)
    elif fault == "disabled":
        provider = replace(provider, enabled=False)
    elif fault == "commercial_rights":
        provider = replace(provider, commercial_use=False)
    elif fault == "expired_price":
        provider = replace(
            provider,
            price=replace(
                provider.price,
                verified_at=context["now"] - timedelta(days=2),
                valid_until=context["now"] - timedelta(days=1),
            ),
        )

    with pytest.raises(PermissionError):
        execute(
            context,
            lambda *args: calls.append(True),
            provider=provider,
        )

    assert calls == []


def test_failure_after_start_is_not_retried(context):
    calls = []

    def executor(request, provider, start):
        start()
        calls.append(True)
        raise TimeoutError("Synthetic execution failure")

    with pytest.raises(TimeoutError):
        execute(context, executor)

    with pytest.raises(DispatchBlocked):
        execute(context, executor)

    assert calls == [True]


def test_overrun_is_not_accepted(context):
    def executor(request, provider, start):
        start()
        return DispatchOutcome(
            "unexpected cost",
            Decimal("0.01"),
        )

    with pytest.raises(PermissionError, match="zero-cost"):
        execute(context, executor)


def test_real_local_mp4_execution_and_import(
    context, tmp_path
):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    if not ffmpeg or not ffprobe:
        pytest.skip("FFmpeg and FFprobe required")

    output = tmp_path / "generated.mp4"

    def executor(request, provider, start):
        start()

        subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-loglevel", "error",
                "-f", "lavfi",
                "-i", "testsrc2=size=320x180:rate=25",
                "-t", "4",
                "-an",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                str(output),
            ],
            check=True,
            timeout=60,
            capture_output=True,
        )

        return DispatchOutcome(
            {"file": str(output)},
            Decimal("0"),
        )

    result = execute(context, executor)

    assert result["reservation_status"] == "SETTLED"
    assert output.is_file()
    assert output.stat().st_size > 0

    digest = hashlib.sha256(
        output.read_bytes()
    ).hexdigest()

    manifest = tmp_path / "manifest.json"

    manifest.write_text(
        json.dumps([{
            "scene": 2,
            "mp4": output.name,
            "sha256": digest,
            "license_name": "Synthetic test fixture",
            "evidence": "Locally generated FFmpeg test pattern",
            "rights_status": "GENERATED",
            "generated_by": result["provider_id"],
            "model": result["model_id"],
        }]),
        encoding="utf-8",
    )

    episode = tmp_path / "EP001"

    imported = import_native_manifest(
        manifest,
        episode,
    )

    relative = imported[2]["file"]

    assert relative == "videos/cena_002.mp4"
    assert hashlib.sha256(
        (episode / relative).read_bytes()
    ).hexdigest() == digest

    assert result["publication_eligible"] is False
