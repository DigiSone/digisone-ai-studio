from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


def utc_now():
    return datetime.now(timezone.utc)


TaskStatus = Literal["queued", "running", "planned", "completed", "failed", "cancelled"]


class TaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=1, max_length=12000)
    engine: str | None = Field(default=None, max_length=80)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("goal")
    @classmethod
    def goal_must_contain_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("goal must contain non-whitespace text")
        return value

    @field_validator("engine")
    @classmethod
    def normalize_engine(cls, value: str | None) -> str | None:
        return value.strip().lower() if value else value


class TaskRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str
    engine: str
    status: TaskStatus = "planned"
    plan: list[str] = Field(default_factory=list, max_length=100)
    trace: list[dict[str, str]] = Field(default_factory=list, max_length=1000)
    result: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=12000)

    @field_validator("message")
    @classmethod
    def message_must_contain_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message must contain non-whitespace text")
        return value


class ChatResponse(BaseModel):
    provider: str
    model: str
    response: str


class ToolCallRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    arguments: dict[str, Any] = Field(default_factory=dict)
