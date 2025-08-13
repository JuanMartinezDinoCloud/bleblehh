# Project configuration
project_name        = "bleblubla"
environment         = "dev"
project_description = "Bleblubla Gen AI Project"

# Lambda configuration
runtime = "python3.11"

# DynamoDB configuration
dynamodb_table_name     = "bleblubla-dev-table"
dynamodb_table_hash_key = "id"
dynamodb_table_attributes = [
  {
    name = "id"
    type = "S" # String type for the hash key
  }
]

# Lambda deployment packages
layer_zip_file         = "../../../app/lambda_layer.zip"
local_existing_package = "../../../app/lambda_function.zip"
source_code_hash       = "../../../app/layer/requirements.txt"

# Tags
tags = {
  "Project"     = "bleblubla"
  "Environment" = "dev"
  "ManagedBy"   = "Terraform"
}

# S3 configuration
s3_bucket_name = "gen-ai-bucket"


# OpenSearch Serverless configuration
opensearch_collection_name   = "bleblubla-dev"
opensearch_collection_type   = "VECTORSEARCH"
opensearch_description       = "OpenSearch Serverless vector search collection for bleblubla dev environment - AI/ML workloads"
opensearch_allow_from_public = true
opensearch_use_aws_owned_key = true
opensearch_kms_key_arn       = null
opensearch_data_access_permissions = [
  "aoss:CreateIndex",
  "aoss:DeleteIndex",
  "aoss:UpdateIndex",
  "aoss:DescribeIndex",
  "aoss:ReadDocument",
  "aoss:WriteDocument"
]
opensearch_data_access_principals = [
  "arn:aws:iam::054037125548:root"
]
opensearch_create_vpc_endpoint = false

# Neptune configuration - Serverless (optimized for dev)
neptune_cluster_name                        = "bleblubla-dev-gen-ai"
neptune_instance_class                      = "db.t3.medium" # Not used in serverless
neptune_instance_count                      = 1              # Not used in serverless
neptune_engine_version                      = "1.4.5.1"
neptune_backup_retention_period             = 1
neptune_preferred_backup_window             = "03:00-04:00"
neptune_preferred_maintenance_window        = "sun:04:00-sun:05:00"
neptune_skip_final_snapshot                 = true
neptune_deletion_protection                 = false
neptune_apply_immediately                   = true
neptune_serverless_min_capacity             = 1
neptune_serverless_max_capacity             = 4
neptune_iam_database_authentication_enabled = false
neptune_create_notebook                     = true
neptune_notebook_instance_type              = "ml.t2.medium"


# ECS Configuration
ecs_cluster_name           = "bleblubla-ecs-cluster"
ecs_enable_execute_command = true

# ECS Capacity Provider Strategy
ecs_capacity_provider_strategy = {
  fargate = {
    weight = 70
    base   = 10
  }
  fargate_spot = {
    weight = 30
  }
}

# ECS Service Configuration
ecs_service_name   = "webapp"
ecs_service_cpu    = 512
ecs_service_memory = 1024

# Container Configuration
ecs_container_image = "054037125548.dkr.ecr.us-east-1.amazonaws.com/bleblubla-web-app-dev:latest"
ecs_container_port  = 8000

# Container Environment Variables # (in addition to the automatic ones)
ecs_container_environment = [
  {
    name  = "LOG_LEVEL"
    value = "info"
  },
  {
    name  = "APP_PORT"
    value = "8000"
  }
]

# Secrets Manager configuration
ecs_secrets_manager_name = "bleblubla-web-app"

# Service Connect
ecs_enable_service_connect    = false
ecs_service_connect_namespace = "bleblubla"

# Load Balancer (set to true and provide ARN when you create an ALB)
ecs_enable_load_balancer = false
ecs_target_group_arn     = null

# Security Group Rules
ecs_security_group_ingress_rules = {
  app_port = {
    description = "Application access from VPC"
    from_port   = 8000
    to_port     = 8000
    ip_protocol = "tcp"
    cidr_ipv4   = "10.0.0.0/8"
  }
  https = {
    description = "HTTPS access from VPC"
    from_port   = 443
    to_port     = 443
    ip_protocol = "tcp"
    cidr_ipv4   = "10.0.0.0/8"
  }
}