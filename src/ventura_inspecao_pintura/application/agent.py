"""Application service for deterministic inspection assessments."""

from __future__ import annotations

from dataclasses import dataclass

from ..domain.models import Decision, Inspection
from ..domain.policies import PolicyResult, evaluate_dft, evaluate_environment


@dataclass(frozen=True)
class InspectionAssessment:
    environmental: PolicyResult
    dft: PolicyResult
    final_decision: Decision
    findings: tuple[str, ...]


class InspectionAgent:
    """Coordinates deterministic checks and drafts findings for human review."""

    def assess(
        self,
        inspection: Inspection,
        *,
        nominal_dft_micrometers: float,
        minimum_delta_t_c: float = 3.0,
        maximum_relative_humidity_percent: float | None = None,
    ) -> InspectionAssessment:
        if not inspection.environmental_conditions:
            environment = PolicyResult(Decision.HOLD, "environmental data is missing", {"count": 0})
        else:
            environment = evaluate_environment(
                inspection.environmental_conditions[-1],
                minimum_delta_t_c,
                maximum_relative_humidity_percent,
            )

        dft = evaluate_dft(inspection.thickness_measurements, nominal_dft_micrometers)
        findings = (environment.reason, dft.reason)

        if Decision.REJECT in {environment.decision, dft.decision}:
            final = Decision.REJECT
        elif Decision.HOLD in {environment.decision, dft.decision}:
            final = Decision.HOLD
        else:
            final = Decision.HUMAN_REVIEW

        return InspectionAssessment(environment, dft, final, findings)

    def draft_nonconformity(self, assessment: InspectionAssessment) -> str:
        rejected = [
            result.reason
            for result in (assessment.environmental, assessment.dft)
            if result.decision == Decision.REJECT
        ]
        if not rejected:
            raise ValueError("assessment has no rejected criterion")
        return "RNC proposta: " + "; ".join(rejected) + ". Reinspeção obrigatória após correção."
