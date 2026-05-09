"""Chat routes — REST API for web frontend.

These endpoints allow a web or mobile frontend to interact
with the coach, independent of Telegram.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_db
from app.db.repository import (
    UserRepository, ProgramRepository, ConversationRepository, SessionLogRepository,
)
from app.models.domain import ChatMessage
from app.services.coach import get_coach_response
from app.services.periodization import get_current_week_plan

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    user_id: str


@router.post("/send", response_model=ChatResponse)
async def send_message(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    """Send a message to the coach and get a response."""

    user_repo = UserRepository(db)
    program_repo = ProgramRepository(db)
    conv_repo = ConversationRepository(db)
    log_repo = SessionLogRepository(db)

    profile = await user_repo.get_by_id(req.user_id)
    if not profile:
        return ChatResponse(reply="Utilisateur non trouvé.", user_id=req.user_id)

    # Load context
    program = await program_repo.get_active(profile.id)
    week_plan = get_current_week_plan(program, 1) if program else None
    conversation = await conv_repo.get_or_create(profile.id)
    recent_logs = await log_repo.get_recent(profile.id, limit=5)

    # Save user message
    user_msg = ChatMessage(role="user", content=req.message)
    await conv_repo.append_message(profile.id, user_msg)

    # Get AI response
    reply = await get_coach_response(
        user_message=req.message,
        profile=profile,
        conversation=conversation,
        program=program,
        week_plan=week_plan,
        recent_logs=recent_logs,
    )

    # Save assistant message
    assistant_msg = ChatMessage(role="assistant", content=reply)
    await conv_repo.append_message(profile.id, assistant_msg)

    return ChatResponse(reply=reply, user_id=req.user_id)


class ConversationHistoryResponse(BaseModel):
    messages: list[dict]


@router.get("/history/{user_id}", response_model=ConversationHistoryResponse)
async def get_history(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get conversation history for a user."""
    conv_repo = ConversationRepository(db)
    conv = await conv_repo.get_or_create(user_id)
    return ConversationHistoryResponse(
        messages=[m.model_dump(mode="json") for m in conv.messages]
    )


@router.delete("/history/{user_id}")
async def clear_history(user_id: str, db: AsyncSession = Depends(get_db)):
    """Clear conversation history."""
    conv_repo = ConversationRepository(db)
    await conv_repo.clear(user_id)
    return {"status": "cleared"}
