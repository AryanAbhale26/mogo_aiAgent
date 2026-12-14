locals {
  web_ports = {
    http  = 80
    https = 443
  }
}
#the firewall itself(rules are added)
resource "aws_security_group" "server" {
  name        = "${var.name_prefix}-server-sg"
  description = "Lab server: SSH from admin IP , web from allowed range"
  vpc_id      = var.vpc_id
  tags = {
    Name = "${var.name_prefix}-server-sg"
  }
}
# IN: SSH only from your IP 
resource "aws_vpc_security_group_ingress_rule" "ssh" {
  security_group_id = aws_security_group.server.id
  description       = "SSH (key-based login only)"
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
  cidr_ipv4         = var.allowed_ssh_cidr
}

#IN  : web traffic, one rule per port (80 and 443)
resource "aws_vpc_security_group_ingress_rule" "web" {
  for_each          = local.web_ports
  security_group_id = aws_security_group.server.id
  description       = "Web traffic (${each.key})"
  ip_protocol       = "tcp"
  from_port         = each.value
  to_port           = each.value
  cidr_ipv4         = var.web_ingress_cidr
}
# OUT: the server may reach anything (downloads, APIs)
resource "aws_vpc_security_group_egress_rule" "all" {
  security_group_id = aws_security_group.server.id
  description       = "All outbound traffic"
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}