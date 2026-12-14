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
  vpc_cidr             = "10.20.0.0/16"
  availability_zones   = ["${var.aws_region}a", "${var.aws_region}b"]
  public_subnet_cidrs  = ["10.20.1.0/24", "10.20.2.0/24"]
  private_subnet_cidrs = ["10.20.11.0/24", "10.20.12.0/24"]
  single_nat_gateway   = true
  tags                 = local.common_tags
}

module "security" {
  source = "../../modules/security"

  name_prefix                 = local.name_prefix
  github_repository           = var.github_repository
  create_github_oidc_provider = true
  enable_cognito              = false
  tags                        = local.common_tags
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
  db_instance_class     = "db.t4g.micro"
  db_allocated_storage  = 20
  db_multi_az           = false
  deletion_protection   = false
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
  node_instance_types         = ["t3.medium"]
  node_desired_size           = 2
  node_min_size               = 1
  node_max_size               = 4
  sqs_queue_arn               = module.data.sqs_queue_arn
  secrets_arns = [
    module.security.gateway_webhook_secret_arn,
    module.security.integration_config_secret_arn
  ]
  namespace = "sentinel-dev"
  tags      = local.common_tags
}

module "observability" {
  source = "../../modules/observability"

  name_prefix        = local.name_prefix
  kms_key_arn        = module.security.kms_key_arn
  log_retention_days = 14
  sqs_dlq_name       = module.data.sqs_dlq_name
  rds_instance_id    = module.data.rds_identifier
  alert_email        = var.alert_email
  tags               = local.common_tags
}
