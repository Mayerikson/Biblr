#!/usr/bin/env python3
"""Split the image stage between machines and join the results back.

    python scripts/studio.py plan EP001            # JSON list of scene groups
    python scripts/studio.py show EP001            # text and frames, or why they were refused
    python scripts/studio.py join EP001 folder...  # verified images from each machine
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp import autonomy  # noqa: E402
from vbp.assets import Manifest  # noqa: E402
from vbp.config import load_config  # noqa: E402
from vbp.media import scene_name  # noqa: E402
from vbp.state import State, sha256_file, sha256_text  # noqa: E402


def plan(ep_dir: Path, machines: int) -> list[str]:
    ids = [scene["id"] for scene in json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))["cenas"]]
    return [",".join(map(str, ids[i::machines])) for i in range(min(machines, len(ids)))]


def show(ep_dir: Path) -> None:
    for name in ("roteiro.md", "roteiro.rejeitado.json", "REVISAO.txt"):
        if (ep_dir / name).is_file():
            print(f"===== {name}\n{(ep_dir / name).read_text(encoding='utf-8')}")
    if (ep_dir / "storyboard.json").is_file():
        board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
        for scene in board["cenas"]:
            print(f"--- {scene['id']} {scene['plano']} | {scene['texto']}\n{scene['prompt_imagem']}")


def join(ep_dir: Path, folders: list[Path]) -> int:
    """Copy only images whose bytes match their manifest and whose prompt is the approved one."""
    board = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    prompts = {scene_name(s["id"]): sha256_text(s["prompt_imagem"]) for s in board["cenas"]}
    target = ep_dir / "imagens"
    target.mkdir(parents=True, exist_ok=True)
    manifest, joined = Manifest(target), 0
    for folder in folders:
        for stem, entry in Manifest(folder).data.items():
            source, sidecar = folder / f"{stem}.png", folder / f"{stem}.png.json"
            if stem not in prompts or entry.get("gerado") is not True or source.is_symlink():
                raise ValueError(f"imagem inesperada: {stem}")
            origin = json.loads(sidecar.read_text(encoding="utf-8"))
            if sha256_file(source) != entry["arquivo_hash"] or origin["prompt_sha256"] != prompts[stem]:
                raise ValueError(f"imagem não confere com o storyboard: {stem}")
            shutil.copyfile(source, target / source.name)
            shutil.copyfile(sidecar, target / sidecar.name)
            manifest.record(stem, target / source.name, entry["entrada"], generated=True)
            joined += 1
    return joined


def cleared(cfg, ep_id: str) -> bool:
    row = autonomy.technical_status(State(cfg.workspace / "estado.sqlite3"), ep_id,
                                    cfg.workspace / "episodios" / ep_id, cfg)
    return bool(row and row["approved"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "show", "join"))
    parser.add_argument("episode")
    parser.add_argument("folders", nargs="*", type=Path)
    parser.add_argument("--machines", type=int, default=20)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    cfg = load_config(args.config)
    ep_dir = cfg.workspace / "episodios" / args.episode.upper()
    if args.action == "show":
        show(ep_dir)
        return 0
    if args.action == "plan":
        if not cleared(cfg, args.episode.upper()):
            print("episódio sem aprovação técnica; revise o texto", file=sys.stderr)
            return 1
        print(json.dumps(plan(ep_dir, args.machines)))
        return 0
    try:
        count = join(ep_dir, args.folders)
    except (OSError, ValueError, KeyError) as exc:
        print(f"imagens recusadas: {exc}", file=sys.stderr)
        return 1
    if autonomy.enabled(cfg):
        autonomy.record(State(cfg.workspace / "estado.sqlite3"), {}, count, 0, False)
    print(f"{count} imagens conferidas e reunidas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
