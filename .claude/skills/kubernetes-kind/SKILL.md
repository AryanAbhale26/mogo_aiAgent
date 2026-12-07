---
name: kubernetes-kind
description: Operate Kubernetes workloads on kind running inside AWS EC2.
---

# Kubernetes and kind

- Remember kind nodes are Docker containers running on the EC2 host; they are not EKS nodes.
- Keep Kubernetes manifests in the GitOps repository and make Argo CD the deployment owner.
- Use namespaces, Deployments, Services, ConfigMaps, Secrets, Ingress, probes, requests/limits, and PVCs as appropriate.
- Use Kustomize overlays for environment-specific differences; avoid duplicating entire manifests.
- Pin image tags/digests. Never deploy `latest`.
- Use readiness and liveness probes correctly; readiness controls traffic, liveness detects stuck processes.
- Use rolling update settings and document rollback.
- Persist PostgreSQL data with a PVC, while clearly documenting that a single EC2/kind lab is not highly available.
- Keep cluster API and internal dashboards private. Expose only the application ingress as required.
- Validate manifests before sync and verify Argo CD health and Kubernetes rollout status after changes.
- Do not run `kubectl apply` for application deployments behind Argo CD's back.

## Teaching & Learning Mode
- Teach step by step so the user can independently write and debug Kubernetes YAML manifests.
- Explain resource fields (`apiVersion`, `kind`, `metadata`, `spec`, probes, requests/limits) and troubleshooting commands (`kubectl get`, `kubectl describe`, `kubectl logs`, `kubectl rollout status`).
