# Module: security

Creates the security group (firewall) for the lab server.

## Rules

| Direction | Port    | Source                                                      | Purpose                                     |
| --------- | ------- | ----------------------------------------------------------- | ------------------------------------------- |
| Inbound   | 22      | `allowed_ssh_cidr` (admin `/32`, or `0.0.0.0/0`; key-only login) | SSH                                    |
| Inbound   | 80, 443 | `web_ingress_cidr`                                          | Website via the ingress controller          |
| Outbound  | all     | `0.0.0.0/0`                                                 | Image pulls, package updates, external APIs |

Kubernetes API, Argo CD, Grafana and Prometheus are not opened; reach them through an SSH tunnel.

## Inputs

| Name               | Type   | Description                                    |
| ------------------ | ------ | ---------------------------------------------- |
| `name_prefix`      | string | Prefix for resource names                      |
| `vpc_id`           | string | VPC to create the group in                     |
| `allowed_ssh_cidr` | string | Who may SSH in, e.g. `203.0.113.10/32` or `0.0.0.0/0` |
| `web_ingress_cidr` | string | Who can reach ports 80/443                     |

## Outputs

| Name                | Description              |
| ------------------- | ------------------------ |
| `security_group_id` | ID of the security group |

## Example

```hcl
module "security" {
  source = "../../modules/security"

  name_prefix      = "mogo-lab"
  vpc_id           = module.network.vpc_id
  allowed_ssh_cidr = "203.0.113.10/32"
  web_ingress_cidr = "0.0.0.0/0"
}
```
