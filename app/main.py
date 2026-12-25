from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from app.api.routes import router
from app.config import settings

settings.validate()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Modular multi-agent AI production platform API",
)
app.include_router(router)


@app.get("/", include_in_schema=False)
async def studio_home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")
