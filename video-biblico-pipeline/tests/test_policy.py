import pytest

from vbp.policy import (
    ActionRequest,
    DecisionStatus,
    PolicyEngine,
    RiskClass,
    ToolRegistry,
    ToolSpec,
)


def engine():
    return PolicyEngine(ToolRegistry([
        ToolSpec("research.search", "1", RiskClass.READ, frozenset({"research.read"})),
        ToolSpec("content.draft", "1", RiskClass.DRAFT, frozenset({"content.write"})),
        ToolSpec("workspace.write", "1", RiskClass.LOCAL_WRITE, frozenset({"workspace.write"})),
        ToolSpec("youtube.publish", "1", RiskClass.EXTERNAL_SIDE_EFFECT, frozenset({"youtube.publish"})),
        ToolSpec("disabled.tool", "1", RiskClass.READ, enabled=False),
    ]))


def test_registered_read_tool_is_allowed():
    decision = engine().evaluate(ActionRequest("research.search", frozenset({"research.read"})))
    assert decision.status is DecisionStatus.ALLOW


def test_unknown_tool_fails_closed():
    decision = engine().evaluate(ActionRequest("shell.execute"))
    assert decision.status is DecisionStatus.DENY
    assert "não registrada" in decision.reason


def test_disabled_tool_is_denied():
    decision = engine().evaluate(ActionRequest("disabled.tool"))
    assert decision.status is DecisionStatus.DENY


def test_ungranted_permission_is_denied():
    decision = engine().evaluate(ActionRequest("research.search", frozenset({"filesystem.write"})))
    assert decision.status is DecisionStatus.DENY


def test_external_side_effect_requires_human_approval():
    decision = engine().evaluate(ActionRequest("youtube.publish", frozenset({"youtube.publish"})))
    assert decision.status is DecisionStatus.REQUIRE_APPROVAL


def test_external_side_effect_with_valid_approval_reference_is_allowed():
    decision = engine().evaluate(ActionRequest(
        "youtube.publish",
        frozenset({"youtube.publish"}),
        human_approval_id="approval-123",
        approval_valid=True,
    ))
    assert decision.status is DecisionStatus.ALLOW


def test_approval_flag_without_reference_is_not_enough():
    decision = engine().evaluate(ActionRequest(
        "youtube.publish", frozenset({"youtube.publish"}), approval_valid=True
    ))
    assert decision.status is DecisionStatus.REQUIRE_APPROVAL


def test_tool_spec_rejects_invalid_id_and_untyped_risk():
    with pytest.raises(ValueError):
        ToolSpec("../shell", "1", RiskClass.READ)
    with pytest.raises(ValueError):
        ToolSpec("tool.valid", "1", "EXTERNAL_SIDE_EFFECT")


def test_registry_rejects_duplicate_tools():
    spec = ToolSpec("tool.read", "1", RiskClass.READ)
    with pytest.raises(ValueError):
        ToolRegistry([spec, spec])


def test_engine_rejects_invalid_request_shape():
    decision = engine().evaluate(object())
    assert decision.status is DecisionStatus.DENY
