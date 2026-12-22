"""Local evidence catalog; integrity is not reviewer authentication."""
import json
import os
import tempfile
from hashlib import sha256
from pathlib import Path
from .review_artifacts import audiovisual_sample

SCHEMA = "biblr.benchmark-evidence.v1"
MAX_RECORD_BYTES = 1024 * 1024

def store_audiovisual_sample(root, row, review, media_bytes, **options):
    sample = audiovisual_sample(row, review, media_bytes, **options)
    record = {"schema": SCHEMA, "sample": sample}
    payload = json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(payload) > MAX_RECORD_BYTES:
        raise ValueError("evidence record too large")
    digest = sha256(payload).hexdigest()
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / (digest + ".json")
    fd, temporary = tempfile.mkstemp(dir=root, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            load_evidence(root, digest)
    finally:
        os.unlink(temporary)
    return digest

def load_evidence(root, digest):
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("invalid evidence digest")
    path = Path(root) / (digest + ".json")
    if path.is_symlink():
        raise ValueError("symlink evidence forbidden")
    if not path.is_file():
        raise ValueError("evidence is not a regular file")
    with path.open("rb") as handle:
        payload = handle.read(MAX_RECORD_BYTES + 1)
    if len(payload) > MAX_RECORD_BYTES:
        raise ValueError("evidence record too large")
    if sha256(payload).hexdigest() != digest:
        raise ValueError("catalog integrity mismatch")
    record = json.loads(payload)
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ValueError("unsupported evidence schema")
    return record
