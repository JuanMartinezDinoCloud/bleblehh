module "s3" {
  source  = "terraform-aws-modules/s3-bucket/aws"
  version = "~> 4.0"

  bucket = "${var.projectName}-${var.environment}-${var.s3_bucket_name}"

  force_destroy = true
  tags = merge(
    {
      Name        = "${var.projectName}-${var.environment}-${var.s3_bucket_name}"
      Environment = var.environment
    },
  )

  #attach_policy = true
  #policy = data.aws_iam_policy_document.bucket_policy.json
}

# data "aws_iam_policy_document" "bucket_policy" {
#   statement {
#     principals {
#       type        = "AWS"
#       identifiers = [
#         "arn:aws:iam::0000000000:role/ECSTaskExecutionRole"
#       ]
#     }

#     actions = [
#       "s3:ListBucket",
#       "s3:PutObject",
#       "s3:PutObjectAcl"
#     ]

#     resources = [
#       "arn:aws:s3:::${var.projectName}-${var.environment}-s3",
#       "arn:aws:s3:::${var.projectName}-${var.environment}-s3/*"
#     ]
#   }
# }
