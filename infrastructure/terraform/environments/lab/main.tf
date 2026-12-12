locals {
  name_prefix = "${var.project}-${var.environment}"
}
module "network" {
  source             = "../../modules/network"
  name_prefix        = local.name_prefix
  vpc_cidr           = var.vpc_cidr
  public_subnet_cidr = var.public_subnet_cidr
  availability_zone  = var.availability_zone
}
module "security" {
  source           = "../../modules/security"
  name_prefix      = local.name_prefix
  vpc_id           = module.network.vpc_id
  allowed_ssh_cidr = var.allowed_ssh_cidr
  web_ingress_cidr = var.web_ingress_cidr
}
module "compute" {
  source = "../../modules/compute"

  name_prefix       = local.name_prefix
  subnet_id         = module.network.public_subnet_id
  security_group_id = module.security.security_group_id
  key_name          = var.key_name
  instance_type     = var.instance_type
  root_volume_size  = var.root_volume_size
}
