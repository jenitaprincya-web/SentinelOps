terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  # Configure remote state via -backend-config or backend.hcl created during bootstrap:
  #   bucket         = "<your-bootstrap-state-bucket>"
  #   key            = "dev/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "sentinel-ops-tflock"
  #   encrypt        = true
  backend "s3" {}
}
