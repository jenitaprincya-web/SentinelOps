output "cluster_name" {
  value = aws_eks_cluster.this.name
}

output "cluster_endpoint" {
  value = aws_eks_cluster.this.endpoint
}

output "oidc_provider_arn" {
  value = aws_iam_openid_connect_provider.eks.arn
}

output "gateway_irsa_role_arn" {
  value = aws_iam_role.gateway_irsa.arn
}

output "worker_irsa_role_arn" {
  value = aws_iam_role.worker_irsa.arn
}

output "eso_irsa_role_arn" {
  value = aws_iam_role.eso_irsa.arn
}
