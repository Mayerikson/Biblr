"""Interface de linha de comando: python scripts/vbp.py <comando>."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

from . import __version__, approval, compliance, voices, evidence, asset_registry, backup, research_cli, research_benchmark, trend_intelligence, alert_intelligence, global_topic_intelligence, localization, translation_memory
from .art_review import review_storyboard
from .config import ROOT, load_config
from .llm import FakeProvider
from .pipeline import Pipeline
from .state import State
from .renderers import list_renderers, load_renderer


def _state(cfg) -> State:
    cfg.workspace.mkdir(parents=True, exist_ok=True)
    return State(cfg.workspace / "estado.sqlite3")


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))



def cmd_multimodal(cfg, args) -> int:
    """Operações explícitas e auditáveis do ledger multimodal; requests não autorizam dispatch."""
    from .multimodal import AuthorizationLedger

    ledger = AuthorizationLedger(
        cfg.workspace / "multimodal.sqlite3",
        trust_store_path=getattr(args, "trust_store", None),
    )
    if args.action == "snapshot":
        snapshot = ledger.grant_request_snapshot(args.request_id)
        rendered = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            if args.output.exists() and not args.overwrite:
                print("arquivo de saída já existe; use --overwrite somente se intencional", file=sys.stderr)
                return 2
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
            _print({"status": "SNAPSHOT_EXPORTED", "output": str(args.output), "request_id": args.request_id})
        else:
            print(rendered, end="")
        return 0
    if args.action == "apply-signed-decision":
        try:
            result = ledger.apply_signed_decision(
                args.request_id, envelope_json=args.envelope.read_bytes()
            )
        except (OSError, ValueError, PermissionError, KeyError) as exc:
            print(f"decisão assinada não aplicada: {exc}", file=sys.stderr)
            return 2
        _print(result)
        return 0
    if args.action == "audit":
        _print(ledger.audit_summary())
        return 0
    if args.action == "grants":
        _print(ledger.list_grants(limit=args.limit, include_revoked=not args.active_only))
        return 0
    if args.action == "reservations":
        _print(ledger.list_reservations(
            limit=args.limit, grant_id=args.grant_id, status=args.status
        ))
        return 0
    if args.action == "requests":
        _print(ledger.list_grant_requests(limit=args.limit, status=args.status))
        return 0
    if args.action == "request":
        from datetime import datetime
        try:
            expiry = datetime.fromisoformat(args.expires_at.replace("Z", "+00:00"))
            request_id = ledger.request_grant(
                provider_id=args.provider, model_id=args.model,
                capability=args.capability, operation=args.operation,
                max_cost=args.max_cost, currency=args.currency,
                requested_by=args.requested_by, expires_at=expiry,
                max_calls=args.max_calls, editorial_profile_id=args.editorial_profile,
            )
        except (ValueError, PermissionError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        _print({"request_id": request_id, "status": "PENDING",
                "message": "solicitação registrada; nenhuma autorização foi emitida"})
        return 0
    if args.action == "expire-requests":
        changed = ledger.expire_pending_grant_requests()
        _print({"expired_requests": changed})
        return 0
    if args.action == "reject-request":
        if not args.confirm:
            print("rejeição não executada: informe --confirm para confirmar", file=sys.stderr)
            return 2
        try:
            changed = ledger.reject_grant_request(
                args.request_id, rejected_by=args.rejected_by, reason=args.reason
            )
        except (ValueError, PermissionError, KeyError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        _print({"request_id": args.request_id, "rejected": changed, "status": "REJECTED"})
        return 0
    if args.action == "approve-request":
        if not args.confirm:
            print("aprovação não executada: informe --confirm para confirmar", file=sys.stderr)
            return 2
        try:
            grant = ledger.approve_grant_request(args.request_id, approved_by=args.approved_by)
        except (ValueError, PermissionError, KeyError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        _print({"grant_id": grant.grant_id, "request_id": args.request_id,
                "provider_id": grant.provider_id, "model_id": grant.model_id,
                "capability": grant.capability, "operation": grant.operation,
                "max_cost": str(grant.max_cost), "currency": grant.currency,
                "max_calls": grant.max_calls, "approved_by": grant.approved_by,
                "expires_at": grant.expires_at.isoformat(), "status": "APPROVED"})
        return 0
    if args.action == "revoke":
        if not args.confirm:
            print("revogação não executada: informe --confirm para confirmar a ação", file=sys.stderr)
            return 2
        changed = ledger.revoke_grant(args.grant_id)
        _print({"grant_id": args.grant_id, "revoked_now": changed,
                "status": "REVOKED" if changed else "NOT_FOUND_OR_ALREADY_REVOKED"})
        return 0 if changed else 1
    return 2


def cmd_init(cfg, args) -> int:
    local = ROOT / "config" / "pipeline.toml"
    if not local.exists():
        shutil.copy(ROOT / "config" / "pipeline.example.toml", local)
        print(f"criado {local} — ajuste provedores e estilo")
    env = ROOT / ".env"
    if not env.exists():
        shutil.copy(ROOT / ".env.example", env)
        print(f"criado {env} — coloque suas chaves aqui (nunca suba para o Git)")
    _state(cfg)
    print(f"workspace pronto em {cfg.workspace}")
    return 0


def cmd_doctor(cfg, args) -> int:
    """Health check: PASS/FAIL/NOT_RUN por item. Não testa provedores pagos (custo)."""
    checks = []

    def add(item, status, detail=""):
        checks.append({"item": item, "status": status, "detalhe": detail})

    add("python>=3.11", "PASS" if sys.version_info >= (3, 11) else "FAIL", platform.python_version())
    add("ffmpeg", "PASS" if shutil.which("ffmpeg") else "FAIL", shutil.which("ffmpeg") or "instale o ffmpeg")
    add("ffprobe", "PASS" if shutil.which("ffprobe") else "FAIL", shutil.which("ffprobe") or "vem junto com o ffmpeg")
    try:
        import PIL  # noqa: F401
        add("Pillow (thumbnail/placeholder)", "PASS")
    except ImportError:
        add("Pillow (thumbnail/placeholder)", "NOT_RUN", "opcional: pip install Pillow")
    add("config local", "PASS" if (ROOT / "config" / "pipeline.toml").exists() else "NOT_RUN",
        "usando pipeline.example.toml" if not (ROOT / "config" / "pipeline.toml").exists() else "")
    for key in cfg.get_path("llm.cadeia", []):
        d = cfg.get_path(f"llm.provedores.{key}", {}) or {}
        env = d.get("api_key_env", "")
        if env:
            add(f"LLM {key}: chave {env}", "PASS" if os.environ.get(env) else "FAIL", "definida" if os.environ.get(env) else "ausente no .env")
        else:
            add(f"LLM {key}: {d.get('base_url', '')}", "NOT_RUN", "local; teste com `vbp run` (conexão não verificada aqui)")
    try:
        _state(cfg)
        add("workspace gravável", "PASS", str(cfg.workspace))
    except OSError as exc:
        add("workspace gravável", "FAIL", str(exc))
    try:
        renderer = load_renderer(cfg)
        add("renderer selecionado", "PASS", f"{renderer.plugin_id}@{renderer.version}")
    except Exception as exc:
        add("renderer selecionado", "BLOCKED", str(exc)[:240])
    _print(checks)
    return 1 if any(c["status"] == "FAIL" for c in checks if c["item"] in ("ffmpeg", "ffprobe", "python>=3.11")) or any(c["status"] == "BLOCKED" for c in checks if c["item"] == "renderer selecionado") else 0


def cmd_add(cfg, args) -> int:
    st = _state(cfg)
    dup = None if st.episode(args.id.upper()) else st.find_duplicate(args.titulo, args.referencias)
    if dup and not args.forcar:
        print(f"tema repetido: mesmo título ou referências de {dup}. Use --forcar se for intencional.")
        return 1
    ok = st.add_episode(args.id.upper(), args.titulo, args.tema, args.referencias, args.personagens or "")
    print("inserido" if ok else "já existia (nada alterado)")
    return 0


def cmd_import(cfg, args) -> int:
    st, n_new, n_old = _state(cfg), 0, 0
    with open(args.csv, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ep_id = row["id"].strip().upper()
            dup = None if st.episode(ep_id) else st.find_duplicate(row["titulo"], row["referencias"])
            if dup and not args.forcar:
                print(f"{ep_id}: ignorado, tema repetido de {dup} (--forcar para importar)")
                continue
            if st.add_episode(ep_id, row["titulo"].strip(), row["tema"].strip(),
                              row["referencias"].strip(), (row.get("personagens") or "").strip()):
                n_new += 1
            else:
                n_old += 1
    print(f"{n_new} novo(s), {n_old} já existente(s)")
    return 0


def cmd_renderers(cfg, args) -> int:
    selected = str(cfg.get_path("render.engine", "ffmpeg"))
    allowed = cfg.get_path("render.allowed_plugins", []) or []
    rows = list_renderers()
    for row in rows:
        row["selected"] = row["id"] == selected
        row["allowlisted"] = row["builtin"] or row["id"] in allowed
    _print(rows)
    return 0


def cmd_status(cfg, args) -> int:
    st = _state(cfg)
    for ep in st.episodes():
        ok, why = approval.is_approved(st, ep["id"], cfg.workspace / "episodios" / ep["id"])
        print(f"{ep['id']:8} {ep['status']:22} aprovação: {'OK' if ok else why[:60]:62} {ep['titulo']}")
    return 0


def _parse_image_scenes(value: str) -> list[int]:
    try:
        ids = [int(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use IDs numéricos separados por vírgula, por exemplo 1,8,10") from exc
    if not ids or any(scene_id <= 0 for scene_id in ids):
        raise argparse.ArgumentTypeError("informe IDs positivos, por exemplo 1,8,10")
    if len(ids) != len(set(ids)):
        raise argparse.ArgumentTypeError("não repita IDs de cena")
    return ids


def _configured_image_adapter(cfg, args):
    """Wire the existing FLUX transport; never create a grant or call the provider here."""
    grant_id = getattr(args, "image_grant_id", None)
    if not grant_id:
        if getattr(args, "images_live", False) and cfg.get_path("imagens.provedor") == "cloudflare":
            raise ValueError("Cloudflare LIVE exige --image-grant-id com decisão assinada")
        return None
    if not getattr(args, "images_live", False) or cfg.get_path("imagens.provedor") != "cloudflare":
        raise ValueError("--image-grant-id exige --images-live e imagens.provedor=cloudflare")
    if cfg.get_path("multimodal.enabled", False) is not True:
        raise ValueError("multimodal desabilitado; nenhuma chamada foi feita")
    from datetime import datetime, timezone
    from .multimodal import AuthorizationLedger
    from .multimodal.catalog import registry_from_config
    from .multimodal.cloudflare_images import CloudflareImageAdapter
    from .multimodal.cloudflare_transport import CloudflareWorkersAITransport

    model = cfg.get_path("imagens.cloudflare_model", "")
    registry = registry_from_config(cfg)
    capability = registry.get("cloudflare", model)
    now = datetime.now(timezone.utc)
    if (capability is None or not capability.enabled
            or not capability.commercial_terms_current(now)
            or capability.price is None or not capability.price.is_current(now)):
        raise ValueError("Cloudflare sem modelo habilitado, direitos comerciais ou preço vigente")
    ledger = AuthorizationLedger(cfg.workspace / "multimodal.sqlite3")
    grant = ledger.get_signed_grant(grant_id)
    profile = cfg.get_path("research.editorial_profile_id", "biblr-biblical")
    if grant is None or not grant.permits(
        provider_id="cloudflare", model_id=model, capability="image_generation",
        operation="generate", cost=capability.price.estimated_cost,
        currency=capability.price.currency, editorial_profile_id=profile, now=now,
    ):
        raise ValueError("grant assinado ausente, inválido, revogado ou fora de escopo")
    account = os.environ.get(cfg.get_path("imagens.cloudflare_account_id_env", "CLOUDFLARE_ACCOUNT_ID"), "")
    token = os.environ.get(cfg.get_path("imagens.cloudflare_api_token_env", "CLOUDFLARE_API_TOKEN"), "")
    if not account or not token:
        raise ValueError("credenciais Cloudflare ausentes no ambiente local")
    return CloudflareImageAdapter(
        account_id=account, api_token=token, model_id=model, registry=registry,
        ledger=ledger, grant=grant, transport=CloudflareWorkersAITransport(),
    )


def _pipeline(cfg, args, demo: bool = False) -> Pipeline:
    providers = [FakeProvider(__import__("vbp.demo", fromlist=["responder"]).responder)] if demo or getattr(args, "fake_llm", False) else None
    return Pipeline(cfg, providers=providers, live=getattr(args, "live", False),
                    tts_live=getattr(args, "tts_live", False),
                    images_live=getattr(args, "images_live", False),
                    image_scene_ids=getattr(args, "image_scenes", None),
                    governed_image_adapter=_configured_image_adapter(cfg, args),
                    retry_charon_reviewer=getattr(args, "retry_charon_uncertain", None))


def cmd_run(cfg, args) -> int:
    rebuild = getattr(args, "rebuild_storyboard", False)
    if getattr(args, "retry_charon_uncertain", None) is not None and (
            not args.episode or len(args.image_scenes or []) != 1 or (args.until or "").upper() != "NARRACAO"
            or not args.tts_live or args.live or args.images_live or args.publicar_em or rebuild):
        print("--retry-charon-uncertain exige uma cena, NARRACAO e --tts-live, sem imagens ou publicação", file=sys.stderr)
        return 2
    if rebuild and (not args.episode or (args.until and args.until.upper() != "STORYBOARD")
                    or args.live or args.tts_live or args.images_live or args.image_scenes
                    or args.publicar_em):
        print("--rebuild-storyboard exige --episode e aceita apenas a etapa STORYBOARD, sem opções de mídia ou publicação", file=sys.stderr)
        return 2
    if getattr(args, "image_scenes", None) and (
        not args.episode or (args.until or "").upper() not in ("IMAGENS", "NARRACAO", "RENDER")
        or args.live or args.publicar_em or ((args.until or "").upper() == "NARRACAO" and args.images_live)
    ):
        print("--image-scenes exige --episode e --until IMAGENS, NARRACAO ou RENDER, sem publicação ou imagens LIVE na narração", file=sys.stderr)
        return 2
    try:
        pipe = _pipeline(cfg, args)
    except (ValueError, PermissionError) as exc:
        print(f"preflight: {exc}", file=sys.stderr)
        return 2
    ids = [args.episode.upper()] if args.episode else [e["id"] for e in pipe.state.episodes()
                                                       if e["status"] not in ("PUBLICADO",)]
    rc = 0
    for ep_id in ids:
        summary = pipe.run(ep_id, until=args.until, publish_at=args.publicar_em, rebuild_storyboard=rebuild)
        print(f"\n{ep_id}: {summary['status']}  (run {summary['run_id']}, resumo em {pipe.obs.dir / 'run_summary.json'})")
        if summary["status"] == "CANCELLED":
            return 130
        if summary["status"] == "FAIL" or (
            (rebuild or getattr(args, "image_scenes", None)) and summary["status"] == "BLOCKED"
        ):
            rc = 1
    return rc


def cmd_approve(cfg, args) -> int:
    h = approval.approve(_state(cfg), args.id.upper(), cfg.workspace / "episodios" / args.id.upper(), args.por, args.nota or "")
    print(f"aprovado; conteúdo selado com sha256 {h[:16]}…")
    return 0


def cmd_reject(cfg, args) -> int:
    approval.request_changes(_state(cfg), args.id.upper(), cfg.workspace / "episodios" / args.id.upper(), args.por, args.motivo)
    print("ajuste registrado; no próximo `run` o roteiro será refeito com esse pedido")
    return 0


def cmd_review_art(args: argparse.Namespace) -> int:
    try:
        if not args.storyboard.is_file():
            raise ValueError("a entrada deve ser um arquivo regular")
        data = args.storyboard.read_bytes()
        findings = review_storyboard(json.loads(data))
    except (OSError, ValueError):
        print("storyboard indisponível ou inválido para inspeção", file=sys.stderr)
        return 2
    _print({
        "storyboard_sha256": hashlib.sha256(data).hexdigest(),
        "tipo": "triagem_editorial",
        "modo": "DRY_RUN",
        "indicios": findings,
    })
    return 0


def cmd_explain(cfg, args) -> int:
    d = cfg.workspace / "episodios" / args.id.upper()
    for f in sorted(d.glob("*.explain.json")):
        print(f"\n=== {f.name}")
        print(f.read_text(encoding="utf-8")[:6000])
    for f in sorted(d.glob("diagnostico_*.json")):
        print(f"\n=== {f.name}")
        print(f.read_text(encoding="utf-8"))
    if args.timeline:
        print("\n=== linha do tempo")
        for ev in _state(cfg).timeline(args.id.upper()):
            print(f"{ev['ts']} {ev['run_id']} {ev['stage'] or '-':12} {ev['event']:16} {ev['status'] or ''}")
    return 0


def cmd_report(cfg, args) -> int:
    runs = sorted((cfg.workspace / "runs").glob("*/run_summary.json"))[-args.ultimos:]
    rows = []
    for p in runs:
        s = json.loads(p.read_text(encoding="utf-8"))
        m = s["metrics"]
        rows.append({"run_id": s["run_id"], "modo": s["mode"], "status": s["status"], "duracao_s": s["duration_s"],
                     "etapas": s["stage_counts"], "llm_calls": m.get("llm_calls"), "cache_hits": m.get("llm_cache_hits"),
                     "tokens_est": m.get("tokens_est"), "custo_brl_est": m.get("cost_brl_est"),
                     "retries": m.get("retries"), "fallbacks": m.get("fallbacks")})
    _print(rows)
    return 0


def cmd_tg_review(cfg, args) -> int:
    tg = _telegram(cfg)
    ep_id = args.id.upper()
    tg.send(approval.review_summary(ep_id, cfg.workspace / "episodios" / ep_id))
    print("resumo enviado para revisão no Telegram")
    return 0


def cmd_tg_poll(cfg, args) -> int:
    handled = _telegram(cfg).poll_once(_state(cfg), cfg.workspace)
    print("\n".join(handled) or "nenhum comando novo")
    return 0


def _telegram(cfg) -> approval.Telegram:
    token = cfg.secret(cfg.get_path("aprovacao.telegram_token_env", "TELEGRAM_BOT_TOKEN"))
    ids_raw = cfg.secret(cfg.get_path("aprovacao.telegram_chat_ids_env", "TELEGRAM_ALLOWED_CHAT_IDS"))
    ids = {int(x) for x in ids_raw.replace(";", ",").split(",") if x.strip().lstrip("-").isdigit()}
    return approval.Telegram(token, ids)


def cmd_demo(cfg, args) -> int:
    """Roda um episódio de demonstração ponta a ponta, sem internet e sem custo."""
    demo_cfg = load_config(overrides={
        "geral": {"workspace": "workspace-demo"},
        "video": {"largura": 640, "altura": 360, "fps": 15, "duracao_alvo_min": 1, "palavras_por_cena": 30},
        "imagens": {"provedor": "placeholder"}, "narracao": {"provedor": "silencio"},
    })
    shutil.rmtree(demo_cfg.workspace, ignore_errors=True)  # a demo sempre começa do zero
    pipe = Pipeline(demo_cfg, providers=[FakeProvider(__import__("vbp.demo", fromlist=["responder"]).responder)])
    pipe.state.add_episode("DEMO01", "Davi e Golias: a coragem que vem da confiança", "coragem e fé",
                           "1 Samuel 17:4-11; 1 Samuel 17:32-37; 1 Samuel 17:45-47", "Davi; Golias")
    s1 = pipe.run("DEMO01")
    last = s1["stages"][-1] if s1["stages"] else {}
    if last.get("stage") != "APROVACAO":
        print(f"\n1ª execução parou em {last.get('stage')}: {last.get('reason')}")
        return 1
    print(f"\n1ª execução: {s1['status']} — parou no gate humano, como esperado")
    approval.approve(pipe.state, "DEMO01", pipe.ep_dir("DEMO01"), "demo-automatica", "aprovação automática SÓ na demo")
    pipe2 = Pipeline(demo_cfg, providers=[FakeProvider(__import__("vbp.demo", fromlist=["responder"]).responder)])
    s2 = pipe2.run("DEMO01")
    print(f"2ª execução: {s2['status']} — vídeo em {pipe2.ep_dir('DEMO01') / 'video.mp4'}")
    return 0 if s2["status"] == "PASS" else 1





def cmd_assets(cfg, args) -> int:
    ep_dir = cfg.workspace / "episodios" / args.id.upper()
    if args.action == "init":
        data = asset_registry.init_registry(ep_dir)
        _print({"episode": args.id.upper(), "registry": str(asset_registry.registry_path(ep_dir)),
                "assets": len(data["assets"])})
        return 0
    if args.action == "add":
        entry = asset_registry.add_asset(
            ep_dir, file=args.file, kind=args.kind, license_name=args.license,
            evidence=args.evidence, rights_status=args.rights_status,
            source_url=args.source_url or "", creator=args.creator or "",
            generated_by=args.generated_by or "", model=args.model or "",
        )
        _print(entry)
        return 0
    valid, errors = asset_registry.validate_registry(ep_dir)
    _print({"valid": valid, "errors": errors})
    return 0 if valid else 2


def cmd_evidence(cfg, args) -> int:
    if args.action == "bundle":
        ep_dir = cfg.workspace / "episodios" / args.id.upper()
        path = evidence.create_bundle(ep_dir, cfg.workspace / "runs", max_bytes=args.max_bytes)
        print(f"pacote de evidências criado: {path}")
        return 0
    return 2


def cmd_compliance(cfg, args) -> int:
    ep_dir = cfg.workspace / "episodios" / args.id.upper()
    if args.action == "init":
        data = compliance.init_checklist(ep_dir)
        _print({"episode": args.id.upper(), "checklist": str(compliance.checklist_path(ep_dir)),
                "content_hash": data["content_hash"], "checks": {k: v["status"] for k, v in data["checks"].items()}})
    elif args.action == "set":
        data = compliance.set_check(ep_dir, args.check, args.status, args.evidence)
        _print({"episode": args.id.upper(), "check": args.check, "status": data["checks"][args.check]["status"]})
    elif args.action == "approve":
        data = compliance.approve(ep_dir, args.por)
        _print({"episode": args.id.upper(), "approved": True, "reviewer": data["approval"]["reviewer"],
                "content_hash": data["approval"]["content_hash"]})
    else:
        _print(compliance.report(ep_dir))
    return 0


def cmd_voice(cfg, args) -> int:
    if args.action == "init":
        path = voices.init_voice_library(cfg.voice_library)
        print(f"Biblioteca criada em {path}")
        return 0
    if args.action == "list":
        root = cfg.voice_library
        if not (root / "catalogo.yaml").exists():
            voices.init_voice_library(cfg.voice_library)
        rows = []
        for profile_id, name, style, _direction, _sample in voices.PROFILES:
            rows.append({"id": profile_id, "name": name, "style": style})
        _print(rows)
        return 0
    if args.action == "benchmark":
        from .voice_benchmark import benchmark
        try:
            result = benchmark(cfg.voice_library, args.captures, args.output)
        except (ValueError, OSError) as exc:
            print(f"benchmark: {exc}", file=sys.stderr)
            return 1
        _print(result)
        return int(any(row["status"] in ("FAIL", "BLOCKED")
                       or (args.captures is not None and row.get("origin", {}).get("status") != "verified_external")
                       for row in result["providers"].values()))
    if args.action == "charon-decision":
        from .voice_authority import record_charon_decision
        from .local_files import pinned_directory

        try:
            approval_bytes = evidence_bytes = None
            if args.decision == "approve":
                directory_path = ROOT / "config" / "charon-authorizations"
                with pinned_directory(directory_path) as directory:
                    approval_bytes = directory.read(args.sha256 + ".json", limit=65_536)
                    if approval_bytes is None or hashlib.sha256(approval_bytes).hexdigest() != args.sha256:
                        raise ValueError("registro de aprovação Charon ausente ou SHA-256 divergente")
                    approval = voices._decode_voice_card(approval_bytes)
                    evidence_hash = approval.get("evidence_sha256")
                    if not isinstance(evidence_hash, str) or len(evidence_hash) != 64:
                        raise ValueError("digest da evidência Charon inválido")
                    evidence_bytes = directory.read(evidence_hash + ".evidence", limit=2_000_000)
                    if evidence_bytes is None or hashlib.sha256(evidence_bytes).hexdigest() != evidence_hash:
                        raise ValueError("evidência Charon ausente ou SHA-256 divergente")
            event = record_charon_decision(
                args.sha256, args.decision, args.reference,
                approval_bytes=approval_bytes, evidence_bytes=evidence_bytes,
            )
            _print({"status": "PASS", "sequence": event.sequence, "actor": event.actor, "sha256": event.digest})
        except (OSError, ValueError) as exc:
            print(f"charon-decision: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.action == "charon-status":
        from .voice_authority import get_authority

        try:
            status = get_authority().charon_operation_status(args.operation_id)
            _print({
                "operation_id": args.operation_id,
                "status": status or "NOT_FOUND",
                "automatic_retry": False,
            })
        except (ValueError, OSError, RuntimeError, TypeError, AttributeError) as exc:
            print(f"charon-status: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.action == "capture-ledger":
        from .voice_capture import manage_capture_ledger

        try:
            _print(manage_capture_ledger(cfg.voice_library, args.operation, args.reviewer,
                                         args.reference, args.history_sha256))
        except (OSError, ValueError) as exc:
            print(f"capture-ledger: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.action == "recover-reservation":
        try:
            _print(State(cfg.workspace / "estado.sqlite3").recover_tts(args.run_id, args.reviewer))
        except (ValueError, OSError) as exc:
            print(f"recover-reservation: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.action == "reconcile":
        from hashlib import sha256
        from .voice_capture import _document

        try:
            with args.evidence.open("rb") as stream:
                raw = stream.read(65_537)
            if len(raw) > 65_536:
                raise ValueError("comprovante TTS excede limite")
            receipt = _document(raw)
            fields = ("run_id", "scene", "provider", "model", "receipt_id", "effective_microusd")
            if not isinstance(receipt, dict) or set(receipt) != set(fields) or any(
                    not isinstance(receipt[field], str) or not receipt[field] for field in fields[:-1]):
                raise ValueError("contrato do comprovante TTS inválido")
            _print(State(cfg.workspace / "estado.sqlite3").reconcile_tts(
                *(receipt[field] for field in fields), sha256(raw).hexdigest()))
        except (OSError, ValueError):
            print("reconcile: comprovante inválido, conflitante ou sem tentativa correspondente", file=sys.stderr)
            return 1
        return 0
    if args.action == "generate":
        if args.all_profiles:
            profile_ids = [p[0] for p in voices.PROFILES]
        else:
            profile_ids = args.profile or []
        if not profile_ids:
            raise ValueError("informe --profile ou --all-profiles")
        providers = [x.strip() for x in args.providers.split(",") if x.strip()]
        result = voices.generate_samples(cfg.voice_library, profile_ids, providers, args.max_cost_usd,
                                         max_calls=args.max_calls, dry_run=not args.live)
        _print(result)
        return 0
    if args.action == "bind":
        result = voices.bind_provider_voice(
            cfg.voice_library, args.profile, args.provider,
            voice_id=args.voice_id or "", voice_name=args.voice_name or "",
        )
        _print(result)
        return 0
    if args.action == "score":
        result = voices.score_sample(
            cfg.voice_library, args.profile, args.provider,
            naturalness=args.naturalness, emotion=args.emotion,
            style_match=args.style_match, cleanliness=args.cleanliness,
            reviewer=args.auditor, notes=args.notes or "", source_path=args.source,
        )
        _print(result)
        return 0
    if args.action == "select":
        target = voices.select_reference(cfg.voice_library, args.profile, args.provider,
                                         args.rights_evidence, args.reviewer, args.source)
        print(f"referência selecionada: {target}")
        return 0
    return 2



def cmd_research(cfg, args) -> int:
    """CLI entrypoint for the evidence-grounded research subsystem."""
    if args.action == "profiles":
        from .editorial_profiles import list_profiles
        _print(list_profiles())
        return 0

    if args.action == "run":
        if not args.confirm_llm:
            raise ValueError("a pesquisa completa pode consumir orçamento de LLM; informe --confirm-llm")
        if not args.confirm_network:
            raise ValueError("a pesquisa completa acessa a internet; informe --confirm-network")
        pipe = _pipeline(cfg, args)
        store = research_cli.ResearchStore(pipe.state)
        result = research_cli.run_research(
            store, pipe.llm, args.topic,
            editorial_profile_id=args.profile,
            max_queries=args.max_queries,
            results_per_query=args.results_per_query,
            max_sources=args.max_sources,
            max_evidence_to_build=args.max_evidence_to_build,
            max_claims=args.max_claims,
            max_assessments=args.max_assessments,
            episode=args.episode,
        )
        result["budget"] = pipe.budget.report()
        _print(result)
        return 0 if result["status"] in {"PASS", "PARTIAL"} else 1

    if args.action == "discover":
        if not args.confirm_llm:
            raise ValueError("a descoberta pode consumir orçamento de LLM; informe --confirm-llm")
        if not args.confirm_network:
            raise ValueError("a descoberta acessa a internet; informe --confirm-network")
        pipe = _pipeline(cfg, args)
        store = research_cli.ResearchStore(pipe.state)
        result = research_cli.discover(
            store, pipe.llm, args.topic,
            editorial_profile_id=args.profile,
            max_queries=args.max_queries,
            results_per_query=args.results_per_query,
            max_sources=args.max_sources,
            episode=args.episode,
        )
        result["budget"] = pipe.budget.report()
        _print(result)
        return 0 if result["status"] in {"PASS", "PARTIAL"} else 1

    if args.action == "ingest":
        store = research_cli.ResearchStore(_state(cfg))
        result = research_cli.ingest(
            store, args.root, args.file, editorial_profile_id=args.profile
        )
        _print(result)
        return 0

    if args.action == "ingest-url":
        if not args.confirm_network:
            raise ValueError(
                "a captura web exige confirmação explícita; informe --confirm-network"
            )
        store = research_cli.ResearchStore(_state(cfg))
        result = research_cli.ingest_url(
            store,
            args.url,
            args.title,
            editorial_profile_id=args.profile,
            author=args.author,
            organization=args.organization,
            published_at=args.published_at,
        )
        _print(result)
        return 0

    if args.action == "ingest-manifest":
        if not args.confirm_network:
            raise ValueError(
                "a captura do manifesto exige confirmação explícita; informe --confirm-network"
            )
        if args.overwrite and not args.output:
            raise ValueError("--overwrite exige --output")
        if args.output and args.output.resolve() == args.file.resolve():
            raise ValueError("o relatório não pode substituir o próprio manifesto")
        if args.output and args.output.exists() and not args.overwrite:
            raise ValueError("relatório já existe; informe --overwrite para substituí-lo")
        store = research_cli.ResearchStore(_state(cfg))
        result = research_cli.ingest_manifest(store, args.file)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            result["report_path"] = str(args.output)
            args.output.write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        _print(result)
        return 0 if result["status"] == "PASS" else 1

    if args.action == "review-source":
        from .source_review import record_source_review
        store = research_cli.ResearchStore(_state(cfg))
        result = record_source_review(
            store,
            args.source_id,
            reviewer=args.reviewer,
            decision=args.decision,
            rationale=args.rationale,
        )
        _print(result)
        return 0

    if args.action == "review-status":
        from .source_review import source_review_status
        store = research_cli.ResearchStore(_state(cfg))
        _print(source_review_status(store, args.source_id))
        return 0

    if args.action == "review-claim":
        from .claim_review import record_claim_review
        store = research_cli.ResearchStore(_state(cfg))
        _print(record_claim_review(
            store,
            args.claim_id,
            reviewer=args.reviewer,
            decision=args.decision,
            rationale=args.rationale,
        ))
        return 0

    if args.action == "claim-status":
        from .claim_review import claim_review_status
        store = research_cli.ResearchStore(_state(cfg))
        _print(claim_review_status(store, args.claim_id))
        return 0

    if args.action == "review-queue":
        store = research_cli.ResearchStore(_state(cfg))
        result = research_cli.review_queue(
            store, editorial_profile_id=args.profile, limit=args.limit,
        )
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            result["output_path"] = str(args.output)
        _print(result)
        return 0
    if args.action == "benchmark":
        store = research_cli.ResearchStore(_state(cfg))

        benchmark_data = json.loads(
            args.fixture.read_text(encoding="utf-8")
        )

        result = research_benchmark.evaluate_benchmark(store, benchmark_data, expand=args.expand)
        default_report = "retrieval-v1-expanded.json" if args.expand else "retrieval-v1.json"
        output_path = args.output if args.output else cfg.workspace / "reports" / default_report
        result["query_expansion"] = args.expand

        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        result["report_path"] = str(output_path)
        _print(result)
        return 0

    if args.action == "search":
        store = research_cli.ResearchStore(_state(cfg))
        _print(research_cli.search(
            store, args.query, limit=args.limit, source_id=args.source_id,
            match=args.match, expand=args.expand,
            editorial_profile_id=args.profile,
        ))
        return 0

    if args.action == "status":
        _print(research_cli.status(research_cli.ResearchStore(_state(cfg))))
        return 0

    if args.action == "claims":
        store = research_cli.ResearchStore(_state(cfg))
        _print(store.list_claims(
            claim_type=args.claim_type, source_id=args.source_id,
            limit=args.limit, offset=args.offset,
        ))
        return 0

    if args.action == "build":
        if not args.confirm_llm and not args.fake_llm:
            raise ValueError(
                "a operação pode consumir orçamento de LLM; "
                "repita com --confirm-llm após revisar os limites configurados"
            )
        pipe = _pipeline(cfg, args)
        store = research_cli.ResearchStore(pipe.state)
        result = research_cli.build(
            store, pipe.llm, args.evidence,
            episode=args.episode, temperature=args.temperature,
            editorial_profile_id=args.profile,
        )
        result["budget"] = pipe.budget.report()
        _print(result)
        return 0

    return 2


def cmd_trends(cfg, args) -> int:
    """Collect or report editorial signals without invoking production stages."""
    try:
        state = _state(cfg)
        if args.action == "collect":
            result = trend_intelligence.collect(state, geos=args.geo or trend_intelligence.DEFAULT_GEOS)
            _print(result)
            return {"ok": 0, "partial": 3, "error": 1}[result["status"]]
        if args.action == "import-history":
            _print(trend_intelligence.import_history_csv(state, args.file, geo=args.geo))
            return 0
        if args.action == "report":
            result = trend_intelligence.report(state, target_month=args.target_month, limit=args.limit)
            if result["status"] == "no_data":
                _print(result)
                return 4
            output = args.output or (cfg.workspace / "reports" / f"trend-intelligence-{args.target_month}.json")
            _write_trend_report(output, result)
            _print({**result, "report_path": str(output)})
            return 0
        if args.action == "status":
            _print(trend_intelligence.status(state))
            return 0
    except trend_intelligence.TrendIntelligenceError as exc:
        print(f"trends: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print(f"trends: falha ao acessar arquivo ou banco ({type(exc).__name__})", file=sys.stderr)
        return 1
    return 2


def _write_trend_report(output: Path, result: dict) -> None:
    if output.suffix.lower() != ".json" or output.is_symlink():
        raise trend_intelligence.TrendIntelligenceError("a saída deve ser um caminho JSON sem symlink")
    if output.exists():
        try:
            with output.open("rb") as existing:
                prior = json.loads(existing.read(10_000_001))
        except (ValueError, OSError):
            prior = None
        if (not isinstance(prior, dict) or prior.get("report_version") not in (1, 2)
                or prior.get("historical_data_is_user_imported") is not True
                or not isinstance(prior.get("candidates"), list)):
            raise trend_intelligence.TrendIntelligenceError("destino existente não é um relatório de tendências")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / "report.json"
        staged.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        staged.replace(output)


def cmd_alerts(cfg, args) -> int:
    """Monitor curated RSS/Atom feeds and import selected entries into Research."""
    try:
        state = _state(cfg)
        if args.action == "add":
            _print(alert_intelligence.register_feed(state, args.url, args.label, editorial_profile_id=args.profile))
            return 0
        if args.action == "list":
            _print(alert_intelligence.list_feeds(state)); return 0
        if args.action == "collect":
            if not args.confirm_network: raise ValueError("a coleta do feed exige --confirm-network")
            result = alert_intelligence.collect_feed(state, args.feed_id); _print(result)
            return 0 if result["status"] == "ok" else 1
        if args.action == "entries":
            _print(alert_intelligence.list_entries(state, args.feed_id, limit=args.limit)); return 0
        if args.action == "import":
            if not args.confirm_network: raise ValueError("a captura do artigo exige --confirm-network")
            result = alert_intelligence.import_entry(state, research_cli.ResearchStore(state), args.entry_id)
            _print(result); return 0
    except ValueError as exc:
        print(f"alerts: {exc}", file=sys.stderr); return 2
    except (OSError, sqlite3.Error) as exc:
        print(f"alerts: falha ao acessar arquivo ou banco ({type(exc).__name__})", file=sys.stderr); return 1
    return 2


def cmd_topics(cfg, args) -> int:
    """Fuse Trends, alert feeds and profile-scoped research for human triage."""
    try:
        state = _state(cfg)
        store = research_cli.ResearchStore(state)
        result = global_topic_intelligence.build_report(
            state, store, editorial_profile_id=args.profile,
            target_month=args.target_month, limit=args.limit,
            evidence_per_topic=args.evidence_per_topic,
        )
        _print(result)
        return 0 if result["status"] == "ok" else 4
    except ValueError as exc:
        print(f"topics: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print(f"topics: falha ao acessar arquivo ou banco ({type(exc).__name__})", file=sys.stderr)
        return 1


def cmd_localization(cfg, args) -> int:
    """Manage planning-only localization and reviewed exact-match memory."""
    try:
        if args.action == "languages":
            _print(localization.list_languages())
            return 0
        if args.action == "plan":
            _print(localization.build_localization_plan(
                editorial_profile_id=args.profile,
                target_languages=args.target or None,
                episode_id=args.episode,
            ))
            return 0
        if args.action == "memory":
            database = cfg.workspace / "localization-memory.sqlite3"
            if args.memory_action == "add":
                result = translation_memory.add_entry(
                    database,
                    editorial_profile_id=args.profile,
                    source_language=args.source_language,
                    target_language=args.target_language,
                    source_text=args.source_text,
                    translated_text=args.translated_text,
                    reviewer=args.reviewer,
                    evidence_reference=args.evidence,
                )
            elif args.memory_action == "lookup":
                result = translation_memory.lookup(
                    database,
                    editorial_profile_id=args.profile,
                    source_language=args.source_language,
                    target_language=args.target_language,
                    source_text=args.source_text,
                )
            else:
                result = translation_memory.list_entries(
                    database,
                    editorial_profile_id=args.profile,
                    target_language=args.target_language,
                    limit=args.limit,
                )
            _print(result)
            return 0
    except ValueError as exc:
        print(f"localization: {exc}", file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print(
            f"localization: falha ao acessar arquivo ou banco ({type(exc).__name__})",
            file=sys.stderr,
        )
        return 1
    return 2


def cmd_backup(cfg, args) -> int:
    backup_dir = cfg.workspace / "backups"
    database = cfg.workspace / "estado.sqlite3"
    if args.action == "create":
        _print(backup.create_backup(database, backup_dir))
    elif args.action == "list":
        _print(backup.list_backups(backup_dir))
    elif args.action == "verify":
        _print(backup.verify_backup(backup_dir, args.backup_id))
    elif args.action == "restore":
        _print(backup.restore_backup(
            backup_dir, args.backup_id, args.to, overwrite=args.overwrite
        ))
    elif args.action == "prune":
        if args.policy:
            _print(backup.prune_backups_policy(
                backup_dir,
                daily_days=args.daily_days,
                weekly_weeks=args.weekly_weeks,
                monthly_months=args.monthly_months,
                max_bytes=int(args.max_gb * 1024**3),
                dry_run=not args.apply,
            ))
        else:
            _print(backup.prune_backups(backup_dir, keep_last=args.keep))
    return 0


def cmd_editorial(args) -> int:
    """Validate an editorial evaluation JSON and optionally write its report."""
    from .editorial_evaluation import evaluate_document

    source = args.input.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"arquivo de avaliação não encontrado: {source}")
    if args.output:
        target = args.output.resolve()
        if target == source:
            raise ValueError("o relatório não pode substituir o arquivo de entrada")
        if target.exists() and not args.overwrite:
            raise FileExistsError(
                f"relatório já existe: {target}; informe --overwrite para substituir"
            )
    elif args.overwrite:
        raise ValueError("--overwrite exige --output")

    payload = json.loads(source.read_text(encoding="utf-8"))
    storyboard_scene_ids = None
    if getattr(args, "storyboard", None):
        storyboard_path = args.storyboard.resolve()
        if not storyboard_path.is_file():
            raise FileNotFoundError(f"storyboard não encontrado: {storyboard_path}")
        storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
        scenes = storyboard.get("cenas") if isinstance(storyboard, dict) else None
        if not isinstance(scenes, list) or not scenes:
            raise ValueError("storyboard deve conter uma lista não vazia de cenas")
        storyboard_scene_ids = [scene.get("id") for scene in scenes if isinstance(scene, dict)]
        if len(storyboard_scene_ids) != len(scenes):
            raise ValueError("cada cena do storyboard deve ser um objeto")
    report = evaluate_document(payload, storyboard_scene_ids=storyboard_scene_ids)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        target.parent.mkdir(parents=True, exist_ok=True)
        report["report_path"] = str(target)
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        target.write_text(rendered + "\n", encoding="utf-8")
    _print(report)
    return 1 if report["status"] in {"BLOCKED", "INCOMPLETE"} else 0


def cmd_visual_bible(args: argparse.Namespace) -> int:
    """Validate a Visual Bible and optionally compare it with storyboard scene IDs."""
    from .visual_bible import evaluate_visual_bible

    source = args.input.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Bíblia Visual não encontrada: {source}")
    storyboard_scene_ids = None
    storyboard_path = None
    if args.storyboard:
        storyboard_path = args.storyboard.resolve()
        if not storyboard_path.is_file():
            raise FileNotFoundError(f"storyboard não encontrado: {storyboard_path}")
        storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
        scenes = storyboard.get("cenas") if isinstance(storyboard, dict) else None
        if not isinstance(scenes, list) or not scenes or any(not isinstance(scene, dict) for scene in scenes):
            raise ValueError("storyboard deve conter uma lista não vazia de objetos em 'cenas'")
        storyboard_scene_ids = [scene.get("id") for scene in scenes]
    if args.output:
        target = args.output.resolve()
        if target == source or target == storyboard_path:
            raise ValueError("o relatório não pode substituir a Bíblia Visual nem o storyboard")
        if target.exists() and not args.overwrite:
            raise FileExistsError(
                f"relatório já existe: {target}; informe --overwrite para substituir"
            )
    elif args.overwrite:
        raise ValueError("--overwrite exige --output")

    payload = json.loads(source.read_text(encoding="utf-8"))
    report = evaluate_visual_bible(payload, storyboard_scene_ids=storyboard_scene_ids)
    if args.output:
        target.parent.mkdir(parents=True, exist_ok=True)
        report["report_path"] = str(target)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print(report)
    return 1 if report["status"] in {"FAIL", "NOT_ASSESSED"} else 0



def cmd_continuity_audit(args: argparse.Namespace) -> int:
    """Audit recurring entity declarations; does not inspect rendered images."""
    from .continuity_audit import audit_continuity

    source = args.input.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Bíblia Visual não encontrada: {source}")
    target = args.output.resolve() if args.output else None
    if target and target == source:
        raise ValueError("o relatório não pode substituir a Bíblia Visual")
    if target and target.exists() and not args.overwrite:
        raise FileExistsError(f"relatório já existe: {target}; informe --overwrite")
    if args.overwrite and not target:
        raise ValueError("--overwrite exige --output")
    payload = json.loads(source.read_text(encoding="utf-8"))
    report = audit_continuity(payload)
    if target:
        target.parent.mkdir(parents=True, exist_ok=True)
        report["report_path"] = str(target)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print(report)
    return 1 if report["status"] == "REVIEW_REQUIRED" else 0

def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="vbp", description=f"Video Bíblico Pipeline {__version__}")
    p.add_argument("--config", type=Path, help="caminho do TOML (padrão: config/pipeline.toml)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="cria config local, .env e workspace")
    sub.add_parser("doctor", help="health check do ambiente")
    sub.add_parser("renderers", help="lista engines de renderização e plugins instalados")
    a = sub.add_parser("add", help="adiciona um episódio à pauta")
    a.add_argument("id"); a.add_argument("--titulo", required=True); a.add_argument("--tema", required=True)
    a.add_argument("--referencias", required=True, help="separe por ';'"); a.add_argument("--personagens")
    a.add_argument("--forcar", action="store_true", help="adiciona mesmo se o tema repetir")
    i = sub.add_parser("import-pauta", help="importa episódios de um CSV (id,titulo,tema,referencias,personagens)")
    i.add_argument("csv"); i.add_argument("--forcar", action="store_true", help="importa mesmo se o tema repetir")
    sub.add_parser("status", help="lista episódios, status e aprovação")
    r = sub.add_parser("run", help="executa o pipeline")
    r.add_argument("--episode", "-e"); r.add_argument("--until", help="para após esta etapa (ex.: STORYBOARD)")
    r.add_argument("--live", action="store_true", help="publica de verdade (exige aprovação); padrão é DRY_RUN")
    r.add_argument("--tts-live", action="store_true",
                   help="autoriza chamadas pagas de TTS (independente de --live; exige voz aprovada e teto de custo)")
    r.add_argument("--images-live", action="store_true",
                   help="autoriza geração paga de imagens Cloudflare (independente de --live e --tts-live; respeita limites)")
    r.add_argument("--image-scenes", type=_parse_image_scenes,
                   help="IDs das cenas; --until IMAGENS, NARRACAO ou RENDER (amostra isolada); padrão: todas")
    r.add_argument("--retry-charon-uncertain", metavar="REVIEWER",
                   help="autoriza UMA nova tentativa Charon gratuita após resultado incerto; quota anterior pode ter sido consumida")
    r.add_argument("--image-grant-id", help="ID de grant Cloudflare já aprovado por decisão assinada")
    r.add_argument("--publicar-em", help="agendamento ISO 8601 UTC, ex.: 2026-12-01T21:00:00Z")
    r.add_argument("--fake-llm", action="store_true", help="usa o LLM de demonstração (sem custo)")
    r.add_argument("--rebuild-storyboard", action="store_true", help="reconstrói somente o storyboard, preservando o roteiro")

    mm = sub.add_parser("multimodal", help="auditoria e revogação de autorizações multimodais")
    mm_sub = mm.add_subparsers(dest="action", required=True)
    mm_sub.add_parser("audit", help="resumo agregado de grants e reservas")
    mm_snapshot = mm_sub.add_parser("snapshot", help="exporta snapshot imutável de solicitação para assinatura offline")
    mm_snapshot.add_argument("--request-id", required=True)
    mm_snapshot.add_argument("--output", type=Path)
    mm_snapshot.add_argument("--overwrite", action="store_true")
    mm_signed = mm_sub.add_parser("apply-signed-decision", help="verifica e aplica decisão Ed25519 usando trust store administrado pelo host")
    mm_signed.add_argument("--request-id", required=True)
    mm_signed.add_argument("--envelope", type=Path, required=True)
    mm_signed.add_argument("--trust-store", type=Path, required=True)
    mm_grants = mm_sub.add_parser("grants", help="lista grants sem credenciais")
    mm_grants.add_argument("--limit", type=int, default=100)
    mm_grants.add_argument("--active-only", action="store_true")
    mm_reservations = mm_sub.add_parser("reservations", help="lista reservas e seus estados")
    mm_reservations.add_argument("--limit", type=int, default=100)
    mm_reservations.add_argument("--grant-id")
    mm_reservations.add_argument("--status", choices=[
        "RESERVED", "STARTED", "UNKNOWN", "SETTLED", "SETTLED_ESTIMATED", "RELEASED", "OVERRUN"
    ])
    mm_requests = mm_sub.add_parser("requests", help="lista solicitações de autorização")
    mm_requests.add_argument("--limit", type=int, default=100)
    mm_requests.add_argument("--status", choices=["PENDING", "APPROVED", "REJECTED", "EXPIRED"])
    mm_request = mm_sub.add_parser("request", help="solicita grant; não autoriza execução")
    mm_request.add_argument("--provider", required=True)
    mm_request.add_argument("--model", required=True)
    mm_request.add_argument("--capability", required=True)
    mm_request.add_argument("--operation", required=True)
    mm_request.add_argument("--max-cost", required=True, type=str)
    mm_request.add_argument("--currency", default="USD")
    mm_request.add_argument("--requested-by", required=True)
    mm_request.add_argument("--expires-at", required=True, help="ISO 8601 com fuso, ex.: 2026-12-20T00:00:00Z")
    mm_request.add_argument("--max-calls", type=int, default=1)
    mm_request.add_argument("--editorial-profile")
    mm_reject = mm_sub.add_parser("reject-request", help="rejeita solicitação com revisão independente")
    mm_reject.add_argument("--request-id", required=True)
    mm_reject.add_argument("--rejected-by", required=True)
    mm_reject.add_argument("--reason", required=True)
    mm_reject.add_argument("--confirm", action="store_true")
    mm_sub.add_parser("expire-requests", help="marca solicitações pendentes vencidas")
    mm_approve = mm_sub.add_parser("approve-request", help="bloqueado até existir prova autenticada de segundo revisor")
    mm_approve.add_argument("--request-id", required=True)
    mm_approve.add_argument("--approved-by", required=True)
    mm_approve.add_argument("--confirm", action="store_true")
    mm_revoke = mm_sub.add_parser("revoke", help="revoga imediatamente um grant")
    mm_revoke.add_argument("--grant-id", required=True)
    mm_revoke.add_argument("--confirm", action="store_true", help="confirma a revogação irreversível")

    art = sub.add_parser("review-art", help="inspeciona um storyboard local para revisão editorial")
    art.add_argument("storyboard", type=Path, help="arquivo storyboard.json")
    ap = sub.add_parser("approve", help="aprova roteiro+storyboard (revisão humana)")
    ap.add_argument("id"); ap.add_argument("--por", required=True); ap.add_argument("--nota")
    rj = sub.add_parser("reject", help="pede ajuste; o próximo run refaz o roteiro com o motivo")
    rj.add_argument("id"); rj.add_argument("--motivo", required=True); rj.add_argument("--por", default="revisor")
    ex = sub.add_parser("explain", help="mostra por que cada decisão foi tomada")
    ex.add_argument("id"); ex.add_argument("--timeline", action="store_true")
    rp = sub.add_parser("report", help="métricas das últimas execuções")
    rp.add_argument("--ultimos", type=int, default=10)
    tr = sub.add_parser("telegram-review", help="envia resumo do episódio para revisão no Telegram")
    tr.add_argument("id")
    sub.add_parser("telegram-poll", help="processa /aprovar e /ajustar recebidos (uma passada)")
    sub.add_parser("demo", help="demonstração ponta a ponta sem internet")

    comp = sub.add_parser("compliance", help="checklist de compliance editorial e de publicação")
    comp_sub = comp.add_subparsers(dest="action", required=True)
    ci = comp_sub.add_parser("init", help="cria checklist de revisão para um episódio")
    ci.add_argument("id")
    cs = comp_sub.add_parser("set", help="registra o resultado de um check com evidência")
    cs.add_argument("id"); cs.add_argument("--check", required=True, choices=list(compliance.CHECKS))
    cs.add_argument("--status", required=True, choices=["PASS","FAIL","NOT_APPLICABLE","NOT_RUN"])
    cs.add_argument("--evidence", required=True)
    ca = comp_sub.add_parser("approve", help="aprova checklist vinculando ao hash dos artefatos")
    ca.add_argument("id"); ca.add_argument("--por", required=True)
    cr = comp_sub.add_parser("status", help="mostra o estado do checklist")
    cr.add_argument("id")

    asset = sub.add_parser("assets", help="registro de procedência, licenças e hashes de mídia")
    asset_sub = asset.add_subparsers(dest="action", required=True)
    asset_sub.add_parser("init", help="cria o registro de ativos").add_argument("id")
    aa = asset_sub.add_parser("add", help="registra um ativo e seu direito de uso")
    aa.add_argument("id"); aa.add_argument("--file", required=True)
    aa.add_argument("--kind", required=True, choices=sorted(asset_registry.KINDS))
    aa.add_argument("--license", required=True); aa.add_argument("--evidence", required=True)
    aa.add_argument("--rights-status", required=True, choices=sorted(asset_registry.RIGHTS))
    aa.add_argument("--source-url"); aa.add_argument("--creator")
    aa.add_argument("--generated-by"); aa.add_argument("--model")
    ac = asset_sub.add_parser("check", help="valida arquivos, hashes e evidências")
    ac.add_argument("id")

    ev = sub.add_parser("evidence", help="empacota evidências de produção sem segredos")
    ev_sub = ev.add_subparsers(dest="action", required=True)
    evb = ev_sub.add_parser("bundle", help="gera ZIP com artefatos, hashes e eventos do episódio")
    evb.add_argument("id")
    evb.add_argument("--max-bytes", type=int, default=2_000_000_000)

    voice = sub.add_parser("voice", help="biblioteca de vozes e geração de amostras TTS")
    voice_sub = voice.add_subparsers(dest="action", required=True)
    voice_sub.add_parser("init", help="cria os 10 perfis de voz PT-BR")
    voice_sub.add_parser("list", help="lista os perfis disponíveis")
    charon = voice_sub.add_parser("inspect-charon", help="verifica os originais Charon em modo somente leitura")
    charon.add_argument("--library", type=Path, required=True, help="diretório que contém o perfil Charon")
    vb = voice_sub.add_parser("benchmark", help="planeja ou compara capturas locais sem síntese")
    vb.add_argument("--captures", type=Path)
    vb.add_argument("--output", type=Path)
    decision = voice_sub.add_parser("charon-decision", help="registra decisão na autoridade externa")
    decision.add_argument("decision", choices=("approve", "revoke"))
    decision.add_argument("--sha256", required=True)
    decision.add_argument("--reference", required=True)
    charon_status = voice_sub.add_parser(
        "charon-status", help="consulta o estado remoto de uma operação sem repetir o despacho"
    )
    charon_status.add_argument("operation_id")
    ledger = voice_sub.add_parser("capture-ledger", help="provisiona ou verifica o histórico de procedência")
    ledger.add_argument("operation", choices=("initialize", "adopt", "verify-restored"))
    ledger.add_argument("--reviewer", required=True)
    ledger.add_argument("--reference", required=True)
    ledger.add_argument("--history-sha256")
    recover = voice_sub.add_parser("recover-reservation", help="registra recuperação manual de reserva interrompida")
    recover.add_argument("run_id")
    recover.add_argument("--reviewer", required=True)
    vr = voice_sub.add_parser("reconcile", help="registra um comprovante TTS revisado localmente")
    vr.add_argument("--evidence", required=True, type=Path)
    vg = voice_sub.add_parser("generate", help="gera amostras com orçamento; padrão DRY_RUN")
    vg.add_argument("--profile", action="append", help="ID de perfil; pode repetir")
    vg.add_argument("--all-profiles", action="store_true")
    vg.add_argument("--providers", default="gemini,fish,elevenlabs")
    vg.add_argument("--max-cost-usd", type=float, default=5.0)
    vg.add_argument("--max-calls", type=int, default=30)
    vg.add_argument("--live", action="store_true", help="solicita LIVE; o transporte remoto permanece bloqueado")
    vbind = voice_sub.add_parser("bind", help="associa uma voz/modelo específico ao perfil")
    vbind.add_argument("--profile", required=True)
    vbind.add_argument("--provider", required=True, choices=tuple(voices.PROVIDERS))
    vbind.add_argument("--voice-id"); vbind.add_argument("--voice-name")
    vscore = voice_sub.add_parser("score", help="registra auditoria auditiva de uma amostra")
    vscore.add_argument("--profile", required=True); vscore.add_argument("--provider", required=True, choices=tuple(voices.PROVIDERS))
    vscore.add_argument("--naturalness", type=int, required=True); vscore.add_argument("--emotion", type=int, required=True)
    vscore.add_argument("--style-match", type=int, required=True); vscore.add_argument("--cleanliness", type=int, required=True)
    vscore.add_argument("--auditor", required=True); vscore.add_argument("--notes")
    vscore.add_argument("--source", type=Path, help="referencia.wav original, obrigatório para Charon, Fish e Google Cloud")
    vs = voice_sub.add_parser("select", help="seleciona amostra como referência após auditoria e revisão de direitos")
    vs.add_argument("--profile", required=True); vs.add_argument("--provider", required=True, choices=tuple(voices.PROVIDERS))
    vs.add_argument("--reviewer", required=True); vs.add_argument("--rights-evidence", default=""); vs.add_argument("--source", default=None, help="arquivo WAV/MP3 específico para selecionar")


    research = sub.add_parser("research", help="pesquisa documental, evidências e Knowledge Engine")
    research_sub = research.add_subparsers(dest="action", required=True)
    research_sub.add_parser("profiles", help="lista perfis editoriais e seus estados")
    rr = research_sub.add_parser("run", help="executa pesquisa web, ingestão, extração de claims e avaliação de evidências")
    rr.add_argument("--topic", required=True, help="tema da investigação")
    rr.add_argument("--profile", default="biblr-biblical", help="perfil editorial ativo")
    rr.add_argument("--max-queries", type=int, default=6)
    rr.add_argument("--results-per-query", type=int, default=4)
    rr.add_argument("--max-sources", type=int, default=12)
    rr.add_argument("--max-evidence-to-build", type=int, default=12)
    rr.add_argument("--max-claims", type=int, default=24)
    rr.add_argument("--max-assessments", type=int, default=48)
    rr.add_argument("--episode", help="ID do episódio para rastreabilidade e orçamento")
    rr.add_argument("--confirm-llm", action="store_true", help="confirma as chamadas de planejamento e Knowledge Builder")
    rr.add_argument("--confirm-network", action="store_true", help="confirma pesquisa e captura de páginas públicas")

    rd = research_sub.add_parser("discover", help="planeja buscas, consulta fontes web e ingere evidências")
    rd.add_argument("--topic", required=True, help="tema da investigação")
    rd.add_argument("--profile", default="biblr-biblical", help="perfil editorial ativo")
    rd.add_argument("--max-queries", type=int, default=6)
    rd.add_argument("--results-per-query", type=int, default=4)
    rd.add_argument("--max-sources", type=int, default=12)
    rd.add_argument("--episode", help="ID do episódio para rastreabilidade e orçamento")
    rd.add_argument("--confirm-llm", action="store_true", help="confirma uma chamada de planejamento ao LLM")
    rd.add_argument("--confirm-network", action="store_true", help="confirma pesquisa e captura de páginas públicas")

    ri = research_sub.add_parser("ingest", help="ingere um documento local autorizado")
    ri.add_argument("--root", type=Path, required=True, help="raiz autorizada dos documentos")
    ri.add_argument("--file", required=True, help="caminho relativo dentro da raiz autorizada")
    ri.add_argument("--profile", default="biblr-biblical", help="perfil editorial ativo (padrão: biblr-biblical)")

    rui = research_sub.add_parser(
        "ingest-url",
        help="captura uma URL pública específica com limites SSRF e ingere evidências sem LLM",
    )
    rui.add_argument("--url", required=True, help="URL pública HTTP(S) da fonte")
    rui.add_argument("--title", required=True, help="título bibliográfico da fonte")
    rui.add_argument("--profile", default="biblr-biblical", help="perfil editorial ativo")
    rui.add_argument("--author", help="autor da fonte, quando identificado")
    rui.add_argument("--organization", help="instituição/editora responsável")
    rui.add_argument("--published-at", help="data de publicação informada pela fonte")
    rui.add_argument("--confirm-network", action="store_true", help="confirma a captura HTTP(S) da URL indicada")

    rmanifest = research_sub.add_parser(
        "ingest-manifest",
        help="captura um manifesto JSON curado de URLs públicas, sem LLM e com falhas isoladas",
    )
    rmanifest.add_argument("--file", type=Path, required=True, help="manifesto JSON UTF-8")
    rmanifest.add_argument("--confirm-network", action="store_true", help="confirma as requisições às URLs explícitas do manifesto")
    rmanifest.add_argument("--output", type=Path, help="grava o relatório de captura em JSON")
    rmanifest.add_argument("--overwrite", action="store_true", help="permite substituir o relatório indicado em --output")

    rreview = research_sub.add_parser(
        "review-source",
        help="registra uma decisão humana append-only sobre a confiabilidade de uma fonte",
    )
    rreview.add_argument("--source-id", required=True, help="ID da fonte capturada")
    rreview.add_argument("--reviewer", required=True, help="identificação do revisor humano")
    rreview.add_argument(
        "--decision",
        required=True,
        choices=["VERIFIED", "REJECTED", "REVIEW_REQUIRED", "INACCESSIBLE"],
    )
    rreview.add_argument("--rationale", required=True, help="justificativa verificável da decisão")

    rstatus = research_sub.add_parser(
        "review-status",
        help="consulta a última revisão humana e verifica se o hash ainda corresponde à fonte",
    )
    rstatus.add_argument("--source-id", required=True, help="ID da fonte capturada")

    rclaim = research_sub.add_parser(
        "review-claim",
        help="registra decisão humana append-only sobre uma afirmação e suas evidências",
    )
    rclaim.add_argument("--claim-id", required=True, help="ID da afirmação extraída")
    rclaim.add_argument("--reviewer", required=True, help="identificação do revisor humano")
    rclaim.add_argument(
        "--decision",
        required=True,
        choices=["APPROVED", "REJECTED", "REVISION_REQUIRED"],
    )
    rclaim.add_argument("--rationale", required=True, help="justificativa verificável da decisão")

    cstatus = research_sub.add_parser(
        "claim-status",
        help="consulta a decisão humana e valida o hash da afirmação, citações e fontes",
    )
    cstatus.add_argument("--claim-id", required=True, help="ID da afirmação extraída")

    rqueue = research_sub.add_parser(
        "review-queue",
        help="gera pacote somente de leitura com fontes e afirmações pendentes/obsoletas de revisão humana",
    )
    rqueue.add_argument("--profile", default="biblr-biblical", help="perfil editorial")
    rqueue.add_argument("--limit", type=int, default=100, help="limite por tipo de registro (1–100)")
    rqueue.add_argument("--output", type=Path, help="grava pacote JSON para revisão offline")
    rs = research_sub.add_parser("search", help="busca evidências indexadas")
    rs.add_argument("query")
    rs.add_argument("--limit", type=int, default=10)
    rs.add_argument("--source-id")
    rs.add_argument("--profile", default="biblr-biblical", help="limita a busca ao perfil editorial")
    rs.add_argument(
        "--match", choices=["all", "any"], default="all",
        help="all: todas as palavras; any: qualquer palavra"
    )
    rs.add_argument("--expand", action="store_true", help="ativa expansão lexical controlada, sem LLM")
    rbench = research_sub.add_parser(
        "benchmark",
        help="avalia qualidade da recuperação documental",
    )
    rbench.add_argument(
        "--fixture",
        type=Path,
        default=Path("tests/fixtures/research_retrieval_benchmark_v1.json"),
        help="arquivo JSON com consultas e relevância esperada",
    )
    rbench.add_argument(
        "--output",
        type=Path,
        help="caminho opcional do relatório JSON",
    )
    rbench.add_argument("--expand", action="store_true", help="avalia busca com expansão lexical controlada")
    research_sub.add_parser("status", help="contagens do repositório de pesquisa")
    rc = research_sub.add_parser("claims", help="lista afirmações extraídas")
    rc.add_argument("--claim-type", choices=["FACT", "INTERPRETATION"])
    rc.add_argument("--source-id")
    rc.add_argument("--limit", type=int, default=50)
    rc.add_argument("--offset", type=int, default=0)
    rb = research_sub.add_parser("build", help="extrai claims e avalia suporte das evidências")
    rb.add_argument("--evidence", action="append", required=True,
                    help="ID de evidência; pode ser informado várias vezes")
    rb.add_argument("--episode", help="ID do episódio para rastreabilidade")
    rb.add_argument("--temperature", type=float, default=0.0)
    rb.add_argument("--profile", default="biblr-biblical", help="perfil editorial ativo das evidências")
    rb.add_argument("--confirm-llm", action="store_true",
                    help="confirma possível consumo do orçamento LLM configurado")
    rb.add_argument("--fake-llm", action="store_true",
                    help="usa o provedor fictício de demonstração, sem chamadas externas")


    editorial = sub.add_parser("editorial", help="avaliação editorial explicável; nunca aprova publicação")
    editorial_sub = editorial.add_subparsers(dest="action", required=True)
    editorial_evaluate = editorial_sub.add_parser(
        "evaluate", help="valida um relatório JSON por segmento e aplica gates não compensatórios"
    )
    editorial_evaluate.add_argument("--input", type=Path, required=True, help="documento JSON conforme biblr.editorial_evaluation.v2")
    editorial_evaluate.add_argument("--storyboard", type=Path, help="storyboard JSON opcional; exige avaliação mapeada por scene_id e cobertura integral")
    editorial_evaluate.add_argument("--output", type=Path, help="caminho opcional para relatório JSON")
    editorial_evaluate.add_argument("--overwrite", action="store_true", help="permite substituir somente o relatório de destino informado")

    visual_bible = sub.add_parser("visual-bible", help="valida Bíblia Visual versionada e continuidade por cena")
    visual_bible_sub = visual_bible.add_subparsers(dest="action", required=True)
    visual_bible_check = visual_bible_sub.add_parser("check", help="executa Quality Gate sem corrigir ou gerar mídia")
    visual_bible_check.add_argument("--input", type=Path, required=True, help="Bíblia Visual JSON conforme biblr.visual_bible.v1")
    visual_bible_check.add_argument("--storyboard", type=Path, help="storyboard JSON opcional para validar cobertura")
    visual_bible_check.add_argument("--output", type=Path, help="caminho opcional para relatório JSON")
    visual_bible_check.add_argument("--overwrite", action="store_true", help="permite substituir somente o relatório de destino indicado")
    continuity_audit = visual_bible_sub.add_parser("audit-continuity", help="detecta divergências declaradas entre entidades recorrentes; não inspeciona imagens")
    continuity_audit.add_argument("--input", type=Path, required=True, help="Bíblia Visual JSON")
    continuity_audit.add_argument("--output", type=Path, help="caminho opcional para relatório JSON")
    continuity_audit.add_argument("--overwrite", action="store_true", help="permite substituir somente o relatório indicado")

    localization_cmd = sub.add_parser("localization", help="contratos de localização multilíngue")
    localization_sub = localization_cmd.add_subparsers(dest="action", required=True)
    localization_sub.add_parser("languages", help="lista idiomas e códigos suportados")
    localization_plan = localization_sub.add_parser("plan", help="gera matriz de planejamento sem traduzir ou publicar")
    localization_plan.add_argument("--profile", default="biblr-biblical")
    localization_plan.add_argument("--episode", help="ID opcional do episódio")
    localization_plan.add_argument("--target", action="append", help="idioma de destino; pode repetir (padrão: en, es, zh-CN, ru)")

    memory = localization_sub.add_parser(
        "memory", help="memória de tradução exata registrada por revisor nomeado"
    )
    memory_sub = memory.add_subparsers(dest="memory_action", required=True)
    memory_add = memory_sub.add_parser("add", help="registra um par após revisão humana")
    memory_add.add_argument("--profile", default="biblr-biblical")
    memory_add.add_argument("--source-language", default="pt-BR")
    memory_add.add_argument("--target-language", required=True, choices=localization.TARGET_LANGUAGES)
    memory_add.add_argument("--source-text", required=True)
    memory_add.add_argument("--translated-text", required=True)
    memory_add.add_argument("--reviewer", required=True)
    memory_add.add_argument("--evidence", required=True)

    memory_lookup = memory_sub.add_parser("lookup", help="busca correspondência exata aprovada")
    memory_lookup.add_argument("--profile", default="biblr-biblical")
    memory_lookup.add_argument("--source-language", default="pt-BR")
    memory_lookup.add_argument("--target-language", required=True, choices=localization.TARGET_LANGUAGES)
    memory_lookup.add_argument("--source-text", required=True)

    memory_list = memory_sub.add_parser("list", help="lista pares registrados")
    memory_list.add_argument("--profile")
    memory_list.add_argument("--target-language", choices=localization.TARGET_LANGUAGES)
    memory_list.add_argument("--limit", type=int, default=100)

    topics = sub.add_parser("topics", help="Global Topic Intelligence: cruza Trends, Alerts e Research")
    topics_sub = topics.add_subparsers(dest="action", required=True)
    topics_report = topics_sub.add_parser("report", help="gera triagem consolidada sem rede ou LLM")
    topics_report.add_argument("--profile", default="biblr-biblical")
    topics_report.add_argument("--target-month", default="2027-01")
    topics_report.add_argument("--limit", type=int, default=10)
    topics_report.add_argument("--evidence-per-topic", type=int, default=5)

    alerts = sub.add_parser("alerts", help="Alert Intelligence: feeds RSS/Atom monitorados")
    alerts_sub = alerts.add_subparsers(dest="action", required=True)
    aa = alerts_sub.add_parser("add", help="registra URL RSS/Atom curada")
    aa.add_argument("--url", required=True); aa.add_argument("--label", required=True)
    aa.add_argument("--profile", default="biblr-biblical")
    alerts_sub.add_parser("list", help="lista feeds sem revelar URLs")
    ac = alerts_sub.add_parser("collect", help="coleta novas entradas")
    ac.add_argument("--feed-id", required=True); ac.add_argument("--confirm-network", action="store_true")
    ae = alerts_sub.add_parser("entries", help="lista sinais descobertos")
    ae.add_argument("--feed-id"); ae.add_argument("--limit", type=int, default=50)
    ai = alerts_sub.add_parser("import", help="captura artigo selecionado no Research Store")
    ai.add_argument("--entry-id", required=True); ai.add_argument("--confirm-network", action="store_true")

    trends = sub.add_parser("trends", help="Trend Intelligence: tendências e sazonalidade editorial")
    trends_sub = trends.add_subparsers(dest="action", required=True)
    tc = trends_sub.add_parser("collect", help="coleta tendências atuais do Google Trends RSS")
    tc.add_argument("--geo", action="append", help="país ISO-3166-1 alpha-2; pode repetir (padrão: BR, US, GB, CA, AU, IN, JP)")
    ti = trends_sub.add_parser("import-history", help="importa CSV histórico exportado do Google Trends")
    ti.add_argument("--file", type=Path, required=True)
    ti.add_argument("--geo", default="BR", help="país do histórico (padrão: BR)")
    trep = trends_sub.add_parser("report", help="gera ranking preliminar de oportunidades editoriais")
    trep.add_argument("--target-month", default="2027-01", help="mês-alvo YYYY-MM (padrão: 2027-01)")
    trep.add_argument("--limit", type=int, default=10)
    trep.add_argument("--output", type=Path)
    trends_sub.add_parser("status", help="mostra volume de coletas e histórico importado")

    bk = sub.add_parser("backup", help="backup, verificação e restauração segura do SQLite")
    bk_sub = bk.add_subparsers(dest="action", required=True)
    bk_sub.add_parser("create", help="cria backup consistente do banco SQLite")
    bk_sub.add_parser("list", help="lista manifestos de backup")
    bkv = bk_sub.add_parser("verify", help="verifica SHA-256 e integridade SQLite")
    bkv.add_argument("backup_id")
    bkr = bk_sub.add_parser("restore", help="restaura para um arquivo separado")
    bkr.add_argument("backup_id")
    bkr.add_argument("--to", type=Path, required=True, help="destino isolado da restauração")
    bkr.add_argument("--overwrite", action="store_true", help="permite substituir somente o destino informado; banco de origem é sempre protegido")
    bkp = bk_sub.add_parser("prune", help="aplica política segura de retenção")
    bkp.add_argument("--keep", type=int, default=10, help="modo legado: quantidade mínima de backups válidos a manter")
    bkp.add_argument("--policy", action="store_true", help="ativa retenção diária/semanal/mensal")
    bkp.add_argument("--daily-days", type=int, default=7)
    bkp.add_argument("--weekly-weeks", type=int, default=4)
    bkp.add_argument("--monthly-months", type=int, default=12)
    bkp.add_argument("--max-gb", type=float, default=5.0)
    bkp.add_argument("--apply", action="store_true", help="executa exclusões; padrão é simulação")

    args = p.parse_args(argv)
    if args.cmd == "editorial":
        if args.action == "evaluate":
            return cmd_editorial(args)
    if args.cmd == "visual-bible":
        if args.action == "check":
            return cmd_visual_bible(args)
        if args.action == "audit-continuity":
            return cmd_continuity_audit(args)
    if args.cmd == "review-art":
        return cmd_review_art(args)
    if args.cmd == "voice" and args.action == "inspect-charon":
        try:
            _print(voices.inspect_charon_reference(args.library))
            return 0
        except (ValueError, OSError) as exc:
            _print({"status": "FAIL", "reason": str(exc)})
            return 1
    cfg = load_config(args.config)
    if args.cmd == "multimodal":
        return cmd_multimodal(cfg, args)
    handlers = {"init": cmd_init, "doctor": cmd_doctor, "renderers": cmd_renderers, "add": cmd_add, "import-pauta": cmd_import,
                "status": cmd_status, "run": cmd_run, "approve": cmd_approve, "reject": cmd_reject,
                "explain": cmd_explain, "report": cmd_report, "telegram-review": cmd_tg_review,
                "telegram-poll": cmd_tg_poll, "demo": cmd_demo,
                "compliance": cmd_compliance, "voice": cmd_voice, "evidence": cmd_evidence, "assets": cmd_assets, "backup": cmd_backup, "research": cmd_research, "trends": cmd_trends, "alerts": cmd_alerts, "topics": cmd_topics, "localization": cmd_localization}
    return handlers[args.cmd](cfg, args)


if __name__ == "__main__":
    raise SystemExit(main())
