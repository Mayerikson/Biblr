#!/usr/bin/env bash
# Execute inside the CI network namespace, after dependency setup.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [[ -e .env || -L .env || -e config/pipeline.toml || -L config/pipeline.toml ]]; then
    echo "CI requires the repository examples, with no local .env or pipeline.toml." >&2
    exit 1
fi

scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
git status --porcelain=v1 --untracked-files=all > "$scratch/status.before"
git diff --binary HEAD > "$scratch/tracked.before"
git diff --check HEAD
python -m compileall -q vbp scripts
if [[ -n "${BIBLR_CI_BASE_SHA:-}" && ! "${BIBLR_CI_BASE_SHA}" =~ ^0+$ ]]; then
    git diff --check "${BIBLR_CI_BASE_SHA}...HEAD"
fi

python -m pytest -o addopts='' -q -rs --basetemp "$scratch/pytest"

# Each demo has an independent ROOT and workspace-demo.
for number in 1 2; do
    demo="$scratch/demo-$number"
    mkdir -p "$demo/config"
    cp -a vbp scripts prompts data "$demo/"
    cp config/*.example.toml "$demo/config/"
    (
        cd "$demo"
        python scripts/vbp.py doctor > "$scratch/doctor-$number.json"
        python - "$scratch/doctor-$number.json" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as fh:
    checks = json.load(fh)
required = {"python>=3.11", "ffmpeg", "ffprobe", "renderer selecionado"}
actual = {row["item"]: row["status"] for row in checks}
failed = {name: actual.get(name) for name in required if actual.get(name) != "PASS"}
if failed:
    raise SystemExit(f"doctor baseline failed: {failed}")
print("Doctor baseline PASS: Python, FFmpeg, FFprobe e renderer.")
PY
        python scripts/vbp.py demo
        python - <<'PY'
import json
import subprocess
from pathlib import Path

workspace = Path("workspace-demo")
episode = workspace / "episodios" / "DEMO01"
runs = [json.loads(path.read_text(encoding="utf-8"))
        for path in (workspace / "runs").glob("*/run_summary.json")]
assert sorted(run["status"] for run in runs) == ["BLOCKED", "PASS"], runs
blocked, completed = sorted(runs, key=lambda run: run["status"])
assert blocked["mode"] == completed["mode"] == "DRY_RUN"
assert [stage["stage"] for stage in blocked["stages"]] == ["ROTEIRO", "STORYBOARD", "APROVACAO"]
assert blocked["stages"][-1]["status"] == "BLOCKED"
final = {stage["stage"]: stage["status"] for stage in completed["stages"]}
assert all(final.get(stage) == "PASS" for stage in
           ("APROVACAO", "IMAGENS", "NARRACAO", "RENDER", "PUBLICACAO"))
events = [
    json.loads(line)
    for path in (workspace / "runs").glob("*/events.jsonl")
    for line in path.read_text(encoding="utf-8").splitlines()
]
assert {event["data"]["provider"] for event in events if event["event"] == "llm_call"} == {"fake"}
assert [event["data"]["provedor"] for event in events if event["event"] == "images_done"] == ["placeholder"]
assert [event["data"]["provedor"] for event in events if event["event"] == "narration_done"] == ["silencio"]
plan = json.loads((episode / "publish_plan.json").read_text(encoding="utf-8"))
assert plan["modo"] == "DRY_RUN" and plan["metadata"]["status"]["privacyStatus"] == "private"
probe = subprocess.check_output([
    "ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration",
    "-of", "json", str(episode / "video.mp4"),
], text=True)
media = json.loads(probe)
assert {stream["codec_type"] for stream in media["streams"]} == {"video", "audio", "subtitle"}
assert float(media["format"]["duration"]) > 0
print("Demo verificada: gate humano, placeholder, silêncio, MP4 e publicação DRY_RUN.")
PY
    )
done

git diff --binary HEAD > "$scratch/tracked.after"
git status --porcelain=v1 --untracked-files=all > "$scratch/status.after"
cmp "$scratch/tracked.before" "$scratch/tracked.after"
cmp "$scratch/status.before" "$scratch/status.after"
git diff --check HEAD
