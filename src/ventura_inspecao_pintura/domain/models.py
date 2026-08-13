"""Validated domain models for coating inspections."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

Percentage = Annotated[float, Field(ge=0, le=100)]
PositiveMeasurement = Annotated[float, Field(gt=0)]


class InspectionStatus(StrEnum):
    DRAFT = "draft"
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    AWAITING_REVIEW = "awaiting_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    REQUIRES_REINSPECTION = "requires_reinspection"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class Decision(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
    HOLD = "hold"
    HUMAN_REVIEW = "human_review"


class EnvironmentalConditions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    air_temperature_c: float
    surface_temperature_c: float
    relative_humidity_percent: Percentage
    dew_point_c: float
    measured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    instrument_id: str = Field(min_length=1)

    @property
    def delta_t_c(self) -> float:
        return self.surface_temperature_c - self.dew_point_c


class ThicknessMeasurement(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: str = Field(pattern="^(WFT|DFT)$")
    value_micrometers: PositiveMeasurement
    location: str = Field(min_length=1)
    coat: str = Field(min_length=1)
    instrument_id: str = Field(min_length=1)
    measured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PhotoEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence_id: UUID = Field(default_factory=uuid4)
    uri: str = Field(min_length=1)
    description: str = Field(min_length=1)
    captured_at: datetime
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")


class Defect(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    defect_type: str = Field(min_length=1)
    location: str = Field(min_length=1)
    severity: str = Field(pattern="^(low|medium|high|critical)$")
    description: str = Field(min_length=1)
    suggested: bool = True


class NonConformity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nc_id: UUID = Field(default_factory=uuid4)
    description: str = Field(min_length=1)
    evidence_ids: list[UUID] = Field(default_factory=list)
    containment_action: str | None = None
    corrective_action: str | None = None
    requires_reinspection: bool = True
    closed: bool = False


class Inspection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inspection_id: UUID = Field(default_factory=uuid4)
    asset: str = Field(min_length=1)
    coating_system: str = Field(min_length=1)
    specification_reference: str = Field(min_length=1)
    status: InspectionStatus = InspectionStatus.DRAFT
    environmental_conditions: list[EnvironmentalConditions] = Field(default_factory=list)
    thickness_measurements: list[ThicknessMeasurement] = Field(default_factory=list)
    evidence: list[PhotoEvidence] = Field(default_factory=list)
    defects: list[Defect] = Field(default_factory=list)
    nonconformities: list[NonConformity] = Field(default_factory=list)
    approved_by: str | None = None

    @model_validator(mode="after")
    def approval_requires_human(self) -> Inspection:
        if self.status == InspectionStatus.APPROVED and not self.approved_by:
            raise ValueError("approved inspections require an identified human approver")
        return self

    def transition(self, target: InspectionStatus, actor: str | None = None) -> None:
        allowed = {
            InspectionStatus.DRAFT: {InspectionStatus.PLANNED, InspectionStatus.CANCELLED},
            InspectionStatus.PLANNED: {InspectionStatus.IN_PROGRESS, InspectionStatus.CANCELLED},
            InspectionStatus.IN_PROGRESS: {
                InspectionStatus.AWAITING_REVIEW,
                InspectionStatus.REQUIRES_REINSPECTION,
                InspectionStatus.CANCELLED,
            },
            InspectionStatus.AWAITING_REVIEW: {
                InspectionStatus.APPROVED,
                InspectionStatus.REJECTED,
                InspectionStatus.REQUIRES_REINSPECTION,
            },
            InspectionStatus.REQUIRES_REINSPECTION: {InspectionStatus.IN_PROGRESS},
            InspectionStatus.APPROVED: {InspectionStatus.CLOSED},
            InspectionStatus.REJECTED: {InspectionStatus.CLOSED},
            InspectionStatus.CLOSED: set(),
            InspectionStatus.CANCELLED: set(),
        }
        if target not in allowed[self.status]:
            raise ValueError(f"invalid transition: {self.status} -> {target}")
        if target == InspectionStatus.APPROVED and not actor:
            raise ValueError("human actor is required to approve an inspection")
        self.status = target
        if target == InspectionStatus.APPROVED:
            self.approved_by = actor
