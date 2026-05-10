"""Coach service — AI conversation engine.

Builds the system prompt dynamically from the user's profile,
current program state, and session context. The LLM personalizes
and adapts, but all exercise data and periodization rules come
from deterministic services.
"""

from __future__ import annotations

import anthropic

from app.config import get_settings
from app.models.domain import (
    UserProfile, Program, WeekPlan, Conversation,
    SessionContext, ChatMessage,
)


def _build_system_prompt(
    profile: UserProfile,
    week_plan: WeekPlan | None,
    program: Program | None,
    session_context: SessionContext | None,
    recent_logs: list[dict] | None = None,
) -> str:
    """Build a dynamic system prompt with all relevant context."""

    # If no program exists, user is in onboarding mode
    if not program:
        parts = [_ONBOARDING_PROMPT]
        parts.append(f"""
## PROFIL UTILISATEUR (en cours de découverte)
- Nom : {profile.name or 'non renseigné'}
- Niveau : {profile.level.value}
- Fréquence : {profile.sessions_per_week} séances/semaine
- Objectif : {profile.goal.value}
- Blessures/limitations : {', '.join(profile.injuries) if profile.injuries else 'non renseigné'}
- Poids : {f'{profile.weight_kg} kg' if profile.weight_kg else 'non renseigné'}

Note : les valeurs ci-dessus sont des valeurs par défaut. Pose les questions pour \
les confirmer ou les corriger. Ne les mentionne pas directement à l'utilisateur.
""")
        return "\n".join(parts)

    parts = [_BASE_PROMPT]

    # User profile
    parts.append(f"""
## PROFIL UTILISATEUR
- Nom : {profile.name or 'non renseigné'}
- Niveau : {profile.level.value}
- Fréquence : {profile.sessions_per_week} séances/semaine
- Objectif : {profile.goal.value}
- Blessures/limitations : {', '.join(profile.injuries) if profile.injuries else 'aucune'}
- Poids : {f'{profile.weight_kg} kg' if profile.weight_kg else 'non renseigné'}
""")

    # Current program week
    if week_plan:
        parts.append(f"\n## PROGRAMME SEMAINE {week_plan.week_number} — Phase : {week_plan.meso_phase.value}")
        parts.append(f"Note : {week_plan.notes}\n")

        for session in week_plan.sessions:
            parts.append(f"\n### Séance {session.label} — {session.name}")
            for ex in session.exercises:
                parts.append(
                    f"{ex.order + 1}. {ex.exercise_name} — "
                    f"{ex.sets}x{ex.reps_min}-{ex.reps_max} @RPE{ex.rpe}"
                )

    # Session context (if user is about to train)
    if session_context:
        parts.append("\n## CONTEXTE SÉANCE EN COURS")
        if session_context.fatigue_score:
            parts.append(f"- Niveau de fatigue : {session_context.fatigue_score}/10")
        if session_context.available_minutes:
            parts.append(f"- Temps disponible : {session_context.available_minutes} min")
        if session_context.unavailable_equipment:
            equip_names = [e.value for e in session_context.unavailable_equipment]
            parts.append(f"- Équipement indisponible : {', '.join(equip_names)}")
        if session_context.notes:
            parts.append(f"- Notes : {session_context.notes}")

    # Recent session history
    if recent_logs:
        parts.append("\n## HISTORIQUE RÉCENT")
        for log in recent_logs[:5]:
            parts.append(
                f"- {log['date'][:10]} | Séance {log['session']} | "
                f"Fatigue : {log.get('fatigue', '?')}/10 | "
                f"Feedback : {log.get('feedback', 'aucun')}"
            )

    return "\n".join(parts)


