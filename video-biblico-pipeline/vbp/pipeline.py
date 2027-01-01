"""Orquestrador: executa as etapas de um episódio com estado, idempotência, orçamento e observabilidade.

PAUTA → ROTEIRO → STORYBOARD → [gate humano] → IMAGENS → NARRACAO → RENDER → PUBLICACAO

Cada etapa:
- calcula o hash das entradas; se o artefato existe com o mesmo hash → SKIPPED (não refaz nem paga de novo);
- roda dentro de obs.span() (duração, status, motivo, run_id);
- grava <artefato>.explain.json com as decisões;
- respeita o orçamento (BudgetExceeded → BLOCKED com diagnóstico).
"""
from __future__ import annotations

import errno
import json
import re
import tempfile
from contextlib import ExitStack
from pathlib import Path

from . import approval, autonomy, media, packaging, publish, retention, script as script_mod, story_facts, storyboard as sb_mod
from .budget import Budget, BudgetExceeded
from .config import ROOT, Config
from .ptbr import unknown_words
from .llm import LLMClient, LLMError, Provider, build_providers
from .obs import Observer, StageResult
from .state import State, sha256_text
from .local_files import lock_episode
from .renderers import RenderRequest, load_renderer
from .compute_runtime import ComputeRuntime
from .host_utilization import sample_host_utilization
from .policy import ActionRequest, DecisionStatus, PolicyEngine, RiskClass, ToolRegistry, ToolSpec

STORYBOARD_RULES_VERSION = "8"  # invalida storyboards sem classificação visual híbrida


