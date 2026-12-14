from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app, select_provider
from app.providers.mock_provider import LocalMockProvider
from app.redactor import redact_sensitive_data

client = TestClient(app)


def test_redaction_strips_aws_keys_tokens_and_passwords():
    raw_log = (
        "2026-12-15 ERROR Failed connecting to postgres://sentinel:SuperSecretPass99@db.internal:5432/app\n"
        "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
        "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjMifQ.signature12345\n"
        "GITHUB_TOKEN=ghp_1234567890abcdef1234567890abcdef1234\n"
        "api_key=my_live_secret_value_123\n"
    )
    res = redact_sensitive_data(raw_log)

    assert "SuperSecretPass99" not in res.redacted_text
    assert "AKIAIOSFODNN7EXAMPLE" not in res.redacted_text
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in res.redacted_text
    assert "ghp_1234567890abcdef1234567890abcdef1234" not in res.redacted_text
    assert "my_live_secret_value_123" not in res.redacted_text
    assert res.redaction_count >= 5
    assert "[REDACTED:AWS_ACCESS_KEY]" in res.redacted_text
    assert "[REDACTED:DB_PASSWORD]" in res.redacted_text


def test_bedrock_remains_disabled_by_default():
    settings = Settings(ai_provider="bedrock", bedrock_enabled=False)
    provider = select_provider(settings)
    assert isinstance(provider, LocalMockProvider)


def test_health_endpoint():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["service"] == "sentinel-ai-triage"
    assert body["bedrock_enabled"] is False


def test_ci_triage_endpoint_redacts_and_indicates_uncertainty():
    resp = client.post(
        "/api/v1/triage/ci",
        json={
            "repository": "SentinelOps",
            "workflow": "ci",
            "branch": "feature/telemetry",
            "commit_sha": "abc1234",
            "step_name": "Run pytest",
            "logs": (
                "Step: Run pytest\n"
                "Connecting with password=my_ci_secret_pw\n"
                "FAILED tests/test_gateway.py::test_db - ConnectionRefusedError: [Errno 111] Connection refused\n"
                "Process completed with exit code 1."
            ),
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["redaction_applied"] is True
    assert "my_ci_secret_pw" not in str(body)
    assert body["is_confirmed_root_cause"] is False
    assert "not a confirmed root cause" in body["uncertainty_note"].lower()
    assert len(body["extracted_evidence"]) >= 1
    assert len(body["troubleshooting_steps"]) >= 1


def test_deployment_and_alert_triage_and_incidents_list():
    dep_resp = client.post(
        "/api/v1/triage/deployment",
        json={
            "environment": "dev",
            "service_name": "sentinel-gateway",
            "image_tag": "sha-9f8e7d6",
            "reason": "Helm upgrade timed out waiting for pod readiness",
            "events_or_logs": "Warning Unhealthy Readiness probe failed: HTTP probe failed with statuscode: 503\nOOMKilled exit code 137",
        },
    )
    assert dep_resp.status_code == 200
    assert dep_resp.json()["category"] == "resource_exhaustion"

    alert_resp = client.post(
        "/api/v1/triage/alert",
        json={
            "alert_name": "HighGatewayErrorRate",
            "severity": "critical",
            "service": "sentinel-gateway",
            "description": "5xx error rate exceeded 5% for 3 minutes due to DB timeout",
            "labels": {"env": "dev"},
        },
    )
    assert alert_resp.status_code == 200
    assert alert_resp.json()["severity"] == "critical"

    list_resp = client.get("/api/v1/incidents?limit=10")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 2


def test_dora_event_and_metrics_endpoints():
    dora_resp = client.post("/api/v1/dora/event?environment=dev&outcome=success&lead_time_seconds=120&mttr_seconds=90")
    assert dora_resp.status_code == 200
    assert dora_resp.json()["status"] == "recorded"

    metrics_resp = client.get("/metrics")
    assert metrics_resp.status_code == 200
    assert "sentinel_ai_triage_requests_total" in metrics_resp.text
    assert "sentinel_dora_deployments_total" in metrics_resp.text
