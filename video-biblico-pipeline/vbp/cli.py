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
from datetime import date, datetime, timezone

from . import registry_reporting

from . import __version__, approval, compliance, voices, evidence, asset_registry, backup, research_cli, research_benchmark, trend_intelligence, alert_intelligence, global_topic_intelligence, localization, translation_memory, source_ingestion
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
    if cfg.get_path("narracao.provedor") == "kokoro":
        from . import local_tts
        try:
            local_tts.prepare(local_tts.options(cfg))
            add("voz local Kokoro", "PASS")
        except local_tts.LocalVoiceUnavailable as exc:
            add("voz local Kokoro", "FAIL", str(exc))
    if cfg.get_path("imagens.provedor") == "cloudflare":
        for env in ("CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"):
            add(f"imagens: {env}", "PASS" if os.environ.get(env) else "FAIL", "definida" if os.environ.get(env) else "ausente no .env")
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


def _pipeline(cfg, args, demo: bool = False) -> Pipeline:
    providers = [FakeProvider(__import__("vbp.demo", fromlist=["responder"]).responder)] if demo or getattr(args, "fake_llm", False) else None
    return Pipeline(cfg, providers=providers, live=getattr(args, "live", False),
                    tts_live=getattr(args, "tts_live", False),
                    images_live=getattr(args, "images_live", False),
                    image_scene_ids=getattr(args, "image_scenes", None),
                    retry_charon=(args.retry_charon_scene, args.reviewer)
                    if getattr(args, "retry_charon_scene", None) else None)


def cmd_run(cfg, args) -> int:
    rebuild = getattr(args, "rebuild_storyboard", False)
    if rebuild and (not args.episode or (args.until and args.until.upper() != "STORYBOARD")
                    or args.live or args.tts_live or args.images_live or args.image_scenes
                    or args.publicar_em):
        print("--rebuild-storyboard exige --episode e aceita apenas a etapa STORYBOARD, sem opções de mídia ou publicação", file=sys.stderr)
        return 2
    if getattr(args, "retry_charon_scene", None) and (
            not args.episode or not args.reviewer or (args.until or "").upper() != "NARRACAO" or not args.tts_live
            or args.live or args.images_live or args.image_scenes or args.publicar_em or rebuild):
        print("--retry-charon-scene exige --episode, --reviewer, --until NARRACAO e --tts-live, sem imagens ou publicação", file=sys.stderr)
        return 2
    pipe = _pipeline(cfg, args)
    ids = [args.episode.upper()] if args.episode else [e["id"] for e in pipe.state.episodes()
                                                       if e["status"] not in ("PUBLICADO",)]
    rc = 0
    for ep_id in ids:
        summary = pipe.run(ep_id, until=args.until, publish_at=args.publicar_em, rebuild_storyboard=rebuild)
        print(f"\n{ep_id}: {summary['status']}  (run {summary['run_id']}, resumo em {pipe.obs.dir / 'run_summary.json'})")
        if summary["status"] == "CANCELLED":
            return 130
        if summary["status"] == "FAIL" or (rebuild and summary["status"] == "BLOCKED"):
            rc = 1
    return rc


def cmd_autopilot(cfg, args) -> int:
    """Run until interrupted (or once). Configuration is re-read on every pass."""
    import time
    from .autopilot import one_pass

    if not args.uma_vez and args.intervalo < 60:
        print("--intervalo deve ser de pelo menos 60 segundos", file=sys.stderr)
        return 2
    seen = None
    try:
        while True:
            state = _state(cfg)
            telegram = None
            if str(cfg.get_path("aprovacao.canal", "cli")).lower() == "telegram":
                telegram = _telegram(cfg)
                try:
                    for line in telegram.poll_once(state, cfg.workspace):
                        print(f"telegram: {line}", flush=True)
                except (OSError, RuntimeError, ValueError) as exc:
                    print(f"telegram indisponível nesta passada: {type(exc).__name__}", file=sys.stderr)
            results = one_pass(cfg, state, lambda: _pipeline(cfg, args),
                               notify=telegram.send if telegram else None,
                               only=args.episode.upper() if args.episode else None)
            if results != seen:
                for row in results or [{"episodio": "-", "situacao": "PAUTA_VAZIA", "detalhe": ""}]:
                    print(f"{row['episodio']}: {row['situacao']} {row['detalhe']}", flush=True)
                seen = results
            if args.uma_vez:
                return 1 if any(r["situacao"] in ("PARADO", "FAIL") for r in results) else 0
            time.sleep(args.intervalo)
            cfg = load_config(args.config)
    except KeyboardInterrupt:
        print("piloto automático encerrado; o que está pronto será reaproveitado")
        return 130


