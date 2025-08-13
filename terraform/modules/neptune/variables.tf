variable "project_name" {
  description = "Project name"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "engine_version" {
  description = "Neptune engine version"
  type        = string
  default     = "1.2.1.0"
}

variable "instance_count" {
  description = "Number of Neptune instances"
  type        = number
  default     = 1
}

variable "instance_class" {
  description = "Neptune instance class"
  type        = string
  default     = "db.t3.medium"
}

# Network configuration
variable "subnet_ids" {
  description = "List of subnet IDs for Neptune cluster"
  type        = list(string)
}

variable "vpc_security_group_ids" {
  description = "List of security group IDs for Neptune cluster"
  type        = list(string)
  default     = []
}

variable "backup_retention_period" {
  description = "Backup retention period in days"
  type        = number
  default     = 1
}

variable "preferred_backup_window" {
  description = "Preferred backup window (UTC)"
  type        = string
  default     = "03:00-04:00"
}

variable "preferred_maintenance_window" {
  description = "Preferred maintenance window (UTC)"
  type        = string
  default     = "sun:04:00-sun:05:00"
}

variable "skip_final_snapshot" {
  description = "Skip final snapshot when deleting (dev only)"
  type        = bool
  default     = true
}

variable "deletion_protection" {
  description = "Protection against accidental deletion"
  type        = bool
  default     = false
}

variable "apply_immediately" {
  description = "Apply changes immediately"
  type        = bool
  default     = true
}

variable "tags" {
  description = "Tags to apply to all Neptune resources"
  type        = map(string)
  default     = {}
}

variable "neptune_cluster_name" {
  description = "Custom name for the Neptune cluster (optional)"
  type        = string
  default     = null
}

# VPC Configuration
variable "vpc_id" {
  description = "VPC ID where Neptune will be deployed"
  type        = string
}

variable "subnet_cidr_blocks" {
  description = "CIDR blocks of the subnets"
  type        = list(string)
  default     = []
}

variable "lambda_security_group_ids" {
  description = "Security group IDs of Lambda functions that need access to Neptune"
  type        = list(string)
  default     = []
}

# Serverless Configuration
variable "serverless_min_capacity" {
  description = "Minimum Neptune Serverless capacity (NCUs)"
  type        = number
  default     = 1
}

variable "serverless_max_capacity" {
  description = "Maximum Neptune Serverless capacity (NCUs)"
  type        = number
  default     = 8
}

variable "iam_database_authentication_enabled" {
  description = "Enable IAM database authentication"
  type        = bool
  default     = false
}

# Notebook Configuration
variable "create_neptune_notebook" {
  description = "Create SageMaker notebook instance for Neptune"
  type        = bool
  default     = true
}

variable "notebook_instance_type" {
  description = "SageMaker notebook instance type"
  type        = string
  default     = "ml.t3.medium"
}