# Project configuration
variable "project_name" {
  description = "The name of the project"
  type        = string
}

variable "environment" {
  description = "The environment (e.g., dev, staging, prod)"
  type        = string
}

variable "project_description" {
  description = "The description of the project"
  type        = string
}

# Lambda configuration
variable "runtime" {
  description = "The runtime for the Lambda function"
  type        = string
  default     = "python3.11"
}

# DynamoDB configuration
variable "dynamodb_table_name" {
  description = "The name of the DynamoDB table"
  type        = string
}

variable "dynamodb_table_hash_key" {
  description = "The hash key for the DynamoDB table"
  type        = string
  default     = "id"
}

variable "dynamodb_table_attributes" {
  description = "The attributes for the DynamoDB table"
  type = list(object({
    name = string
    type = string
  }))
  default = [
    {
      name = "id"
      type = "S"
    }
  ]
}
# S3 configuration
variable "s3_bucket_name" {
  description = "The name of the S3 bucket"
  type        = string
  default     = "bucket-gen-ai"
}


# Lambda deployment packages
variable "layer_zip_file" {
  description = "The path to the Lambda layer zip file"
  type        = string
  default     = "../../../app/lambda_layer.zip"
}

variable "local_existing_package" {
  description = "The path to the Lambda function zip file"
  type        = string
  default     = "../../../app/lambda_function.zip"
}

variable "source_code_hash" {
  description = "The source code hash for the Lambda layer"
  type        = string
  default     = "../../../app/layer/requirements.txt"
}

# Tags
variable "tags" {
  description = "Tags to apply to all resources"
  type        = map(string)
  default     = {}
}

# OpenSearch Serverless Configuration
variable "opensearch_collection_name" {
  description = "Name of the OpenSearch Serverless collection"
  type        = string
}

variable "opensearch_collection_type" {
  description = "Type of collection (SEARCH, TIMESERIES, or VECTORSEARCH)"
  type        = string
  default     = "SEARCH"
}

variable "opensearch_description" {
  description = "Description of the OpenSearch Serverless collection"
  type        = string
  default     = "OpenSearch Serverless collection for GenAI workloads"
}

# Network Security Configuration
variable "opensearch_allow_from_public" {
  description = "Whether to allow public access to the collection"
  type        = bool
  default     = false
}

# Encryption Configuration
variable "opensearch_use_aws_owned_key" {
  description = "Whether to use AWS-owned encryption key"
  type        = bool
  default     = true
}

variable "opensearch_kms_key_arn" {
  description = "ARN of the KMS key for encryption (required if use_aws_owned_key is false)"
  type        = string
  default     = null
}

# Data Access Configuration
variable "opensearch_data_access_permissions" {
  description = "List of permissions for data access"
  type        = list(string)
  default = [
    "aoss:CreateCollectionItems",
    "aoss:DeleteCollectionItems",
    "aoss:UpdateCollectionItems",
    "aoss:DescribeCollectionItems"
  ]
}

variable "opensearch_data_access_principals" {
  description = "List of principal ARNs for data access"
  type        = list(string)
  default     = []
}

# VPC Endpoint Configuration
variable "opensearch_create_vpc_endpoint" {
  description = "Whether to create a VPC endpoint for the collection"
  type        = bool
  default     = false
}

variable "neptune_instance_class" {
  description = "Neptune instance class"
  type        = string
  default     = "db.t3.medium"
}

variable "neptune_instance_count" {
  description = "Number of Neptune instances"
  type        = number
  default     = 1
}

variable "neptune_backup_retention_period" {
  description = "Days to retain Neptune backups"
  type        = number
  default     = 1
}

variable "neptune_preferred_backup_window" {
  description = "Neptune backup window in UTC"
  type        = string
  default     = "03:00-04:00"
}

variable "neptune_preferred_maintenance_window" {
  description = "Neptune maintenance window in UTC"
  type        = string
  default     = "sun:04:00-sun:05:00"
}

variable "neptune_engine_version" {
  description = "Neptune engine version"
  type        = string
  default     = "1.2.1.0"
}