def cmd_approve(cfg, args) -> int:
    h = approval.approve(_state(cfg), args.id.upper(), cfg.workspace / "episodios" / args.id.upper(), args.por, args.nota or "")
    print(f"aprovado; conteúdo selado com sha256 {h[:16]}…")
    return 0


def cmd_title(cfg, args) -> int:
    from . import packaging
    ep_id = args.id.upper()
    try:
        title = packaging.choose(_state(cfg), ep_id, cfg.workspace / "episodios" / ep_id, args.opcao)
    except (ValueError, OSError) as exc:
        print(f"título não alterado: {exc}", file=sys.stderr)
        return 1
    print(f"título escolhido: {title}; falta aprovar o episódio")
    return 0


def cmd_episode_report(cfg, args) -> int:
    from . import episode_report
    if not args.id:
        result = episode_report.compare(cfg.workspace)
        _print(result)
        return 1 if result["status"] == "FAIL" else 0
    ep_id = args.id.upper()
    folder = cfg.workspace / "episodios" / ep_id
    if not (folder / "video.mp4").is_file():
        print("episódio sem vídeo renderizado", file=sys.stderr)
        return 1
    result = episode_report.write(ep_id, folder, cfg, _state(cfg))
    print(f"{ep_id}: {result['status']}; veja {folder / 'relatorio.md'}")
    return 1 if result["status"] == "FAIL" else 0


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
    if args.action == "setup-kokoro":
        from . import local_tts
        try:
            opts = local_tts.options(cfg)
            fetched = local_tts.install(opts["folder"])
            local_tts.prepare(opts)
        except (local_tts.LocalVoiceUnavailable, OSError) as exc:
            print(f"voz local indisponível: {exc}", file=sys.stderr)
            return 1
        print(f"voz local pronta em {opts['folder']} ({len(fetched)} arquivo(s) baixado(s)); {local_tts.LICENSE}")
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
            result = benchmark(cfg.voice_library, args.captures, args.output, case_id=getattr(args, "case", "documentary"))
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
    if args.action == "piper-synthesize":
        from . import local_piper_voice, piper_voice_registry
        try:
            registry_path = cfg.voice_library / "piper-registry.json"
            profile = piper_voice_registry._load(registry_path)["profiles"].get(args.profile)
            if not profile:
                raise ValueError("perfil Piper não cadastrado; execute voice bind --provider piper primeiro")
            if local_piper_voice.inspect_model(profile["model"]["model_path"]).as_dict() != profile["model"]:
                raise RuntimeError("modelo mudou; execute voice bind novamente")
            receipt = args.output.with_suffix(args.output.suffix + ".receipt.json")
            if receipt.exists() or receipt.is_symlink():
                raise FileExistsError("recibo Piper já existe; não será sobrescrito")
            result = local_piper_voice.synthesize_sample(
                profile["model"]["model_path"], args.text, args.output, timeout_seconds=args.timeout
            )
            payload = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(receipt, flags, 0o600)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(payload)
                    stream.flush()
                    os.fsync(stream.fileno())
            except Exception:
                receipt.unlink(missing_ok=True)
                raise
            _print({"synthesis": result, "receipt": str(receipt)})
            return 0
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"piper-synthesize: {exc}", file=sys.stderr)
            return 1
    if args.action == "bind":
        if args.provider == "piper":
            from . import piper_voice_registry
            if not args.model_path:
                raise ValueError("Piper exige --model-path apontando para o ONNX local")
            result = piper_voice_registry.bind_profile(
                cfg.voice_library / "piper-registry.json", args.profile, args.model_path
            )
        else:
            result = voices.bind_provider_voice(
                cfg.voice_library, args.profile, args.provider,
                voice_id=args.voice_id or "", voice_name=args.voice_name or "",
            )
        _print(result)
        return 0
    if args.action == "score":
        if args.provider == "piper":
            from . import piper_voice_registry
            if not args.source:
                raise ValueError("Piper exige --source com o WAV gerado localmente")
            scores = (args.naturalness, args.emotion, args.style_match, args.cleanliness)
            if any(isinstance(score, bool) or not 1 <= score <= 5 for score in scores):
                raise ValueError("cada dimensão do score Piper deve ser um inteiro entre 1 e 5")
            receipt_path = args.source.with_suffix(args.source.suffix + ".receipt.json")
            if receipt_path.is_symlink() or not receipt_path.is_file() or receipt_path.stat().st_size > 65_536:
                raise ValueError("recibo Piper ausente, não regular ou maior que 64 KiB")
            try:
                receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise ValueError("recibo Piper ilegível ou inválido") from exc
            if not isinstance(receipt, dict):
                raise ValueError("recibo Piper deve ser um objeto JSON")
            registry_path = cfg.voice_library / "piper-registry.json"
            piper_voice_registry.record_sample(registry_path, args.profile, args.source, receipt)
            average = round((args.naturalness + args.emotion + args.style_match + args.cleanliness) / 4)
            notes = json.dumps({
                "naturalness": args.naturalness, "emotion": args.emotion,
                "style_match": args.style_match, "cleanliness": args.cleanliness,
                "notes": args.notes or "",
            }, ensure_ascii=False)
            result = piper_voice_registry.record_human_review(
                registry_path, args.profile, score=average, reviewer=args.auditor, notes=notes
            )
        else:
            result = voices.score_sample(
                cfg.voice_library, args.profile, args.provider,
                naturalness=args.naturalness, emotion=args.emotion,
                style_match=args.style_match, cleanliness=args.cleanliness,
                reviewer=args.auditor, notes=args.notes or "", source_path=args.source,
            )
        _print(result)
        return 0
    if args.action == "select":
        if args.provider == "piper":
            from . import piper_voice_registry
            if not args.confirm_rights:
                raise ValueError("Piper exige --confirm-rights após conferir a licença e a evidência")
            if not args.rights_evidence.strip():
                raise ValueError("Piper exige --rights-evidence com referência verificável")
            registry_path = cfg.voice_library / "piper-registry.json"
            current_profile = piper_voice_registry._load(registry_path)["profiles"].get(args.profile)
            if not current_profile:
                raise ValueError("perfil Piper não cadastrado")
            current_evidence = current_profile.get("rights", {}).get("evidence_ref")
            if current_evidence != args.rights_evidence.strip():
                piper_voice_registry.record_rights_evidence(
                    registry_path, args.profile, rights_confirmed=True, evidence_ref=args.rights_evidence
                )
                raise ValueError(
                    "evidência de direitos registrada ou alterada; a avaliação foi invalidada. "
                    "Escute e execute voice score novamente antes de selecionar"
                )
            result = piper_voice_registry.select_profile(
                registry_path, args.profile, approved_by=args.reviewer
            )
            _print(result)
            return 0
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


