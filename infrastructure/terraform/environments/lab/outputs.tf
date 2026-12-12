output "vpc_id" {
  description = "ID of the lab VPC"
  value       = module.network.vpc_id
}
output "public_subnet_id" {
  description = "ID of the lab public subnet"
  value       = module.network.public_subnet_id
}
output "security_group_id" {
  description = "ID of the lab server security group"
  value       = module.security.security_group_id
}

