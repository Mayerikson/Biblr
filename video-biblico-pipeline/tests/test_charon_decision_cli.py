from contextlib import contextmanager
import hashlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from vbp import cli, local_files, voice_authority, voices


@pytest.mark.parametrize("decision", ["approve", "revoke"])
def test_charon_decision_passes_pin_before_decision(monkeypatch, decision, capsys):
    calls = []
    event = SimpleNamespace(sequence=1, actor="test-reviewer", digest="a" * 64)
    approval_bytes = b"approval-record"
    evidence_bytes = b"evidence-record"
    approval_sha = hashlib.sha256(approval_bytes).hexdigest()
    evidence_sha = hashlib.sha256(evidence_bytes).hexdigest()

    if decision == "approve":
        class Directory:
            def read(self, name, limit):
                assert limit in (65_536, 2_000_000)
                return {
                    approval_sha + ".json": approval_bytes,
                    evidence_sha + ".evidence": evidence_bytes,
                }.get(name)

        @contextmanager
        def pinned_directory(_path):
            yield Directory()

        monkeypatch.setattr(local_files, "pinned_directory", pinned_directory)
        monkeypatch.setattr(
            voices, "_decode_voice_card",
            lambda raw: {"evidence_sha256": evidence_sha} if raw == approval_bytes else {},
        )

    def record_charon_decision(pin, selected_decision, reference, **kwargs):
        calls.append((pin, selected_decision, reference, kwargs))
        return event

    monkeypatch.setattr(voice_authority, "record_charon_decision", record_charon_decision)

    args = SimpleNamespace(
        action="charon-decision",
        decision=decision,
        sha256=approval_sha if decision == "approve" else "b" * 64,
        reference="test-evidence://charon-rights",
    )
    cfg = SimpleNamespace(voice_library=Path("unused"))

    assert cli.cmd_voice(cfg, args) == 0
    assert len(calls) == 1
    pin, selected, reference, kwargs = calls[0]
    assert (pin, selected, reference) == (
        args.sha256, decision, "test-evidence://charon-rights"
    )
    if decision == "approve":
        assert kwargs == {
            "approval_bytes": approval_bytes,
            "evidence_bytes": evidence_bytes,
        }
    else:
        assert kwargs == {"approval_bytes": None, "evidence_bytes": None}
    assert '"status": "PASS"' in capsys.readouterr().out
