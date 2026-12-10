"""Versioned data contracts for Biblr events and editorial artifacts.

Contracts are validated in code before persistence. Keep payloads small and avoid
storing full prompts, scripts, transcripts, credentials or private user data here.
"""
from __future__ import annotations

import json
import re
from datetime import datetime

EVENT_CONTRACT_VERSION = "biblr.event.v1"
_ALLOWED_STATUSES = {"PASS", "FAIL", "BLOCKED", "SKIPPED", "NOT_RUN", "NOT_APPLICABLE", "CANCELLED"}
_SAFE_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")


def validate_event(record: dict) -> None:
    required = {"schema_version", "event_id", "ts", "run_id", "mode", "event"}
    missing = required - set(record)
    if missing:
        raise ValueError(f"evento sem campos obrigatórios: {', '.join(sorted(missing))}")
    if record["schema_version"] != EVENT_CONTRACT_VERSION:
        raise ValueError("versão de contrato de evento incompatível")
    for key in ("event_id", "run_id", "event"):
        if not isinstance(record[key], str) or not _SAFE_ID.fullmatch(record[key]):
            raise ValueError(f"{key} inválido")
    if record["mode"] not in {"DRY_RUN", "LIVE"}:
        raise ValueError("mode inválido")
    try:
        datetime.fromisoformat(str(record["ts"]))
    except ValueError as exc:
        raise ValueError("ts deve ser ISO-8601") from exc
    if record.get("status") is not None and record["status"] not in _ALLOWED_STATUSES:
        raise ValueError("status não pertence ao contrato")
    if "data" in record and not isinstance(record["data"], dict):
        raise ValueError("data deve ser objeto")
    encoded = json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > 64 * 1024:
        raise ValueError("evento excede o limite de 64 KiB")
