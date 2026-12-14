output "rds_endpoint" {
  value = aws_db_instance.postgres.endpoint
}

output "rds_address" {
  value = aws_db_instance.postgres.address
}

output "rds_identifier" {
  value = aws_db_instance.postgres.identifier
}

output "rds_master_secret_arn" {
  value = try(aws_db_instance.postgres.master_user_secret[0].secret_arn, null)
}

output "sqs_queue_url" {
  value = aws_sqs_queue.telemetry.url
}

output "sqs_queue_arn" {
  value = aws_sqs_queue.telemetry.arn
}

output "sqs_queue_name" {
  value = aws_sqs_queue.telemetry.name
}

output "sqs_dlq_arn" {
  value = aws_sqs_queue.telemetry_dlq.arn
}

output "sqs_dlq_name" {
  value = aws_sqs_queue.telemetry_dlq.name
}

output "artifacts_bucket_arn" {
  value = aws_s3_bucket.artifacts.arn
}
