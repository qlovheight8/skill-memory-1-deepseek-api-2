from pydantic import BaseModel, Field


class CleanupDependency(BaseModel):
    name: str
    count: int
    blocking: bool = True


class CleanupPreviewResponse(BaseModel):
    resource_type: str
    resource_id: int
    can_permanently_delete: bool
    dependencies: list[CleanupDependency]
    warnings: list[str] = Field(default_factory=list)


class PermanentDeleteRequest(BaseModel):
    confirmation: str
    reason: str | None = None


class PermanentDeleteResponse(BaseModel):
    resource_type: str
    resource_id: int
    deleted: bool
    audit_log_id: int | None = None
