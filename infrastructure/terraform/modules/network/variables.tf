variable "name_prefix" {
  description = "Prefix for every resource name"
  type        = string
}
variable "vpc_cidr" {
  description = "IP range for the whole vpc "
  type        = string
  validation {
    condition     = can(cidrhost(var.vpc_cidr, 0))
    error_message = "vpc_cidr must be valid IPv4 CIDR block "
  }
}
variable "public_subnet_cidr" {
  description = "Ip range for the public subnet;must sit inside vpc_cidr"
  type        = string
  validation {
    condition     = can(cidrhost(var.public_subnet_cidr, 0))
    error_message = "public_subnet_cidr must be valid IPv4 CIDR block"
  }
}
variable "availability_zone" {
  description = "Availability zone for the subnet"
  type        = string
}