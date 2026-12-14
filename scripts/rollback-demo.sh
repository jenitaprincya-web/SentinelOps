#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${1:-sentinel-dev}"
AI_TRIAGE_URL="${AI_TRIAGE_URL:-http://localhost:8090}"

echo "[Demo 9] Simulating failed deployment and rollback..."

if command -v kubectl >/dev/null 2>&1 && kubectl cluster-info >/dev/null 2>&1; then
  echo "Kubernetes cluster detected. Demonstrating Helm rollout + rollback in $NAMESPACE..."
  helm upgrade --install sentinel-gateway charts/gateway \
    -n "$NAMESPACE" --create-namespace \
    -f charts/gateway/values-dev.yaml \
    --set image.tag="sha-nonexistent-demo" \
    --timeout 30s || {
      echo "Simulated deployment failure detected! Triggering automatic Helm rollback..."
      helm rollback sentinel-gateway -n "$NAMESPACE" || true
    }
else
  echo "No live Kubernetes cluster connected; running simulated rollout failure + AI Triage + DORA recovery event..."
fi

curl -fsS -X POST "${AI_TRIAGE_URL}/api/v1/triage/deployment" \
  -H "Content-Type: application/json" \
  -d @tests/payloads/sample_deployment_failure.json

echo ""
echo "Recording recovery MTTR event..."
curl -fsS -X POST "${AI_TRIAGE_URL}/api/v1/dora/event?environment=dev&outcome=success&lead_time_seconds=110&mttr_seconds=95"
echo ""
