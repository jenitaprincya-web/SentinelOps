from typing import Tuple


def classify_incident(source_type: str, text: str) -> Tuple[str, str]:
    lower = text.lower()

    if "oomkilled" in lower or "out of memory" in lower or "heap space" in lower:
        return "resource_exhaustion", "high"
    if "crashloopbackoff" in lower or "imagepullbackoff" in lower or "rollout" in lower or "readiness probe failed" in lower:
        return "kubernetes_deployment_failure", "high"
    if "connection refused" in lower or "timeout" in lower or "psycopg" in lower or "jdbc" in lower:
        return "connectivity_or_database_failure", "high"
    if "trivy" in lower or "cve-" in lower or "checkov" in lower or "unauthorized" in lower or "403" in lower:
        return "security_or_policy_failure", "high"
    if "pytest" in lower or "junit" in lower or "assertionerror" in lower or "test failed" in lower:
        return "automated_test_failure", "medium"
    if "terraform" in lower or "helm" in lower or "yaml" in lower:
        return "iac_or_manifest_failure", "medium"
    if "compilation failure" in lower or "syntaxerror" in lower or "modulenotfounderror" in lower:
        return "build_or_dependency_failure", "medium"

    if source_type == "alert":
        if "critical" in lower:
            return "runtime_monitoring_alert", "critical"
        return "runtime_monitoring_alert", "medium"
    if source_type == "deployment":
        return "deployment_failure", "high"
    return "ci_pipeline_failure", "medium"
