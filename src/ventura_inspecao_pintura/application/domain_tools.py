"""Domain-specific inspection tools."""

from __future__ import annotations

from pydantic import Field

from ..domain.models import EnvironmentalConditions, ThicknessMeasurement
from ..domain.policies import PolicyResult, evaluate_dft, evaluate_environment
from .tools import StrictToolInput, ToolDefinition, ToolRegistry


class EnvironmentInput(StrictToolInput):
    conditions: EnvironmentalConditions
    minimum_delta_t_c: float = 3.0
    maximum_relative_humidity_percent: float | None = Field(default=None, ge=0, le=100)


class DFTInput(StrictToolInput):
    measurements: list[ThicknessMeasurement]
    nominal_micrometers: float = Field(gt=0)
    individual_minimum_ratio: float = Field(default=0.8, gt=0)
    average_minimum_ratio: float = Field(default=1.0, gt=0)


def build_domain_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolDefinition[EnvironmentInput, PolicyResult](
            name="evaluate_environmental_window",
            description="Evaluate coating application conditions against configured criteria.",
            input_model=EnvironmentInput,
            handler=lambda data: evaluate_environment(
                data.conditions,
                data.minimum_delta_t_c,
                data.maximum_relative_humidity_percent,
            ),
            categories=("inspection", "environment"),
        )
    )
    registry.register(
        ToolDefinition[DFTInput, PolicyResult](
            name="evaluate_dft",
            description="Evaluate DFT readings without modifying the original measurements.",
            input_model=DFTInput,
            handler=lambda data: evaluate_dft(
                data.measurements,
                data.nominal_micrometers,
                data.individual_minimum_ratio,
                data.average_minimum_ratio,
            ),
            categories=("inspection", "measurement"),
        )
    )
    return registry
