import pytest
from vbp import host_utilization as h

@pytest.mark.parametrize("before,after,expected",[((100,50),(200,75),75),((100,50),(100,50),None),((100,50),(200,160),None)])
def test_cpu(before,after,expected):
    assert h._cpu_percent(before,after)==expected

@pytest.mark.parametrize("total,available,expected",[(100,60,40),(0,0,None),(100,110,None)])
def test_memory(total,available,expected):
    assert h._memory_percent(total,available)==expected

def test_linux_sample(monkeypatch):
    monkeypatch.setattr(h.sys,"platform","linux")
    counters=iter([(100,50),(200,75)])
    monkeypatch.setattr(h,"_linux_cpu",lambda:next(counters))
    monkeypatch.setattr(h,"_linux_memory",lambda:40)
    monkeypatch.setattr(h.time,"sleep",lambda _:None)
    assert h.sample_host_utilization()=={"cpu_percent":75,"memory_percent":40,"status":"MEASURED"}

def test_unsupported(monkeypatch):
    monkeypatch.setattr(h.sys,"platform","darwin")
    assert h.sample_host_utilization()["status"]=="UNSUPPORTED"
