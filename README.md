# SENTINEL OPS — Cloud & DevOps Pipeline on AWS

> **Platform:** Sentinel AIOps Platform (Project 3 of 3)  
> **Focus:** 80% Cloud Engineering & DevOps (AWS, Terraform, Docker, EKS/Helm, CI/CD, Observability, Security) · 20% AI-Assisted Incident Triage (FastAPI)

[![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?logo=github-actions&logoColor=white)](#github-actions-workflows)
[![Terraform](https://img.shields.io/badge/IaC-Terraform_1.6+-7B42BC?logo=terraform&logoColor=white)](#terraform-infrastructure)
[![Kubernetes](https://img.shields.io/badge/Orchestration-EKS_%2B_Helm_%2B_KEDA-326CE5?logo=kubernetes&logoColor=white)](#kubernetes-and-helm)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Project Overview & Problem Statement

Modern cloud-native AIOps platforms fail in production not only because of application bugs, but due to infrastructure drift, unencrypted data paths, brittle manual deployments, missing autoscaling backpressure, and slow incident triage across fragmented logs.

**Sentinel Ops** delivers the complete, production-structured Cloud, DevOps, Security, Observability, and AI-Assisted Incident Triage backbone for the **Sentinel AIOps Platform**:
- **Project 1 — Sentinel Gateway** (external reference: *PayGuard*): Telemetry ingestion, validation, persistence, SQS publishing, and alert webhooks.
- **Project 2 — Sentinel Brain** (external reference: *FactoryMind*): Anomaly detection, severity classification, and root cause analysis.
- **Project 3 — Sentinel Ops** (*this project*): Self-contained local/cloud runtime adapters, multi-stage Dockerfiles, Terraform AWS infrastructure, Helm/EKS deployment with HPA & KEDA, GitHub Actions OIDC CI/CD, Prometheus/Grafana/Alertmanager observability, and FastAPI AI Incident Triage.

> **Platform Isolation Guarantee:** PayGuard and FactoryMind remain separate external projects and are never modified. Sentinel Ops runs standalone in `INTEGRATION_MODE=local` and exposes configurable upstream adapters (`PAYGUARD_UPSTREAM_URL`, `FACTORYMIND_UPSTREAM_URL`) for live integration.

---

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|PR| CI[PR CI: Lint, JUnit, Pytest, Trivy, TF Validate, Checkov, CodeQL]
    Dev -->|Merge to main| CD[Main CD: AWS OIDC -> Docker Build -> Trivy -> ECR -> EKS Helm]
    CD -->|Dev Auto| EKSDev[EKS sentinel-dev]
    EKSDev -->|Manual Approval| EKSProd[EKS sentinel-prod + Auto Rollback]

    subgraph Runtime[Runtime Pipeline - AWS EKS / Local Docker Compose]
        GW[Sentinel Gateway :8080] -->|Sync Analyze| BA[Brain API :8000]
        GW -->|Publish| SQS[(SQS + DLQ / LocalStack)]
        SQS -->|KEDA Poll| BW[Brain Worker :9102]
        BW --> BA
        GW --> DB[(RDS PostgreSQL)]
        PROM[Prometheus] --> GRAF[Grafana 5 Dashboards]
        PROM --> AM[Alertmanager]
        AM -->|HMAC Webhook| GW
        GW --> AI[AI Triage :8090]
    end
```

---

## Technology Stack

| Domain | Technologies |
|---|---|
| **Cloud (AWS)** | VPC, EKS, ECR, RDS PostgreSQL, SQS & DLQ, S3, CloudWatch, Secrets Manager, KMS, IAM, IRSA, Cognito (optional) |
| **IaC** | Terraform (>= 1.6), 6 reusable modules, S3 remote state + DynamoDB locking |
| **Containers** | Multi-stage Dockerfiles (Java 21 JRE Alpine & Python 3.12 Slim, non-root UID 10001), Docker Compose, LocalStack |
| **Kubernetes** | Helm v3 (`gateway` & `brain` charts), HPA, KEDA `ScaledObject` (SQS), PDB, NetworkPolicies, External Secrets Operator, ALB Ingress, Fluent Bit |
| **CI/CD** | GitHub Actions (`ci.yml` & `cd.yml`), AWS OIDC, Git SHA image tags, GitHub Environment approval, automatic Helm rollback |
| **Observability** | Prometheus, Grafana (5 dashboards), Alertmanager, CloudWatch, Fluent Bit |
| **Security** | Trivy, Checkov, CodeQL, KMS encryption, HMAC webhook verification, pre-AI secret redaction |
| **AI Triage** | Python FastAPI, Regex Secret Redactor, Evidence Extractor, `LocalMockProvider` (default), optional Amazon Bedrock & Sentinel Brain RCA |

---

## Folder Structure

```text
SentinelOps/
├── services/
│   ├── gateway/          # Spring Boot 3 (Java 21) telemetry gateway & JUnit tests
│   ├── brain-api/        # FastAPI anomaly detection & RCA adapter + pytest
│   └── brain-worker/     # SQS consumer + Prometheus metrics/health + pytest
├── ai-triage/            # FastAPI AI Incident Triage, redactor, providers + pytest
├── docker/               # Multi-stage Dockerfiles + LocalStack init-aws.sh
├── infra/
│   ├── bootstrap/        # Remote state S3 + KMS + DynamoDB lock bootstrap
│   ├── modules/          # network, eks, data, security, registry, observability
│   └── envs/             # dev and prod root configurations
├── charts/
│   ├── gateway/          # Helm chart (Deployment, HPA, PDB, IRSA, Ingress, NetPol, ESO)
│   └── brain/            # Helm chart (Brain API + Brain Worker + KEDA ScaledObject)
├── kubernetes/           # Namespaces (PSS restricted), NetworkPolicies, Fluent Bit, ServiceMonitors
├── .github/workflows/    # Pull Request CI & Main Branch CD (OIDC + Rollback)
├── monitoring/           # Prometheus, Alertmanager, 5 Grafana dashboards
├── scripts/              # demo.ps1, demo.sh, smoke-test.sh, rollback-demo.sh
├── tests/                # Integration tests & sample telemetry/incident JSON payloads
├── docs/                 # Architecture, Security Threat Model, Deployment Guides, Screenshots
├── docker-compose.yml
├── .env.example
├── Makefile
└── LICENSE
```

---

## Prerequisites

- **Local Demo:** Docker Desktop (with Docker Compose v2)
- **Optional Local Tooling:** Java 21 + Maven, Python 3.12, Terraform >= 1.6, Helm v3, `kubectl`

---

## Local Setup & Docker Commands

> **Note:** Sentinel Ops maps host ports to `8082` (Gateway), `8002` (Brain API), `8090` (AI Triage), `9102` (Brain Worker), `5434` (PostgreSQL), `4567` (LocalStack), `9092` (Prometheus), `3002` (Grafana), and `9093` (Alertmanager) so it never collides with PayGuard or FactoryMind.

```bash
# 1. Initialize environment file
cp .env.example .env

# 2. Build and start the entire 9-service stack (no AWS credentials required)
docker compose up -d --build

# 3. Check container health
docker compose ps

# 4. Stop safely without deleting persistent PostgreSQL/Grafana/Prometheus volumes
docker compose down
```

---

## API Documentation

### Sentinel Gateway (`http://localhost:8082`)
- `GET /api/v1/health` — Gateway + PostgreSQL connectivity + integration mode
- `POST /api/v1/telemetry` — Validates telemetry, persists to PostgreSQL, publishes to SQS, forwards to Brain API
- `GET /api/v1/telemetry?limit=20` — Lists recent telemetry events
- `POST /api/v1/webhooks/alerts` — Alertmanager webhook receiver (supports `X-Sentinel-Signature-256` HMAC-SHA256 verification)
- `GET /actuator/prometheus` — Micrometer Prometheus metrics

### Sentinel Brain API (`http://localhost:8002`)
- `GET /api/v1/health` — Service health & integration mode
- `POST /api/v1/analyze` — Anomaly scoring, severity classification, drift indicator, and recommendations
- `POST /api/v1/rca` — Probabilistic RCA correlation endpoint
- `GET /metrics` — Inference & drift Prometheus metrics

### AI Incident Triage (`http://localhost:8090`)
- `GET /api/v1/health` — Active provider & Bedrock opt-in status (`bedrock_enabled: false` by default)
- `POST /api/v1/triage/ci` — Redacts secrets, extracts failure lines, classifies & summarizes CI failures
- `POST /api/v1/triage/deployment` — Analyzes failed Helm/Kubernetes deployments & updates DORA counters
- `POST /api/v1/triage/alert` — Triages Prometheus/Alertmanager alerts
- `GET /api/v1/incidents` — Lists stored incident triage reports
- `POST /api/v1/dora/event` — Records DORA deployment/MTTR telemetry

---

## Documentation Index

- [Architecture Overview](docs/architecture/ARCHITECTURE.md)
- [Security Architecture & Threat Model](docs/security/SECURITY.md)
- [AWS Setup Guide](docs/deployment/AWS_SETUP.md)
- [Terraform Infrastructure Guide](docs/deployment/TERRAFORM_GUIDE.md)
- [Kubernetes & Helm Guide](docs/deployment/KUBERNETES_GUIDE.md)
- [CI/CD & OIDC Guide](docs/deployment/CICD_GUIDE.md)
- [Monitoring & Dashboards Guide](docs/deployment/MONITORING_GUIDE.md)
- [Troubleshooting Guide](docs/deployment/TROUBLESHOOTING.md)

---

## Cost Considerations, Limitations & Future Enhancements

- **Cost Controls:** Dev Terraform defaults use a single NAT Gateway, `db.t4g.micro`, and 2× `t3.medium` EKS nodes; no AWS infrastructure is provisioned automatically.
- **Limitations:** Kubernetes Dashboard 4 panels (`kube_pod_*`, `container_cpu_*`) populate on live EKS/Kubernetes clusters with `kube-state-metrics` and cAdvisor; Amazon Bedrock and live AWS EKS deployment require an AWS account and explicit `terraform apply`.
- **Future Enhancements:** ArgoCD GitOps sync, OpenTelemetry distributed tracing (Tempo/X-Ray), and automated GitHub PR comment bot integration for AI triage reports.
