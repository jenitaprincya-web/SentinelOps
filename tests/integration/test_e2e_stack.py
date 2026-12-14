import os
import json
from pathlib import Path
import httpx

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8082").rstrip("/")
BRAIN_API_URL = os.getenv("BRAIN_API_URL", "http://localhost:8002").rstrip("/")
BRAIN_WORKER_URL = os.getenv("BRAIN_WORKER_URL", "http://localhost:9102").rstrip("/")
AI_TRIAGE_URL = os.getenv("AI_TRIAGE_URL", "http://localhost:8090").rstrip("/")
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9092").rstrip("/")
GRAFANA_URL = os.getenv("GRAFANA_URL", "http://localhost:3002").rstrip("/")

PAYLOADS_DIR = Path(__file__).resolve().parents[1] / "payloads"


def test_all_services_healthy():
    with httpx.Client(timeout=5.0) as client:
        assert client.get(f"{GATEWAY_URL}/api/v1/health").status_code == 200
        assert client.get(f"{BRAIN_API_URL}/api/v1/health").status_code == 200
        assert client.get(f"{BRAIN_WORKER_URL}/health").status_code == 200
        assert client.get(f"{AI_TRIAGE_URL}/api/v1/health").status_code == 200
        assert client.get(f"{PROMETHEUS_URL}/-/healthy").status_code == 200
        assert client.get(f"{GRAFANA_URL}/api/health").status_code == 200


def test_telemetry_end_to_end_pipeline():
    payload = json.loads((PAYLOADS_DIR / "sample_telemetry_anomaly.json").read_text())
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(f"{GATEWAY_URL}/api/v1/telemetry", json=payload)
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "accepted"
        assert data["sqsQueued"] is True
        assert data["brainAnalysis"]["is_anomaly"] is True
        assert data["brainAnalysis"]["severity"] == "critical"


def test_ci_triage_redacts_secrets_and_stores_incident():
    payload = json.loads((PAYLOADS_DIR / "sample_ci_failure.json").read_text())
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(f"{AI_TRIAGE_URL}/api/v1/triage/ci", json=payload)
        assert resp.status_code == 200
        report = resp.json()
        assert report["redaction_applied"] is True
        assert "DemoSecretPass123!" not in json.dumps(report)
        assert "AKIAIOSFODNN7EXAMPLE" not in json.dumps(report)
        assert report["is_confirmed_root_cause"] is False

        incidents = client.get(f"{AI_TRIAGE_URL}/api/v1/incidents?limit=10").json()
        assert any(i["incident_id"] == report["incident_id"] for i in incidents)
