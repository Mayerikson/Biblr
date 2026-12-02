"""Create a bounded, secret-free evidence archive for one episode."""
from __future__ import annotations

import hashlib
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_ROOT_FILES = {
    "roteiro.json", "roteiro.md", "storyboard.json", "compliance.json", "assets_registry.json",
    "video.mp4", "thumbnail.png", "legendas.srt", "publish_plan.json",
    "imagens/prompts.json", "imagens/manifest.json",
    "audio/textos.json", "audio/manifest.json",
}
DENIED_PARTS = {".env", "client_secret.json", "youtube_token.json", "credentials.json", "estado.sqlite3"}


def _safe(path: Path) -> bool:
    low = path.as_posix().lower()
    return not any(part in low for part in DENIED_PARTS) and not path.name.lower().endswith((".db", ".sqlite", ".sqlite3"))


def create_bundle(ep_dir: Path, runs_dir: Path, max_bytes: int = 2_000_000_000) -> Path:
    if max_bytes < 1:
        raise ValueError("max_bytes deve ser positivo")
    if not ep_dir.is_dir():
        raise FileNotFoundError(f"episódio não encontrado: {ep_dir}")
    files: list[tuple[Path, str]] = []
    for rel in sorted(ALLOWED_ROOT_FILES):
        src = ep_dir / rel
        if src.is_file() and _safe(src):
            files.append((src, rel))
    for pattern in ("*.explain.json", "diagnostico_*.json"):
        for src in sorted(ep_dir.glob(pattern)):
            if src.is_file() and _safe(src):
                files.append((src, src.name))
    for folder in ("imagens", "audio", "assets"):
        base = ep_dir / folder
        if base.is_dir():
            for src in sorted(base.rglob("*")):
                if src.is_file() and _safe(src):
                    rel = src.relative_to(ep_dir).as_posix()
                    if not any(existing[1] == rel for existing in files):
                        files.append((src, rel))

    # Include only run events that explicitly reference this episode.
    event_payloads = []
    if runs_dir.is_dir():
        for event_file in sorted(runs_dir.glob("*/events.jsonl")):
            selected = []
            for line in event_file.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("episode") == ep_dir.name:
                    selected.append(line)
            if selected:
                event_payloads.append((event_file.parent.name, "\n".join(selected) + "\n"))
                summary = event_file.parent / "run_summary.json"
                if summary.is_file():
                    files.append((summary, f"runs/{event_file.parent.name}/run_summary.json"))

    total = sum(src.stat().st_size for src, _ in files) + sum(len(data.encode()) for _, data in event_payloads)
    if total > max_bytes:
        raise ValueError(f"evidence bundle excede limite: {total} bytes > {max_bytes}")
    evidence_dir = ep_dir / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    target = evidence_dir / "evidence_bundle.zip"
    manifest_items = []
    with tempfile.TemporaryDirectory(prefix="biblr-evidence-", dir=ep_dir) as temp:
        stage = Path(temp)
        for src, rel in files:
            dest = stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(src.read_bytes())
            manifest_items.append({
                "path": rel, "size_bytes": src.stat().st_size,
                "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
            })
        for run_id, data in event_payloads:
            rel = f"runs/{run_id}/events.jsonl"
            dest = stage / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(data, encoding="utf-8")
            raw = data.encode("utf-8")
            manifest_items.append({"path": rel, "size_bytes": len(raw),
                                   "sha256": hashlib.sha256(raw).hexdigest()})
        manifest = {
            "schema_version": "biblr.evidence-bundle.v1",
            "episode_id": ep_dir.name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": sorted(manifest_items, key=lambda item: item["path"]),
            "excluded": ["secrets", ".env", "tokens", "SQLite databases", "credentials"],
            "notice": "Evidências de processo; não garantem reversão de decisão da plataforma.",
        }
        (stage / "evidence_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for src in sorted(stage.rglob("*")):
                if src.is_file():
                    archive.write(src, src.relative_to(stage).as_posix())
    return target
