# Terraform Remote State Bootstrap

This directory provisions the **S3 bucket** (versioned, KMS-encrypted, public access blocked) and **DynamoDB lock table** for Sentinel Ops remote Terraform state.

## Bootstrap Steps (Run Once by Cloud Admin)

1. Initialize and apply bootstrap with local state:
   ```bash
   cd infra/bootstrap
   terraform init
   terraform apply -var="state_bucket_name=sentinel-ops-tfstate-<your-account-id>"
   ```
2. Copy the output `state_bucket_name` and `lock_table_name` into your environment backend configuration (`infra/envs/dev/backend.hcl` or pass via `-backend-config`).
3. Never commit `.tfstate` files or `.tfvars` files containing secrets.
