# Module: network

Creates the network for one environment: a VPC with one public subnet that can reach the internet.

## What it creates

| Resource                        | Purpose                                                           |
| ------------------------------- | ----------------------------------------------------------------- |
| `aws_vpc`                       | The private network                                               |
| `aws_internet_gateway`          | Connects the VPC to the internet                                  |
| `aws_subnet` (public)           | Where the server runs                                             |
| `aws_route_table` + association | Sends internet traffic (`0.0.0.0/0`) through the gateway          |
| `aws_default_security_group`    | Takes over the VPC's default security group and removes all rules |

No NAT Gateway and no private subnets, to keep cost at $0.

## Inputs

| Name                 | Type   | Description                                         |
| -------------------- | ------ | --------------------------------------------------- |
| `name_prefix`        | string | Prefix for resource names, e.g. `mogo-lab`          |
| `vpc_cidr`           | string | VPC IP range, e.g. `10.20.0.0/16`                   |
| `public_subnet_cidr` | string | Subnet IP range inside the VPC, e.g. `10.20.1.0/24` |
| `availability_zone`  | string | e.g. `ap-southeast-2a`                              |

## Outputs

| Name               | Description             |
| ------------------ | ----------------------- |
| `vpc_id`           | ID of the VPC           |
| `vpc_cidr`         | IP range of the VPC     |
| `public_subnet_id` | ID of the public subnet |

## Example

```hcl
module "network" {
  source = "../../modules/network"

  name_prefix        = "mogo-lab"
  vpc_cidr           = "10.20.0.0/16"
  public_subnet_cidr = "10.20.1.0/24"
  availability_zone  = "ap-southeast-2a"
}
```
