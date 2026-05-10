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
from app.services.profile_extractor import extract_profile_from_conversation
from app.services.email_sender import send_program_email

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
        await _handle_show_program(chat_id, telegram_id, user_repo, program_repo, conv_repo)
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
        program = await program_repo.get_active(existing.id)
        if program:
            await send_telegram_message(
                chat_id,
                f"Re-salut {existing.name or first_name} ! Ton programme est toujours actif. "
                f"Envoie-moi un message quand t'es prêt pour ta séance."
            )
        else:
            await send_telegram_message(
                chat_id,
                f"Re-salut {existing.name or first_name} ! On n'a pas encore finalisé ton programme. "
                f"Dis-moi un peu plus sur toi et tes objectifs pour que je te prépare ça."
            )
        return

    # Create user without a program — the coach will gather info first
    profile = UserProfile(
        id=str(telegram_id),
        telegram_id=telegram_id,
        name=first_name,
    )
    await user_repo.create(profile)

    await send_telegram_message(
        chat_id,
        f"Yo {first_name} ! Moi c'est Benji THYS, ton nouveau coach muscu. 💪\n\n"
        f"Avant de te construire un programme sur mesure, "
        f"j'ai besoin d'en savoir un peu plus sur toi.\n\n"
        f"Tu t'entraînes depuis combien de temps ? "
        f"Et c'est quoi ton objectif principal ?"
    )


async def _handle_show_program(
    chat_id: int,
    telegram_id: int,
    user_repo: UserRepository,
    program_repo: ProgramRepository,
    conv_repo: ConversationRepository,
):
    """Show current week's program, or generate one from onboarding conversation."""

    profile = await user_repo.get_by_telegram_id(telegram_id)
    if not profile:
        await send_telegram_message(chat_id, "Envoie /start pour commencer !")
        return

    program = await program_repo.get_active(profile.id)

    # No program yet → extract profile from conversation and generate
    if not program:
        conversation = await conv_repo.get_or_create(profile.id)

        if len(conversation.messages) < 2:
            await send_telegram_message(
                chat_id,
                "On n'a pas encore assez discuté ! Dis-moi un peu plus sur toi "
                "(expérience, objectif, dispos) et je te prépare un programme sur mesure."
            )
            return

        await send_telegram_message(chat_id, "Je te prépare ton programme... 🔥")

        # Extract profile from conversation
        updated_profile = await extract_profile_from_conversation(conversation, profile)
        await user_repo.update_profile(updated_profile)

        # Generate program
        program = generate_program(updated_profile)
        await program_repo.save(program)

        goal_labels = {
            "hypertrophy": "hypertrophie",
            "strength": "force",
            "recomposition": "recomposition",
            "fat_loss": "perte de gras",
        }
        level_labels = {
            "beginner": "débutant",
            "intermediate": "intermédiaire",
            "advanced": "avancé",
        }

        await send_telegram_message(
            chat_id,
            f"C'est prêt ! Voilà ce que j'ai retenu :\n\n"
            f"Niveau : {level_labels.get(updated_profile.level.value, updated_profile.level.value)}\n"
            f"Objectif : {goal_labels.get(updated_profile.goal.value, updated_profile.goal.value)}\n"
            f"Fréquence : {updated_profile.sessions_per_week} séances/semaine\n"
            f"{'Blessures : ' + ', '.join(updated_profile.injuries) if updated_profile.injuries else ''}\n\n"
            f"Ton programme de 12 semaines est calé. On attaque le premier bloc d'accumulation.\n\n"
            f"Renvoie /programme pour voir les détails, ou dis-moi quand t'es dispo pour ta première séance !"
        )

        # Send program by email
        email_sent = await send_program_email(updated_profile, program)
        if email_sent:
            await send_telegram_message(
                chat_id,
                "Je t'ai aussi envoyé le programme complet par email ! 📧"
            )

        return

    # Program exists → show current week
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
    lines.append(f"\nCommandes :\n/reset — réinitialiser la conversation")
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