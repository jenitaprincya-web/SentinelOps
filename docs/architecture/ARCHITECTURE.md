# Sentinel Ops — Architecture Overview

Sentinel Ops is Project 3 of the **Sentinel AIOps Platform**, responsible for cloud infrastructure, containerization, Kubernetes orchestration, CI/CD automation, observability, security, and AI-assisted incident triage.

## Platform Context

- **Project 1 — Sentinel Gateway** (External reference: PayGuard): Spring Boot telemetry ingestion, validation, and routing.
- **Project 2 — Sentinel Brain** (External reference: FactoryMind): Python/ML anomaly detection, severity classification, and RCA.
- **Project 3 — Sentinel Ops** (This repository): AWS Terraform IaC, EKS/Helm orchestration, GitHub Actions CI/CD, Prometheus/Grafana/Alertmanager/Fluent Bit observability, and FastAPI AI Incident Triage.

In `INTEGRATION_MODE=local`, Sentinel Ops runs self-contained Gateway, Brain API, and Brain Worker services so the entire pipeline works locally without modifying or requiring PayGuard or FactoryMind. Setting `INTEGRATION_MODE=external` with `PAYGUARD_UPSTREAM_URL` and `FACTORYMIND_UPSTREAM_URL` routes traffic to live upstream deployments.

## System & CI/CD Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|PR / Push| GH[GitHub]
    GH -->|PR CI| CI[Lint, JUnit, Pytest, Trivy, TF Validate, Checkov, CodeQL]
    GH -->|Main CD via OIDC| CD[Build & Git SHA Tag -> Trivy -> ECR]
    CD -->|Helm Atomic Deploy| EKS[Amazon EKS]

    subgraph EKS_Cluster[Amazon EKS / Local Docker Compose]
        GW[Sentinel Gateway :8080] --> BA[Sentinel Brain API :8000]
        GW --> SQS[(SQS / LocalStack)]
        SQS --> BW[Brain Worker :9102]
        BW --> BA
        GW --> PG[(PostgreSQL / RDS)]
        PROM[Prometheus] --> GRAF[Grafana 5 Dashboards]
        PROM --> AM[Alertmanager]
        AM -->|Webhook| GW
        GW --> AI[AI Triage Service :8090]
        FB[Fluent Bit] --> CW[CloudWatch Logs]
    end
```

## AI-Assisted Incident Triage Flow

```mermaid
flowchart TD
    SRC[CI Failure / Deployment Failure / Monitoring Alert] --> RED[Secret Redactor]
    RED -->|Strips Keys, JWTs, Passwords| EXT[Error & Stacktrace Extractor]
    EXT --> CLS[Incident Category Classifier]
    CLS --> PROV{Triage Provider}
    PROV -->|Default| MOCK[LocalMockProvider]
    PROV -->|BEDROCK_ENABLED=true| BED[Amazon Bedrock]
    PROV -->|AI_PROVIDER=brain| BRN[Sentinel Brain RCA API]
    MOCK --> RPT[Structured Incident JSON + Uncertainty Note]
    BED --> RPT
    BRN --> RPT
    RPT --> DB[(PostgreSQL / Incident API)]
```
