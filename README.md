# Enterprise Agentic RAG Platform (NovaRetail Demo)

A commercial-grade B2B SaaS website and Agentic RAG platform that companies can adopt to launch their own **personalized enterprise RAG system**—complete with **input/output guardrails**, **LLM judges**, **automated evaluations (evals)**, **tenant-isolated knowledge-base ingestion**, and **MongoDB audit logging**.

The platform prioritizes internal knowledge-base evidence, grades retrieval quality, retries with bounded query rewriting, falls back to Tavily web search only when internal evidence is insufficient, and produces grounded answers with source citations (demonstrated with **NovaRetail Technologies Pvt. Ltd.** as the flagship enterprise tenant).

## Project Instructions & Skills

- Shared agent operating contract: [AGENTS.md](AGENTS.md)
- Claude Code entry point: [CLAUDE.md](CLAUDE.md)
- Specialized task skills: `.claude/skills/<skill-name>/SKILL.md`

## Technology Stack

### Application (Phase 1 — Current Priority)
- **Backend**: FastAPI + LangGraph
- **LLM**: Google Gemini ONLY (`GEMINI_API_KEY`, `GEMINI_MODEL`)
- **Vector Store**: Pinecone
- **Web Fallback**: Tavily
- **Database**: MongoDB Atlas (users and roles, chat history, documents and versions, ingestion jobs, audit logs)
- **Frontend**: Web UI integrated with the FastAPI backend

### DevOps & Platform (Phase 2 — After Application Works)
- **Cloud & Host**: AWS EC2 (Ubuntu), Terraform, Ansible (single-EC2 learning lab, not HA)
- **Containers & K8s**: Docker, `kind` Kubernetes cluster, Kustomize
- **CI/CD & GitOps**: GitHub Actions (GitHub-hosted runners), Docker Hub, SonarCloud, Trivy, Argo CD
- **Observability**: Prometheus, Grafana

## Application-First Development Order

1. Backend architecture and FastAPI
2. Gemini API integration (Gemini ONLY)
3. LangGraph agentic RAG workflow
4. Pinecone retrieval
5. Evidence grading and bounded query rewriting
6. Tavily fallback when internal knowledge is insufficient
7. Grounded answers and citations
8. MongoDB audit logging
9. Authorized document ingestion
10. Frontend
11. Backend/frontend integration
12. Unit, integration, and end-to-end testing
13. Documentation and application completion

## Git Workflow

This repository uses **GitHub Flow**:
- `main` is the stable, protected branch (no permanent `develop` branch).
- Short-lived branches use prefixes joined with `-` (no `/`): `feature-`, `fix-`, `hotfix-`, `refactor-`, `test-`, `docs-`, `chore-`.
- Commits follow **Conventional Commits**: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`, `ci:`, `build:`.
