data "aws_iam_policy_document" "iam_lambda_gen_ai" {
  statement {
    effect = "Allow"

    actions = [
      "sqs:SendMessage",
      "sqs:ReceiveMessage",
      "sqs:DeleteMessage",
      "sqs:GetQueueAttributes"
    ]

    resources = [
      module.sqs_lambda_gen_ai.queue_arn,
    ]
  }
}
