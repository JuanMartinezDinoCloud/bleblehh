output "cluster_arn" {
  description = "Neptune cluster ARN"
  value       = aws_neptune_cluster.serverless.arn
}

output "cluster_id" {
  description = "Neptune cluster ID"
  value       = aws_neptune_cluster.serverless.id
}

output "cluster_endpoint" {
  description = "Neptune cluster endpoint"
  value       = aws_neptune_cluster.serverless.endpoint
}

output "cluster_reader_endpoint" {
  description = "Neptune cluster reader endpoint"
  value       = aws_neptune_cluster.serverless.reader_endpoint
}

output "cluster_port" {
  description = "Neptune cluster port"
  value       = 8182
}

output "security_group_id" {
  description = "Neptune security group ID"
  value       = aws_security_group.neptune_serverless.id
}

output "subnet_group_name" {
  description = "Neptune subnet group name"
  value       = aws_neptune_subnet_group.main.name
}

output "instance_arns" {
  description = "List of Neptune instance ARNs"
  value       = [aws_neptune_cluster.serverless.arn]
}

output "neptune_connection_info" {
  description = "Neptune connection information"
  value = {
    endpoint = aws_neptune_cluster.serverless.endpoint
    port     = 8182
    protocol = "bolt"
  }
}
