# ECS Module

This Terraform module creates an ECS cluster with configurable services using the official `terraform-aws-modules/ecs/aws` module.

## Features

- **Full flexibility**: Service configuration is passed as a complete variable, allowing maximum reusability
- **Multiple containers**: Support for multiple container definitions per service
- **Advanced Logging**: Support for CloudWatch Logs and FireLens
- **Service Connect**: Service discovery configuration
- **Load Balancer**: ALB/NLB integration
- **Security Groups**: Flexible security group rules configuration
- **Capacity Providers**: Support for Fargate and Fargate Spot

## Basic Usage

```hcl
module "ecs" {
  source = "./modules/ecs"

  project_name = "my-project"
  environment  = "dev"

  services = {
    webapp = {
      cpu    = 512
      memory = 1024
      
      container_definitions = {
        app = {
          image = "nginx:latest"
          port_mappings = [
            {
              container_port = 80
            }
          ]
        }
      }
      
      subnet_ids = ["subnet-12345", "subnet-67890"]
    }
  }
}
```

## Advanced Usage

For more complex cases with multiple containers, logging, and load balancer, check the `examples.tf` file.

## Variables Principales

### Required

- `project_name`: Project name
- `environment`: Environment (dev, staging, prod)

### Services

The `services` variable is a map that defines all ECS services. Each service can have:

- **Container Definitions**: Complete container definitions
- **Networking**: Subnets and security groups
- **Load Balancer**: ALB/NLB configuration
- **Service Connect**: Service discovery
- **Logging**: CloudWatch and FireLens

## Estructura de Container Definition

```hcl
container_definitions = {
  container_name = {
    image                = "mi-imagen:tag"
    cpu                  = 512
    memory              = 1024
    essential           = true
    
    port_mappings = [
      {
        container_port = 8080
        protocol      = "tcp"
      }
    ]
    
    environment = [
      {
        name  = "ENV_VAR"
        value = "valor"
      }
    ]
    
    secrets = [
      {
        name      = "SECRET"
        valueFrom = "arn:aws:secretsmanager:..."
      }
    ]
  }
}
```

## Outputs

- `cluster_arn`: ECS cluster ARN
- `cluster_name`: Cluster name
- `services`: Information about all created services
- `service_arns`: Service ARNs
- `task_definitions`: Task definition ARNs

## ECR Image Examples

To use an existing ECR image:

```hcl
services = {
  mi-app = {
    cpu    = 1024
    memory = 2048
    
    container_definitions = {
      app = {
        image = "123456789012.dkr.ecr.us-east-1.amazonaws.com/mi-app:latest"
        port_mappings = [
          {
            container_port = 8080
          }
        ]
      }
    }
    
    subnet_ids = var.subnet_ids
  }
}
```

## Logging with FireLens

```hcl
container_definitions = {
  fluent-bit = {
    image = "906394416424.dkr.ecr.us-west-2.amazonaws.com/aws-for-fluent-bit:stable"
    firelens_configuration = {
      type = "fluentbit"
    }
  }
  
  app = {
    image = "mi-app:latest"
    depends_on = [
      {
        container_name = "fluent-bit"
        condition      = "START"
      }
    ]
    log_configuration = {
      log_driver = "awsfirelens"
      options = {
        Name           = "firehose"
        region         = "us-east-1"
        delivery_stream = "mi-stream"
      }
    }
  }
}
```

## Notes

- The module uses the official AWS ECS module, ensuring best practices
- All hardcoded configurations have been moved to variables for maximum flexibility
- Resource names are automatically generated based on `project_name` and `environment`
- The module is fully reusable for different projects and environments
