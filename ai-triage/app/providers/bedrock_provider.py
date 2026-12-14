import json
from typing import Any

import boto3

from app.providers.base import ProviderAnalysis, TriageContext, TriageProvider


class BedrockProvider(TriageProvider):
    """
    Optional Amazon Bedrock triage provider.
    Disabled by default (BEDROCK_ENABLED=false).
    Receives ONLY redacted evidence from TriageContext.
    """

    def __init__(self, model_id: str, region: str) -> None:
        self.model_id = model_id
        self.region = region

    def analyze(self, ctx: TriageContext) -> ProviderAnalysis:
        client: Any = boto3.client("bedrock-runtime", region_name=self.region)
        prompt = (
            "You are an SRE incident triage assistant. Analyze ONLY the following REDACTED incident "
            "evidence. Do NOT claim certainty or invent confirmed root causes; state uncertainty clearly.\n"
            f"Category: {ctx.category}\n"
            f"Severity: {ctx.severity}\n"
            f"Evidence:\n" + "\n".join(ctx.extracted_evidence[:15])
        )
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 500,
            "temperature": 0.2,
            "messages": [{"role": "user", "content": prompt}],
        })
        response = client.invoke_model(modelId=self.model_id, body=body)
        payload = json.loads(response["body"].read())
        text = payload.get("content", [{}])[0].get("text", "No summary returned.")

        return ProviderAnalysis(
            provider_name=f"amazon-bedrock:{self.model_id}",
            likely_causes=[text[:400]],
            troubleshooting_steps=[
                "Validate Bedrock-suggested hypothesis against live Kubernetes/CloudWatch logs.",
                "Confirm metrics correlation before executing remediation.",
            ],
            confidence="moderate (LLM-assisted, unverified)",
            uncertainty_note=(
                "Generated via Amazon Bedrock from redacted logs only. "
                "Requires human SRE verification; not a confirmed root cause."
            ),
            extra={"bedrock_region": self.region},
        )
