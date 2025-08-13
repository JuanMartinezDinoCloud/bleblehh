# Data sources
data "aws_region" "current" {}

# Lambda Function Outputs
output "lambda_function_arn" {
  description = "ARN of the Lambda function"
  value       = module.lambda.lambda_function_arn
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = module.lambda.lambda_function_name
}

output "lambda_function_invoke_arn" {
  description = "Invoke ARN of the Lambda function"
  value       = module.lambda.lambda_function_invoke_arn
}

output "lambda_function_url" {
  description = "Function URL of the Lambda function"
  value       = try(module.lambda.lambda_function_url, null)
}

# Lambda Layer Outputs
output "lambda_layer_arn" {
  description = "ARN of the Lambda layer"
  value       = aws_lambda_layer_version.lambda_layer.arn
}

output "lambda_layer_version" {
  description = "Version of the Lambda layer"
  value       = aws_lambda_layer_version.lambda_layer.version
}

# DynamoDB Outputs
output "dynamodb_table_arn" {
  description = "ARN of the DynamoDB table"
  value       = module.dynamodb_table.dynamodb_table_arn
}

output "dynamodb_table_id" {
  description = "ID of the DynamoDB table"
  value       = module.dynamodb_table.dynamodb_table_id
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB table"
  value       = module.dynamodb_table.dynamodb_table_id
}

output "dynamodb_table_stream_arn" {
  description = "ARN of the DynamoDB table stream"
  value       = try(module.dynamodb_table.dynamodb_table_stream_arn, null)
}

# S3 Bucket Outputs
output "s3_bucket_id" {
  description = "ID of the S3 bucket"
  value       = module.s3.s3_bucket_id
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket"
  value       = module.s3.s3_bucket_arn
}

output "s3_bucket_domain_name" {
  description = "Bucket domain name of the S3 bucket"
  value       = module.s3.s3_bucket_bucket_domain_name
}

output "s3_bucket_regional_domain_name" {
  description = "Regional domain name of the S3 bucket"
  value       = module.s3.s3_bucket_bucket_regional_domain_name
}

# SQS Queue Outputs
output "sqs_queue_arn" {
  description = "ARN of the SQS queue"
  value       = module.sqs_lambda_gen_ai.queue_arn
}

output "sqs_queue_url" {
  description = "URL of the SQS queue"
  value       = module.sqs_lambda_gen_ai.queue_url
}

output "sqs_queue_name" {
  description = "Name of the SQS queue"
  value       = module.sqs_lambda_gen_ai.queue_name
}

output "sqs_dead_letter_queue_arn" {
  description = "ARN of the SQS dead letter queue"
  value       = try(module.sqs_lambda_gen_ai.dead_letter_queue_arn, null)
}

# Security Group Outputs
output "lambda_security_group_id" {
  description = "ID of the Lambda security group"
  value       = module.sg_lambda.security_group_id
}

output "lambda_security_group_arn" {
  description = "ARN of the Lambda security group"
  value       = module.sg_lambda.security_group_arn
}

output "lambda_security_group_name" {
  description = "Name of the Lambda security group"
  value       = module.sg_lambda.security_group_name
}

# IAM Role Outputs
output "lambda_role_arn" {
  description = "ARN of the Lambda execution role"
  value       = module.lambda.lambda_role_arn
}

output "lambda_role_name" {
  description = "Name of the Lambda execution role"
  value       = module.lambda.lambda_role_name
}

# CloudWatch Log Groups
output "lambda_cloudwatch_log_group_arn" {
  description = "ARN of the Lambda CloudWatch log group"
  value       = module.lambda.lambda_cloudwatch_log_group_arn
}

output "lambda_cloudwatch_log_group_name" {
  description = "Name of the Lambda CloudWatch log group"
  value       = module.lambda.lambda_cloudwatch_log_group_name
}

# Project Information
output "project_name" {
  description = "Name of the project"
  value       = var.projectName
}

output "environment" {
  description = "Environment name"
  value       = var.environment
}

output "region" {
  description = "AWS region where resources are deployed"
  value       = data.aws_region.current.name
}
