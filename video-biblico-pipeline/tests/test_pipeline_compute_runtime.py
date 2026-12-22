from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from vbp import pipeline
from vbp.compute_runtime import ComputeRuntime

def test_render_stage_blocks_before_render_when_slot_occupied(monkeypatch,tmp_path):
    instance = pipeline.Pipeline.__new__(pipeline.Pipeline)
    instance.cfg = {}
    instance.compute_runtime = ComputeRuntime("economico")
    instance.ep_dir = lambda _: tmp_path
    instance._board = lambda _: {"cenas":[]}
    instance.obs = SimpleNamespace(run_id="fixture")
    renderer = Mock()
    renderer.validate.return_value = []
    monkeypatch.setattr(pipeline,"load_renderer",lambda _: renderer)
    with instance.compute_runtime.job_slot():
        with pytest.raises(pipeline.StageResult):
            instance.stage_render({"id":"fixture"}, {})
    renderer.render.assert_not_called()
