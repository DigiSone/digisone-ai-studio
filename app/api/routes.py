from fastapi import APIRouter, Depends, HTTPException, Query
from app.agents.runtime import AgentRuntime
from app.config import settings
from app.engines.catalog import ENGINES
from app.memory.store import MemoryStore
from app.models import ChatRequest, ChatResponse, TaskRequest, ToolCallRequest
from app.providers.router import ProviderRouter, ProviderUnavailable
from app.security import require_api_key
from app.tools.registry import ToolRegistry

router = APIRouter()
memory = MemoryStore(settings.database_path)
runtime = AgentRuntime(memory)
tools = ToolRegistry()


@router.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name, "environment": settings.app_env}


@router.get("/v1/engines", dependencies=[Depends(require_api_key)])
async def engines():
    return {"engines": ENGINES}


@router.post("/v1/tasks", status_code=202, dependencies=[Depends(require_api_key)])
async def create_task(request: TaskRequest):
    try:
        return runtime.enqueue(request.goal, request.engine)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/v1/tasks/{task_id}", dependencies=[Depends(require_api_key)])
async def get_task(task_id: str):
    task = memory.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/v1/tasks", dependencies=[Depends(require_api_key)])
async def recent_tasks(limit: int = Query(default=20, ge=1, le=100)):
    return {"tasks": memory.recent(limit)}


@router.post("/v1/tasks/{task_id}/cancel", dependencies=[Depends(require_api_key)])
async def cancel_task(task_id: str):
    result = memory.cancel_queued(task_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="Task not found")
    if result == "conflict":
        raise HTTPException(
            status_code=409,
            detail="Only queued tasks can be cancelled; running or finished tasks cannot be stopped by this endpoint",
        )
    return {"task_id": task_id, "status": "cancelled"}


@router.post("/v1/tasks/{task_id}/retry", dependencies=[Depends(require_api_key)])
async def retry_task(task_id: str):
    result = memory.retry_failed(task_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="Task not found")
    if result == "conflict":
        raise HTTPException(status_code=409, detail="Only failed tasks can be retried")
    task = memory.get(task_id)
    return task


@router.get("/v1/jobs/stats", dependencies=[Depends(require_api_key)])
async def job_stats():
    return {"queue": memory.queue_stats()}


@router.get("/v1/tools", dependencies=[Depends(require_api_key)])
async def list_tools():
    return {"tools": tools.list_tools()}


@router.post("/v1/tools/call", dependencies=[Depends(require_api_key)])
async def call_tool(request: ToolCallRequest):
    try:
        return tools.call(request.name, request.arguments)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/v1/chat", response_model=ChatResponse, dependencies=[Depends(require_api_key)])
async def chat(request: ChatRequest):
    try:
        provider, model, answer = await ProviderRouter().generate(request.message)
    except ProviderUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return ChatResponse(provider=provider, model=model, response=answer)
