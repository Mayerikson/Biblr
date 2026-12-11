"""Validate the local evidence accompanying an imported voice capture."""
from datetime import datetime
import hashlib
import json
import re


def _document(raw: bytes) -> dict:
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("campos duplicados no documento de captura")
        return obj

    document = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(document, dict):
        raise ValueError("documento de captura inválido")
    return document


def capture_origin(attestation: bytes | None, receipt: bytes | None, digest: str, identity: dict, *, text_sha256: str | None = None) -> dict:
    """Cross-check the capture record and the source explicitly reviewed by a person."""
    if attestation is None or receipt is None:
        raise ValueError("procedência desconhecida: falta atestação ou registro da captura")
    review = _document(attestation)
    record = _document(receipt)
    receipt_hash = hashlib.sha256(receipt).hexdigest()
    if (review.get("receipt_sha256") != receipt_hash or review.get("status") != "verified_by_reviewer"
            or not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip()
            or len(review["reviewer"]) > 120):
        raise ValueError("atestação de procedência ausente ou inconsistente")
    if record.get("identity") != identity or record.get("audio_sha256") != digest:
        raise ValueError("procedência não corresponde à amostra e à identidade configurada")
    if text_sha256 is not None and record.get("text_sha256") != text_sha256:
        raise ValueError("registro não corresponde ao texto do benchmark")
    capture_id = record.get("capture_id")
    context = record.get("context")
    if (not isinstance(capture_id, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,160}", capture_id)
            or not isinstance(context, str) or not context.strip() or len(context) > 500):
        raise ValueError("registro de captura sem identificador ou contexto válido")
    try:
        captured_at = datetime.fromisoformat(record["captured_at"])
        if captured_at.utcoffset() is None:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("registro de captura sem data com fuso horário") from None
    return {"status": "verified_by_reviewer", "reviewer": review["reviewer"], "capture_id": capture_id,
            "captured_at": captured_at.isoformat(), "context": context, "receipt_sha256": receipt_hash,
            "audio_sha256": digest, "identity": identity}
