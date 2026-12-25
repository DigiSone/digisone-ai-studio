import pytest
from pydantic import ValidationError

from app.models import ChatRequest, TaskRecord, TaskRequest


def test_task_request_trims_goal_and_normalizes_engine():
    request = TaskRequest(goal="  Create a useful app  ", engine=" APP-FORGE ")
    assert request.goal == "Create a useful app"
    assert request.engine == "app-forge"


def test_task_request_rejects_blank_goal_and_unknown_fields():
    with pytest.raises(ValidationError):
        TaskRequest(goal="   ")
    with pytest.raises(ValidationError):
        TaskRequest(goal="Build", unexpected=True)


def test_chat_request_rejects_blank_message():
    with pytest.raises(ValidationError):
        ChatRequest(message="   ")


@pytest.mark.parametrize(
    "status",
    ["queued", "running", "planned", "completed", "failed", "cancelled"],
)
def test_task_record_accepts_supported_lifecycle_statuses(status):
    task = TaskRecord(goal="Build", engine="app-forge", status=status)
    assert task.status == status


def test_task_record_rejects_unknown_status():
    with pytest.raises(ValidationError):
        TaskRecord(goal="Build", engine="app-forge", status="almost-done")
