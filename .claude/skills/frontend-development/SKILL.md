---
name: frontend-development
description: Develop the copilot web interface and its integration with the FastAPI API.
---

# Frontend Development

- Inspect the current UI, framework, design system, and API contract before editing.
- Design for a sellable B2B SaaS product: support a clear landing/marketing experience, company-personalized RAG workspace, admin document ingestion panel, guardrail status indicators, and LLM judge/eval visibility.
- Keep the interface accessible, responsive, keyboard navigable, and usable on mobile and desktop.
- Separate presentation from API communication. Centralize the API base URL and request handling.
- Show loading, empty, success, validation, and failure states. Do not silently discard errors.
- Render assistant answers and source references safely. Escape or sanitize untrusted content; never inject raw HTML from retrieved documents.
- Do not put API keys or privileged admin credentials in browser code.
- For ingestion/admin features, enforce authorization on the backend; hiding a button is not authorization.
- Avoid unnecessary dependencies and large UI rewrites.
- Test chat submission, retry/error behavior, source display, file upload validation, and responsive layouts.
- Update frontend setup/build instructions when scripts or dependencies change.
