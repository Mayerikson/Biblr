"""Scope, bounded audio and persistent synthetic gateway regressions."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
import json
import os
import subprocess
import sys

import pytest

from test_charon_homologation import original, pin_charon_approval
from test_pr79_sixth_round import charon_accepted
from test_pr79_seventh_round import active, _request
from vbp import voice_authority as authority, voices


pytestmark = pytest.mark.usefixtures("voice_authority")


@pytest.mark.parametrize("change", [
    {"voice": "Kore"}, {"model": "other-model"}, {"purpose": "benchmark"},
    {"text": "outro texto"}, {"reference_sha256": "0" * 64}, {"reviewer": "outro revisor"},
])
def test_incompatible_request_cannot_obtain_fresh_ticket(active, voice_authority, change):
    request = replace(_request(active), **change)
    with pytest.raises(authority.DispatchDenied):
        voice_authority.issue_charon_dispatch(request)
    assert not voice_authority.tickets and not active[-1]


def test_issue_denies_record_divergence_revocation_and_expiry(active, voice_authority, tmp_path):
    request = _request(active)
    raw = voice_authority.approvals[request.pin]
    voice_authority.add_approval(request.pin, raw + b" ")
    with pytest.raises(authority.DispatchDenied):
        voice_authority.issue_charon_dispatch(request)
    voice_authority.add_approval(request.pin, raw)
    authority.record_charon_decision(request.pin, "revoke", "fixture")
    with pytest.raises(authority.DispatchDenied):
        voice_authority.issue_charon_dispatch(request)
    expired = pin_charon_approval(tmp_path, {"reference_sha256": request.reference_sha256},
                                  expires_at="2001-01-01T00:00:00+00:00")["sha256"]
    with pytest.raises(authority.DispatchDenied):
        voice_authority.issue_charon_dispatch(replace(request, pin=expired))
    assert not voice_authority.tickets and not active[-1]


def test_concurrent_valid_issuance_reuses_only_identical_ticket(active, voice_authority):
    request = _request(active)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(voice_authority.issue_charon_dispatch, [request, request])
    assert first == second and len(voice_authority.tickets) == 1
    with pytest.raises(authority.DispatchDenied, match="bound to another scope"):
        voice_authority.issue_charon_dispatch(replace(request, style="different direction"))
    with pytest.raises(authority.DispatchDenied):
        voice_authority.dispatch_charon(first, replace(request, operation_id="another-op"))
    assert voice_authority.dispatch_charon(first, request) == (b"fixture", "audio/wav")
    with pytest.raises(authority.DispatchUncertain):
        voice_authority.dispatch_charon(second, request)
    assert len(active[-1]) == 1


def test_unavailable_authority_blocks_issuance_without_transport(active, monkeypatch):
    request = _request(active)

    def unavailable():
        raise OSError("fixture")

    monkeypatch.setattr(authority, "get_authority", unavailable)
    with pytest.raises(authority.DispatchDenied):
        authority.dispatch_charon(request)
    assert not active[-1]


class Stream:
    def __init__(self, remaining, interrupt=False):
        self.remaining = remaining
        self.interrupt = interrupt
        self.closed = False
        self.bytes_read = 0

    def read(self, limit):
        assert 0 < limit <= 65_536
        if self.interrupt and self.bytes_read:
            raise OSError("stream interrupted")
        count = min(self.remaining, limit)
        self.remaining -= count
        self.bytes_read += count
        return b"x" * count

    def close(self):
        self.closed = True


@pytest.mark.parametrize("size,declared,interrupt,valid", [
    (100, 100, False, True), (30_000_000, None, False, True), (30_000_001, None, False, False),
    (30_000_001, 100, False, False), (100, 12, False, False), (100, 30_000_001, False, False),
    (100_000, None, True, False),
])
def test_gateway_enforces_actual_stream_limit(active, voice_authority, size, declared, interrupt, valid):
    request = _request(active)
    stream = Stream(size, interrupt)
    voice_authority.transport = lambda _: authority.AudioStream(stream, "audio/pcm", declared)
    if valid:
        assert len(authority.dispatch_charon(request)[0]) == size
        assert voice_authority.charon_operation_status(request.operation_id) == "COMPLETED"
    else:
        with pytest.raises(authority.DispatchUncertain):
            authority.dispatch_charon(request)
        assert voice_authority.charon_operation_status(request.operation_id) == "STARTED"
    assert stream.closed
    assert stream.bytes_read <= authority.MAX_CHARON_AUDIO_BYTES + 1


@pytest.mark.parametrize("streamed", [False, True])
def test_client_rejects_overlimit_gateway_response(active, voice_authority, monkeypatch, streamed):
    request = _request(active)
    stream = Stream(30_000_001)
    result = authority.AudioStream(stream, "audio/pcm", 5) if streamed else (bytes(30_000_001), "audio/wav")
    monkeypatch.setattr(voice_authority, "dispatch_charon", lambda *_: result)
    with pytest.raises(authority.DispatchUncertain):
        authority.dispatch_charon(request)
    if streamed:
        assert stream.closed and stream.bytes_read == authority.MAX_CHARON_AUDIO_BYTES + 1


@pytest.mark.parametrize("layer,status", [("before-write", "STARTED"), ("master", "COMMITTED")])
def test_media_limit_cannot_be_bypassed_and_cleans_temporaries(active, cfg, monkeypatch, layer, status):
    from vbp import media
    from vbp.obs import StageResult
    from vbp.state import State

    root, profile, _, _ = active
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    if layer == "before-write":
        monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *_: (bytes(30_000_001), "audio/pcm"))
        monkeypatch.setattr(voices, "_write_gemini_wav", lambda *_: pytest.fail("wrote oversized input"))
    else:
        monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *_: (bytes(2400), "audio/pcm"))

        def oversized_master(_, target):
            with target.open("wb") as stream:
                stream.truncate(30_000_001)

        monkeypatch.setattr(media, "_apply_documentary_mastering", oversized_master)
    ep = cfg.workspace / "episodios" / "EP001"
    error = StageResult if layer == "before-write" else ValueError
    with pytest.raises(error, match="falha no provedor|excedeu o limite"):
        media.make_narration({"cenas": [{"id": 1, "texto": "teste"}]}, ep, cfg, True)
    assert not list((ep / "audio").glob("*.wav*"))
    with State(cfg.workspace / "estado.sqlite3").conn() as db:
        assert db.execute("SELECT status FROM tts_jobs").fetchone()[0] == status


def test_gateway_recovers_in_new_process_after_abrupt_exit(active, voice_authority, tmp_path):
    request = _request(active)
    seed = tmp_path / "seed.json"
    seed.write_text(json.dumps({"request": asdict(request), "approval": voice_authority.approvals[request.pin].decode()}))
    code = """
