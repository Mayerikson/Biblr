from types import SimpleNamespace
import subprocess
import pytest
from vbp import hardware_encoder_qualification as q

def test_smoke_test_pass_is_scoped(monkeypatch):
    monkeypatch.setattr(q.shutil,"which",lambda _: "ffmpeg")
    seen={}
    def fake(command,**kwargs):
        seen["command"]=command
        seen["kwargs"]=kwargs
        return SimpleNamespace(returncode=0,stderr="")
    monkeypatch.setattr(q.subprocess,"run",fake)
    result=q.qualify_hardware_encoder("h264_amf")
    assert result["status"] == "SYNTHETIC_SMOKE_TEST_PASSED"
    assert "quality, throughput or stability" in result["scope"]
    assert seen["kwargs"]["shell"] is False
    assert seen["kwargs"]["timeout"] == 8.0
    assert "-f" in seen["command"] and "lavfi" in seen["command"]

def test_rejects_untrusted_encoder():
    with pytest.raises(ValueError):
        q.qualify_hardware_encoder("libx264")

def test_timeout_is_bounded(monkeypatch):
    monkeypatch.setattr(q.shutil,"which",lambda _: "ffmpeg")
    monkeypatch.setattr(q.subprocess,"run",lambda *a,**k: (_ for _ in ()).throw(subprocess.TimeoutExpired("ffmpeg",8)))
    assert q.qualify_hardware_encoder("h264_amf")["status"] == "TIMEOUT"

def test_missing_ffmpeg(monkeypatch):
    monkeypatch.setattr(q.shutil,"which",lambda _: None)
    assert q.qualify_hardware_encoder("h264_amf")["status"] == "FFMPEG_NOT_FOUND"

def test_frame_limit():
    with pytest.raises(ValueError):
        q.qualify_hardware_encoder("h264_amf",frames=100)

def test_timeout_limit():
    with pytest.raises(ValueError):
        q.qualify_hardware_encoder("h264_amf",timeout_seconds=60)
