"""Evaluate the DSS001 Visual Bible against its exact editorial storyboard.

This command is offline and read-only. It does not generate assets or approve media.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from vbp.visual_bible import evaluate_visual_bible


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--episode-dir",
        type=Path,
        default=ROOT / "docs" / "episodes" / "DSS001",
        help="Directory containing visual-bible.v1.json and storyboard.json",
    )
    parser.add_argument("--output", type=Path, help="Optional path for the JSON report")
    args = parser.parse_args()

    bible_path = args.episode_dir / "visual-bible.v1.json"
    storyboard_path = args.episode_dir / "storyboard.json"
    bible = json.loads(bible_path.read_text(encoding="utf-8"))
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scene_ids = [scene["id"] for scene in storyboard["cenas"]]
    report = evaluate_visual_bible(bible, storyboard_scene_ids=scene_ids)
    def display_path(path: Path) -> str:
        try:
            return str(path.resolve().relative_to(ROOT))
        except ValueError:
            return str(path.resolve())

    report["source_files"] = {
        "visual_bible": display_path(bible_path),
        "storyboard": display_path(storyboard_path),
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    sys.stdout.write(rendered)
    return 0 if report["status"] in {"PASS", "WARN", "NOT_ASSESSED"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
