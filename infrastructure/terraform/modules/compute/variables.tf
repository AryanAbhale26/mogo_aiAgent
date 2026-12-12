variable "name_prefix" {
  description = "Prefix for every resource name, e.g. mogo-lab"
  type        = string
}

variable "subnet_id" {
  description = "Subnet to launch the server in"
  type        = string
}

variable "security_group_id" {
  description = "Security group (firewall) attached to the server"
  type        = string
}

variable "key_name" {
  description = "Name of an existing EC2 key pair (created in the AWS console) used for SSH"
  type        = string
}

variable "instance_type" {
  description = "EC2 size; kind + Argo CD + monitoring needs at least 4 GB RAM"
  type        = string

  validation {
    condition     = contains(["c7i-flex.large", "m7i-flex.large", "t3.medium", "t3.large"], var.instance_type)
    error_message = "instance_type must be c7i-flex.large, m7i-flex.large, t3.medium or t3.large (4 GB+ RAM, lab-sized)."
  }
}

variable "root_volume_size" {
  description = "Disk size in GB"
  type        = number

  validation {
    condition     = var.root_volume_size >= 20 && var.root_volume_size <= 50
    error_message = "root_volume_size must be between 20 and 50 GB."
  }
}
