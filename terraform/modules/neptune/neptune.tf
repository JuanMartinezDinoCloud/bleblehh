# Security Group for Neptune Serverless
resource "aws_security_group" "neptune_serverless" {
  name        = "${var.project_name}-${var.environment}-neptune-serverless-sg"
  description = "Security group for Neptune Serverless cluster"
  vpc_id      = var.vpc_id

  # Allow inbound traffic from Lambda security group
  ingress {
    from_port       = 8182
    to_port         = 8182
    protocol        = "tcp"
    security_groups = var.lambda_security_group_ids
    description     = "Neptune Gremlin from Lambda"
  }

  # Allow inbound traffic from specific subnets
  ingress {
    from_port   = 8182
    to_port     = 8182
    protocol    = "tcp"
    cidr_blocks = var.subnet_cidr_blocks
    description = "Neptune Gremlin from VPC subnets"
  }

  # Allow all outbound traffic
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
    description = "All outbound traffic"
  }

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-neptune-serverless-sg"
  })
}

# Neptune Serverless Cluster
resource "aws_neptune_cluster" "serverless" {
  cluster_identifier = var.neptune_cluster_name != null ? var.neptune_cluster_name : "${var.project_name}-${var.environment}-neptune-serverless"
  engine             = "neptune"
  engine_version     = var.engine_version

  # Allow major version upgrades
  allow_major_version_upgrade = true

  # Serverless configuration
  serverless_v2_scaling_configuration {
    min_capacity = var.serverless_min_capacity
    max_capacity = var.serverless_max_capacity
  }

  # Network configuration
  neptune_subnet_group_name = aws_neptune_subnet_group.main.name
  vpc_security_group_ids    = [aws_security_group.neptune_serverless.id]

  # Backup configuration
  backup_retention_period      = var.backup_retention_period
  preferred_backup_window      = var.preferred_backup_window
  preferred_maintenance_window = var.preferred_maintenance_window

  # Security settings
  skip_final_snapshot                 = var.skip_final_snapshot
  deletion_protection                 = var.deletion_protection
  apply_immediately                   = var.apply_immediately
  iam_database_authentication_enabled = var.iam_database_authentication_enabled

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-neptune-serverless"
  })
}

# Neptune Subnet Group
resource "aws_neptune_subnet_group" "main" {
  name       = "${var.project_name}-${var.environment}-neptune-subnet-group"
  subnet_ids = var.subnet_ids

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-neptune-subnet-group"
  })
}

# Neptune Parameter Group for optimization
resource "aws_neptune_parameter_group" "main" {
  name   = "${var.project_name}-${var.environment}-neptune-params"
  family = "neptune1.4"

  parameter {
    name  = "neptune_query_timeout"
    value = "120000"
  }

  parameter {
    name  = "neptune_streams"
    value = "1"
  }

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-neptune-params"
  })
}

# IAM Role for Neptune Notebook
resource "aws_iam_role" "neptune_notebook" {
  name = "${var.project_name}-${var.environment}-neptune-notebook-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "sagemaker.amazonaws.com"
        }
      }
    ]
  })

  tags = var.tags
}

# IAM Policy for Neptune Notebook
resource "aws_iam_role_policy" "neptune_notebook" {
  name = "${var.project_name}-${var.environment}-neptune-notebook-policy"
  role = aws_iam_role.neptune_notebook.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "neptune-db:*",
          "neptune-graph:*"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          "arn:aws:s3:::${var.project_name}-${var.environment}-*",
          "arn:aws:s3:::${var.project_name}-${var.environment}-*/*"
        ]
      }
    ]
  })
}

# Attach managed policy for SageMaker execution
resource "aws_iam_role_policy_attachment" "neptune_notebook_execution" {
  role       = aws_iam_role.neptune_notebook.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSageMakerFullAccess"
}

# SageMaker Notebook Instance for Neptune
resource "aws_sagemaker_notebook_instance" "neptune" {
  count                  = var.create_neptune_notebook ? 1 : 0
  name                   = "${var.project_name}-${var.environment}-neptune-notebook"
  role_arn               = aws_iam_role.neptune_notebook.arn
  instance_type          = var.notebook_instance_type
  subnet_id              = var.subnet_ids[0]
  security_groups        = [aws_security_group.neptune_serverless.id]
  direct_internet_access = "Disabled"

  lifecycle_config_name = var.create_neptune_notebook ? aws_sagemaker_notebook_instance_lifecycle_configuration.neptune[0].name : null

  tags = merge(var.tags, {
    Name = "${var.project_name}-${var.environment}-neptune-notebook"
  })
}

