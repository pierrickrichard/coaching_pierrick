"""Email service — sends the generated program via Gmail SMTP.

Uses Gmail App Passwords (not regular password).
To set up:
1. Go to myaccount.google.com → Security → 2-Step Verification (enable it)
2. Then go to App Passwords → create one for "Mail"
3. Use that 16-char password as GMAIL_APP_PASSWORD in .env
"""

from __future__ import annotations

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import get_settings
from app.models.domain import Program, UserProfile, WeekPlan

logger = logging.getLogger(__name__)

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587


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


def _format_program_text(profile: UserProfile, program: Program) -> str:
    """Format the program as plain text fallback."""

    lines = [
        f"PROGRAMME IRON COACH",
        f"Athlète : {profile.name}",
        f"Niveau : {profile.level.value}",
        f"Objectif : {profile.goal.value}",
        f"Fréquence : {profile.sessions_per_week} séances/semaine",
        "",
    ]

    for week in program.weeks:
        lines.append(f"{'='*50}")
        lines.append(f"SEMAINE {week.week_number} — {week.meso_phase.value.upper()}")
        lines.append(week.notes)
        lines.append("")

        for session in week.sessions:
            lines.append(f"  Séance {session.label} — {session.name}")
            for ex in session.exercises:
                lines.append(
                    f"    {ex.order + 1}. {ex.exercise_name} — "
                    f"{ex.sets}x{ex.reps_min}-{ex.reps_max} @RPE{ex.rpe} "
                    f"(repos {ex.rest_seconds}s)"
                )
            lines.append("")

    return "\n".join(lines)


async def send_program_email(
    profile: UserProfile,
    program: Program,
    recipient_email: str | None = None,
) -> bool:
    """Send the full program to the specified email address.

    Returns True if sent successfully, False otherwise.
    """
    settings = get_settings()

    if not settings.gmail_address or not settings.gmail_app_password:
        logger.warning("Gmail credentials not configured — skipping email")
        return False

    to_email = recipient_email or settings.coach_email_recipient
    if not to_email:
        logger.warning("No recipient email configured")
        return False

    # Build email
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Programme IRON Coach — {profile.name} — 12 semaines"
    msg["From"] = f"Benji THYS Coach <{settings.gmail_address}>"
    msg["To"] = to_email

    text_body = _format_program_text(profile, program)
    html_body = _format_program_html(profile, program)

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT) as server:
            server.starttls()
            server.login(settings.gmail_address, settings.gmail_app_password)
            server.send_message(msg)

        logger.info("Program email sent to %s for user %s", to_email, profile.name)
        return True

    except Exception as e:
        logger.exception("Failed to send program email: %s", e)
        return False