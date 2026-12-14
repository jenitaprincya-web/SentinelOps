# Security Architecture & Threat Model

## 1. Defense-in-Depth Controls

| Layer | Implemented Control |
|---|---|
| **Containers** | Multi-stage Dockerfiles (`eclipse-temurin:21-jre-alpine`, `python:3.12-slim`); dedicated non-root user (`sentinel`, UID `10001`). |
| **Kubernetes Pods** | `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, Pod Security Standard `restricted` namespace labels, `ResourceQuota`, `LimitRange`, `NetworkPolicy` default-deny ingress in prod. |
| **AWS Network** | Private subnets for EKS worker nodes and RDS PostgreSQL (`publicly_accessible = false`); RDS security group permits port `5432` strictly from EKS nodes SG. |
| **Encryption** | KMS CMK with automatic key rotation (`enable_key_rotation = true`) encrypting S3 buckets, RDS storage, SQS queues, ECR repositories, Secrets Manager, CloudWatch Logs, and EKS Kubernetes Secrets. |
| **IAM & CI/CD** | GitHub Actions authenticates to AWS using short-lived OIDC tokens (`id-token: write`) scoped to `repo:<org/repo>:*`; zero long-lived AWS access keys. Workload pods use IRSA (`eks.amazonaws.com/role-arn`). |
| **Secrets Management** | `.gitignore` excludes `.env`, `*.tfvars`, `*.tfstate`, keys; EKS pods pull secrets via External Secrets Operator from AWS Secrets Manager. |
| **Webhooks** | `WebhookSignatureVerifier` validates `X-Sentinel-Signature-256` using constant-time HMAC-SHA256 comparison (`MessageDigest.isEqual`). |
| **AI Privacy** | `ai-triage/app/redactor.py` strips AWS keys, GitHub PATs, JWTs, Bearer tokens, Slack tokens, private keys, and DB passwords *before* passing context to any AI provider (`LocalMockProvider`, Bedrock, or Brain RCA). |
| **Supply Chain & IaC** | Pull Request CI runs Trivy (images/fs), Checkov (Terraform), CodeQL (Java + Python), and dependency pinning. |

## 2. Threat Model (STRIDE Summary)

1. **Spoofing**: Unauthenticated webhook injection or stolen CI credentials.
   - *Mitigation*: HMAC-SHA256 webhook verification (`WebhookSignatureVerifier`); GitHub OIDC role trust restricted by repository and `sts.amazonaws.com` audience; zero static AWS keys.
2. **Tampering**: Modified container images or Terraform state manipulation.
   - *Mitigation*: Immutable ECR tags (`image_tag_mutability = "IMMUTABLE"`) with `sha-<commit>` tags; S3 remote state versioning + DynamoDB state locking.
3. **Information Disclosure**: Secrets leaked in CI logs forwarded to LLM/AI triage, or public RDS exposure.
   - *Mitigation*: Mandatory pre-provider log redaction in `redactor.py`; Bedrock disabled by default (`BEDROCK_ENABLED=false`); RDS in private subnets with KMS encryption.
4. **Denial of Service**: Telemetry flood or SQS backlog exhaustion.
   - *Mitigation*: Gateway HPA (`autoscaling/v2`), Brain Worker KEDA SQS autoscaling (`ScaledObject`), SQS DLQ (`maxReceiveCount = 3`), Kubernetes `LimitRange` and `ResourceQuota`.
5. **Elevation of Privilege**: Container breakout or overly broad pod IAM role.
   - *Mitigation*: Non-root UID `10001`, dropped Linux capabilities, `restricted` Pod Security Standard, per-service IRSA roles scoped to specific SQS queue/secret ARNs.
