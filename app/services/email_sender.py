"""Email service — sends the generated program via Resend HTTP API.

Uses Resend instead of SMTP to avoid cloud provider port blocking.
Free tier: 100 emails/day — more than enough for a coaching app.
"""

from __future__ import annotations

import logging
import httpx

from app.config import get_settings
from app.models.domain import Program, UserProfile

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"


def _format_program_html(profile: UserProfile, program: Program) -> str:
    """Format the full 12-week program as an HTML email body."""

    goal_labels = {
        "hypertrophy": "Hypertrophie",
        "strength": "Force",
        "recomposition": "Recomposition",
        "fat_loss": "Perte de gras",
    }
    level_labels = {
        "beginner": "Débutant",
        "intermediate": "Intermédiaire",
        "advanced": "Avancé",
    }

    html_parts = [
        "<html><body>",
        "<h1 style='color:#e84530;'>Programme IRON Coach</h1>",
        f"<p><strong>Athlète :</strong> {profile.name}</p>",
        f"<p><strong>Niveau :</strong> {level_labels.get(profile.level.value, profile.level.value)}</p>",
        f"<p><strong>Objectif :</strong> {goal_labels.get(profile.goal.value, profile.goal.value)}</p>",
        f"<p><strong>Fréquence :</strong> {profile.sessions_per_week} séances/semaine</p>",
    ]

    if profile.injuries:
        html_parts.append(f"<p><strong>Blessures :</strong> {', '.join(profile.injuries)}</p>")

    html_parts.append("<hr>")

    for week in program.weeks:
        phase_label = week.meso_phase.value.capitalize()
        html_parts.append(
            f"<h2 style='color:#333;'>Semaine {week.week_number} — {phase_label}</h2>"
        )
        html_parts.append(f"<p style='color:#666;font-style:italic;'>{week.notes}</p>")

        for session in week.sessions:
            html_parts.append(
                f"<h3 style='color:#e84530;'>Séance {session.label} — {session.name}</h3>"
            )
            html_parts.append("<table style='border-collapse:collapse;width:100%;'>")
            html_parts.append(
                "<tr style='background:#f5f5f5;'>"
                "<th style='padding:6px;text-align:left;border:1px solid #ddd;'>#</th>"
                "<th style='padding:6px;text-align:left;border:1px solid #ddd;'>Exercice</th>"
                "<th style='padding:6px;text-align:center;border:1px solid #ddd;'>Séries x Reps</th>"
                "<th style='padding:6px;text-align:center;border:1px solid #ddd;'>RPE</th>"
                "<th style='padding:6px;text-align:center;border:1px solid #ddd;'>Repos</th>"
                "</tr>"
            )

            for ex in session.exercises:
                html_parts.append(
                    f"<tr>"
                    f"<td style='padding:6px;border:1px solid #ddd;'>{ex.order + 1}</td>"
                    f"<td style='padding:6px;border:1px solid #ddd;'>{ex.exercise_name}</td>"
                    f"<td style='padding:6px;text-align:center;border:1px solid #ddd;'>"
                    f"{ex.sets}x{ex.reps_min}-{ex.reps_max}</td>"
                    f"<td style='padding:6px;text-align:center;border:1px solid #ddd;'>"
                    f"{ex.rpe}</td>"
                    f"<td style='padding:6px;text-align:center;border:1px solid #ddd;'>"
                    f"{ex.rest_seconds}s</td>"
                    f"</tr>"
                )

            html_parts.append("</table><br>")

    html_parts.append(
        "<p style='color:#888;font-size:12px;'>Généré par IRON Coach — "
        "coach IA par Benji THYS</p>"
    )
    html_parts.append("</body></html>")

    return "\n".join(html_parts)


async def send_program_email(
    profile: UserProfile,
    program: Program,
    recipient_email: str | None = None,
) -> bool:
    """Send the full program via Resend HTTP API."""
    settings = get_settings()

    if not settings.resend_api_key:
        logger.warning("Resend API key not configured — skipping email")
        return False

    to_email = recipient_email or settings.coach_email_recipient
    if not to_email:
        logger.warning("No recipient email configured")
        return False

    html_body = _format_program_html(profile, program)

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                RESEND_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": "IRON Coach <onboarding@resend.dev>",
                    "to": [to_email],
                    "subject": f"Programme IRON Coach — {profile.name} — 12 semaines",
                    "html": html_body,
                },
                timeout=30.0,
            )

        if response.status_code == 200:
            logger.info("Program email sent to %s for user %s", to_email, profile.name)
            return True
        else:
            logger.error("Resend API error %s: %s", response.status_code, response.text)
            return False

    except Exception as e:
        logger.exception("Failed to send program email: %s", e)
        return False