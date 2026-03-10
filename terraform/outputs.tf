output "cognito_user_pool_id" {
  value = module.cognito.user_pool_id
}

output "cognito_client_id" {
  value = module.cognito.client_id
}

output "us_east_1_api_endpoint" {
  value = module.compute_us_east_1.api_endpoint
}

output "eu_west_1_api_endpoint" {
  value = module.compute_eu_west_1.api_endpoint
}

output "test_user_email" {
  value = local.email
}