def cmd_sources(cfg, args) -> int:
    """Run governed read-only collectors; network access requires per-run confirmation."""
    try:
        state = _state(cfg)
        if args.action == "status":
            _print(source_ingestion.status(state, limit=args.limit))
            return 0
        if args.action == "readiness":
            _print(source_ingestion.readiness(
                state, args.registry, as_of=date.fromisoformat(args.as_of), limit=args.limit,
            ))
            return 4
        if args.action == "collect":
            if not args.confirm_network:
                raise ValueError("source collection requires --confirm-network")
            pages = []
            for raw in args.wiki_page or []:
                project, separator, article = raw.partition(":")
                if not separator or not project.strip() or not article.strip():
                    raise ValueError("--wiki-page must use project:article")
                pages.append({"project": project.strip(), "article": article.strip()})
            result = source_ingestion.collect(
                state,
                sources=args.source,
                geos=args.geo,
                gdelt_queries=args.gdelt_query,
                gdelt_locale=args.gdelt_locale,
                gdelt_source_country=args.gdelt_source_country,
                wiki_pages=pages,
                window_days=args.window_days,
                network_authorized=True,
            )
            _print(result)
            return {"ok": 0, "partial": 3, "error": 1, "skipped": 0}[result["status"]]
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"sources: {type(exc).__name__}: {str(exc)[:200]}", file=sys.stderr)
        return 2
    return 2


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
        manifest_path = getattr(args, "registry_manifest", None)
        observations_path = getattr(args, "registry_observations", None)
        if observations_path and not manifest_path:
            raise ValueError("--registry-observations exige --registry-manifest")
        readiness = None
        if manifest_path:
            manifest = registry_reporting.load_registry_manifest(manifest_path)
            observations, digest = (registry_reporting.load_observations(observations_path)
                                    if observations_path else ((), None))
            readiness = registry_reporting.build_registry_readiness(
                manifest, observations, observations_sha256=digest,
                as_of=datetime.now(timezone.utc).date(),
            )
        state = _state(cfg)
        store = research_cli.ResearchStore(state)
        result = global_topic_intelligence.build_report(
            state, store, editorial_profile_id=args.profile,
            target_month=args.target_month, limit=args.limit,
            evidence_per_topic=args.evidence_per_topic,
        )
        if readiness is not None:
            _print({
                "report_version": 2,
                "status": readiness["status"],
                "registry_readiness": readiness,
                "legacy_triage_not_governed": result,
                "opportunity_score": None,
                "ranking_authorized": False,
            })
            return 4  # Metadata readiness never authorizes the ranking.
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
    a.add_argument("--referencias", default="", help="separe por ';'; vazio em ficção"); a.add_argument("--personagens")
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
    r.add_argument("--retry-charon-scene", type=int, metavar="CENA",
                   help="autoriza UMA nova tentativa da Charon gratuita numa cena com resultado incerto")
    r.add_argument("--reviewer", help="revisor da autorização Charon vigente, exigido por --retry-charon-scene")
    r.add_argument("--image-scenes", type=_parse_image_scenes,
                   help="IDs das cenas a processar, separados por vírgula (ex.: 1,8,10); padrão: todas")
    r.add_argument("--publicar-em", help="agendamento ISO 8601 UTC, ex.: 2026-12-01T21:00:00Z")
    r.add_argument("--fake-llm", action="store_true", help="usa o LLM de demonstração (sem custo)")
    r.add_argument("--rebuild-storyboard", action="store_true", help="reconstrói somente o storyboard, preservando o roteiro")
    auto = sub.add_parser("autopilot", help="produz sozinho: retoma cada episódio, espera seu OK e para no vídeo pronto")
    auto.add_argument("--uma-vez", action="store_true", help="faz uma passada e sai (para o Agendador de Tarefas)")
    auto.add_argument("--intervalo", type=int, default=300, help="segundos entre passadas (mínimo 60)")
    auto.add_argument("--episode", "-e", help="limita a um episódio")
    auto.add_argument("--images-live", action="store_true", help="autoriza imagens Cloudflare dentro dos limites configurados")
    auto.add_argument("--tts-live", action="store_true", help="autoriza TTS remoto; as travas do Voice Lab continuam valendo")
    auto.add_argument("--fake-llm", action="store_true", help="usa o LLM de demonstração (sem custo)")
    art = sub.add_parser("review-art", help="inspeciona um storyboard local para revisão editorial")
    art.add_argument("storyboard", type=Path, help="arquivo storyboard.json")
    ap = sub.add_parser("approve", help="aprova roteiro+storyboard (revisão humana)")
    ap.add_argument("id"); ap.add_argument("--por", required=True); ap.add_argument("--nota")
    rj = sub.add_parser("reject", help="pede ajuste; o próximo run refaz o roteiro com o motivo")
    rj.add_argument("id"); rj.add_argument("--motivo", required=True); rj.add_argument("--por", default="revisor")
    ti = sub.add_parser("title", help="troca o título por uma das opções propostas, antes da aprovação")
    ti.add_argument("id"); ti.add_argument("--opcao", type=int, required=True)
    er = sub.add_parser("episode-report", help="refaz o relatório de um vídeo; sem ID, compara a repetibilidade entre episódios")
    er.add_argument("id", nargs="?")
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
    voice_sub.add_parser("setup-kokoro", help="baixa e verifica a voz local gratuita (cerca de 354 MB)")
    charon = voice_sub.add_parser("inspect-charon", help="verifica os originais Charon em modo somente leitura")
    charon.add_argument("--library", type=Path, required=True, help="diretório que contém o perfil Charon")
    vb = voice_sub.add_parser("benchmark", help="planeja ou compara capturas locais sem síntese")
    vb.add_argument("--case", choices=("documentary", "suspense", "warmth", "instruction"), default="documentary")
    vb.add_argument("--captures", type=Path)
    vb.add_argument("--output", type=Path)
    ar = voice_sub.add_parser("audio-review", help="avalia tratamento local experimental sem síntese")
    ar.add_argument("--source", type=Path, required=True)
    ar.add_argument("--output", type=Path, required=True)
    ar.add_argument("--case", choices=("documentary", "suspense", "warmth", "instruction"), default="documentary")
    ar.add_argument("--limiter-dbfs", type=float)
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
    piper_choices = tuple(voices.PROVIDERS) + ("piper",)
    vbind = voice_sub.add_parser("bind", help="associa uma voz/modelo específico ao perfil")
    vbind.add_argument("--profile", required=True)
    vbind.add_argument("--provider", required=True, choices=piper_choices)
    vbind.add_argument("--voice-id"); vbind.add_argument("--voice-name")
    vbind.add_argument("--model-path", type=Path, help="modelo ONNX local obrigatório para Piper")
    vscore = voice_sub.add_parser("score", help="registra auditoria auditiva de uma amostra")
    vscore.add_argument("--profile", required=True); vscore.add_argument("--provider", required=True, choices=piper_choices)
    vscore.add_argument("--naturalness", type=int, required=True); vscore.add_argument("--emotion", type=int, required=True)
    vscore.add_argument("--style-match", type=int, required=True); vscore.add_argument("--cleanliness", type=int, required=True)
    vscore.add_argument("--auditor", required=True); vscore.add_argument("--notes")
    vscore.add_argument("--source", type=Path, help="WAV de amostra; obrigatório para Piper, Charon, Fish e Google Cloud")
    vs = voice_sub.add_parser("select", help="seleciona amostra como referência após auditoria e revisão de direitos")
    vs.add_argument("--profile", required=True); vs.add_argument("--provider", required=True, choices=piper_choices)
    vs.add_argument("--reviewer", required=True); vs.add_argument("--rights-evidence", default=""); vs.add_argument("--source", default=None, help="arquivo WAV/MP3 específico para selecionar")
    vs.add_argument("--confirm-rights", action="store_true", help="confirmação humana explícita dos direitos; obrigatório para Piper")
    ps = voice_sub.add_parser("piper-synthesize", help="gera amostra Piper local sem rede ou custo de API")
    ps.add_argument("--profile", required=True); ps.add_argument("--text", required=True)
    ps.add_argument("--output", type=Path, required=True)
    ps.add_argument("--timeout", type=int, default=300)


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
    topics_report.add_argument("--registry-manifest", type=Path, help="manifesto local de fontes e tópicos (schema v1)")
    topics_report.add_argument("--registry-observations", type=Path, help="observações locais com proveniência (schema v1)")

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

    sources = sub.add_parser("sources", help="coleta multifuente governada e consulta a prontidão das observações")
    sources_sub = sources.add_subparsers(dest="action", required=True)
    sc = sources_sub.add_parser("collect", help="executa coletores somente leitura; exige confirmação de rede")
    sc.add_argument("--source", action="append", choices=source_ingestion.SOURCE_IDS, required=True)
    sc.add_argument("--geo", action="append", help="mercado Google Trends com locale curado; padrão BR, US, GB, CA, AU, IN e JP; opções adicionais ES, MX, CN e RU")
    sc.add_argument("--gdelt-query", action="append", help="consulta GDELT; máximo 5")
    sc.add_argument("--gdelt-locale", default="en", choices=sorted(source_ingestion.LOCALES))
    sc.add_argument("--gdelt-source-country", choices=sorted(source_ingestion.GDELT_SOURCE_COUNTRIES), help="filtra país de origem do veículo de imprensa; não é país da audiência")
    sc.add_argument("--wiki-page", action="append", help="página Wikimedia no formato project:article; máximo 10")
    sc.add_argument("--window-days", type=int, default=14, help="janela fechada UTC de 8 a 90 dias")
    sc.add_argument("--confirm-network", action="store_true", help="confirma esta execução de consultas públicas somente leitura")
    ss = sources_sub.add_parser("status", help="mostra histórico de coletas e observações")
    ss.add_argument("--limit", type=int, default=30)
    sr = sources_sub.add_parser("readiness", help="avalia observações pelo SourceRegistry/CanonicalTopicRegistry existentes; nunca autoriza ranking")
    sr.add_argument("--registry", type=Path, required=True, help="manifesto de fontes e tópicos JSON")
    sr.add_argument("--as-of", required=True, help="data de avaliação YYYY-MM-DD")
    sr.add_argument("--limit", type=int, default=500)

    sp = sources_sub.add_parser("pilot-plan", help="plano Brasil e replay de fixtures, sem rede ou SQLite")
    sp.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD; exclui o próprio dia")
    sp.add_argument("--replay-dir", type=Path, help="diretório local de fixtures nomeadas pelo plano")

    spp = sources_sub.add_parser("pilot-preflight", help="prepara revisão do piloto Wikimedia/Crossref, offline")
    spp.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    spp.add_argument("--review", type=Path, help="revisão local, previamente aprovada fora desta CLI")
    spp.add_argument("--review-sha256", help="hash obtido separadamente da revisão confiável")

    spr = sources_sub.add_parser("pilot-run", help="rodada única Wikimedia/Crossref com revisão e confirmação")
    spr.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD do plano revisado")
    spr.add_argument("--review", type=Path, required=True, help="revisão local previamente aprovada")
    spr.add_argument("--review-sha256", required=True, help="hash obtido do revisor confiável")
    spr.add_argument("--confirm-network", action="store_true", help="confirma uma rodada pública sem credenciais")

    spd = sources_sub.add_parser("pilot-doctor", help="diagnóstico local da rodada, sem rede ou criação de State")
    spd.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD do plano")
    spd.add_argument("--review", type=Path, help="revisão local previamente aprovada")
    spd.add_argument("--review-sha256", help="hash obtido do revisor confiável")
    spy = sources_sub.add_parser("pilot-receipt", help="verifica evidências e ledger efetivamente gravados, offline")
    spy.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD do plano executado")

    sprv = sources_sub.add_parser("pilot-opportunities", help="diagnóstico editorial do recibo existente, offline")
    sprv.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD do plano executado")
    sprv.add_argument("--registry", type=Path, help="manifesto de aliases curados, opcional")
    sprv.add_argument("--topic", help="tema livre para avaliação, opcional")
    sprv.add_argument("--locale", help="idioma do tema proposto; padrão pt-BR")

    mt = sources_sub.add_parser("market-opportunities", help="descoberta offline em tendências guardadas")
    mt.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    mt.add_argument("--country", action="append", help="até dois mercados; padrão BR, US")
    mt.add_argument("--registry", type=Path, help="manifesto de aliases curados")
    mt.add_argument("--topic", help="tema livre proposto pelo owner")
    mt.add_argument("--locale", help="idioma do tema proposto; padrão pt-BR")
    mt.add_argument("--limit", type=int, default=20, help="até 50 cartões")
    mt.add_argument("--lookback-days", type=int, default=14,
                    help="janela descritiva UTC de 1 a 30 dias (padrão 14)")
    mt.add_argument("--include-historical", action="store_true",
                    help="inclui candidatos de snapshots válidos anteriores, sem ranking")
    mt.add_argument("--observations", type=Path, action="append", help="bundle local v1; repetir até 4 vezes (metadata only)")
    mt.add_argument("--pilot-as-of", help="dia UTC do plano original do piloto; opt-in, sem novas consultas")
    mt.add_argument("--pilot-db", type=Path, help="SQLite existente do piloto, opcional (padrão: State configurado)")

    country = sources_sub.add_parser("country-discovery", help="planeja/reproduz descoberta Wikimedia por país, offline")
    country.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    country.add_argument("--country", action="append", help="até dois países; padrão BR, US")
    country.add_argument("--replay-dir", type=Path, help="diretório local de fixtures")
    country.add_argument("--captured-at", help="timestamp declarado da captura com fuso")
    country.add_argument("--registry", type=Path, help="manifesto de aliases curados (opcional no replay)")
    country.add_argument("--candidate-matrix", action="store_true", help="compara páginas e países do replay, sem ranking editorial")

    opp = sources_sub.add_parser("country-opportunities", help="parecer editorial offline para descoberta e tema livre")
    opp.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    opp.add_argument("--country", action="append", help="até dois países; padrão BR, US")
    opp.add_argument("--replay-dir", type=Path, required=True, help="diretório local de fixtures")
    opp.add_argument("--captured-at", required=True, help="timestamp declarado da captura com fuso")
    opp.add_argument("--registry", type=Path, help="manifesto de aliases curados")
    opp.add_argument("--topic", help="tema livre proposto pelo owner")
    opp.add_argument("--locale", help="idioma do tema proposto; padrão pt-BR")
    opp.add_argument("--limit", type=int, default=20, help="até 50 cartões de pesquisa")
    opp.add_argument("--offset", type=int, default=0, help="posição inicial dos candidatos não ranqueados")
    opp.add_argument("--observations", type=Path, action="append", help="bundle local v1; repetir até 4 vezes (metadata only)")
    opp.add_argument("--pilot-db", type=Path, help="SQLite existente da rodada de piloto, somente leitura")
    opp.add_argument("--pilot-as-of", help="data UTC do plano original do piloto YYYY-MM-DD")

    cloud = sources_sub.add_parser("country-cloud-plan", help="pré-planejamento offline de piloto geográfico em nuvem privada")
    cloud.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    cloud.add_argument("--country", action="append", help="até dois países; padrão BR, US")

    rehearse = sources_sub.add_parser("country-cloud-rehearse", help="ensaio sintético offline de recuperação")
    rehearse.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    rehearse.add_argument("--country", action="append", help="até dois países; padrão BR, US")

    rss_review = sources_sub.add_parser("rss-capture-review", help="replay isolado de exportação RSS privada")
    rss_review.add_argument("--as-of", required=True, help="data UTC YYYY-MM-DD")
    rss_review.add_argument("--manifest", required=True, type=Path)
    rss_review.add_argument("--manifest-sha256", required=True)
    rss_review.add_argument("--hex-rows", type=Path, help="resultado JSON de consulta, não SQL executável")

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
    if args.cmd == "voice" and args.action == "audio-review":
        from .audio_integrated_review import run_audio_review
        from subprocess import SubprocessError
        try:
            result = run_audio_review(args.source, args.output, case_id=args.case,
                                      limiter_dbfs=args.limiter_dbfs)
            _print(result)
            return 0 if result["gate"]["status"] == "READY_FOR_HUMAN_REVIEW" else 3
        except (ValueError, OSError, SubprocessError) as exc:
            _print({"status": "FAIL", "reason": str(exc)})
            return 1
    if args.cmd == "voice" and args.action == "inspect-charon":
        try:
            _print(voices.inspect_charon_reference(args.library))
            return 0
        except (ValueError, OSError) as exc:
            _print({"status": "FAIL", "reason": str(exc)})
            return 1
    if args.cmd == "sources" and args.action == "pilot-plan":
        from . import source_pilot

        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            if args.replay_dir is None:
                _print(source_pilot.build_plan(as_of).report())
                return 0
            result = source_pilot.replay(as_of, args.replay_dir)
            _print(result)
            return 0 if result["status"] == "PASS" else 3
        except (OSError, ValueError) as exc:
            print(f"sources pilot-plan: {str(exc)[:160]}", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "pilot-preflight":
        from . import source_pilot_preflight

        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            if (args.review is None) != (args.review_sha256 is None):
                raise ValueError("--review and --review-sha256 must be supplied together")
            result = (source_pilot_preflight.prepare(as_of) if args.review is None
                      else source_pilot_preflight.validate_file(
                          args.review, expected_sha256=args.review_sha256,
                          as_of=as_of, now=datetime.now(timezone.utc)))
            _print(result)
            return 0
        except (OSError, ValueError) as exc:
            print("sources pilot-preflight: invalid date or review evidence", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action in ("pilot-doctor", "pilot-receipt"):
        from . import source_pilot_diagnostics

        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            cfg = load_config(args.config)
            db_path = cfg.workspace / "estado.sqlite3"
            if args.action == "pilot-doctor":
                result = source_pilot_diagnostics.diagnose(
                    as_of, db_path=db_path, now=datetime.now(timezone.utc),
                    review_path=args.review, review_sha256=args.review_sha256)
                _print(result)
                return 0 if result["status"] == "LOCAL_CHECKS_PASS" else 3
            result = source_pilot_diagnostics.verify_receipt(as_of, db_path=db_path)
            _print(result)
            return 0 if result["status"] == "RECEIPT_PASS" else 3
        except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, OverflowError):
            print("sources pilot-diagnostic: invalid or unreadable local evidence; no network request", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "pilot-opportunities":
        from . import country_opportunities
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            manifest = registry_reporting.load_registry_manifest(args.registry) if args.registry else None
            cfg = load_config(args.config)
            report = country_opportunities.pilot_briefs(
                as_of, db_path=cfg.workspace / "estado.sqlite3", manifest=manifest,
                topic=args.topic, locale=args.locale)
            _print(report)
            return 0 if report["receipt_status"] == "RECEIPT_PASS" else 3
        except (OSError, ValueError, OverflowError, TypeError, sqlite3.Error, KeyError):
            print("sources pilot-opportunities: invalid or unreadable local receipt; no network request",
                  file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "market-opportunities":
        from . import market_opportunities
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            manifest = registry_reporting.load_registry_manifest(args.registry) if args.registry else None
            cfg = load_config(args.config)
            pilot_as_of = date.fromisoformat(args.pilot_as_of) if args.pilot_as_of is not None else None
            if pilot_as_of is not None and pilot_as_of.isoformat() != args.pilot_as_of:
                raise ValueError("--pilot-as-of must use YYYY-MM-DD")
            report = market_opportunities.review(
                as_of, args.country or ["BR", "US"], db_path=cfg.workspace / "estado.sqlite3",
                manifest=manifest, topic=args.topic, locale=args.locale, limit=args.limit,
                lookback_days=args.lookback_days, include_historical=args.include_historical,
                observations_path=args.observations,
                pilot_db=args.pilot_db, pilot_as_of=pilot_as_of)
            _print(report)
            return 0 if all(m["status"] == "SNAPSHOT_AVAILABLE" for m in report["markets"]) else 3
        except (OSError, ValueError, OverflowError, TypeError, sqlite3.Error, KeyError):
            print("sources market-opportunities: invalid or unreadable existing State; no network request",
                  file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "pilot-run":
        from . import source_pilot_run

        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            review_bytes = source_pilot_run.read_review(args.review)
            source_pilot_run.validate_operator_review(
                review_bytes, trusted_review_sha256=args.review_sha256, as_of=as_of,
                now=datetime.now(timezone.utc), confirm_network=args.confirm_network)
            source_pilot_run.require_credential_free_egress()
            cfg = load_config(args.config)
            result = source_pilot_run.run_operator_round(
                _state(cfg), as_of=as_of, review_bytes=review_bytes,
                trusted_review_sha256=args.review_sha256, confirm_network=args.confirm_network)
            _print(result)
            return 0 if result["status"] == "PASS" else 3
        except (OSError, ValueError, sqlite3.Error, OverflowError):
            print("sources pilot-run: blocked or incomplete; preserve local pilot ledger", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "country-discovery":
        from . import wikimedia_country_discovery as country_discovery

        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            countries = args.country or country_discovery.DEFAULT_COUNTRIES
            if args.replay_dir is None:
                if args.captured_at is not None or args.registry is not None or args.candidate_matrix:
                    raise ValueError("capture, registry and candidate matrix require replay")
                _print(country_discovery.plan(as_of, countries))
                return 0
            if args.captured_at is None:
                raise ValueError("replay requires claimed capture timestamp")
            manifest = registry_reporting.load_registry_manifest(args.registry) if args.registry else None
            result = country_discovery.replay(as_of, countries, args.replay_dir,
                captured_at=datetime.fromisoformat(args.captured_at),
                registry=manifest.topics if manifest else None,
                registry_sha256=manifest.sha256 if manifest else None,
                include_candidate_matrix=args.candidate_matrix)
            _print(result)
            return 0 if result["status"] == "PASS" else 3
        except (OSError, ValueError, OverflowError, TypeError):
            print("sources country-discovery: invalid plan or local replay request", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "country-opportunities":
        from . import country_opportunities
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            manifest = registry_reporting.load_registry_manifest(args.registry) if args.registry else None
            pilot_as_of = date.fromisoformat(args.pilot_as_of) if args.pilot_as_of else None
            if pilot_as_of is not None and pilot_as_of.isoformat() != args.pilot_as_of:
                raise ValueError("--pilot-as-of must use YYYY-MM-DD")
            report = country_opportunities.replay_briefs(
                as_of, args.country or country_opportunities.geo.DEFAULT_COUNTRIES,
                args.replay_dir, captured_at=datetime.fromisoformat(args.captured_at),
                manifest=manifest, topic=args.topic, locale=args.locale,
                limit=args.limit, offset=args.offset, observations_path=args.observations,
                pilot_db=args.pilot_db, pilot_as_of=pilot_as_of)
            _print(report)
            return 0 if report["replay_status"] == "PASS" else 3
        except (OSError, ValueError, OverflowError, TypeError, sqlite3.Error, KeyError):
            print("sources country-opportunities: invalid local brief request", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "country-cloud-plan":
        from . import country_cloud_preflight
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            countries = args.country or country_cloud_preflight.geo.DEFAULT_COUNTRIES
            _print(country_cloud_preflight.prepare(as_of, countries))
            return 0
        except (ValueError, OverflowError, TypeError):
            print("sources country-cloud-plan: invalid geographic proposal", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "country-cloud-rehearse":
        from . import country_cloud_rehearsal, backup
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("--as-of must use YYYY-MM-DD")
            countries = args.country or country_cloud_rehearsal.geo.DEFAULT_COUNTRIES
            _print(country_cloud_rehearsal.rehearse(as_of, countries))
            return 0
        except (ValueError, OSError, OverflowError, TypeError, sqlite3.Error, backup.BackupError):
            print("sources country-cloud-rehearse: offline recovery rehearsal failed", file=sys.stderr)
            return 2
    if args.cmd == "sources" and args.action == "rss-capture-review":
        from . import rss_capture_review
        try:
            as_of = date.fromisoformat(args.as_of)
            if as_of.isoformat() != args.as_of:
                raise ValueError("require YYYY-MM-DD")
            _print(rss_capture_review.review(args.manifest, args.manifest_sha256, as_of,
                                             hex_rows=args.hex_rows))
            return 0
        except (OSError, ValueError, OverflowError, TypeError, sqlite3.Error, KeyError):
            print("sources rss-capture-review: invalid local capture export; no network request", file=sys.stderr)
            return 2
    cfg = load_config(args.config)
    handlers = {"init": cmd_init, "doctor": cmd_doctor, "renderers": cmd_renderers, "add": cmd_add, "import-pauta": cmd_import,
                "status": cmd_status, "run": cmd_run, "approve": cmd_approve, "title": cmd_title, "episode-report": cmd_episode_report, "autopilot": cmd_autopilot, "reject": cmd_reject,
                "explain": cmd_explain, "report": cmd_report, "telegram-review": cmd_tg_review,
                "telegram-poll": cmd_tg_poll, "demo": cmd_demo,
                "compliance": cmd_compliance, "voice": cmd_voice, "evidence": cmd_evidence, "assets": cmd_assets, "backup": cmd_backup, "research": cmd_research, "trends": cmd_trends, "alerts": cmd_alerts, "sources": cmd_sources, "topics": cmd_topics, "localization": cmd_localization}
    return handlers[args.cmd](cfg, args)


if __name__ == "__main__":
    raise SystemExit(main())
