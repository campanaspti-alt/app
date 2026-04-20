from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

from config import settings
from database import init_db
from routers import auth, clients, dashboard, campaigns, reports, ai, admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PTI Analytics API",
    description="Plataforma de análisis publicitario de PTI Consulting Partner",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS + [settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})


app.include_router(auth.router)
app.include_router(clients.router)
app.include_router(dashboard.router)
app.include_router(campaigns.router)
app.include_router(reports.router)
app.include_router(ai.router)
app.include_router(admin.router)


@app.on_event("startup")
async def startup():
    await init_db()
    logger.info("PTI Analytics API started")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "PTI Analytics API"}


@app.get("/")
async def root():
    return {"message": "PTI Analytics API v1.0", "docs": "/docs"}
