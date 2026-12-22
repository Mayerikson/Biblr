from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vbp import pipeline
from vbp.config import Config
from vbp.compute_runtime import ComputeRuntime

@pytest.mark.parametrize("cpu,ram",[(90,20),(20,90),(None,20)])
def test_blocked_admission(monkeypatch,tmp_path,cpu,ram):
    instance = pipeline.Pipeline.__new__(pipeline.Pipeline)
    instance.cfg = Config({"compute":{"resource_admission":True}})
    instance.compute_runtime = ComputeRuntime("economico")
    instance.ep_dir = lambda _: tmp_path
    instance._board = lambda _: {"cenas":[]}
    instance.obs = SimpleNamespace(run_id="fixture",event=Mock())
    renderer = Mock()
    renderer.validate.return_value = []
    monkeypatch.setattr(pipeline,"load_renderer",lambda _:renderer)
    monkeypatch.setattr(pipeline,"sample_host_utilization",lambda:{"cpu_percent":cpu,"memory_percent":ram})
    with pytest.raises(pipeline.StageResult):
        instance.stage_render({"id":"fixture"}, {})
    renderer.render.assert_not_called()
    instance.obs.event.assert_called_once()
    with instance.compute_runtime.job_slot(timeout_seconds=0):
        pass
