import base64

import pytest

from labs.mvp4 import voice_eleven as ve

VOICE = "a" * 20


def service(left=5000, spoken="Ela olha.\n\nO mar."):
    calls = []

    def ask(path, body=None):
        calls.append(path)
        if path.startswith("/voices/"):
            return {"name": "Voz", "category": "generated"}
        if path == "/user/subscription":
            return {"tier": "free", "character_limit": 10000, "character_count": 10000 - left}
        times = [n * .1 for n in range(len(spoken))]
        return {"audio_base64": base64.b64encode(b"mp3").decode(), "alignment": {
            "characters": list(spoken), "character_start_times_seconds": times,
            "character_end_times_seconds": [t + .1 for t in times]}}

    return ask, calls


def test_words_are_timed_and_grouped_by_scene():
    ask, _ = service()
    audio, scenes, info = ve.speak(["Ela olha.", "O mar."], VOICE, ask)
    assert audio == b"mp3" and [[w["palavra"] for w in s] for s in scenes] == [["Ela", "olha."], ["O", "mar."]]
    assert scenes[0][1]["inicio"] == pytest.approx(.4) and info["origem"] == "generated"


def test_nothing_is_generated_without_enough_included_credits():
    ask, calls = service(left=5)
    with pytest.raises(RuntimeError, match="credits"):
        ve.speak(["Ela olha.", "O mar."], VOICE, ask)
    assert not any("text-to-speech" in path for path in calls)


def test_a_different_text_is_refused():
    ask, _ = service(spoken="Ela olhou. O mar.")
    with pytest.raises(RuntimeError, match="differ"):
        ve.speak(["Ela olha.", "O mar."], VOICE, ask)


def test_voice_details_are_optional_but_the_credit_check_is_not():
    ask, _ = service()

    def limited(path, body=None):
        if path.startswith("/voices/"):
            raise RuntimeError("ElevenLabs 401: missing voices_read")
        return ask(path, body)

    assert ve.speak(["Ela olha.", "O mar."], VOICE, limited)[2]["origem"] is None

    def blind(path, body=None):
        raise RuntimeError("ElevenLabs 401: missing user_read")

    with pytest.raises(RuntimeError, match="user_read"):
        ve.speak(["Ela olha.", "O mar."], VOICE, blind)


def test_unread_credits_pass_only_for_a_declared_free_account(monkeypatch):
    ask, _ = service()

    def limited(path, body=None):
        if "speech" not in path:
            raise RuntimeError("ElevenLabs 401: missing voices_read or user_read")
        return ask(path, body)

    monkeypatch.delenv("CONTA_GRATIS_SEM_CARTAO", raising=False)
    with pytest.raises(RuntimeError):
        ve.speak(["Ela olha.", "O mar."], VOICE, limited)
    monkeypatch.setenv("CONTA_GRATIS_SEM_CARTAO", "sim")
    assert ve.speak(["Ela olha.", "O mar."], VOICE, limited)[0] == b"mp3"
