output "instance_id" {
  description = "ID of the EC2 server"
  value       = aws_instance.server.id
}

output "public_ip" {
  description = "Public IP of the server (changes after a stop/start)"
  value       = aws_instance.server.public_ip
}

output "ami_id" {
  description = "Ubuntu image the server was built from"
  value       = aws_instance.server.ami
}
