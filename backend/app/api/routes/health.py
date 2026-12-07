from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Liveness: the process is up. Does not depend on outside services."""
    return {"status": "ok"}


@router.get("/ready")
def ready(request: Request) -> JSONResponse:
    """Readiness: the agent and its clients were created successfully."""
    if getattr(request.app.state, "chat_service", None) is not None:
        return JSONResponse({"status": "ready"})
    return JSONResponse(
        {"status": "not_ready", "reason": getattr(request.app.state, "startup_error", "starting")},
        status_code=503,
    )
