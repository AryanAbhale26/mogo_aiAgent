data "aws_caller_identity" "current" {}
locals {
  bucket_name = "${var.project}-tfstate-${data.aws_caller_identity.current.account_id}"
}
#1 the bucket itself
resource "aws_s3_bucket" "state" {
  bucket = local.bucket_name
  lifecycle {
    prevent_destroy = true
  }
}
#2 keep very old version of the state file
resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}
#3 encrypting the storage
resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# 4. Make it impossible to ever make the bucket public
resource "aws_s3_bucket_public_access_block" "state" {
  bucket = aws_s3_bucket.state.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}