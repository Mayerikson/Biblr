"""Operate the image-first flow: plan a scene, then accept its Colab return.

No command executes a model, authorizes production or publishes anything.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vbp.asset_preparation import TECHNIQUES
from vbp.audiovisual_feasibility import NARRATIVE_TECHNIQUES
from vbp.config import load_config
from vbp.image_first import accept_image_first_return, plan_scene_execution
from vbp.multimodal.catalog import registry_from_config
from vbp.multimodal.contracts import CapabilityRequest


def load_scene(storyboard, scene_id):
    board = json.loads(Path(storyboard).read_text(encoding="utf-8"))
    matches = [s for s in board["cenas"] if s.get("id") == scene_id]

    if len(matches) != 1:
        raise ValueError("Scene ID must exist exactly once in the storyboard")

    return matches[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    plan = commands.add_parser("plan")
    accept = commands.add_parser("accept")

    for command in (plan, accept):
        command.add_argument("--storyboard", type=Path, required=True)
        command.add_argument("--scene", type=int, required=True)
        command.add_argument("--episode", type=Path, required=True)

    plan.add_argument("--config", type=Path, required=True)
    plan.add_argument("--profile", choices=NARRATIVE_TECHNIQUES, required=True)
    plan.add_argument("--output", type=Path, required=True)
    plan.add_argument("--reference")
    plan.add_argument("--request-id")
    plan.add_argument("--prompt")
    plan.add_argument("--seed", type=int, default=42)
    plan.add_argument("--scene-seconds", type=float)
    plan.add_argument("--available", nargs="*", default=[])
    plan.add_argument(
        "--gpu", action="store_true",
        help="declare that a free GPU was confirmed for this run",
    )
    plan.add_argument("--evidence-root", type=Path)
    plan.add_argument("--evidence", nargs="*", default=[])
    plan.add_argument("--dataset-version")

    accept.add_argument("--stage", type=Path, required=True)
    accept.add_argument("--package", type=Path, required=True)
    accept.add_argument("--model-license", default="")
    accept.add_argument("--license-evidence", default="")

    args = parser.parse_args(argv)
    scene = load_scene(args.storyboard, args.scene)

    if args.command == "accept":
        result = accept_image_first_return(
            scene, args.episode, args.stage, args.package,
            model_license=args.model_license,
            license_evidence=args.license_evidence,
        )
    else:
        if args.reference and not (args.request_id and args.prompt):
            parser.error("--reference requires --request-id and --prompt")
        if not args.config.is_file():
            parser.error("--config file not found")

        task = f"{args.episode.name}-scene-{args.scene}"
        requests = [
            CapabilityRequest(
                task, "video_production", technique, "neutral",
                "automatic", f"{task}-{technique}",
            )
            for technique in TECHNIQUES
        ]
        result = plan_scene_execution(
            scene, requests, registry_from_config(load_config(args.config)),
            narrative_profile=args.profile,
            episode_dir=args.episode,
            output_dir=args.output,
            reference_file=args.reference,
            request_id=args.request_id,
            prompt=args.prompt,
            seed=args.seed,
            scene_seconds=args.scene_seconds,
            available=args.available,
            gpu_available=True if args.gpu else None,
            evidence_root=args.evidence_root,
            evidence_digests=args.evidence,
            dataset_version=args.dataset_version,
        )

    print(json.dumps(result, indent=2, default=str))
    return 2 if result["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
