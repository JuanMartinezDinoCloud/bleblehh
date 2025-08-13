# OpenSearch Serverless Collection Configuration
variable "collection_name" {
  description = "Name of the OpenSearch Serverless collection"
  type        = string
}

variable "collection_type" {
  description = "Type of collection (SEARCH, TIMESERIES, or VECTORSEARCH)"
  type        = string
  default     = "SEARCH"

  validation {
    condition     = contains(["SEARCH", "TIMESERIES", "VECTORSEARCH"], var.collection_type)
    error_message = "Collection type must be one of: SEARCH, TIMESERIES, VECTORSEARCH."
  }
}

variable "description" {
  description = "Description of the OpenSearch Serverless collection"
  type        = string
  default     = "OpenSearch Serverless collection"
}

# Network Security Configuration
variable "allow_from_public" {
  description = "Whether to allow public access to the collection"
  type        = bool
  default     = false
}

variable "vpc_endpoint_ids" {
  description = "List of VPC endpoint IDs for network access"
  type        = list(string)
  default     = []
}

# Encryption Configuration
variable "use_aws_owned_key" {
  description = "Whether to use AWS-owned encryption key"
  type        = bool
  default     = true
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for encryption (required if use_aws_owned_key is false)"
  type        = string
  default     = null
}

# Data Access Configuration
variable "data_access_permissions" {
  description = "List of permissions for data access"
  type        = list(string)
  default = [
    "aoss:CreateIndex",
    "aoss:DeleteIndex",
    "aoss:UpdateIndex",
    "aoss:DescribeIndex",
    "aoss:ReadDocument",
    "aoss:WriteDocument"
  ]
}

variable "data_access_principals" {
  description = "List of principal ARNs for data access"
  type        = list(string)
  default     = []
}

# VPC Endpoint Configuration
variable "create_vpc_endpoint" {
  description = "Whether to create a VPC endpoint for the collection"
  type        = bool
  default     = false
}

variable "vpc_id" {
  description = "VPC ID for the VPC endpoint"
  type        = string
  default     = null
}

variable "subnet_ids" {
  description = "List of subnet IDs for the VPC endpoint"
  type        = list(string)
  default     = []
}

variable "security_group_ids" {
  description = "List of security group IDs for the VPC endpoint"
  type        = list(string)
  default     = []
}

# Common Configuration
variable "tags" {
  description = "A map of tags to assign to the resources"
  type        = map(string)
  default     = {}
}
