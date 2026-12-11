"""Regression cases for independent, overlapping gateway instances and PCM integrity."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
import io
import struct
import wave

import pytest

from synthetic_voice_gateway import SyntheticAuthority
from test_charon_homologation import original
from test_pr79_sixth_round import charon_accepted
from test_pr79_seventh_round import active, _request
from vbp import media, voice_authority as authority
from vbp.obs import StageResult
from vbp.state import State


pytestmark = pytest.mark.usefixtures("voice_authority")


def seeded_gateway(active, voice_authority, tmp_path):
    req = _request(active)
    path = tmp_path / "shared.sqlite"
    seed = SyntheticAuthority(path)
    seed.add_approval(req.pin, voice_authority.approvals[req.pin])
    seed.append(authority.CHARON_STREAM, authority.GENESIS, "approve", {"pin": req.pin})
    return path, req, seed.issue_charon_dispatch(req)


def test_two_durable_instances_cannot_start_same_ticket(active, voice_authority, tmp_path):
    path, req, ticket = seeded_gateway(active, voice_authority, tmp_path)
    gateways = [SyntheticAuthority(path), SyntheticAuthority(path)]
    ready = Barrier(2)
    sends = []
    for gateway in gateways:
        gateway.transport = lambda request: (sends.append(request.operation_id) or b"fixture", "audio/wav")

    def dispatch(gateway):
        ready.wait(timeout=5)
        try:
            gateway.dispatch_charon(ticket, req)
        except authority.DispatchUncertain:
            return "already-started"
        return "sent"

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(dispatch, gateways)) == ["already-started", "sent"]
    assert sends == [req.operation_id]


def test_stale_instance_refuses_ticket_after_external_revocation(active, voice_authority, tmp_path):
    path, req, ticket = seeded_gateway(active, voice_authority, tmp_path)
    stale, revoker = SyntheticAuthority(path), SyntheticAuthority(path)
    sends = []
    stale.transport = lambda request: (sends.append(request.operation_id) or b"fixture", "audio/wav")
    ready, proceed = Event(), Event()

    def consume():
        ready.set()
        assert proceed.wait(5)
        return stale.dispatch_charon(ticket, req)

    with ThreadPoolExecutor(1) as pool:
        result = pool.submit(consume)
        assert ready.wait(5)
        previous = revoker.snapshot(authority.CHARON_STREAM).head
        event = revoker.append(authority.CHARON_STREAM, previous, "revoke", {"pin": req.pin})
        proceed.set()
        with pytest.raises(authority.DispatchDenied):
            result.result(timeout=5)
    assert not sends
    assert SyntheticAuthority(path).snapshot(authority.CHARON_STREAM).head == event.digest


def wav_bytes(pcm=bytes(48_000)):
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setparams((1, 2, 24_000, 0, "NONE", "not compressed"))
        writer.writeframes(pcm)
    return output.getvalue()


def test_wav_silent_truncation_does_not_publish_master(active, cfg, voice_authority):
    root, profile, _, _ = active
    provider_config = root.parents[1] / "config" / "voices.toml"
    provider_config.write_text(provider_config.read_text().replace(
        "[providers.gemini]", "[providers.gemini]\nestimated_usd_per_1k_units=0.01",
    ))
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    damaged = bytearray(wav_bytes())
    struct.pack_into("<I", damaged, 4, 96036)
    struct.pack_into("<I", damaged, 40, 96000)
    voice_authority.transport = lambda _: authority.AudioStream(io.BytesIO(damaged), "audio/wav")
    ep = cfg.workspace / "episodios" / "EP001"
    with pytest.raises(StageResult, match="falha no provedor"):
        media.make_narration({"cenas": [{"id": 1, "texto": "teste"}]}, ep, cfg, True)
    assert not list((ep / "audio").glob("*.wav*"))
    with State(cfg.workspace / "estado.sqlite3").conn() as db:
        assert db.execute("SELECT status FROM tts_jobs").fetchone()[0] == "STARTED"



def test_stale_append_cannot_overwrite_current_head(active, voice_authority, tmp_path):
    path, req, _ = seeded_gateway(active, voice_authority, tmp_path)
    first, second = SyntheticAuthority(path), SyntheticAuthority(path)
    previous = first.snapshot(authority.CHARON_STREAM).head
    assert second.snapshot(authority.CHARON_STREAM).head == previous
    revoked = first.append(authority.CHARON_STREAM, previous, "revoke", {"pin": req.pin})
    with pytest.raises(authority.AuthorityError, match="CAS conflict"):
        second.append(authority.CHARON_STREAM, previous, "fixture", {})
    assert second.snapshot(authority.CHARON_STREAM).head == revoked.digest


def test_completion_does_not_erase_revocation_after_started(active, voice_authority, tmp_path):
    path, req, ticket = seeded_gateway(active, voice_authority, tmp_path)
    sender, revoker = SyntheticAuthority(path), SyntheticAuthority(path)
    started, finish = Event(), Event()

    def transport(_):
        started.set()
        assert finish.wait(5)
        return b"fixture", "audio/wav"

    sender.transport = transport
    with ThreadPoolExecutor(1) as pool:
        result = pool.submit(sender.dispatch_charon, ticket, req)
        assert started.wait(5)
        assert revoker.charon_operation_status(req.operation_id) == "STARTED"
        head = revoker.snapshot(authority.CHARON_STREAM).head
        revoked = revoker.append(authority.CHARON_STREAM, head, "revoke", {"pin": req.pin})
        finish.set()
        assert result.result(timeout=5) == (b"fixture", "audio/wav")
    reopened = SyntheticAuthority(path)
    assert reopened.charon_operation_status(req.operation_id) == "COMPLETED"
    assert reopened.snapshot(authority.CHARON_STREAM).head == revoked.digest


@pytest.mark.parametrize("offset,value,error", [
    (4, 1, "tamanho RIFF"),
    (40, 48_001, "bytes disponíveis"),
    (28, 0, "alinhamento"),
    (32, 1, "alinhamento"),
    (24, 0, "alinhamento"),
    (40, 47_999, "quadro PCM"),
])
def test_malformed_wav_fields_are_rejected(offset, value, error):
    damaged = bytearray(wav_bytes())
    struct.pack_into("<H" if offset == 32 else "<I", damaged, offset, value)
    with pytest.raises(ValueError, match=error):
        authority.charon_wav_frames(bytes(damaged))


def test_valid_wav_at_exact_byte_limit_without_content_length():
    raw = wav_bytes(bytes(authority.MAX_CHARON_AUDIO_BYTES - 44))
    audio, mime = authority.read_charon_audio(authority.AudioStream(io.BytesIO(raw), "audio/wav"))
    assert mime == "audio/wav"
    assert len(audio) == authority.MAX_CHARON_AUDIO_BYTES
    assert authority.charon_wav_frames(audio) == ((authority.MAX_CHARON_AUDIO_BYTES - 44) // 2, 24_000)


def test_valid_stream_without_content_length_publishes_complete_master(active, cfg, voice_authority, monkeypatch):
    from vbp import voices

    root, profile, _, _ = active
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    voice_authority.transport = lambda _: authority.AudioStream(io.BytesIO(wav_bytes()), "audio/wav")
    ep = cfg.workspace / "episodios" / "EP001"
    board = {"cenas": [{"id": 1, "texto": "teste"}]}
    assert media.make_narration(board, ep, cfg, True)["geradas"] == 1
    master = ep / "audio" / "cena_001.wav"
    frames, rate = authority.charon_wav_frames(master.read_bytes())
    assert frames / rate == pytest.approx(1, abs=.02)
    assert media.make_narration(board, ep, cfg)["reaproveitadas"] == 1


def wav_with_fact(payload: bytes, *, after_data: bool = False) -> bytes:
    raw = wav_bytes()
    chunk = b"fact" + struct.pack("<I", len(payload)) + payload + bytes(len(payload) & 1)
    offset = len(raw) if after_data else 36
    return raw[:4] + struct.pack("<I", len(raw) + len(chunk) - 8) + raw[8:offset] + chunk + raw[offset:]


@pytest.mark.parametrize("after_data", [False, True], ids=["before-data", "after-data"])
def test_wav_accepts_matching_fact(after_data):
    raw = wav_with_fact(struct.pack("<I", 24_000), after_data=after_data)
    assert authority.charon_wav_frames(raw) == (24_000, 24_000)


def test_wav_rejects_incomplete_fact():
    with pytest.raises(ValueError, match="bloco fact"):
        authority.charon_wav_frames(wav_with_fact(bytes(3)))


def test_wav_rejects_duplicate_fact():
    raw = wav_with_fact(struct.pack("<I", 24_000))
    raw = raw[:4] + struct.pack("<I", len(raw) + 12 - 8) + raw[8:48] + raw[36:]
    with pytest.raises(ValueError, match="bloco fact"):
        authority.charon_wav_frames(raw)


@pytest.mark.parametrize("declared_frames", [48_000, 12_000], ids=["too-many", "too-few"])
def test_wav_fact_mismatch_without_content_length_publishes_nothing(
    active, cfg, voice_authority, monkeypatch, declared_frames,
):
    from vbp import voices

    root, profile, _, _ = active
    cfg["geral"]["voice_library"] = str(root)
    cfg["narracao"].update(provedor="gemini", voice_profile=profile, max_cost_usd=.50)
    monkeypatch.setattr(voices, "estimate_selected_voice_cost", lambda *_: .01)
    raw = wav_with_fact(struct.pack("<I", declared_frames))
    voice_authority.transport = lambda _: authority.AudioStream(io.BytesIO(raw), "audio/wav")
    ep = cfg.workspace / "episodios" / "EP001"

    with pytest.raises(StageResult, match="falha no provedor"):
        media.make_narration({"cenas": [{"id": 1, "texto": "teste"}]}, ep, cfg, True)

    assert {path.name for path in (ep / "audio").iterdir()} == {"textos.json"}
    with pytest.raises(ValueError, match="contagem fact"):
        authority.charon_wav_frames(raw)
