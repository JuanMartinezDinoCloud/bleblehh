module "dynamodb_table" {
  source     = "terraform-aws-modules/dynamodb-table/aws"
  name       = var.dynamodb_table_name
  hash_key   = var.dynamodb_table_hash_key
  attributes = var.dynamodb_table_attributes
  tags       = var.tags
}