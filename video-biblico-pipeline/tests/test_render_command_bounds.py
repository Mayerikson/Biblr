import subprocess
from unittest.mock import Mock
import pytest
from vbp import media

def test_timeout(monkeypatch):
    call=Mock(side_effect=subprocess.TimeoutExpired(["ffmpeg"],10))
    monkeypatch.setattr(media.subprocess,"run",call)
    with pytest.raises(media.StageResult):
        media.run(["ffmpeg"],timeout_seconds=10)
    assert call.call_args.kwargs["timeout"]==10

def test_legacy_command(monkeypatch):
    call=Mock(return_value=Mock(returncode=0))
    monkeypatch.setattr(media.subprocess,"run",call)
    media.run(["ffmpeg"])
    assert "timeout" not in call.call_args.kwargs
