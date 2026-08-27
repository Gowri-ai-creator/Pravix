"""
PRAVIX — Main FastAPI Application

Entry point for the backend API server.
Run with: uvicorn backend.app.main:app --reload
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.core.config import settings

# --- Import API Routers ---
from backend.app.api.auth import router as auth_router
from backend.app.api.patients import router as patients_router
from backend.app.api.vitals import router as vitals_router
from backend.app.api.symptoms import router as symptoms_router
from backend.app.api.triage import router as triage_router
from backend.app.api.doctors import router as doctors_router
from backend.app.api.telemedicine import router as telemedicine_router
from backend.app.api.medications import router as medications_router
from backend.app.api.reports import router as reports_router
from backend.app.api.voice import router as voice_router


# --- Lifespan (startup/shutdown) ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run database initialization on startup."""
    from backend.app.db.init_db import init_database
    init_database()
    yield


# --- Create App ---
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.API_VERSION,
    lifespan=lifespan,
)

# --- CORS Middleware (allow all for development) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Register Routers ---
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(vitals_router)
app.include_router(symptoms_router)
app.include_router(triage_router)
app.include_router(doctors_router)
app.include_router(telemedicine_router)
app.include_router(medications_router)
app.include_router(reports_router)
app.include_router(voice_router)

# --- Static File Serving for Audio & React Kiosk ---
audio_static_dir = os.path.join("backend", "app", "static", "audio")
os.makedirs(audio_static_dir, exist_ok=True)

if os.path.exists("frontend_patient_react"):
    app.mount("/kiosk", StaticFiles(directory="frontend_patient_react", html=True), name="kiosk")


# --- Health Check ---
@app.get("/", tags=["Health"])
async def health_check():
    """Root health-check endpoint."""
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "version": settings.API_VERSION,
        "description": settings.PROJECT_DESCRIPTION,
    }
