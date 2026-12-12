variable "name_prefix" {
  description = "Prefix for every resource name, eg mogo-lab"
  type        = string

}
variable "vpc_id" {
  description = "ID of the vpc the security group belongs to "
  type        = string

}
variable "allowed_ssh_cidr" {
  description = "the only IP range allowed to SSH  use your IP with /32"
  type        = string
  validation {
    condition     = can(cidrhost(var.allowed_ssh_cidr, 0)) && var.allowed_ssh_cidr != "0.0.0.0/0"
    error_message = "allowed_ssh_cidr must be a valid CIDR like 203.0.113.10/32, and never 0.0.0.0/0."
  }
}
variable "web_ingress_cidr" {
  description = "who may reach the website on the ports 80 and 443"
  type        = string
  validation {
    condition     = can(cidrhost(var.web_ingress_cidr, 0))
    error_message = "web_ingress_cidr must be a valid CIDR"
  }
}