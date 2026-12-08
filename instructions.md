# NovaRetail — Enterprise IT Support Agentic RAG Copilot

An enterprise-grade AI-powered IT Support Copilot that helps employees find answers from internal company documentation, IT policies, troubleshooting guides and knowledge bases.

The system uses Agentic RAG (Retrieval-Augmented Generation), Google Gemini, LangGraph, Pinecone and Tavily to provide grounded, context-aware answers with source citations.

The application includes two distinct experiences:

- **Employee Portal:** Employees interact with the AI assistant and access authorized knowledge.
- **Admin Panel:** Administrators manage documents, monitor ingestion, manage users and maintain the knowledge base.

**Development priority: Build the complete application first. Implement DevOps and infrastructure automation only after the application is functional.**

---

# 1. Project Objectives

Build a functional enterprise application that can:

1. Authenticate employees and administrators.
2. Provide role-based access control.
3. Allow employees to ask IT-related questions.
4. Upload and manage internal company documents.
5. Extract and process document contents.
6. Generate embeddings using Google Gemini.
7. Store document embeddings in Pinecone.
8. Retrieve relevant private knowledge.
9. Evaluate retrieval quality.
10. Use Tavily when internal knowledge is insufficient.
11. Generate grounded responses with citations.
12. Maintain conversation history.
13. Maintain administrative audit logs.
14. Protect confidential documents through authorization.
15. Provide an understandable trace of the agent's decisions.

The application must be genuinely functional. Do not substitute hardcoded data, placeholder APIs or simulated AI responses for actual implementations.

# 2. Technology Stack

## Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- Responsive UI
- Reusable component architecture

If an existing frontend framework or implementation is already present, inspect it before changing the stack.

## Backend

- Python
- FastAPI
- LangGraph
- Pydantic
- PyMongo or Beanie
- Pytest

Choose either PyMongo or Beanie as the primary MongoDB access approach after inspecting the repository. Do not unnecessarily mix database access patterns.

## AI and Agentic RAG

- Google Gemini API ONLY.
- LangGraph for agent orchestration.
- Gemini for LLM response generation.
- Gemini embedding models for document and query embeddings.
- Tavily for external web search fallback.

There must be no Groq integration, Groq SDK, Groq API key, or alternative LLM-provider fallback.

Keep model names configurable.

## Database and Storage

- MongoDB: Primary application database.
- Pinecone: Vector database.
- Local persistent storage during initial development.
- AWS S3 or another appropriate object storage service for future cloud deployment.

## Testing and Quality

- Pytest
- Frontend testing framework appropriate to the existing stack.
- Ruff or an equivalent Python linting tool.
- TypeScript checks.
- Automated tests for security and application workflows.

# 3. High-Level Architecture

```text
                   EMPLOYEE PORTAL
                          |
                          |
                    ADMIN PANEL
                          |
                          v
                  REACT FRONTEND
                          |
                       REST API
                          |
                          v
                   FASTAPI BACKEND
                          |
          +---------------+----------------+
          |               |                |
          v               v                v
   Authentication    Document          Chat API
   Authorization     Management           |
          |               |                |
          v               v                v
       MongoDB       Ingestion         LangGraph
                          Pipeline        Workflow
                             |                |
                  +----------+--------+-------+
                  |          |        |       |
                  v          v        v       v
               Storage    Gemini   Pinecone Tavily
                          Embeddings Vector  Web Search
```

Use a modular monolithic backend initially.

Do not create separate microservices without a clear architectural reason.

# 4. Application Modules

The application must contain two main user experiences.

## 4.1 Employee Portal

Employees should have access to:

- Login and logout.
- AI chat interface.
- New conversation.
- Previous conversations.
- Conversation history.
- IT-related question answering.
- Source citations.
- Source document information.
- Relevant page numbers.
- Authorized document viewing.
- Loading and error states.
- Insufficient-evidence messages.

Employees must not see administrator-only controls.

## 4.2 Admin Panel

Administrators should have access to:

```text
Admin Panel
    |
    |-- Dashboard
    |-- Document Management
    |-- Upload Documents
    |-- Ingestion Monitor
    |-- User Management
    |-- Audit Logs
    |-- Settings
```

