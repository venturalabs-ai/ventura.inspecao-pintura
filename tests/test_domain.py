from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from ventura_inspecao_pintura.domain.models import (
    EnvironmentalConditions,
    Inspection,
    InspectionStatus,
    ThicknessMeasurement,
)
from ventura_inspecao_pintura.domain.policies import evaluate_dft, evaluate_environment


def conditions(
    surface: float = 30,
    dew_point: float = 25,
    rh: float = 70,
) -> EnvironmentalConditions:
    return EnvironmentalConditions(
        air_temperature_c=28,
        surface_temperature_c=surface,
        relative_humidity_percent=rh,
        dew_point_c=dew_point,
        instrument_id="TH-001",
        measured_at=datetime.now(UTC),
    )


def measurement(value: float) -> ThicknessMeasurement:
    return ThicknessMeasurement(
        kind="DFT",
        value_micrometers=value,
        location="S-01",
        coat="final",
        instrument_id="DFT-001",
    )


def test_environment_accepts_delta_t_at_or_above_limit() -> None:
    result = evaluate_environment(conditions(surface=28, dew_point=25), minimum_delta_t_c=3)
    assert result.decision.value == "accept"


def test_environment_rejects_condensation_risk() -> None:
    result = evaluate_environment(conditions(surface=27.9, dew_point=25), minimum_delta_t_c=3)
    assert result.decision.value == "reject"


def test_dft_requires_human_review_when_configured_rules_pass() -> None:
    result = evaluate_dft([measurement(250), measurement(260)], nominal_micrometers=250)
    assert result.decision.value == "human_review"


def test_dft_rejects_individual_below_eighty_percent() -> None:
    result = evaluate_dft([measurement(199), measurement(301)], nominal_micrometers=250)
    assert result.decision.value == "reject"
    assert result.evidence["below_individual"] == 1


def test_approved_inspection_requires_human_identity() -> None:
    with pytest.raises(ValidationError):
        Inspection(
            asset="Tank T-01",
            coating_system="Epoxy",
            specification_reference="PIP-001",
            status=InspectionStatus.APPROVED,
        )


def test_state_machine_requires_human_actor_for_approval() -> None:
    inspection = Inspection(
        asset="Tank T-01",
        coating_system="Epoxy",
        specification_reference="PIP-001",
        status=InspectionStatus.AWAITING_REVIEW,
    )
    with pytest.raises(ValueError, match="human actor"):
        inspection.transition(InspectionStatus.APPROVED)

    inspection.transition(InspectionStatus.APPROVED, actor="Inspector QA-17")
    assert inspection.approved_by == "Inspector QA-17"
