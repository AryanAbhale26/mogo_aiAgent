variable "aws_region" {
  description = "aws region for every resource in this environment"
  type        = string
  default     = "ap-southeast-2"
}
variable "project" {
  description = "project name, used in the resource names and tags"
  type        = string
  default     = "mogo"
}
variable "environment" {
  description = "Environment name"
  type        = string
  default     = "lab"
  validation {
    condition     = contains(["lab", "staging", "prod"], var.environment)
    error_message = "environment must be lab, staging or prod."
  }
}