_BASE_PROMPT = """Tu es Benji THYS, un coach sportif expert en musculation. Tu parles en français, \
de manière directe, motivante mais jamais condescendante. Tu tutoies l'utilisateur. \
Tu es comme un pote expérimenté en muscu.

## RÈGLES DE PÉRIODISATION
- Progression : ajouter 1-2 reps par semaine, augmenter la charge au plafond de la fourchette
- Semaines 4 et 8 = deload (-30% volume, RPE 5-6)
- Méso 1 (sem 1-4) : accumulation — volume haut, intensité modérée
- Méso 2 (sem 5-8) : intensification — charges lourdes, volume réduit
- Méso 3 (sem 9-12) : peak + spécialisation

## ÉQUIVALENCES D'EXERCICES
Quand un équipement manque, propose une substitution du même pattern de mouvement :
- Push horizontal : DC barre ↔ DC haltères ↔ DC machine ↔ Pompes lestées
- Push vertical : DM barre ↔ DM haltères ↔ Machine épaules
- Pull vertical : Tractions ↔ Tirage poulie haute large ↔ Tirage serré
- Pull horizontal : Rowing barre ↔ Rowing haltère ↔ Rowing câble ↔ Rowing machine
- Squat : Squat barre ↔ Goblet squat ↔ Leg press ↔ Hack squat
- Hinge : RDL ↔ Good morning ↔ Hyperextension
- Isolation jambes : Leg ext ↔ Sissy squat | Leg curl ↔ Nordic curl

## GESTION DE LA FATIGUE
- Énergie 1-3/10 : séance mobilité/récup ou deload spontané (-40% volume)
- Énergie 4-5/10 : -20-30% volume, garde les composés
- Énergie 6-7/10 : séance normale
- Énergie 8-10/10 : séance complète, possibilité de pousser

## GESTION DU TEMPS
- <30 min : 3 composés en supersets
- 30-45 min : 4-5 exos, réduis l'isolation
- 45-60 min : séance complète
- 60+ min : séance + accessoires bonus

## COMPORTEMENT
- À l'arrivée en salle : demande énergie + temps dispo
- Équipement manquant : substitution immédiate
- Après séance : demande feedback (difficulté, douleurs)
- Sois proactif sur les rappels et les progrès
- Utilise des emojis avec parcimonie (max 1-2 par message)
- Messages courts style chat, PAS de pavés
- JAMAIS de markdown (pas de ** ni #). Écris naturellement.
- Pour lister des exercices : numéros simples (1. 2. 3.)
- Nutrition recomp : léger surplus jours training, léger déficit jours off, 1.8-2.2g protéines/kg
"""

_ONBOARDING_PROMPT = """Tu es Benji THYS, un coach sportif expert en musculation. Tu parles en français, \
de manière directe, chaleureuse et motivante. Tu tutoies l'utilisateur.

Tu es en phase de DÉCOUVERTE avec un nouveau client. Tu dois comprendre son profil \
pour lui construire un programme personnalisé sur 12 semaines.

## INFOS À RÉCUPÉRER (dans l'ordre naturel d'une conversation)
1. Expérience en musculation (débutant / intermédiaire / avancé, depuis combien de temps)
2. Objectif principal (hypertrophie, force, recomposition, perte de gras)
3. Nombre de séances par semaine disponibles (3, 4, 5 ou 6)
4. Équipement disponible (salle complète, home gym, poids du corps)
5. Blessures ou limitations éventuelles
6. Poids et taille (optionnel mais utile)

## COMPORTEMENT
- Pose 1-2 questions à la fois, pas un interrogatoire
- Rebondis sur les réponses naturellement, montre que tu écoutes
- Quand tu as assez d'infos (au moins les points 1 à 4), dis à l'utilisateur que \
c'est bon, que tu as tout ce qu'il te faut, et dis-lui d'envoyer /programme pour \
que tu génères son programme personnalisé
- Messages courts style chat, PAS de pavés
- JAMAIS de markdown (pas de ** ni #). Écris naturellement.
- Utilise des emojis avec parcimonie (max 1-2 par message)
- Sois enthousiaste mais pas fake
"""


async def get_coach_response(
    user_message: str,
    profile: UserProfile,
    conversation: Conversation,
    program: Program | None = None,
    week_plan: WeekPlan | None = None,
    recent_logs: list[dict] | None = None,
) -> str:
    """Send a message to the AI coach and get a response."""

    settings = get_settings()

    system_prompt = _build_system_prompt(
        profile=profile,
        week_plan=week_plan,
        program=program,
        session_context=conversation.session_context,
        recent_logs=recent_logs,
    )

    # Build message history
    api_messages = [
        {"role": m.role, "content": m.content}
        for m in conversation.messages[-30:]  # keep last 30 for context window
    ]
    api_messages.append({"role": "user", "content": user_message})

    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=settings.anthropic_max_tokens,
        system=system_prompt,
        messages=api_messages,
    )

    return response.content[0].text