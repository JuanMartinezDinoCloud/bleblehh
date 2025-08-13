# Security Group for Lambda Function
module "sg_lambda" {
  source  = "terraform-aws-modules/security-group/aws"
  version = "~> 5.0"

  name        = "${var.projectName}-${var.environment}-lambda-sg"
  description = "Security group for Lambda function - allows connections from VPC subnets"
  vpc_id      = var.vpc_id

  # Ingress rules - Allow traffic from all 6 subnets
  ingress_with_cidr_blocks = [
    # HTTP
    {
      from_port   = 80
      to_port     = 80
      protocol    = "tcp"
      description = "HTTP from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # HTTPS
    {
      from_port   = 443
      to_port     = 443
      protocol    = "tcp"
      description = "HTTPS from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # DynamoDB port
    {
      from_port   = 8000
      to_port     = 8000
      protocol    = "tcp"
      description = "DynamoDB local from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # MySQL/Aurora
    {
      from_port   = 3306
      to_port     = 3306
      protocol    = "tcp"
      description = "MySQL/Aurora from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # PostgreSQL
    {
      from_port   = 5432
      to_port     = 5432
      protocol    = "tcp"
      description = "PostgreSQL from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # Redis
    {
      from_port   = 6379
      to_port     = 6379
      protocol    = "tcp"
      description = "Redis from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # Neptune (Graph DB)
    {
      from_port   = 8182
      to_port     = 8182
      protocol    = "tcp"
      description = "Neptune from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # OpenSearch
    {
      from_port   = 9200
      to_port     = 9200
      protocol    = "tcp"
      description = "OpenSearch from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # OpenSearch SSL
    {
      from_port   = 9243
      to_port     = 9243
      protocol    = "tcp"
      description = "OpenSearch SSL from VPC subnets"
      cidr_blocks = join(",", var.subnet_cidr_blocks)
    },
    # Allow all traffic from VPC CIDR (more permissive approach)
    {
      from_port   = 0
      to_port     = 65535
      protocol    = "tcp"
      description = "All TCP traffic from VPC"
      cidr_blocks = var.vpc_cidr_block
    }
  ]

  # Egress rules - Allow all outbound traffic
  egress_with_cidr_blocks = [
    {
      from_port   = 0
      to_port     = 0
      protocol    = "-1"
      description = "All outbound traffic"
      cidr_blocks = "0.0.0.0/0"
    }
  ]

  tags = merge(
    var.tags,
    {
      Name        = "${var.projectName}-${var.environment}-lambda-sg"
      Environment = var.environment
      Type        = "Lambda Security Group"
    }
  )
}

# Security Group for VPC Endpoints (if needed)
module "sg_vpc_endpoints" {
  source  = "terraform-aws-modules/security-group/aws"
  version = "~> 5.0"

  name        = "${var.projectName}-${var.environment}-vpc-endpoints-sg"
  description = "Security group for VPC endpoints"
  vpc_id      = var.vpc_id

  # Allow HTTPS traffic from VPC
  ingress_with_cidr_blocks = [
    {
      from_port   = 443
      to_port     = 443
      protocol    = "tcp"
      description = "HTTPS from VPC"
      cidr_blocks = var.vpc_cidr_block
    }
  ]

  # Allow all outbound traffic
  egress_with_cidr_blocks = [
    {
      from_port   = 0
      to_port     = 0
      protocol    = "-1"
      description = "All outbound traffic"
      cidr_blocks = "0.0.0.0/0"
    }
  ]

  tags = merge(
    var.tags,
    {
      Name        = "${var.projectName}-${var.environment}-vpc-endpoints-sg"
      Environment = var.environment
      Type        = "VPC Endpoints Security Group"
    }
  )
}
