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

> **Status:** the application (backend + frontend) is built and tested. It also runs on a **Kubernetes lab on AWS**: Docker images built by GitHub Actions, deployed by Argo CD onto a Kubernetes cluster on one EC2 server, monitored with Prometheus and Grafana. The lab is created and deleted on demand; see **[LAB-SETUP.md](LAB-SETUP.md)** for every command.

---

## Try the demo

Sign in with the public demo account wherever Mogo is running (for example `http://localhost:3000` with Docker Compose, or the lab's `http://<SERVER_IP>`):

| Email | Password |
|---|---|
| `demo@example.com` | `MogoDemo@2026` |

The demo account belongs to its own **Demo** company, which starts empty. It can:

- ask **4 questions** in total (the chat shows how many are left),
- upload up to **2 documents** (PDF, DOCX or TXT, 5 MB each) and ask about them (try the NovaRetail sample in [sample-documents/](sample-documents/)),
- see and delete only the documents it uploaded (the chat can still answer from every document in the Demo company).

It can't open Users, Audit logs, Settings or the Dashboard, so it can't create more accounts. When the 4th question is answered, the owner gets an email with a **Reset demo** link that refills the questions and clears every document and chat in the Demo company. The owner can also refill the questions with `python -m app.scripts.demo_user`.

---

## Table of contents

0. [Try the demo](#try-the-demo)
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
11. [Deploying to the AWS lab](#deploying-to-the-aws-lab)
12. [Testing](#testing)
13. [Security](#security)
14. [Known limitations](#known-limitations)
15. [Roadmap](#roadmap)
16. [Git workflow](#git-workflow)

---

## What it does

| For employees | For company admins | For the Mogo team (super admin) |
|---|---|---|
| Chat with the company's documents | Upload PDF, Word and text files, giving each a clear name | Create customer companies |
| Pick which documents to search ("Search in:") | Rename documents | |
| Answers with clickable source citations | Watch each file get processed step by step | Give each company its first admin |
| "How Mogo found this" shows every step | Replace, retry or delete documents | Suspend or reactivate a company |
| Conversation history | Add, deactivate and change users | Open **any** company's admin panel and chat |
| Polite refusal for off-topic questions | Read the audit log and dashboard | See platform-wide audit entries |
| | Run eval test suites | |

![Mogo chat: an answer with numbered sources, the LLM judge's score and "How Mogo found this"](readme_Images/Mogo_chat_pannel.png)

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

### Application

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

### Deployment (AWS lab)

```mermaid
flowchart LR
    DEV["Developer<br/>merges a PR to main"] --> GHA["GitHub Actions<br/>tests · SonarCloud ·<br/>build · Trivy scan"]
    GHA -->|"image tagged with<br/>the commit SHA"| DH["Docker Hub<br/>mogo-backend · mogo-frontend"]
    DEV -->|"new tag in<br/>overlays/lab"| REPO["This GitHub repo<br/>deployment/k8s"]

    subgraph EC2["AWS EC2 Ubuntu server (one lab host)"]
        subgraph K8S["Kubernetes cluster"]
            TR["Traefik ingress<br/>ports 80/443"]
            ARGO["Argo CD"]
            FE["frontend pod<br/>(nginx)"]
            BE["backend pod<br/>(FastAPI)"]
            MON["Prometheus · Grafana ·<br/>Alertmanager"]
            TR -->|"/"| FE
            TR -->|"/api"| BE
            ARGO -->|deploys| FE
            ARGO -->|deploys| BE
            MON -.->|watches| K8S
        end
    end

    REPO -->|"pulled by<br/>(read-only deploy key)"| ARGO
    DH -->|images| K8S
    USER["Website visitors"] -->|HTTP| TR
    ADMIN["You, via SSH tunnel"] -.-> ARGO
    ADMIN -.-> MON
    BE --> EXT["Gemini · Pinecone ·<br/>Tavily · MongoDB Atlas"]
    TF["Terraform"] -->|creates| EC2
    ANS["Ansible"] -->|installs everything on| EC2
```

**In plain words:**

- **Terraform** creates the AWS pieces: a private network (VPC), a firewall and one `m7i-flex.large` Ubuntu server. **Ansible** then installs everything on that server with one command: Docker, a single-node **Kubernetes** cluster, **Traefik**, **Argo CD** and the monitoring stack.
- **GitHub Actions** tests every pull request. On `main` it also builds both Docker images, scans them with **Trivy** (it stops if there's a critical security hole) and pushes them to **Docker Hub**, tagged with the commit ID. It never logs in to the cluster.
- **Argo CD** watches `deployment/k8s/overlays/lab` on `main`. When the files change, for example a new image tag, it updates the cluster to match. Git is the single source of truth.
- **Traefik** is the front door. It sends `/api` to the backend and everything else to the frontend. Only ports 80/443 (the website) and 22 (SSH, your IP only) are open.
- **Argo CD, Grafana and Prometheus are not public.** You open them through an encrypted SSH tunnel from your laptop.

This is a **single-server learning lab**, not a highly available production setup: if the server stops, everything stops.

| Argo CD | Grafana |
|---|---|
| ![Argo CD dashboard on the lab](readme_Images/argo-cd.png) | ![Grafana dashboard on the lab](readme_Images/promethus-grafana.png) |

### CI/CD pipeline

```mermaid
flowchart LR
    PR["Pull request"] --> T["Tests<br/>pytest · Vitest · lint"]
    PR --> SQ["SonarCloud<br/>code quality"]
    T --> M{"Merged<br/>to main?"}
    SQ --> M
    M -->|yes| B["Build images<br/>backend · frontend"]
    B --> TV["Trivy scan<br/>stop on CRITICAL"]
    TV --> DH["Push to Docker Hub<br/>tag = commit SHA"]
    DH --> TAG["New tag in<br/>overlays/lab (PR)"]
    TAG --> ARGO["Argo CD sync"]
    ARGO --> K8S["Kubernetes<br/>rolling update"]
    ARGO -.->|planned| MAIL["Email:<br/>sync succeeded / failed"]
```

| Stage | Tool | What happens |
|---|---|---|
| **Continuous integration** | GitHub Actions ([ci.yml](.github/workflows/ci.yml)) | Every pull request runs the backend tests (pytest), builds the frontend and runs a SonarCloud scan. A failing check blocks the merge. |
| **Build and scan** | Docker + Trivy | On `main`, both images are built and scanned. A **critical** vulnerability stops the pipeline before anything is published. |
| **Publish** | Docker Hub | Images are pushed as `mogo-backend:<commit SHA>` and `mogo-frontend:<commit SHA>`, never `latest`, so every running version maps to one exact commit. |
| **Continuous delivery** | Argo CD (GitOps) | The new tag is written to `deployment/k8s/overlays/lab` through a pull request. Argo CD sees the change in Git and updates the cluster within about 3 minutes. |
| **Rollback** | Git | Revert the tag commit. Argo CD rolls the cluster back to the previous version. |

CI has **no access to the cluster**: it only publishes images. The cluster pulls its desired state from Git, so Git is the single source of truth.

### Kubernetes

Mogo runs on a single-node Kubernetes cluster, set up the same way every time by Ansible. Everything is described in Git and applied by Argo CD.

| Namespace | What runs there |
|---|---|
| `mogo` | The app: **frontend** Deployment (nginx, non-root), **backend** Deployment (FastAPI) with a 2 Gi PersistentVolumeClaim for uploaded files, their Services, and an **Ingress** |
| `traefik` | **Traefik** ingress controller: the only public entry point (ports 80/443). Sends `/api` to the backend and everything else to the frontend |
| `argocd` | **Argo CD**: keeps the `mogo` namespace matching Git (auto-sync, prune, self-heal) |
| `monitoring` | **Prometheus**, **Grafana** and **Alertmanager** (kube-prometheus-stack) |

- **Kustomize**: `deployment/k8s/base` holds the shared manifests; `overlays/lab` pins the exact image tags for the lab.
- **Health probes**: Kubernetes restarts a pod whose liveness check fails, and only sends traffic to pods whose readiness check passes (`/health` and `/ready` on the backend).
- **Resource limits**: every pod has CPU and memory requests and limits, so one component can't starve the others.
- **Secrets**: API keys reach the backend from a Kubernetes Secret built from `.env`. They are never stored in Git.
- **Self-healing**: if someone changes the cluster by hand, Argo CD puts it back to what Git says.
- **Helm**: Traefik, Argo CD and the monitoring stack are installed from pinned Helm chart versions.

### Email notifications

| Email | Sent to | When | Status |
|---|---|---|---|
| **Password reset** | The user | They click *Forgot password?* | ✅ Working |
| **Demo fully used** (with a one-click *Reset demo* link) | The owner | The public demo account's last question is answered | ✅ Working |
| **Deployment succeeded / failed** | The team | Argo CD finishes syncing a new version, or a sync fails | 🛠️ Planned (Argo CD Notifications is installed; the email channel isn't set up yet) |
| **Monitoring alerts** (pod crash-looping, high memory, node down) | The team | Prometheus fires an alert rule | 🛠️ Planned (Alertmanager is installed; the email receiver isn't set up yet) |

All email goes through one SMTP account (Gmail with an app password). Its login lives only in `.env` and Kubernetes Secrets, never in Git.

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

**DevOps and deployment:**

| Layer | Technology | Why |
|---|---|---|
| Containers | Docker (backend: `python:3.11-slim`; frontend: non-root `nginx-unprivileged`) | The same image runs everywhere; nothing runs as root |
| CI | GitHub Actions on GitHub-hosted runners | Tests, quality scan, image build and push on every change |
| Code quality | SonarCloud | Finds bugs and code smells on every pull request |
| Image security | Trivy | Blocks images with critical vulnerabilities |
| Image registry | Docker Hub | Stores images, tagged by commit SHA (never `latest`) |
| Cloud | AWS EC2 (Ubuntu), VPC, Security Group, EBS | One cost-conscious lab server |
| Infrastructure as code | Terraform (state in S3) | Creates and deletes the AWS pieces repeatably |
| Server setup | Ansible (run from a Docker container on Windows) | Installs everything on the server with one command |
| Kubernetes | Single-node Kubernetes + Kustomize | A real Kubernetes cluster on a single server |
| Ingress | Traefik (Helm) | Routes `/api` to the backend and `/` to the frontend |
| GitOps | Argo CD (Helm) | Deploys whatever is on `main`, and puts back manual changes |
| Monitoring | kube-prometheus-stack: Prometheus, Grafana, Alertmanager (Helm) | Metrics and dashboards for the server, the cluster and each pod |

---

## Folder structure

```text
.
├── README.md                     ← you are here
├── AGENTS.md                     ← rules every coding agent follows
├── CLAUDE.md                     ← extra rules for Claude Code
├── .claude/skills/               ← step-by-step guides per topic (git, RAG, testing, …)
├── LAB-SETUP.md                  ← every command to build, use and delete the AWS lab
├── .env.example                  ← every setting, with no real secrets
├── docker-compose.yml            ← builds and runs both images locally (website on :3000)
├── sample-documents/             ← NovaRetail demo knowledge base (PDF)
├── readme_Images/                ← diagrams and screenshots for docs
├── .github/workflows/ci.yml      ← tests, SonarCloud, build, Trivy scan, push to Docker Hub
│
├── infrastructure/
│   ├── terraform/                ← AWS: network, firewall, EC2 server (modules + environments/lab)
│   └── ansible/                  ← server setup: OS hardening, Docker, Kubernetes tools, the cluster,
│                                    Traefik, Argo CD, monitoring + start/stop-lab.ps1 helpers
│
├── deployment/
│   ├── helm-values/              ← settings for Traefik, Argo CD and the monitoring stack
│   ├── k8s/
│   │   ├── base/                 ← Deployments, Services, Ingress, storage for backend + frontend
│   │   └── overlays/lab/         ← the lab version: pins the exact image tags
│   └── argocd/mogo-app.yml       ← tells Argo CD what to deploy and where
│
├── backend/                      ← FastAPI + LangGraph (Python)
│   ├── Dockerfile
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
│   │   ├── integrations/         ← Gemini chat, Gemini embeddings, Tavily, email (SMTP) clients
│   │   ├── vectorstore/          ← Pinecone client and index helpers
│   │   ├── evals/                ← default test questions, scoring and the eval runner
│   │   ├── services/             ← business logic (users, auth, chat history, documents, audit, companies)
│   │   ├── schemas/              ← request/response shapes (Pydantic)
│   │   └── scripts/              ← command-line tools: create_admin, reset_password, demo_user, create_index, run_evals
│   └── tests/                    ← pytest suite with fake Gemini/Pinecone/Tavily
│
└── frontend/                     ← React + TypeScript (Vite)
    ├── Dockerfile                ← builds the site, serves it with nginx on port 8080
    ├── nginx.conf
    ├── nginx.compose.conf        ← adds the /api → backend rule, used only by docker-compose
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
            ├── auth/             ← login, forgot-password and reset-password pages
            ├── demo/             ← "Reset demo" page opened from the owner's email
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
| Auth | `/api/auth` | Anyone / signed in | `login`, `refresh`, `logout`, `me`, `forgot-password`, `reset-password` |
| Demo | `/api/demo` | Anyone with the emailed link | `reset` (POST resets; GET shows what would be wiped) |
| Chat | `/api/chat` | Company members (and super admin inside a company) | Ask a question (optionally only in chosen `document_ids`), list/open/delete conversations, `documents` to pick from |
| Admin | `/api/admin` | Company admin (or super admin inside a company) | `dashboard`, `users`, `audit-logs`, `documents` (upload with names, rename), `ingestion-jobs`, `settings` |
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

### Or: run both containers with Docker Compose

Instead of steps 2–3, this builds and runs the same images the lab uses:

```bash
docker compose up --build -d          # website: http://localhost:3000   API: http://localhost:8000
docker compose down                   # stop
```

The website forwards `/api`, `/health` and `/ready` to the backend container using [frontend/nginx.compose.conf](frontend/nginx.compose.conf), which Compose mounts over the image's own nginx config. On Kubernetes, Traefik does that job instead.

### 4. Try the demo

1. Sign in as the super admin and you land on **Companies**.
2. **Add company**, for example "NovaRetail", with its first admin.
3. Click **Open** on it, go to **Upload** and add `sample-documents/NovaRetail_Enterprise_IT_Knowledge_Base.pdf`.
4. Wait for **INDEXED**, then open the chat and ask: *"What is the minimum password length?"*

**Forgot a password?** Click **Forgot password?** on the sign-in page. Mogo emails a one-time link (valid 30 minutes) to set a new one. This needs the `SMTP_*` settings in `.env`; with Gmail, use an [app password](https://myaccount.google.com/apppasswords), never your real password. The link points at `FRONTEND_URL`, so set that to the address people open (for example `http://localhost:3000` with Docker Compose).

Without email, an operator can reset any password from `backend/`:

```bash
python -m app.scripts.reset_password --list   # shows the SUPERADMIN and ADMIN emails
python -m app.scripts.reset_password          # asks for the email and a new password (10-72 characters)
```

The user is signed out everywhere, and the reset is recorded in the audit log.

---

## Deploying to the AWS lab

The full step-by-step guide, with every command, is **[LAB-SETUP.md](LAB-SETUP.md)**. In short:

```powershell
# 1. Create the server, network and firewall
terraform -chdir=infrastructure/terraform/environments/lab apply

# 2. Start it and write its IP into the Ansible inventory
.\infrastructure\ansible\start-lab.ps1

# 3. Install Docker, the Kubernetes cluster, Traefik, Argo CD, Prometheus and Grafana
.\infrastructure\ansible\ansible.ps1 ansible-playbook playbooks/site.yml

# 4. Add the backend secrets and the Argo CD deploy key (see LAB-SETUP.md, steps 4-5)

# 5. Hand Mogo to Argo CD; from now on it deploys every change on main
Get-Content deployment\argocd\mogo-app.yml | ssh -i $HOME\.ssh\Practice.pem ubuntu@<SERVER_IP> "kubectl apply -f -"
```

| What | Where |
|---|---|
| Mogo website (public) | `http://<SERVER_IP>/` |
| Argo CD (private, SSH tunnel) | `http://localhost:8080` |
| Grafana (private, SSH tunnel) | `http://localhost:3000` |

**Shipping a new version:** merge to `main` → CI pushes images tagged with the commit SHA → put that SHA in `deployment/k8s/overlays/lab/kustomization.yml` through a pull request → Argo CD deploys it within about 3 minutes.

**When you're done:** `.\infrastructure\ansible\stop-lab.ps1` pauses the server (you only pay for the disk). `terraform -chdir=infrastructure/terraform/environments/lab destroy` deletes everything.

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
- Login, chat and password-reset requests are **rate-limited**.
- **The public demo account** keeps each visitor's chats private (conversations belong to one sign-in, not to the shared account), can't reach Users, Audit logs, Settings, the Dashboard or Evals (the backend refuses them, not just the screens), can only change its own uploads, and has a question and upload limit. Its reset link works once, for 7 days. One click resets the demo: the reset is sent by the page's own script, which email link scanners don't run, so a scanner opening the link can't trigger it. The owner gets a confirmation email afterwards.
- **Password reset links** work once, expire after 30 minutes, and are stored only as hashes. The "send me a link" answer is the same whether or not the email has an account, so nobody can use it to find out who has one. Setting a new password signs the user out everywhere.
- Uploaded documents, web pages and search results are treated as **untrusted data**. They are wrapped in `<evidence>` tags, and the AI is told never to follow instructions inside them.
- Personal data (emails, phones, IPs) is hidden before it is sent to the AI. Secrets are scrubbed from answers.
- Suspending a company signs out all its people at once.
- Secrets live only in `.env`, which is git-ignored. On the lab they are copied into Kubernetes Secrets, never into Git.

**On the AWS lab:**

- The firewall opens only **80/443** (the website) to everyone and **22** (SSH) to your own IP. SSH accepts keys only, never passwords; root login is off and fail2ban blocks repeated failures.
- The Kubernetes API, Argo CD, Grafana and Prometheus are **not** exposed. They are reached only through an SSH tunnel.
- Both containers run as **non-root** users with no extra Linux permissions, and every pod has CPU and memory limits.
- CI pushes images but has **no access to the cluster**. Argo CD pulls from Git with a **read-only** deploy key.
- Images are tagged by commit SHA, never `latest`, and Trivy blocks critical vulnerabilities before they are pushed.
- The Argo CD and Grafana admin passwords are random and kept only in Kubernetes Secrets.

---

## Known limitations

- **Rate limits are in memory.** They reset when the server restarts and aren't shared between multiple servers.
- **Background work runs inside the API process** (FastAPI BackgroundTasks). A restart interrupts running uploads or evals. These are marked failed at startup and can be retried.
- **Original files are stored on local disk** (`backend/storage/`, a 2 Gi volume on the lab), not in cloud storage.
- **Gemini free tier is slow under load.** The eval runner waits and retries when Gemini is busy.
- **The lab is a single server.** One EC2 machine running a single-node Kubernetes cluster is not highly available: if the server stops, the site, Argo CD and monitoring all stop.
- **The lab has no HTTPS yet.** The site is served over plain HTTP on the server's IP. Keep `APP_ENV` non-production there, or login cookies (HTTPS-only in production) won't work.
- **The server's IP changes on every start**, so the site address changes too (no domain or Elastic IP yet).
- **Image tags are updated by hand.** CI pushes new images, but the tag in `overlays/lab` is changed through a pull request, not automatically.
- **Deployment and monitoring emails aren't set up yet.** Argo CD Notifications and Alertmanager are installed, but their email channels aren't configured (see [Email notifications](#email-notifications)).
- **The demo is shared.** Everyone using the public demo login shares the same 4 questions until the owner resets it, and the documents visitors upload. Conversations are private: each demo sign-in only sees its own chats.
- **Reset emails come from one Gmail account** over SMTP. Gmail allows about 500 emails a day and may put the first ones in spam. A real email service (SES, SendGrid) would be the production choice.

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

**DevOps phase (done):**

- [x] Dockerfiles for backend and frontend (non-root)
- [x] GitHub Actions CI (tests, SonarCloud, Trivy, image publish to Docker Hub)
- [x] Terraform (AWS VPC, firewall, EC2) with remote state in S3
- [x] Ansible (Ubuntu hardening, Docker, Kubernetes, Helm installs)
- [x] Kubernetes + Kustomize manifests + Traefik ingress
- [x] Argo CD (GitOps) with a read-only deploy key
- [x] Prometheus + Grafana + Alertmanager monitoring
- [x] Step-by-step lab guide ([LAB-SETUP.md](LAB-SETUP.md))

**Later:**

- [ ] CI updates image tags in Git automatically (full GitOps loop)
- [ ] Email notifications from Argo CD (deployment succeeded / failed) and Alertmanager (monitoring alerts)
- [ ] HTTPS with a domain name (cert-manager)
- [ ] Prometheus metrics from the Mogo backend itself
- [x] Password reset command
- [x] "Forgot password" email and reset page
- [x] Public demo account: 4 questions, 2 uploads, owner emailed with a one-click reset
- [x] Delete documents straight from the documents list

---

## Git workflow

This repository uses **GitHub Flow**:

- `main` is always stable. Nobody commits to it directly.
- Work happens on short-lived branches named with `-`, never `/`: `feature-…`, `fix-…`, `docs-…`, `refactor-…`, `test-…`, `chore-…`.
- Commits follow **Conventional Commits**: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`, `ci:`, `build:`.
- Each branch is merged into `main` through a pull request, then deleted.

Project rules for coding agents are in [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).
