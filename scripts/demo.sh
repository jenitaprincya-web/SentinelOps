#!/usr/bin/env bash
set -euo pipefail

echo "=== DEMO 1: Starting Sentinel Ops Docker Compose Stack ==="
[ -f .env ] || cp .env.example .env
docker compose up -d --build

echo "Waiting for services to pass health checks..."
sleep 20
docker compose ps

echo "=== DEMO 2-5: Telemetry, Alert Webhook, CI Triage & Incident Report ==="
curl -fsS -X POST http://localhost:8082/api/v1/telemetry -H "Content-Type: application/json" -d @tests/payloads/sample_telemetry_anomaly.json
echo ""
curl -fsS -X POST http://localhost:8082/api/v1/webhooks/alerts -H "Content-Type: application/json" -d @tests/payloads/sample_alert_webhook.json
echo ""
curl -fsS -X POST http://localhost:8090/api/v1/triage/ci -H "Content-Type: application/json" -d @tests/payloads/sample_ci_failure.json
echo ""

echo "=== DEMO 6 & 7: Prometheus Targets & Grafana ==="
curl -fsS http://localhost:9092/api/v1/targets | head -c 500
echo ""
echo "Grafana available at: http://localhost:3002 (admin / sentinel_grafana_local)"
echo "Prometheus available at: http://localhost:9092"
echo "Alertmanager available at: http://localhost:9093"
