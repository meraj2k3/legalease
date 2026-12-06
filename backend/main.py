from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Allow running both `uvicorn main:app` from backend/ and `uvicorn backend.main:app` from repo root
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import init_db
from models.schemas import SettingsStatusResponse, SettingsUpdateRequest
from routers import analyze, chat, export, upload
from services.config import ai_state, is_usable_api_key
from services.embeddings import chroma_health


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="LegalEase AI API",
    description="AI-Powered Legal Document Analyzer, Clause Risk Scorer, and RAG Q&A Backend",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allowed_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(analyze.router)
app.include_router(chat.router)
app.include_router(export.router)


@app.get("/api/health")
def health_check():
    provider = ai_state.active_provider()
    return {
        "status": "ok",
        "service": "legalease-backend",
        "provider": provider,
        "model": ai_state.active_model(),
        "chroma_ready": chroma_health(),
    }


@app.get("/api/settings", response_model=SettingsStatusResponse)
def get_settings():
    provider = ai_state.active_provider()
    return SettingsStatusResponse(
        ai_configured=provider in {"gemini", "openai", "anthropic"},
        provider=provider,
        model=ai_state.active_model(),
        chroma_ready=chroma_health(),
        has_gemini_key=is_usable_api_key(ai_state.gemini_api_key),
        has_openai_key=is_usable_api_key(ai_state.openai_api_key),
        has_anthropic_key=is_usable_api_key(ai_state.anthropic_api_key),
    )


@app.post("/api/settings", response_model=SettingsStatusResponse)
def update_settings(payload: SettingsUpdateRequest):
    ai_state.update(
        provider=payload.provider,
        api_key=payload.api_key,
        model=payload.model,
    )
    return get_settings()
