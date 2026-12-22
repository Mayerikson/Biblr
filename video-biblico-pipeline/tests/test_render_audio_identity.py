"""Audit cache-to-render identity through the built-in renderer without synthesizing."""
import json
from pathlib import Path

import pytest

from vbp import media, voices
from vbp.assets import Manifest
from vbp.obs import StageResult
from vbp.state import sha256_file, sha256_text


@pytest.fixture
def cached_episode(tmp_path, cfg, monkeypatch):
    cfg["narracao"].update(provedor="elevenlabs", voice_profile="m-documentario-45")
    ep = tmp_path / "EP"
    audio = ep / "audio"
    audio.mkdir(parents=True)
    (ep / "imagens").mkdir()
    (ep / "imagens" / "cena_001.png").write_bytes(b"image sentinel")
    wav = audio / "cena_001.wav"
    mp3 = audio / "cena_001.mp3"
    wav.write_bytes(b"old wav sentinel")
    mp3.write_bytes(b"approved mp3 sentinel")
    board = {"cenas": [{"id": 1, "texto": "Texto.", "plano": "medio", "movimento": "fixo"}]}
    context = {"settings": {"model": "fixture-model"}, "voice_id": "fixture-voice",
               "reference_sha256": "a" * 64, "style": ""}
    monkeypatch.setattr(voices, "prepare_selected_voice", lambda *args: context)
    monkeypatch.setattr(voices, "synthesize_selected_voice", lambda *args: pytest.fail("synthesis is prohibited"))
    monkeypatch.setattr(media, "require_ffmpeg", lambda: None)
    monkeypatch.setattr(media, "make_thumbnail", lambda *args: None)
    entry = sha256_text(json.dumps([
        "elevenlabs", "m-documentario-45", context["voice_id"], "fixture-model",
        "mp3_44100_128", "pt", "", "Texto.", "none", context["reference_sha256"],
    ], ensure_ascii=False, separators=(",", ":")))
    Manifest(audio).record("cena_001", mp3, entry, generated=True)
    return ep, board, mp3, wav


def test_verified_mp3_is_consumed_even_when_wav_coexists(cached_episode, cfg, monkeypatch):
    ep, board, mp3, wav = cached_episode
    assert media.make_narration(board, ep, cfg)["reaproveitadas"] == 1
    expected = mp3.read_bytes()
    digest = sha256_file(mp3)
    consumed = []

    def probe(snapshot):
        assert snapshot.read_bytes() == expected
        # Simulate an edit after validation. FFmpeg must still get the checked bytes.
        mp3.write_bytes(b"concurrent edit")
        return 1

    def run(args):
        if "-filter_complex" in args:
            consumed.append(Path(args[args.index("-filter_complex") - 1]).read_bytes())
            Path(args[-1]).write_bytes(b"synthetic rendered clip")

    monkeypatch.setattr(media, "probe_duration", probe)
    monkeypatch.setattr(media, "run", run)
    result = media.render(board, ep, cfg)
    assert consumed == [expected]
    assert result["audio_inputs"] == {"cena_001": {"arquivo": mp3.name, "sha256": digest}}
    assert wav.read_bytes() == b"old wav sentinel"


@pytest.mark.parametrize("failure", ["missing", "changed"])
def test_render_blocks_without_falling_back_to_wav(cached_episode, cfg, monkeypatch, failure):
    ep, board, mp3, wav = cached_episode
    if failure == "missing":
        mp3.unlink()
        reason = "ler áudio validado"
    else:
        mp3.write_bytes(b"changed")
        reason = "SHA-256"
    monkeypatch.setattr(media, "run", lambda *args: pytest.fail("renderer must stop before FFmpeg"))
    monkeypatch.setattr(media, "probe_duration", lambda *args: pytest.fail("renderer used unverified audio"))
    with pytest.raises(StageResult, match=reason):
        media.render(board, ep, cfg)
    assert wav.is_file()
