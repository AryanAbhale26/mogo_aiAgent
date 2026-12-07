---
name: project-planning
description: Plan scoped changes and execute the project roadmap incrementally.
---

# Project Planning

- Clarify the intended outcome and acceptance criteria before a non-trivial change.
- Inspect the repository, current implementation, docs, tests, and Git status before proposing edits.
- Break work into small, verifiable steps. Avoid implementing future phases prematurely.
- Identify dependencies, security implications, operational impact, and AWS cost implications.
- Prefer the simplest architecture that meets the requirement. Do not add microservices, queues, caches, or managed AWS services without a concrete need.
- For infrastructure changes, present the plan and expected resource/cost impact before applying changes.
- Never provision, destroy, or modify cloud resources without explicit user approval.
- Define a test or verification command for each meaningful change.
- Update the roadmap and documentation only when the implementation genuinely changes.
- Finish with a concise summary: what changed, how to verify, tests run, risks, and next logical step.

## Application-first development order
Build and verify the application before starting the DevOps phase:
1. Backend architecture and FastAPI
2. Gemini API integration (Gemini ONLY)
3. LangGraph agentic RAG workflow
4. Pinecone retrieval
5. Evidence grading and bounded query rewriting
6. Tavily fallback when internal knowledge is insufficient
7. Grounded answers and citations
8. PostgreSQL audit logging
9. Authorized document ingestion
10. Frontend
11. Backend/frontend integration
12. Unit, integration, and end-to-end testing
13. Documentation and application completion
