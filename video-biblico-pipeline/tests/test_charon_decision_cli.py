from pathlib import Path
from types import SimpleNamespace

import pytest

from vbp import cli, voice_authority


@pytest.mark.parametrize("decision", ["approve", "revoke"])
def test_charon_decision_passes_pin_before_decision(monkeypatch, decision, capsys):
    calls = []
    event = SimpleNamespace(sequence=1, actor="test-reviewer", digest="a" * 64)

    def record_charon_decision(pin, selected_decision, reference):
        calls.append((pin, selected_decision, reference))
        return event

    monkeypatch.setattr(voice_authority, "record_charon_decision", record_charon_decision)

    args = SimpleNamespace(
        action="charon-decision",
        decision=decision,
        sha256="b" * 64,
        reference="test-evidence://charon-rights",
    )
    cfg = SimpleNamespace(voice_library=Path("unused"))

    assert cli.cmd_voice(cfg, args) == 0
    assert calls == [("b" * 64, decision, "test-evidence://charon-rights")]
    assert '"status": "PASS"' in capsys.readouterr().out