variable "neptune_skip_final_snapshot" {
  description = "Skip final snapshot when deleting Neptune cluster (dev only)"
  type        = bool
  default     = true
}

variable "neptune_deletion_protection" {
  description = "Enable deletion protection for Neptune cluster"
  type        = bool
  default     = false
}

variable "neptune_apply_immediately" {
  description = "Apply Neptune changes immediately"
  type        = bool
  default     = true
}

variable "neptune_cluster_name" {
  description = "Custom name for the Neptune cluster (optional)"
  type        = string
  default     = null
}

# Neptune Serverless Configuration
variable "neptune_serverless_min_capacity" {
  description = "Minimum Neptune Serverless capacity (NCUs)"
  type        = number
  default     = 1
}

variable "neptune_serverless_max_capacity" {
  description = "Maximum Neptune Serverless capacity (NCUs)"
  type        = number
  default     = 8
}

variable "neptune_iam_database_authentication_enabled" {
  description = "Enable IAM database authentication for Neptune"
  type        = bool
  default     = false
}

# Neptune Notebook Configuration
variable "neptune_create_notebook" {
  description = "Create SageMaker notebook instance for Neptune"
  type        = bool
  default     = true
}

variable "neptune_notebook_instance_type" {
  description = "SageMaker notebook instance type"
  type        = string
  default     = "ml.t3.medium"
}

# ECS Configuration
variable "ecs_cluster_name" {
  description = "Name of the ECS cluster"
  type        = string
  default     = null
}

variable "ecs_enable_execute_command" {
  description = "Enable execute command configuration for ECS"
  type        = bool
  default     = true
}

variable "ecs_capacity_provider_strategy" {
  description = "Capacity provider strategy configuration for ECS"
  type = object({
    fargate = optional(object({
      weight = number
      base   = optional(number)
    }))
    fargate_spot = optional(object({
      weight = number
    }))
  })
  default = {
    fargate = {
      weight = 50
      base   = 20
    }
    fargate_spot = {
      weight = 50
    }
  }
}

# ECS Service Configuration
variable "ecs_service_name" {
  description = "Name of the ECS service"
  type        = string
  default     = "webapp"
}

variable "ecs_service_cpu" {
  description = "CPU units for the ECS service"
  type        = number
  default     = 512
}

variable "ecs_service_memory" {
  description = "Memory for the ECS service"
  type        = number
  default     = 1024
}

variable "ecs_container_image" {
  description = "Docker image for the ECS container"
  type        = string
  default     = "nginx:latest"
}

variable "ecs_container_port" {
  description = "Port on which the container listens"
  type        = number
  default     = 80
}

variable "ecs_container_environment" {
  description = "Environment variables for the ECS container"
  type = list(object({
    name  = string
    value = string
  }))
  default = []
}

variable "ecs_enable_service_connect" {
  description = "Enable Service Connect for the ECS service"
  type        = bool
  default     = false
}

variable "ecs_service_connect_namespace" {
  description = "Service Connect namespace"
  type        = string
  default     = "default"
}

variable "ecs_enable_load_balancer" {
  description = "Enable load balancer for the ECS service"
  type        = bool
  default     = false
}

variable "ecs_target_group_arn" {
  description = "Target group ARN for load balancer"
  type        = string
  default     = null
}

variable "ecs_security_group_ingress_rules" {
  description = "Security group ingress rules for ECS service"
  type = map(object({
    description = optional(string)
    from_port   = optional(number)
    to_port     = optional(number)
    ip_protocol = string
    cidr_ipv4   = optional(string)
    cidr_ipv6   = optional(string)
  }))
  default = {
    http = {
      description = "HTTP access"
      from_port   = 80
      to_port     = 80
      ip_protocol = "tcp"
      cidr_ipv4   = "10.0.0.0/8"
    }
  }
}

variable "ecs_secrets_manager_name" {
  description = "Name of the Secrets Manager secret containing container environment variables"
  type        = string
  default     = null
}