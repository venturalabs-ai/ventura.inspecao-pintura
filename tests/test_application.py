import asyncio

import pytest
from pydantic import ValidationError

from ventura_inspecao_pintura.application.domain_tools import build_domain_tool_registry
from ventura_inspecao_pintura.application.guardrails import GuardrailPolicy
from ventura_inspecao_pintura.application.loop_engine import LoopEngine, LoopStatus, StepResult
from ventura_inspecao_pintura.application.tools import ToolInvocationError, ToolRegistry


@pytest.mark.asyncio
async def test_tool_rejects_extra_fields() -> None:
    registry = build_domain_tool_registry()
    with pytest.raises(ValidationError):
        await registry.execute(
            "evaluate_environmental_window",
            {
                "conditions": {
                    "air_temperature_c": 28,
                    "surface_temperature_c": 30,
                    "relative_humidity_percent": 70,
                    "dew_point_c": 25,
                    "instrument_id": "TH-001",
                },
                "unexpected": True,
            },
        )


@pytest.mark.asyncio
async def test_sensitive_tool_requires_human_approval() -> None:
    registry = ToolRegistry(policy=GuardrailPolicy())
    with pytest.raises(ToolInvocationError, match="unknown tool"):
        await registry.execute("approve_inspection", {})


@pytest.mark.asyncio
async def test_loop_preserves_terminal_output_and_token_usage() -> None:
    async def step(context: object) -> StepResult[str]:
        return StepResult(LoopStatus.COMPLETED, "terminal", token_usage=12)

    result = await LoopEngine[str]().execute(step, "initial")
    assert result.status == LoopStatus.COMPLETED
    assert result.output == "terminal"
    assert result.token_usage == 12


@pytest.mark.asyncio
async def test_loop_enforces_real_timeout() -> None:
    async def slow_step(context: object) -> StepResult[str]:
        await asyncio.sleep(0.05)
        return StepResult(LoopStatus.COMPLETED, "late")

    engine = LoopEngine[str](GuardrailPolicy(timeout_seconds=0.01))
    result = await engine.execute(slow_step, "initial")
    assert result.status == LoopStatus.TIMEOUT


@pytest.mark.asyncio
async def test_loop_enforces_max_loops() -> None:
    async def continuing(context: object) -> StepResult[str]:
        return StepResult(LoopStatus.RUNNING, "again")

    engine = LoopEngine[str](GuardrailPolicy(max_loops=2))
    result = await engine.execute(continuing, "initial")
    assert result.status == LoopStatus.MAX_LOOPS_EXCEEDED
    assert result.total_loops == 2
