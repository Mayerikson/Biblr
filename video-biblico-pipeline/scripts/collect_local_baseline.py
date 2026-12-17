"""Collect a sanitized, reproducible local Biblr baseline without mutating the checkout."""
from __future__ import annotations

import argparse
import json
import os
import platform
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent
RESEARCH_TESTS = (
    "test_claim_review.py",
    "test_documentary_storyboard_sources.py",
    "test_evidence_security.py",
    "test_source_review.py",
)
EXCLUDED_PARTS = {
    ".git", ".venv", ".venv312-clean", ".pytest_cache", "__pycache__",
    ".mypy_cache", ".ruff_cache", "node_modules", "workspace", "workspace-demo",
    "dist", "build", ".tox",
}
SECRET_MARKERS = ("API_KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL", "ACCESS_KEY", "PRIVATE_KEY")


def _sanitize_env(source: dict[str, str] | None = None) -> tuple[dict[str, str], int]:
    clean = dict(os.environ if source is None else source)
    removed = 0
    for key in list(clean):
        upper = key.upper()
        if any(marker in upper for marker in SECRET_MARKERS):
            clean.pop(key, None)
            removed += 1
    clean["PYTHONDONTWRITEBYTECODE"] = "1"
    clean["NO_COLOR"] = "1"
    return clean, removed


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True,
            timeout=10, check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _git_state(repo_root: Path) -> dict[str, Any]:
    raw = _git(repo_root, "status", "--porcelain=v1", "--untracked-files=all")
    if raw is None:
        return {"available": False, "dirty": None, "tracked_changes": None, "untracked_files": None}
    lines = [line for line in raw.splitlines() if line]
    untracked = sum(line.startswith("??") for line in lines)
    return {
        "available": True,
        "dirty": bool(lines),
        "tracked_changes": len(lines) - untracked,
        "untracked_files": untracked,
    }


def _copy_tracked_snapshot(root: Path, destination: Path) -> dict[str, int]:
    """Copy tracked working-tree files for this project, excluding local secrets/state."""
    repo_root = root.parent
    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=repo_root,
        capture_output=True, timeout=20, check=True,
    )
    prefix = root.name + "/"
    copied = skipped = 0
    for raw in listing.stdout.split(b"\0"):
        if not raw:
            continue
        relative = raw.decode("utf-8", errors="strict").replace("\\", "/")
        if not relative.startswith(prefix):
            continue
        project_relative = Path(relative[len(prefix):])
        parts = set(project_relative.parts)
        name = project_relative.name
        if parts & EXCLUDED_PARTS:
            skipped += 1
            continue
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            skipped += 1
            continue
        if project_relative.as_posix() == "config/pipeline.toml":
            skipped += 1
            continue
        source = root / project_relative
        if source.is_symlink() or not source.is_file():
            skipped += 1
            continue
        target = destination / project_relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1
    return {"copied_files": copied, "skipped_files": skipped}


def _render_progress(stage: str, percent: float, detail: str, started: float) -> None:
    """Render a CMD-compatible progress bar and elapsed time."""
    percent = max(0.0, min(100.0, percent))
    width = 28
    filled = int(width * percent / 100)
    bar = "#" * filled + "-" * (width - filled)
    elapsed = int(time.monotonic() - started)
    clock = f"{elapsed // 60:02d}:{elapsed % 60:02d}"
    line = f"[{bar}] {percent:5.1f}% | {stage} | {detail[:58]} | {clock}"
    if sys.stdout.isatty():
        sys.stdout.write("\r" + line.ljust(150))
        sys.stdout.flush()
    else:
        print(line, flush=True)


