# OpenSearch Serverless Collection Information
output "collection_arn" {
  description = "ARN of the OpenSearch Serverless collection"
  value       = aws_opensearchserverless_collection.main.arn
}

output "collection_id" {
  description = "Unique identifier for the collection"
  value       = aws_opensearchserverless_collection.main.id
}

output "collection_endpoint" {
  description = "Collection-specific endpoint used to submit index, search, and data upload requests"
  value       = aws_opensearchserverless_collection.main.collection_endpoint
}

output "dashboard_endpoint" {
  description = "Collection-specific endpoint for accessing OpenSearch Dashboards"
  value       = aws_opensearchserverless_collection.main.dashboard_endpoint
}

# Security Policies
output "network_policy_name" {
  description = "Name of the network security policy"
  value       = aws_opensearchserverless_security_policy.network.name
}

output "encryption_policy_name" {
  description = "Name of the encryption security policy"
  value       = aws_opensearchserverless_security_policy.encryption.name
}

output "data_access_policy_name" {
  description = "Name of the data access policy"
  value       = aws_opensearchserverless_access_policy.data.name
}

# VPC Endpoint (if created)
output "vpc_endpoint_id" {
  description = "ID of the VPC endpoint (if created)"
  value       = var.create_vpc_endpoint ? aws_opensearchserverless_vpc_endpoint.main[0].id : null
}
