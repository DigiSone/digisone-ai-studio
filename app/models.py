from datetime import datetime, timezone
from typing import Any
from uuid import uuid4
from pydantic import BaseModel, Field

def utc_now(): return datetime.now(timezone.utc)
class TaskRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=12000)
    engine: str | None = Field(default=None, max_length=80)
    metadata: dict[str, Any] = Field(default_factory=dict)
class TaskRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str
    engine: str
    status: str = "planned"
    plan: list[str] = Field(default_factory=list)
    trace: list[dict[str, str]] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)
class ChatRequest(BaseModel): message: str = Field(min_length=1, max_length=12000)
class ChatResponse(BaseModel): provider: str; model: str; response: str
class ToolCallRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    arguments: dict[str, Any] = Field(default_factory=dict)
