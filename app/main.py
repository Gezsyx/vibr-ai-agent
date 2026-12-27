from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.api.routes import chat
from app.services.llm_service import llm_service


@asynccontextmanager
async def lifespan(app: FastAPI):

    print("Vibr AI Assistant started")

    yield

    await llm_service.close()

    print("Vibr AI Assistant stopped")


app = FastAPI(
    title=settings.APP_NAME,
    description="AI Assistant API for Vibr Social Media Management",
    version="0.1.0",
    lifespan=lifespan
)


@app.get("/")
async def root():

    return {
        "success": True,
        "application": settings.APP_NAME,
        "message": "Vibr AI Assistant is running"
    }


@app.get("/health")
async def health():

    return {
        "success": True,
        "status": "healthy"
    }


app.include_router(
    chat.router,
    prefix="/api/v1"
)