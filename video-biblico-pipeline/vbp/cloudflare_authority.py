"""HTTP adapter for the external Cloudflare Durable Object voice authority.

No local fallback is provided: missing configuration or remote failures fail closed.
"""
from __future__ import annotations

from dataclasses import asdict
import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin
from urllib.request import Request, urlopen

from .voice_authority import (
    AuthorityError, AudioStream, CharonDispatch, DispatchDenied, DispatchTicket, DispatchUncertain,
    Event, Snapshot, CAPTURE_STREAM, CHARON_STREAM, MAX_CHARON_AUDIO_BYTES,
)


class CloudflareVoiceAuthority:
    def __init__(self, base_url: str, app_token: str, reviewer_token: str = "", timeout: float = 20):
        self.base_url = base_url.rstrip("/") + "/"
        self.app_token = app_token
        self.reviewer_token = reviewer_token
        self.timeout = timeout

    def _url(self, path: str) -> str:
        return urljoin(self.base_url, path.lstrip("/"))

    def _call(self, method: str, path: str, *, body=None, reviewer=False, timeout=None, audio=False):
        token = self.reviewer_token if reviewer else self.app_token
        if not token:
            raise AuthorityError("credencial da autoridade externa ausente")
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json",
                   "User-Agent": "Biblr-VoiceAuthority/1.0"}
        data = None
        if body is not None:
            data = json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(self._url(path), data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=timeout or self.timeout) as response:
                content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                if audio:
                    if content_type not in {"audio/wav", "audio/pcm"}:
                        raise DispatchUncertain("tipo de áudio Charon inválido; reconciliação necessária")
                    declared_raw = response.headers.get("Content-Length")
                    declared = None
                    if declared_raw is not None:
                        if not declared_raw.isascii() or not declared_raw.isdecimal():
                            raise DispatchUncertain("comprimento declarado do áudio inválido; reconciliação necessária")
                        declared = int(declared_raw)
                        if not 0 < declared <= MAX_CHARON_AUDIO_BYTES:
                            raise DispatchUncertain("áudio Charon excede o limite; reconciliação necessária")
                    chunks = bytearray()
                    while True:
                        remaining = MAX_CHARON_AUDIO_BYTES - len(chunks)
                        chunk = response.read(min(65_536, remaining + 1))
                        if not isinstance(chunk, bytes) or len(chunk) > remaining:
                            raise DispatchUncertain("áudio Charon excedeu o limite ou stream inválido; reconciliação necessária")
                        if not chunk:
                            break
                        chunks.extend(chunk)
                    if not chunks or declared is not None and len(chunks) != declared:
                        raise DispatchUncertain("resposta de áudio Charon incompleta; reconciliação necessária")
                    return bytes(chunks), content_type
                raw = response.read()
                return json.loads(raw.decode("utf-8"))
        except HTTPError as exc:
            raw = exc.read()
            try:
                detail = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                detail = {}
            state = detail.get("dispatch_state") or exc.headers.get("X-Charon-Dispatch-State")
            message = detail.get("message") or "autoridade externa recusou a operação"
            if audio and state == "uncertain":
                raise DispatchUncertain(message) from None
            if audio and state == "denied":
                raise DispatchDenied(message) from None
            if path.endswith("/tickets") and state == "denied":
                raise DispatchDenied(message) from None
            raise AuthorityError(message) from None
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            if audio:
                raise DispatchUncertain("conexão perdida durante o despacho; reconciliação obrigatória") from None
            raise AuthorityError("autoridade externa indisponível") from None

    @staticmethod
    def _event(raw: dict) -> Event:
        return Event(
            sequence=raw["sequence"], previous=raw["previous"], kind=raw["kind"],
            actor=raw["actor"], payload=raw["payload"],
        )

    def snapshot(self, stream: str) -> Snapshot:
        name = "capture" if stream == CAPTURE_STREAM else "charon" if stream == CHARON_STREAM else None
        if name is None:
            raise AuthorityError("fluxo de autoridade desconhecido")
        raw = self._call("GET", f"/v1/streams/{name}/snapshot")
        events = tuple(self._event(item) for item in raw.get("events", []))
        return Snapshot(head=raw["head"], events=events)

    def append(self, stream: str, expected_head: str, kind: str, payload: dict) -> Event:
        name = "capture" if stream == CAPTURE_STREAM else "charon" if stream == CHARON_STREAM else None
        if name is None:
            raise AuthorityError("fluxo de autoridade desconhecido")
        reviewer = stream == CHARON_STREAM and kind in {"approve", "revoke"}
        raw = self._call("POST", f"/v1/streams/{name}/events",
                         body={"expected_head": expected_head, "kind": kind, "payload": payload},
                         reviewer=reviewer)
        return self._event(raw)

    def register_charon_approval(self, pin: str, approval_bytes: bytes, evidence_bytes: bytes) -> dict:
        body = {
            "approval_b64": base64.b64encode(approval_bytes).decode("ascii"),
            "evidence_b64": base64.b64encode(evidence_bytes).decode("ascii"),
        }
        return self._call("PUT", f"/v1/charon/approvals/{quote(pin, safe='')}", body=body, reviewer=True)

    def issue_charon_dispatch(self, request: CharonDispatch) -> DispatchTicket:
        raw = self._call("POST", "/v1/charon/tickets", body=request.payload(), timeout=30)
        return DispatchTicket(token=raw["token"], scope_sha256=raw["scope_sha256"], expires_at=raw["expires_at"])

    def dispatch_charon(self, ticket: DispatchTicket, request: CharonDispatch) -> tuple[bytes, str] | AudioStream:
        raw, mime = self._call(
            "POST", "/v1/charon/dispatch",
            body={"ticket": asdict(ticket), "request": request.payload()},
            timeout=120, audio=True,
        )
        return raw, mime

    def charon_operation_status(self, operation_id: str) -> str | None:
        raw = self._call("GET", "/v1/charon/operations/" + quote(operation_id, safe=""))
        if not isinstance(raw, dict) or raw.get("operation_id") != operation_id:
            raise AuthorityError("identificação da operação remota inconsistente")
        status = raw.get("status")
        if status == "NOT_FOUND":
            return None
        if status not in {"STARTED", "UNCERTAIN", "COMPLETED"}:
            raise AuthorityError("estado remoto da operação Charon inválido")
        return status


def from_environment() -> CloudflareVoiceAuthority:
    base_url = os.environ.get("BIBLR_VOICE_AUTHORITY_URL", "").strip()
    app_token = os.environ.get("BIBLR_VOICE_AUTHORITY_TOKEN", "")
    reviewer_token = os.environ.get("BIBLR_VOICE_REVIEWER_TOKEN", "")
    if not base_url or not app_token:
        raise AuthorityError("autoridade externa indisponível ou não configurada; nenhum fallback local é permitido")
    if not base_url.startswith("https://"):
        raise AuthorityError("URL da autoridade externa deve usar HTTPS")
    try:
        timeout = float(os.environ.get("BIBLR_VOICE_AUTHORITY_TIMEOUT", "20"))
    except ValueError:
        raise AuthorityError("timeout da autoridade externa inválido") from None
    if not 1 <= timeout <= 120:
        raise AuthorityError("timeout da autoridade externa fora do limite")
    return CloudflareVoiceAuthority(base_url, app_token, reviewer_token, timeout)
