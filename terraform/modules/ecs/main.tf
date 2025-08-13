# Generate cluster name if not provided
locals {
  cluster_name              = var.cluster_name != null ? var.cluster_name : "${var.project_name}-${var.environment}-ecs"
  execute_command_log_group = var.execute_command_log_group != null ? var.execute_command_log_group : "/aws/ecs/${local.cluster_name}"

  # Merge default tags with provided tags
  default_tags = {
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "Terraform"
  }
  tags = merge(local.default_tags, var.tags)
}

module "ecs" {
  source = "terraform-aws-modules/ecs/aws"

  cluster_name = local.cluster_name

  # Execute command configuration
  cluster_configuration = var.enable_execute_command ? {
    execute_command_configuration = {
      logging = "OVERRIDE"
      log_configuration = {
        cloud_watch_log_group_name = local.execute_command_log_group
      }
    }
  } : {}

  # Cluster capacity providers - using variables
  default_capacity_provider_strategy = {
    FARGATE = var.capacity_provider_strategy.fargate != null ? {
      weight = var.capacity_provider_strategy.fargate.weight
      base   = var.capacity_provider_strategy.fargate.base
    } : null
    FARGATE_SPOT = var.capacity_provider_strategy.fargate_spot != null ? {
      weight = var.capacity_provider_strategy.fargate_spot.weight
    } : null
  }

  # Services configuration - completely configurable through variables
  services = var.services

  tags = local.tags
}