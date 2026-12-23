
"""Offline native video import for the existing cinematic pilot."""

import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from .asset_registry import add_asset, RIGHTS
from .native_clip import stage_native_clip, MAX_BYTES
from .state import sha256_file


def import_native_manifest(manifest_path, episode_dir):
    """Import bounded local clips using existing provenance validation."""
    manifest_path = Path(manifest_path)
    episode_dir = Path(episode_dir)

    with manifest_path.open("rb") as handle:
        payload = handle.read(16385)

    if len(payload) > 16384:
        raise ValueError("Native manifest exceeds pilot limit")

    entries = json.loads(payload)

    if not isinstance(entries, list) or not 1 <= len(entries) <= 3:
        raise ValueError("Expected one to three native scenes")

    required = {
        "scene", "mp4", "sha256", "license_name",
        "evidence", "rights_status"
    }

    optional = {
        "source_url", "creator", "generated_by", "model"
    }

    imported = {}

    with TemporaryDirectory(prefix="biblr-pilot-native-") as temp:
        staging = Path(temp)
        (staging / "videos").mkdir()

        for entry in entries:
            if (
                not isinstance(entry, dict)
                or not required.issubset(entry)
                or not set(entry).issubset(required | optional)
            ):
                raise ValueError("Invalid native manifest entry")

            shot = entry["scene"]

            if (
                type(shot) is not int
                or shot not in (1, 2, 3)
                or shot in imported
            ):
                raise ValueError("Invalid or duplicate native scene")

            name = entry["mp4"]

            if not isinstance(name, str) or not re.fullmatch(
                r"[A-Za-z0-9_-]+\.mp4", name
            ):
                raise ValueError("Expected local MP4 filename")

            for key in set(entry) - {"scene"}:
                if not isinstance(entry[key], str):
                    raise ValueError("Invalid native metadata")

            if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
                raise ValueError("Invalid native digest")

            if entry["rights_status"] not in RIGHTS - {"NOT_CONFIRMED"}:
                raise ValueError("Native rights not confirmed")

            source = manifest_path.parent / name

            if source.is_symlink() or not source.is_file():
                raise ValueError("Expected regular local MP4")

            relative = f"videos/cena_{shot:03d}.mp4"
            target = staging / relative

            remaining = MAX_BYTES

            with source.open("rb") as inp, target.open("xb") as out:
                while chunk := inp.read(1024 * 1024):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("Native clip exceeds size limit")
                    out.write(chunk)

            if sha256_file(target) != entry["sha256"]:
                raise ValueError("Native digest mismatch")

            metadata = {
                key: entry[key]
                for key in (required | optional) - {
                    "scene", "mp4", "sha256"
                }
                if key in entry
            }

            add_asset(
                staging,
                file=relative,
                kind="video",
                **metadata,
            )

            verified = stage_native_clip(
                staging,
                relative,
                staging / f"verified_{shot}.mp4",
            )

            if verified["duration_seconds"] < 4:
                raise ValueError("Native clip shorter than pilot scene")

            imported[shot] = {
                "file": relative,
                **verified,
            }

        videos = episode_dir / "videos"
        videos.mkdir(parents=True, exist_ok=False)

        for asset in imported.values():
            shutil.copyfile(
                staging / asset["file"],
                episode_dir / asset["file"],
            )

        with (episode_dir / "assets_registry.json").open("xb") as out:
            registry = json.loads(
                (staging / "assets_registry.json").read_text(
                    encoding="utf-8"
                )
            )
            registry["episode_id"] = episode_dir.name
            out.write(json.dumps(
                registry, ensure_ascii=False, indent=2
            ).encode("utf-8"))

    return imported
