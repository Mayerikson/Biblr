"""Renderer discovery and explicit plugin allowlisting."""
from __future__ import annotations

import re
from importlib import metadata
from typing import Any, Iterable

from ..obs import StageResult
from .base import validate_renderer_contract
from .ffmpeg import FFmpegRenderer

PLUGIN_GROUP = "vbp.renderers"
_PLUGIN_ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


def _entry_points() -> list[Any]:
    points = metadata.entry_points()
    if hasattr(points, "select"):
        return list(points.select(group=PLUGIN_GROUP))
    return list(points.get(PLUGIN_GROUP, []))


def list_renderers() -> list[dict[str, Any]]:
    rows = [{"id": "ffmpeg", "installed": True, "builtin": True, "api_version": "1"}]
    for ep in sorted(_entry_points(), key=lambda item: item.name):
        rows.append({"id": ep.name, "installed": True, "builtin": False,
                     "api_version": "declared_by_plugin", "distribution": getattr(getattr(ep, "dist", None), "name", None)})
    return rows


def load_renderer(config: Any, discovered: Iterable[Any] | None = None):
    engine = str(config.get_path("render.engine", "ffmpeg")).strip().lower()
    if not _PLUGIN_ID.fullmatch(engine):
        raise StageResult("BLOCKED", "identificador de renderer inválido")
    if engine == "ffmpeg":
        return FFmpegRenderer()

    allowlist = config.get_path("render.allowed_plugins", []) or []
    if not isinstance(allowlist, list) or engine not in allowlist:
        raise StageResult("BLOCKED", f"renderer '{engine}' não está explicitamente autorizado em render.allowed_plugins")

    candidates = list(discovered) if discovered is not None else _entry_points()
    entry = next((ep for ep in candidates if ep.name == engine), None)
    if entry is None:
        raise StageResult("BLOCKED", f"renderer '{engine}' não instalado; instale o plugin compatível e rode `vbp renderers`")
    try:
        loaded = entry.load()
        renderer = loaded() if isinstance(loaded, type) else loaded
        validate_renderer_contract(renderer, expected_id=engine)
    except Exception as exc:
        raise StageResult("BLOCKED", f"não foi possível carregar o renderer '{engine}': {type(exc).__name__}: {str(exc)[:240]}") from exc
    return renderer
