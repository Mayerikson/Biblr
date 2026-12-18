"""Offline checks for the narrow owner-operated authorization helper."""
from pathlib import Path
import runpy
import tomllib

import pytest

TOOL = Path(__file__).resolve().parents[1] / "scripts" / "prepare-dss001-charon-approval.py"


def test_config_updates_only_gemini_enable_and_pin():
    helper = runpy.run_path(str(TOOL))
    source = '[providers.gemini]\nenabled = false # keep\nmodel = "gemini-3.8-flash-tts"\n[providers.fish]\nenabled = false\n'
    pin = "a" * 64
    result = helper["config_with_pin"](source, pin)
    assert tomllib.loads(result) == {
        "providers": {"gemini": {"enabled": True, "model": "gemini-3.8-flash-tts"},
                      "fish": {"enabled": False}},
        "charon_authorization": {"status": "approved", "sha256": pin},
    }
    assert "# keep" in result
    with pytest.raises(ValueError, match="sobrescrever"):
        helper["config_with_pin"](result, "b" * 64)
    assert len(helper["HASHES"]) == len(set(helper["HASHES"])) == 4
