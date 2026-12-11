"""Contract for the external, rollback-resistant Voice Lab authority.

A deployment must supply a trusted client. There is deliberately no local store.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import time
from typing import Protocol


CAPTURE_STREAM = "voice:capture"
CHARON_STREAM = "voice:charon"
GENESIS = "0" * 64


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

    def issue_charon_dispatch(self, request: CharonDispatch) -> DispatchTicket:
        """Create a short-lived pending ticket. This operation cannot send media."""
        ...

    def dispatch_charon(self, ticket: DispatchTicket, request: CharonDispatch) -> tuple[bytes, str]:
        """Atomically consume a ticket and start the send, ordered with revocations.

        Under the same serialization as revoke, authenticate the caller, verify
        the current pin and scope, and durably claim the operation exactly once.
        The gateway owns the transport. Never return permission for a local send.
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
        audio, mime = backend.dispatch_charon(ticket, request)
        if not isinstance(audio, bytes) or not audio or mime not in {"audio/wav", "audio/pcm"}:
            raise ValueError("resultado de áudio inválido")
    except DispatchDenied:
        raise DispatchDenied("autoridade Charon bloqueou o despacho") from None
    except (AuthorityError, OSError, RuntimeError, ValueError, TypeError, AttributeError):
        raise DispatchUncertain("resultado do despacho Charon incerto; reconciliação necessária") from None
    return audio, mime
