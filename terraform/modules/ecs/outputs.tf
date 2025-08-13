# ECS Cluster Outputs
output "cluster_arn" {
  description = "ARN of the ECS cluster"
  value       = module.ecs.cluster_arn
}

output "cluster_name" {
  description = "Name of the ECS cluster"
  value       = module.ecs.cluster_name
}

output "cluster_id" {
  description = "ID of the ECS cluster"
  value       = module.ecs.cluster_id
}

# ECS Services Outputs - simplified to avoid structure issues
output "services" {
  description = "Map of services created and their attributes"
  value       = module.ecs.services
}

# All module outputs for advanced use cases and debugging
output "ecs_module_outputs" {
  description = "All outputs from the ECS module"
  value       = module.ecs
  sensitive   = true
}
