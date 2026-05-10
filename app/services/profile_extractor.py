"""Profile extraction — parses onboarding conversation to build user profile.

Uses the LLM to extract structured data from the natural conversation
the coach had with the user during onboarding.
"""

from __future__ import annotations

import json
import anthropic

from app.config import get_settings
from app.models.domain import (
    UserProfile, Conversation, Goal, Level,
)


_EXTRACTION_PROMPT = """Analyse cette conversation entre un coach sportif et un nouvel utilisateur.
Extrais les informations suivantes au format JSON strict (sans backticks, sans commentaires) :

{
  "level": "beginner" | "intermediate" | "advanced",
  "sessions_per_week": 3 | 4 | 5 | 6,
  "goal": "hypertrophy" | "strength" | "recomposition" | "fat_loss",
  "injuries": ["liste des blessures/limitations mentionnées"],
  "weight_kg": null ou nombre,
  "height_cm": null ou nombre
}

Règles :
- Si une info n'est pas mentionnée, utilise ces valeurs par défaut :
  level="intermediate", sessions_per_week=3, goal="recomposition", injuries=[], weight_kg=null, height_cm=null
- "Je m'entraîne depuis 2 ans" → intermediate
- "Je débute" / "jamais fait" → beginner
- "Je m'entraîne depuis 5+ ans" / "compétition" → advanced
- "Prendre du muscle" / "volume" → hypertrophy
- "Devenir plus fort" / "force" → strength
- "Sécher" / "perdre du gras" / "maigrir" → fat_loss
- "Recomp" / "transformer mon physique" / "muscle + perdre du gras" → recomposition

Réponds UNIQUEMENT avec le JSON, rien d'autre."""


async def extract_profile_from_conversation(
    conversation: Conversation,
    current_profile: UserProfile,
) -> UserProfile:
    """Extract user profile data from the onboarding conversation."""

    settings = get_settings()

    # Build conversation text for analysis
    conv_text = "\n".join(
        f"{'Coach' if m.role == 'assistant' else 'Utilisateur'}: {m.content}"
        for m in conversation.messages
    )

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=256,
        system=_EXTRACTION_PROMPT,
        messages=[{"role": "user", "content": conv_text}],
    )

    raw = response.content[0].text.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # If parsing fails, return profile with defaults
        return current_profile

    # Update profile with extracted data
    updated = current_profile.model_copy(update={
        "level": Level(data.get("level", current_profile.level.value)),
        "sessions_per_week": data.get("sessions_per_week", current_profile.sessions_per_week),
        "goal": Goal(data.get("goal", current_profile.goal.value)),
        "injuries": data.get("injuries", current_profile.injuries),
        "weight_kg": data.get("weight_kg", current_profile.weight_kg),
        "height_cm": data.get("height_cm", current_profile.height_cm),
    })

    return updated