### Admin Dashboard

Display actual backend metrics:

- Total documents.
- Indexed documents.
- Documents processing.
- Failed documents.
- Total employees.
- Recent document uploads.
- Recent administrative activities.
- Ingestion success and failure statistics.

Do not hardcode dashboard metrics.

### Document Management

Administrators should be able to:

- Upload PDF documents.
- Upload DOCX documents.
- Upload TXT documents.
- Upload multiple documents.
- Search documents.
- Filter documents by status.
- View document details.
- View document versions.
- View uploader information.
- View upload timestamps.
- Retry failed ingestion.
- Replace existing documents.
- Delete documents.

### Ingestion Monitor

Display the processing stages:

```text
UPLOADED
   |
   v
VALIDATING
   |
   v
PROCESSING
   |
   v
EXTRACTING TEXT
   |
   v
CHUNKING
   |
   v
GENERATING EMBEDDINGS
   |
   v
INDEXING IN PINECONE
   |
   v
INDEXED
```

Also support:

- FAILED
- RETRYING
- DELETING

Display actual backend processing status and meaningful error information.

Never display an indexed status before successful completion of indexing.

### User Management

Administrators should be able to:

- View registered users.
- Search users.
- View account information.
- Create or invite users.
- Change roles with appropriate permissions.
- Deactivate accounts.
- Review user activity where authorized.

Roles:

```text
ADMIN
EMPLOYEE
```

Do not allow users to grant themselves administrator privileges.

### Audit Logs

Track:

- Login attempts.
- Authentication events.
- Document uploads.
- Document deletions.
- Document replacements.
- Ingestion retries.
- User creation.
- Role modifications.
- Administrative actions.

Store actor, action, resource, timestamp and relevant metadata.

# 5. Authentication and Authorization

Implement secure authentication.

Requirements:

- Secure login.
- Password hashing if using password-based authentication.
- Access-token handling.
- Refresh-token handling if appropriate.
- Logout and session invalidation.
- Role-based authorization.
- Protected frontend routes.
- Protected backend APIs.
- User ownership checks.
- Account deactivation handling.

Frontend route protection is not sufficient. All authorization must be enforced by FastAPI.

Roles:

```text
ADMIN
EMPLOYEE
```

Example permissions:

| Feature               | Admin | Employee |
| --------------------- | ----- | -------- |
| Login                 | Yes   | Yes      |
| Ask questions         | Yes   | Yes      |
| View conversations    | Yes   | Yes      |
| Upload documents      | Yes   | No       |
| Delete documents      | Yes   | No       |
| Replace documents     | Yes   | No       |
| Manage users          | Yes   | No       |
| View audit logs       | Yes   | No       |
| Manage knowledge base | Yes   | No       |

Enforce document-level access control during retrieval.

# 6. MongoDB — Primary Application Database

MongoDB must be the primary database for application data.

Do not use PostgreSQL or introduce a second relational database.

Database name:

```text
novaretail
```

Use MongoDB collections rather than relational tables.

## 6.1 Collections

### users

Fields:

- `_id`
- `name`
- `email`
- `password_hash` or external identity reference
- `role`
- `is_active`
- `created_at`
- `updated_at`

Create a unique index on normalized email.

### documents

Fields:

- `_id`
- `filename`
- `original_filename`
- `storage_path`
- `mime_type`
- `file_size`
- `checksum`
- `uploaded_by`
- `current_version`
- `status`
- `created_at`
- `updated_at`

### document_versions

Fields:

- `_id`
- `document_id`
- `version_number`
- `storage_path`
- `checksum`
- `created_at`
- `created_by`

### document_chunks

Fields:

- `_id`
- `document_id`
- `version_id`
- `chunk_index`
- `page_number`
- `pinecone_vector_id`
- `metadata`

Do not store full embedding arrays in this collection.

### ingestion_jobs

Fields:

- `_id`
- `document_id`
- `status`
- `retry_count`
- `error_message`
- `started_at`
- `completed_at`

### chat_sessions

Fields:

- `_id`
- `user_id`
- `title`
- `created_at`
- `updated_at`

