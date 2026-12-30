"""MediAgent FastAPI application."""

import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
import secrets
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

load_dotenv()
from backend.storage import check_storage, contact_info

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("mediagent")

from backend.api.adherence import router as adherence_router
from backend.api.appointments import router as appointments_router
from backend.api.export import router as export_router
from backend.api.history import router as history_router
from backend.api.medical import router as medical_router
from backend.api.medicine import router as medicine_router
from backend.api.notifications import router as notifications_router
from backend.api.prescription import router as prescription_router
from backend.api.search import router as search_router
from backend.api.sessions import router as sessions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("MediAgent starting")

    scheduler = None
    try:
        from backend.scheduler import start_scheduler

        if not os.getenv("VERCEL"):
            scheduler = start_scheduler()
            log.info("Scheduler started")
    except Exception as e:
        log.warning("Scheduler not started: %s", e)

    try:
        from backend.services.llm_service import get_provider_info

        info = get_provider_info()
        log.info(
            "LLM provider: %s (%s) - vision: %s - configured: %s",
            info.get("provider"),
            info.get("model"),
            info.get("vision"),
            info.get("configured"),
        )
    except Exception as e:
        log.warning("Could not read LLM provider info: %s", e)

    yield

    if scheduler:
        try:
            scheduler.shutdown(wait=False)
            log.info("Scheduler stopped")
        except Exception:
            pass

    log.info("MediAgent shutting down")


app = FastAPI(
    title="MediAgent - AI Medical Copilot",
    description=(
        "AI-powered medical assistant: persistent chat, symptom triage, "
        "drug interactions, appointment planning, notifications, "
        "medication adherence tracking, image/document upload, and live web search."
    ),
    version="5.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

frontend_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

def configured_key():
    key = os.environ.get("MEDIAGENT_OWNER_KEY", "").strip()
    return key if len(key) >= 40 and key.isascii() else None


@app.middleware("http")
async def authorize(request, call_next):
    # Secure every current and future route except the health probe.
    if request.url.path != "/health" and not (os.getenv("SERVE_CLIENT") == "1" and (request.url.path == "/" or request.url.path.startswith("/assets/"))):
        key = configured_key()
        if not key:
            return JSONResponse({"detail": "Owner access is not configured"}, status_code=503)
        supplied = request.headers.get("authorization", "")
        if not secrets.compare_digest(supplied.encode(), ("Bearer " + key).encode()):
            return JSONResponse({"detail": "Owner key required"}, status_code=401)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


class ContactForm(BaseModel):
    email: str = Field(max_length=254)
    phone: str = Field(max_length=32)


@app.get("/api/contacts")
def load_contacts():
    return contact_info()


@app.put("/api/contacts")
def save_contacts(form: ContactForm):
    return contact_info(form)


if "*" in frontend_origins:
    raise RuntimeError("FRONTEND_ORIGINS requires explicit frontend origins")


app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions_router, prefix="/api", tags=["Chat"])
app.include_router(medical_router, prefix="/api", tags=["Medical"])
app.include_router(prescription_router, prefix="/api", tags=["Prescription"])
app.include_router(history_router, prefix="/api", tags=["History"])
app.include_router(medicine_router, prefix="/api", tags=["Medicine"])
app.include_router(adherence_router, prefix="/api", tags=["Adherence"])
app.include_router(export_router, prefix="/api", tags=["Export"])
app.include_router(appointments_router, prefix="/api", tags=["Appointments"])
app.include_router(notifications_router, prefix="/api", tags=["Notifications"])
app.include_router(search_router, prefix="/api", tags=["Search"])


@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred. Please try again.",
        },
    )


@app.get("/api/status", tags=["System"])
def root():
    from backend.services.llm_service import get_provider_info

    return {
        "app": "MediAgent",
        "version": "5.0.0",
        "status": "running",
        "llm": get_provider_info(),
        "docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health():
    if not configured_key():
        raise HTTPException(503, "Owner access is not configured")
    try:
        check_storage()
    except Exception:
        raise HTTPException(503, "Storage unavailable") from None
    return {"status": "OK", "database": "connected", "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip())}


# Mount after API routes so the same deployment can serve the Vite bundle.
if os.environ.get("SERVE_CLIENT") == "1":
    from pathlib import Path
    from fastapi.staticfiles import StaticFiles

    client = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    app.mount("/", StaticFiles(directory=client, html=True), name="client")
