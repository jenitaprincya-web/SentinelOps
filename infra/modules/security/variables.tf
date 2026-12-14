terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
  }
}

variable "name_prefix" {
  type = string
}

variable "github_repository" {
  description = "GitHub repository in org/repo format for OIDC trust policy"
  type        = string
  default     = "example-org/SentinelOps"
}

variable "create_github_oidc_provider" {
  type    = bool
  default = false
}

variable "existing_github_oidc_provider_arn" {
  type    = string
  default = ""
}

variable "enable_cognito" {
  type    = bool
  default = false
}

variable "tags" {
  type    = map(string)
  default = {}
}
