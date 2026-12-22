"""Stable contract for pluggable video renderers.

Plugins receive only the episode workspace and normalized pipeline config. They
must write their final artifact inside the episode workspace and return its path.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

RENDERER_API_VERSION = "1"


@dataclass(frozen=True)
class RenderRequest:
    board: dict[str, Any]
    episode_dir: Path
    config: Any
    run_id: str


class Renderer(Protocol):
    plugin_id: str
    api_version: str
    version: str

    def validate(self, request: RenderRequest) -> list[str]: ...
    def estimate(self, request: RenderRequest) -> dict[str, Any]: ...
    def render(self, request: RenderRequest) -> dict[str, Any]: ...
    def probe(self, output_path: Path) -> dict[str, Any]: ...


def validate_renderer_contract(renderer: Any, expected_id: str | None = None) -> None:
    required = ("plugin_id", "api_version", "version", "validate", "estimate", "render", "probe")
    missing = [name for name in required if not hasattr(renderer, name)]
    if missing:
        raise TypeError(f"renderer contract incompleto: {', '.join(missing)}")
    if renderer.api_version != RENDERER_API_VERSION:
        raise TypeError(f"API de renderer incompatível: {renderer.api_version!r}; esperada {RENDERER_API_VERSION}")
    if expected_id and renderer.plugin_id != expected_id:
        raise TypeError(f"plugin_id divergente: {renderer.plugin_id!r}; esperado {expected_id!r}")
    for method in ("validate", "estimate", "render", "probe"):
        if not callable(getattr(renderer, method)):
            raise TypeError(f"renderer.{method} precisa ser callable")


def estimate_frame_workload(duration_seconds: float, fps: int, seconds_per_frame: float) -> dict[str, Any]:
    import math
    for value in (duration_seconds, seconds_per_frame):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError("invalid workload input")
    if type(fps) is not int or not 1 <= fps <= 120:
        raise ValueError("invalid fps")
    frames = math.ceil(duration_seconds * fps)
    return {"frames": frames, "estimated_seconds": round(frames * seconds_per_frame, 3), "estimate_only": True, "dispatch_authorized": False}
