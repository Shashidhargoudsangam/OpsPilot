
from pydantic import BaseModel, field_validator
from typing import Literal


class Incident(BaseModel):
    incident_id: str
    service: str
    severity: Literal["low", "medium", "high", "critical"]
    summary: str

    @field_validator("incident_id", "service", "summary")
    @classmethod
    def validate_required_text(cls, value: str) -> str:

        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty or whitespace.")

        return value


class Evidence(BaseModel):
    source: Literal["logs", "metrics", "runbook"]
    description: str
    relevant: bool


class IncidentReport(BaseModel):
    incident_id: str
    root_cause_hypothesis: str
    evidence: list[Evidence]
    recommendations: list[str]


class AIInvestigation(BaseModel):
    root_cause_hypothesis: str
    supporting_evidence: list[str]
    recommendations: list[str]
    confidence: Literal["low", "medium", "high"]
    uncertainty: str
