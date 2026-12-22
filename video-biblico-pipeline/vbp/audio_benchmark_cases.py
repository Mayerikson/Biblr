"""Offline benchmark briefs; no provider dispatch or quality claims."""
import hashlib

from .voice_benchmark import TEXT, REVIEW_FIELDS

PROTOCOL_VERSION = "audio-ptbr-v1"
_CASES = (
    ("documentary", TEXT, "informative", ("prosody", "intelligibility")),
    ("suspense", "A luz se apagou. Por alguns segundos, ninguém disse uma palavra. Então ouvimos três batidas na porta.", "restrained tension", ("prosody", "pauses", "intelligibility")),
    ("warmth", "Você conseguiu. Depois de tantas tentativas, finalmente encontramos uma solução. Vamos compartilhar essa descoberta.", "warm encouragement", ("prosody", "emotion", "intelligibility")),
    ("dialogue", "Você encontrou a chave? Ainda não, mas sei onde procurar.", "two distinct conversational turns", ("prosody", "speaker_distinction", "intelligibility")),
    ("instruction", "Primeiro, observe o círculo azul. Depois, mova a peça para a direita e aguarde cinco segundos.", "clear instruction", ("prosody", "intelligibility", "pacing")),
)

def plan_audio_benchmark():
    return {
        "protocol_version": PROTOCOL_VERSION,
        "language_code": "pt-BR",
        "status": "NOT_RUN",
        "dispatch_authorized": False,
        "human_review_required": True,
        "cases": [
            {"case_id": case_id, "text": text,
             "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
             "direction": direction, "review_fields": list(REVIEW_FIELDS),
             "additional_review_fields": list(extra),
             "status": "NOT_RUN"}
            for case_id, text, direction, extra in _CASES
        ],
    }
