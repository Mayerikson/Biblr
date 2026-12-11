import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp.config import load_config  # noqa: E402
from vbp.demo import responder  # noqa: E402
from vbp.llm import FakeProvider  # noqa: E402
from vbp.pipeline import Pipeline  # noqa: E402


@pytest.fixture
def cfg(tmp_path):
    return load_config(path=tmp_path / "nao-existe.toml", overrides={
        "geral": {"workspace": str(tmp_path / "ws")},
        "video": {"largura": 320, "altura": 180, "fps": 10, "duracao_alvo_min": 1,
                  "palavras_por_minuto": 600, "palavras_por_cena": 30},
        "imagens": {"provedor": "placeholder"}, "narracao": {"provedor": "silencio"},
    })


class SpyProvider(FakeProvider):
    """FakeProvider que registra os prompts recebidos (para verificar feedback e cache)."""

    def __init__(self, fn=responder, name="fake"):
        super().__init__(fn, name=name)
        self.prompts = []

    def complete(self, prompt, temperature):
        self.prompts.append(prompt)
        return super().complete(prompt, temperature)


@pytest.fixture
def make_pipeline(cfg):
    def _make(providers=None, live=False, config=None):
        return Pipeline(config or cfg, providers=providers or [SpyProvider()], live=live, echo=False)
    return _make


@pytest.fixture
def episode():
    return ("EP001", "Davi e Golias", "coragem", "1 Samuel 17:4-11; 1 Samuel 17:45-47", "Davi; Golias")



@pytest.fixture
def fish_quote_clock(monkeypatch):
    from datetime import date

    from vbp import voices

    monkeypatch.setattr(voices, "_fish_today", lambda: date(2026, 12, 11))



@pytest.fixture
def voice_authority(monkeypatch):
    """Synthetic authority outside restored fixture directories."""
    from copy import deepcopy
    from threading import Lock
    from time import time
    from uuid import uuid4

    from vbp import voice_authority as module

    class MemoryAuthority:
        def __init__(self):
            self.streams = {}
            self.actor = "teste"
            self.lock = Lock()
            self.tickets = {}
            self.operations = {}
            self.transport = None

        def snapshot(self, stream):
            with self.lock:
                events = tuple(deepcopy(self.streams.get(stream, [])))
                return module.Snapshot(events[-1].digest if events else module.GENESIS, events)

        def append(self, stream, expected_head, kind, payload):
            with self.lock:
                events = self.streams.setdefault(stream, [])
                head = events[-1].digest if events else module.GENESIS
                if head != expected_head:
                    raise module.AuthorityError("fixture CAS conflict")
                event = module.Event(len(events) + 1, head, kind, self.actor, deepcopy(payload))
                events.append(event)
                return deepcopy(event)

        def _check_charon(self, request):
            decisions = [e for e in self.streams.get(module.CHARON_STREAM, [])
                         if e.payload.get("pin") == request.pin and e.kind in {"approve", "revoke"}]
            if len(decisions) != 1 or decisions[0].kind != "approve" or decisions[0].actor != request.reviewer:
                raise module.DispatchDenied("fixture revocation or missing approval")
            return decisions[0].digest

        def issue_charon_dispatch(self, request):
            with self.lock:
                version = self._check_charon(request)
                if request.operation_id in self.operations:
                    raise module.DispatchUncertain("fixture operation already claimed")
                for ticket, issued_version in self.tickets.values():
                    if ticket.scope_sha256 == request.scope_sha256 and issued_version == version:
                        return ticket
                ticket = module.DispatchTicket(uuid4().hex, request.scope_sha256, time() + 30)
                self.tickets[ticket.token] = (ticket, version)
                return ticket

        def dispatch_charon(self, ticket, request):
            with self.lock:
                version = self._check_charon(request)
                if request.operation_id in self.operations:
                    raise module.DispatchUncertain("fixture operation already claimed")
                if (self.tickets.get(ticket.token) != (ticket, version)
                        or ticket.scope_sha256 != request.scope_sha256 or ticket.expires_at <= time()
                        or self.transport is None):
                    raise module.DispatchDenied("fixture ticket rejected or transport unavailable")
                del self.tickets[ticket.token]
                self.operations[request.operation_id] = "STARTED"
            result = self.transport(request)
            with self.lock:
                self.operations[request.operation_id] = "COMPLETED"
            return result

    authority = MemoryAuthority()
    monkeypatch.setattr(module, "get_authority", lambda: authority)
    return authority