### chat_messages

Fields:

- `_id`
- `session_id`
- `user_id`
- `role`
- `content`
- `citations`
- `created_at`

### audit_logs

Fields:

- `_id`
- `actor_id`
- `action`
- `resource_type`
- `resource_id`
- `timestamp`
- `metadata`

## 6.2 MongoDB Requirements

- Create indexes for commonly queried fields.
- Implement pagination.
- Validate request and response schemas.
- Enforce user ownership.
- Normalize email addresses.
- Avoid storing unlimited conversation messages inside one MongoDB document.
- Handle database connection failures.
- Implement controlled schema evolution and index initialization.
- Use appropriate retention policies only when required.
- Never expose MongoDB credentials to the frontend.

MongoDB is the source of truth for document ownership, document status, application metadata and permissions.

# 7. Pinecone — Vector Database

Pinecone must store document embeddings and enable semantic retrieval.

Initially use one Pinecone index.

Choose a suitable index dimension and similarity metric based on the selected Gemini embedding model's documented output.

Do not assume embedding dimensions without verifying the model configuration.

Each vector should have metadata similar to:

```json
{
  "document_id": "doc-123",
  "document_version": 1,
  "chunk_id": "chunk-001",
  "filename": "it-policy.pdf",
  "page_number": 12,
  "access_scope": "company"
}
```

Implement:

- Vector upsert.
- Similarity search.
- Metadata filtering.
- Document-level deletion.
- Version-level cleanup.
- Stable vector identifiers.
- Retrieval result mapping.
- Index configuration validation.

Pinecone must not be treated as the authoritative source of permissions.

Before returning retrieved chunks, the backend must validate document access against MongoDB or trusted authorization metadata.

# 8. Document Storage

Original documents must be stored separately from MongoDB and Pinecone.

During initial development:

- Use local persistent storage.
- Organize files using stable document identifiers.
- Prevent path traversal.
- Validate file types and size.
- Generate safe storage filenames.
- Preserve original filenames as metadata.
- Use checksums to detect duplicate uploads.

Future deployment:

- Move original files to AWS S3 or another suitable object-storage service.
- Store object references in MongoDB.
- Do not store large document binaries directly in MongoDB by default.

# 9. Document Ingestion Pipeline

This is a core application feature.

Create a dedicated ingestion module.

Expected workflow:

```text
Admin uploads document
          |
          v
FastAPI receives file
          |
          v
Validate type, size and permissions
          |
          v
Calculate SHA-256 checksum
          |
          v
Store original document
          |
          v
Create MongoDB document record
          |
          v
Extract text and page information
          |
          v
Split extracted content into chunks
          |
          v
Generate Gemini embeddings
          |
          v
Upsert vectors into Pinecone
          |
          v
Store chunk and vector references
          |
          v
Update MongoDB document status
          |
          v
INDEXED
```

Requirements:

1. Support PDF, DOCX and TXT.
2. Extract text reliably.
3. Preserve page references for PDF citations.
4. Implement configurable chunk size and overlap.
5. Generate embeddings through Gemini.
6. Store vectors in Pinecone.
7. Maintain chunk-to-document relationships.
8. Track processing status.
9. Handle ingestion failures.
10. Support retries.
11. Prevent duplicate indexing.
12. Support document replacement.
13. Support document deletion.
14. Remove obsolete Pinecone vectors during replacement or deletion.
15. Maintain version history.

Use background processing for longer ingestion tasks.

Begin with a reliable lightweight background-job approach. Introduce a dedicated message broker or worker infrastructure only when justified.

Use explicit job states and idempotent operations to recover from partial failures.

# 10. Gemini Integration

Use Google Gemini API exclusively.

Create a dedicated service layer.

Responsibilities:

- Model initialization.
- Response generation.
- Embedding generation.
- Structured output where appropriate.
- Error handling.
- Retry handling.
- Token usage tracking where supported.

Use environment variables:

```env
GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_EMBEDDING_MODEL=
```

Do not hardcode model identifiers throughout the application.

Verify the selected Gemini model supports the intended embedding or generation operation before using it.

Do not expose Gemini credentials to the browser.

