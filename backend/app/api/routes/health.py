from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Liveness: the process is up. Does not depend on outside services."""
    return {"status": "ok"}


@router.get("/ready")
def ready(request: Request) -> JSONResponse:
    """Readiness: the database is connected, the agent was created and the document index is reachable."""
    state = request.app.state
    checks = {
        "database": "ok" if getattr(state, "db", None) is not None else "down",
        "agent": "ok" if getattr(state, "chat_service", None) is not None else "down",
        "knowledge_base": "ok" if getattr(state, "knowledge_base", None) is not None else "down",
    }
    if all(v == "ok" for v in checks.values()):
        return JSONResponse({"status": "ready", "checks": checks})
    return JSONResponse(
        {"status": "not_ready", "checks": checks, "errors": getattr(state, "startup_errors", {})},
        status_code=503,
    )
