import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import FastAPI, Query, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from app.classifier import classify_incident
from app.config import Settings, get_settings
from app.extractor import extract_relevant_sections
from app.models import (
    AlertTriageRequest,
    CiTriageRequest,
    DeploymentTriageRequest,
    IncidentReport,
)
from app.providers.base import ProviderAnalysis, TriageContext, TriageProvider
from app.providers.bedrock_provider import BedrockProvider
from app.providers.brain_provider import BrainRcaProvider
from app.providers.mock_provider import LocalMockProvider
from app.redactor import redact_sensitive_data
from app.store import IncidentStore

logging.basicConfig(
    level="INFO",
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sentinel-ai-triage")

app = FastAPI(
    title="Sentinel AI Incident Triage Service",
    description="Redacts secrets, extracts failure signals, classifies incidents, and performs AI-assisted triage",
    version="1.0.0",
)

TRIAGE_REQUESTS = Counter(
    "sentinel_ai_triage_requests_total",
    "Total incident triage requests",
    ["source_type", "category", "provider"],
)
REDACTIONS_APPLIED = Counter(
    "sentinel_ai_triage_redactions_total",
    "Total sensitive secret patterns redacted prior to AI analysis",
)
DORA_DEPLOYMENTS = Counter(
    "sentinel_dora_deployments_total",
    "Total deployments tracked by Sentinel Ops",
    ["environment", "outcome"],
)
DORA_LEAD_TIME = Histogram(
    "sentinel_dora_lead_time_seconds",
    "Deployment lead time from commit to rollout in seconds",
    buckets=(30, 60, 120, 300, 600, 1800, 3600),
)
DORA_MTTR = Gauge(
    "sentinel_dora_mttr_seconds",
    "Estimated mean time to recovery in seconds",
)

# Initialize baseline DORA metrics for dashboard visibility on startup
DORA_DEPLOYMENTS.labels(environment="dev", outcome="success").inc(0)
DORA_DEPLOYMENTS.labels(environment="dev", outcome="failed").inc(0)
DORA_DEPLOYMENTS.labels(environment="prod", outcome="success").inc(0)
DORA_DEPLOYMENTS.labels(environment="prod", outcome="failed").inc(0)
DORA_MTTR.set(180.0)

_settings = get_settings()
_store = IncidentStore(_settings)


def select_provider(settings: Settings) -> TriageProvider:
    if settings.ai_provider == "bedrock":
        if settings.bedrock_enabled:
            return BedrockProvider(
                model_id=settings.bedrock_model_id,
                region=settings.aws_region,
            )
        logger.warning("AI_PROVIDER=bedrock requested, but BEDROCK_ENABLED is false; using LocalMockProvider.")

    if settings.ai_provider == "brain" and settings.sentinel_brain_rca_url:
        return BrainRcaProvider(settings.sentinel_brain_rca_url)

    return LocalMockProvider()


def run_triage(
    source_type: str,
    raw_text: str,
    metadata: Dict[str, Any],
    explicit_severity: str | None = None,
) -> IncidentReport:
    incident_id = f"inc-{uuid.uuid4().hex[:10]}"
    redaction = redact_sensitive_data(raw_text)
    if redaction.redaction_count > 0:
        REDACTIONS_APPLIED.inc(redaction.redaction_count)

    evidence = extract_relevant_sections(redaction.redacted_text)
    category, detected_severity = classify_incident(source_type, redaction.redacted_text)
    severity = explicit_severity or detected_severity

    ctx = TriageContext(
        incident_id=incident_id,
        source_type=source_type,
        category=category,
        severity=severity,
        redacted_summary=redaction.redacted_text[:1000],
        extracted_evidence=evidence,
    )

    provider = select_provider(_settings)
    try:
        analysis: ProviderAnalysis = provider.analyze(ctx)
    except Exception as exc:
        logger.warning("Primary provider failed (%s), falling back to LocalMockProvider", exc)
        analysis = LocalMockProvider().analyze(ctx)

    TRIAGE_REQUESTS.labels(
        source_type=source_type,
        category=category,
        provider=analysis.provider_name,
    ).inc()

    report = IncidentReport(
        incident_id=incident_id,
        source_type=source_type,
        category=category,
        severity=severity,
        provider_used=analysis.provider_name,
        redaction_applied=redaction.redaction_count > 0,
        redactions_count=redaction.redaction_count,
        redaction_rules_triggered=redaction.matched_rules,
        extracted_evidence=evidence,
        likely_causes=analysis.likely_causes,
        troubleshooting_steps=analysis.troubleshooting_steps,
        confidence=analysis.confidence,
        is_confirmed_root_cause=False,
        uncertainty_note=analysis.uncertainty_note,
        metadata={**metadata, **analysis.extra},
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    _store.save(report)
    return report


@app.get("/api/v1/health")
def health() -> Dict[str, Any]:
    return {
        "service": "sentinel-ai-triage",
        "status": "UP",
        "active_provider": select_provider(_settings).__class__.__name__,
        "bedrock_enabled": _settings.bedrock_enabled,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/triage/ci", response_model=IncidentReport)
def triage_ci(req: CiTriageRequest) -> IncidentReport:
    return run_triage(
        source_type="ci",
        raw_text=req.logs,
        metadata={
            "repository": req.repository,
            "workflow": req.workflow,
            "branch": req.branch,
            "commit_sha": req.commit_sha,
            "step_name": req.step_name,
        },
    )


@app.post("/api/v1/triage/deployment", response_model=IncidentReport)
def triage_deployment(req: DeploymentTriageRequest) -> IncidentReport:
    DORA_DEPLOYMENTS.labels(environment=req.environment, outcome="failed").inc()
    combined = f"Deployment failure reason: {req.reason}\n{req.events_or_logs}"
    return run_triage(
        source_type="deployment",
        raw_text=combined,
        metadata={
            "environment": req.environment,
            "service_name": req.service_name,
            "image_tag": req.image_tag,
            "namespace": req.namespace,
            "reason": req.reason,
        },
    )


@app.post("/api/v1/dora/event")
def record_dora_event(
    environment: str = "dev",
    outcome: str = "success",
    lead_time_seconds: float = 145.0,
    mttr_seconds: float | None = None,
) -> Dict[str, Any]:
    DORA_DEPLOYMENTS.labels(environment=environment, outcome=outcome).inc()
    DORA_LEAD_TIME.observe(max(0.0, lead_time_seconds))
    if mttr_seconds is not None:
        DORA_MTTR.set(max(0.0, mttr_seconds))
    return {
        "status": "recorded",
        "environment": environment,
        "outcome": outcome,
        "lead_time_seconds": lead_time_seconds,
    }


@app.post("/api/v1/triage/alert", response_model=IncidentReport)
def triage_alert(req: AlertTriageRequest) -> IncidentReport:
    combined = f"Alert: {req.alert_name}\nService: {req.service}\nSeverity: {req.severity}\n{req.description}"
    return run_triage(
        source_type="alert",
        raw_text=combined,
        metadata={
            "alert_name": req.alert_name,
            "service": req.service,
            "labels": req.labels,
        },
        explicit_severity=req.severity.lower(),
    )


@app.get("/api/v1/incidents", response_model=List[IncidentReport])
def list_incidents(limit: int = Query(default=25, ge=1, le=100)) -> List[IncidentReport]:
    return _store.list_incidents(limit=limit)
