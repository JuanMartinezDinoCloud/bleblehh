# OpenSearch Serverless does not require user/password credentials
# Authentication is handled completely through IAM access policies

# NOTE: If you need credentials for the application in the future, uncomment the following:
# data "aws_secretsmanager_secret" "os_credentials" {
#   name = "OS_CREDENTIALS"
# }

# data "aws_secretsmanager_secret_version" "os_credentials" {
#   secret_id = data.aws_secretsmanager_secret.os_credentials.id
# }

# locals {
#   os_credentials = jsondecode(data.aws_secretsmanager_secret_version.os_credentials.secret_string)
#   os_user        = local.os_credentials["OS_USER"]
#   os_password    = local.os_credentials["OS_PASSWORD"]
# }
