"""Telegram bot handler.

Receives webhook updates from Telegram, orchestrates the coach
response flow, and sends replies back. Handles onboarding for
new users and maintains conversation state.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings
from app.models.domain import (
    UserProfile, ChatMessage, Goal, Level, Equipment,
)
from app.db.repository import (
    UserRepository, ProgramRepository, ConversationRepository, SessionLogRepository,
)
from app.services.coach import get_coach_response
from app.services.periodization import generate_program, get_current_week_plan

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}"


async def send_telegram_message(chat_id: int, text: str):
    """Send a message via Telegram Bot API."""
    settings = get_settings()
    url = f"{TELEGRAM_API.format(token=settings.telegram_bot_token)}/sendMessage"

    # Telegram has a 4096 char limit per message
    chunks = _split_message(text, max_len=4000)

    async with httpx.AsyncClient() as client:
        for chunk in chunks:
            await client.post(url, json={
                "chat_id": chat_id,
                "text": chunk,
            })


async def handle_telegram_update(
    update: dict[str, Any],
    user_repo: UserRepository,
    program_repo: ProgramRepository,
    conv_repo: ConversationRepository,
    log_repo: SessionLogRepository,
):
    """Process an incoming Telegram update."""

    message = update.get("message")
    if not message or not message.get("text"):
        return

    telegram_id = message["from"]["id"]
    chat_id = message["chat"]["id"]
    user_text = message["text"].strip()
    user_first_name = message["from"].get("first_name", "")

    # Handle /start command
    if user_text.startswith("/start"):
        await _handle_start(chat_id, telegram_id, user_first_name, user_repo, program_repo)
        return

    # Handle /reset command
    if user_text.startswith("/reset"):
        await conv_repo.clear(str(telegram_id))
        await send_telegram_message(chat_id, "Conversation réinitialisée ! Envoie-moi un message pour reprendre.")
        return

    # Handle /programme command
    if user_text.startswith("/programme"):
        await _handle_show_program(chat_id, telegram_id, user_repo, program_repo)
        return

    # Regular message → coach conversation
    await _handle_chat(
        chat_id=chat_id,
        telegram_id=telegram_id,
        user_text=user_text,
        user_repo=user_repo,
        program_repo=program_repo,
        conv_repo=conv_repo,
        log_repo=log_repo,
    )


async def _handle_start(
    chat_id: int,
    telegram_id: int,
    first_name: str,
    user_repo: UserRepository,
    program_repo: ProgramRepository,
):
    """Onboard a new user or welcome back an existing one."""

    existing = await user_repo.get_by_telegram_id(telegram_id)

    if existing:
        await send_telegram_message(
            chat_id,
            f"Re-salut {existing.name or first_name} ! Ton programme est toujours actif. "
            f"Envoie-moi un message quand t'es prêt pour ta séance."
        )
        return

    # Create new user with defaults
    profile = UserProfile(
        id=str(telegram_id),
        telegram_id=telegram_id,
        name=first_name,
        level=Level.INTERMEDIATE,
        sessions_per_week=3,
        goal=Goal.RECOMPOSITION,
        available_equipment=list(Equipment),
    )
    await user_repo.create(profile)

    # Generate initial program
    program = generate_program(profile)
    await program_repo.save(program)

    await send_telegram_message(
        chat_id,
        f"Salut {first_name} ! Moi c'est IRON, ton coach muscu.\n\n"
        f"J'ai préparé ton programme sur 12 semaines orienté recomposition, "
        f"avec 3 séances par semaine en Push / Pull / Full Body.\n\n"
        f"On attaque le premier bloc d'accumulation — on pose les bases et on calibre tes charges.\n\n"
        f"Dis-moi quand t'es dispo pour ta première séance !\n\n"
        f"Commandes utiles :\n"
        f"/programme — voir ta séance du jour\n"
        f"/reset — réinitialiser la conversation"
    )


async def _handle_show_program(
    chat_id: int,
    telegram_id: int,
    user_repo: UserRepository,
    program_repo: ProgramRepository,
):
    """Show current week's program."""

    profile = await user_repo.get_by_telegram_id(telegram_id)
    if not profile:
        await send_telegram_message(chat_id, "Envoie /start pour commencer !")
        return

    program = await program_repo.get_active(profile.id)
    if not program:
        await send_telegram_message(chat_id, "Pas de programme actif. Envoie /start pour en créer un.")
        return

    # Default to week 1 (in a real app, track current week)
    week = get_current_week_plan(program, 1)
    if not week:
        await send_telegram_message(chat_id, "Erreur de programme. Envoie /start pour régénérer.")
        return

    lines = [f"Semaine {week.week_number} — {week.meso_phase.value.capitalize()}\n"]

    for session in week.sessions:
        lines.append(f"\nSéance {session.label} — {session.name}")
        for ex in session.exercises:
            lines.append(
                f"  {ex.order + 1}. {ex.exercise_name} — "
                f"{ex.sets}x{ex.reps_min}-{ex.reps_max} @RPE{ex.rpe}"
            )

    lines.append(f"\n{week.notes}")
    await send_telegram_message(chat_id, "\n".join(lines))


async def _handle_chat(
    chat_id: int,
    telegram_id: int,
    user_text: str,
    user_repo: UserRepository,
    program_repo: ProgramRepository,
    conv_repo: ConversationRepository,
    log_repo: SessionLogRepository,
):
    """Handle a regular chat message."""

    profile = await user_repo.get_by_telegram_id(telegram_id)
    if not profile:
        await send_telegram_message(
            chat_id,
            "On ne se connaît pas encore ! Envoie /start pour qu'on démarre ensemble."
        )
        return

    # Load context
    program = await program_repo.get_active(profile.id)
    week_plan = get_current_week_plan(program, 1) if program else None
    conversation = await conv_repo.get_or_create(profile.id)
    recent_logs = await log_repo.get_recent(profile.id, limit=5)

    # Save user message
    user_msg = ChatMessage(role="user", content=user_text)
    await conv_repo.append_message(profile.id, user_msg)

    try:
        # Get AI response
        reply = await get_coach_response(
            user_message=user_text,
            profile=profile,
            conversation=conversation,
            program=program,
            week_plan=week_plan,
            recent_logs=recent_logs,
        )

        # Save assistant message
        assistant_msg = ChatMessage(role="assistant", content=reply)
        await conv_repo.append_message(profile.id, assistant_msg)

        # Send to Telegram
        await send_telegram_message(chat_id, reply)

    except Exception as e:
        logger.exception("Error in coach response")
        await send_telegram_message(
            chat_id,
            "Oups, j'ai eu un bug. Renvoie ton message !"
        )


def _split_message(text: str, max_len: int = 4000) -> list[str]:
    """Split a long message into Telegram-safe chunks."""
    if len(text) <= max_len:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break

        # Try to split at a newline
        split_at = text.rfind("\n", 0, max_len)
        if split_at == -1:
            split_at = max_len

        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")

    return chunks
