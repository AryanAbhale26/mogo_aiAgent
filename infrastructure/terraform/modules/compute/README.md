# Module: compute

Creates the lab server: an Ubuntu 24.04 EC2 instance that uses an existing key pair for SSH.

## Security defaults

- Official Canonical image only (owner `099720109477`)
- Encrypted gp3 root disk, deleted with the server
- IMDSv2 required (`http_tokens = "required"`)
- `ignore_changes = [ami]` so a new Ubuntu release doesn't replace the server
- The key pair is referenced by name only; Terraform never creates or deletes it

## Inputs

| Name | Type | Description |
|---|---|---|
| `name_prefix` | string | Prefix for resource names |
| `subnet_id` | string | Subnet to launch in |
| `security_group_id` | string | Security group to attach |
| `key_name` | string | Existing EC2 key pair name |
| `instance_type` | string | `c7i-flex.large`, `m7i-flex.large`, `t3.medium` or `t3.large` |
| `root_volume_size` | number | Disk size in GB (20–50) |

## Outputs

| Name | Description |
|---|---|
| `instance_id` | EC2 instance ID |
| `public_ip` | Public IP (changes after stop/start) |
| `ami_id` | Image used |

## Example

```hcl
module "compute" {
  source = "../../modules/compute"

  name_prefix       = "mogo-lab"
  subnet_id         = module.network.public_subnet_id
  security_group_id = module.security.security_group_id
  key_name          = "my-key-pair"
  instance_type     = "c7i-flex.large"
  root_volume_size  = 30
}
```
