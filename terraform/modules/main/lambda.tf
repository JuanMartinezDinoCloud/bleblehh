module "lambda" {
  source  = "terraform-aws-modules/lambda/aws"
  version = "6.7.1"

  function_name          = "${var.projectName}-${var.environment}"
  description            = "${var.projectDescription}-${var.environment}"
  handler                = var.handler
  runtime                = var.runtime
  publish                = true
  timeout                = var.timeout
  attach_tracing_policy  = true
  tracing_mode           = "Active"
  create_package         = false
  local_existing_package = var.local_existing_package
  ## provisioned_concurrent_executions = var.provisioned_concurrent_executions
  architectures = var.architectures

  environment_variables = merge(
    var.lambda_envs,
    {
      PROJECT_NAME = var.projectName
      ENVIRONMENT  = var.environment
    }
  )

  layers = [
    aws_lambda_layer_version.lambda_layer.arn,
  ]

  attach_policy_jsons = true
  policy_jsons = [
    data.aws_iam_policy_document.iam_lambda_gen_ai.json,
  ]
  number_of_policy_jsons = 1

  allowed_triggers = {
    sqs = {
      principal  = "sqs.amazonaws.com"
      source_arn = module.sqs_lambda_gen_ai.queue_arn
    }
  }

  event_source_mapping = {
    sqs = {
      event_source_arn        = module.sqs_lambda_gen_ai.queue_arn
      function_response_types = ["ReportBatchItemFailures"]
    }
  }

  vpc_subnet_ids         = var.subnets
  vpc_security_group_ids = [module.sg_lambda.security_group_id]
  attach_network_policy  = true

  tags = var.tags
}
