# Main Module Outputs
output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = module.bleblubla_iac_gen_ai.lambda_function_arn
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = module.bleblubla_iac_gen_ai.lambda_function_name
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB table"
  value       = module.bleblubla_iac_gen_ai.dynamodb_table_name
}

output "s3_bucket_id" {
  description = "ID of the S3 bucket"
  value       = module.bleblubla_iac_gen_ai.s3_bucket_id
}

# OpenSearch Serverless Module Outputs
output "opensearch_collection_endpoint" {
  description = "Collection-specific endpoint used to submit index, search, and data upload requests"
  value       = module.opensearch_serverless.collection_endpoint
}

output "opensearch_dashboard_endpoint" {
  description = "Collection-specific endpoint for accessing OpenSearch Dashboards"
  value       = module.opensearch_serverless.dashboard_endpoint
}

output "opensearch_collection_arn" {
  description = "ARN of the OpenSearch Serverless collection"
  value       = module.opensearch_serverless.collection_arn
}

output "opensearch_collection_id" {
  description = "ID of the OpenSearch Serverless collection"
  value       = module.opensearch_serverless.collection_id
}

# Project Information
output "project_name" {
  description = "Name of the project"
  value       = var.project_name
}

output "environment" {
  description = "Environment name"
  value       = var.environment
}

# OpenSearch Serverless Access Information
output "opensearch_access_info" {
  description = "Information about how to access OpenSearch Serverless"
  value = {
    collection_endpoint = module.opensearch_serverless.collection_endpoint
    dashboard_endpoint  = module.opensearch_serverless.dashboard_endpoint
    collection_arn      = module.opensearch_serverless.collection_arn
    collection_id       = module.opensearch_serverless.collection_id
    collection_name     = var.opensearch_collection_name
    collection_type     = var.opensearch_collection_type
  }
}

# Neptune outputs
output "neptune_cluster_endpoint" {
  description = "Neptune cluster endpoint"
  value       = module.neptune_cluster.neptune_cluster_endpoint
}

output "neptune_cluster_arn" {
  description = "Neptune cluster ARN"
  value       = module.neptune_cluster.neptune_cluster_arn
}

output "neptune_cluster_id" {
  description = "Neptune cluster ID"
  value       = module.neptune_cluster.neptune_cluster_id
}

# Neptune connection info
output "neptune_connection_info" {
  value = {
    endpoint        = module.neptune_cluster.neptune_cluster_endpoint
    port            = 8182
    reader_endpoint = module.neptune_cluster.neptune_cluster_reader_endpoint
  }
}
