"""Narrate with one ElevenLabs voice, once, inside the plan's included credits.

The key is read from ELEVENLABS_API_KEY and never logged. Nothing is generated unless the
included credits cover the whole text, or the Founder declared the account free and without a
card, so it cannot spill into paid usage. The free plan is for non-commercial use with attribution.
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io/v1"
MODEL = "eleven_multilingual_v2"
SETTINGS = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True}


def call(path: str, body: dict | None = None) -> dict:
    key = os.environ["ELEVENLABS_API_KEY"].strip()
    request = urllib.request.Request(API + path, json.dumps(body).encode() if body else None,
                                     {"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"ElevenLabs {error.code}: {error.read(600).decode(errors='replace').replace(key, '***')}") from None


def check(voice_id: str, characters: int, ask=call) -> dict:
    """The voice's origin and the credits left. Refuses when the included credits are not enough."""
    if not re.fullmatch(r"[A-Za-z0-9]{15,40}", voice_id):
        raise ValueError("invalid voice id")
    try:
        voice = ask(f"/voices/{voice_id}")
    except RuntimeError as error:  # only informative: a key may be allowed to speak but not to read voices
        print(f"voice details not read: {str(error)[:200]}", flush=True)
        voice = {}
    try:
        plan = ask("/user/subscription")
    except RuntimeError as error:
        # Without the credit reading, only an account that cannot be charged may go on.
        if "user_read" not in str(error) or os.environ.get("CONTA_GRATIS_SEM_CARTAO") != "sim":
            raise
        info = {"voz": voice.get("name"), "origem": voice.get("category"), "plano": "gratis, sem cartao (Founder, 30/12/2026)",
                "creditos_livres": None, "caracteres": characters}
        print(json.dumps(info, ensure_ascii=False), flush=True)
        return info
    left = int(plan["character_limit"]) - int(plan["character_count"])
    info = {"voz": voice.get("name"), "origem": voice.get("category"), "descricao": voice.get("description"),
            "plano": plan.get("tier"), "creditos_livres": left, "caracteres": characters}
    print(json.dumps(info, ensure_ascii=False), flush=True)
    if left < characters:
        raise RuntimeError("not enough included credits")
    return info


def words(alignment: dict) -> list[dict]:
    found, current = [], None
    for char, start, end in zip(alignment["characters"], alignment["character_start_times_seconds"],
                                alignment["character_end_times_seconds"]):
        if char.isspace():
            current = None
        elif current is None:
            current = {"palavra": char, "inicio": start, "fim": end}
            found.append(current)
        else:
            current["palavra"] += char
            current["fim"] = end
    return found


def speak(texts: list[str], voice_id: str, ask=call) -> tuple[bytes, list[list[dict]], dict]:
    """MP3 bytes and the timed words of each scene. One request, never repeated."""
    text = "\n\n".join(texts)
    info = check(voice_id, len(text), ask)
    reply = ask(f"/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128",
                {"text": text, "model_id": MODEL, "voice_settings": SETTINGS})
    timed, scenes = words(reply["alignment"]), []
    for part in texts:
        count = len(part.split())
        scenes.append(timed[:count])
        timed = timed[count:]
        if " ".join(w["palavra"] for w in scenes[-1]) != " ".join(part.split()):
            raise RuntimeError("the timed words differ from the script")
    return base64.b64decode(reply["audio_base64"]), scenes, info | {"modelo": MODEL}
