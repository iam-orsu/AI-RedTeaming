"""
FuckAI Lab - FastAPI Application Entry Point
Mounts static files, templates, and all lab routers.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
import os

from app.config import get_settings
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup: initialize database
    await init_db()
    yield
    # Shutdown: cleanup if needed


settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI Security Researcher's Red Team Lab Platform",
    lifespan=lifespan,
)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Templates
templates_dir = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=templates_dir)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "operational", "app": settings.APP_NAME, "version": settings.APP_VERSION}


# Home page
@app.get("/")
async def home(request: Request):
    from app.labs import get_all_labs
    labs = get_all_labs()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "labs": labs,
            "app_name": settings.APP_NAME,
            "app_version": settings.APP_VERSION,
        }
    )


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An unexpected error occurred.",
        }
    )


# Import and include lab routers
def register_lab_routers():
    """Dynamically import and register all lab routers."""
    from app.labs.lab01_vaultchat.router import router as lab01_router
    app.include_router(lab01_router)


register_lab_routers()
