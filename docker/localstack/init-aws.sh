#!/bin/bash
set -euo pipefail

echo "[LocalStack Init] Bootstrapping Sentinel Ops AWS mock resources..."

# Create DLQ first and capture its ARN
awslocal sqs create-queue --queue-name sentinel-telemetry-dlq
DLQ_URL=$(awslocal sqs get-queue-url --queue-name sentinel-telemetry-dlq --query 'QueueUrl' --output text)
DLQ_ARN=$(awslocal sqs get-queue-attributes --queue-url "$DLQ_URL" --attribute-names QueueArn --query 'Attributes.QueueArn' --output text)

# Create main telemetry queue with redrive policy to DLQ
awslocal sqs create-queue \
  --queue-name sentinel-telemetry-queue \
  --attributes "{\"RedrivePolicy\":\"{\\\"deadLetterTargetArn\\\":\\\"${DLQ_ARN}\\\",\\\"maxReceiveCount\\\":\\\"3\\\"}\"}"

# Create S3 artifacts bucket
awslocal s3 mb s3://sentinel-ops-artifacts-local || true

# Create sample Secrets Manager entry
awslocal secretsmanager create-secret \
  --name sentinel/dev/gateway-webhook \
  --secret-string '{"webhook_secret":"local-dev-webhook-secret-change-in-prod"}' || true

echo "[LocalStack Init] Completed SQS, S3, and Secrets Manager setup."
