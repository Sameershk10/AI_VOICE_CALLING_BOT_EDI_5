"""Unified FastAPI application for the voice calling agent."""
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
for directory in (
    ROOT / "Backend_ai_voice_calling" / "backend",
    ROOT / "ai-voice-calling-agent-feature-voice-engine",
):
    sys.path.insert(0, str(directory))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from database import init_db, SessionLocal
from config import settings as backend_settings
from models.campaign import Campaign
from routes.customers import router as customers_router
from routes.campaigns import router as campaigns_router
from routes.calls import router as calls_router
from routes.callbacks import router as callbacks_router
from ai_engine.src.api.router import ai_router
from ai_engine.src.rag.knowledge_base import configure_product_lookup
from voice_engine.router import voice_router

logging.basicConfig(level=logging.INFO)
FRONTEND = ROOT / "ai-voice-calling-agent-feature-frontend" / "frontend" / "dist"


def campaign_product(campaign_id: str):
    if not str(campaign_id).isdigit():
        return None
    with SessionLocal() as db:
        campaign = db.get(Campaign, int(campaign_id))
        if campaign:
            return {"name": campaign.product_name, "description": campaign.product_description,
                    "price": campaign.price, "benefits": campaign.benefits}
    return None


configure_product_lookup(campaign_product)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="AI Voice Calling Agent", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=backend_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
for router in (customers_router, campaigns_router, calls_router, callbacks_router, ai_router):
    app.include_router(router)
app.include_router(voice_router, prefix="/api/voice")


@app.get("/health")
def health():
    return {"status": "healthy", "components": {
        "backend": "online", "ai_engine": "online", "voice_engine": "online"
    }, "version": "1.0.0", "max_concurrent_calls": backend_settings.max_concurrent_calls,
       "mock_calls": backend_settings.mock_calls}


if (FRONTEND / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def dashboard(path: str):
    if path not in {"", "call-logs", "agents", "monitor", "reports/analytics", "settings",
                    "manage/customers", "manage/campaigns"}:
        raise HTTPException(status_code=404)
    if (FRONTEND / "index.html").is_file():
        return FileResponse(FRONTEND / "index.html")
    if not path:
        return {"message": "AI Voice Calling Agent", "docs": "/docs",
                "dashboard": "Build the frontend with npm install and npm run build."}
    raise HTTPException(status_code=404)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=backend_settings.host, port=backend_settings.port)
