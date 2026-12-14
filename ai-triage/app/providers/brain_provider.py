import httpx

from app.providers.base import ProviderAnalysis, TriageContext, TriageProvider


class BrainRcaProvider(TriageProvider):
    """Optional integration adapter to Sentinel Brain RCA API (FactoryMind-compatible)."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def analyze(self, ctx: TriageContext) -> ProviderAnalysis:
        with httpx.Client(timeout=4.0) as client:
            resp = client.post(
                f"{self.base_url}/api/v1/rca",
                json={
                    "incident_id": ctx.incident_id,
                    "category": ctx.category,
                    "summary": ctx.redacted_summary[:500],
                    "evidence": ctx.extracted_evidence[:15],
                },
            )
            resp.raise_for_status()
            data = resp.json()

        return ProviderAnalysis(
            provider_name=data.get("provider", "sentinel-brain-rca"),
            likely_causes=data.get("hypotheses", ["No hypotheses returned by Sentinel Brain."]),
            troubleshooting_steps=data.get("recommended_actions", ["Review Brain API anomaly logs."]),
            confidence=data.get("confidence", "moderate (Brain RCA)"),
            uncertainty_note=data.get(
                "note",
                "Correlated via Sentinel Brain RCA API using redacted evidence; verify before remediation.",
            ),
            extra={"upstream_url": self.base_url},
        )
