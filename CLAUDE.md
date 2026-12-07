# CLAUDE.md — Claude Code Instructions

@AGENTS.md

## Always-on rules (apply to every prompt)

- **Simple, jargon-free explanations**: Whenever you do any task, explain what you did, why, and how it works in simple, everyday words without unnecessary jargon so it is easy to understand. If a technical term is needed, explain it plainly.
- **No Claude/AI author or contributor**: Never add Claude (or any AI assistant) as a commit author, `Co-Authored-By:` trailer, or contributor in commits, PRs, or repository metadata.
- **Automatic GitHub Flow & short humanized commits**: Always follow the GitHub Flow branching strategy automatically—create or switch to a short-lived branch (`feature/`, `fix/`, etc.) before making changes, never commit directly to `main`, and automatically commit whenever a meaningful feature or verified milestone is complete using a short, natural, human-sounding Conventional Commit message (not overly long or robotic). Never push or merge without explicit user approval.
- **Humanized branch names**: Branch names must look like a real developer typed them—short, lowercase, 1–3 words after the prefix, verb-first when natural (e.g. `chore/setup-venv`, `feature/add-chat`, `fix/login-bug`). Avoid long, generic, or robotic names.

## Claude Code behavior

- Treat `AGENTS.md` as the project-wide source of truth.
- At the beginning of every task, inspect the repository and Git status. Do not assume earlier context is still accurate.
- Before a task involving a skill, read the matching `.claude/skills/<skill-name>/SKILL.md` file (for example `gemini-integration`, `agentic-rag`, `backend-development`, or `git-workflow`). For a task spanning multiple areas, read only the smallest relevant set of skills.
- Explain the plan briefly before non-trivial edits. Do not ask for approval for harmless read-only inspection; do ask before destructive actions, cloud provisioning, deployments that change live resources, pushes, merges, or paid services.
- Work incrementally. Do not create the entire target architecture in one unrequested rewrite.
- Prefer teaching through implementation: during the DevOps phase, teach step by step and explain Dockerfile, Kubernetes YAML, GitHub Actions workflow, Terraform, Ansible, Argo CD, and Prometheus syntax, purpose, and troubleshooting commands. Do not generate DevOps configs without teaching.
- Respect the application-first order in `AGENTS.md`: build and verify the application before starting the DevOps phase.
- Google Gemini (`GEMINI_API_KEY`, `GEMINI_MODEL`) is the ONLY LLM provider. Do not introduce alternative LLM providers.
- Do not silently replace an existing tool or provider. Inspect current configuration first.
- When a task is complete, provide: summary, changed files, validation commands and actual outcomes, remaining risks, and the next recommended step.
- If context is missing, inspect files and command output instead of guessing.
- Do not claim access to AWS, GitHub, Docker Hub, Pinecone, Google Gemini, Tavily, or SonarCloud unless the relevant credentials/integration are actually available.
- Never add Claude (or any AI assistant) as a commit author, `Co-Authored-By:` trailer, or contributor in commits, PRs, or repository metadata.
