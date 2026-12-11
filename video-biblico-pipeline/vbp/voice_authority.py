"""Contract for the external, rollback-resistant Voice Lab authority.

A deployment must supply a trusted client. There is deliberately no local store.
"""
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import time
from typing import BinaryIO, Protocol


CAPTURE_STREAM = "voice:capture"
CHARON_STREAM = "voice:charon"
GENESIS = "0" * 64
MAX_CHARON_AUDIO_BYTES = 30_000_000


class AuthorityError(ValueError):
    """The authority refused an operation or continuity cannot be established."""


class DispatchDenied(AuthorityError):
    """Authoritative refusal that proves the operation did not start."""


class DispatchUncertain(RuntimeError):
    """The gateway might have started the operation; never retry automatically."""


@dataclass(frozen=True)
class CharonDispatch:
    operation_id: str
    pin: str
    reviewer: str
    provider: str
    voice: str
    model: str
    reference_sha256: str
    purpose: str
    text: str
    style: str

    @property
    def scope_sha256(self) -> str:
        raw = json.dumps(asdict(self), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DispatchTicket:
    token: str
    scope_sha256: str
    expires_at: float


@dataclass(frozen=True)
class AudioStream:
    body: BinaryIO
    mime: str
    content_length: int | None = None


def read_charon_audio(response: tuple[bytes, str] | AudioStream) -> tuple[bytes, str]:
    """Apply the same byte ceiling to gateway ingress and client ingress."""
    if isinstance(response, AudioStream):
        with closing(response.body) as body:
            declared = response.content_length
            if declared is not None and (type(declared) is not int or not 0 < declared <= MAX_CHARON_AUDIO_BYTES):
                raise ValueError("tamanho declarado de áudio Charon inválido")
            if response.mime not in ("audio/wav", "audio/pcm"):
                raise ValueError("tipo de áudio Charon inválido")
            buffer = bytearray()
            while True:
                limit = MAX_CHARON_AUDIO_BYTES - len(buffer)
                chunk = body.read(min(65_536, limit + 1))
                if not isinstance(chunk, bytes) or len(chunk) > limit:
                    raise ValueError("áudio Charon excedeu o limite ou stream inválido")
                if not chunk:
                    break
                buffer.extend(chunk)
            if not buffer or declared is not None and len(buffer) != declared:
                raise ValueError("resposta de áudio Charon incompleta ou comprimento divergente")
            return bytes(buffer), response.mime
    audio, mime = response
    if not isinstance(audio, bytes) or not 0 < len(audio) <= MAX_CHARON_AUDIO_BYTES or mime not in ("audio/wav", "audio/pcm"):
        raise ValueError("resultado de áudio Charon inválido ou acima do limite")
    return audio, mime


@dataclass(frozen=True)
class Event:
    sequence: int
    previous: str
    kind: str
    actor: str
    payload: dict

    @property
    def digest(self) -> str:
        raw = json.dumps([self.sequence, self.previous, self.kind, self.actor, self.payload],
                         sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate_charon_gateway_scope(request: CharonDispatch, approval_bytes: bytes, decision: Event) -> None:
    """Validate the pinned record and latest active decision on the gateway side.

    A gateway must resolve these inputs from its own trusted sources under the
    same serialization as revocation, at issuance and consumption.
    """
    if (decision.kind != "approve" or decision.actor != request.reviewer
            or decision.payload.get("pin") != request.pin
            or hashlib.sha256(approval_bytes).hexdigest() != request.pin
            or not isinstance(request.operation_id, str) or not 0 < len(request.operation_id) <= 160):
        raise DispatchDenied("identidade, operação ou versão da aprovação Charon inválida")
    def unique_fields(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("campos de aprovação duplicados")
        return values

    try:
        approval = json.loads(approval_bytes, object_pairs_hook=unique_fields)
        scope = {"profile": "m-documentario-charon", "provider": request.provider, "voice": request.voice,
                 "model": request.model, "reference_sha256": request.reference_sha256,
                 "purpose": request.purpose, "reviewer": request.reviewer}
        if (not isinstance(approval, dict) or request.provider != "gemini" or request.voice != "Charon"
                or request.purpose != "episode_narration"
                or any(approval.get(key) != value for key, value in scope.items())):
            raise ValueError("escopo")
        hashes = approval.get("text_sha256")
        if not isinstance(hashes, list) or hashlib.sha256(request.text.encode("utf-8")).hexdigest() not in hashes:
            raise ValueError("texto")
        issued = datetime.fromisoformat(approval["approved_at"])
        expires = datetime.fromisoformat(approval["expires_at"])
        if not issued <= datetime.now(timezone.utc) < expires:
            raise ValueError("vigência")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise DispatchDenied("escopo ou vigência da aprovação Charon inválidos") from exc


@dataclass(frozen=True)
class Snapshot:
    head: str
    events: tuple[Event, ...]


class VoiceAuthority(Protocol):
    """Authenticated, linearizable reads and CAS appends in a separate trust domain.

    The backend supplies the authenticated actor, authorizes each kind of write,
    and serves the latest committed head. The namespace must not be selectable
    or reset from a restored Voice Lab configuration.
    """

    def snapshot(self, stream: str) -> Snapshot: ...

    def append(self, stream: str, expected_head: str, kind: str, payload: dict) -> Event: ...

    def charon_operation_status(self, operation_id: str) -> str | None:
        """Read a durable operation state without issuing a ticket or dispatching."""
        ...

    def issue_charon_dispatch(self, request: CharonDispatch) -> DispatchTicket:
        """Validate the current approved record and issue a scoped pending ticket.

        Resolve the pinned record independently of the request and bind the
        ticket to the current approval event and operation, refusing another
        scope for the same pending operation. This cannot send.
        """
        ...

    def dispatch_charon(self, ticket: DispatchTicket, request: CharonDispatch) -> tuple[bytes, str] | AudioStream:
        """Atomically consume a ticket and start the send, ordered with revocations.

        Under the same serialization as revoke, authenticate the caller, verify
        the current pin and scope, and durably claim the operation exactly once.
        The gateway owns the transport and caps actual audio bytes as received
        before persisting or returning audio. A stream must be non-buffering,
        respect bounded read(size), and signal failures instead of silent EOF.
        Never return permission for a local send. A denial must prove the
        operation has not started, even if it has since been revoked.
        """
        ...


def get_authority() -> VoiceAuthority:
    """Default until an external adapter is provisioned by the deployment."""
    raise AuthorityError("autoridade externa de voz indisponível")


def read_authority(stream: str) -> Snapshot:
    try:
        snapshot = get_authority().snapshot(stream)
        previous = GENESIS
        for sequence, event in enumerate(snapshot.events, 1):
            if (type(event.sequence) is not int or event.sequence != sequence or event.previous != previous
                    or not isinstance(event.actor, str) or not event.actor.strip()
                    or not isinstance(event.payload, dict)):
                raise AuthorityError("sequência ou continuidade da autoridade de voz inválida")
            previous = event.digest
        if previous != snapshot.head:
            raise AuthorityError("histórico da autoridade de voz incompleto")
    except AuthorityError:
        raise
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError) as exc:
        raise AuthorityError("consulta à autoridade de voz falhou") from exc
    return snapshot


def append_authority(stream: str, snapshot: Snapshot, kind: str, payload: dict) -> Event:
    try:
        event = get_authority().append(stream, snapshot.head, kind, payload)
        if (event.sequence != len(snapshot.events) + 1 or event.previous != snapshot.head
                or event.kind != kind or event.payload != payload or not event.actor.strip()):
            raise AuthorityError("confirmação da autoridade de voz inconsistente")
    except (OSError, RuntimeError, TypeError, AttributeError) as exc:
        raise AuthorityError("gravação na autoridade de voz falhou") from exc
    return event


def record_charon_decision(pin: str, decision: str, reference: str) -> Event:
    """Administrative adapter entry point; only the backend can authenticate a reviewer."""
    if (decision not in {"approve", "revoke"} or len(pin) != 64
            or any(char not in "0123456789abcdef" for char in pin)
            or not reference.strip() or len(reference) > 500):
        raise AuthorityError("decisão de autorização Charon inválida")
    snapshot = read_authority(CHARON_STREAM)
    decisions = [event for event in snapshot.events if event.payload.get("pin") == pin
                 and event.kind in {"approve", "revoke"}]
    if any(event.kind == "revoke" for event in decisions):
        raise AuthorityError("autorização Charon já revogada")
    if (decision == "approve") == bool(decisions):
        raise AuthorityError("transição de autorização Charon inválida")
    return append_authority(CHARON_STREAM, snapshot, decision, {"pin": pin, "reference": reference})


def require_charon_decision(pin: str, reviewer: str) -> None:
    snapshot = read_authority(CHARON_STREAM)
    decisions = [event for event in snapshot.events if event.payload.get("pin") == pin
                 and event.kind in {"approve", "revoke"}]
    if len(decisions) == 1 and decisions[0].kind == "approve" and decisions[0].actor == reviewer:
        return
    append_authority(CHARON_STREAM, snapshot, "denied", {"pin": pin})
    raise AuthorityError("aprovação Charon ausente, revogada ou de revisor incompatível na autoridade externa")



def dispatch_charon(request: CharonDispatch) -> tuple[bytes, str]:
    try:
        backend = get_authority()
        ticket = backend.issue_charon_dispatch(request)
        if (not isinstance(ticket, DispatchTicket) or not isinstance(ticket.token, str)
                or not ticket.token or ticket.scope_sha256 != request.scope_sha256
                or type(ticket.expires_at) not in (int, float) or not time.time() < ticket.expires_at <= time.time() + 60):
            raise DispatchDenied("ticket Charon inválido, incompatível ou expirado")
    except DispatchUncertain:
        raise
    except (AuthorityError, OSError, RuntimeError, TypeError, AttributeError):
        raise DispatchDenied("autoridade Charon recusou ou não emitiu ticket válido") from None
    try:
        response = backend.dispatch_charon(ticket, request)
    except DispatchDenied:
        raise DispatchDenied("autoridade Charon bloqueou o despacho") from None
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError):
        raise DispatchUncertain("resultado do despacho Charon incerto; reconciliação necessária") from None
    try:
        return read_charon_audio(response)
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError):
        raise DispatchUncertain("resposta de áudio Charon inválida; reconciliação necessária") from None