def _run(
    name: str,
    command: list[str],
    cwd: Path,
    env: dict[str, str],
    timeout: int,
    *,
    progress: Callable[[float, str], None] | None = None,
    progress_range: tuple[float, float] = (0.0, 100.0),
) -> dict[str, Any]:
    started = time.monotonic()
    output_tail = ""
    total_tests: int | None = None
    completed_tests = 0
    timed_out = False
    low, high = progress_range

    def update(detail: str) -> None:
        if progress is None:
            return
        if total_tests:
            fraction = min(1.0, completed_tests / total_tests)
            percent = low + (high - low) * fraction
            detail = f"{completed_tests}/{total_tests} testes | {detail}"
        else:
            percent = min(high, low + 0.5)
        progress(percent, detail)

    try:
        process = subprocess.Popen(
            command, cwd=cwd, env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", bufsize=1,
        )
        lines: queue.Queue[str | None] = queue.Queue()

        def read_output() -> None:
            assert process.stdout is not None
            try:
                for item in process.stdout:
                    lines.put(item)
            finally:
                lines.put(None)

        threading.Thread(target=read_output, daemon=True).start()
        stream_closed = False
        update("iniciando")
        while not stream_closed:
            if time.monotonic() - started > timeout:
                timed_out = True
                process.kill()
                break
            try:
                item = lines.get(timeout=0.5)
            except queue.Empty:
                update("em execução; aguardando saída")
                continue
            if item is None:
                stream_closed = True
                continue
            output_tail += item
            output_tail = output_tail[-12000:]
            collected = re.search(r"collected\s+(\d+)\s+items?", item, re.IGNORECASE)
            if collected:
                total_tests = max(1, int(collected.group(1)))
                update("testes coletados")
            if re.search(r"\b(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b", item):
                completed_tests += 1
                update(item.strip())
        if timed_out:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            status, return_code = "TIMEOUT", None
        else:
            return_code = process.wait()
            status = "PASS" if return_code == 0 else "FAIL"
        if progress is not None:
            progress(high, f"{completed_tests}/{total_tests} testes | {status}")
        return {
            "name": name, "command": command, "status": status,
            "return_code": return_code,
            "duration_seconds": round(time.monotonic() - started, 3),
            "stdout_tail": output_tail,
            "stderr_tail": "",
            "test_counts": _pytest_counts(output_tail),
        }
    except OSError as exc:
        return {
            "name": name, "command": command, "status": "NOT_RUN",
            "return_code": None, "duration_seconds": round(time.monotonic() - started, 3),
            "stdout_tail": output_tail[-12000:],
            "stderr_tail": f"{type(exc).__name__}: {exc}",
        }


