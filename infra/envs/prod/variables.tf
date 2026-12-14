variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "prod"
}

variable "project_name" {
  type    = string
  default = "sentinel-ops"
}

variable "github_repository" {
  type    = string
  default = "example-org/SentinelOps"
}

variable "existing_github_oidc_provider_arn" {
  type    = string
  default = ""
}

variable "artifacts_bucket_name" {
  type    = string
  default = "sentinel-ops-prod-artifacts-placeholder"
}

variable "alert_email" {
  type    = string
  default = ""
}

variable "enable_cognito" {
  type    = bool
  default = true
}
