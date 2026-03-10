terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
  alias  = "us_east_1"
}

provider "aws" {
  region = "eu-west-1"
  alias  = "eu_west_1"
}

locals {
  email          = "andrzej.kom@yahoo.com"
  repo_url       = "https://github.com/AndrzejKomarnicki/aws-assessment"
  sns_topic_arn  = "arn:aws:sns:us-east-1:637226132752:Candidate-Verification-Topic"
}

# Cognito User Pool (us-east-1 only)
module "cognito" {
  source = "./modules/cognito"
  providers = {
    aws = aws.us_east_1
  }
  user_email = local.email
}

# US-EAST-1 Compute Stack
module "compute_us_east_1" {
  source = "./modules/compute"
  providers = {
    aws = aws.us_east_1
  }
  region                  = "us-east-1"
  cognito_user_pool_arn   = module.cognito.user_pool_arn
  cognito_user_pool_id    = module.cognito.user_pool_id
  cognito_client_id       = module.cognito.client_id
  sns_topic_arn           = local.sns_topic_arn
  user_email              = local.email
  repo_url                = local.repo_url
}

# EU-WEST-1 Compute Stack
module "compute_eu_west_1" {
  source = "./modules/compute"
  providers = {
    aws = aws.eu_west_1
  }
  region                  = "eu-west-1"
  cognito_user_pool_arn   = module.cognito.user_pool_arn
  cognito_user_pool_id    = module.cognito.user_pool_id
  cognito_client_id       = module.cognito.client_id
  sns_topic_arn           = local.sns_topic_arn
  user_email              = local.email
  repo_url                = local.repo_url
}
