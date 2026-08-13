"""Execution guardrails for agent workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class GuardrailAction(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    REQUIRE_HUMAN = "require_human"


@dataclass(frozen=True)
class GuardrailPolicy:
    max_loops: int = 8
    timeout_seconds: float = 60.0
    max_tokens: int | None = None
    allowed_models: frozenset[str] = field(default_factory=frozenset)
    forbidden_patterns: tuple[str, ...] = ()
    approval_required_tools: frozenset[str] = field(
        default_factory=lambda: frozenset({"approve_inspection", "close_nonconformity"})
    )

    def __post_init__(self) -> None:
        if self.max_loops < 1:
            raise ValueError("max_loops must be positive")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")


@dataclass(frozen=True)
class GuardrailContext:
    current_loop: int
    elapsed_seconds: float
    token_usage: int = 0
    model: str | None = None
    content: str = ""
    tool_name: str | None = None
    human_approved: bool = False


@dataclass(frozen=True)
class GuardrailDecision:
    action: GuardrailAction
    reason: str
    policy_id: str | None = None

    @property
    def allowed(self) -> bool:
        return self.action == GuardrailAction.ALLOW


def evaluate_guardrails(policy: GuardrailPolicy, context: GuardrailContext) -> GuardrailDecision:
    if context.current_loop >= policy.max_loops:
        return GuardrailDecision(GuardrailAction.BLOCK, "maximum loop count reached", "max_loops")
    if context.elapsed_seconds >= policy.timeout_seconds:
        return GuardrailDecision(GuardrailAction.BLOCK, "execution timeout reached", "timeout")
    if policy.max_tokens is not None and context.token_usage > policy.max_tokens:
        return GuardrailDecision(GuardrailAction.BLOCK, "token budget exceeded", "token_budget")
    if policy.allowed_models and context.model not in policy.allowed_models:
        return GuardrailDecision(GuardrailAction.BLOCK, "model is not authorized", "allowed_models")

    normalized = context.content.casefold()
    for pattern in policy.forbidden_patterns:
        if pattern.casefold() in normalized:
            return GuardrailDecision(
                GuardrailAction.BLOCK,
                f"content matched forbidden pattern: {pattern}",
                "forbidden_patterns",
            )

    if (
        context.tool_name in policy.approval_required_tools
        and not context.human_approved
    ):
        return GuardrailDecision(
            GuardrailAction.REQUIRE_HUMAN,
            f"tool {context.tool_name} requires human approval",
            "human_approval",
        )

    return GuardrailDecision(GuardrailAction.ALLOW, "all guardrails satisfied")
