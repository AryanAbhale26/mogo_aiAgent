"""FastAPI entry point. Run from backend/: uvicorn app.main:app --reload"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.database import Database

from app.api.routes import admin, auth, chat, health
from app.core.config import Settings, get_settings
from app.database.indexes import ensure_indexes
from app.services.chat_service import ChatService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("app")


def create_chat_service(settings: Settings) -> ChatService:
    # Imported here so tests (which inject fakes) never load the heavy SDKs or the embedding model.
    from app.integrations.gemini import GeminiClient
    from app.integrations.tavily import TavilyClient
    from app.vectorstore.pinecone_client import PineconeRetriever

    return ChatService(
        GeminiClient(settings),
        PineconeRetriever(settings),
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
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        app.state.startup_errors = {}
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

        app.state.chat_service = chat_service
        if chat_service is None:
            try:
                app.state.chat_service = create_chat_service(settings)
                logger.info("Agent ready (model=%s, index=%s)", settings.gemini_model, settings.pinecone_index_name)
            except Exception as exc:
                app.state.startup_errors["agent"] = _short(exc)
                logger.error("Agent failed to start: %s", app.state.startup_errors["agent"])

        yield
        if client is not None:
            client.close()

    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,  # the refresh-token cookie
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.include_router(admin.router)
    return app


app = create_app()
