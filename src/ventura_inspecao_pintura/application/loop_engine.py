"""Deterministic asynchronous loop engine."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Generic, TypeVar

from .guardrails import GuardrailContext, GuardrailPolicy, evaluate_guardrails

T = TypeVar("T")


class LoopStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    MAX_LOOPS_EXCEEDED = "max_loops_exceeded"
    AWAITING_HUMAN = "awaiting_human"


@dataclass
class LoopContext(Generic[T]):
    input_data: T
    current_loop: int = 0
    token_usage: int = 0
    results: list[T] = field(default_factory=list)
    started_at: float = field(default_factory=time.monotonic)

    @property
    def elapsed_seconds(self) -> float:
        return time.monotonic() - self.started_at


@dataclass(frozen=True)
class StepResult(Generic[T]):
    status: LoopStatus
    output: T
    token_usage: int = 0
    error: str | None = None


@dataclass(frozen=True)
class LoopResult(Generic[T]):
    status: LoopStatus
    output: T
    total_loops: int
    elapsed_seconds: float
    token_usage: int
    error: str | None = None


Step = Callable[[LoopContext[T]], Awaitable[StepResult[T]]]


class LoopEngine(Generic[T]):
    def __init__(self, policy: GuardrailPolicy | None = None) -> None:
        self.policy = policy or GuardrailPolicy()

    async def execute(self, step: Step[T], initial_data: T) -> LoopResult[T]:
        context = LoopContext(input_data=initial_data)
        output = initial_data

        while True:
            decision = evaluate_guardrails(
                self.policy,
                GuardrailContext(
                    current_loop=context.current_loop,
                    elapsed_seconds=context.elapsed_seconds,
                    token_usage=context.token_usage,
                ),
            )
            if not decision.allowed:
                status = (
                    LoopStatus.MAX_LOOPS_EXCEEDED
                    if decision.policy_id == "max_loops"
                    else LoopStatus.TIMEOUT
                    if decision.policy_id == "timeout"
                    else LoopStatus.FAILED
                )
                return LoopResult(
                    status=status,
                    output=output,
                    total_loops=context.current_loop,
                    elapsed_seconds=context.elapsed_seconds,
                    token_usage=context.token_usage,
                    error=decision.reason,
                )

            context.current_loop += 1
            remaining = max(0.001, self.policy.timeout_seconds - context.elapsed_seconds)
            try:
                async with asyncio.timeout(remaining):
                    result = await step(context)
            except TimeoutError:
                return LoopResult(
                    LoopStatus.TIMEOUT,
                    output,
                    context.current_loop,
                    context.elapsed_seconds,
                    context.token_usage,
                    "execution timed out",
                )
            except asyncio.CancelledError:
                return LoopResult(
                    LoopStatus.CANCELLED,
                    output,
                    context.current_loop,
                    context.elapsed_seconds,
                    context.token_usage,
                    "execution cancelled",
                )
            except Exception as exc:
                return LoopResult(
                    LoopStatus.FAILED,
                    output,
                    context.current_loop,
                    context.elapsed_seconds,
                    context.token_usage,
                    str(exc),
                )

            output = result.output
            context.results.append(result.output)
            context.token_usage += result.token_usage

            if result.status != LoopStatus.RUNNING:
                return LoopResult(
                    result.status,
                    output,
                    context.current_loop,
                    context.elapsed_seconds,
                    context.token_usage,
                    result.error,
                )
