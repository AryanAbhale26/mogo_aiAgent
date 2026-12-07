---
name: gitops-argocd
description: Manage Kubernetes delivery declaratively with Argo CD and a GitOps repository.
---

# GitOps and Argo CD

- The GitOps repository is the source of truth for deployed Kubernetes state.
- GitHub Actions builds and publishes images, then proposes image-tag changes in Git.
- Argo CD pulls the GitOps repository and reconciles the cluster.
- Do not give GitHub Actions direct cluster-admin credentials.
- Use Kustomize base/overlays for environment differences.
- Keep application source and deployment configuration logically separated.
- Configure Argo CD Applications with explicit repo, path, target revision, and destination namespace.
- Start with manual sync or carefully scoped automated sync; enable pruning/self-heal only after understanding consequences.
- Protect production changes with PR review and branch protection.
- Document sync status, health status, rollback, and recovery.
- Never store repository credentials or tokens in plaintext manifests.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and troubleshoot Argo CD `Application` manifests and Kustomize overlays.
- Explain sync policies, health checks, and troubleshooting commands (`argocd app get`, `argocd app sync`, `kubectl get applications -n argocd`).
