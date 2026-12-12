output "vpc_id" {
  description = "ID of the VPC"
  value       = aws_vpc.main.id
}
output "vpc_cidr" {
  description = "IP Range of the VPC"
  value       = aws_vpc.main.cidr_block
}
output "public_subnet_id" {
  description = "ID of the public subnet(where the server goes)"
  value       = aws_subnet.public.id
}