# Lifecycle configuration for Neptune notebook
resource "aws_sagemaker_notebook_instance_lifecycle_configuration" "neptune" {
  count = var.create_neptune_notebook ? 1 : 0
  name  = "${var.project_name}-${var.environment}-neptune-notebook-lifecycle"

  on_create = base64encode(<<-EOT
    #!/bin/bash
    set -e
    
    # Install Neptune workbench
    sudo -u ec2-user -i <<'EOF'
    source /home/ec2-user/anaconda3/bin/activate JupyterSystemEnv
    
    # Install Neptune libraries
    pip install --upgrade gremlinpython
    pip install --upgrade neptune-python-utils
    pip install --upgrade awswrangler
    
    # Create Neptune configuration
    mkdir -p /home/ec2-user/SageMaker/neptune-config
    cat > /home/ec2-user/SageMaker/neptune-config/neptune.json << 'CONFIG'
    {
      "host": "${aws_neptune_cluster.serverless.endpoint}",
      "port": 8182,
      "ssl": true,
      "aws_region": "${data.aws_region.current.name}"
    }
    CONFIG
    
    # Create sample notebook
    cat > /home/ec2-user/SageMaker/Neptune-Getting-Started.ipynb << 'NOTEBOOK'
    {
     "cells": [
      {
       "cell_type": "markdown",
       "metadata": {},
       "source": [
        "# Neptune Serverless Getting Started\n",
        "\n",
        "This notebook helps you connect to your Neptune Serverless cluster and run basic queries."
       ]
      },
      {
       "cell_type": "code",
       "execution_count": null,
       "metadata": {},
       "source": [
        "# Import required libraries\n",
        "from gremlin_python.driver import client\n",
        "from gremlin_python.driver.driver_remote_connection import DriverRemoteConnection\n",
        "from gremlin_python.process.anonymous_traversal import traversal\n",
        "import json\n",
        "\n",
        "# Load Neptune configuration\n",
        "with open('neptune-config/neptune.json', 'r') as f:\n",
        "    config = json.load(f)\n",
        "\n",
        "# Connect to Neptune\n",
        "endpoint = f\"wss://{config['host']}:{config['port']}/gremlin\"\n",
        "connection = DriverRemoteConnection(endpoint, 'g')\n",
        "g = traversal().withRemote(connection)\n",
        "\n",
        "print(f\"Connected to Neptune: {config['host']}\")"
       ]
      },
      {
       "cell_type": "code",
       "execution_count": null,
       "metadata": {},
       "source": [
        "# Test basic query\n",
        "vertex_count = g.V().count().next()\n",
        "print(f\"Total vertices: {vertex_count}\")\n",
        "\n",
        "# Add a test vertex if empty\n",
        "if vertex_count == 0:\n",
        "    g.addV('person').property('name', 'Alice').property('age', 30).next()\n",
        "    g.addV('person').property('name', 'Bob').property('age', 25).next()\n",
        "    g.V().hasLabel('person').has('name', 'Alice').addE('knows').to(g.V().hasLabel('person').has('name', 'Bob')).next()\n",
        "    print(\"Sample data added\")\n",
        "\n",
        "# Query the data\n",
        "people = g.V().hasLabel('person').valueMap().toList()\n",
        "print(f\"People in graph: {people}\")"
       ]
      }
     ],
     "metadata": {
      "kernelspec": {
       "display_name": "Python 3",
       "language": "python",
       "name": "python3"
      },
      "language_info": {
       "codemirror_mode": {
        "name": "ipython",
        "version": 3
       },
       "file_extension": ".py",
       "mimetype": "text/x-python",
       "name": "python",
       "nbconvert_exporter": "python",
       "pygments_lexer": "ipython3",
       "version": "3.7.10"
      }
     },
     "nbformat": 4,
     "nbformat_minor": 4
    }
    NOTEBOOK
    
    EOF
    EOT
  )

  on_start = base64encode(<<-EOT
    #!/bin/bash
    set -e
    
    # Update Neptune configuration on start
    sudo -u ec2-user -i <<'EOF'
    # Update Neptune endpoint in config
    cat > /home/ec2-user/SageMaker/neptune-config/neptune.json << 'CONFIG'
    {
      "host": "${aws_neptune_cluster.serverless.endpoint}",
      "port": 8182,
      "ssl": true,
      "aws_region": "${data.aws_region.current.name}"
    }
    CONFIG
    EOF
    EOT
  )
}

# Data source for current region
data "aws_region" "current" {}