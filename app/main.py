"""IRON Coach — FastAPI application entry point.

Startup sequence:
1. Initialize database tables
2. Register API routes
3. Optionally register Telegram webhook
"""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.engine import init_db
from app.routes import chat, users, webhook

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    settings = get_settings()
    logger.info("Starting Coaching Pierrick — %s", settings.app_name)

    # Create tables
    await init_db()
    logger.info("Database initialized")

    # Register Telegram webhook if configured
    if settings.telegram_bot_token and settings.base_url != "http://localhost:8000":
        await _register_telegram_webhook(settings)

    yield

    logger.info("Shutting down Coaching Pierrick")


async def _register_telegram_webhook(settings):
    """Tell Telegram where to send updates."""
    import httpx

    webhook_url = f"{settings.base_url}/webhook/telegram"
    api_url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/setWebhook"

    payload = {"url": webhook_url}
    if settings.telegram_webhook_secret:
        payload["secret_token"] = settings.telegram_webhook_secret

    async with httpx.AsyncClient() as client:
        resp = await client.post(api_url, json=payload)
        result = resp.json()
        if result.get("ok"):
            logger.info("Telegram webhook registered: %s", webhook_url)
        else:
            logger.error("Failed to register webhook: %s", result)


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="AI-powered personal fitness coach",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS — allow frontend to call API
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Restrict in production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    app.include_router(chat.router)
    app.include_router(users.router)
    app.include_router(webhook.router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "app": settings.app_name}

    return app


app = create_app()