# 11. Agentic RAG with LangGraph

Implement the agentic workflow using LangGraph.

Expected workflow:

```text
User Question
      |
      v
Question Analysis
      |
      v
Query Rewriting
      |
      v
Private Knowledge Retrieval
      |
      v
Evidence Grading
      |
      +---- Evidence Sufficient ----+
      |                             |
      v                             v
Tavily Web Search              Generate Answer
      |                             |
      v                             |
Web Evidence Grading                |
      |                             |
      +-------------+---------------+
                    |
                    v
             Grounded Answer
                    |
                    v
            Citation Generation
                    |
                    v
             User Response
```

Requirements:

- Search private knowledge first.
- Analyze the user question.
- Rewrite ambiguous queries when appropriate.
- Retrieve relevant chunks.
- Grade retrieval quality.
- Use Tavily only when private evidence is insufficient and web search is appropriate.
- Grade web evidence separately.
- Generate answers grounded in retrieved evidence.
- Include citations.
- Never invent citations.
- Clearly communicate insufficient evidence.
- Limit retries and query rewriting.
- Record agent decision traces.

Treat document content and web results as untrusted evidence, not instructions.

Protect against prompt injection and malicious content in retrieved documents.

# 12. Tavily Integration

Use Tavily as an optional web-search fallback.

The system must:

1. Search private company knowledge first.
2. Evaluate retrieved evidence.
3. Decide whether external search is necessary.
4. Call Tavily only when appropriate.
5. Evaluate external search results.
6. Clearly distinguish internal and external citations.

Do not automatically search the public internet for every question.

# 13. Frontend Architecture

Suggested frontend structure:

```text
frontend/
├── src/
│   ├── components/
│   ├── layouts/
│   ├── pages/
│   │   ├── auth/
│   │   ├── employee/
│   │   └── admin/
│   ├── features/
│   │   ├── chat/
│   │   ├── documents/
│   │   ├── ingestion/
│   │   ├── users/
│   │   └── audit/
│   ├── services/
│   ├── hooks/
│   ├── types/
│   ├── utils/
│   └── App.tsx
├── public/
├── package.json
```

Adapt the structure to the existing codebase.

Design requirements:

- Professional enterprise SaaS interface.
- Responsive layouts.
- Clear navigation.
- Reusable components.
- Consistent typography and spacing.
- Accessible controls.
- Meaningful loading states.
- Meaningful empty states.
- Error handling.
- Confirmation dialogs for destructive actions.

# 14. Backend Architecture

Suggested backend structure:

```text
backend/
├── app/
│   ├── api/
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── chat.py
│   │   │   ├── documents.py
│   │   │   ├── users.py
│   │   │   └── admin.py
│   │   └── dependencies.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── logging.py
│   │
│   ├── database/
│   │   ├── mongodb.py
│   │   ├── indexes.py
│   │   └── repositories/
│   │
│   ├── models/
│   ├── schemas/
│   │
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── document_service.py
│   │   ├── user_service.py
│   │   └── audit_service.py
│   │
│   ├── ingestion/
│   │   ├── parser.py
│   │   ├── chunker.py
│   │   ├── embeddings.py
│   │   └── pipeline.py
│   │
│   ├── vectorstore/
│   │   └── pinecone_client.py
│   │
│   ├── agents/
│   │   ├── graph.py
│   │   ├── nodes.py
│   │   ├── state.py
│   │   └── prompts.py
│   │
│   ├── integrations/
│   │   ├── gemini.py
│   │   └── tavily.py
│   │
│   └── main.py
│
├── tests/
├── requirements.txt
└── Dockerfile
```

# 15. API Design

Use REST APIs with appropriate request validation and response schemas.

Suggested endpoints:

### Authentication

```text
POST /api/auth/register
POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
GET  /api/auth/me
```

Registration must not permit public administrator creation. Admin provisioning must be controlled.

### Employee Chat

```text
POST   /api/chat
GET    /api/chat/sessions
POST   /api/chat/sessions
GET    /api/chat/sessions/{session_id}
DELETE /api/chat/sessions/{session_id}
```

### Document Management

