"""Validate the local evidence accompanying an imported voice capture."""
from datetime import datetime, timezone
import hashlib
import json
import re
import sqlite3
from contextlib import closing

from .voice_authority import AuthorityError, CAPTURE_STREAM, append_authority, read_authority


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


CAPTURE_LEDGER = "capture-ledger.sqlite3"
CAPTURE_AUTHORITY = ".capture-ledger-authority.json"


def _validate_capture_ledger(path) -> str:
    """Digest the identity history rather than SQLite's mutable page layout."""
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as conn:
        conn.execute("BEGIN")
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise CaptureLedgerError("ledger de procedência com verificação de integridade reprovada")
        rows = conn.execute("SELECT capture_id, audio_sha256, receipt_sha256, external_sha256 "
                            "FROM voice_capture_evidence ORDER BY capture_id").fetchall()
    return hashlib.sha256(json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _check_ledger_entries(directory):
    try:
        existing = directory.check(CAPTURE_LEDGER)
        for suffix in ("-wal", "-shm"):
            directory.check(CAPTURE_LEDGER + suffix)
        return existing
    except ValueError as exc:
        raise CaptureLedgerError("ledger de procedência em caminho irregular") from exc


def _capture_authority(directory) -> dict:
    raw = directory.read(CAPTURE_AUTHORITY)
    if raw is None:
        raise CaptureLedgerError("ledger de procedência sem autoridade provisionada")
    authority = _document(raw)
    if (authority.get("schema") != 1
            or not isinstance(authority.get("history_sha256"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", authority["history_sha256"])
            or not isinstance(authority.get("events"), list)):
        raise CaptureLedgerError("autoridade do ledger de procedência inválida")
    return authority


def _save_authority(directory, authority: dict) -> None:
    directory.replace(CAPTURE_AUTHORITY, json.dumps(authority, ensure_ascii=False).encode())


def _mark_capture_recovery(directory, authority: dict) -> None:
    if not authority.get("recovery_required"):
        authority["recovery_required"] = True
        _save_authority(directory, authority)


def _anchored_history(snapshot) -> str | None:
    history = None
    capture_ids, audio_digests = set(), set()
    for event in snapshot.events:
        if event.kind not in {"initialize", "adopt", "capture"}:
            continue
        value = event.payload.get("history_sha256")
        if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
            raise CaptureLedgerError("histórico ancorado de captura inválido")
        if event.kind == "capture":
            capture_id = event.payload.get("capture_id")
            audio = event.payload.get("audio_sha256")
            if (history is None or event.payload.get("prior_history_sha256") != history
                    or not isinstance(capture_id, str) or capture_id in capture_ids
                    or not isinstance(audio, str) or audio in audio_digests):
                raise CaptureLedgerError("continuidade ou unicidade da autoridade de captura inválida")
            capture_ids.add(capture_id)
            audio_digests.add(audio)
        elif history is not None:
            raise CaptureLedgerError("reinicialização da autoridade de captura recusada")
        history = value
    return history


def manage_capture_ledger(root, action: str, reviewer: str, reference: str,
                          expected_history_sha256: str | None = None) -> dict:
    """Explicit owner operations; never discard an existing ledger or history."""
    from .local_files import pinned_directory
    from .state import State

    if action not in {"initialize", "adopt", "verify-restored"}:
        raise ValueError("ação de autoridade do ledger inválida")
    if not reviewer.strip() or not reference.strip() or len(reviewer) > 120 or len(reference) > 500:
        raise ValueError("informe responsável e referência da autoridade do ledger")
    root = root.absolute()
    try:
        with pinned_directory(root) as library:
            library.ensure_directory("capture-evidence")
            directory_path = root / "capture-evidence"
            ledger = directory_path / CAPTURE_LEDGER
            with pinned_directory(directory_path) as directory, directory.lock(".capture-ledger.lock"):
                if action == "verify-restored":
                    attempt = read_authority(CAPTURE_STREAM)
                    append_authority(CAPTURE_STREAM, attempt, "restore-attempt",
                                     {"reviewer": reviewer.strip(), "reference": reference.strip()})
                snapshot = read_authority(CAPTURE_STREAM)
                anchored = _anchored_history(snapshot)
                existing = _check_ledger_entries(directory)
                if action == "verify-restored":
                    if not existing or anchored is None or _validate_capture_ledger(ledger) != anchored:
                        raise CaptureLedgerError("ledger restaurado ausente ou com histórico divergente da âncora externa")
                    authority = (_capture_authority(library) if library.check(CAPTURE_AUTHORITY) is not None
                                 else {"schema": 1, "events": []})
                    authority["history_sha256"] = anchored
                else:
                    if anchored is not None or library.check(CAPTURE_AUTHORITY) is not None:
                        raise CaptureLedgerError("ledger já provisionado; use verificação de restauração")
                    if action == "initialize":
                        if existing or any(directory_path.glob("*.json")):
                            raise CaptureLedgerError("biblioteca com evidências; inicialização vazia recusada")
                        State(ledger)
                        history_hash = _validate_capture_ledger(ledger)
                    else:
                        if not existing or not expected_history_sha256:
                            raise CaptureLedgerError("adoção exige ledger existente e digest de autoridade externo")
                        history_hash = _validate_capture_ledger(ledger)
                        if history_hash != expected_history_sha256:
                            raise CaptureLedgerError("histórico do ledger diverge da autoridade externa")
                    authority = {"schema": 1, "history_sha256": history_hash, "events": []}
                authority.pop("recovery_required", None)
                authority["events"].append({
                    "action": action, "reviewer": reviewer.strip(), "reference": reference.strip(),
                    "history_sha256": authority["history_sha256"],
                    "at": datetime.now(timezone.utc).isoformat(),
                })
                append_authority(CAPTURE_STREAM, snapshot, action, authority["events"][-1])
                _save_authority(library, authority)
                return {"status": "PASS", "history_sha256": authority["history_sha256"]}
    except AuthorityError as exc:
        raise CaptureLedgerError(f"ledger: {exc}") from exc
    except (sqlite3.Error, OSError) as exc:
        raise CaptureLedgerError("ledger de procedência indisponível para recuperação") from exc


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
    ledger = (root / "capture-evidence" / CAPTURE_LEDGER).absolute()
    try:
        with (pinned_directory(root) as library, pinned_directory(ledger.parent) as directory,
              directory.lock(".capture-ledger.lock")):
            authority = _capture_authority(library)
            if authority.get("recovery_required"):
                raise CaptureLedgerError("ledger de procedência bloqueado até verificação da restauração")
            snapshot = read_authority(CAPTURE_STREAM)
            try:
                if _check_ledger_entries(directory) is None:
                    raise CaptureLedgerError("ledger de procedência ausente; restaure o histórico verificado")
                history = _validate_capture_ledger(ledger)
                if history != authority["history_sha256"] or history != _anchored_history(snapshot):
                    raise CaptureLedgerError("histórico do ledger divergente da âncora externa; procedência indisponível")
            except (CaptureLedgerError, sqlite3.Error, OSError):
                _mark_capture_recovery(library, authority)
                raise
            State(ledger).record_capture(capture_id, digest, receipt_hash, pin)
            updated = _validate_capture_ledger(ledger)
            if updated != history:
                append_authority(CAPTURE_STREAM, snapshot, "capture", {
                    "capture_id": capture_id, "audio_sha256": digest, "receipt_sha256": receipt_hash,
                    "external_sha256": pin, "identity": identity,
                    "prior_history_sha256": history, "history_sha256": updated,
                })
                authority["history_sha256"] = updated
                _save_authority(library, authority)
    except AuthorityError as exc:
        raise CaptureLedgerError(f"ledger: {exc}") from exc
    except (sqlite3.Error, OSError) as exc:
        raise CaptureLedgerError("ledger de procedência ilegível, indisponível ou corrompido") from exc
    return verified
