from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == "sentinel-brain-api"
    assert body["status"] == "UP"


def test_analyze_nominal_telemetry():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "event_id": "evt-001",
            "service_name": "payment-proxy",
            "host": "node-1",
            "cpu_usage": 32.0,
            "memory_usage": 48.0,
            "latency_ms": 65.0,
            "error_rate": 0.001,
            "status": "ok",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_anomaly"] is False
    assert body["severity"] == "low"


def test_analyze_anomalous_telemetry():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "event_id": "evt-002",
            "service_name": "checkout-api",
            "host": "node-2",
            "cpu_usage": 94.5,
            "memory_usage": 91.0,
            "latency_ms": 1450.0,
            "error_rate": 0.12,
            "status": "degraded",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_anomaly"] is True
    assert body["severity"] == "critical"
    assert body["anomaly_score"] >= 0.8


def test_metrics_endpoint():
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "sentinel_brain_inference_requests_total" in resp.text
