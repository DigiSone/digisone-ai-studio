from fastapi import FastAPI
from app.api.routes import router
from app.config import settings

# Fail fast on unsafe or invalid deployment configuration.
settings.validate()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Modular multi-agent AI production platform API",
)
app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }
