---
name: github-actions-ci
description: Implement secure GitHub Actions CI workflows and image publishing.
---

# GitHub Actions CI

## Workflow design
- Use GitHub-hosted runners by default to avoid running CI services on the EC2 host.
- Separate pull-request validation from trusted-branch image publishing.
- Typical stages: checkout → setup runtime → install dependencies → lint → unit tests → SonarCloud → Trivy → Docker build → publish.
- Build frontend and backend images independently.
- Publish only from trusted branches/tags, not arbitrary fork pull requests.
- Tag images with the commit SHA; do not rely on mutable `latest` for deployments.
- Use a separate GitOps update workflow or job that opens a PR changing image tags.

## Security
- Set minimal workflow and job `permissions`.
- Pin third-party actions to reviewed commit SHAs where practical.
- Use GitHub Secrets for Docker Hub and SonarCloud credentials.
- Never print secrets or dump complete environments.
- Use GitHub OIDC for AWS authentication if AWS access is needed.
- Do not store kubeconfig or permanent EC2 SSH keys in GitHub Actions for this GitOps architecture.
- Protect `main` with required checks and pull-request review.

## Reliability
- Use dependency caching where safe.
- Set job timeouts and concurrency controls.
- Upload useful test and scan reports without exposing secrets.
- Ensure failed tests or security gates stop publishing.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and debug GitHub Actions workflows.
- Explain workflow syntax (`on`, `permissions`, `jobs`, `runs-on`, `steps`, `uses`, `with`, `secrets`) and how to inspect failed runs and logs.
