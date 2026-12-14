#!/usr/bin/env python3
import json
from pathlib import Path
import httpx

GATEWAY_URL = "http://localhost:8082"
AI_TRIAGE_URL = "http://localhost:8090"
PAYLOADS = Path(__file__).resolve().parents[1] / "tests" / "payloads"


def main() -> None:
    with httpx.Client(timeout=10.0) as client:
        print("=== DEMO 2: Sending sample anomalous telemetry to Gateway ===")
        telemetry = json.loads((PAYLOADS / "sample_telemetry_anomaly.json").read_text())
        r1 = client.post(f"{GATEWAY_URL}/api/v1/telemetry", json=telemetry)
        print(json.dumps(r1.json(), indent=2))

        print("\n=== DEMO 3: Simulating monitoring alert webhook ===")
        alert = json.loads((PAYLOADS / "sample_alert_webhook.json").read_text())
        r2 = client.post(f"{GATEWAY_URL}/api/v1/webhooks/alerts", json=alert)
        print(json.dumps(r2.json(), indent=2))

        print("\n=== DEMO 4: Sending simulated CI failure logs (with secret redaction) ===")
        ci = json.loads((PAYLOADS / "sample_ci_failure.json").read_text())
        r3 = client.post(f"{AI_TRIAGE_URL}/api/v1/triage/ci", json=ci)
        print(json.dumps(r3.json(), indent=2))

        print("\n=== DEMO 5: Listing structured incident reports ===")
        r4 = client.get(f"{AI_TRIAGE_URL}/api/v1/incidents?limit=5")
        print(json.dumps(r4.json(), indent=2))


if __name__ == "__main__":
    main()
