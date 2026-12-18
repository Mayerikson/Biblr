"""Produce an isolated, owner-authorized DSS001 FLUX preview using the Biblr pipeline."""
from __future__ import annotations

import argparse
import json
import runpy
import secrets
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from vbp import approval, media
from vbp.assets import Manifest
from vbp.config import ROOT, load_config
from vbp.local_files import lock_episode
from vbp.multimodal import AuthorizationLedger
from vbp.multimodal.cloudflare_images import (
    CloudflareImageAdapter, INTERNAL_PREVIEW_MODEL as MODEL,
    INTERNAL_PREVIEW_OPERATION as OPERATION, INTERNAL_PREVIEW_PROFILE as PROFILE,
)
from vbp.multimodal.cloudflare_transport import CloudflareWorkersAITransport
from vbp.multimodal.contracts import PriceQuote, ProviderCapability
from vbp.multimodal.registry import ProviderRegistry
from vbp.multimodal.reviewer_proof import TRUST_SCHEMA
from vbp.multimodal.reviewer_signing import create_keypair, sign_decision
from vbp.obs import StageResult
from vbp.pipeline import Pipeline
from vbp.state import State, sha256_file, sha256_text

EPISODE = "DSS001"
SCENES = [1, 2, 3, 4]
FREE_SOURCE = ("Owner confirmed Workers Free account; free allocation only, no paid route. "
               "https://developers.cloudflare.com/workers-ai/platform/pricing/")