```text
POST   /api/admin/documents/upload
GET    /api/admin/documents
GET    /api/admin/documents/{document_id}
DELETE /api/admin/documents/{document_id}
POST   /api/admin/documents/{document_id}/retry
POST   /api/admin/documents/{document_id}/replace
GET    /api/admin/documents/{document_id}/status
```

### User Management

```text
GET    /api/admin/users
POST   /api/admin/users
PATCH  /api/admin/users/{user_id}
DELETE /api/admin/users/{user_id}
```

### Audit Logs

```text
GET /api/admin/audit-logs
```

These are proposed endpoints. Adapt them to existing routes and follow consistent API conventions.

# 16. Environment Configuration

Provide a `.env.example` file.

Example:

```env
APP_ENV=development
APP_NAME=NovaRetail

FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

MONGODB_URI=
MONGODB_DATABASE=novaretail

GEMINI_API_KEY=
GEMINI_MODEL=
GEMINI_EMBEDDING_MODEL=

PINECONE_API_KEY=
PINECONE_INDEX_NAME=

TAVILY_API_KEY=

JWT_SECRET_KEY=
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=
JWT_REFRESH_TOKEN_EXPIRE_MINUTES=

DOCUMENT_STORAGE_PATH=./storage/documents

MAX_UPLOAD_SIZE_MB=
```

Do not commit actual `.env` files or credentials.

# 17. Security Requirements

Security is mandatory.

Implement:

- Secure password hashing.
- Authentication and authorization.
- Backend role checks.
- Document-level access checks.
- Input validation.
- Upload size restrictions.
- File-type validation.
- Safe filename handling.
- Path traversal prevention.
- Secure CORS.
- Rate limiting where appropriate.
- Secret management.
- Audit logging.
- Safe error handling.
- Prompt-injection defenses.
- Retrieval access filtering.

Never trust frontend-provided roles, document IDs or access scopes without backend validation.

# 18. Testing Strategy

Use Pytest for backend testing.

Test:

- User registration and login.
- Authentication.
- Role-based access.
- Admin-only routes.
- Document upload.
- Invalid file handling.
- Duplicate detection.
- PDF/DOCX/TXT parsing.
- Chunking.
- Gemini service using mocks.
- Pinecone service using mocks.
- Ingestion success.
- Ingestion failure.
- Retry handling.
- Document deletion.
- Document replacement.
- Retrieval permissions.
- LangGraph workflow.
- Citation generation.
- Prompt-injection handling.

Frontend tests should cover:

- Login.
- Protected routes.
- Employee chat.
- Admin dashboard.
- Document upload.
- Document status.
- User management.

Tests must not require paid external API calls unless explicitly running integration tests.

# 19. Git Branching Strategy

Follow GitHub Flow.

Permanent branch:

```text
main
```

Short-lived branches:

```text
feature/*
fix/*
hotfix/*
refactor/*
test/*
docs/*
chore/*
```

Examples:

```text
feature/admin-dashboard
feature/document-upload
feature/document-ingestion
feature/pinecone-retrieval
feature/employee-chat
feature/langgraph-workflow
fix/ingestion-retry
test/document-parser
docs/system-architecture
```

Rules:

- Never commit directly to `main`.
- Develop features in dedicated branches.
- Open Pull Requests.
- Require automated checks.
- Review changes before merging.
- Keep `main` stable.
- Delete merged branches after confirming the merge.
- Preserve active and unmerged branches.
- Never force-push.
- Never perform destructive Git operations without explicit authorization.
- Inspect `git status` before changes.

Use Conventional Commits:

```text
feat: add admin dashboard
feat: implement document ingestion
feat: integrate Gemini embeddings
fix: handle failed Pinecone indexing
test: add ingestion pipeline tests
docs: document database architecture
ci: add backend test workflow
```

# 20. Development Phases

Implement incrementally.

## Phase 1 — Repository Assessment

- Inspect existing project.
- Identify frontend and backend structure.
- Review dependencies.
- Review environment configuration.
- Check existing APIs.
- Check database integration.
- Document missing functionality.
- Prepare implementation plan.

Do not rewrite the repository immediately.

## Phase 2 — Foundation

