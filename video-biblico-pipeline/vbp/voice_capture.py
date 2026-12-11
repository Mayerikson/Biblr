"""Validate the local evidence accompanying an imported voice capture."""
from datetime import datetime
import hashlib
import json
import re
import sqlite3
from contextlib import closing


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
    return {"status": "ATTESTED_LOCAL", "reviewer": review["reviewer"], "capture_id": capture_id,
            "captured_at": captured_at.isoformat(), "context": context, "receipt_sha256": receipt_hash,
            "audio_sha256": digest, "identity": identity}


class CaptureLedgerError(ValueError):
    """The capture ledger could not be verified without repair."""


def _validate_capture_ledger(path) -> None:
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise CaptureLedgerError("ledger de procedência com verificação de integridade reprovada")
        conn.execute("SELECT capture_id, audio_sha256, receipt_sha256, external_sha256 "
                     "FROM voice_capture_evidence LIMIT 0")


def trusted_capture(root, approved: dict, receipt_hash: str, capture_id: str, digest: str,
                    identity: dict, *, expected_origin: dict | None = None) -> dict:
    """Match the local receipt to an external record pinned by the operator."""
    from .local_files import pinned_directory
    from .state import State

    pin = approved.get(receipt_hash) if isinstance(approved, dict) else None
    if not isinstance(pin, str) or not re.fullmatch(r"[a-f0-9]{64}", pin):
        raise ValueError("procedência não comprovada: registro externo não aprovado")
    with pinned_directory(root / "capture-evidence") as directory:
        raw = directory.read(pin + ".json", limit=65_536)
    if raw is None or hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("registro externo ausente ou SHA-256 divergente")
    evidence = _document(raw)
    expected = {"receipt_sha256": receipt_hash, "capture_id": capture_id,
                "audio_sha256": digest, "identity": identity}
    if any(evidence.get(key) != value for key, value in expected.items()):
        raise ValueError("registro externo não corresponde à execução")
    source = evidence.get("source")
    if not isinstance(source, str) or not source.strip() or len(source) > 500:
        raise ValueError("registro externo sem identificação de origem")
    verified = {"status": "verified_external", "external_sha256": pin}
    if expected_origin is not None and any(expected_origin.get(k) != v for k, v in verified.items()):
        raise ValueError("procedência externa mudou após a seleção")
    ledger = (root / "capture-evidence" / "capture-ledger.sqlite3").absolute()
    try:
        with pinned_directory(ledger.parent) as directory, directory.lock(".capture-ledger.lock"):
            try:
                existing = directory.check(ledger.name)
                for suffix in ("-wal", "-shm"):
                    directory.check(ledger.name + suffix)
            except ValueError as exc:
                raise CaptureLedgerError("ledger de procedência em caminho irregular") from exc
            if existing is not None:
                _validate_capture_ledger(ledger)
            State(ledger).record_capture(capture_id, digest, receipt_hash, pin)
    except (sqlite3.Error, OSError) as exc:
        raise CaptureLedgerError("ledger de procedência ilegível, indisponível ou corrompido") from exc
    return verified