class Pipeline:
    def __init__(self, cfg: Config, providers: list[Provider] | None = None, live: bool = False, echo: bool = True,
                 tts_live: bool = False, images_live: bool = False,
                 image_scene_ids: list[int] | None = None,
                 retry_charon: tuple[int, str] | None = None):
        self.cfg = cfg
        profile = cfg.get_path("compute.profile", None)
        self.compute_runtime = ComputeRuntime(profile) if profile is not None else None
        admission_enabled = cfg.get_path("compute.resource_admission", False)
        if type(admission_enabled) is not bool or (admission_enabled and self.compute_runtime is None):
            raise ValueError("compute.resource_admission requires a boolean and an explicit compute.profile")
        self.live = live
        self.tts_live = tts_live
        self.images_live = images_live
        self.image_scene_ids = image_scene_ids
        self.retry_charon = retry_charon  # (cena, revisor): uma nova tentativa após resultado incerto
        self.ws = cfg.workspace
        self.ws.mkdir(parents=True, exist_ok=True)
        self.state = State(self.ws / "estado.sqlite3")
        self.obs = Observer(self.ws / "runs", mode="LIVE" if live else "DRY_RUN", echo=echo)
        self.obs.sinks.append(self.state.append_event)
        self.budget = Budget.from_config(cfg)
        self._providers = providers
        self._llm: LLMClient | None = None
        self.policy = PolicyEngine(ToolRegistry([
            ToolSpec("youtube.publish", "1", RiskClass.EXTERNAL_SIDE_EFFECT,
                     frozenset({"youtube.publish"}), approval_required=True),
        ]))

    # ------------------------------------------------------------ utilidades
    @property
    def llm(self) -> LLMClient:
        if self._llm is None:
            provs = self._providers if self._providers is not None else build_providers(self.cfg)
            self._llm = LLMClient(provs, self.state, self.obs, self.budget)
        return self._llm

    def ep_dir(self, ep_id: str) -> Path:
        return self.ws / "episodios" / ep_id

    def _prompt_files_hash(self, *names: str) -> str:
        return sha256_text(*[(ROOT / "prompts" / n).read_text(encoding="utf-8") for n in names])

    def _cfg_hash(self, *paths: str) -> str:
        return sha256_text(*[json.dumps(self.cfg.get_path(p), sort_keys=True, ensure_ascii=False) for p in paths])

    # ------------------------------------------------------------ execução
    def run(self, ep_id: str, until: str | None = None, publish_at: str | None = None, rebuild_storyboard: bool = False) -> dict:
        # Cover cache validation through render, not only the reservation
        # transaction. Locks are released by the OS after a process exit.
        with ExitStack() as stack:
            try:
                stack.enter_context(lock_episode(self.ws, ep_id))
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EBUSY, errno.EDEADLK):
                    raise
                with self.obs.span("EXECUCAO", ep_id):
                    raise StageResult("BLOCKED", "episódio já está em execução")
                return self.obs.summary(self.budget.report())
            return self._run_episode(ep_id, until, publish_at, rebuild_storyboard)

    def _run_episode(self, ep_id: str, until: str | None, publish_at: str | None, rebuild_storyboard: bool) -> dict:
        ep = self.state.episode(ep_id)
        if not ep:
            raise ValueError(f"episódio {ep_id} não existe (use import-pauta ou add)")
        if self._llm is not None:
            self._llm.reset_run()
        # A human approval freezes the exact script + storyboard pair. Check it
        # BEFORE any stage that can regenerate those files or spend LLM budget.
        prior = self.state.latest_approval(ep_id)
        human = bool(prior and prior.get("decision") == "APROVADO")
        technical = None if human else autonomy.technical_status(self.state, ep_id, self.ep_dir(ep_id), self.cfg)
        if human or (technical and technical["approved"]):
            approved, approval_reason = (approval.is_approved(self.state, ep_id, self.ep_dir(ep_id))
                                         if human else (True, "aprovação técnica"))
            frozen_by = "aprovação humana" if human else "aprovação técnica"
            if not approved:
                def block_stale_approval(_ep: dict, _info: dict) -> None:
                    raise StageResult("BLOCKED", f"aprovação anterior inválida: {approval_reason}; revise o conteúdo e aprove novamente")
                stages = [("APROVACAO", block_stale_approval)]
            else:
                def skip_frozen_script(_ep: dict, _info: dict) -> None:
                    raise StageResult("SKIPPED", f"conteúdo congelado por {frozen_by} vigente")
                def skip_frozen_storyboard(_ep: dict, _info: dict) -> None:
                    raise StageResult("SKIPPED", f"storyboard preservado por {frozen_by} vigente")
                stages = [("ROTEIRO", skip_frozen_script), ("STORYBOARD", skip_frozen_storyboard),
                          ("APROVACAO", self.stage_gate), ("IMAGENS", self.stage_images),
                          ("NARRACAO", self.stage_narration), ("RENDER", self.stage_render),
                          ("PUBLICACAO", lambda e, i: self.stage_publish(e, i, publish_at))]
        else:
            stages = [("ROTEIRO", self.stage_script), ("STORYBOARD", self.stage_storyboard),
                      ("APROVACAO", self.stage_gate), ("IMAGENS", self.stage_images),
                      ("NARRACAO", self.stage_narration), ("RENDER", self.stage_render),
                      ("PUBLICACAO", lambda e, i: self.stage_publish(e, i, publish_at))]
        if self.retry_charon is not None:
            if ((until or "").upper() != "NARRACAO" or not self.tts_live or self.live or self.images_live
                    or publish_at or rebuild_storyboard):
                raise ValueError("nova tentativa Charon exige --until NARRACAO e --tts-live, sem imagens ou publicação")
            stages = [row for row in stages if row[0] in ("APROVACAO", "NARRACAO")]
        if rebuild_storyboard:
            def rebuild(e: dict, info: dict) -> None:
                if ((until and until.upper() != "STORYBOARD") or publish_at
                        or self.live or self.images_live or self.tts_live or self.image_scene_ids):
                    raise StageResult("BLOCKED", "reconstrução aceita apenas STORYBOARD, sem opções LIVE")
                if prior and prior.get("decision") == "APROVADO":
                    raise StageResult("BLOCKED", "aprovação registrada; solicite revisão humana antes de reconstruir")
                self.stage_storyboard(e, info, force=True)
                self.state.set_status(ep_id, "AGUARDANDO_APROVACAO")

            stages = [("STORYBOARD", rebuild)]
        self.obs.event("run_start", episode=ep_id, until=until, live=self.live, tts_live=self.tts_live, images_live=self.images_live)
        for name, fn in stages:
            with self.obs.span(name, ep_id) as info:
                try:
                    # The wall-clock budget applies to every stage, including local
                    # rendering and media work that does not call an LLM.
                    self.budget.check_time()
                    self._check_policy(ep_id, name)
                    fn(ep, info)
                    self.budget.check_time()
                except BudgetExceeded as exc:
                    self._diagnose(ep_id, name, f"orçamento: {exc}")
                    raise StageResult("BLOCKED", f"orçamento estourado: {exc}") from exc
            self._record_policy_usage(ep_id, name, info)
            if name == "RENDER" and info["status"] == "PASS":
                self._episode_report(ep_id)
            if info["status"] == "CANCELLED":
                self.obs.event(
                    "run_interrupted", episode=ep_id, stage=name,
                    status="CANCELLED", reason="execução interrompida pelo usuário (Ctrl+C)",
                )
                break
            if info["status"] in ("FAIL", "BLOCKED"):
                if info["status"] == "FAIL":
                    self._diagnose(ep_id, name, info["reason"])
                break
            if until and name == until.upper():
                break
        return self.obs.summary(self.budget.report())

    def _check_policy(self, ep_id: str, stage: str) -> None:
        self._metrics_before = dict(self.obs.metrics)
        if not autonomy.enabled(self.cfg) or stage in ("APROVACAO", "PUBLICACAO"):
            return
        try:
            policy = autonomy.load(self.cfg)
        except autonomy.PolicyError as exc:
            raise StageResult("BLOCKED", str(exc)) from None
        refusal = autonomy.authorize(policy, ep_id, stage, self.cfg, self.state,
                                     float(self.budget.report()["used"]["cost_brl"]))
        self.obs.event("autonomy_decision", episode=ep_id, stage=stage, policy_id=policy["id"],
                       decision="DENY" if refusal else "ALLOW", reason=refusal or "dentro da política")
        if refusal:
            raise StageResult("BLOCKED", refusal)

    def _record_policy_usage(self, ep_id: str, stage: str, info: dict) -> None:
        if not autonomy.enabled(self.cfg):
            return
        before = getattr(self, "_metrics_before", {})
        spent = {k: self.obs.metrics[k] - before.get(k, 0) for k in ("cost_brl_est", "llm_calls")}
        autonomy.record(self.state, spent, int(info.get("generated", 0)),
                        info.get("duration_ms", 0) / 1000, info["status"] == "FAIL")

    def _episode_report(self, ep_id: str) -> None:
        """The finished video survives a report problem, which is recorded instead."""
        from . import episode_report
        try:
            report = episode_report.write(ep_id, self.ep_dir(ep_id), self.cfg, self.state, {
                "run_id": self.obs.run_id, "stages": self.obs.stages, "metrics": self.obs.metrics})
            self.obs.event("episode_report", episode=ep_id, stage="RENDER", result=report["status"],
                           critical=report["falhas_criticas"])
        except Exception as exc:
            self.obs.event("episode_report_failed", episode=ep_id, stage="RENDER", reason=type(exc).__name__)

    def _diagnose(self, ep_id: str, stage: str, reason: str) -> None:
        d = self.ep_dir(ep_id)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"diagnostico_{stage.lower()}.json").write_text(json.dumps({
            "run_id": self.obs.run_id, "etapa": stage, "motivo": reason,
            "orcamento": self.budget.report(), "metricas": self.obs.metrics,
            "proximo_passo": "leia o motivo, ajuste config/prompt/arquivos e rode de novo; etapas prontas serão puladas",
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    # ------------------------------------------------------------ ROTEIRO
    def stage_script(self, ep: dict, info: dict) -> None:
        d = self.ep_dir(ep["id"])
        research_context = None
        allowed_references = [
            item.strip()
            for item in str(ep.get("referencias", "")).split(";")
            if item.strip()
        ]
        research_profile_id = str(self.cfg.get_path("research.editorial_profile_id", "biblr-biblical"))
        if self.cfg.get_path("research.require_evidence", False):
            # Persist the per-episode policy before any research or LLM work.
            # Approval must still require a manifest even if it is later removed.
            self.state.kv_set(
                f"research_required:{ep['id']}",
                {
                    "required": True,
                    "editorial_profile_id": research_profile_id,
                    "policy": "grounded-script-v1",
                },
            )
            if str(self.cfg.get_path("roteiro.tipo_conteudo", "biblico")).lower() != "documental":
                raise StageResult("BLOCKED", "pesquisa fundamentada exige roteiro.tipo_conteudo=documental")
            if not self.cfg.get_path("roteiro.geracao_segmentada", True):
                raise StageResult("BLOCKED", "pesquisa fundamentada exige geração segmentada")
            try:
                from .research_store import ResearchStore
                from .research_script import build_script_research_context
                store = ResearchStore(self.state)
                topic = ep.get("tema") or ep.get("titulo", "")
                research_context = build_script_research_context(
                    store,
                    topic,
                    research_profile_id,
                    max_evidence=int(self.cfg.get_path("research.max_evidence", 100)),
                    max_claims=int(self.cfg.get_path("research.max_claims", 80)),
                )
            except (ValueError, TypeError, RuntimeError) as exc:
                raise StageResult("BLOCKED", f"não foi possível montar contexto de pesquisa: {exc}") from exc

            minimum_claims = int(self.cfg.get_path(
                "research.min_direct_claims",
                self.cfg.get_path("roteiro.secoes_min", 6),
            ))
            if isinstance(minimum_claims, bool) or minimum_claims < 1:
                raise StageResult("BLOCKED", "research.min_direct_claims deve ser positivo")
            research_ready = (
                research_context.get("status") == "PASS"
                and len(research_context.get("claims", [])) >= minimum_claims
            )

            if not research_ready and self.cfg.get_path("research.auto_run", False):
                if not self.cfg.get_path("research.allow_network", False) or not self.cfg.get_path("research.allow_llm", False):
                    raise StageResult(
                        "BLOCKED",
                        "pesquisa automática exige research.allow_network=true e research.allow_llm=true",
                    )
                research_limits = {
                    "max_queries": int(self.cfg.get_path("research.max_queries", 6)),
                    "results_per_query": int(self.cfg.get_path("research.results_per_query", 4)),
                    "max_sources": int(self.cfg.get_path("research.max_sources", 12)),
                    "max_evidence_to_build": int(self.cfg.get_path("research.max_evidence_to_build", 12)),
                    "max_claims": int(self.cfg.get_path("research.max_generated_claims", 24)),
                    "max_assessments": int(self.cfg.get_path("research.max_assessments", 48)),
                }
                request_settings = {
                    **research_limits,
                    "min_direct_claims": minimum_claims,
                    "context_max_evidence": int(self.cfg.get_path("research.max_evidence", 100)),
                    "context_max_claims": int(self.cfg.get_path("research.max_claims", 80)),
                }
                request_hash = sha256_text(
                    topic, research_profile_id,
                    json.dumps(request_settings, sort_keys=True),
                )
                research_report_path = d / "pesquisa.json"
                previous_report = {}
                if research_report_path.is_file() and not self.cfg.get_path("research.force_refresh", False):
                    try:
                        previous_report = json.loads(research_report_path.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError):
                        previous_report = {}
                if not isinstance(previous_report, dict):
                    previous_report = {}
                if previous_report.get("request_hash") == request_hash:
                    raise StageResult(
                        "BLOCKED",
                        "já existe uma tentativa de pesquisa para este tema e configuração; revise episodios/pesquisa.json ou habilite research.force_refresh",
                    )

                from .research_cli import run_research
                try:
                    research_result = run_research(
                        store,
                        self.llm,
                        topic,
                        editorial_profile_id=research_profile_id,
                        episode=ep["id"],
                        **research_limits,
                    )
                except (BudgetExceeded, LLMError, ValueError) as exc:
                    d.mkdir(parents=True, exist_ok=True)
                    research_report_path.write_text(
                        json.dumps({
                            "schema_version": "biblr.research-run-report.v1",
                            "request_hash": request_hash,
                            "editorial_profile_id": research_profile_id,
                            "topic": topic,
                            "limits": request_settings,
                            "result": {"status": "BLOCKED", "reason": str(exc)},
                            "budget": self.budget.report(),
                        }, ensure_ascii=False, indent=2, allow_nan=False),
                        encoding="utf-8",
                    )
                    if isinstance(exc, BudgetExceeded):
                        raise
                    raise StageResult("BLOCKED", f"pesquisa automática falhou: {exc}") from exc
                d.mkdir(parents=True, exist_ok=True)
                research_report_path.write_text(
                    json.dumps({
                        "schema_version": "biblr.research-run-report.v1",
                        "request_hash": request_hash,
                        "editorial_profile_id": research_profile_id,
                        "topic": topic,
                        "limits": request_settings,
                        "result": research_result,
                        "budget": self.budget.report(),
                    }, ensure_ascii=False, indent=2, allow_nan=False),
                    encoding="utf-8",
                )
                research_context = build_script_research_context(
                    store,
                    topic,
                    research_profile_id,
                    max_evidence=int(self.cfg.get_path("research.max_evidence", 100)),
                    max_claims=int(self.cfg.get_path("research.max_claims", 80)),
                )
                research_ready = (
                    research_context.get("status") == "PASS"
                    and len(research_context.get("claims", [])) >= minimum_claims
                )
                if not research_ready:
                    raise StageResult(
                        "BLOCKED",
                        research_context.get("reason")
                        or f"pesquisa automática terminou como {research_result.get('status')}; "
                           f"claims DIRECT={len(research_context.get('claims', []))}, mínimo={minimum_claims}",
                    )

            if not research_ready:
                raise StageResult(
                    "BLOCKED",
                    research_context.get("reason")
                    or f"pesquisa insuficiente: claims DIRECT={len(research_context.get('claims', []))}; mínimo={minimum_claims}",
                )
            allowed_references = research_context["allowed_references"]

        research_hash = research_context.get("context_sha256", "") if research_context else "research-disabled"
        in_hash = sha256_text(
            ep["id"], ep["titulo"], ep["tema"], ep["referencias"], ep["personagens"],
            self._prompt_files_hash("roteiro.md", "editorial.md"),
            self._cfg_hash("roteiro", "video.duracao_alvo_min", "video.palavras_por_minuto", "research"),
            research_profile_id, research_hash,
            "segmented-script-v3-research-grounding",
        )
        facts_path = d / story_facts.FILE
        if facts_path.is_file():  # a story that already has its facts: the engine tells it, never completes it
            in_hash = sha256_text(in_hash, facts_path.read_text(encoding="utf-8"),
                                  self._prompt_files_hash("roteiro_fatos.md"), story_facts.SCHEMA)
        feedback = ""
        human = False
        last = self.state.latest_approval(ep["id"])
        if last and last["decision"] == "AJUSTE_SOLICITADO" and last["content_hash"] == approval.content_hash(d):
            feedback = f"- Pedido do revisor humano: {last.get('note')}"
            human = True
        elif self.state.is_fresh(ep["id"], "ROTEIRO", in_hash):
            raise StageResult("SKIPPED", "roteiro já existe para as mesmas entradas")

        if facts_path.is_file():
            self._stage_script_facts(ep, in_hash, feedback, human)
            return

        # The legacy single-shot path remains available for controlled rollback.
        # Short original stories are also written whole, so the arc stays in one piece.
        if script_mod.is_fiction(self.cfg) or not self.cfg.get_path("roteiro.geracao_segmentada", True):
            self._stage_script_legacy(ep, in_hash, feedback, human)
            return

        d.mkdir(parents=True, exist_ok=True)
        progress_path = d / "roteiro.progresso.json"
        progress = {}
        if progress_path.is_file() and not human:
            try:
                candidate = json.loads(progress_path.read_text(encoding="utf-8"))
                if candidate.get("input_hash") == in_hash and candidate.get("schema_version") == "biblr.script-progress.v1":
                    progress = candidate
            except (OSError, json.JSONDecodeError):
                progress = {}

        max_try = max(1, self.budget.max_retries_per_stage)
        plan = progress.get("plan")
        plan_provenance = progress.get("plan_provenance")
        if not isinstance(plan, dict):
            plan_feedback = feedback
            for attempt in range(1, max_try + 1):
                try:
                    plan, plan_provenance = self.llm.json(
                        script_mod.build_plan_prompt(
                            ep, self.cfg, plan_feedback, research_context=research_context
                        ),
                        temperature=float(self.cfg.get_path("llm.temperatura_roteiro", 0.7)),
                        stage="ROTEIRO_PLANO", episode=ep["id"], use_cache=not (human and attempt == 1),
                    )
                except LLMError as exc:
                    raise StageResult("BLOCKED", f"LLM indisponível no planejamento: {exc}") from exc
                bad = script_mod.failed(script_mod.validate_plan(
                    plan, self.cfg, allowed_references, research_context=research_context
                ))
                if not bad:
                    break
                if plan_provenance.get("key"):
                    self.state.cache_delete(plan_provenance["key"])
                plan_feedback = "\n".join(f"- {item['check']}: {item['detail']}" for item in bad)
                plan = None
            if plan is None:
                rejected = {"modo": "segmentado", "etapa": "plano", "feedback": plan_feedback}
                (d / "roteiro.rejeitado.json").write_text(
                    json.dumps(rejected, ensure_ascii=False, indent=2), encoding="utf-8",
                )
                self._diagnose(ep["id"], "ROTEIRO", f"plano narrativo inválido: {plan_feedback}")
                raise StageResult("BLOCKED", f"plano narrativo inválido: {plan_feedback}")
            progress = {"plan": plan, "plan_provenance": plan_provenance, "sections": {}, "metadata": None}
            script_mod.save_progress(d, in_hash, progress)

        # Validate a persisted plan before trusting it as a resumable checkpoint.
        if script_mod.failed(script_mod.validate_plan(
            plan, self.cfg, allowed_references, research_context=research_context
        )):
            progress = {}
            plan = None
            raise StageResult("BLOCKED", "checkpoint contém plano inválido; remova roteiro.progresso.json e tente novamente")

        sections_by_index = progress.get("sections", {})
        completed = []
        for index, section_plan in enumerate(plan["secoes"]):
            cached_section = sections_by_index.get(str(index))
            cached_valid = (
                isinstance(cached_section, dict)
                and isinstance(cached_section.get("texto"), str)
                and cached_section["texto"].strip()
            )
            if cached_valid and research_context is not None:
                expected_ids = section_plan.get("claim_ids", [])
                cached_ids = cached_section.get("claim_ids")
                claim_index = {
                    item["claim_id"]: item
                    for item in research_context.get("claims", [])
                }
                supported_refs = {
                    ref
                    for claim_id in expected_ids
                    for ref in claim_index.get(claim_id, {}).get("references", [])
                }
                cached_refs = cached_section.get("referencias")
                cached_valid = (
                    isinstance(cached_ids, list)
                    and cached_ids == expected_ids
                    and isinstance(cached_refs, list)
                    and bool(cached_refs)
                    and all(isinstance(ref, str) and ref in supported_refs for ref in cached_refs)
                )
            if cached_valid:
                completed.append(cached_section)
                continue

            section_feedback = feedback if human and index == 0 else ""
            generated = None
            provenance = None
            for attempt in range(1, max_try + 1):
                prompt = script_mod.build_section_prompt(
                    ep, self.cfg, plan, index, completed, section_feedback,
                    research_context=research_context,
                )
                try:
                    generated, provenance = self.llm.json(
                        prompt,
                        temperature=float(self.cfg.get_path("llm.temperatura_roteiro", 0.7)),
                        stage=f"ROTEIRO_SECAO_{index + 1}", episode=ep["id"],
                        use_cache=not (human and index == 0 and attempt == 1),
                    )
                except LLMError as exc:
                    raise StageResult(
                        "BLOCKED", f"LLM indisponível na seção {index + 1}: {exc}"
                    ) from exc

                refs = generated.get("referencias", []) if isinstance(generated, dict) else []
                valid = (
                    isinstance(generated, dict)
                    and isinstance(generated.get("titulo"), str) and generated["titulo"].strip()
                    and isinstance(generated.get("texto"), str) and generated["texto"].strip()
                    and isinstance(refs, list)
                    and all(isinstance(ref, str) and ref.strip() for ref in refs)
                )
                if valid and research_context is not None:
                    expected_claim_ids = section_plan.get("claim_ids", [])
                    generated_claim_ids = generated.get("claim_ids")
                    claim_index = {
                        item["claim_id"]: item
                        for item in research_context.get("claims", [])
                    }
                    supported_refs = {
                        ref
                        for claim_id in expected_claim_ids
                        for ref in claim_index.get(claim_id, {}).get("references", [])
                    }
                    valid = (
                        isinstance(generated_claim_ids, list)
                        and generated_claim_ids == expected_claim_ids
                        and bool(refs)
                        and all(ref in supported_refs for ref in refs)
                    )
                if valid:
                    generated["referencias"] = refs
                    break
                if provenance and provenance.get("key"):
                    self.state.cache_delete(provenance["key"])
                generated = None
                section_feedback = (
                    "A resposta anterior não respeitou o JSON exigido. Retorne titulo, texto e referencias como lista."
                    + (" e repita exatamente os claim_ids do plano." if research_context is not None else "")
                )

            if generated is None:
                raise StageResult("BLOCKED", f"resposta inválida na seção {index + 1}; progresso anterior preservado")

            generated["_provenance"] = provenance
            completed.append(generated)
            sections_by_index[str(index)] = generated
            progress.update({"sections": sections_by_index})
            script_mod.save_progress(d, in_hash, progress)
            self.obs.event(
                "script_section_completed", episode=ep["id"], stage="ROTEIRO",
                section=index + 1, total=len(plan["secoes"]),
            )

        metadata = progress.get("metadata")
        metadata_provenance = progress.get("metadata_provenance")
        if not isinstance(metadata, dict):
            meta_feedback = feedback
            for attempt in range(1, max_try + 1):
                try:
                    metadata, metadata_provenance = self.llm.json(
                        script_mod.build_metadata_prompt(
                            ep, self.cfg, plan, completed, meta_feedback,
                            research_context=research_context,
                        ),
                        temperature=float(self.cfg.get_path("llm.temperatura_roteiro", 0.7)),
                        stage="ROTEIRO_METADADOS", episode=ep["id"],
                        use_cache=not (human and attempt == 1),
                    )
                except LLMError as exc:
                    raise StageResult("BLOCKED", f"LLM indisponível nos metadados: {exc}") from exc
                required = ("titulo", "texto_thumbnail", "gancho", "momento_pov",
                            "cta_compartilhamento", "conclusao", "descricao_youtube")
                if isinstance(metadata, dict) and all(isinstance(metadata.get(k), str) and metadata[k].strip() for k in required):
                    break
                if metadata_provenance and metadata_provenance.get("key"):
                    self.state.cache_delete(metadata_provenance["key"])
                metadata = None
                meta_feedback = "Retorne todos os campos textuais obrigatórios no JSON."
            if metadata is None:
                raise StageResult("BLOCKED", "metadados do roteiro inválidos; seções concluídas foram preservadas")
            progress.update({"metadata": metadata, "metadata_provenance": metadata_provenance})
            script_mod.save_progress(d, in_hash, progress)

        clean_sections = [
            {key: value for key, value in item.items() if not key.startswith("_")}
            for item in completed
        ]
        data = script_mod.assemble_segmented_script(
            ep, metadata, clean_sections, research_context=research_context
        )
        checks = script_mod.validate_script(
            data, self.cfg, allowed_references=allowed_references,
            research_context=research_context,
        )
        bad = script_mod.failed(checks)
        attempts = [{
            "modo": "segmentado",
            "plano": plan,
            "plano_proveniencia": plan_provenance,
            "secoes": [{"index": i + 1, "proveniencia": item.get("_provenance")} for i, item in enumerate(completed)],
            "metadados_proveniencia": metadata_provenance,
            "checks": checks,
        }]
        if bad:
            (d / "roteiro.rejeitado.json").write_text(
                json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8",
            )
            raise StageResult(
                "BLOCKED",
                "roteiro segmentado reprovado na validação final: " +
                "; ".join(f"{item['check']}: {item['detail']}" for item in bad),
            )

        path = script_mod.save_script(d, data)
        self.state.save_artifact(ep["id"], "ROTEIRO", path, in_hash)
        self.state.set_status(ep["id"], "ROTEIRO")
        Observer.explain(path, {
            "etapa": "ROTEIRO", "run_id": self.obs.run_id, "tentativas": attempts,
            "feedback_humano": feedback or None, "modo_geracao": "segmentado",
            "palavras": script_mod.word_count(script_mod.full_text(data)),
            "pesquisa": ({
                "editorial_profile_id": research_context["editorial_profile_id"],
                "context_sha256": research_context["context_sha256"],
                "claims_available": len(research_context["claims"]),
                "pending_human_review": True,
            } if research_context is not None else None),
        })
        # The checkpoint is removed only after the complete artifact is durable.
        progress_path.unlink(missing_ok=True)

    def _stage_script_facts(self, ep: dict, in_hash: str, feedback: str, human: bool) -> None:
        """One call per attempt against the episode's fact list; what does not match is refused, not repaired."""
        d = self.ep_dir(ep["id"])
        try:
            spec = story_facts.load(d / story_facts.FILE)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, re.error) as exc:
            raise StageResult("BLOCKED", f"{story_facts.FILE} inválido: {exc}") from exc
        if retention.enabled(self.cfg) and not isinstance(spec.get("retencao"), dict):
            raise StageResult("BLOCKED", f"{story_facts.FILE} sem retencao.pergunta e retencao.resposta "
                                         "(docs/mvp7/ROTEIRO-RETENCAO.md)")
        attempts, asked = [], feedback
        max_try = max(1, self.budget.max_retries_per_stage)
        for attempt in range(1, max_try + 1):
            try:
                data, prov = self.llm.json(
                    story_facts.build_prompt(spec, feedback), temperature=0.3,  # as qualified in MVP3 session 01
                    stage="ROTEIRO", episode=ep["id"], use_cache=not (human and attempt == 1))
            except LLMError as exc:
                raise StageResult("BLOCKED", f"LLM indisponível: {exc}") from exc
            errors = story_facts.check(data, spec)
            if not errors and retention.enabled(self.cfg):
                errors = [f"{c['check']}: {c['detail']}" for c in
                          script_mod.failed(retention.check(story_facts.to_script(data, spec), self.cfg))]
            attempts.append({"tentativa": attempt, "proveniencia": prov, "erros": errors, "texto": data})
            if not errors:
                script = story_facts.to_script(data, spec)
                path = script_mod.save_script(d, script)
                (d / "roteiro.rejeitado.json").unlink(missing_ok=True)
                self.state.save_artifact(ep["id"], "ROTEIRO", path, in_hash)
                self.state.set_status(ep["id"], "ROTEIRO")
                Observer.explain(path, {"etapa": "ROTEIRO", "run_id": self.obs.run_id, "tentativas": attempts,
                                        "feedback_humano": asked or None, "conferencia": story_facts.SCHEMA,
                                        "palavras": len(story_facts.words(script_mod.full_text(script)))})
                return
            if prov.get("key"):
                self.state.cache_delete(prov["key"])
            feedback = "\n".join([*([asked] if asked else []), *(f"- {e}" for e in errors),
                                  "Resposta recusada:", json.dumps(data, ensure_ascii=False)])
            if attempt < max_try:
                self.obs.count("retries")
                self.obs.event("script_retry", episode=ep["id"], stage="ROTEIRO", status="FAIL",
                               tentativa=attempt, falhas=errors)
        (d / "roteiro.rejeitado.json").write_text(json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
        self._diagnose(ep["id"], "ROTEIRO", "o roteiro não bate com os fatos: " + "; ".join(attempts[-1]["erros"]))
        raise StageResult("BLOCKED", f"roteiro não bate com os fatos após {max_try} tentativas")

    def _stage_script_legacy(self, ep: dict, in_hash: str, feedback: str, human: bool) -> None:
        """Rollback path: original single-call generator."""
        d = self.ep_dir(ep["id"])
        attempts = []
        max_try = max(1, self.budget.max_retries_per_stage)
        fiction = script_mod.is_fiction(self.cfg)
        idea = self._fiction_pass("ficcao_ideia", ep) if fiction else None
        for attempt in range(1, max_try + 1):
            prompt = script_mod.build_prompt(ep, self.cfg, feedback, idea)
            try:
                data, prov = self.llm.json(
                    prompt, temperature=float(self.cfg.get_path("llm.temperatura_roteiro", 0.7)),
                    stage="ROTEIRO", episode=ep["id"], use_cache=not (human and attempt == 1),
                )
            except LLMError as exc:
                raise StageResult("BLOCKED", f"LLM indisponível: {exc}") from exc
            if fiction:
                data = script_mod.tidy_fiction(data)
            checks = script_mod.validate_script(data, self.cfg)
            bad = script_mod.failed(checks)
            attempts.append({"tentativa": attempt, "proveniencia": prov, "checks": checks, "texto": data})
            _, longest = script_mod.word_limits(self.cfg)
            if (fiction and [c["check"] for c in bad] == ["duracao_estimada"]
                    and script_mod.word_count(script_mod.full_text(data)) > longest):
                # Models count words badly: this one ranks the sentences, the code cuts and counts.
                order = self._fiction_pass("ficcao_corte", ep, idea, script_mod.numbered_sentences(data))
                limit = (script_mod.target_words(self.cfg) + longest) // 2  # leaves room for the edit below
                shorter = script_mod.trim_to(data, order, limit)
                checks = script_mod.validate_script(shorter, self.cfg)
                attempts[-1]["corte"] = {"ordem": order, "checks": checks}
                if not script_mod.failed(checks):
                    data, bad = shorter, []
            if not bad and fiction:
                edited = script_mod.tidy_fiction(self._fiction_pass("ficcao_revisao", ep, idea, data))
                review = script_mod.validate_script(edited, self.cfg) if edited else [{"status": "FAIL"}]
                attempts[-1]["revisao"] = {"aceita": not script_mod.failed(review), "checks": review}
                if not script_mod.failed(review):
                    attempts[-1]["texto_antes_da_revisao"], data = data, edited
                unknown = unknown_words(script_mod.full_text(data))
                if unknown:
                    fixes = self._fiction_pass("ficcao_ortografia", ep, unknown, script_mod.full_text(data))
                    data = script_mod.replace_words(data, fixes, unknown)
                attempts[-1]["ortografia"] = {
                    "antes": unknown, "depois": unknown_words(script_mod.full_text(data))}
            if not bad:
                path = script_mod.save_script(d, data)
                self.state.save_artifact(ep["id"], "ROTEIRO", path, in_hash)
                self.state.set_status(ep["id"], "ROTEIRO")
                Observer.explain(path, {"etapa": "ROTEIRO", "run_id": self.obs.run_id,
                                        "tentativas": attempts, "feedback_humano": feedback or None,
                                        "palavras": script_mod.word_count(script_mod.full_text(data))})
                return
            if prov.get("key"):
                self.state.cache_delete(prov["key"])
            feedback = "\n".join(f"- {c['check']}: {c['detail']}" for c in bad)
            if fiction:
                # A short story is easier to repair than to rewrite from nothing.
                feedback += ("\nReescreva a versão abaixo corrigindo só isso e mantendo a história:\n"
                             + json.dumps(data, ensure_ascii=False))
            if attempt < max_try:
                self.obs.count("retries")
                self.obs.event("script_retry", episode=ep["id"], stage="ROTEIRO", status="FAIL",
                               tentativa=attempt, falhas=[c["check"] for c in bad])
        d.mkdir(parents=True, exist_ok=True)
        (d / "roteiro.rejeitado.json").write_text(json.dumps(attempts, ensure_ascii=False, indent=2), encoding="utf-8")
        self._diagnose(ep["id"], "ROTEIRO", f"validação falhou após {max_try} tentativas: {feedback}")
        raise StageResult("BLOCKED", f"roteiro reprovado na validação após {max_try} tentativas")

    def _fiction_pass(self, name: str, ep: dict, idea: object = None, script: object = None) -> dict | None:
        """An optional pass: when it fails, the story goes on without it."""
        try:
            data, _ = self.llm.json(
                script_mod.fiction_prompt(name, ep, self.cfg, idea, script),
                temperature=float(self.cfg.get_path("llm.temperatura_roteiro", 0.7)),
                stage="ROTEIRO", episode=ep["id"], use_cache=False)
        except LLMError as exc:
            self.obs.event("fiction_pass_failed", episode=ep["id"], stage="ROTEIRO", etapa=name,
                           reason=type(exc).__name__)
            return None
        return data if isinstance(data, dict) else None

    def _fiction_visuals(self, ep_id: str, board: dict) -> dict:
        """Ask for the visual sheet and one frame per scene, within the retry budget."""
        missing, feedback, source = [s["id"] for s in board["cenas"]], "", {}
        for attempt in range(1, max(1, self.budget.max_retries_per_stage) + 1):
            try:
                data, source = self.llm.json(
                    sb_mod.fiction_prompt(board, ROOT, feedback),
                    temperature=float(self.cfg.get_path("llm.temperatura_storyboard", 0.3)),
                    stage="STORYBOARD", episode=ep_id, use_cache=False, store_response=False)
            except (LLMError, BudgetExceeded) as exc:
                return {"status": "BLOCKED", "motivo": type(exc).__name__, "cenas_sem_quadro": missing}
            missing = sb_mod.apply_fiction_visuals(board, data)
            if not missing:
                break
            self.obs.event("storyboard_retry", episode=ep_id, stage="STORYBOARD", status="FAIL",
                           tentativa=attempt, cenas=missing)
            feedback = f"A versão anterior falhou nas cenas {missing}. Devolva a ficha e todas as cenas completas."
        return {"cenas_atualizadas": len(board["cenas"]) - len(missing), "cenas_sem_quadro": missing,
                "proveniencia": {key: source[key] for key in ("provider", "model") if key in source}}

    # ------------------------------------------------------------ STORYBOARD
    def stage_storyboard(self, ep: dict, info: dict, force: bool = False) -> None:
        d = self.ep_dir(ep["id"])
        roteiro = d / "roteiro.json"
        if not roteiro.is_file():
            raise StageResult("BLOCKED", "roteiro.json ausente; a reconstrução exige um roteiro existente")
        script_text = roteiro.read_text(encoding="utf-8")
        directed = self.cfg.get_path("storyboard.direcao_cinematografica", False)
        smooth = self.cfg.get_path("storyboard.camera_suave", False)
        if type(directed) is not bool or type(smooth) is not bool:
            raise StageResult("BLOCKED", "direcao_cinematografica e camera_suave devem ser booleanos")
        character_order = list(self.cfg.get_path("personagens", {}) or {})
        in_hash = sha256_text(
            script_text, STORYBOARD_RULES_VERSION, json.dumps(character_order, ensure_ascii=False),
            self._cfg_hash("personagens", "imagens.estilo", "video.palavras_por_cena",
                           "roteiro.tipo_conteudo", "storyboard", "llm", "orcamento"),
            self._prompt_files_hash("storyboard.md"),
            *([self._prompt_files_hash("direcao.md")] if directed else []),
        )
        if not force and self.state.is_fresh(ep["id"], "STORYBOARD", in_hash):
            raise StageResult("SKIPPED", "storyboard já existe para o roteiro atual")
        board, explain = sb_mod.build_storyboard(json.loads(script_text), self.cfg)
        self.budget.check_scenes(len(board["cenas"]))
        explain["versao_regras"] = STORYBOARD_RULES_VERSION
        explain["llm_descricoes"] = {"status": "NOT_RUN", "motivo": "desligado"}
        fiction = script_mod.is_fiction(self.cfg)
        if fiction and self.cfg.get_path("storyboard.usar_llm", True):
            explain["llm_descricoes"] = self._fiction_visuals(ep["id"], board)
        elif self.cfg.get_path("storyboard.usar_llm", True):
            try:
                desc, prov = self.llm.json(
                    sb_mod.storyboard_prompt(board, self.cfg, ROOT),
                    temperature=float(self.cfg.get_path("llm.temperatura_storyboard", 0.3)),
                    stage="STORYBOARD", episode=ep["id"], use_cache=False, store_response=False,
                )
                n = sb_mod.apply_llm_descriptions(board, desc, board["estilo"])
                explain["llm_descricoes"] = {
                    "cenas_atualizadas": n, "cenas_por_regra": len(board["cenas"]) - n,
                    "proveniencia": {key: prov[key] for key in ("provider", "model") if key in prov},
                }
            except (LLMError, BudgetExceeded) as exc:
                reason = "orcamento" if isinstance(exc, BudgetExceeded) else "llm_indisponivel"
                explain["llm_descricoes"] = {"status": "BLOCKED", "motivo": reason}
                for scene in board["cenas"]:
                    scene["cvi"]["description_fallback_reason"] = reason
        if directed and not fiction:  # the fiction frames already carry their direction
            try:
                data, prov = self.llm.json(
                    sb_mod.direction_prompt(board, ROOT),
                    temperature=float(self.cfg.get_path("llm.temperatura_storyboard", 0.3)),
                    stage="STORYBOARD", episode=ep["id"], use_cache=False, store_response=False,
                )
                board, count = sb_mod.apply_llm_directions(board, data)
                explain["direcao_cinematografica"] = {
                    "cenas_dirigidas": count, "cenas_por_regra": len(board["cenas"]) - count,
                    "proveniencia": {key: prov[key] for key in ("provider", "model") if key in prov},
                }
            except (LLMError, BudgetExceeded) as exc:
                explain["direcao_cinematografica"] = {
                    "status": "BLOCKED",
                    "motivo": "orcamento" if isinstance(exc, BudgetExceeded) else "llm_indisponivel"}
        if smooth:
            board = {**board, "cenas": [sb_mod.apply_smooth_camera(s) for s in board["cenas"]]}
        cvi_scenes = [scene["cvi"] for scene in board["cenas"]]
        for decision, scene in zip(explain["decisoes"], board["cenas"], strict=True):
            decision["tipo_visual"] = scene["tipo_visual"]
            decision["plano"] = scene["plano"]
            decision["cvi"] = scene["cvi"]
        explain["cvi"] = sb_mod.summarize_cvi(cvi_scenes)
        if script_text != roteiro.read_text(encoding="utf-8"):
            raise StageResult("BLOCKED", "roteiro mudou durante a geração; revise e reexecute")
        latest = self.state.latest_approval(ep["id"])
        if latest and latest.get("decision") == "APROVADO":
            raise StageResult("BLOCKED", "aprovação registrada; storyboard preservado")
        path = d / "storyboard.json"
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=d, delete=False) as stream:
                temporary = Path(stream.name)
                json.dump(board, stream, ensure_ascii=False, indent=2, allow_nan=False)
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        Observer.explain(path, {"etapa": "STORYBOARD", "run_id": self.obs.run_id, **explain})
        self.state.save_artifact(ep["id"], "STORYBOARD", path, in_hash)
        self.state.set_status(ep["id"], "STORYBOARD")

    # ------------------------------------------------------------ GATE HUMANO
    def stage_gate(self, ep: dict, info: dict) -> None:
        d = self.ep_dir(ep["id"])
        ok, why = approval.is_approved(self.state, ep["id"], d)
        if ok:
            self.state.set_status(ep["id"], "APROVADO")
            info["reason"] = why
            return
        if self._technical_gate(ep["id"], d, info):
            return
        self.state.set_status(ep["id"], "AGUARDANDO_APROVACAO")
        if self.cfg.get_path("roteiro.titulos_alternativos", False) is True and not packaging.load(d):
            try:
                packaging.propose(self.llm, ep["id"], d)
            except (LLMError, BudgetExceeded) as exc:
                self.obs.event("titles_unavailable", episode=ep["id"], stage="APROVACAO", reason=type(exc).__name__)
        (d / "REVISAO.txt").write_text(approval.review_summary(ep["id"], d), encoding="utf-8")
        raise StageResult("BLOCKED", f"aguardando revisão humana ({why}). Veja {d / 'roteiro.md'} e prompts/revisao.md")

    def _technical_gate(self, ep_id: str, d: Path, info: dict) -> bool:
        """Policy-based approval for production only; never a human decision."""
        if not autonomy.enabled(self.cfg):
            return False
        last = self.state.latest_approval(ep_id)
        if last and last["decision"] == "AJUSTE_SOLICITADO" and last["content_hash"] == approval.content_hash(d):
            return False
        try:
            policy = autonomy.load(self.cfg)
        except autonomy.PolicyError as exc:
            self.obs.event("autonomy_unavailable", episode=ep_id, stage="APROVACAO", reason=str(exc))
            return False
        if not policy["technical"] or not approval._research_release_check(self.state, d)[0]:
            return False
        row = autonomy.technical_status(self.state, ep_id, d, self.cfg) or autonomy.review(
            self.state, ep_id, d, self.cfg, policy)
        bad = [c["criterio"] for c in row["checks"] if c["status"] == "FAIL"]
        self.obs.event("technical_review", episode=ep_id, stage="APROVACAO", policy_id=policy["id"],
                       category=row["category"], result="PASS" if row["approved"] else "FAIL", failed=bad)
        if row["approved"]:
            self.state.set_status(ep_id, "APROVADO")
            info["reason"] = f"aprovação técnica automática ({policy['id']}); publicação exige aprovação humana"
        return row["approved"]

    # ------------------------------------------------------------ MÍDIA
    def _board(self, ep_id: str) -> dict:
        return json.loads((self.ep_dir(ep_id) / "storyboard.json").read_text(encoding="utf-8"))

    def stage_images(self, ep: dict, info: dict) -> None:
        result = media.make_images(
            self._board(ep["id"]), self.ep_dir(ep["id"]), self.cfg,
            allow_paid=self.images_live, scene_ids=self.image_scene_ids,
        )
        info["reason"] = f"{result['geradas']} geradas, {result['reaproveitadas']} reaproveitadas"
        info["generated"] = result["geradas"]
        self.obs.event("images_done", episode=ep["id"], stage="IMAGENS", **result)
        self.state.set_status(ep["id"], "IMAGENS")

    def stage_narration(self, ep: dict, info: dict) -> None:
        board, retry = self._board(ep["id"]), {}
        if self.retry_charon is not None:
            scene_id, reviewer = self.retry_charon
            board = {**board, "cenas": [s for s in board["cenas"] if s["id"] == scene_id]}
            if not board["cenas"]:
                raise StageResult("BLOCKED", f"cena {scene_id} não existe neste episódio")
            retry = {"retry_reviewer": reviewer}
        result = media.make_narration(board, self.ep_dir(ep["id"]), self.cfg, allow_paid=self.tts_live,
                                      observer_run_id=self.obs.run_id, budget=self.budget, **retry)
        info["reason"] = f"{result['geradas']} geradas, {result['reaproveitadas']} reaproveitadas"
        self.obs.event("narration_done", episode=ep["id"], stage="NARRACAO", **result)
        if self.retry_charon is None:
            self.state.set_status(ep["id"], "NARRACAO")

    def stage_render(self, ep: dict, info: dict) -> None:
        d = self.ep_dir(ep["id"])
        board = self._board(ep["id"])
        renderer = load_renderer(self.cfg)
        request = RenderRequest(board=board, episode_dir=d, config=self.cfg, run_id=self.obs.run_id)
        issues = renderer.validate(request)
        if issues:
            raise StageResult("BLOCKED", f"renderer {renderer.plugin_id} reprovou o preflight: {', '.join(issues[:12])}")
        estimate = renderer.estimate(request)
        if self.compute_runtime is None:
            result = renderer.render(request)
        else:
            try:
                with self.compute_runtime.job_slot(timeout_seconds=0):
                    if self.cfg.get_path("compute.resource_admission", False):
                        snapshot = sample_host_utilization()
                        admission = self.compute_runtime.assess_resource_admission(
                            cpu_percent=snapshot["cpu_percent"],
                            memory_percent=snapshot["memory_percent"])
                        self.obs.event("render_resource_admission", episode=ep["id"],
                                       stage="RENDER", snapshot=snapshot, admission=admission)
                        if admission["status"] != "ADMISSION_CANDIDATE":
                            raise StageResult("BLOCKED", "resource admission: " + ", ".join(admission["reasons"]))
                    result = renderer.render(request)
            except TimeoutError as exc:
                raise StageResult("BLOCKED", "compute profile render slot unavailable or renderer timed out") from exc
        output = Path(result.get("video", d / "video.mp4")).resolve()
        try:
            output.relative_to(d.resolve())
        except ValueError as exc:
            raise StageResult("BLOCKED", "renderer retornou artefato fora da pasta do episódio") from exc
        plugin_probe = renderer.probe(output)
        # Independent container check: a plugin cannot self-certify a corrupt or empty MP4.
        container_probe = media.probe_video(output)
        if not plugin_probe.get("valid") or not container_probe.get("valid"):
            raise StageResult("BLOCKED", "renderer/probe não confirmou a integridade do vídeo final")
        probe = {"valid": True, "plugin": plugin_probe, "container": container_probe}
        renderer_meta = {"id": renderer.plugin_id, "version": renderer.version,
                         "api_version": renderer.api_version}
        result.update({"renderer": renderer_meta, "estimate": estimate, "probe": probe})
        self.obs.event("render_completed", episode=ep["id"], stage="RENDER", status="PASS",
                       renderer=renderer_meta, estimate=estimate, probe=probe)
        Observer.explain(output, {"etapa": "RENDER", "run_id": self.obs.run_id, **result,
                                  "movimentos": "por plano, ver vbp/storyboard.py::SHOT_MOTION"})
        self.state.save_artifact(ep["id"], "RENDER", output, approval.content_hash(d))
        self.state.set_status(ep["id"], "PRONTO")
        info["reason"] = f"{result['cenas']} cenas, {result['duracao_s']}s via {renderer.plugin_id}"

    def stage_publish(self, ep: dict, info: dict, publish_at: str | None) -> None:
        d = self.ep_dir(ep["id"])
        ok, why = approval.is_approved(self.state, ep["id"], d)
        if not ok:  # defesa em profundidade: nunca publica sem aprovação válida
            raise StageResult("BLOCKED", f"publicação exige aprovação válida: {why}")
        if self.live and self.cfg.get_path("publicacao.exigir_compliance_live", True):
            from . import compliance
            compliance_ok, compliance_why = compliance.is_approved(d)
            if not compliance_ok:
                raise StageResult("BLOCKED", f"publicação LIVE exige checklist de compliance aprovado: {compliance_why}")
        if self.live:
            last = self.state.latest_approval(ep["id"])
            approval_id = str(last["id"]) if last and last.get("decision") == "APROVADO" else None
            approval_valid = bool(
                ok
                and last
                and last.get("decision") == "APROVADO"
                and last.get("content_hash") == approval.content_hash(d)
            )
            decision = self.policy.evaluate(ActionRequest(
                tool_id="youtube.publish",
                requested_permissions=frozenset({"youtube.publish"}),
                human_approval_id=approval_id,
                approval_valid=approval_valid,
            ))
            self.obs.event(
                "policy_decision", episode=ep["id"], stage="PUBLICACAO",
                status="PASS" if decision.status is DecisionStatus.ALLOW else "BLOCKED",
                tool_id=decision.tool_id, risk_class=decision.risk_class.value if decision.risk_class else None,
                decision=decision.status.value, reason=decision.reason,
                approval_id=approval_id,
            )
            if decision.status is not DecisionStatus.ALLOW:
                raise StageResult("BLOCKED", f"política bloqueou youtube.publish: {decision.reason}")

        key = f"youtube_video:{ep['id']}"
        sent = self.state.kv_get(key)
        if sent:  # nunca envia o mesmo episódio duas vezes
            self.state.set_status(ep["id"], "PUBLICADO")
            raise StageResult("SKIPPED", f"episódio já enviado ao YouTube: {sent}")
        plan = publish.publish(d, self.cfg, live=self.live, publish_at=publish_at,
                               on_uploaded=lambda vid: self.state.kv_set(key, vid))
        if plan.get("video_id"):
            self.state.set_status(ep["id"], "PUBLICADO")
            info["reason"] = "; ".join([f"enviado como privado/agendado: {plan['video_id']}", *plan.get("avisos", [])])
        else:
            info["reason"] = "DRY_RUN: publish_plan.json gerado; nada foi enviado"
            if plan.get("pendencias_licenca"):
                info["reason"] += f" ({len(plan['pendencias_licenca'])} licença(s) pendente(s); --live será bloqueado)"
            if plan.get("pendencias_qualidade"):
                info["reason"] += " (relatório técnico com pendência; --live será bloqueado)"
            info["reason"] += "".join(f"; {a}" for a in plan.get("avisos", []))
