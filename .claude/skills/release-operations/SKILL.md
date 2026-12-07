---
name: release-operations
description: Prepare safe releases, rollback, incident response, and operational handover.
---

# Release and Operations

- Use immutable image tags and record the Git commit associated with each release.
- Promote tested versions through GitOps changes rather than rebuilding different artifacts per environment.
- Before release, check CI status, scan results, manifest diff, resource limits, and database compatibility.
- Define rollback by reverting the GitOps image/manifests change and verifying Argo CD reconciliation.
- Do not assume database schema changes can be rolled back safely; use backward-compatible migrations.
- Maintain a short runbook for failed deployment, unhealthy pod, image pull failure, database outage, and external API outage.
- Record incident symptoms, diagnosis, remediation, and prevention.
- Distinguish a lab recovery procedure from a production disaster-recovery guarantee.
