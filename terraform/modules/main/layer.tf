resource "aws_lambda_layer_version" "lambda_layer" {
  layer_name          = "${var.projectName}-${var.environment}-layer"
  compatible_runtimes = [var.runtime]
  source_code_hash    = var.source_code_hash
  filename            = var.layer_zip_file
  lifecycle {
    create_before_destroy = true
  }
}
