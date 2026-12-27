"""M4-05 contract-only proof. No media, providers, database or pipeline execution.

The script and symbolic scene continuity are explicitly authored fixture inputs.
The existing Biblr storyboard, sample clock, router and renderer estimate are
executed as pure planning operations. Candidate P/G/H is a lab heuristic, not
an approved or executable production route.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from vbp.config import Config
from vbp.multimodal.contracts import Capability, CapabilityRequest, RouteMode
from vbp.multimodal.registry import ProviderRegistry
from vbp.multimodal.router import decide_route
from vbp.renderers.base import RenderRequest
from vbp.renderers.ffmpeg import FFmpegRenderer
from vbp.shot_timeline import allocate_shot_frames
from vbp.storyboard import build_storyboard

SCHEMA = "m4-05-offline-briefing-plan-v1"
METHODS = {
    "atmosphere": ("G", "Atmosphere candidate: generated visual detail, subject to rights and quality."),
    "action": ("H", "Action candidate: explicit state/layout with possible generated appearance."),
    "dialogue": ("H", "Dialogue candidate: controlled identities/timing with possible generated appearance."),
    "diagram": ("P", "Diagram candidate: deterministic graphics and explicit positions."),
}


def _keys(value, expected, name):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError(f"{name}: unknown or missing fields")


def _text(value, name, limit=650):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name}: bounded nonempty text required")
    return value.strip()


def _id(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", value):
        raise ValueError(f"{name}: invalid symbolic identifier")
    return value


def _integer(value, expected, name):
    if type(value) is not int or value != expected:
        raise ValueError(f"{name}: outside approved proof bounds")


def _digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _references(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 12:
        raise ValueError("references: bounded symbolic list required")
    registry, characters, initial = {}, {}, {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("reference: invalid object")
        kind = row.get("kind")
        if kind not in ("character", "prop", "place"):
            raise ValueError("reference: unsupported kind")
        fields = {"id", "kind", "name", "description", "rights"}
        if kind == "prop":
            fields.add("initial_state")
        _keys(row, fields, "reference")
        key = _id(row["id"], "reference id")
        if key in registry:
            raise ValueError("reference: duplicate id")
        name = _text(row["name"], "reference name", 70)
        description = _text(row["description"], "reference description", 240)
        if row["rights"] != "ORIGINAL_FIXTURE_ONLY":
            raise ValueError("reference: only original symbolic fixture rights permitted")
        registry[key] = dict(row)
        if kind == "character":
            characters[key] = {
                "nomes": [name],
                "descricao": description,
                "seed": int(hashlib.sha256(key.encode()).hexdigest()[:6], 16) + 1,
            }
        elif kind == "prop":
            initial[key] = _id(row["initial_state"], "initial state")
    if not characters or not initial:
        raise ValueError("references: proof requires a character and a tracked prop")
    return registry, characters, initial


def _script(brief):
    script = brief["script"]
    _keys(script, {"titulo", "gancho", "secoes", "conclusao"}, "script")
    if _text(script["titulo"], "script title") != brief["theme"].strip():
        raise ValueError("script does not match briefing theme")
    if not isinstance(script["secoes"], list) or len(script["secoes"]) != 1:
        raise ValueError("script: one authored middle block required")
    _keys(script["secoes"][0], {"texto"}, "script section")
    for block in (script["gancho"], script["secoes"][0]["texto"], script["conclusao"]):
        _text(block, "authored script block")
        if len(block.split()) >= 55:
            raise ValueError("script: block exceeds fixed three-scene proof")
    return script


def _states(value, initial, name):
    _keys(value, initial.keys(), name)
    return {k: _id(v, name) for k, v in value.items()}


def _beats(rows, registry, initial):
    if not isinstance(rows, list) or len(rows) != 3:
        raise ValueError("three symbolic beats required")
    previous, result = initial, []
    for index, row in enumerate(rows, 1):
        _keys(row, {"scene", "intent", "action", "refs", "before", "after"}, "beat")
        _integer(row["scene"], index, "beat scene")
        if not isinstance(row["intent"], str) or row["intent"] not in METHODS:
            raise ValueError("beat: unsupported intent")
        action = _text(row["action"], "authored action", 240)
        refs = row["refs"]
        if (not isinstance(refs, list) or not refs or
                not all(isinstance(x, str) and x in registry for x in refs) or
                len(set(refs)) != len(refs)):
            raise ValueError("beat: unknown or duplicate symbolic reference")
        before = _states(row["before"], initial, "before state")
        after = _states(row["after"], initial, "after state")
        if before != previous:
            raise ValueError("beat: state continuity conflict")
        if any(before[k] != after[k] and k not in refs for k in initial):
            raise ValueError("beat: changed object is not referenced")
        result.append(dict(scene=index, intent=row["intent"], action=action,
                           refs=list(refs), before=before, after=after))
        previous = after
    return result


def _clock(clock):
    _keys(clock, {"sample_rate", "cuts", "total_samples"}, "synthetic clock")
    _integer(clock["sample_rate"], 24000, "sample rate")
    _integer(clock["total_samples"], 30 * 24000, "total samples")
    if not isinstance(clock["cuts"], list) or len(clock["cuts"]) != 4:
        raise ValueError("clock: expected three cuts plus end")
    shots = allocate_shot_frames(clock["cuts"], sample_rate=clock["sample_rate"],
                                 fps=24, total_samples=clock["total_samples"])
    actual = [(s["start_frame"], s["end_frame"]) for s in shots]
    if actual != [(0, 240), (240, 480), (480, 720)]:
        raise ValueError("clock: outside approved 10s-per-shot boundaries")
    return shots


def plan_briefing(brief):
    """Return a serializable offline plan; no caller-selected provider or path."""
    _keys(brief, {"id", "theme", "language", "audience", "style", "duration_s",
                  "fps", "format", "budget_brl", "profile", "script_source",
                  "script", "references", "beats", "clock"}, "briefing")
    ident = _id(brief["id"], "briefing id")
    theme = _text(brief["theme"], "theme", 200)
    _text(brief["audience"], "audience", 150)
    style = _text(brief["style"], "style", 200)
    if (brief["language"] != "pt-BR" or brief["format"] != "16:9" or
            brief["profile"] != "ficcao" or brief["script_source"] != "MANUAL_ORIGINAL_FIXTURE"):
        raise ValueError("briefing: explicit original fixture profile required")
    _integer(brief["duration_s"], 30, "duration")
    _integer(brief["fps"], 24, "fps")
    _integer(brief["budget_brl"], 0, "budget")
    input_sha = _digest(brief)
    script = _script(brief)
    refs, characters, initial = _references(brief["references"])
    beats = _beats(brief["beats"], refs, initial)
    timeline = _clock(brief["clock"])

    # Explicit in-memory config: never load local config, environment or secrets.
    cfg = Config({"roteiro": {"tipo_conteudo": "ficcao"}, "imagens": {"estilo": style},
                  "video": {"palavras_por_cena": 55, "fps": 24, "largura": 1280,
                            "altura": 720}, "personagens": characters})
    board, explanation = build_storyboard(script, cfg)
    scenes = board.get("cenas", [])
    if len(scenes) != 3 or [s["id"] for s in scenes] != [1, 2, 3]:
        raise ValueError("storyboard: expected three real planned scenes")

    # The empty, in-memory registry is intentional: no model/provider is
    # authorized or established as eligible. Never use actual configuration.
    decisions = []
    registry = ProviderRegistry()
    for scene, beat, shot in zip(scenes, beats, timeline):
        expected_ids = {x for x in beat["refs"] if refs[x]["kind"] == "character"}
        actual_ids = {c["id"] for c in scene["personagens"]}
        if actual_ids != expected_ids:
            raise ValueError("storyboard: character reference mismatch")
        candidate, reason = METHODS[beat["intent"]]
        task_id = f"{ident}-shot-{scene['id']}"
        request = CapabilityRequest(
            task_id=task_id, capability=Capability.VIDEO_PRODUCTION.value,
            operation="render", editorial_profile_id="m4-05-fiction-offline",
            mode=RouteMode.AUTOMATIC, idempotency_key=_digest({"brief": input_sha, "scene": scene["id"]}),
            currency="BRL", privacy_class="local_only", require_commercial_use=True,
            allow_verified_zero_cost=False,
        )
        decision = decide_route(request, registry, grant=None)
        if decision.status.value != "BLOCKED" or decision.provider_id is not None:
            raise ValueError("offline contract: unexpected provider approval")
        decisions.append({
            **beat, "shot_id": shot["shot_id"],
            "candidate": candidate, "candidate_reason": reason,
            "candidate_status": "PLANNED_ONLY", "request_capability": request.capability,
            "request_operation": request.operation, "router_status": decision.status.value,
            "router_reason": decision.reason, "provider": None,
            "render_eligible": False, "dispatch_eligible": False,
        })
    # Instantiate the existing request and use the built-in renderer's pure
    # estimate only. No renderer validation, execution, probing or plugin load.
    request = RenderRequest(board=board, episode_dir=Path(".") / "NOT_MATERIALIZED",
                            config=cfg, run_id=ident)
    estimate = FFmpegRenderer().estimate(request)
    return {
        "schema": SCHEMA, "briefing_id": ident, "theme": theme, "input_sha256": input_sha,
        "script_source": brief["script_source"], "profile": "ficcao",
        "script_generation": "NOT_RUN", "storyboard": board, "storyboard_explanation": explanation,
        "clock_source": "SYNTHETIC_SAMPLE_CLOCK_NO_AUDIO", "timeline": timeline,
        "planned_frames": sum(x["frames"] for x in timeline),
        "symbolic_references": list(refs.values()), "scene_decisions": decisions,
        "render_contract_estimate": estimate, "media": "NOT_RUN", "publication_eligible": False,
        "execution_eligible": False, "incremental_cash_brl": 0,
    }
