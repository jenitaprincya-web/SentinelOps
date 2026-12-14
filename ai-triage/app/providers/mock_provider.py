from typing import Dict, List, Tuple

from app.providers.base import ProviderAnalysis, TriageContext, TriageProvider

CATEGORY_PLAYBOOK: Dict[str, Tuple[List[str], List[str]]] = {
    "resource_exhaustion": (
        [
            "Container memory limit or JVM heap capacity may have been exceeded under load.",
            "Sudden traffic spike or unclosed buffers/connections could be exhausting memory.",
        ],
        [
            "Inspect `kubectl describe pod` for OOMKilled exit code 137 and last termination state.",
            "Check Grafana Kubernetes & Service Health dashboards for memory slope before failure.",
            "Compare container memory requests/limits against JVM `-XX:MaxRAMPercentage` or Python worker RSS.",
        ],
    ),
    "kubernetes_deployment_failure": (
        [
            "New container revision failed readiness/liveness probes or could not pull image.",
            "Missing ConfigMap/Secret reference or incompatible startup configuration may block pod readiness.",
        ],
        [
            "Run `kubectl rollout status` and `kubectl get events --sort-by=.lastTimestamp` in target namespace.",
            "Inspect container logs from the previous terminated container (`kubectl logs --previous`).",
            "Verify ECR image tag exists and IRSA/ExternalSecret synced required environment variables.",
        ],
    ),
    "connectivity_or_database_failure": (
        [
            "Target database, SQS endpoint, or upstream service may be unreachable or timing out.",
            "Security Group, NetworkPolicy, or connection pool saturation could be blocking TCP handshakes.",
        ],
        [
            "Verify target service health endpoint and RDS/PostgreSQL readiness.",
            "Check Kubernetes NetworkPolicies and AWS Security Group ingress rules on port 5432.",
            "Inspect connection pool exhaustion metrics and DNS resolution inside the pod.",
        ],
    ),
    "security_or_policy_failure": (
        [
            "Vulnerability scanner (Trivy/Checkov) flagged critical findings or policy check failed.",
            "Authentication/authorization failure (e.g., invalid HMAC signature or expired OIDC token) occurred.",
        ],
        [
            "Review Trivy/Checkov scan report artifact to identify the exact CVE or misconfigured resource.",
            "Upgrade affected base image or OS/library dependency and re-run CI scan.",
            "Verify IAM OIDC trust policy or webhook secret synchronization.",
        ],
    ),
    "automated_test_failure": (
        [
            "One or more unit or integration assertions regressed after recent code changes.",
            "Test fixture or environment variable assumption may differ from CI runner configuration.",
        ],
        [
            "Inspect failing test name and assertion diff in the extracted log lines.",
            "Re-run the failing test suite locally (`pytest -k ...` or `mvn test -Dtest=...`).",
            "Check recent commits touching the failing module.",
        ],
    ),
    "iac_or_manifest_failure": (
        [
            "Terraform syntax, variable validation, or Helm template rendering failed.",
        ],
        [
            "Run `terraform fmt -check -recursive` and `terraform validate` locally.",
            "Run `helm lint` and `helm template` with both dev and prod values files.",
        ],
    ),
    "build_or_dependency_failure": (
        [
            "Compilation error, missing dependency pin, or incompatible language runtime version.",
        ],
        [
            "Verify lockfiles/requirements.txt/pom.xml match the CI builder image version.",
            "Run the Docker multi-stage build locally to reproduce the exact failing stage.",
        ],
    ),
}


class LocalMockProvider(TriageProvider):
    """Default deterministic, zero-credential local AI triage provider."""

    def analyze(self, ctx: TriageContext) -> ProviderAnalysis:
        causes, steps = CATEGORY_PLAYBOOK.get(
            ctx.category,
            (
                [
                    f"Log/alert signals indicate a potential {ctx.category.replace('_', ' ')} condition.",
                    "Correlate extracted error lines with recent commits or infrastructure changes.",
                ],
                [
                    "Inspect full redacted log context and container health endpoints.",
                    "Check Prometheus alerts and Grafana dashboards around the incident timestamp.",
                    "Verify recent deployments or configuration updates.",
                ],
            ),
        )

        if ctx.extracted_evidence:
            causes = causes + [f"Observed primary signal: {ctx.extracted_evidence[0][:160]}"]

        return ProviderAnalysis(
            provider_name="local-mock-ai",
            likely_causes=causes,
            troubleshooting_steps=steps,
            confidence="moderate (heuristic)" if ctx.extracted_evidence else "low (limited evidence)",
            uncertainty_note=(
                "Generated by LocalMockProvider from redacted evidence only. "
                "Hypotheses are probabilistic and not a confirmed root cause; verify against live telemetry."
            ),
            extra={"evidence_lines_analyzed": len(ctx.extracted_evidence)},
        )
