"""Provider contracts for Voice Lab. The registry does not own pipeline state."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class Provider:
    binding: str
    extension: str
    key_env: str | None
    default_language: str

    def validate(self, name: str, settings: dict) -> str:
        voice = settings.get(self.binding)
        if not isinstance(voice, str) or not voice.strip():
            raise ValueError(f"{name}: configure {self.binding} no perfil")
        model = settings.get("model")
        if name in NEW_PROVIDERS:
            if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", model):
                raise ValueError(f"{name}: modelo inválido")
        if name == "fish":
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", voice):
                raise ValueError("Fish Audio requer ID de referência; não aceita ficheiros nem URLs")
            if settings.get("format", "mp3") != "mp3":
                raise ValueError("Fish Audio requer saída MP3 neste pipeline")
            if settings.get("language_code", "pt-BR") != "pt-BR":
                raise ValueError("Fish Audio: perfil documental deve usar texto pt-BR")
        if name == "google_cloud":
            if model != "chirp3-hd" or not re.fullmatch(r"pt-BR-Chirp3-HD-[A-Za-z]+", voice):
                raise ValueError("Google Cloud requer uma voz pt-BR Chirp 3 HD")
            if settings.get("language_code", "pt-BR") != "pt-BR" or settings.get("format") != "LINEAR16":
                raise ValueError("Chirp 3 HD requer idioma pt-BR e formato de origem LINEAR16")
            rate = settings.get("speaking_rate", 1.0)
            if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(rate) or not 0.5 <= rate <= 2:
                raise ValueError("velocidade Chirp deve estar entre 0,5 e 2,0")
            if settings.get("pricing_unit") != "characters":
                raise ValueError("Chirp 3 HD requer tarifa por caracteres")
        if name == "azure":
            if not re.fullmatch(r"pt-BR-[A-Za-z]+Neural", voice):
                raise ValueError("Azure requer uma voz neural pt-BR, por exemplo pt-BR-AntonioNeural")
            region = settings.get("region")
            if not isinstance(region, str) or not re.fullmatch(r"[a-z0-9]{2,32}", region):
                raise ValueError("Azure requer a região do recurso, por exemplo brazilsouth")
            if settings.get("language_code", "pt-BR") != "pt-BR":
                raise ValueError("Azure: perfil deve usar pt-BR")
            if settings.get("pricing_unit") != "characters":
                raise ValueError("Azure requer tarifa por caracteres")
        return voice.strip()


PROVIDERS = {
    "gemini": Provider("voice_name", ".wav", "GEMINI_API_KEY", "pt-BR"),
    "elevenlabs": Provider("voice_id", ".mp3", "ELEVENLABS_API_KEY", "pt"),
    "fish": Provider("reference_id", ".mp3", "FISH_API_KEY", "pt-BR"),
    "google_cloud": Provider("voice_name", ".wav", None, "pt-BR"),
    "azure": Provider("voice_name", ".wav", "AZURE_SPEECH_KEY", "pt-BR"),
}
NEW_PROVIDERS = frozenset({"fish", "google_cloud", "azure"})


def effective_identity(name: str, settings: dict) -> dict:
    spec = PROVIDERS[name]
    output_format = {"gemini": "wav", "elevenlabs": settings.get("output_format", "mp3_44100_128"),
                     "fish": settings.get("format", "mp3"), "google_cloud": settings.get("format"),
                     "azure": "wav"}
    return {
        "provider": name,
        "voice": spec.validate(name, settings),
        "model": settings.get("model", ""),
        "language": settings.get("language_code", spec.default_language),
        "format": output_format[name],
        "speaking_rate": settings.get("speaking_rate", 1.0) if name == "google_cloud" else None,
    }
