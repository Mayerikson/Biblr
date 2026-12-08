"""Orquestrador: executa as etapas de um episódio com estado, idempotência, orçamento e observabilidade.

PAUTA → ROTEIRO → STORYBOARD → [gate humano] → IMAGENS → NARRACAO → RENDER → PUBLICACAO

Cada etapa:
- calcula o hash das entradas; se o artefato existe com o mesmo hash → SKIPPED (não refaz nem paga de novo);
- roda dentro de obs.span() (duração, status, motivo, run_id);
- grava <artefato>.explain.json com as decisões;
- respeita o orçamento (BudgetExceeded → BLOCKED com diagnóstico).
"""
from __future__ import annotations

import json
from pathlib import Path

from . import approval, media, publish, script as script_mod, storyboard as sb_mod
from .budget import Budget, BudgetExceeded
from .config import ROOT, Config
from .llm import LLMClient, LLMError, Provider, build_providers
from .obs import Observer, StageResult
from .state import State, sha256_text
from .renderers import RenderRequest, load_renderer
from .policy import ActionRequest, DecisionStatus, PolicyEngine, RiskClass, ToolRegistry, ToolSpec

STORYBOARD_RULES_VERSION = "4"  # invalida storyboards sem classificação visual híbrida


class Pipeline:
