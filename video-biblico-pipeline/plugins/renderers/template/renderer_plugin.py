"""Template for a trusted external Biblr renderer plugin."""
from pathlib import Path

from vbp.renderers.base import RenderRequest, RENDERER_API_VERSION


class ExampleRenderer:
    plugin_id = "example"
    api_version = RENDERER_API_VERSION
    version = "0.1.0"

    def validate(self, request: RenderRequest) -> list[str]:
        return [] if request.board.get("cenas") else ["storyboard_empty"]

    def estimate(self, request: RenderRequest) -> dict:
        return {"scene_count": len(request.board.get("cenas", [])), "duration_seconds": None}

    def render(self, request: RenderRequest) -> dict:
        raise NotImplementedError("implemente a renderização e retorne {'video': '<path>'}")

    def probe(self, output_path: Path) -> dict:
        raise NotImplementedError("valide o arquivo e retorne {'valid': True, ...}")
