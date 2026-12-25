from fastapi import APIRouter, Depends, HTTPException
from app.agents.runtime import AgentRuntime
from app.config import settings
from app.engines.catalog import ENGINES
from app.memory.store import MemoryStore
from app.models import ChatRequest, ChatResponse, TaskRequest
from app.providers.router import ProviderRouter
from app.security import require_api_key

router=APIRouter()
memory=MemoryStore(settings.database_path)
runtime=AgentRuntime(memory)

@router.get("/health")
async def health(): return {"status":"ok","service":settings.app_name,"environment":settings.app_env}

@router.get("/v1/engines",dependencies=[Depends(require_api_key)])
async def engines(): return {"engines":ENGINES}

@router.post("/v1/tasks",dependencies=[Depends(require_api_key)])
async def create_task(request: TaskRequest):
    try: return runtime.run(request.goal,request.engine)
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from exc

@router.get("/v1/tasks/{task_id}",dependencies=[Depends(require_api_key)])
async def get_task(task_id: str):
    task=memory.get(task_id)
    if not task: raise HTTPException(status_code=404,detail="Task not found")
    return task

@router.get("/v1/tasks",dependencies=[Depends(require_api_key)])
async def recent_tasks(limit: int=20): return {"tasks":memory.recent(limit)}

@router.post("/v1/chat",response_model=ChatResponse,dependencies=[Depends(require_api_key)])
async def chat(request: ChatRequest):
    try:
        provider=ProviderRouter().get_provider(); answer=await provider.generate(request.message)
    except (RuntimeError,ValueError) as exc: raise HTTPException(status_code=503,detail=str(exc)) from exc
    return ChatResponse(provider=provider.name,model=provider.model,response=answer)
