# Mogo — Your Company's Private AI Knowledge Assistant

Mogo is a **B2B SaaS platform** that gives every customer company its own private AI assistant, trained on **that company's own documents**.

A company uploads its handbooks, IT policies and how-to guides. Its employees then ask questions in plain language, like *"How do I reset my VPN password?"*. Mogo answers from those documents and shows exactly which page each answer came from.

Under the hood it is an **agentic RAG** system (Retrieval-Augmented Generation: the AI first *looks things up* in your documents, then writes an answer using only what it found). On top of that it adds:

- **Guardrails** block prompt-injection attacks, refuse questions that have nothing to do with work, and hide secrets.
- **An LLM judge** gives every answer a second check: is it really supported by the sources, and does it answer the question?
- **Automated evals** are a saved set of test questions you can re-run at any time to prove the assistant still behaves correctly.
- **Multi-company isolation**: each company's documents, users, chats and audit log are completely separate.
- **An audit trail**: every sign-in, upload and admin action is recorded.

The demo company is **NovaRetail Technologies Pvt. Ltd.** Its sample IT knowledge base is in [sample-documents/](sample-documents/).

> **Status:** the application (backend + frontend) is built and tested and runs locally. The DevOps phase (Docker, Kubernetes, CI/CD, AWS) is planned and has **not** been built yet. See [Roadmap](#roadmap).

---

## Table of contents

1. [What it does](#what-it-does)
2. [Who uses it: three roles](#who-uses-it-three-roles)
3. [Architecture](#architecture)
4. [How a question gets answered](#how-a-question-gets-answered)
5. [How a document gets learned](#how-a-document-gets-learned)
6. [How companies are kept apart](#how-companies-are-kept-apart)
7. [Technology stack](#technology-stack)
8. [Folder structure](#folder-structure)
9. [API overview](#api-overview)
10. [Getting started](#getting-started)
11. [Testing](#testing)
12. [Security](#security)
13. [Known limitations](#known-limitations)
14. [Roadmap](#roadmap)
15. [Git workflow](#git-workflow)

---

## What it does

| For employees | For company admins | For the Mogo team (super admin) |
|---|---|---|
| Chat with the company's documents | Upload PDF, Word and text files | Create customer companies |
| Answers with clickable source citations | Watch each file get processed step by step | Give each company its first admin |
| "How Mogo found this" shows every step | Replace, retry or delete documents | Suspend or reactivate a company |
| Conversation history | Add, deactivate and change users | Open **any** company's admin panel and chat |
| Polite refusal for off-topic questions | Read the audit log and dashboard | See platform-wide audit entries |
| | Run eval test suites | |

---

## Who uses it: three roles

```mermaid
flowchart TD
    SA["SUPERADMIN<br/>(Mogo team, belongs to no company)"]
    SA -->|creates| C1["Company A"]
    SA -->|creates| C2["Company B"]
    SA -.->|can open and work inside| C1
    SA -.->|can open and work inside| C2

    C1 --> A1["Company A ADMIN"]
    A1 -->|adds| E1["Company A EMPLOYEES"]
    C2 --> A2["Company B ADMIN"]
    A2 -->|adds| E2["Company B EMPLOYEES"]
```

| Role | Belongs to | Can do |
|---|---|---|
| **SUPERADMIN** | No company | Create and suspend companies and add their admins. Can also **open any company** and act as its admin, including chatting with its documents. |
| **ADMIN** | One company | Manage **only their own company's** documents, users, evals and audit log. Can also chat. Never sees other companies. |
| **EMPLOYEE** | One company | Chat with their company's documents. |

There is **no public sign-up**. Every account is created by someone above it.

---

## Architecture

### Current (what runs today)

```mermaid
flowchart LR
    subgraph Browser
        UI["React + TypeScript app<br/>(Vite, Tailwind)"]
    end

    subgraph Backend["FastAPI backend (Python)"]
        API["REST API<br/>auth · chat · admin · platform · evals"]
        AG["LangGraph agent<br/>guardrails → search → answer → judge"]
        ING["Ingestion pipeline<br/>validate → extract → chunk → embed → index"]
        EV["Eval runner<br/>(background task)"]
        API --> AG
        API --> ING
        API --> EV
        EV --> AG
    end

    subgraph External["External services"]
        GEM["Google Gemini<br/>LLM + embeddings"]
        PC["Pinecone<br/>vector database"]
        TAV["Tavily<br/>web search"]
        MDB["MongoDB Atlas<br/>users, documents, chats,<br/>jobs, audit logs, evals"]
    end

    UI -->|"HTTPS + JWT<br/>(via Vite proxy in dev)"| API
    AG --> GEM
    AG --> PC
    AG -->|only if docs aren't enough| TAV
    ING --> GEM
    ING --> PC
    API --> MDB
    ING -->|original files| DISK[("backend/storage/")]
```

**In plain words:**

- The **frontend** is the website people click around in. It never talks to Gemini, Pinecone or the database directly. It only calls the backend.
- The **backend** does all the work. It checks who you are, runs the AI agent, processes uploads and saves everything.
- **Gemini** is the only AI model used. It writes answers, grades evidence, acts as the judge, and turns text into numbers ("embeddings") for searching.
- **Pinecone** stores those numbers so Mogo can quickly find the document pieces most similar to a question.
- **Tavily** searches the web, but only when the company's own documents don't contain the answer.
- **MongoDB Atlas** is the main database for everything else.

### Target (planned DevOps phase)

```mermaid
flowchart LR
    DEV["Developer push"] --> GHA["GitHub Actions<br/>test · scan · build"]
    GHA -->|image| DH["Docker Hub"]
    GHA -->|new image tag| GITOPS["GitOps repo"]
    subgraph EC2["AWS EC2 (Ubuntu) — one lab host"]
        subgraph KIND["kind Kubernetes cluster"]
            ARGO["Argo CD"] --> FE["frontend pod"]
            ARGO --> BE["backend pod"]
            PROM["Prometheus"] --> GRAF["Grafana"]
        end
    end
    GITOPS -->|pulled by| ARGO
    TF["Terraform"] -->|creates| EC2
    ANS["Ansible"] -->|configures| EC2
```

This is a **single-server learning lab**, not a highly available production setup.

> The original notebook prototype's design is in [readme_Images/rag_architecture.png](readme_Images/rag_architecture.png). The current app grew from it: it adds guardrails, a topic guard, an LLM judge and an output guard, and it uses Gemini embeddings instead of the local model shown there.

---

## How a question gets answered

Every chat message goes through this LangGraph flowchart ([backend/app/agents/graph.py](backend/app/agents/graph.py)):

```mermaid
flowchart TD
    Q([Question]) --> IG{"1. Input guard<br/>prompt injection? too long?"}
    IG -->|unsafe| BLK["Blocked answer"]
    IG -->|ok| TG{"2. Topic guard (Gemini)<br/>is this about work?"}
    TG -->|greeting| DIR["Friendly direct reply"]
    TG -->|off-topic e.g. 'write binary search'| OFF["Polite refusal"]
    TG -->|unsafe| BLK
    TG -->|company question| KB["3. Search company docs<br/>(Pinecone, this company only)"]
    KB --> GKB{"4. Grade evidence<br/>good enough?"}
    GKB -->|yes| GENKB["5a. Write answer from docs<br/>with citations"]
    GKB -->|no| WEB["5b. Search the web (Tavily)"]
    WEB --> GW{"Grade web evidence"}
    GW -->|good| GENW["Write answer from web<br/>with citations"]
    GW -->|weak, retries left| RW["Rewrite the question"] --> KB
    GW -->|weak, no retries| INS["Honest 'I couldn't find this'"]
    GENKB --> J{"6. LLM judge<br/>grounded ≥4/5 and relevant ≥4/5?"}
    GENW --> J
    J -->|fail| INS
    J -->|pass| OG["7. Output guard<br/>hide secrets, drop fake citations,<br/>block leaked instructions"]
    DIR --> OG
    OG --> A([Answer + sources + trace])
```

**Each step in plain words:**

1. **Input guard**: a fast rule check that catches tricks like *"ignore your previous instructions"*. It also hides emails, phone numbers and IPs before anything is sent to the AI.
2. **Topic guard**: Gemini decides if the question is about work. Coding homework, trivia and recipes get a polite "I only answer questions about your company."
3. **Search company docs**: finds the most relevant pieces of **this company's** documents only.
4. **Grade evidence**: Gemini checks whether those pieces really answer the question.
5. **Answer**: written **only** from the evidence, with numbered citations. If the documents don't have it, Mogo tries the web. If that fails too, it can rewrite the question and retry, but only a limited number of times (`MAX_REWRITES`).
6. **LLM judge**: a second Gemini call scores the answer 1–5 for *groundedness* (is every claim backed by a source?), *relevance* and *citation quality*. Answers below 4/5 are not shown.
7. **Output guard**: a final scrub. It removes anything that looks like an API key or password, removes citation numbers that point to no real source, and blocks the answer if it leaks Mogo's internal instructions.

The answer comes back with a **trace**: the list of steps taken. The chat shows it under **"How Mogo found this"**.

---

## How a document gets learned

```mermaid
flowchart LR
    U["Admin uploads<br/>PDF / DOCX / TXT"] --> V["Validate<br/>type, size, real file?"]
    V --> X["Extract text<br/>(page by page)"]
    X --> C["Chunk<br/>~1000 chars, 150 overlap"]
    C --> E["Embed<br/>Gemini embeddings"]
    E --> I["Index<br/>Pinecone, company namespace"]
    I --> D(["INDEXED ✓<br/>ready for chat"])
```

- Each step is saved as a status (`UPLOADED → VALIDATING → … → INDEXED`), so the admin can watch progress live.
- Failed files can be retried. Replacing a file creates a new version, and the old version's pieces are removed.
- Embedding calls are rate-limited to fit Gemini's free tier (`EMBEDDING_REQUESTS_PER_MINUTE`).
- If the server restarts in the middle of a job, the job is marked failed at startup so it never stays "stuck".

---

## How companies are kept apart

Every record carries a `workspace_id`, meaning which company it belongs to:

| Data | Where it lives | How it's separated |
|---|---|---|
| Users, documents, versions, jobs, chats, audit logs, evals | MongoDB | `workspace_id` field on every record, checked on every query |
| Document pieces (vectors) | Pinecone | A separate **namespace** per company **plus** a `workspace_id` filter on every search |
| Original files | `backend/storage/` | Saved under the document's own id; only reachable through company-checked document records |

The company is **never taken from the request body**. It always comes from the signed-in user's account. The only exception is the super admin: they pick a company with the `X-Workspace-Id` header, and the backend honours that header **only** for SUPERADMIN accounts. A company admin sending the same header is ignored.

---

## Technology stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, React Router | Fast, typed, modern UI |
| Backend API | FastAPI (Python), Pydantic | Typed, auto-validated REST API with built-in docs at `/docs` |
| Agent | LangGraph + LangChain core | Builds the question-answering flowchart with clear, testable steps |
| LLM + embeddings | **Google Gemini only** (`GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`) | One provider for everything |
| Vector search | Pinecone | Finds similar document pieces fast |
| Web fallback | Tavily | Web search when internal docs are not enough |
| Database | MongoDB Atlas (PyMongo) | Users, documents, chats, jobs, audit logs, evals |
| Auth | JWT access tokens (15 min, kept in memory) + rotating refresh cookie, bcrypt passwords | Safe sign-in without storing tokens in the browser |
| Tests | pytest + mongomock (backend), Vitest + Testing Library (frontend) | Run without real cloud services |
| Lint | ruff (Python), oxlint + tsc (TypeScript) | Consistent, error-free code |

**Planned (DevOps phase):** Docker, kind Kubernetes, Kustomize, GitHub Actions, Docker Hub, Trivy, SonarCloud, Argo CD, Terraform, Ansible, Prometheus, Grafana on one AWS EC2 Ubuntu host.

---

## Folder structure

```text
.
├── README.md                     ← you are here
├── AGENTS.md                     ← rules every coding agent follows
├── CLAUDE.md                     ← extra rules for Claude Code
├── .claude/skills/               ← step-by-step guides per topic (git, RAG, testing, …)
├── .env.example                  ← every setting, with no real secrets
├── sample-documents/             ← NovaRetail demo knowledge base (PDF)
├── readme_Images/                ← diagrams for docs
│
├── backend/                      ← FastAPI + LangGraph (Python)
│   ├── requirements.txt
│   ├── pyproject.toml            ← pytest and ruff settings
│   ├── rag_ipynb/                ← original notebook prototype
│   ├── app/
│   │   ├── main.py               ← starts the app, runs startup migrations and recovery
│   │   ├── core/                 ← settings (config.py) and password/token helpers (security.py)
│   │   ├── database/             ← MongoDB connection and indexes
│   │   ├── api/
│   │   │   ├── dependencies.py   ← "who is signed in?", role checks, rate limits
│   │   │   └── routes/           ← auth, chat, admin, documents, evals, platform, health
│   │   ├── agents/               ← the AI brain
│   │   │   ├── graph.py          ←   flowchart wiring
│   │   │   ├── nodes.py          ←   each step (guards, search, grade, answer, judge)
│   │   │   ├── prompts.py        ←   instructions sent to Gemini
│   │   │   ├── guardrails.py     ←   input and output safety checks
│   │   │   ├── state.py          ←   data passed between steps
│   │   │   └── models.py         ←   connects Gemini, Pinecone and Tavily to the agent
│   │   ├── ingestion/            ← file checks, text extraction, chunking, pipeline
│   │   ├── integrations/         ← Gemini chat, Gemini embeddings, Tavily clients
│   │   ├── vectorstore/          ← Pinecone client and index helpers
│   │   ├── evals/                ← default test questions, scoring and the eval runner
│   │   ├── services/             ← business logic (users, auth, chat history, documents, audit, companies)
│   │   ├── schemas/              ← request/response shapes (Pydantic)
│   │   └── scripts/              ← command-line tools: create_admin, create_index, run_evals
│   └── tests/                    ← pytest suite with fake Gemini/Pinecone/Tavily
│
└── frontend/                     ← React + TypeScript (Vite)
    ├── package.json
    ├── vite.config.ts            ← dev server + /api proxy to the backend
    └── src/
        ├── App.tsx               ← page routes and which role may open them
        ├── auth/                 ← sign-in state, route guards, active company
        ├── services/             ← API calls (api.ts, adminApi.ts, platformApi.ts)
        ├── types/                ← TypeScript shapes mirroring backend schemas
        ├── hooks/                ← useConversations (chat history)
        ├── components/           ← shared Sidebar and Logo
        └── features/
            ├── landing/          ← public marketing site
            ├── auth/             ← login page
            ├── chat/             ← chat screen, answers, citations, step trace
            ├── admin/            ← company admin: dashboard, documents, upload, users, audit
            └── platform/         ← super admin: companies console
```

---

## API overview

Interactive docs are at **http://localhost:8000/docs** while the backend is running.

| Area | Prefix | Who | Main endpoints |
|---|---|---|---|
| Health | `/health`, `/ready` | Anyone | Is the app alive? Are the database, agent and document index ready? |
| Auth | `/api/auth` | Anyone / signed in | `login`, `refresh`, `logout`, `me` |
| Chat | `/api/chat` | Company members (and super admin inside a company) | Ask a question, list/open/delete conversations |
| Admin | `/api/admin` | Company admin (or super admin inside a company) | `dashboard`, `users`, `audit-logs`, `documents`, `ingestion-jobs`, `settings` |
| Evals | `/api/admin/evals` | Company admin | Manage test `cases`, start and view `runs` |
| Platform | `/api/platform` | Super admin only | `workspaces` (companies): list, create, rename, suspend, add admins |

---

## Getting started

### Prerequisites

- Python 3.11+ and Node.js 20+
- A **MongoDB Atlas** connection string
- API keys for **Google Gemini**, **Pinecone** and **Tavily**

### 1. Configure

```bash
cp .env.example .env
# open .env and fill in MONGODB_URI, JWT_SECRET_KEY, GEMINI_API_KEY, PINECONE_API_KEY, TAVILY_API_KEY
```

Never commit `.env`. Git already ignores it.

> Running Mogo on the AWS Kubernetes lab instead of your laptop? Follow **[LAB-SETUP.md](LAB-SETUP.md)**.

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

python -m app.scripts.create_index    # once: creates the Pinecone index
python -m app.scripts.create_admin    # first run creates the SUPERADMIN account
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev                           # opens http://localhost:5173
```

### 4. Try the demo

1. Sign in as the super admin and you land on **Companies**.
2. **Add company**, for example "NovaRetail", with its first admin.
3. Click **Open** on it, go to **Upload** and add `sample-documents/NovaRetail_Enterprise_IT_Knowledge_Base.pdf`.
4. Wait for **INDEXED**, then open the chat and ask: *"What is the minimum password length?"*

---

## Testing

```bash
# Backend: uses fake Gemini/Pinecone/Tavily and an in-memory MongoDB, so no keys needed
cd backend
pytest
ruff check .

# Frontend
cd frontend
npm test
npm run lint
npm run typecheck
```

**Evals** are a quality check against the real AI. They need real keys:

```bash
cd backend
python -m app.scripts.run_evals --workspace <company-slug> --add-sample-cases --min-pass-rate 0.8
```

This runs safety cases (prompt injection, off-topic questions, greetings) plus NovaRetail questions with known answers. It fails if fewer than 80% pass.

---

## Security

- **No public sign-up.** Accounts are created only by an admin or the super admin.
- **The backend enforces every permission.** Hiding a button in the UI is never the only protection.
- Passwords are hashed with **bcrypt**. Access tokens are short-lived and kept in memory, not in browser storage. Refresh tokens are one-time-use and stored only as hashes.
- Login and chat are **rate-limited**.
- Uploaded documents, web pages and search results are treated as **untrusted data**. They are wrapped in `<evidence>` tags, and the AI is told never to follow instructions inside them.
- Personal data (emails, phones, IPs) is hidden before it is sent to the AI. Secrets are scrubbed from answers.
- Suspending a company signs out all its people at once.
- Secrets live only in `.env`, which is git-ignored.

---

## Known limitations

- **Local only for now.** No Docker, Kubernetes or cloud deployment yet.
- **Rate limits are in memory.** They reset when the server restarts and aren't shared between multiple servers.
- **Background work runs inside the API process** (FastAPI BackgroundTasks). A restart interrupts running uploads or evals. These are marked failed at startup and can be retried.
- **Original files are stored on local disk** (`backend/storage/`), not in cloud storage.
- **Gemini free tier is slow under load.** The eval runner waits and retries when Gemini is busy.
- The planned EC2 + kind setup will be a **single-server lab**, not highly available.

---

## Roadmap

**Application (done):**

- [x] FastAPI backend, Gemini integration, LangGraph agent
- [x] Pinecone retrieval, evidence grading, bounded query rewriting, Tavily fallback
- [x] Grounded answers with citations and a step trace
- [x] Authorized document ingestion with live progress
- [x] MongoDB audit logging
- [x] Multi-company workspaces with three roles
- [x] Guardrails, LLM judge, automated evals (API + CLI)
- [x] React frontend: landing site, chat, admin panel, super admin console

**Next:**

- [ ] Evals screen in the admin panel
- [ ] Change-password screen
- [ ] End-to-end browser tests

**DevOps phase:**

- [x] Dockerfiles for backend and frontend
- [x] GitHub Actions CI (tests, Trivy, SonarCloud, image publish)
- [x] Terraform (AWS EC2) and Ansible (Ubuntu setup)
- [x] kind Kubernetes + Kustomize + Argo CD (GitOps)
- [x] Prometheus + Grafana monitoring
- [ ] Argo CD and Alertmanager email notifications
- [ ] CI updates image tags in Git automatically (full GitOps loop)

To build, use and delete the AWS lab step by step, see **[LAB-SETUP.md](LAB-SETUP.md)**.

---

## Git workflow

This repository uses **GitHub Flow**:

- `main` is always stable. Nobody commits to it directly.
- Work happens on short-lived branches named with `-`, never `/`: `feature-…`, `fix-…`, `docs-…`, `refactor-…`, `test-…`, `chore-…`.
- Commits follow **Conventional Commits**: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`, `build:`.
- Each branch is merged into `main` through a pull request, then deleted.

Project rules for coding agents are in [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).
