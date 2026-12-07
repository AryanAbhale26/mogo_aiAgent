from datetime import datetime

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: str
    actor_id: str | None
    actor_email: str | None
    action: str
    resource_type: str
    resource_id: str | None
    timestamp: datetime
    metadata: dict


class DocumentCounts(BaseModel):
    total: int
    indexed: int
    processing: int
    failed: int


class IngestionStats(BaseModel):
    succeeded: int
    failed: int


class RecentDocument(BaseModel):
    id: str
    original_filename: str
    status: str
    created_at: datetime


class DashboardOut(BaseModel):
    documents: DocumentCounts
    ingestion: IngestionStats
    total_users: int
    total_employees: int
    total_admins: int
    active_users: int
    recent_documents: list[RecentDocument]
    recent_activity: list[AuditLogOut]
