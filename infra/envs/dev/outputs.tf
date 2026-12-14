output "vpc_id" {
  value = module.network.vpc_id
}

output "eks_cluster_name" {
  value = module.eks.cluster_name
}

output "ecr_repository_urls" {
  value = module.registry.repository_urls
}

output "rds_endpoint" {
  value = module.data.rds_endpoint
}

output "sqs_queue_url" {
  value = module.data.sqs_queue_url
}

output "github_actions_deploy_role_arn" {
  value = module.security.github_actions_deploy_role_arn
}

output "gateway_irsa_role_arn" {
  value = module.eks.gateway_irsa_role_arn
}

output "worker_irsa_role_arn" {
  value = module.eks.worker_irsa_role_arn
}

output "sns_alerts_topic_arn" {
  value = module.observability.sns_alerts_topic_arn
}
