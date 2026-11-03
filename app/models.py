
from pydantic import BaseModel
from typing import Literal


class Incident(BaseModel):
    incident_id: str
    service: str
    severity: Literal["low", "medium", "high", "critical"]
    summary: str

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