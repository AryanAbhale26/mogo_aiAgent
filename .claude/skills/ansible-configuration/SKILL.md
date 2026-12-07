---
name: ansible-configuration
description: Configure Ubuntu EC2 hosts reproducibly with Ansible.
---

# Ansible

- Use inventory variables and playbooks; avoid embedding host-specific public IPs in reusable roles.
- Use SSH key authentication and least privilege.
- Prefer idempotent modules over shell commands.
- Use `become` only where required.
- Keep roles small and reusable: base packages, Docker, kind prerequisites, and host configuration.
- Do not store private keys, passwords, or cloud credentials in the repository.
- Use Ansible Vault or an approved secret manager for sensitive variables.
- Run syntax checks and use check mode/diff where appropriate before applying.
- Verify Docker service state, user permissions, disk space, and required kernel settings.
- Document how to update inventory when EC2 public IP changes.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and run Ansible inventories, playbooks, and roles.
- Explain YAML task syntax, idempotency, `become`, and troubleshooting commands (`ansible-playbook --syntax-check`, `--check --diff`, `-vvv`).
