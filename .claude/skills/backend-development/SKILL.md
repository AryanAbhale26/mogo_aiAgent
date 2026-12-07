---
name: backend-development
description: Build maintainable FastAPI services and LangGraph backend components.
---

# Backend Development

- Inspect existing modules and conventions before editing. Prefer focused changes over broad rewrites.
- Keep API routes thin; place business logic in services and graph logic in `app/rag`.
- Use typed request/response models and explicit validation. Return appropriate HTTP status codes and safe error messages.
- Keep configuration centralized, validated at startup, and sourced from environment variables.
- Never hardcode API keys, passwords, tokens, hostnames, or environment-specific URLs.
- Use dependency injection for clients where it improves testability. Set timeouts and bounded retries for external calls.
- Use structured logs with request/correlation IDs. Never log credentials, authorization headers, raw secrets, or sensitive document contents.
- Add `/health` for liveness and `/ready` (or equivalent) for dependency readiness. Do not make liveness depend on optional third-party services.
- Handle database transactions and connection lifecycle explicitly.
- Make audit writes robust and avoid silently swallowing failures.
- Keep synchronous and asynchronous code consistent; do not block the event loop with long synchronous operations.
- Add tests for success, validation, authorization, dependency failure, and unexpected errors.
- Update API documentation and `.env.example` whenever configuration or endpoints change.