def json_write(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def copy_regular(source, target, digest=None):
    if source.is_symlink() or not source.is_file() or target.is_symlink():
        raise ValueError(f"invalid source or destination: {source.name}")
    if digest is not None and sha256_file(source) != digest:
        raise ValueError(f"manifest hash mismatch: {source.name}")
    if not target.exists() or sha256_file(source) != sha256_file(target):
        shutil.copyfile(source, target)
    if digest is not None and sha256_file(target) != digest:
        raise ValueError(f"copied artifact hash mismatch: {source.name}")


def prepare(cfg, owner):
    source = cfg.workspace / "episodios" / EPISODE
    state = State(cfg.workspace / "estado.sqlite3")
    ok, reason = approval.is_approved(state, EPISODE, source)
    if not ok or state.latest_approval(EPISODE).get("approver") != owner:
        raise ValueError("current editorial approval by the named owner is required")
    digest = approval.content_hash(source)
    parent = cfg.workspace / "internal-previews"
    preview = parent / EPISODE
    for folder in (parent, preview, preview / "audio", preview / "imagens", preview / "samples"):
        if folder.is_symlink():
            raise ValueError("symbolic preview directories are not allowed")
        folder.mkdir(exist_ok=True)
    checkpoint = preview / "preview-scope.json"
    scope = {"content_sha256": digest, "owner": owner, "scope": "internal_preview"}
    if checkpoint.exists() and json.loads(checkpoint.read_text(encoding="utf-8")) != scope:
        raise ValueError("preview is pinned to different approved editorial content")
    json_write(checkpoint, scope)
    for name in ("roteiro.json", "storyboard.json", "roteiro.md"):
        if name != "roteiro.md" or (source / name).exists():
            copy_regular(source / name, preview / name)
    if approval.content_hash(preview) != digest:
        raise ValueError("editorial snapshot changed while copying")
    board = json.loads((preview / "storyboard.json").read_text(encoding="utf-8"))
    if len(board["cenas"]) != 27 or [s["id"] for s in board["cenas"][:4]] != SCENES:
        raise ValueError("official 27-scene DSS001 storyboard is required")
    original = Manifest(source / "audio")
    entries = {}
    for scene_id in SCENES:
        stem = media.scene_name(scene_id)
        entry = original.data.get(stem, {})
        if (entry.get("arquivo") != stem + ".wav" or entry.get("gerado") is not True
                or not isinstance(entry.get("entrada"), str) or not isinstance(entry.get("arquivo_hash"), str)):
            raise ValueError(f"existing generated Charon WAV missing: {stem}")
        wav = original.folder / entry["arquivo"]
        copy_regular(wav, preview / "audio" / wav.name, entry["arquivo_hash"])
        sidecar = wav.with_suffix(".wav.json")
        if sidecar.exists():
            copy_regular(sidecar, preview / "audio" / sidecar.name)
        entries[stem] = entry
    json_write(preview / "audio" / "manifesto.json", entries)
    (preview / "USO_INTERNO.txt").write_text(
        "DSS001: amostra interna, sem publicacao ou uso comercial. Issue #160 pendente.\n",
        encoding="utf-8")
    selected = {**board, "cenas": board["cenas"][:4]}
    # Existing Biblr implementation verifies exact current text and audio cache.
    # False prevents synthesis, even when an asset is missing or stale.
    result = media.make_narration(selected, preview, cfg, allow_paid=False)
    if result["geradas"] != 0 or result["reaproveitadas"] != 4:
        raise ValueError("four existing approved Charon WAVs are required; no regeneration")
    return preview


def signed_owner_grant(cfg, preview, owner, account):
    """The local owner enrolls a scoped temporary key, not an independent reviewer."""
    trust_path = preview / "owner-preview-trust.json"
    grant_path = preview / "owner-preview-grant.json"
    ledger = AuthorizationLedger(cfg.workspace / "multimodal.sqlite3", trust_store_path=trust_path)
    account_hash = sha256_text(account)
    if grant_path.exists():
        record = json.loads(grant_path.read_text(encoding="utf-8"))
        if record["owner"] != owner or record["account_sha256"] != account_hash:
            raise ValueError("preview grant is pinned to a different owner or account")
        grant = ledger.get_signed_grant(record["grant_id"])
        if grant is None or grant.revoked_at is not None:
            raise ValueError("signed preview grant is missing or revoked")
        return ledger, grant
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=2)
    request_id = ledger.request_grant(
        provider_id="cloudflare", model_id=MODEL, capability="image_generation",
        operation=OPERATION, max_cost=Decimal("0"), currency="USD",
        requested_by="biblr-dss001-preview-runtime", expires_at=expires,
        max_calls=4, editorial_profile_id=PROFILE)
    snapshot = ledger.grant_request_snapshot(request_id)
    key_id = "dss001-preview-" + secrets.token_hex(12)
    role = "multimodal-reviewer"
    with tempfile.TemporaryDirectory(prefix="biblr-preview-owner-") as tmp:
        private = Path(tmp) / "owner.pem"
        public = Path(tmp) / "owner.json"
        passphrase = secrets.token_urlsafe(48)
        create_keypair(private, public, key_id=key_id, subject=owner, role=role, passphrase=passphrase)
        metadata = json.loads(public.read_text(encoding="utf-8"))
        json_write(trust_path, {"schema": TRUST_SCHEMA, "keys": [{
            **{k: metadata[k] for k in ("key_id", "subject", "role", "public_key")},
            "scopes": [{"provider_id": "cloudflare", "model_id": MODEL,
                        "capability": "image_generation", "operation": OPERATION,
                        "currency": "USD", "max_cost": "0", "max_calls": 4}],
            "not_before": (now - timedelta(minutes=1)).isoformat(),
            "expires_at": expires.isoformat(), "revoked": False,
        }]})
        envelope = sign_decision(
            snapshot, private_key_path=private, key_id=key_id, subject=owner, role=role,
            decision="APPROVE", reason="Owner-authorized internal-only DSS001 sample; Workers Free; no commercial rights declaration.",
            passphrase=passphrase)
        json_write(preview / "owner-preview-request.json", snapshot)
        json_write(preview / "owner-preview-decision.json", envelope)
        decision = ledger.apply_signed_decision(request_id, envelope_json=json.dumps(envelope))
    grant = ledger.get_signed_grant(decision["grant_id"])
    if grant is None:
        raise ValueError("signed preview grant was not persisted")
    json_write(grant_path, {"grant_id": grant.grant_id, "owner": owner, "account_sha256": account_hash,
                            "expires_at": grant.expires_at.isoformat()})
    return ledger, grant


def missing_images(preview):
    manifest = Manifest(preview / "imagens")
    missing = []
    for scene_id in SCENES:
        stem = media.scene_name(scene_id)
        entry = manifest.data.get(stem, {})
        name = entry.get("arquivo")
        if (name not in [stem + ext for ext in media.IMG_EXT]
                or not manifest.cloudflare_provenance_valid(stem, manifest.folder / name,
                                                           usage_scope="internal_preview")):
            missing.append(scene_id)
    return missing


class PreviewPipeline(Pipeline):
    def ep_dir(self, ep_id):
        if ep_id != EPISODE:
            raise ValueError("only DSS001 internal preview is permitted")
        return self.ws / "internal-previews" / EPISODE

    def stage_publish(self, ep, info, publish_at):
        raise StageResult("BLOCKED", "internal preview cannot be published")


