"""Create a bounded, secret-free evidence archive for one episode."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


ALLOWED_ROOT_FILES = {
    "roteiro.json",
    "roteiro.md",
    "storyboard.json",
    "compliance.json",
    "assets_registry.json",
    "video.mp4",
    "thumbnail.png",
    "legendas.srt",
    "relatorio.json",
    "relatorio.md",
    "titulos.json",
    "publish_plan.json",
    "imagens/prompts.json",
    "imagens/manifest.json",
    "audio/textos.json",
    "audio/manifest.json",
}

DENIED_PARTS = {
    ".env",
    "client_secret.json",
    "youtube_token.json",
    "credentials.json",
    "estado.sqlite3",
}

CHUNK_SIZE = 1024 * 1024
REPARSE_POINT_FLAG = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _safe(path: Path) -> bool:
    """Return False for known secrets and SQLite database files."""
    parts = [part.lower() for part in path.parts]
    name = path.name.lower()

    if any(part in DENIED_PARTS for part in parts):
        return False

    return not name.endswith((".db", ".sqlite", ".sqlite3"))


def _reject_symlink(path: Path) -> None:
    """Reject symbolic links and Windows reparse points (including junctions)."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return

    attributes = getattr(info, "st_file_attributes", 0)
    if stat.S_ISLNK(info.st_mode) or attributes & REPARSE_POINT_FLAG:
        raise ValueError(f"link simbólico ou junction não permitido: {path}")


def _reject_unsafe_ancestors(path: Path) -> None:
    """Reject symbolic links and junctions in every existing path component."""
    path = Path(path)

    if not path.is_absolute():
        path = Path.cwd() / path

    current = Path(path.anchor)
    for part in path.parts[1:]:
        if part in ("", "."):
            continue

        current = current / part
        _reject_symlink(current)


def _validate_root(path: Path, label: str) -> Path:
    """Validate and canonicalize a directory root."""
    path = Path(path)
    _reject_unsafe_ancestors(path)

    if not path.is_dir():
        raise FileNotFoundError(f"{label} não encontrado: {path}")

    return path.resolve(strict=True)


def _validate_file(path: Path, root: Path) -> bool:
    """Accept only regular files contained in root, without links or junctions."""
    path = Path(path)
    root = Path(root)

    try:
        relative = path.relative_to(root)
    except ValueError:
        return False

    current = root

    try:
        for part in relative.parts:
            current = current / part
            info = current.lstat()
            attributes = getattr(info, "st_file_attributes", 0)

            if stat.S_ISLNK(info.st_mode) or attributes & REPARSE_POINT_FLAG:
                return False

        resolved = path.resolve(strict=True)
        resolved.relative_to(root)

        final_info = path.lstat()
        final_attributes = getattr(final_info, "st_file_attributes", 0)

        return (
            stat.S_ISREG(final_info.st_mode)
            and not (final_attributes & REPARSE_POINT_FLAG)
        )
    except (OSError, ValueError):
        return False


def _collect_tree(base: Path, root: Path):
    """Walk without following symbolic links or Windows reparse points."""
    for current, dirs, files in os.walk(base, followlinks=False):
        current_path = Path(current)

        safe_dirs = []
        for name in dirs:
            candidate = current_path / name
            try:
                info = candidate.lstat()
            except OSError:
                continue

            attributes = getattr(info, "st_file_attributes", 0)
            if (
                not stat.S_ISLNK(info.st_mode)
                and not (attributes & REPARSE_POINT_FLAG)
                and stat.S_ISDIR(info.st_mode)
            ):
                safe_dirs.append(name)

        dirs[:] = safe_dirs

        for name in sorted(files):
            src = current_path / name
            if _safe(src) and _validate_file(src, root):
                yield src


def _copy_and_hash(src: Path, dest: Path, remaining: int) -> tuple[int, str]:
    """Copy once, calculating size and SHA-256 while enforcing the limit."""
    digest = hashlib.sha256()
    size = 0

    dest.parent.mkdir(parents=True, exist_ok=True)

    with src.open("rb") as reader, dest.open("wb") as writer:
        while True:
            chunk = reader.read(CHUNK_SIZE)
            if not chunk:
                break

            size += len(chunk)
            if size > remaining:
                raise ValueError("evidence bundle excede limite")

            digest.update(chunk)
            writer.write(chunk)

    return size, digest.hexdigest()


