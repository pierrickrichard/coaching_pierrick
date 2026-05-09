"""Telegram webhook route.

Receives updates from Telegram and delegates to the bot handler.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.engine import get_db
from app.db.repository import (
    UserRepository, ProgramRepository, ConversationRepository, SessionLogRepository,
)
from app.bot.telegram import handle_telegram_update

router = APIRouter(tags=["webhook"])


@router.post("/webhook/telegram")
async def telegram_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Receive Telegram webhook updates.

    Telegram sends a JSON payload for every message sent to the bot.
    We verify the secret token header, then process the update.
    """
    settings = get_settings()

    # Verify webhook secret (optional but recommended)
    if settings.telegram_webhook_secret:
        token = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if token != settings.telegram_webhook_secret:
            raise HTTPException(status_code=403, detail="Invalid secret")

    update = await request.json()

    await handle_telegram_update(
        update=update,
        user_repo=UserRepository(db),
        program_repo=ProgramRepository(db),
        conv_repo=ConversationRepository(db),
        log_repo=SessionLogRepository(db),
    )

    return {"ok": True}
