from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CiTriageRequest(BaseModel):
    repository: str = "SentinelOps"
    workflow: str = "ci"
    branch: str = "main"
    commit_sha: Optional[str] = None
    step_name: Optional[str] = None
    logs: str = Field(min_length=1)


class DeploymentTriageRequest(BaseModel):
    environment: str = "dev"
    service_name: str
    image_tag: Optional[str] = None
    namespace: str = "sentinel-dev"
    reason: str
    events_or_logs: str = Field(min_length=1)


class AlertTriageRequest(BaseModel):
    alert_name: str
    severity: str = "warning"
    service: str = "unknown"
    description: str
    labels: Dict[str, Any] = Field(default_factory=dict)


class IncidentReport(BaseModel):
    incident_id: str
    source_type: str
    category: str
    severity: str
    provider_used: str
    redaction_applied: bool
    redactions_count: int
    redaction_rules_triggered: List[str]
    extracted_evidence: List[str]
    likely_causes: List[str]
    troubleshooting_steps: List[str]
    confidence: str
    is_confirmed_root_cause: bool = False
    uncertainty_note: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str