def create_bundle(
    ep_dir: Path,
    runs_dir: Path,
    max_bytes: int = 2_000_000_000,
) -> Path:
    """Create a bounded ZIP containing only safe evidence for one episode."""
    if (
        not isinstance(max_bytes, int)
        or isinstance(max_bytes, bool)
        or max_bytes < 1
    ):
        raise ValueError("max_bytes deve ser positivo")

    ep_dir = _validate_root(Path(ep_dir), "episódio")
    files: list[tuple[Path, str]] = []

    def add_file(src: Path, rel: str, root: Path) -> None:
        if not _safe(Path(rel)):
            return

        if not _validate_file(src, root):
            return

        if not any(existing[1] == rel for existing in files):
            files.append((src, rel))

    # Explicitly allowed episode files.
    for rel in sorted(ALLOWED_ROOT_FILES):
        src = ep_dir / rel
        add_file(src, rel, ep_dir)

    # Explainability and diagnostic reports.
    for pattern in ("*.explain.json", "diagnostico_*.json"):
        for src in sorted(ep_dir.glob(pattern)):
            add_file(src, src.name, ep_dir)

    # Media directories.
    for folder in ("imagens", "audio", "assets"):
        base = ep_dir / folder

        if base.is_dir():
            for src in _collect_tree(base, ep_dir):
                rel = src.relative_to(ep_dir).as_posix()
                add_file(src, rel, ep_dir)

    # Select only events belonging to this episode.
    event_payloads: list[tuple[str, bytes]] = []
    event_payload_total = 0
    runs_dir = Path(runs_dir)
    runs_root: Path | None = None

    # is_symlink() also catches a dangling symlink whose target does not exist.
    if runs_dir.exists() or runs_dir.is_symlink():
        runs_root = _validate_root(runs_dir, "runs")

        for event_file in sorted(runs_root.glob("*/events.jsonl")):
            if not _validate_file(event_file, runs_root):
                continue

            selected = bytearray()

            # Binary bounded reads prevent an oversized line from being loaded
            # completely into memory before the size check.
            with event_file.open("rb") as stream:
                while True:
                    line = stream.readline(max_bytes + 1)
                    if not line:
                        break

                    if len(line) > max_bytes:
                        raise ValueError("evento excede limite de leitura")

                    try:
                        event = json.loads(line)
                    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
                        continue

                    if (
                        isinstance(event, dict)
                        and event.get("episode") == ep_dir.name
                    ):
                        event_payload_total += len(line)
                        if event_payload_total > max_bytes:
                            raise ValueError(
                                "eventos excedem limite acumulado de leitura"
                            )

                        selected.extend(line)

            if selected:
                run_id = event_file.parent.name
                event_payloads.append((run_id, bytes(selected)))

                summary = event_file.parent / "run_summary.json"
                if (
                    runs_root is not None
                    and _validate_file(summary, runs_root)
                ):
                    add_file(
                        summary,
                        f"runs/{run_id}/run_summary.json",
                        runs_root,
                    )

    # Validate output directory before writing.
    evidence_dir = ep_dir / "evidence"
    _reject_unsafe_ancestors(evidence_dir)

    if evidence_dir.exists():
        evidence_dir = _validate_root(evidence_dir, "diretório evidence")
    else:
        evidence_dir.mkdir()
        evidence_dir = _validate_root(evidence_dir, "diretório evidence")

    if evidence_dir.parent != ep_dir:
        raise ValueError("diretório evidence fora do episódio")

    target = evidence_dir / "evidence_bundle.zip"
    _reject_symlink(target)

    if target.exists() and not target.is_file():
        raise ValueError("destino evidence_bundle.zip não é um arquivo regular")

    manifest_items = []
    total = 0

    with tempfile.TemporaryDirectory(
        prefix="biblr-evidence-",
        dir=ep_dir,
    ) as temp:
        stage = Path(temp)

        for src, rel in files:
            # Revalidate immediately before opening.
            source_root = (
                runs_root
                if rel.startswith("runs/") and runs_root is not None
                else ep_dir
            )
            if not _validate_file(src, source_root):
                continue

            dest = stage / PurePosixPath(rel)
            size, digest = _copy_and_hash(src, dest, max_bytes - total)
            total += size

            manifest_items.append({
                "path": rel,
                "size_bytes": size,
                "sha256": digest,
            })

        for run_id, raw in event_payloads:
            total += len(raw)
            if total > max_bytes:
                raise ValueError("evidence bundle excede limite")

            rel = f"runs/{run_id}/events.jsonl"
            dest = stage / PurePosixPath(rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)

            manifest_items.append({
                "path": rel,
                "size_bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            })

        manifest = {
            "schema_version": "biblr.evidence-bundle.v1",
            "episode_id": ep_dir.name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": sorted(
                manifest_items,
                key=lambda item: item["path"],
            ),
            "excluded": [
                "secrets",
                ".env",
                "tokens",
                "SQLite databases",
                "credentials",
                "symbolic links and Windows reparse points",
            ],
            "notice": (
                "Evidências de processo; não garantem reversão "
                "de decisão da plataforma."
            ),
        }

        manifest_path = stage / "evidence_manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Write to a temporary file and atomically replace the target.
        fd, temporary_name = tempfile.mkstemp(
            prefix="biblr-bundle-",
            suffix=".tmp",
            dir=evidence_dir,
        )
        os.close(fd)
        temporary_path = Path(temporary_name)

        try:
            with zipfile.ZipFile(
                temporary_path,
                "w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=6,
            ) as archive:
                for src in sorted(stage.rglob("*")):
                    if src.is_file():
                        archive.write(
                            src,
                            src.relative_to(stage).as_posix(),
                        )

            _reject_symlink(target)
            if target.exists() and not target.is_file():
                raise ValueError(
                    "destino evidence_bundle.zip não é um arquivo regular"
                )

            os.replace(temporary_path, target)
        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    return target