from dataclasses import asdict, replace
from pathlib import Path
import json, os, sys
from synthetic_voice_gateway import SyntheticAuthority
from vbp import voice_authority as a
root = Path(sys.argv[1])
step = sys.argv[2]
seed = json.loads((root / "seed.json").read_text())
request = a.CharonDispatch(**seed["request"])
gateway = SyntheticAuthority(root / "gateway.sqlite3")
a.get_authority = lambda: gateway
def transport(operation):
    with (root / "sends.txt").open("a") as stream:
        stream.write(operation.operation_id + "\\n")
    if operation.operation_id == "uncertain":
        os._exit(73)
    return b"test", "audio/wav"
gateway.transport = transport
def scoped(operation):
    return replace(request, operation_id=operation)
if step == "seed":
    gateway.add_approval(request.pin, seed["approval"].encode())
    a.record_charon_decision(request.pin, "approve", "fixture")
    tickets = {name: gateway.issue_charon_dispatch(scoped(name)) for name in
               ("sent", "uncertain", "pending", "revoked")}
    (root / "tickets.json").write_text(json.dumps({key: asdict(ticket) for key, ticket in tickets.items()}))
    gateway.dispatch_charon(tickets["sent"], scoped("sent"))
    gateway.dispatch_charon(tickets["uncertain"], scoped("uncertain"))
tickets = {key: a.DispatchTicket(**ticket) for key, ticket in json.loads((root / "tickets.json").read_text()).items()}
assert gateway.charon_operation_status("sent") == "COMPLETED"
assert gateway.charon_operation_status("uncertain") == "STARTED"
for name in ("sent", "uncertain"):
    try:
        gateway.dispatch_charon(tickets[name], scoped(name))
    except a.DispatchUncertain:
        pass
    else:
        raise AssertionError("duplicate dispatch")
if step == "recover":
    assert gateway.issue_charon_dispatch(scoped("pending")) == tickets["pending"]
    assert gateway.dispatch_charon(tickets["pending"], scoped("pending")) == (b"test", "audio/wav")
    a.record_charon_decision(request.pin, "revoke", "fixture")
else:
    assert gateway.charon_operation_status("pending") == "COMPLETED"
    assert a.read_authority(a.CHARON_STREAM).events[-1].kind == "revoke"
    try:
        gateway.dispatch_charon(tickets["revoked"], scoped("revoked"))
    except a.DispatchDenied:
        pass
    else:
        raise AssertionError("revoked ticket dispatched")
"""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(Path.cwd()), str(Path(__file__).parent))))
    for step, expected in (("seed", 73), ("recover", 0), ("verify", 0)):
        result = subprocess.run([sys.executable, "-B", "-c", code, str(tmp_path), step], env=env,
                                capture_output=True, text=True, timeout=10)
        assert result.returncode == expected, (step, result.stderr)
    assert (tmp_path / "sends.txt").read_text().splitlines() == ["sent", "uncertain", "pending"]


def test_charon_cache_and_render_reject_oversized_manifest_audio(active, cfg, monkeypatch):
    from vbp import media
    from vbp.assets import Manifest
    from vbp.obs import StageResult

    root, profile, _, calls = active
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    ep = cfg.workspace / "episodios" / "EP001"
    audio = ep / "audio"
    audio.mkdir(parents=True)
    oversized = audio / "cena_001.wav"
    with oversized.open("wb") as stream:
        stream.truncate(30_000_001)
    Manifest(audio).record("cena_001", oversized, "prior-input", generated=True)
    board = {"cenas": [{"id": 1, "texto": "teste"}]}
    with pytest.raises(StageResult, match="cache excedeu"):
        media.make_narration(board, ep, cfg, False)
    (ep / "imagens").mkdir()
    (ep / "imagens" / "cena_001.png").touch()
    monkeypatch.setattr(media, "run", lambda *_: pytest.fail("oversized audio reached FFmpeg"))
    with pytest.raises(StageResult, match="não foi possível ler"):
        media.render(board, ep, cfg)
    assert not calls
