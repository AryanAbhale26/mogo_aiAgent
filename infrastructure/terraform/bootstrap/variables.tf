variable "aws_region" {
  description = "aws region for the state bucket"
  type        = string
  default     = "ap-southeast-2"
}
variable "project" {
  description = "Project name , used in the bucket name and tags"
  type        = string
  default     = "mogo"
}