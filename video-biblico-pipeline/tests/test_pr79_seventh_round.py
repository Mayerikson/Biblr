"""Synthetic gateway regressions for Charon dispatch ordering."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier, Event
import time

import pytest

from test_charon_homologation import original
from test_pr79_sixth_round import charon_accepted
from vbp import voice_authority as authority, voices


pytestmark = pytest.mark.usefixtures("voice_authority")


@pytest.fixture
def active(charon_accepted, voice_authority, monkeypatch):
    root, folder, _, pin = charon_accepted
    calls = []

    def transport(request):
        calls.append(request)
        return b"fixture", "audio/wav"

    voice_authority.transport = transport
    monkeypatch.setattr(voices, "_dispatch_voice", lambda *_: pytest.fail("local transport"))
    return root, folder.name, pin, calls


def test_revocation_in_original_race_prevents_gateway_send(active, monkeypatch):
    root, profile, pin, calls = active
    context = voices.prepare_selected_voice(root, profile, "gemini")
    waiting, resume = Event(), Event()
    validate = voices.validate_charon_text

    def pause(text, current):
        validate(text, current)
        waiting.set()
        assert resume.wait(5)

    monkeypatch.setattr(voices, "validate_charon_text", pause)
    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(voices.synthesize_selected_voice, "teste", context)
        assert waiting.wait(5)
        authority.record_charon_decision(pin, "revoke", "fixture race")
        resume.set()
        with pytest.raises(voices.TTSProductionBlocked):
            job.result(timeout=5)
    assert calls == []


def test_revocation_during_preparation(active, monkeypatch):
    root, profile, pin, calls = active
    check = voices.require_charon_decision

    def revoke_then_read(*args):
        authority.record_charon_decision(pin, "revoke", "fixture")
        check(*args)

    monkeypatch.setattr(voices, "require_charon_decision", revoke_then_read)
    with pytest.raises(ValueError, match="revogada"):
        voices.prepare_selected_voice(root, profile, "gemini")
    assert calls == []


def test_revocation_wins_after_ticket_issuance(active, voice_authority, monkeypatch):
    root, profile, pin, calls = active
    context = voices.prepare_selected_voice(root, profile, "gemini")
    waiting, resume = Event(), Event()
    issue = voice_authority.issue_charon_dispatch

    def pause(request):
        ticket = issue(request)
        waiting.set()
        assert resume.wait(5)
        return ticket

    monkeypatch.setattr(voice_authority, "issue_charon_dispatch", pause)
    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(voices.synthesize_selected_voice, "teste", context)
        assert waiting.wait(5)
        authority.record_charon_decision(pin, "revoke", "fixture after ticket")
        resume.set()
        with pytest.raises(voices.TTSProductionBlocked):
            job.result(timeout=5)
    assert calls == []
    assert not voice_authority.operations


def test_dispatch_wins_once_started_then_revoke_blocks_later_calls(active, voice_authority, monkeypatch):
    root, profile, pin, calls = active
    context = voices.prepare_selected_voice(root, profile, "gemini")
    waiting, resume = Event(), Event()
    transport = voice_authority.transport

    def pause(request):
        assert voice_authority.operations[request.operation_id] == "STARTED"
        waiting.set()
        assert resume.wait(5)
        return transport(request)

    monkeypatch.setattr(voice_authority, "transport", pause)
    with ThreadPoolExecutor(1) as pool:
        job = pool.submit(voices.synthesize_selected_voice, "teste", context)
        assert waiting.wait(5)
        authority.record_charon_decision(pin, "revoke", "fixture after start")
        resume.set()
        assert job.result(timeout=5) == (b"fixture", "audio/wav")
    with pytest.raises(voices.TTSProductionBlocked, match="revogada"):
        voices.synthesize_selected_voice("teste", context)
    assert len(calls) == 1
    assert tuple(voice_authority.operations.values()) == ("COMPLETED",)


def _request(active, operation="same-operation"):
    root, profile, pin, _ = active
    context = voices.prepare_selected_voice(root, profile, "gemini")
    return authority.CharonDispatch(operation, pin, "teste", "gemini", "Charon", voices.CHARON_MODEL,
                                    context["reference_sha256"], "episode_narration", "teste", context["style"])


@pytest.mark.parametrize("alteration", [
    {"voice": "Kore"}, {"model": "different-model"}, {"purpose": "benchmark"},
    {"text": "changed"}, {"reference_sha256": "0" * 64}, {"operation_id": "another-operation"},
])
def test_gateway_does_not_accept_token_for_other_scope(active, voice_authority, alteration):
    request = _request(active)
    ticket = voice_authority.issue_charon_dispatch(request)
    with pytest.raises(authority.DispatchDenied):
        voice_authority.dispatch_charon(ticket, replace(request, **alteration))
    assert not active[-1]


def test_expired_token_is_rejected_at_gateway(active, voice_authority):
    request = _request(active)
    ticket = voice_authority.issue_charon_dispatch(request)
    _, version = voice_authority.tickets[ticket.token]
    expired = replace(ticket, expires_at=time.time() - 1)
    voice_authority.tickets[ticket.token] = (expired, version)
    with pytest.raises(authority.DispatchDenied):
        voice_authority.dispatch_charon(expired, request)
    assert not active[-1]


def test_two_concurrent_submissions_only_start_once(active, voice_authority):
    request = _request(active)
    first = voice_authority.issue_charon_dispatch(request)
    assert first == voice_authority.issue_charon_dispatch(request)
    barrier = Barrier(2)

    def submit():
        barrier.wait(timeout=5)
        try:
            voice_authority.dispatch_charon(first, request)
            return "done"
        except authority.DispatchUncertain:
            return "already claimed"

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _: submit(), range(2))) == ["already claimed", "done"]
    with pytest.raises(authority.DispatchUncertain):
        authority.dispatch_charon(request)
    assert len(active[-1]) == 1


@pytest.mark.parametrize("point", ["ticket", "after-start"])
def test_communication_failure_preserves_certainty_boundary(active, voice_authority, monkeypatch, point):
    request = _request(active)
    if point == "ticket":
        def interrupted(_):
            raise TimeoutError
        monkeypatch.setattr(voice_authority, "issue_charon_dispatch", interrupted)
        with pytest.raises(authority.DispatchDenied):
            authority.dispatch_charon(request)
        assert not voice_authority.operations
    else:
        def interrupted(_):
            raise TimeoutError
        monkeypatch.setattr(voice_authority, "transport", interrupted)
        with pytest.raises(authority.DispatchUncertain):
            authority.dispatch_charon(request)
        assert voice_authority.operations[request.operation_id] == "STARTED"
    assert not active[-1]


def test_client_reinitialization_cannot_replay_started_operation(active, voice_authority, monkeypatch):
    root, profile, _, calls = active
    first = voices.prepare_selected_voice(root, profile, "gemini")
    original_transport = voice_authority.transport

    def interrupted(request):
        original_transport(request)
        raise TimeoutError("fixture interruption after send")

    monkeypatch.setattr(voice_authority, "transport", interrupted)
    with pytest.raises(authority.DispatchUncertain):
        voices.synthesize_selected_voice("teste", first)
    # Reconstruct every piece of client context; only the gateway retains the claim.
    rebuilt = voices.prepare_selected_voice(root, profile, "gemini")
    monkeypatch.setattr(voice_authority, "transport", original_transport)
    with pytest.raises(authority.DispatchUncertain):
        voices.synthesize_selected_voice("teste", rebuilt)
    assert len(calls) == 1


@pytest.mark.parametrize("outcome,job_status", [("denied", "RELEASED"), ("unknown", "STARTED")])
def test_paid_pipeline_keeps_uncertain_gateway_reservation(active, cfg, voice_authority, monkeypatch, outcome, job_status):
    from vbp import media
    from vbp.obs import StageResult
    from vbp.state import State

    root, profile, _, calls = active
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    if outcome == "denied":
        voice_authority.transport = None
    else:
        def interrupted(request):
            calls.append(request)
            raise TimeoutError("fixture")
        voice_authority.transport = interrupted
    episode = cfg.workspace / "episodios" / "EP001"
    with pytest.raises(StageResult):
        media.make_narration({"cenas": [{"id": 1, "texto": "teste"}]}, episode, cfg, True)
    with State(cfg.workspace / "estado.sqlite3").conn() as conn:
        assert conn.execute("SELECT status FROM tts_jobs").fetchone()[0] == job_status
    assert len(calls) == int(outcome == "unknown")
