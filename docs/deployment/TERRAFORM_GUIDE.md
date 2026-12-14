# Terraform Infrastructure Guide

## Module Architecture
- `infra/bootstrap`: S3 state bucket (KMS + versioning + public access block) and DynamoDB lock table.
- `infra/modules/network`: VPC, 2–3 AZ public/private subnets, IGW, single or multi-AZ NAT Gateways, route tables, ALB/EKS/RDS security groups.
- `infra/modules/security`: KMS CMK, Secrets Manager secrets, GitHub Actions OIDC role, optional Amazon Cognito User Pool.
- `infra/modules/registry`: ECR repositories (`gateway`, `brain-api`, `brain-worker`, `ai-triage`) with KMS encryption, scan-on-push, and lifecycle policies.
- `infra/modules/data`: Private encrypted RDS PostgreSQL 16 (Secrets Manager managed password), SQS queue + DLQ, encrypted S3 artifacts bucket.
- `infra/modules/eks`: EKS 1.31 cluster, managed node groups, OIDC provider, IRSA roles (`gateway`, `brain-worker`, `external-secrets`), core add-ons (`vpc-cni`, `coredns`, `kube-proxy`).
- `infra/modules/observability`: CloudWatch log groups, SNS topic, SQS DLQ & RDS CPU alarms.

## Validation Commands (Safe, Zero AWS Changes)
```bash
terraform fmt -check -recursive infra/
terraform -chdir=infra/envs/dev init -backend=false
terraform -chdir=infra/envs/dev validate
terraform -chdir=infra/envs/prod init -backend=false
terraform -chdir=infra/envs/prod validate
```
