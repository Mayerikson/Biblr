"""Built-in FFmpeg renderer; preserves the existing, tested render path."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from .base import RenderRequest, RENDERER_API_VERSION


class FFmpegRenderer:
    plugin_id = "ffmpeg"
    api_version = RENDERER_API_VERSION
    version = "builtin-1"

    def validate(self, request: RenderRequest) -> list[str]:
        issues: list[str] = []
        if not request.board.get("cenas"):
            issues.append("storyboard_empty")
        if not shutil.which("ffmpeg"):
            issues.append("ffmpeg_not_found")
        if not shutil.which("ffprobe"):
            issues.append("ffprobe_not_found")
        for scene in request.board.get("cenas", []):
            stem = f"cena_{int(scene['id']):03d}"
            if "native_clip" in scene:
                if not request.config.get_path("video.continuous_shot_clock", False) or any(
                    k in scene for k in ("layered_motion", "character_motion", "character_rigging", "multi_character_rigging")
                ):
                    issues.append(f"native_clip_mode_invalid:{stem}")
            elif not any((request.episode_dir / "imagens" / f"{stem}{ext}").is_file()
                       for ext in (".png", ".jpg", ".jpeg", ".webp")):
                issues.append(f"image_missing:{stem}")
            if not any((request.episode_dir / "audio" / f"{stem}{ext}").is_file()
                       for ext in (".wav", ".mp3", ".m4a", ".ogg")):
                issues.append(f"audio_missing:{stem}")
        return issues

    def estimate(self, request: RenderRequest) -> dict[str, Any]:
        return {
            "scene_count": len(request.board.get("cenas", [])),
            "width": int(request.config.get_path("video.largura", 1920)),
            "height": int(request.config.get_path("video.altura", 1080)),
            "fps": int(request.config.get_path("video.fps", 25)),
            "duration_seconds": None,
            "cost": "local_cpu_gpu_usage_not_priced",
        }

    def render(self, request: RenderRequest) -> dict[str, Any]:
        # Local import avoids a module cycle and keeps the old implementation intact.
        from ..media import render
        return render(request.board, request.episode_dir, request.config)

    def probe(self, output_path: Path) -> dict[str, Any]:
        from ..media import probe_video
        return probe_video(output_path)