def run_preview(cfg, owner):
    if (cfg.get_path("imagens.provedor") != "cloudflare"
            or cfg.get_path("imagens.cloudflare_model") != MODEL
            or cfg.get_path("narracao.provedor") != "gemini"
            or cfg.get_path("narracao.voice_profile") != "m-documentario-charon"
            or cfg.get_path("render.engine", "ffmpeg") != "ffmpeg"):
        raise ValueError("expected FLUX, Charon and FFmpeg configuration")
    daily = min(3, int(cfg.get_path("imagens.cloudflare_max_calls_day", 3)))
    episode_limit = int(cfg.get_path("imagens.cloudflare_max_calls_episode", 15))
    if daily < 1 or episode_limit < 4:
        raise ValueError("existing configured limits do not allow the four-scene sample")
    media.require_ffmpeg()
    account = cfg.secret(cfg.get_path("imagens.cloudflare_account_id_env", "CLOUDFLARE_ACCOUNT_ID"))
    token = cfg.secret(cfg.get_path("imagens.cloudflare_api_token_env", "CLOUDFLARE_API_TOKEN"))
    # Hold the same episode lock for snapshot preparation, generation and render.
    with lock_episode(cfg.workspace, EPISODE):
        preview = prepare(cfg, owner)
        missing = missing_images(preview)
        if missing:
            check = runpy.run_path(str(ROOT / "scripts" / "dss001-flux-preflight.py"))["model_preflight"]
            result = check(account, token)
            if not result["ok"]:
                raise ValueError("FLUX metadata preflight: " + result["code"])
        ledger, grant = signed_owner_grant(cfg, preview, owner, account)
        now = datetime.now(timezone.utc)
        if grant.expires_at <= now:
            raise ValueError("internal preview grant expired; stop before dispatch")
        capability = ProviderCapability(
            provider_id="cloudflare", model_id=MODEL,
            capabilities=frozenset({"image_generation"}), operations=frozenset({OPERATION}),
            commercial_use=False,
            price=PriceQuote(Decimal("0"), "USD", "internal-preview-image",
                             FREE_SOURCE, now, grant.expires_at))
        adapter = CloudflareImageAdapter(
            account_id=account, api_token=token, model_id=MODEL, registry=ProviderRegistry([capability]),
            ledger=ledger, grant=grant, transport=CloudflareWorkersAITransport(timeout=180),
            internal_preview=True)
        if missing:
            today = now.date().isoformat()
            used = sum(r["provider_id"] == "cloudflare" and r["status"] != "RELEASED"
                       and r["created_at"].startswith(today) for r in ledger.list_reservations(limit=1000))
            legacy = media._read_cloudflare_daily_usage(media._cloudflare_usage_path(cfg))
            remaining = max(0, daily - used - legacy)
            if not remaining:
                print("AGUARDANDO COTA DIARIA: repita o mesmo comando apos 00:00 UTC.")
                return 0
            pipe = PreviewPipeline(cfg, image_scene_ids=missing[:remaining], images_live=True,
                                   governed_image_adapter=adapter, editorial_profile_id=PROFILE)
            summary = pipe._run_episode(EPISODE, "IMAGENS", None, False)
            if summary["status"] != "PASS":
                print("IMAGENS:", summary["status"], "RESUMO:", pipe.obs.dir / "run_summary.json")
                return 2
        missing = missing_images(preview)
        print("IMAGENS INTERNAS VALIDADAS:", 4 - len(missing), "/ 4")
        if missing:
            print("PENDENTES:", missing, "- repita apos a renovacao da cota diaria.")
            return 0
        pipe = PreviewPipeline(cfg, image_scene_ids=SCENES, images_live=False, tts_live=False,
                               governed_image_adapter=adapter, editorial_profile_id=PROFILE)
        summary = pipe._run_episode(EPISODE, "RENDER", None, False)
        print("RENDER:", summary["status"], "RESUMO:", pipe.obs.dir / "run_summary.json")
        if summary["status"] == "PASS":
            print("AMOSTRAS INTERNAS:", preview / "samples")
            return 0
        return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--confirm-workers-free", action="store_true", required=True,
                        help="owner confirms this exact account is Workers Free, no paid overage")
    args = parser.parse_args()
    try:
        return run_preview(load_config(), args.owner)
    except (OSError, ValueError, RuntimeError, StageResult) as exc:
        print("BLOQUEADO:", str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
