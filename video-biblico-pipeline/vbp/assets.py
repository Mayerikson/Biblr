"""Controle dos arquivos de mídia por cena: validade (cache) e registro de licença.

Validade: o nome `cena_NNN` não diz de qual texto o arquivo veio. O manifesto guarda, por cena, o hash da
entrada e o hash do arquivo. Mudou a entrada e o arquivo continua o mesmo → está velho: vai para `_antigos/`
(nunca é apagado). Arquivo trocado por uma pessoa → é aceito como a nova versão.

Licença: todo arquivo que NÃO foi gerado pelo pipeline precisa de uma linha em `licencas.csv`.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from .state import sha256_file

LICENSE_FILE = "licencas.csv"
LICENSE_FIELDS = ("arquivo", "autor", "licenca", "origem")
FORBIDDEN = re.compile(r"(?<![a-z])(nc|nd)(?![a-z])|n[ãa]o[ -]comercial|sem deriva", re.I)
MAX_CLOUDFLARE_JOURNAL_BYTES = 64 * 1024 * 1024


def _valid_aware_timestamp(value: str) -> bool:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (TypeError, ValueError):
        return False


class Manifest:
    def __init__(self, folder: Path):
        self.folder = folder
        self.path = folder / "manifesto.json"
        self._recover_cloudflare_publication()
        self.data: dict = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    @property
    def _cloudflare_journal_path(self) -> Path:
        return self.folder / ".manifesto.json.cloudflare-txn"

    def _recover_cloudflare_publication(self) -> None:
        """Restore the previous complete artifact set after an interrupted publish."""
        journal_path = self._cloudflare_journal_path
        if not journal_path.exists():
            return
        try:
            with journal_path.open("rb") as stream:
                journal_bytes = stream.read(MAX_CLOUDFLARE_JOURNAL_BYTES + 1)
            if len(journal_bytes) > MAX_CLOUDFLARE_JOURNAL_BYTES:
                raise RuntimeError("Cloudflare publication journal exceeds the recovery size limit")
            journal = json.loads(journal_bytes.decode("utf-8"))
        except RuntimeError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Cloudflare publication journal is unreadable; manual recovery required") from exc
        if not isinstance(journal, dict) or journal.get("version") != 1:
            raise RuntimeError("Cloudflare publication journal is invalid; manual recovery required")
        image_name = journal.get("image_name")
        sidecar_name = journal.get("sidecar_name")
        reserved = {"manifesto.json", journal_path.name}
        if (
            not isinstance(image_name, str)
            or not image_name or image_name in {".", ".."} | reserved
            or Path(image_name).name != image_name
            or "/" in image_name or "\\" in image_name or chr(0) in image_name
            or Path(image_name).suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}
            or not isinstance(sidecar_name, str)
            or sidecar_name != f"{image_name}.json"
            or Path(sidecar_name).name != sidecar_name
            or "/" in sidecar_name or "\\" in sidecar_name or chr(0) in sidecar_name
        ):
            raise RuntimeError("Cloudflare publication journal contains unsafe destination names")
        expected = {"manifesto.json", image_name, sidecar_name}
        entries = journal.get("files")
        if not isinstance(entries, list) or len(entries) != 3:
            raise RuntimeError("Cloudflare publication journal has an invalid file set")

        # Validate the entire recovery plan before changing any destination.
        payloads = {}
        for item in entries:
            if not isinstance(item, dict) or item.get("name") not in expected:
                raise RuntimeError("Cloudflare publication journal contains an unexpected path")
            name = item["name"]
            if name in payloads:
                raise RuntimeError("Cloudflare publication journal contains duplicate paths")
            encoded = item.get("previous_b64")
            if encoded is None:
                payloads[name] = None
            elif isinstance(encoded, str):
                try:
                    payloads[name] = base64.b64decode(encoded, validate=True)
                except (ValueError, TypeError) as exc:
                    raise RuntimeError("Cloudflare publication journal payload is corrupt") from exc
            else:
                raise RuntimeError("Cloudflare publication journal payload is invalid")
        if set(payloads) != expected:
            raise RuntimeError("Cloudflare publication journal is incomplete")

        for name, payload in payloads.items():
            destination = self.folder / name
            if payload is None:
                destination.unlink(missing_ok=True)
                continue
            fd, temp_name = tempfile.mkstemp(
                prefix=f".{destination.name}.recover.", suffix=".tmp",
                dir=str(destination.parent),
            )
            temp_path = Path(temp_name)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp_path, destination)
            finally:
                temp_path.unlink(missing_ok=True)
        journal_path.unlink()

    def cloudflare_provenance_valid(self, stem: str, found: Path, *, usage_scope: str = "commercial") -> bool:
        """Validate the image/sidecar pair before reusing a Cloudflare artifact."""
        entry = self.data.get(stem, {})
        if not isinstance(entry, dict) or entry.get("proveniencia") != "cloudflare_workers_ai":
            return False
        try:
            digest = sha256_file(found)
            sidecar_bytes = found.with_suffix(found.suffix + ".json").read_bytes()
            provenance = json.loads(sidecar_bytes.decode("utf-8"))
            if not isinstance(provenance, dict):
                return False
            sidecar_digest = hashlib.sha256(sidecar_bytes).hexdigest()
            return (
                entry.get("arquivo") == found.name
                and entry.get("arquivo_hash") == digest
                and entry.get("proveniencia_sha256") == sidecar_digest
                and provenance.get("provider") == "cloudflare_workers_ai"
                and provenance.get("usage_scope", "commercial") == usage_scope
                and provenance.get("image_sha256") == digest
                and isinstance(provenance.get("model"), str)
                and bool(provenance["model"].strip())
                and isinstance(provenance.get("reservation_id"), str)
                and bool(provenance["reservation_id"].strip())
                and provenance.get("reservation_status") in {"SETTLED", "SETTLED_ESTIMATED"}
                and isinstance(provenance.get("width"), int)
                and not isinstance(provenance.get("width"), bool)
                and provenance["width"] > 0
                and isinstance(provenance.get("height"), int)
                and not isinstance(provenance.get("height"), bool)
                and provenance["height"] > 0
                and isinstance(provenance.get("seed"), int)
                and not isinstance(provenance.get("seed"), bool)
                and isinstance(provenance.get("prompt_sha256"), str)
                and bool(re.fullmatch(r"[0-9a-f]{64}", provenance["prompt_sha256"]))
                and isinstance(provenance.get("generated_at"), str)
                and _valid_aware_timestamp(provenance["generated_at"])
            )
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return False

    def reusable(self, stem: str, found: Path, input_hash: str, *, usage_scope: str = "commercial") -> bool:
        """True se o arquivo existente serve para a entrada atual; se estiver velho, arquiva e devolve False."""
        entry = self.data.get(stem)
        file_hash = sha256_file(found)
        if entry and entry.get("proveniencia") == "cloudflare_workers_ai":
            if not self.cloudflare_provenance_valid(stem, found, usage_scope=usage_scope):
                return False
        if entry and entry["arquivo_hash"] == file_hash:
            if entry["entrada"] == input_hash:
                return True
            self._archive(found)
            if entry.get("proveniencia") == "cloudflare_workers_ai":
                found.with_suffix(found.suffix + ".json").unlink(missing_ok=True)
            del self.data[stem]
            self.save()
            return False
        if entry and entry.get("proveniencia") == "cloudflare_workers_ai":
            # A crash between per-file replacements must never reclassify a
            # generated Cloudflare image as a user-supplied external asset.
            return False
        # arquivo novo ou trocado por uma pessoa (também cobre workspaces criados antes do manifesto)
        self.record(stem, found, input_hash, generated=False)
        return True

    def record(self, stem: str, path: Path, input_hash: str, generated: bool) -> None:
        self.data[stem] = {"arquivo": path.name, "entrada": input_hash, "arquivo_hash": sha256_file(path),
                           "gerado": generated}
        self.save()


    def publish_cloudflare(
        self, stem: str, path: Path, input_hash: str, image_bytes: bytes,
        sidecar: dict,
    ) -> None:
        """Publish the three-file set with a durable rollback journal.

        The journal is persisted before the first replacement. If the process
        or host stops mid-publication, the next Manifest initialization restores
        the previous complete set before loading the manifest.
        """
        if not isinstance(image_bytes, bytes) or not image_bytes:
            raise ValueError("Cloudflare image bytes must be non-empty")
        if path.parent.resolve() != self.folder.resolve():
            raise ValueError("Cloudflare image destination must be inside the manifest folder")
        if path.name in {"manifesto.json", self._cloudflare_journal_path.name}:
            raise ValueError("Cloudflare image destination uses a reserved filename")
        if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise ValueError("Cloudflare image destination has an unsupported extension")
        sidecar_path = path.with_suffix(path.suffix + ".json")
        if not isinstance(sidecar, dict):
            raise TypeError("Cloudflare provenance must be a mapping")
        sidecar_data = dict(sidecar)
        sidecar_data["image_sha256"] = hashlib.sha256(image_bytes).hexdigest()
        image_hash = sidecar_data["image_sha256"]
        old_data = dict(self.data)
        old_image = path.read_bytes() if path.exists() else None
        old_sidecar = sidecar_path.read_bytes() if sidecar_path.exists() else None
        old_manifest = self.path.read_bytes() if self.path.exists() else None
        staged = []
        destinations = (path, sidecar_path, self.path)
        journal_path = self._cloudflare_journal_path
        if journal_path.exists():
            raise RuntimeError("Unrecovered Cloudflare publication journal; reopen Manifest to recover")

        def stage(destination: Path, payload: bytes) -> Path:
            fd, name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp",
                                        dir=str(destination.parent))
            temp_path = Path(name)
            staged.append(temp_path)
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            return temp_path

        def restore(destination: Path, previous: bytes | None) -> None:
            if previous is None:
                destination.unlink(missing_ok=True)
                return
            fd, name = tempfile.mkstemp(prefix=f".{destination.name}.rollback.",
                                        suffix=".tmp", dir=str(destination.parent))
            temp_path = Path(name)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(previous)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temp_path, destination)
            finally:
                temp_path.unlink(missing_ok=True)

        try:
            journal_data = {
                "version": 1,
                "image_name": path.name,
                "sidecar_name": sidecar_path.name,
                "files": [
                    {"name": destination.name,
                     "previous_b64": base64.b64encode(previous).decode("ascii") if previous is not None else None}
                    for destination, previous in zip(destinations, (old_image, old_sidecar, old_manifest))
                ],
            }
            journal_tmp = stage(
                journal_path,
                json.dumps(journal_data, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            )
            os.replace(journal_tmp, journal_path)
            image_tmp = stage(path, image_bytes)
            sidecar_bytes = json.dumps(
                sidecar_data, ensure_ascii=False, indent=2
            ).encode("utf-8")
            sidecar_tmp = stage(sidecar_path, sidecar_bytes)
            next_data = dict(self.data)
            next_data[stem] = {
                "arquivo": path.name,
                "entrada": input_hash,
                "arquivo_hash": image_hash,
                "proveniencia_sha256": hashlib.sha256(sidecar_bytes).hexdigest(),
                "gerado": True,
                "proveniencia": "cloudflare_workers_ai",
            }
            manifest_tmp = stage(
                self.path,
                json.dumps(next_data, ensure_ascii=False, indent=2).encode("utf-8"),
            )
            os.replace(image_tmp, path)
            os.replace(sidecar_tmp, sidecar_path)
            os.replace(manifest_tmp, self.path)
            self.data = next_data
            journal_path.unlink()
        except Exception:
            self.data = old_data
            try:
                self._recover_cloudflare_publication()
            except Exception as recovery_error:
                raise RuntimeError(
                    "Cloudflare publication failed and journal recovery also failed; "
                    "preserve the journal and do not reuse these assets"
                ) from recovery_error
            raise
        finally:
            for temp_path in staged:
                temp_path.unlink(missing_ok=True)

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _archive(self, path: Path) -> None:
        old = self.folder / "_antigos"
        old.mkdir(exist_ok=True)
        target, n = old / path.name, 1
        while target.exists():
            target, n = old / f"{path.stem}.{n}{path.suffix}", n + 1
        shutil.move(str(path), str(target))


def external_files(ep_dir: Path) -> list[str]:
    """Caminhos relativos (ex.: imagens/cena_001.png) dos arquivos fornecidos por uma pessoa."""
    out = []
    for sub in ("imagens", "audio"):
        data = Manifest(ep_dir / sub).data if (ep_dir / sub).is_dir() else {}
        out += [f"{sub}/{e['arquivo']}" for e in data.values() if not e["gerado"]]
    return sorted(out)


def read_licenses(ep_dir: Path) -> list[dict]:
    path = ep_dir / LICENSE_FILE
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return [{k: (row.get(k) or "").strip() for k in LICENSE_FIELDS} for row in csv.DictReader(fh)]


def check_licenses(ep_dir: Path) -> tuple[list[str], list[str]]:
    """(problemas, créditos). `arquivo` aceita nome exato ou curinga, ex.: audio/*."""
    rows = read_licenses(ep_dir)
    problems, credits = [], []
    for name in external_files(ep_dir):
        row = next((r for r in rows if r["arquivo"] == name), None) or next(
            (r for r in rows if r["arquivo"].endswith("/*") and name.startswith(r["arquivo"][:-1])), None)
        if not row or not row["autor"] or not row["licenca"]:
            problems.append(f"{name}: sem autor/licença em {LICENSE_FILE}")
            continue
        if FORBIDDEN.search(row["licenca"]):
            problems.append(f"{name}: licença '{row['licenca']}' proíbe uso comercial ou obra derivada")
            continue
        credit = f"{row['autor']} ({row['licenca']})" + (f" {row['origem']}" if row["origem"] else "")
        if credit not in credits:
            credits.append(credit)
    return problems, credits