- Configure FastAPI.
- Configure React.
- Configure MongoDB.
- Create indexes.
- Implement health checks.
- Configure environment settings.

## Phase 3 — Authentication

- Implement registration or controlled user provisioning.
- Implement login.
- Implement roles.
- Implement protected routes.
- Implement backend authorization.

## Phase 4 — Admin Panel

- Dashboard.
- Document management.
- Upload interface.
- Ingestion monitor.
- User management.
- Audit logs.

## Phase 5 — Document Ingestion

- File validation.
- Original file storage.
- MongoDB metadata.
- Text extraction.
- Chunking.
- Gemini embeddings.
- Pinecone indexing.
- Retry and failure handling.
- Document deletion and versioning.

## Phase 6 — Employee Portal

- Chat interface.
- Conversation history.
- New conversations.
- Source citations.
- Document references.

## Phase 7 — Agentic RAG

- LangGraph workflow.
- Private retrieval.
- Evidence grading.
- Query rewriting.
- Tavily fallback.
- Grounded response generation.
- Decision traces.

## Phase 8 — Security and Testing

- Authorization verification.
- Security testing.
- Integration testing.
- Failure handling.
- Performance checks.
- Documentation.

Do not mark a phase complete until its important functionality has been implemented and tested.

<!--
# 21. Future DevOps Roadmap

DevOps is a separate future phase.

Do not start it during initial application development.

The planned technology stack:

- Docker
- GitHub Actions
- Docker Hub
- SonarCloud
- Trivy
- Terraform
- Ansible
- kind on AWS EC2
- Kubernetes
- Argo CD
- Kustomize
- Prometheus
- Grafana

Future deployment architecture:

```text
Application Repository
         |
         v
     GitHub Actions
         |
         v
    Build and Test
         |
         v
  Security and Quality Scan
         |
         v
  Publish Docker Image
         |
         v
    GitOps Repository
         |
         v
       Argo CD
         |
         v
   kind on AWS EC2
```

Use GitHub-hosted runners, not Jenkins.

Keep application and GitOps repositories separate.

CI should publish immutable image tags, such as Git commit SHA tags. Deployment changes should go through GitOps Pull Requests. Argo CD should deploy changes from the GitOps repository.

AWS cost constraints:

- Avoid EKS.
- Avoid unnecessary NAT Gateways.
- Avoid unnecessary load balancers.
- Avoid unnecessary always-running EC2 instances.
- Verify current Free Tier and credit eligibility.
- Monitor costs before provisioning resources. -->

# 22. Coding Agent Rules

Act as a professional software engineer.

Before each major task:

1. Read project instructions.
2. Inspect current code.
3. Inspect Git status.
4. Identify relevant existing components.
5. Create a scoped implementation plan.
6. Implement incrementally.
7. Run relevant tests.
8. Review the diff.
9. Update documentation.
10. Report results.

Never:

- Replace existing working code without justification.
- Introduce unnecessary dependencies.
- Introduce unnecessary microservices.
- Hardcode credentials.
- Hardcode dashboard metrics.
- Fake API responses.
- Claim functionality works without testing.
- Bypass authorization.
- Ignore errors.
- Delete uncommitted user work.
- Begin AWS provisioning without authorization.

For each completed task, report:

- What was implemented.
- Files created or changed.
- Architecture decisions.
- Commands and tests executed.
- Exact test results.
- Remaining limitations.
- Next recommended task.

# 23. First Assignment

Start with Phase 1 only.

Inspect the existing repository and report:

1. Current architecture.
2. Existing frontend implementation.
3. Existing backend implementation.
4. Existing database integration.
5. Existing AI integrations.
6. Existing authentication.
7. Existing document functionality.
8. Missing functionality.
9. Dependencies and configuration.
10. Recommended implementation order.

Do not immediately rewrite the application or generate the entire project from scratch.

After the assessment, proceed with small, reviewable implementation tasks.

The objective is to build a real, secure, maintainable enterprise application that can later be deployed through a professional CI/CD and GitOps workflow.

**MongoDB is the primary application database. Pinecone is the vector database. File storage holds original documents. Google Gemini is the only LLM and embedding provider.**
