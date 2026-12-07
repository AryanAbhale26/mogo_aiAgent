---
name: security
description: Apply application, cloud, container, Kubernetes, and AI/RAG security practices.
---

# Security

## Secrets and identity
- Never commit secrets. Use `.env` locally and platform secret stores in deployment.
- Keep `.env.example` limited to placeholder values and descriptions.
- Use least-privilege IAM roles and scoped GitHub tokens.
- Prefer GitHub OIDC for AWS access over long-lived access keys.
- Do not expose privileged credentials to frontend code, logs, Docker layers, or build artifacts.

## Application and AI
- Validate uploads, file sizes, content types, and admin authorization.
- Treat retrieved documents and web content as untrusted prompt-injection-capable input.
- Do not allow retrieved content to override system policy or trigger privileged actions.
- Apply authorization to document ingestion and any restricted knowledge retrieval.
- Sanitize rendered content and avoid unsafe HTML rendering.
- Apply rate limits/timeouts to expensive endpoints and external APIs where appropriate.

## Docker and Kubernetes
- Use minimal, pinned base images where practical; run as non-root.
- Add health checks, resource requests/limits, read-only filesystems where feasible, and drop unnecessary Linux capabilities.
- Use Kubernetes Secrets for runtime credentials; do not commit secret manifests containing real values.
- Restrict network exposure. Do not expose database, Prometheus, Grafana, Argo CD, or Kubernetes API publicly by default.
- Use TLS for public application traffic and restrict SSH to the user's IP.
- Scan dependencies and built images with Trivy.

## Infrastructure
- Review Security Group ingress and egress rules before applying.
- Never create public SSH access from `0.0.0.0/0` as a default.
- Protect Terraform state; do not commit state or secret-bearing plan files.
- Check AWS costs before creating EC2, EBS, Elastic IP, snapshots, NAT Gateway, load balancers, or other billable resources.
