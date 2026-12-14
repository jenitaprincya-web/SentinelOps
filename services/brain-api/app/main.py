import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

app = FastAPI(
    title="Sentinel Brain API",
    description="Anomaly detection, severity classification, RCA, and repair recommendation service",
    version="1.0.0",
)

INTEGRATION_MODE = os.getenv("INTEGRATION_MODE", "local").lower()
FACTORYMIND_UPSTREAM_URL = os.getenv("FACTORYMIND_UPSTREAM_URL", "").strip()

INFERENCE_REQUESTS = Counter(
    "sentinel_brain_inference_requests_total",
    "Total inference requests processed by Sentinel Brain API",
    ["mode", "severity"],
)
ANOMALIES_DETECTED = Counter(
    "sentinel_brain_anomalies_detected_total",
    "Total anomalies detected",
    ["service_name", "severity"],
)
MODEL_ERRORS = Counter(
    "sentinel_brain_model_errors_total",
    "Total inference or upstream adapter errors",
    ["stage"],
)
INFERENCE_LATENCY = Histogram(
    "sentinel_brain_inference_duration_seconds",
    "Inference latency in seconds",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)
DRIFT_SCORE = Gauge(
    "sentinel_brain_drift_score",
    "Rolling feature drift indicator (0.0 = nominal, 1.0 = severe drift)",
    ["service_name"],
)


class TelemetryAnalyzeRequest(BaseModel):
    event_id: str
    service_name: str
    host: str
    cpu_usage: float = Field(ge=0.0, le=100.0)
    memory_usage: float = Field(ge=0.0, le=100.0)
    latency_ms: float = Field(ge=0.0)
    error_rate: float = Field(ge=0.0, le=1.0)
    status: str = "ok"


class RcaRequest(BaseModel):
    incident_id: str
    category: str
    summary: str
    evidence: List[str] = Field(default_factory=list)


def score_telemetry(req: TelemetryAnalyzeRequest) -> Dict[str, Any]:
    score = 0.0
    reasons: List[str] = []
    recommendations: List[str] = []

    if req.cpu_usage >= 90:
        score += 0.35
        reasons.append(f"CPU saturation at {req.cpu_usage:.1f}%")
        recommendations.append("Check HPA scaling bounds and CPU-bound threads")
    elif req.cpu_usage >= 75:
        score += 0.18
        reasons.append(f"Elevated CPU usage ({req.cpu_usage:.1f}%)")

    if req.memory_usage >= 88:
        score += 0.30
        reasons.append(f"High memory pressure ({req.memory_usage:.1f}%)")
        recommendations.append("Inspect heap/RSS allocation and OOMKill events")
    elif req.memory_usage >= 75:
        score += 0.15

    if req.latency_ms >= 1000:
        score += 0.30
        reasons.append(f"Severe latency spike ({req.latency_ms:.1f}ms)")
        recommendations.append("Inspect downstream DB connection pool and timeouts")
    elif req.latency_ms >= 400:
        score += 0.15
        reasons.append(f"Elevated latency ({req.latency_ms:.1f}ms)")

    if req.error_rate >= 0.05:
        score += 0.40
        reasons.append(f"High error rate ({req.error_rate * 100:.2f}%)")
        recommendations.append("Review recent deployments and consider canary rollback")
    elif req.error_rate >= 0.01:
        score += 0.18
        reasons.append(f"Elevated error rate ({req.error_rate * 100:.2f}%)")

    score = min(1.0, round(score, 3))
    is_anomaly = score >= 0.45

    if score >= 0.80:
        severity = "critical"
    elif score >= 0.55:
        severity = "high"
    elif score >= 0.30:
        severity = "medium"
    else:
        severity = "low"

    if not recommendations:
        recommendations.append("No immediate remediation required; continue baseline monitoring")

    drift = round(min(1.0, (abs(req.cpu_usage - 40.0) / 100.0 + req.error_rate) / 2.0), 3)
    DRIFT_SCORE.labels(service_name=req.service_name).set(drift)

    return {
        "event_id": req.event_id,
        "service_name": req.service_name,
        "is_anomaly": is_anomaly,
        "anomaly_score": score,
        "severity": severity,
        "drift_indicator": drift,
        "probable_causes": reasons or ["Operating within nominal baseline"],
        "recommendations": recommendations,
        "provider": "sentinel-brain-local",
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/health")
def health() -> Dict[str, Any]:
    return {
        "service": "sentinel-brain-api",
        "status": "UP",
        "integration_mode": INTEGRATION_MODE,
        "external_configured": bool(FACTORYMIND_UPSTREAM_URL),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/analyze")
async def analyze(req: TelemetryAnalyzeRequest) -> Dict[str, Any]:
    start = time.perf_counter()
    try:
        if INTEGRATION_MODE == "external" and FACTORYMIND_UPSTREAM_URL:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    resp = await client.post(
                        f"{FACTORYMIND_UPSTREAM_URL.rstrip('/')}/api/v1/analyze",
                        json=req.model_dump(),
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    INFERENCE_REQUESTS.labels(mode="external", severity=data.get("severity", "unknown")).inc()
                    return data
            except Exception:
                MODEL_ERRORS.labels(stage="external_upstream").inc()

        result = score_telemetry(req)
        INFERENCE_REQUESTS.labels(mode="local", severity=result["severity"]).inc()
        if result["is_anomaly"]:
            ANOMALIES_DETECTED.labels(
                service_name=req.service_name, severity=result["severity"]
            ).inc()
        return result
    finally:
        INFERENCE_LATENCY.observe(time.perf_counter() - start)


@app.post("/api/v1/rca")
def root_cause_analysis(req: RcaRequest) -> Dict[str, Any]:
    hypotheses = [
        f"Possible {req.category} degradation indicated by {len(req.evidence)} log/metric signals."
    ]
    if any("timeout" in e.lower() or "connection" in e.lower() for e in req.evidence):
        hypotheses.append("Downstream network or database connection exhaustion may be contributing.")
    if any("oom" in e.lower() or "memory" in e.lower() for e in req.evidence):
        hypotheses.append("Container memory limit pressure or heap leak suspected.")

    return {
        "incident_id": req.incident_id,
        "provider": "sentinel-brain-rca-adapter",
        "confidence": "medium",
        "note": "Probabilistic correlation only; verify against live telemetry and traces.",
        "hypotheses": hypotheses,
        "recommended_actions": [
            "Correlate event window with recent deployment SHA",
            "Check pod resource utilization and SQS/DB backlog",
        ],
    }
