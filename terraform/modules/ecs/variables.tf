# Basic Configuration
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "tags" {
  description = "A map of tags to assign to the resources"
  type        = map(string)
  default     = {}
}

# ECS Cluster Configuration
variable "cluster_name" {
  description = "Name of the ECS cluster"
  type        = string
  default     = null
}

variable "enable_execute_command" {
  description = "Enable execute command configuration"
  type        = bool
  default     = true
}

variable "execute_command_log_group" {
  description = "CloudWatch log group for execute command logging"
  type        = string
  default     = null
}

variable "capacity_provider_strategy" {
  description = "Capacity provider strategy configuration"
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

# ECS Services Configuration - This is the main variable for reusability
variable "services" {
  description = "Map of ECS service configurations"
  type = map(object({
    cpu    = number
    memory = number

    # Container definitions - fully configurable
    container_definitions = map(object({
      cpu                = optional(number)
      memory             = optional(number)
      memory_reservation = optional(number)
      essential          = optional(bool, true)
      image              = string

      port_mappings = optional(list(object({
        name           = optional(string)
        container_port = number
        protocol       = optional(string, "tcp")
      })), [])

      environment = optional(list(object({
        name  = string
        value = string
      })), [])

      secrets = optional(list(object({
        name      = string
        valueFrom = string
      })), [])

      readonly_root_filesystem = optional(bool, true)

      # Logging configuration
      enable_cloudwatch_logging = optional(bool, true)
      log_configuration = optional(object({
        log_driver = string
        options    = map(string)
      }))

      # FireLens configuration
      firelens_configuration = optional(object({
        type = string
      }))

      # Dependencies
      depends_on = optional(list(object({
        container_name = string
        condition      = string
      })), [])
    }))

    # Service Connect
    service_connect_configuration = optional(object({
      namespace = string
      service = optional(list(object({
        client_alias = object({
          port     = number
          dns_name = string
        })
        port_name      = string
        discovery_name = string
      })))
    }))

    # Load Balancer
    load_balancer = optional(object({
      service = object({
        target_group_arn = string
        container_name   = string
        container_port   = number
      })
    }))

    # Network Configuration
    subnet_ids = list(string)

    # Security Groups
    security_group_ingress_rules = optional(map(object({
      description                  = optional(string)
      from_port                    = optional(number)
      to_port                      = optional(number)
      ip_protocol                  = string
      cidr_ipv4                    = optional(string)
      cidr_ipv6                    = optional(string)
      referenced_security_group_id = optional(string)
      source_security_group_id     = optional(string)
    })), {})

    security_group_egress_rules = optional(map(object({
      description                   = optional(string)
      from_port                     = optional(number)
      to_port                       = optional(number)
      ip_protocol                   = string
      cidr_ipv4                     = optional(string)
      cidr_ipv6                     = optional(string)
      referenced_security_group_id  = optional(string)
      destination_security_group_id = optional(string)
      })), {
      all = {
        ip_protocol = "-1"
        cidr_ipv4   = "0.0.0.0/0"
      }
    })
  }))
  default = {}
}

variable "additional_task_role_policies" {
  description = "Additional IAM policy ARNs to attach to the task role"
  type        = list(string)
  default     = []
}
