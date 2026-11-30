terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

variable "aws_region" {
  type    = string
  default = "eu-central-1"
}

variable "mock" {
  description = "Skip credential/account validation (no AWS calls) for local plans."
  type        = bool
  default     = false
}

# Credentials come from the environment (OIDC-issued temporary STS creds in CI).
provider "aws" {
  region                      = var.aws_region
  skip_credentials_validation = var.mock
  skip_requesting_account_id  = var.mock
  skip_metadata_api_check     = var.mock
  access_key                  = var.mock ? "mock" : null
  secret_key                  = var.mock ? "mock" : null
}