def _tool_version(name: str) -> dict[str, Any]:
    executable = shutil.which(name)
    if not executable:
        return {"status": "NOT_RUN", "path": None, "version": None}
    try:
        result = subprocess.run(
            [executable, "-version"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10,
        )
        first = (result.stdout or result.stderr).splitlines()
        return {
            "status": "PASS" if result.returncode == 0 else "FAIL",
            "path": executable,
            "version": first[0][:300] if first else "version output unavailable",
        }
    except (OSError, subprocess.SubprocessError) as exc:
        return {"status": "FAIL", "path": executable, "version": f"{type(exc).__name__}: {exc}"}


def _pytest_counts(output: str) -> dict[str, int]:
    counts = {}
    for key in ("passed", "failed", "error", "errors", "skipped", "xfailed", "xpassed"):
        match = re.search(rf"(\d+)\s+{key}\b", output)
        if match:
            counts[key] = int(match.group(1))
    warning_match = re.search(r"(\d+)\s+warnings?\b", output)
    if warning_match:
        counts["warnings"] = int(warning_match.group(1))
    return counts


def _doctor_acceptance(stdout: str) -> dict[str, Any]:
    required = ("python>=3.11", "ffmpeg", "ffprobe", "renderer selecionado")
    try:
        rows = json.loads(stdout)
    except json.JSONDecodeError:
        return {"status": "FAIL", "required": {key: "INVALID_JSON" for key in required}}
    actual = {row.get("item"): row.get("status") for row in rows if isinstance(row, dict)}
    missing = {key: actual.get(key, "MISSING") for key in required if actual.get(key) != "PASS"}
    return {
        "status": "PASS" if not missing else "FAIL",
        "required": {key: actual.get(key, "MISSING") for key in required},
        "non_required_checks": [
            row for row in rows if isinstance(row, dict) and row.get("item") not in required
        ],
    }


def _validate_demo(root: Path, env: dict[str, str], timeout: int) -> dict[str, Any]:
    workspace = root / "workspace-demo"
    runs_dir = workspace / "runs"
    try:
        summaries = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in runs_dir.glob("*/run_summary.json")
        ]
        if sorted(row["status"] for row in summaries) != ["BLOCKED", "PASS"]:
            raise ValueError("demo deve produzir exatamente um run BLOCKED e um PASS")
        blocked = next(row for row in summaries if row["status"] == "BLOCKED")
        completed = next(row for row in summaries if row["status"] == "PASS")
        if blocked.get("mode") != "DRY_RUN" or completed.get("mode") != "DRY_RUN":
            raise ValueError("demo deve permanecer em DRY_RUN")
        if [row["stage"] for row in blocked["stages"]] != ["ROTEIRO", "STORYBOARD", "APROVACAO"]:
            raise ValueError("gate de aprovação do demo divergiu")
        if blocked["stages"][-1]["status"] != "BLOCKED":
            raise ValueError("run bloqueado não parou na aprovação")
        final = {row["stage"]: row["status"] for row in completed["stages"]}
        required = ("APROVACAO", "IMAGENS", "NARRACAO", "RENDER", "PUBLICACAO")
        if not all(final.get(stage) == "PASS" for stage in required):
            raise ValueError("demo PASS não concluiu todas as etapas sintéticas")
        events = [
            json.loads(line)
            for path in runs_dir.glob("*/events.jsonl")
            for line in path.read_text(encoding="utf-8").splitlines()
        ]
        providers = {
            row.get("data", {}).get("provider")
            for row in events if row.get("event") == "llm_call"
        }
        if providers != {"fake"}:
            raise ValueError(f"LLM do demo não é exclusivamente fake: {providers}")
        image_providers = [
            row.get("data", {}).get("provedor")
            for row in events if row.get("event") == "images_done"
        ]
        if image_providers != ["placeholder"]:
            raise ValueError("demo de imagens não usou somente placeholder")
        narration_providers = [
            row.get("data", {}).get("provedor")
            for row in events if row.get("event") == "narration_done"
        ]
        if narration_providers != ["silencio"]:
            raise ValueError("demo de narração não usou somente silêncio")
        episode = workspace / "episodios" / "DEMO01"
        plan = json.loads((episode / "publish_plan.json").read_text(encoding="utf-8"))
        if plan.get("modo") != "DRY_RUN" or plan.get("metadata", {}).get("status", {}).get("privacyStatus") != "private":
            raise ValueError("plano de publicação do demo não está privado/DRY_RUN")
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type:format=duration", "-of", "json",
                str(episode / "video.mp4"),
            ],
            cwd=root, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, check=True,
        )
        media = json.loads(probe.stdout)
        if {row["codec_type"] for row in media["streams"]} != {"video", "audio", "subtitle"}:
            raise ValueError("MP4 do demo não contém video, audio e subtitle")
        if float(media["format"]["duration"]) <= 0:
            raise ValueError("duração do MP4 do demo inválida")
        return {
            "status": "PASS",
            "runs": len(summaries),
            "llm_provider": "fake",
            "image_provider": "placeholder",
            "narration_provider": "silencio",
            "publication_mode": "DRY_RUN_PRIVATE",
            "media_streams": sorted(row["codec_type"] for row in media["streams"]),
            "duration_seconds": float(media["format"]["duration"]),
        }
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        return {"status": "FAIL", "reason": f"{type(exc).__name__}: {str(exc)[:500]}"}


def _safe_output(root: Path, value: str | None) -> Path:
    if value is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        value = f"workspace/baseline/local-baseline-{stamp}.json"
    requested = Path(value)
    if requested.is_absolute():
        raise ValueError("output deve ser relativo à raiz do pipeline")
    resolved = (root / requested).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError("output não pode sair da raiz do pipeline")
    return resolved


def collect(root: Path = ROOT, *, timeout: int = 1800, output: str | None = None) -> dict[str, Any]:
    root = root.resolve()
    overall_started = time.monotonic()
    report["report_path"] = str(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    checkpoint("concluído", 100, overall, f"baseline {overall}")
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--output", help="caminho relativo à raiz do pipeline")
    args = parser.parse_args(argv)
    if not 30 <= args.timeout <= 7200:
        parser.error("--timeout deve estar entre 30 e 7200 segundos")
    try:
        report = collect(timeout=args.timeout, output=args.output)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(json.dumps({"status": "FAIL", "error": f"{type(exc).__name__}: {str(exc)[:500]}"}))
        return 1
    summary = {
        "status": report["overall_status"],
        "report": report["report_path"],
        "commit": report["repository"]["commit"],
        "python": report["environment"]["python"],
        "ffmpeg": report["environment"]["ffmpeg"]["status"],
        "ffprobe": report["environment"]["ffprobe"]["status"],
        "tests": {
            "full": report["commands"][1].get("test_counts", {}),
            "research": report["research_audit"]["test_counts"],
        },
        "doctor": report["assertions"]["doctor"]["status"],
        "demo": report["assertions"]["demo"]["status"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
