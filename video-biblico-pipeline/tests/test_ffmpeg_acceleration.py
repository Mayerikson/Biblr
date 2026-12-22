from types import SimpleNamespace
import subprocess
import pytest
from vbp import ffmpeg_acceleration as probe

def test_detects_encoder_build_support(monkeypatch):
    monkeypatch.setattr(probe.shutil,"which",lambda _: "ffmpeg.exe")
    monkeypatch.setattr(probe.subprocess,"run",lambda *a,**k: SimpleNamespace(returncode=0,stdout=" V..... h264_amf AMD AMF\n V..... hevc_nvenc NVIDIA NVENC\n"))
    result = probe.inspect_ffmpeg_encoders()
    assert result["encoders"]["amd_amf"] == ["h264_amf"]
    assert result["encoders"]["nvidia_nvenc"] == ["hevc_nvenc"]
    assert result["hardware_qualification"] == "NOT_TESTED"

def test_missing_ffmpeg(monkeypatch):
    monkeypatch.setattr(probe.shutil,"which",lambda _: None)
    assert probe.inspect_ffmpeg_encoders()["status"] == "FFMPEG_NOT_FOUND"

def test_timeout_is_reported(monkeypatch):
    monkeypatch.setattr(probe.shutil,"which",lambda _: "ffmpeg")
    def fail(*args,**kwargs):
        raise subprocess.TimeoutExpired("ffmpeg",5)
    monkeypatch.setattr(probe.subprocess,"run",fail)
    assert probe.inspect_ffmpeg_encoders()["status"] == "FFMPEG_PROBE_FAILED"

def test_invalid_timeout():
    with pytest.raises(ValueError):
        probe.inspect_ffmpeg_encoders("ffmpeg",timeout_seconds=0)

def test_no_shell_execution(monkeypatch):
    monkeypatch.setattr(probe.shutil,"which",lambda _: "ffmpeg")
    seen={}
    def fake(args,**kwargs):
        seen.update(kwargs)
        return SimpleNamespace(returncode=1,stdout="")
    monkeypatch.setattr(probe.subprocess,"run",fake)
    probe.inspect_ffmpeg_encoders()
    assert seen["shell"] is False
    assert seen["timeout"] == 5.0
