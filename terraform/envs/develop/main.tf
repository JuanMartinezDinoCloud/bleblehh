module "bleblubla_iac_gen_ai" {
  source                    = "../../modules/main"
  projectName               = var.project_name
  environment               = var.environment
  projectDescription        = var.project_description
  runtime                   = var.runtime
  dynamodb_table_name       = var.dynamodb_table_name
  s3_bucket_name            = var.s3_bucket_name
  subnets                   = local.subnets
  vpc_id                    = local.vpc_id
  layer_zip_file            = var.layer_zip_file
  local_existing_package    = var.local_existing_package
  dynamodb_table_hash_key   = var.dynamodb_table_hash_key
  dynamodb_table_attributes = var.dynamodb_table_attributes
  tags                      = var.tags
}

module "opensearch_serverless" {
  source = "../../modules/opensearch"

  # Basic configuration
  collection_name = var.opensearch_collection_name
  collection_type = var.opensearch_collection_type
  description     = var.opensearch_description

  # Network security configuration
  allow_from_public = var.opensearch_allow_from_public
  vpc_endpoint_ids  = []

  # Encryption configuration
  use_aws_owned_key = var.opensearch_use_aws_owned_key
  kms_key_arn       = var.opensearch_kms_key_arn

  # Data access configuration
  data_access_permissions = var.opensearch_data_access_permissions
  data_access_principals  = var.opensearch_data_access_principals

  # VPC endpoint configuration (optional)
  create_vpc_endpoint = var.opensearch_create_vpc_endpoint
  vpc_id              = var.opensearch_create_vpc_endpoint ? local.vpc_id : null
  subnet_ids          = var.opensearch_create_vpc_endpoint ? local.subnets : []
  security_group_ids  = []

  # Tags
  tags = var.tags
}

# Neptune Module - Graph Database for AI/GenAI workloads (Serverless)
module "neptune_cluster" {
  source  = "dstrates/neptune/aws"
  version = "0.2.0"

  # Basic configuration
  cluster_identifier     = var.neptune_cluster_name
  create_neptune_cluster = true

  # Serverless configuration
  enable_serverless = true
  engine_version    = "1.2.1.0" # Serverless compatible version
  instance_class    = "db.serverless"
  min_capacity      = var.neptune_serverless_min_capacity
  max_capacity      = var.neptune_serverless_max_capacity

  # Network configuration
  create_neptune_subnet_group   = true
  subnet_ids                    = local.subnets
  create_neptune_security_group = true
  vpc_id                        = local.vpc_id
  # Security group configuration will be handled by the module
  vpc_security_group_ids = [module.bleblubla_iac_gen_ai.lambda_security_group_id]

  # Parameter groups
  create_neptune_cluster_parameter_group = true
  create_neptune_parameter_group         = true

  # Backup settings (minimal for dev)
  backup_retention_period      = var.neptune_backup_retention_period
  preferred_backup_window      = var.neptune_preferred_backup_window
  preferred_maintenance_window = var.neptune_preferred_maintenance_window

  # Development settings
  skip_final_snapshot = var.neptune_skip_final_snapshot
  deletion_protection = var.neptune_deletion_protection
  apply_immediately   = var.neptune_apply_immediately

  # Disable features to save costs in dev
  iam_database_authentication_enabled = var.neptune_iam_database_authentication_enabled
  create_neptune_cluster_endpoint     = false
  create_neptune_cluster_snapshot     = false

  # Tags
  tags = var.tags
}

# Data source for Secrets Manager
data "aws_secretsmanager_secret" "app_secrets" {
  count = var.ecs_secrets_manager_name != null ? 1 : 0
  name  = var.ecs_secrets_manager_name
}

# IAM policy for Secrets Manager access
resource "aws_iam_policy" "ecs_secrets_policy" {
  count = var.ecs_secrets_manager_name != null ? 1 : 0
  name  = "${var.project_name}-${var.environment}-ecs-secrets-policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "secretsmanager:GetSecretValue"
        ]
        Resource = data.aws_secretsmanager_secret.app_secrets[0].arn
      }
    ]
  })

  tags = var.tags
}

# IAM role for ECS task with Secrets Manager permissions
resource "aws_iam_role" "ecs_task_role" {
  count = var.ecs_secrets_manager_name != null ? 1 : 0
  name  = "${var.project_name}-${var.environment}-ecs-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = var.tags
}

# Attach Secrets Manager policy to task role
resource "aws_iam_role_policy_attachment" "ecs_secrets_policy_attachment" {
  count      = var.ecs_secrets_manager_name != null ? 1 : 0
  role       = aws_iam_role.ecs_task_role[0].name
  policy_arn = aws_iam_policy.ecs_secrets_policy[0].arn
}

module "ecs_service" {
  source = "../../modules/ecs"

  project_name = var.project_name
  environment  = var.environment

  cluster_name               = "${var.ecs_cluster_name}-${var.environment}"
  enable_execute_command     = var.ecs_enable_execute_command
  capacity_provider_strategy = var.ecs_capacity_provider_strategy

  services = {
    "${var.ecs_service_name}" = {
      cpu    = var.ecs_service_cpu
      memory = var.ecs_service_memory

      # Task role for accessing AWS services
      task_role_arn = var.ecs_secrets_manager_name != null ? aws_iam_role.ecs_task_role[0].arn : null

      container_definitions = {
        app = {
          image = var.ecs_container_image
          port_mappings = [
            {
              container_port = var.ecs_container_port
              protocol       = "tcp"
            }
          ]
          environment = concat([
            {
              name  = "ENV"
              value = var.environment
            },
            {
              name  = "PROJECT"
              value = var.project_name
            },
            {
              name  = "NEPTUNE_ENDPOINT"
              value = module.neptune_cluster.neptune_cluster_endpoint
            },
            {
              name  = "OPENSEARCH_ENDPOINT"
              value = module.opensearch_serverless.collection_endpoint
            },
            {
              name  = "SECRETS_MANAGER_SECRET_NAME"
              value = var.ecs_secrets_manager_name != null ? var.ecs_secrets_manager_name : ""
            }
          ], var.ecs_container_environment)

          # Note: Secrets will be handled separately through task execution role
          # The ECS module may not support secrets in this format
        }
      }

      subnet_ids = local.subnets

      security_group_ingress_rules = var.ecs_security_group_ingress_rules

      # Service Connect configuration
      service_connect_configuration = var.ecs_enable_service_connect ? {
        namespace = var.ecs_service_connect_namespace
        service = [
          {
            client_alias = {
              port     = var.ecs_container_port
              dns_name = var.ecs_service_name
            }
            port_name      = var.ecs_service_name
            discovery_name = var.ecs_service_name
          }
        ]
      } : null

      # Load balancer configuration
      load_balancer = var.ecs_enable_load_balancer && var.ecs_target_group_arn != null ? {
        service = {
          target_group_arn = var.ecs_target_group_arn
          container_name   = "app"
          container_port   = var.ecs_container_port
        }
      } : null
    }
  }

  tags = var.tags
}
