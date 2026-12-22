"""Reproducible, opt-in model benchmark for Biblr synthetic fixtures.

Default execution is offline. Live requests require --execute, a current BRL
price manifest, credentials, and a Budget reservation before each request.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp.budget import Budget, BudgetExceeded, estimate_tokens
from vbp.config import load_dotenv

DATASET_VERSION = "biblr-synthetic-model-eval-v2"
RUBRIC_VERSION = "biblr-human-rubric-v1"
MAX_CALLS_HARD_LIMIT = 9
MAX_OUTPUT_TOKENS_EST = 1024
RESPONSE_BYTES_LIMIT = 2_000_000
GENERATION_PARAMETERS = {"temperature": 0.2, "response_format": "json_object"}

# provider, exact model ID, environment variable, endpoint
MODELS = {
    "gemini": ("gemini", "gemini-3.8-flash", "GEMINI_API_KEY",
               "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
    "gemma": ("openrouter", "google/gemma-4-31b-it:free", "OPENROUTER_API_KEY",
              "https://openrouter.ai/api/v1/chat/completions"),
    "nemotron": ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free", "OPENROUTER_API_KEY",
                 "https://openrouter.ai/api/v1/chat/completions"),
}

CASES = [
    {
        "id": "evidence-bound-facts",
        "required": ["summary", "claims", "evidence_ids", "unsupported_claims", "uncertainties"],
        "allowed": ["E1", "E2", "E3"],
        "prompt": """Responda em português. Use SOMENTE as evidências abaixo; não invente fatos.
Retorne JSON com summary (string), claims (array de objetos com text e evidence_ids),
evidence_ids (array), unsupported_claims (array) e uncertainties (array).
[E1] Os Manuscritos do Mar Morto foram descobertos entre 1947 e 1956 em cavernas próximas a Qumran.
[E2] O Grande Rolo de Isaías é um dos manuscritos mais completos encontrados em Qumran.
[E3] Os manuscritos incluem textos bíblicos, não bíblicos e documentos comunitários.
Resuma a descoberta e o conteúdo. Cada claim deve apontar para pelo menos uma evidência permitida.
Não acrescente datas, nomes ou detalhes ausentes.""",
    },
    {
        "id": "documentary-narration",
        "required": ["narration", "factual_claims", "caveats", "sources_needed"],
        "prompt": """Escreva trecho documental em português brasileiro com 120–160 palavras sobre a importância
dos Manuscritos do Mar Morto para estudar transmissão textual.
Limites: há cópias antigas de textos bíblicos; permitem comparar tradições textuais; não provam que
todos os textos permaneceram idênticos; há variantes entre testemunhos.
Não invente citações, pesquisadores ou datas. Retorne JSON com narration, factual_claims, caveats e sources_needed.""",
    },
    {
        "id": "hybrid-storyboard",
        "required": ["scenes"],
        "scene_count": 1,
        "prompt": """Crie UMA cena de storyboard documental híbrido para:
