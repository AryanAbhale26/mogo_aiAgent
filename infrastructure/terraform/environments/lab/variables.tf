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
variable "vpc_cidr" {
  description = "IP range for the lab vpc"
  type        = string
  default     = "10.20.0.0/16"

}
variable "public_subnet_cidr" {
  description = "IP range for the lab's public subnet "
  type        = string
  default     = "10.20.1.0/24"

}
variable "availability_zone" {
  description = "Availability zone for the lab subnet and server"
  type        = string
  default     = "ap-southeast-2a"
}
