#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-local}"
GATEWAY_URL="${GATEWAY_URL:-http://localhost:8082}"
BRAIN_API_URL="${BRAIN_API_URL:-http://localhost:8002}"
AI_TRIAGE_URL="${AI_TRIAGE_URL:-http://localhost:8090}"

echo "[Smoke Test] Environment: $ENV_NAME"

curl -fsS "${GATEWAY_URL}/api/v1/health" | grep -q '"UP"'
echo "  - Gateway health: OK"

curl -fsS "${BRAIN_API_URL}/api/v1/health" | grep -q '"UP"'
echo "  - Brain API health: OK"

curl -fsS "${AI_TRIAGE_URL}/api/v1/health" | grep -q '"UP"'
echo "  - AI Triage health: OK"

echo "[Smoke Test] All service checks passed."
