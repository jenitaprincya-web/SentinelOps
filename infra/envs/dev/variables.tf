variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "project_name" {
  type    = string
  default = "sentinel-ops"
}

variable "github_repository" {
  description = "GitHub repository in org/repo format for OIDC trust"
  type        = string
  default     = "example-org/SentinelOps"
}

variable "artifacts_bucket_name" {
  description = "Globally unique S3 bucket name for Sentinel Ops artifacts"
  type        = string
  default     = "sentinel-ops-dev-artifacts-placeholder"
}

variable "alert_email" {
  type    = string
  default = ""
}
