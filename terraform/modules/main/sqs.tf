module "sqs_lambda_gen_ai" {
  source                     = "terraform-aws-modules/sqs/aws"
  version                    = "4.0.1"
  name                       = "${var.projectName}-${var.environment}-sqs"
  visibility_timeout_seconds = 90
  create_dlq                 = true
  tags                       = var.tags
}