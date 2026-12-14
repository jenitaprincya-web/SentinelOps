# CI/CD Guide (GitHub Actions + AWS OIDC)

## 1. Pull Request CI (`.github/workflows/ci.yml`)
Runs automatically on Pull Requests targeting `main` without requiring AWS credentials:
- **Python Lint & Pytest**: `ruff`, `yamllint`, and `pytest` across `ai-triage`, `services/brain-api`, `services/brain-worker` (uploads JUnit XML artifact).
- **Java JUnit**: `mvn -B test` in `services/gateway` (uploads surefire reports).
- **Terraform & Checkov**: `terraform fmt -check`, `terraform validate` across `bootstrap`, `dev`, `prod`, plus Checkov IaC scan.
- **Helm Validation**: `helm lint` and `helm template` for `gateway` and `brain` across dev and prod values.
- **Docker Build, Integration & Trivy**: Builds all 4 multi-stage Dockerfiles, runs `docker compose` integration tests, scans image vulnerabilities with Trivy.
- **CodeQL SAST**: Static analysis for Python and Java.

## 2. Main Branch CD (`.github/workflows/cd.yml`)
Runs on pushes to `main`:
1. Authenticates to AWS via **OIDC** (`id-token: write`, no static AWS keys).
2. Builds images tagged with `sha-${GITHUB_SHA::7}`, scans with Trivy (`CRITICAL` blocks push), pushes to ECR.
3. Deploys to EKS `dev` via Helm `--atomic`, verifies rollout, runs `scripts/smoke-test.sh`.
4. Pauses for **Manual GitHub Environment Approval** (`environment: production`).
5. Deploys to EKS `prod`; on failure, runs `helm rollback` automatically.
