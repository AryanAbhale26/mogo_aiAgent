---
name: git-workflow
description: Safe Git branching, commits, reviews, and collaboration rules.
---

# Git Workflow

## Before every task
Run and inspect:
- `git status --short --branch`
- `git branch --show-current`
- `git log -5 --oneline`

Preserve all user changes. Never assume a dirty working tree is disposable.

## Branches and commits (GitHub Flow)
- Use **GitHub Flow**: `main` is the stable, protected branch. Do not create a permanent `develop` branch.
- Never commit directly to `main`.
- Use short-lived branches with prefixes: `feature-<name>`, `fix-<name>`, `hotfix-<name>`, `refactor-<name>`, `test-<name>`, `docs-<name>`, `chore-<name>`. **Never use `/` in branch names.**
- Keep branch names short, natural, and human-sounding (e.g., `feature-setup-backend`, `feature-gemini-client`, `fix-login-error` — avoid `feature/setup-backend` or robotic names like `chore/backend-venv`).
- Use Conventional Commit prefixes: `feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`, `ci:`, `build:`.
- Automatically switch to or create the right short-lived branch before making changes, and automatically commit whenever a meaningful, verified feature or milestone is completed, then push the branch (`git push -u origin <branch>`) and finish it:
  ```bash
  gh pr create --base main --fill
  gh pr merge --merge --delete-branch
  git switch main && git pull origin main
  git branch -d <branch>
  ```
- Keep commit messages short, natural, and human-sounding (e.g., `feat: add Gemini client wrapper` rather than long robotic paragraphs).
- Never add Claude (or any AI assistant) as a commit author, `Co-Authored-By:` trailer, or contributor in commits or PRs.
- Example:
  ```bash
  git switch main
  git pull origin main
  git switch -c feature-gemini-integration
  ```

## Approval boundaries
Pushing the current short-lived branch, opening its PR, merging it into `main`, and deleting that branch are expected. Do not push directly to `main`, close unrelated PRs, delete other branches, rewrite history, or change remote settings unless the user explicitly asks.
Never run `git reset --hard`, `git clean -fd`, or force-push unless the user explicitly requests that exact destructive action and confirms the consequences.
Do not commit `.env`, credentials, private keys, kubeconfigs, Terraform state, plan files containing secrets, or generated artifacts.

## Review
Before finishing, inspect `git diff` and `git status`. Report files changed, tests run, and anything not verified.
