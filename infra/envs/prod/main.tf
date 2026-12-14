locals {
  name_prefix = "${var.project_name}-${var.environment}"
  common_tags = {
    Project     = "SentinelOps"
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}

module "network" {
  source = "../../modules/network"

  name_prefix          = local.name_prefix
  cluster_name         = "${local.name_prefix}-eks"
  vpc_cidr             = "10.30.0.0/16"
  availability_zones   = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  public_subnet_cidrs  = ["10.30.1.0/24", "10.30.2.0/24", "10.30.3.0/24"]
  private_subnet_cidrs = ["10.30.11.0/24", "10.30.12.0/24", "10.30.13.0/24"]
  single_nat_gateway   = false
  tags                 = local.common_tags
}

module "security" {
  source = "../../modules/security"

  name_prefix                       = local.name_prefix
  github_repository                 = var.github_repository
  create_github_oidc_provider       = false
  existing_github_oidc_provider_arn = var.existing_github_oidc_provider_arn
  enable_cognito                    = var.enable_cognito
  tags                              = local.common_tags
}

module "registry" {
  source = "../../modules/registry"

  name_prefix = local.name_prefix
  kms_key_arn = module.security.kms_key_arn
  tags        = local.common_tags
}

module "data" {
  source = "../../modules/data"

  name_prefix           = local.name_prefix
  private_subnet_ids    = module.network.private_subnet_ids
  rds_security_group_id = module.network.rds_security_group_id
  kms_key_arn           = module.security.kms_key_arn
  db_instance_class     = "db.t4g.small"
  db_allocated_storage  = 50
  db_multi_az           = true
  deletion_protection   = true
  artifacts_bucket_name = var.artifacts_bucket_name
  tags                  = local.common_tags
}

module "eks" {
  source = "../../modules/eks"

  cluster_name                = "${local.name_prefix}-eks"
  kubernetes_version          = "1.31"
  private_subnet_ids          = module.network.private_subnet_ids
  eks_nodes_security_group_id = module.network.eks_nodes_security_group_id
  kms_key_arn                 = module.security.kms_key_arn
  node_instance_types         = ["m6i.large"]
  node_desired_size           = 3
  node_min_size               = 2
  node_max_size               = 8
  sqs_queue_arn               = module.data.sqs_queue_arn
  secrets_arns = [
    module.security.gateway_webhook_secret_arn,
    module.security.integration_config_secret_arn
  ]
  namespace = "sentinel-prod"
  tags      = local.common_tags
}

module "observability" {
  source = "../../modules/observability"

  name_prefix        = local.name_prefix
  kms_key_arn        = module.security.kms_key_arn
  log_retention_days = 90
  sqs_dlq_name       = module.data.sqs_dlq_name
  rds_instance_id    = module.data.rds_identifier
  alert_email        = var.alert_email
  tags               = local.common_tags
}
