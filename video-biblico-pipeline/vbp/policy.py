"""Deterministic, fail-closed policy core for registered Biblr capabilities.

This module evaluates proposed actions. It does not execute tools and does not
treat an LLM statement as human approval.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re


class RiskClass(str, Enum):
    READ = "READ"
    DRAFT = "DRAFT"
    LOCAL_WRITE = "LOCAL_WRITE"
    EXTERNAL_SIDE_EFFECT = "EXTERNAL_SIDE_EFFECT"


class DecisionStatus(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


_SAFE_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")


@dataclass(frozen=True)
class ToolSpec:
    tool_id: str
    version: str
    risk_class: RiskClass
    permissions: frozenset[str] = frozenset()
    approval_required: bool = False
    enabled: bool = True
    max_calls_per_run: int = 1

    def __post_init__(self) -> None:
        if not _SAFE_ID.fullmatch(self.tool_id):
            raise ValueError("tool_id inválido")
        if not self.version or not isinstance(self.version, str):
            raise ValueError("version inválida")
        if not isinstance(self.risk_class, RiskClass):
            raise ValueError("risk_class inválida")
        if any(not isinstance(p, str) or not _SAFE_ID.fullmatch(p) for p in self.permissions):
            raise ValueError("permission inválida")
        if isinstance(self.max_calls_per_run, bool) or self.max_calls_per_run < 1:
            raise ValueError("max_calls_per_run deve ser >= 1")


@dataclass(frozen=True)
class ActionRequest:
    tool_id: str
    requested_permissions: frozenset[str] = frozenset()
    human_approval_id: str | None = None
    # This is only a reference to an approval record. The caller must validate
    # the record and its payload binding before setting approval_valid=True.
    approval_valid: bool = False


@dataclass(frozen=True)
class PolicyDecision:
    status: DecisionStatus
    reason: str
    tool_id: str
    risk_class: RiskClass | None = None


class ToolRegistry:
    """Explicit allowlist. Unknown or duplicate tool IDs are rejected."""

    def __init__(self, tools: tuple[ToolSpec, ...] | list[ToolSpec] = ()):
        self._tools: dict[str, ToolSpec] = {}
        for spec in tools:
            if spec.tool_id in self._tools:
                raise ValueError(f"tool duplicada: {spec.tool_id}")
            self._tools[spec.tool_id] = spec

    def get(self, tool_id: str) -> ToolSpec | None:
        return self._tools.get(tool_id)

    def all(self) -> tuple[ToolSpec, ...]:
        return tuple(self._tools[key] for key in sorted(self._tools))


class PolicyEngine:
    """Pure policy evaluator; it never invokes a tool or performs I/O."""

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def evaluate(self, request: ActionRequest) -> PolicyDecision:
        if not isinstance(request, ActionRequest) or not isinstance(request.tool_id, str):
            return PolicyDecision(DecisionStatus.DENY, "requisição inválida", "", None)

        spec = self.registry.get(request.tool_id)
        if spec is None:
            return PolicyDecision(DecisionStatus.DENY, "ferramenta não registrada", request.tool_id)
        if not spec.enabled:
            return PolicyDecision(DecisionStatus.DENY, "ferramenta desabilitada", spec.tool_id, spec.risk_class)
        if not isinstance(request.requested_permissions, frozenset):
            return PolicyDecision(DecisionStatus.DENY, "permissões solicitadas inválidas", spec.tool_id, spec.risk_class)
        if not request.requested_permissions.issubset(spec.permissions):
            return PolicyDecision(DecisionStatus.DENY, "permissão não concedida à ferramenta", spec.tool_id, spec.risk_class)

        needs_approval = spec.approval_required or spec.risk_class is RiskClass.EXTERNAL_SIDE_EFFECT
        if needs_approval:
            if not request.human_approval_id or not request.approval_valid:
                return PolicyDecision(
                    DecisionStatus.REQUIRE_APPROVAL,
                    "aprovação humana válida e vinculada à ação é obrigatória",
                    spec.tool_id,
                    spec.risk_class,
                )

        return PolicyDecision(DecisionStatus.ALLOW, "política satisfeita", spec.tool_id, spec.risk_class)
