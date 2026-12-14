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

variable "allowed_ssh_cidr" {
  description = "Who may SSH in: your IP with /32, or 0.0.0.0/0 for any IP; set it in terraform.tfvars"
  type        = string

}
variable "web_ingress_cidr" {
  description = "who may reach the website on the ports 80 and 443"
  type        = string
  default     = "0.0.0.0/0"

}
variable "instance_type" {
  description = "EC2 size for the lab server (m7i-flex.large: 8 GB RAM for kind + Argo CD + monitoring; free-tier eligible on newer accounts)"
  type        = string
  default     = "m7i-flex.large"
}

variable "root_volume_size" {
  description = "Lab server disk size in GB"
  type        = number
  default     = 30
}

variable "key_name" {
  description = "Existing EC2 key pair name for SSH; set it in terraform.tfvars"
  type        = string
}

variable "ssh_private_key_path" {
  description = "Where the key's private .pem file is on your computer (only used to print the SSH command)"
  type        = string
  default     = "~/.ssh/Practice.pem"
}
