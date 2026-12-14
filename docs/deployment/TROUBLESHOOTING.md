# Troubleshooting Guide

## Port Collisions with PayGuard or FactoryMind
Sentinel Ops uses offset host ports by default (`8082`, `8002`, `8090`, `9102`, `5434`, `4567`, `9092`, `3002`, `9093`) so it runs safely alongside PayGuard (`*0`) and FactoryMind (`*1`). Override any port in `.env`.

## LocalStack SQS Queue Not Created on Windows
If `docker/localstack/init-aws.sh` fails with `\r` line-ending errors on Windows, ensure LF line endings:
```powershell
(Get-Content docker/localstack/init-aws.sh -Raw) -replace "`r`n", "`n" | Set-Content -NoNewline docker/localstack/init-aws.sh
docker compose restart localstack
```

## Gateway Returns `DEGRADED` on `/api/v1/health`
Check PostgreSQL readiness (`docker compose logs postgres`) and verify `POSTGRES_PASSWORD` in `.env` matches the initialized database volume.

## AI Triage Using Mock Instead of Bedrock
Bedrock is intentionally disabled by default (`BEDROCK_ENABLED=false`). To enable in AWS, set `AI_PROVIDER=bedrock` and `BEDROCK_ENABLED=true` with IAM `bedrock:InvokeModel` permissions.
