"""FastAPI entry point. Run from backend/: uvicorn app.main:app --reload"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.database import Database

from app.api.routes import admin, auth, chat, demo, documents, evals, health, platform
from app.core.config import Settings, get_settings
from app.database.indexes import ensure_indexes
from app.evals.service import recover_interrupted_runs
from app.ingestion.pipeline import recover_interrupted_jobs
from app.integrations.email_client import Mailer, create_mailer
from app.services.chat_service import ChatService
from app.services.workspace_service import migrate_chat_sessions, migrate_platform_owner, migrate_to_workspaces
from app.vectorstore.pinecone_client import KnowledgeBase

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("app")


def create_knowledge_base(settings: Settings) -> KnowledgeBase:
    # Imported here so tests (which inject fakes) never load the Gemini or Pinecone SDKs.
    from app.integrations.gemini_embeddings import GeminiEmbedder
    from app.vectorstore.pinecone_index import open_index

    return KnowledgeBase(GeminiEmbedder(settings), open_index(settings), settings.pinecone_namespace)


def create_chat_service(settings: Settings, kb: KnowledgeBase, db: Database) -> ChatService:
    from app.integrations.gemini import GeminiClient
    from app.integrations.tavily import TavilyClient
    from app.vectorstore.pinecone_client import PineconeRetriever

    return ChatService(
        GeminiClient(settings),
        PineconeRetriever(kb, db, settings.retrieval_top_k),
        TavilyClient(settings),
        max_question_chars=settings.max_question_chars,
        max_rewrites=settings.max_rewrites,
    )


def _short(exc: Exception) -> str:
    return f"{type(exc).__name__}: {str(exc).strip().splitlines()[0][:300]}"


def create_app(
    chat_service: ChatService | None = None,
    settings: Settings | None = None,
    db: Database | None = None,
    knowledge_base: KnowledgeBase | None = None,
    mailer: Mailer | None = None,
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.startup_errors = {}
        app.state.mailer = mailer or create_mailer(settings)
        if not settings.email_configured:
            logger.warning("Email is not configured: 'forgot password' emails won't be sent (set SMTP_* in .env)")
        client = None

        app.state.db = db
        if db is None:
            try:
                from app.database.mongodb import connect

                client, app.state.db = connect(settings)
                logger.info("MongoDB connected (database=%s)", settings.mongodb_database)
            except Exception as exc:  # keep /health alive so the problem is visible on /ready
                app.state.startup_errors["database"] = _short(exc)
                logger.error("MongoDB failed to connect: %s", app.state.startup_errors["database"])
        if app.state.db is not None:
            ensure_indexes(app.state.db)
            moved_to = migrate_to_workspaces(app.state.db, settings.default_workspace_name)
            if moved_to:
                logger.warning("Moved existing data into workspace %s (one-time upgrade)", moved_to)
            migrate_chat_sessions(app.state.db)
            if migrate_platform_owner(app.state.db):
                logger.warning("The platform owner account is now the SUPERADMIN (one-time upgrade)")
            recover_interrupted_runs(app.state.db)
            recovered = recover_interrupted_jobs(app.state.db)
            if recovered:
                logger.warning("Marked %s interrupted ingestion job(s) as FAILED (retry them in the admin panel)",
                               recovered)

        app.state.knowledge_base = knowledge_base
        if knowledge_base is None:
            try:
                app.state.knowledge_base = create_knowledge_base(settings)
                logger.info("Knowledge base ready (index=%s, embeddings=%s)", settings.pinecone_index_name,
                            settings.gemini_embedding_model)
            except Exception as exc:
                app.state.startup_errors["knowledge_base"] = _short(exc)
                logger.error("Knowledge base failed to start: %s", app.state.startup_errors["knowledge_base"])

        app.state.chat_service = chat_service
        if chat_service is None and app.state.knowledge_base is not None and app.state.db is not None:
            try:
                app.state.chat_service = create_chat_service(settings, app.state.knowledge_base, app.state.db)
                logger.info("Agent ready (model=%s, index=%s)", settings.gemini_model, settings.pinecone_index_name)
            except Exception as exc:
                app.state.startup_errors["agent"] = _short(exc)
                logger.error("Agent failed to start: %s", app.state.startup_errors["agent"])
        elif app.state.chat_service is None:
            app.state.startup_errors["agent"] = "Needs the database and the knowledge base (see their errors)."

        yield
        if client is not None:
            client.close()

    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,  # the refresh-token cookie
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization", "X-Workspace-Id"],  # the super admin's chosen company
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.include_router(admin.router)
    app.include_router(documents.router)
    app.include_router(platform.router)
    app.include_router(evals.router)
    app.include_router(demo.router)
    return app


app = create_app()
