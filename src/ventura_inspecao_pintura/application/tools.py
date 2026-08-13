"""Typed tool catalog with authorization policy."""

from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

from .guardrails import GuardrailAction, GuardrailContext, GuardrailPolicy, evaluate_guardrails

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT")
ToolHandler = Callable[[InputT], OutputT | Awaitable[OutputT]]


class ToolInvocationError(RuntimeError):
    pass


class StrictToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


@dataclass(frozen=True)
class ToolDefinition(Generic[InputT, OutputT]):
    name: str
    description: str
    input_model: type[InputT]
    handler: ToolHandler[InputT, OutputT]
    side_effects: bool = False
    categories: tuple[str, ...] = ()

    def schema(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_model.model_json_schema(),
        }


@dataclass
class ToolRegistry:
    policy: GuardrailPolicy = field(default_factory=GuardrailPolicy)
    _tools: dict[str, ToolDefinition[Any, Any]] = field(default_factory=dict)

    def register(self, definition: ToolDefinition[Any, Any]) -> None:
        if definition.name in self._tools:
            raise ValueError(f"tool already registered: {definition.name}")
        self._tools[definition.name] = definition

    def list_schemas(self) -> list[dict[str, Any]]:
        return [tool.schema() for tool in self._tools.values()]

    async def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        human_approved: bool = False,
    ) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolInvocationError(f"unknown tool: {name}")

        decision = evaluate_guardrails(
            self.policy,
            GuardrailContext(
                current_loop=0,
                elapsed_seconds=0,
                tool_name=name,
                human_approved=human_approved,
            ),
        )
        if decision.action != GuardrailAction.ALLOW:
            raise ToolInvocationError(decision.reason)

        validated = tool.input_model.model_validate(arguments)
        result = tool.handler(validated)
        if inspect.isawaitable(result):
            return await result
        return result
