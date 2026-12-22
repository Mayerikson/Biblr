"""Local evidence catalog; integrity is not reviewer authentication."""
import json
from hashlib import sha256
from pathlib import Path
from .review_artifacts import audiovisual_sample

SCHEMA = "biblr.benchmark-evidence.v1"

def store_audiovisual_sample(root, row, review, media_bytes, **options):
    sample = audiovisual_sample(row, review, media_bytes, **options)
    record = {"schema": SCHEMA, "sample": sample}
    payload = json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
    digest = sha256(payload).hexdigest()
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / (digest + ".json")
    try:
        with path.open("xb") as handle:
            handle.write(payload)
    except FileExistsError:
        if path.read_bytes() != payload:
            raise ValueError("catalog integrity mismatch")
    return digest

def load_evidence(root, digest):
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("invalid evidence digest")
    path = Path(root) / (digest + ".json")
    if path.is_symlink():
        raise ValueError("symlink evidence forbidden")
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise ValueError("catalog integrity mismatch")
    record = json.loads(payload)
    if not isinstance(record, dict) or record.get("schema") != SCHEMA:
        raise ValueError("unsupported evidence schema")
    return record
