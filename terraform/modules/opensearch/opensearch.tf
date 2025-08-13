# OpenSearch Serverless Security Policy for Encryption (must be created first)
resource "aws_opensearchserverless_security_policy" "encryption" {
  name        = "${var.collection_name}-enc-policy"
  type        = "encryption"
  description = "Encryption security policy for ${var.collection_name}"

  policy = jsonencode({
    Rules = [
      {
        Resource     = ["collection/${var.collection_name}"]
        ResourceType = "collection"
      }
    ]
    AWSOwnedKey = var.use_aws_owned_key
  })
}

# OpenSearch Serverless Security Policy for Network Access
resource "aws_opensearchserverless_security_policy" "network" {
  name        = "${var.collection_name}-net-policy"
  type        = "network"
  description = "Network security policy for ${var.collection_name}"

  policy = jsonencode([
    {
      Rules = [
        {
          Resource     = ["collection/${var.collection_name}"]
          ResourceType = "collection"
        },
        {
          Resource     = ["collection/${var.collection_name}"]
          ResourceType = "dashboard"
        }
      ]
      AllowFromPublic = var.allow_from_public
    }
  ])
}

# OpenSearch Serverless Collection
resource "aws_opensearchserverless_collection" "main" {
  name        = var.collection_name
  type        = var.collection_type
  description = var.description

  depends_on = [
    aws_opensearchserverless_security_policy.encryption,
    aws_opensearchserverless_security_policy.network
  ]

  tags = var.tags
}

# OpenSearch Serverless Data Access Policy
resource "aws_opensearchserverless_access_policy" "data" {
  name        = "${var.collection_name}-data-policy"
  type        = "data"
  description = "Data access policy for ${var.collection_name}"

  policy = jsonencode([
    {
      Rules = [
        {
          Resource = [
            "collection/${var.collection_name}"
          ]
          Permission   = ["aoss:*"]
          ResourceType = "collection"
        },
        {
          Resource = [
            "index/${var.collection_name}/*"
          ]
          Permission   = var.data_access_permissions
          ResourceType = "index"
        }
      ]
      Principal = length(var.data_access_principals) > 0 ? var.data_access_principals : ["*"]
    }
  ])

  depends_on = [aws_opensearchserverless_collection.main]
}

# VPC Endpoint for OpenSearch Serverless (optional)
resource "aws_opensearchserverless_vpc_endpoint" "main" {
  count = var.create_vpc_endpoint ? 1 : 0

  name               = "${var.collection_name}-vpc-endpoint"
  vpc_id             = var.vpc_id
  subnet_ids         = var.subnet_ids
  security_group_ids = var.security_group_ids
}
