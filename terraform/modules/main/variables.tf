# main variables
variable "projectName" {
  description = "The name of the project"
  type        = string
}

variable "projectDescription" {
  description = "The description of the project"
  type        = string
}

variable "environment" {
  description = "The environment (e.g., dev, prod)"
  type        = string
}

# dynamo variable definitions
variable "dynamodb_table_name" {
  description = "The name of the DynamoDB table"
  type        = string
}
variable "dynamodb_table_hash_key" {
  description = "The hash key for the DynamoDB table"
  type        = string
}
variable "dynamodb_table_attributes" {
  description = "The attributes for the DynamoDB table"
  type = list(object({
    name = string
    type = string
  }))
}
variable "tags" {
  description = "Tags to apply to the resources"
  type        = map(string)
}

# s3 variable definitions
variable "s3_bucket_name" {
  description = "The name of the S3 bucket"
  type        = string
  default     = "s3-bucket"
}

# lambda variable definitions
variable "runtime" {
  description = "The runtime for the Lambda function"
  type        = string
  default     = "python3.11"
}
variable "handler" {
  description = "The handler for the Lambda function"
  type        = string
  default     = "lambda_function.lambda_handler"
}
variable "timeout" {
  description = "The timeout for the Lambda function in seconds"
  type        = number
  default     = 30
}
variable "local_existing_package" {
  description = "Whether to use a local existing package for the Lambda function"
  type        = string
}
variable "provisioned_concurrent_executions" {
  description = "The number of provisioned concurrent executions for the Lambda function"
  type        = number
  default     = 100
}
variable "lambda_envs" {
  description = "Environment variables for the Lambda function"
  type        = map(string)
  default     = {}
}
variable "architectures" {
  description = "The architectures for the Lambda function"
  type        = list(string)
  default     = ["x86_64"]
}
variable "subnets" {
  description = "The VPC subnet IDs for the Lambda function"
  type        = list(string)
  default     = []
}

variable "layer_zip_file" {
  description = "The path to the Lambda layer zip file"
  type        = string
  default     = ""
}

variable "vpc_id" {
  description = "The VPC ID where resources will be created"
  type        = string
}

variable "vpc_cidr_block" {
  description = "The CIDR block of the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "subnet_cidr_blocks" {
  description = "List of CIDR blocks for the 6 subnets"
  type        = list(string)
  default = [
    "10.0.1.0/24",
    "10.0.2.0/24",
    "10.0.3.0/24",
    "10.0.4.0/24",
    "10.0.5.0/24",
    "10.0.6.0/24"
  ]
}

variable "source_code_hash" {
  description = "The source code hash for the Lambda layer"
  type        = string
  default     = ""
}