"""Synthetic gateway, with optional SQLite checkpoint for sequential process-restart tests."""
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict
import json
import sqlite3
from threading import Lock
from time import time
from uuid import uuid4

from vbp import voice_authority as module


class SyntheticAuthority:
    def __init__(self, db_path=None):
        self.streams = {}
        self.actor = "teste"
        self.lock = Lock()
        self.tickets = {}
        self.operations = {}
        self.pending_scopes = {}
        self.approvals = {}
        self.transport = None
        self.db_path = db_path
        if db_path is not None:
            with closing(sqlite3.connect(db_path)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS fixture_state (id INTEGER PRIMARY KEY, payload TEXT)")
                row = db.execute("SELECT payload FROM fixture_state WHERE id=1").fetchone()
            if row:
                data = json.loads(row[0])
                self.streams = {stream: [module.Event(**item) for item in events]
                                for stream, events in data["streams"].items()}
                self.tickets = {key: (module.DispatchTicket(**ticket), version)
                                for key, (ticket, version) in data["tickets"].items()}
                self.operations = data["operations"]
                self.pending_scopes = data["pending_scopes"]
                self.approvals = {key: raw.encode("utf-8") for key, raw in data["approvals"].items()}

    def _persist(self):
        if self.db_path is not None:
            payload = json.dumps({
                "streams": {key: [asdict(event) for event in events] for key, events in self.streams.items()},
                "tickets": {key: (asdict(ticket), version) for key, (ticket, version) in self.tickets.items()},
                "operations": self.operations,
                "pending_scopes": self.pending_scopes,
                "approvals": {key: raw.decode("utf-8") for key, raw in self.approvals.items()},
            })
            with closing(sqlite3.connect(self.db_path)) as db, db:
                db.execute("INSERT OR REPLACE INTO fixture_state VALUES (1, ?)", (payload,))

    def add_approval(self, pin, raw):
        with self.lock:
            self.approvals[pin] = raw
            self._persist()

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
            self._persist()
            return deepcopy(event)

    def _check_charon(self, request):
        decisions = [e for e in self.streams.get(module.CHARON_STREAM, [])
                     if e.payload.get("pin") == request.pin and e.kind in {"approve", "revoke"}]
        if len(decisions) != 1 or decisions[0].kind != "approve":
            raise module.DispatchDenied("fixture revocation or missing approval")
        approval = self.approvals.get(request.pin)
        if approval is None:
            raise module.DispatchDenied("fixture approval record unavailable")
        module.validate_charon_gateway_scope(request, approval, decisions[0])
        return decisions[0].digest

    def issue_charon_dispatch(self, request):
        with self.lock:
            if request.operation_id in self.operations:
                raise module.DispatchUncertain("fixture operation already claimed")
            version = self._check_charon(request)
            previous_scope = self.pending_scopes.get(request.operation_id)
            if previous_scope is not None and previous_scope != request.scope_sha256:
                raise module.DispatchDenied("fixture operation already bound to another scope")
            for ticket, issued_version in self.tickets.values():
                if ticket.scope_sha256 == request.scope_sha256 and issued_version == version and ticket.expires_at > time():
                    return ticket
            ticket = module.DispatchTicket(uuid4().hex, request.scope_sha256, time() + 30)
            self.tickets[ticket.token] = (ticket, version)
            self.pending_scopes[request.operation_id] = request.scope_sha256
            self._persist()
            return ticket

    def dispatch_charon(self, ticket, request):
        with self.lock:
            if request.operation_id in self.operations:
                raise module.DispatchUncertain("fixture operation already claimed")
            version = self._check_charon(request)
            if (self.tickets.get(ticket.token) != (ticket, version)
                    or ticket.scope_sha256 != request.scope_sha256 or ticket.expires_at <= time()
                    or self.transport is None):
                raise module.DispatchDenied("fixture ticket rejected or transport unavailable")
            del self.tickets[ticket.token]
            self.operations[request.operation_id] = "STARTED"
            self._persist()
        try:
            result = module.read_charon_audio(self.transport(request))
        except (OSError, ValueError) as exc:
            raise module.DispatchUncertain("fixture result was not received within the audio contract") from exc
        with self.lock:
            self.operations[request.operation_id] = "COMPLETED"
            self._persist()
        return result

    def charon_operation_status(self, operation_id):
        with self.lock:
            return self.operations.get(operation_id)
