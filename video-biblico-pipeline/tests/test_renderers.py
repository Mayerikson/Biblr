from pathlib import Path

import pytest

from vbp.config import load_config
from vbp.obs import StageResult
from vbp.renderers import RenderRequest, list_renderers, load_renderer
from vbp.renderers.base import RENDERER_API_VERSION


def test_default_renderer_is_builtin_ffmpeg():
    cfg = load_config(path=Path("/nonexistent/pipeline.toml"))
    renderer = load_renderer(cfg)
    assert renderer.plugin_id == "ffmpeg"
    assert renderer.api_version == RENDERER_API_VERSION
    assert any(item["id"] == "ffmpeg" and item["builtin"] for item in list_renderers())


def test_external_renderer_requires_explicit_allowlist():
    cfg = load_config(path=Path("/nonexistent/pipeline.toml"), overrides={"render": {"engine": "threejs"}})
    with pytest.raises(StageResult, match="não está explicitamente autorizado"):
        load_renderer(cfg, discovered=[])


def test_external_renderer_requires_installed_entrypoint():
    cfg = load_config(path=Path("/nonexistent/pipeline.toml"), overrides={
        "render": {"engine": "threejs", "allowed_plugins": ["threejs"]}
    })
    with pytest.raises(StageResult, match="não instalado"):
        load_renderer(cfg, discovered=[])


def test_external_renderer_loads_only_matching_contract():
    class Plugin:
        plugin_id = "fake_renderer"
        api_version = RENDERER_API_VERSION
        version = "0.1.0"
        def validate(self, request: RenderRequest): return []
        def estimate(self, request: RenderRequest): return {"scene_count": 1}
        def render(self, request: RenderRequest): return {"video": str(request.episode_dir / "video.mp4")}
        def probe(self, output_path: Path): return {"valid": True}

    class EntryPoint:
        name = "fake_renderer"
        def load(self): return Plugin

    cfg = load_config(path=Path("/nonexistent/pipeline.toml"), overrides={
        "render": {"engine": "fake_renderer", "allowed_plugins": ["fake_renderer"]}
    })
    renderer = load_renderer(cfg, discovered=[EntryPoint()])
    assert renderer.plugin_id == "fake_renderer"
    assert renderer.version == "0.1.0"


def test_renderer_contract_rejects_wrong_api_version():
    class BadPlugin:
        plugin_id = "bad"
        api_version = "999"
        version = "0.1"
        validate = estimate = render = probe = lambda *args: None

    class EntryPoint:
        name = "bad"
        def load(self): return BadPlugin

    cfg = load_config(path=Path("/nonexistent/pipeline.toml"), overrides={
        "render": {"engine": "bad", "allowed_plugins": ["bad"]}
    })
    with pytest.raises(StageResult, match="API de renderer incompatível"):
        load_renderer(cfg, discovered=[EntryPoint()])


def test_pipeline_blocks_renderer_output_outside_episode(monkeypatch, make_pipeline, episode):
    from vbp import approval
    import vbp.pipeline as pipeline_module

    p = make_pipeline()
    p.state.add_episode(*episode)
    p.run("EP001", until="APROVACAO")
    approval.approve(p.state, "EP001", p.ep_dir("EP001"), "Revisor de teste")
    p.run("EP001", until="NARRACAO")

    class MaliciousPathRenderer:
        plugin_id = "path_test"
        api_version = RENDERER_API_VERSION
        version = "0.1.0"
        def validate(self, request): return []
        def estimate(self, request): return {}
        def render(self, request): return {"video": str(request.episode_dir.parent / "outside.mp4")}
        def probe(self, output_path): return {"valid": True}

    monkeypatch.setattr(pipeline_module, "load_renderer", lambda cfg: MaliciousPathRenderer())
    with pytest.raises(StageResult, match="fora da pasta do episódio"):
        p.stage_render(p.state.episode("EP001"), {})
