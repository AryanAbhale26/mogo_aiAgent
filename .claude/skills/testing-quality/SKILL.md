---
name: testing-quality
description: Build a meaningful automated test suite and verify changes before completion.
---

# Testing and Quality

- Inspect existing test tooling and conventions before adding dependencies.
- Add tests alongside behavior changes. Prefer deterministic tests and mock external APIs.
- Cover happy paths, invalid input, authorization, dependency failures, edge cases, and regressions.
- For RAG, test relevant/irrelevant/missing/contradictory evidence, retry bounds, web fallback, prompt injection, tenant isolation, guardrails (PII/policy blocks), LLM judge scoring, eval benchmarks, and source attribution.
- For APIs, test response schemas, status codes, validation, and error handling.
- For Docker, verify builds and runtime health.
- For Kubernetes, validate manifests (`kubectl`/Kustomize) and verify rollout and readiness.
- For Terraform, run `fmt`, `validate`, and plan review before apply.
- For GitHub Actions, validate YAML and review permissions, secrets, triggers, and pinned actions.
- Run the narrowest relevant tests first, then broader tests when practical.
- Never claim tests passed if they were not run. State environmental blockers clearly.
