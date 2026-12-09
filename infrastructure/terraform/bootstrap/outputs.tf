output "state_bucket_name" {
  description = "put this name in the environments/lab/backend.tf"
  value       = aws_s3_bucket.state.bucket
}
output "state_bucket_region" {
  description = "Region of the state bucket"
  value       = var.aws_region
}