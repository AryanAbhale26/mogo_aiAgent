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

output "instance_id" {
  description = "ID of the lab server"
  value       = module.compute.instance_id
}

output "server_public_ip" {
  description = "Public IP of the lab server"
  value       = module.compute.public_ip
}

output "ssh_command" {
  description = "Copy-paste this to log in"
  value       = "ssh -i ${var.ssh_private_key_path} ubuntu@${module.compute.public_ip}"
}