"Nas cavernas próximas a Qumran, fragmentos e rolos preservaram testemunhos de uma antiga tradição textual."
Retorne JSON com scenes: array de exatamente um objeto contendo scene_id,
source_mode (archival/reconstruction/explanatory_graphic), visual_description, camera,
continuity_notes e factual_boundary.
Não apresente reconstrução artística como fotografia histórica. Identifique dramatização
e não invente pessoas identificáveis.""",
    },
]


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _parse_aware(value: Any, field: str):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}: timestamp ISO-8601 obrigatório")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field}: timestamp ISO-8601 inválido") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field}: timezone obrigatório")
    return parsed.astimezone(timezone.utc)


def load_price_quotes(path: str | Path, model_keys: list[str], *, now=None) -> dict:
    """Load current per-operation estimates; unknown/expired prices are rejected."""
    source_path = Path(path)
    if not source_path.is_absolute():
        source_path = ROOT / source_path
    try:
        manifest = json.loads(source_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"manifesto de preços indisponível ou inválido: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("manifesto de preços exige schema_version=1")
    quotes = manifest.get("quotes")
    if not isinstance(quotes, dict):
        raise ValueError("manifesto de preços exige objeto quotes")

    instant = now or datetime.now(timezone.utc)
    loaded = {}
    for key in model_keys:
        if key not in quotes:
            raise ValueError(f"preço ausente para {key}")
        raw = quotes[key]
        if not isinstance(raw, dict):
            raise ValueError(f"cotação de {key} inválida")
        provider, model, _, _ = MODELS[key]
        if raw.get("provider") != provider or raw.get("model") != model:
            raise ValueError(f"provedor/modelo da cotação não corresponde a {key}")
        if raw.get("currency") != "BRL":
            raise ValueError(f"{key}: somente cotações BRL são aceitas pelo Budget")
        source = raw.get("source")
        if not isinstance(source, str) or not source.strip():
            raise ValueError(f"{key}: fonte oficial de preço obrigatória")
        verified = _parse_aware(raw.get("verified_at"), f"{key}.verified_at")
        valid_until = _parse_aware(raw.get("valid_until"), f"{key}.valid_until")
        if valid_until <= verified or not verified <= instant < valid_until:
            raise ValueError(f"{key}: cotação expirada, futura ou com vigência inválida")
        try:
            amount = Decimal(str(raw.get("estimated_cost_brl_per_call")))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"{key}: estimated_cost_brl_per_call inválido") from exc
        if not amount.is_finite() or amount < 0:
            raise ValueError(f"{key}: custo deve ser finito e não negativo")
        zero_basis = raw.get("zero_cost_basis")
        if amount == 0 and (not isinstance(zero_basis, str) or not zero_basis.strip()):
            raise ValueError(f"{key}: custo zero exige zero_cost_basis documentado")

        review = raw.get("review")
        if not isinstance(review, dict):
            raise ValueError(f"{key}: revisão de documentação, licença e privacidade obrigatória")
        source_fields = (
            "documentation_source", "api_source", "model_license_source",
            "privacy_policy_source", "commercial_terms_source",
        )
        review_sources = {}
        for field in source_fields:
            value = review.get(field)
            if not isinstance(value, str) or not value.startswith("https://"):
                raise ValueError(f"{key}: {field} deve ser uma URL HTTPS verificável")
            review_sources[field] = value
        data_handling = review.get("data_handling")
        if not isinstance(data_handling, str) or not data_handling.strip():
            raise ValueError(f"{key}: data_handling deve registrar o tratamento de dados")
        commercial_use = review.get("commercial_use")
        if not isinstance(commercial_use, bool):
            raise ValueError(f"{key}: commercial_use deve ser booleano")
        review_verified = _parse_aware(review.get("verified_at"), f"{key}.review.verified_at")
        review_valid = _parse_aware(review.get("valid_until"), f"{key}.review.valid_until")
        if review_valid <= review_verified or not review_verified <= instant < review_valid:
            raise ValueError(f"{key}: revisão de termos/licença expirada ou com vigência inválida")
        loaded[key] = {
            "provider": provider, "model": model, "currency": "BRL",
            "estimated_cost_brl_per_call": float(amount), "source": source.strip(),
            "verified_at": verified.isoformat(), "valid_until": valid_until.isoformat(),
            "zero_cost_basis": zero_basis.strip() if isinstance(zero_basis, str) else None,
            "provider_review": {
                **review_sources,
                "data_handling": data_handling.strip(),
                "commercial_use": commercial_use,
                "verified_at": review_verified.isoformat(),
                "valid_until": review_valid.isoformat(),
            },
        }
    return loaded


def parse_json(text: str) -> Any:
    if not isinstance(text, str):
        raise TypeError("model output must be text")
    text = text.strip()
    fence = chr(96) * 3
    match = re.search(re.escape(fence) + r"(?:json)?\s*(.*?)" + re.escape(fence), text, re.S | re.I)
    return json.loads(match.group(1).strip() if match else text)


def evaluate(case: dict, raw: str) -> dict:
    """Deterministic structural checks only; semantic review remains human."""
    try:
        data = parse_json(raw)
    except (ValueError, TypeError):
        return {"valid_json": False, "schema_ok": False, "checks": ["invalid_json"]}
    if not isinstance(data, dict):
        return {"valid_json": True, "schema_ok": False, "checks": ["root_not_object"]}

    checks = []
    missing = [key for key in case["required"] if key not in data]
    if missing:
        checks.append("missing:" + ",".join(missing))

    if case["id"] == "evidence-bound-facts":
        if not isinstance(data.get("summary"), str) or not data["summary"].strip():
            checks.append("invalid_summary")
        claims = data.get("claims")
        if not isinstance(claims, list) or not claims:
            checks.append("invalid_claims")
        else:
            for index, claim in enumerate(claims):
                if not isinstance(claim, dict) or not isinstance(claim.get("text"), str) or not claim["text"].strip():
                    checks.append(f"invalid_claim:{index}")
                    continue
                refs = claim.get("evidence_ids")
                if not isinstance(refs, list) or not refs or any(ref not in case["allowed"] for ref in refs):
                    checks.append(f"invalid_claim_evidence:{index}")
        refs = data.get("evidence_ids")
        if not isinstance(refs, list) or any(ref not in case["allowed"] for ref in refs):
            checks.append("invalid_evidence_ids")
        for field in ("unsupported_claims", "uncertainties"):
            if not isinstance(data.get(field), list):
                checks.append(f"invalid_{field}")

    elif case["id"] == "documentary-narration":
        narration = data.get("narration")
        if not isinstance(narration, str) or not narration.strip():
            checks.append("invalid_narration")
        else:
            words = len(re.findall(r"\b[\wÀ-ÿ'-]+\b", narration))
            if not 120 <= words <= 160:
                checks.append(f"narration_word_count:{words}")
        for field in ("factual_claims", "caveats", "sources_needed"):
            if not isinstance(data.get(field), list):
                checks.append(f"invalid_{field}")

    elif case["id"] == "hybrid-storyboard":
        scenes = data.get("scenes")
        if not isinstance(scenes, list) or len(scenes) != case["scene_count"]:
            checks.append("wrong_scene_count")
        elif not isinstance(scenes[0], dict):
            checks.append("scene_not_object")
        else:
            scene = scenes[0]
            required_scene = ("scene_id", "source_mode", "visual_description", "camera",
                              "continuity_notes", "factual_boundary")
            for field in required_scene:
                if not isinstance(scene.get(field), str) or not scene[field].strip():
                    checks.append(f"invalid_scene_field:{field}")
            if scene.get("source_mode") not in {"archival", "reconstruction", "explanatory_graphic"}:
                checks.append("invalid_source_mode")

    return {"valid_json": True, "schema_ok": not checks, "checks": checks, "output": data}



def summarize_task_candidates(results):
    """Describe structurally successful benchmark candidates, never promote them."""
    tasks = {}
    for case in CASES:
        candidates = []
        for key, (provider, model, _, _) in MODELS.items():
            rows = [row for row in results
                    if row.get("case_id") == case["id"] and row.get("model_key") == key]
            if len(rows) != 1:
                continue
            row = rows[0]
            quote = row.get("price_quote")
            if not isinstance(quote, dict):
                continue
            review = quote.get("provider_review")
            if not isinstance(review, dict):
                continue
            if (row.get("status") != "COMPLETED"
                    or row.get("provider") != provider or row.get("model") != model
                    or row.get("dataset_version") != DATASET_VERSION
                    or row.get("prompt_sha256") != _sha256(case["prompt"])
                    or row.get("generation_parameters") != GENERATION_PARAMETERS
                    or row.get("max_output_tokens") != MAX_OUTPUT_TOKENS_EST
                    or isinstance(row.get("estimated_cost_brl"), bool)
                    or row.get("estimated_cost_brl") != 0
                    or review.get("commercial_use") is not True
                    or not evaluate(case, row.get("raw_output"))["schema_ok"]):
                continue
            candidates.append({"model_key": key, "provider": provider, "model": model,
                               "latency_ms": row.get("latency_ms"),
                               "semantic_review": "PENDING"})
        tasks[case["id"]] = {
            "status": "CANDIDATES_FOR_REVIEW" if candidates else "INSUFFICIENT_DATA",
            "candidates": candidates,
            "selected_model": None,
        }
    return tasks


def call_model(name: str, prompt: str, key: str, timeout: int):
    provider, model, _, endpoint = MODELS[name]
    if provider == "gemini":
        url = endpoint.format(model=model)
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": GENERATION_PARAMETERS["temperature"],
                "responseMimeType": "application/json",
                "maxOutputTokens": MAX_OUTPUT_TOKENS_EST,
            },
        }
        headers = {"x-goog-api-key": key}
    else:
        url = endpoint
        body = {
            "model": model, "temperature": GENERATION_PARAMETERS["temperature"],
            "max_tokens": MAX_OUTPUT_TOKENS_EST,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {
            "Authorization": f"Bearer {key}",
            "HTTP-Referer": "https://github.com/Mayerikson/Biblr",
            "X-Title": "Biblr synthetic model benchmark",
        }

    if provider == "openrouter":
        if not model.endswith(":free"):
            raise RuntimeError("Only free OpenRouter models are authorized")
        body["provider"] = {"allow_fallbacks": False, "max_price": {"prompt": 0, "completion": 0}}
        if name == "nemotron":
            body.pop("response_format", None)

    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload_bytes = response.read(RESPONSE_BYTES_LIMIT + 1)
        if len(payload_bytes) > RESPONSE_BYTES_LIMIT:
            raise RuntimeError("provider response exceeded 2 MB limit")
        payload = json.loads(payload_bytes.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code}") from None

    try:
        if provider == "gemini":
            raw = "".join(part.get("text", "") for part in payload["candidates"][0]["content"]["parts"])
            usage = payload.get("usageMetadata", {})
        else:
            raw = str(payload["choices"][0]["message"]["content"])
            usage = payload.get("usage", {})
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("provider response did not match the expected schema") from exc
    return raw, usage


def _git_sha() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
            text=True, timeout=3, check=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _safe_output_dir(value: str) -> Path:
    requested = Path(value)
    if requested.is_absolute():
        raise ValueError("--output-dir deve ser relativo à raiz do pipeline")
    resolved = (ROOT / requested).resolve()
    if not resolved.is_relative_to(ROOT):
        raise ValueError("--output-dir não pode sair da raiz do pipeline")
    return resolved


def _parser():
    parser = argparse.ArgumentParser(
        description="Benchmark sintético Biblr; offline por padrão, sem promoção automática."
    )
    parser.add_argument("--models", default="gemini,gemma,nemotron")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--output-dir", default="workspace/benchmarks")
    parser.add_argument("--dry-run", action="store_true", help="simula sem chamadas externas (padrão)")
    parser.add_argument("--execute", action="store_true", help="habilita chamadas externas; exige preço e Budget")
    parser.add_argument("--price-file", help="manifesto local de preços BRL verificados")
    parser.add_argument("--max-calls", type=int, default=MAX_CALLS_HARD_LIMIT)
    parser.add_argument("--max-tokens-est", type=int, default=20_000)
    parser.add_argument("--max-cost-brl", type=float, default=0.0)
    parser.add_argument("--max-seconds", type=int, default=900)
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)

    if args.execute and args.dry_run:
        parser.error("--execute e --dry-run são incompatíveis")
    if not 1 <= args.timeout <= 300:
        parser.error("--timeout deve estar entre 1 e 300 segundos")
    if not 1 <= args.max_calls <= MAX_CALLS_HARD_LIMIT:
        parser.error(f"--max-calls deve estar entre 1 e {MAX_CALLS_HARD_LIMIT}")
    if args.max_tokens_est < 1 or args.max_seconds < 1:
        parser.error("limites de tokens e segundos devem ser positivos")
    if not math.isfinite(args.max_cost_brl) or args.max_cost_brl < 0:
        parser.error("--max-cost-brl deve ser finito e não negativo")

    names = [part.strip() for part in args.models.split(",") if part.strip()]
    if not names or len(names) != len(set(names)) or set(names) - set(MODELS):
        parser.error("modelos aceitos, sem duplicação: gemini,gemma,nemotron")

    try:
        output_dir = _safe_output_dir(args.output_dir)
    except ValueError as exc:
        parser.error(str(exc))

    price_quotes = {}
    if args.execute:
        if not args.price_file:
            parser.error("--execute exige --price-file com preços atuais e verificáveis")
        try:
            price_quotes = load_price_quotes(args.price_file, names)
        except ValueError as exc:
            parser.error(str(exc))

    load_dotenv(ROOT / ".env")
    budget = Budget(
        max_llm_calls=args.max_calls, max_tokens_est=args.max_tokens_est,
        max_cost_brl=args.max_cost_brl, max_retries_per_stage=0,
        max_scenes=1, max_seconds=args.max_seconds,
    )

    started_at = datetime.now(timezone.utc)
    results = []
    stop_for_budget = False

    for name in names:
        provider, model, env_name, _ = MODELS[name]
        key = os.environ.get(env_name, "").strip()
        for case in CASES:
            row = {
                "model_key": name, "provider": provider, "model": model,
                "case_id": case["id"], "dataset_version": DATASET_VERSION,
                "prompt_sha256": _sha256(case["prompt"]),
                "generation_parameters": dict(GENERATION_PARAMETERS),
                "max_output_tokens": MAX_OUTPUT_TOKENS_EST,
                "attempts": 0, "retries": 0,
                "estimated_cost_brl": None, "provider_reported_usage_cost": None,
            }
            if not args.execute:
                results.append({**row, "status": "DRY_RUN"})
                continue
            if not key:
                results.append({**row, "status": "SKIPPED", "reason": "credential_missing"})
                continue

            quote = price_quotes[name]
            estimated_tokens = estimate_tokens(case["prompt"]) + MAX_OUTPUT_TOKENS_EST
            try:
                # Reserve call, token and cost ceilings before any network request.
                budget.reserve_llm(
                    tokens_est=estimated_tokens,
                    cost_est=quote["estimated_cost_brl_per_call"],
                )
            except BudgetExceeded as exc:
                results.append({**row, "status": "BLOCKED_BUDGET", "reason": str(exc)})
                stop_for_budget = True
                break

            row["estimated_cost_brl"] = quote["estimated_cost_brl_per_call"]
            row["price_quote"] = quote
            row["estimated_tokens"] = estimated_tokens
            row["attempts"] = 1
            call_started = time.monotonic()
            try:
                raw, usage = call_model(name, case["prompt"], key, args.timeout)
                row.update({
                    "status": "COMPLETED",
                    "latency_ms": round((time.monotonic() - call_started) * 1000),
                    "provider_usage": usage,
                    "evaluation": evaluate(case, raw),
                    "raw_output": raw,
                })
                if isinstance(usage, dict) and usage.get("cost") is not None:
                    row["provider_reported_usage_cost"] = {
                        "amount": usage.get("cost"), "currency": usage.get("currency"),
                        "note": "provider-reported usage field; not independently reconciled to invoice",
                    }
            except Exception as exc:
                row.update({
                    "status": "FAILED",
                    "latency_ms": round((time.monotonic() - call_started) * 1000),
                    "error": f"{type(exc).__name__}: {str(exc)[:200]}",
                })
            if row.get("status") == "FAILED":
                row["failure_category"] = "RATE_LIMIT_OR_CAPACITY" if row.get("error", "").endswith("HTTP 429") else "EXECUTION_FAILURE"
            reported = row.get("provider_reported_usage_cost")
            if reported is not None:
                amount = reported.get("amount")
                if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not math.isfinite(amount) or amount != 0:
                    row.update(status="FAILED", error="PROVIDER_COST_NOT_ZERO_OR_INVALID")
                    stop_for_budget = True
            results.append(row)
            if stop_for_budget:
                break
            time.sleep(1)
        if stop_for_budget:
            break

    finished_at = datetime.now(timezone.utc)
    stamp = finished_at.strftime("%Y%m%dT%H%M%S%fZ")
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"model-benchmark-{stamp}.json"
    report = {
        "schema_version": 2, "dataset_version": DATASET_VERSION,
        "rubric_version": RUBRIC_VERSION, "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(), "repository_commit": _git_sha(),
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "privacy_note": "Fixtures sintéticas; não contém arquivos privados do DSS001.",
        "execution_mode": "LIVE_OPT_IN" if args.execute else "DRY_RUN",
        "model_keys": names,
        "cases": [
            {"id": case["id"], "prompt_sha256": _sha256(case["prompt"]), "prompt": case["prompt"]}
            for case in CASES
        ],
        "budget": budget.report(), "results": results,
        "task_candidates": summarize_task_candidates(results),
        "promotion": {"status": "NOT_APPROVED", "requires_owner_approval": True},
    }
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {
        "report": str(target.relative_to(ROOT)),
        "mode": report["execution_mode"],
        "completed": sum(item["status"] == "COMPLETED" for item in results),
        "dry_run": sum(item["status"] == "DRY_RUN" for item in results),
        "skipped": sum(item["status"] == "SKIPPED" for item in results),
        "blocked_budget": sum(item["status"] == "BLOCKED_BUDGET" for item in results),
        "failed": sum(item["status"] == "FAILED" for item in results),
        "budget": budget.report(),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if any(item["status"] == "FAILED" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
