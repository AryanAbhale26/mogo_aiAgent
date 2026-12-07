# Agent Instructions Bundle

This bundle contains project-wide instructions and task-specific Claude Code skills for the Enterprise IT Support Agentic RAG Copilot.

## Installation

Extract the ZIP into the root of your project so the structure becomes:

```text
project-root/
├── AGENTS.md
├── CLAUDE.md
└── .claude/
    ├── settings.json
    └── skills/
        ├── agentic-rag/SKILL.md
        ├── backend-development/SKILL.md
        ├── frontend-development/SKILL.md
        ├── ...
```

If these files already exist, back them up and merge rather than blindly overwriting your current instructions.

## How to use

- Claude Code reads `CLAUDE.md`, which imports `AGENTS.md`.
- Other coding agents can use `AGENTS.md` as the shared project contract.
- Before specialized work, ask the agent to read the matching skill file.
- Keep the instructions updated when the actual architecture changes.

## Important

These files describe the intended architecture and engineering rules. They do not mean the infrastructure or features are already implemented. Keep project documentation and resume claims aligned with what has actually been built and verified.
