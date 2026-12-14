output "kms_key_arn" {
  value = aws_kms_key.platform.arn
}

output "kms_key_id" {
  value = aws_kms_key.platform.key_id
}

output "gateway_webhook_secret_arn" {
  value = aws_secretsmanager_secret.gateway_webhook.arn
}

output "integration_config_secret_arn" {
  value = aws_secretsmanager_secret.integration_config.arn
}

output "github_actions_deploy_role_arn" {
  value = aws_iam_role.github_actions_deploy.arn
}

output "cognito_user_pool_id" {
  value = var.enable_cognito ? aws_cognito_user_pool.this[0].id : null
}
