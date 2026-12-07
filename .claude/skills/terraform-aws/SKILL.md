---
name: terraform-aws
description: Provision the AWS lab infrastructure safely and repeatably with Terraform.
---

# Terraform and AWS

- Inspect current AWS account, region, identity, quotas, Free Tier/credit eligibility, and existing resources before planning.
- Default region is not assumed; use the user's confirmed region and make it configurable.
- Build the minimum required VPC/networking/EC2/EBS resources.
- Use variables, outputs, locals, and clear resource names.
- Pin Terraform/provider versions and commit `.terraform.lock.hcl`.
- Run `terraform fmt -check`, `terraform validate`, and inspect `terraform plan` before apply.
- Never run `terraform apply` or `destroy` without explicit approval.
- Never commit `.tfstate`, `.tfstate.backup`, secret-bearing plan files, or credentials.
- Protect remote state if/when remote backend is introduced; explain backend costs and setup.
- Review Security Group rules, EBS size/type, instance type, public IP behavior, and data transfer costs.
- Do not add NAT Gateway, EKS, RDS, Load Balancer, or Elastic IP without an explicit need and cost review.
- Provide teardown instructions, but do not execute teardown without permission.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and review Terraform configurations.
- Explain HCL blocks (`provider`, `variable`, `locals`, `resource`, `output`), state behavior, and troubleshooting commands (`terraform fmt`, `terraform validate`, `terraform plan`, `terraform state list`).
