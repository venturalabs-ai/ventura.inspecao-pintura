"""Deterministic acceptance policies."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from .models import Decision, EnvironmentalConditions, ThicknessMeasurement


@dataclass(frozen=True)
class PolicyResult:
    decision: Decision
    reason: str
    evidence: dict[str, float | int | str]


def evaluate_environment(
    conditions: EnvironmentalConditions,
    minimum_delta_t_c: float = 3.0,
    maximum_relative_humidity_percent: float | None = None,
) -> PolicyResult:
    if conditions.delta_t_c < minimum_delta_t_c:
        return PolicyResult(
            Decision.REJECT,
            "surface temperature is too close to the dew point",
            {"delta_t_c": round(conditions.delta_t_c, 2), "minimum_delta_t_c": minimum_delta_t_c},
        )
    if (
        maximum_relative_humidity_percent is not None
        and conditions.relative_humidity_percent > maximum_relative_humidity_percent
    ):
        return PolicyResult(
            Decision.REJECT,
            "relative humidity exceeds the project criterion",
            {
                "relative_humidity_percent": conditions.relative_humidity_percent,
                "maximum_relative_humidity_percent": maximum_relative_humidity_percent,
            },
        )
    return PolicyResult(
        Decision.ACCEPT,
        "environmental window satisfies the configured criteria",
        {"delta_t_c": round(conditions.delta_t_c, 2)},
    )


def evaluate_dft(
    measurements: list[ThicknessMeasurement],
    nominal_micrometers: float,
    individual_minimum_ratio: float = 0.8,
    average_minimum_ratio: float = 1.0,
) -> PolicyResult:
    dft_values = [m.value_micrometers for m in measurements if m.kind == "DFT"]
    if not dft_values:
        return PolicyResult(Decision.HOLD, "no DFT measurements were supplied", {"count": 0})

    individual_minimum = nominal_micrometers * individual_minimum_ratio
    average_minimum = nominal_micrometers * average_minimum_ratio
    measured_average = mean(dft_values)
    below_individual = sum(value < individual_minimum for value in dft_values)

    if below_individual:
        return PolicyResult(
            Decision.REJECT,
            "one or more DFT readings are below the configured individual minimum",
            {
                "count": len(dft_values),
                "below_individual": below_individual,
                "individual_minimum_micrometers": individual_minimum,
                "average_micrometers": round(measured_average, 2),
            },
        )
    if measured_average < average_minimum:
        return PolicyResult(
            Decision.REJECT,
            "average DFT is below the configured minimum",
            {
                "count": len(dft_values),
                "average_micrometers": round(measured_average, 2),
                "average_minimum_micrometers": average_minimum,
            },
        )
    return PolicyResult(
        Decision.HUMAN_REVIEW,
        "configured DFT criteria are satisfied; final acceptance requires human review",
        {"count": len(dft_values), "average_micrometers": round(measured_average, 2)},
    )
