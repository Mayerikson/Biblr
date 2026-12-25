#!/usr/bin/env python3
"""Mostra qual ferramenta o motor escolheria em cada tarefa do MVP3. Não chama nenhuma delas.

    python scripts/mvp3_routes.py                      # rota normal do episódio interno
    python scripts/mvp3_routes.py --sem gemma-12b      # e se esta opção cair?
    python scripts/mvp3_routes.py --voz-autorizada     # simula a autorização do episódio
    python scripts/mvp3_routes.py --publicar           # exige direito comercial em tudo

Os registros ficam em config/rotas-mvp3.toml. A escolha é do roteador que já existe (vbp.multimodal).
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vbp.budget import Budget, BudgetExceeded  # noqa: E402
from vbp.multimodal import (  # noqa: E402
    AuthorizationGrant, CapabilityRequest, RouteMode, decide_route, registry_from_config,
)
from vbp.production_feasibility import preview_production  # noqa: E402

RECORDS = ROOT / "config" / "rotas-mvp3.toml"


def load(path: Path = RECORDS) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def plan(records: dict, *, now: datetime, without: tuple[str, ...] = (), publish: bool = False,
         voice_authorized: bool = False) -> list[dict]:
    """Uma linha por tarefa. Opção reprovada nunca vira plano B: sem rota, a tarefa para."""
    providers = records["multimodal"]["providers"]
    unknown = set(without) - set(providers)
    if unknown:
        raise ValueError(f"opção desconhecida: {', '.join(sorted(unknown))}")
    registry = registry_from_config({"multimodal": {"providers": {
        key: {**value, "provider_id": key, "enabled": value.get("enabled", False) and key not in without}
        for key, value in providers.items()}}})
    limits = records["orcamento"]
    budget = Budget(max_llm_calls=limits["max_chamadas_llm"], max_tokens_est=limits["max_tokens_estimados"],
                    max_cost_brl=limits["max_custo_brl"], max_retries_per_stage=limits["max_tentativas_por_etapa"])
    rows = []
    for task in records["tarefas"]:
        request = CapabilityRequest(
            task_id=task["id"], capability=task["capacidade"], operation=task["operacao"],
            editorial_profile_id="mvp3-atlas", mode=RouteMode.AUTOMATIC, idempotency_key=f"rota-{task['id']}",
            min_quality=task["qualidade_minima"], currency="BRL", require_commercial_use=publish,
            allow_verified_zero_cost=not task.get("exige_autorizacao", False))
        grant = None
        if task.get("exige_autorizacao") and voice_authorized:
            chosen = next(iter(registry.matching(request.capability, request.operation)))
            grant = AuthorizationGrant(
                grant_id="simulada", provider_id=chosen.provider_id, model_id=chosen.model_id,
                capability=request.capability, operation=request.operation, max_cost="0", currency="BRL",
                approved_by="simulacao", approved_at=now, expires_at=now + timedelta(hours=48))
        decision = decide_route(request, registry, grant=grant, now=now)
        status, reason = decision.status.value, decision.reason
        if status == "PASS" and task["capacidade"] == "text" and providers[decision.provider_id]["tipo"] != "codigo":
            checked = preview_production(request, registry, budget, tokens_est=task["tokens_por_chamada"], now=now)
            if checked["status"] != "READY_FOR_HUMAN_REVIEW":
                status, reason = "BLOCKED", checked["reason"]
            else:
                try:  # o teto vale para o episódio inteiro, não por tarefa
                    for _ in range(task["chamadas_maximas"]):
                        budget.reserve_llm(task["tokens_por_chamada"], 0.0)
                except BudgetExceeded as exc:
                    status, reason = "BLOCKED", str(exc)
        rows.append({"tarefa": task["id"], "status": status, "opcao": decision.provider_id,
                     "tipo": providers[decision.provider_id]["tipo"] if decision.provider_id else None,
                     "nota": providers[decision.provider_id]["base_da_nota"] if decision.provider_id else None,
                     "estado": task["estado"], "limite": task["limite"], "motivo": reason, "se_falhar": task["se_falhar"],
                     "recusadas": {item.provider_id: item.reason for item in decision.considered if not item.eligible}})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sem", action="append", default=[], metavar="OPCAO")
    parser.add_argument("--publicar", action="store_true")
    parser.add_argument("--voz-autorizada", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        rows = plan(load(), now=datetime.now(timezone.utc), without=tuple(args.sem), publish=args.publicar,
                    voice_authorized=args.voz_autorizada)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    for row in rows:
        print(f"{row['tarefa']:<14} {row['status']:<15} {row['opcao'] or '-':<16} {row['tipo'] or ''}")
        if row["nota"]:
            print(f"{'':<14} nota: {row['nota']}")
        if row["status"] != "PASS":
            print(f"{'':<14} {row['motivo']} | {row['se_falhar']}")
        for name, reason in row["recusadas"].items():
            print(f"{'':<14}   fora: {name} ({reason})")
    print("\nNenhuma ferramenta foi chamada. Custo: R$ 0.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
