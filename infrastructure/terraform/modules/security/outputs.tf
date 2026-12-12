output "security_group_id" {
  description = "ID of the server security group "
  value       = aws_security_group.server.id
}