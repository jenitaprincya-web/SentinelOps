# AWS Setup Guide

## Prerequisites
- AWS Account with administrator privileges for initial bootstrap
- AWS CLI v2 (`aws --version`)
- Terraform >= 1.6.0
- `kubectl` and `helm` v3

## Step 1: Bootstrap Terraform Remote State
```bash
cd infra/bootstrap
terraform init
terraform apply -var="state_bucket_name=sentinel-ops-tfstate-<your-account-id>"
```

## Step 2: Configure GitHub OIDC & Variables
Create a GitHub OIDC provider (handled automatically in `infra/envs/dev` via `create_github_oidc_provider = true`) and set the resulting `github_actions_deploy_role_arn` output as GitHub Repository Variable `AWS_DEPLOY_ROLE_ARN`.

Required GitHub Repository Variables (no AWS static keys needed):
- `AWS_REGION`: e.g. `us-east-1`
- `AWS_DEPLOY_ROLE_ARN`: Output from Terraform `security` module
- `EKS_CLUSTER_DEV`: `sentinel-ops-dev-eks`
- `EKS_CLUSTER_PROD`: `sentinel-ops-prod-eks`

## Step 3: Provision Dev or Prod Infrastructure
```bash
cd infra/envs/dev
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your org/repo and unique S3 bucket name
terraform init -backend-config="bucket=sentinel-ops-tfstate-<your-account-id>" \
  -backend-config="key=dev/terraform.tfstate" \
  -backend-config="region=us-east-1" \
  -backend-config="dynamodb_table=sentinel-ops-tflock"
terraform plan
# Review plan carefully before running terraform apply
```
