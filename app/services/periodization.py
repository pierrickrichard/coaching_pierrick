"""Periodization engine — deterministic program generation.

This service generates structured training programs based on
evidence-based periodization principles. The LLM never invents
exercises or sets/reps — it only orchestrates and personalizes
what this engine produces.
"""

from app.models.domain import (
    Program, WeekPlan, SessionTemplate, PrescribedExercise,
    UserProfile, Goal, Level, MesoPhase,
)
from app.services.exercise_db import exercise_catalog
import uuid


# ── RPE / volume tables per phase ────────────────────────────────────────────

_PHASE_CONFIG = {
    MesoPhase.ACCUMULATION: {"rpe_base": 7.0, "sets_modifier": 1.0, "rep_range": (8, 12)},
    MesoPhase.INTENSIFICATION: {"rpe_base": 8.0, "sets_modifier": 0.85, "rep_range": (5, 8)},
    MesoPhase.PEAK: {"rpe_base": 8.5, "sets_modifier": 0.75, "rep_range": (3, 6)},
    MesoPhase.DELOAD: {"rpe_base": 5.5, "sets_modifier": 0.6, "rep_range": (8, 12)},
}

_GOAL_ADJUSTMENTS = {
    Goal.HYPERTROPHY: {"volume_mult": 1.15, "rep_bias": 2},
    Goal.STRENGTH: {"volume_mult": 0.9, "rep_bias": -2},
    Goal.RECOMPOSITION: {"volume_mult": 1.0, "rep_bias": 0},
    Goal.FAT_LOSS: {"volume_mult": 0.85, "rep_bias": 2},
}


# ── Session templates (3 sessions/week PPL-style) ────────────────────────────

_SESSION_TEMPLATES_3 = [
    {
        "label": "A",
        "name": "Push + Quadriceps",
        "exercises": [
            {"id": "bench_db", "sets": 4, "compound": True},
            {"id": "incline_bb", "sets": 3, "compound": True},
            {"id": "squat_bb", "sets": 4, "compound": True},
            {"id": "leg_ext", "sets": 3, "compound": False},
            {"id": "lateral_raise", "sets": 4, "compound": False},
            {"id": "dips", "sets": 3, "compound": True},
        ],
    },
    {
        "label": "B",
        "name": "Pull + Ischio-jambiers",
        "exercises": [
            {"id": "pullup", "sets": 4, "compound": True},
            {"id": "row_bb", "sets": 4, "compound": True},
            {"id": "rdl", "sets": 4, "compound": True},
            {"id": "leg_curl", "sets": 3, "compound": False},
            {"id": "curl_ez", "sets": 3, "compound": False},
            {"id": "face_pull", "sets": 3, "compound": False},
        ],
    },
    {
        "label": "C",
        "name": "Full Body + Points faibles",
        "exercises": [
            {"id": "bulgarian_split", "sets": 3, "compound": True},
            {"id": "ohp_bb", "sets": 4, "compound": True},
            {"id": "row_db", "sets": 3, "compound": True},
            {"id": "hip_thrust", "sets": 3, "compound": True},
            {"id": "curl_incline", "sets": 3, "compound": False},
            {"id": "tri_pushdown", "sets": 3, "compound": False},
        ],
    },
]


def _get_phase_for_week(week: int) -> MesoPhase:
    """Map week number (1-12) to mesocycle phase."""
    if week == 4 or week == 8:
        return MesoPhase.DELOAD
    if week <= 4:
        return MesoPhase.ACCUMULATION
    if week <= 8:
        return MesoPhase.INTENSIFICATION
    return MesoPhase.PEAK


def _build_session(
    template: dict,
    phase: MesoPhase,
    goal: Goal,
) -> SessionTemplate:
    """Build a session from a template, applying phase and goal modifiers."""
    phase_cfg = _PHASE_CONFIG[phase]
    goal_adj = _GOAL_ADJUSTMENTS[goal]

    exercises = []
    for i, ex_spec in enumerate(template["exercises"]):
        ex = exercise_catalog.get(ex_spec["id"])
        if not ex:
            continue

        base_sets = ex_spec["sets"]
        adjusted_sets = max(2, round(base_sets * phase_cfg["sets_modifier"] * goal_adj["volume_mult"]))

        if ex_spec["compound"]:
            reps_min = phase_cfg["rep_range"][0]
            reps_max = phase_cfg["rep_range"][1]
            rpe = phase_cfg["rpe_base"]
            rest = 150 if phase == MesoPhase.ACCUMULATION else 180
        else:
            reps_min = phase_cfg["rep_range"][0] + 4
            reps_max = phase_cfg["rep_range"][1] + 4
            rpe = min(phase_cfg["rpe_base"] + 0.5, 9.5)
            rest = 90

        reps_min = max(3, reps_min + goal_adj["rep_bias"])
        reps_max = max(reps_min + 1, reps_max + goal_adj["rep_bias"])

        exercises.append(PrescribedExercise(
            exercise_id=ex.id,
            exercise_name=ex.name,
            sets=adjusted_sets,
            reps_min=reps_min,
            reps_max=reps_max,
            rpe=rpe,
            rest_seconds=rest,
            order=i,
        ))

    return SessionTemplate(
        label=template["label"],
        name=template["name"],
        exercises=exercises,
    )


def generate_program(profile: UserProfile) -> Program:
    """Generate a full 12-week program based on user profile."""

    # Select session templates based on frequency
    if profile.sessions_per_week == 3:
        templates = _SESSION_TEMPLATES_3
    else:
        # For now, default to 3 sessions. Extend later for 4-6.
        templates = _SESSION_TEMPLATES_3

    weeks = []
    for week_num in range(1, 13):
        phase = _get_phase_for_week(week_num)
        sessions = [_build_session(t, phase, profile.goal) for t in templates]
        weeks.append(WeekPlan(
            week_number=week_num,
            meso_phase=phase,
            sessions=sessions,
            notes=_week_notes(week_num, phase),
        ))

    return Program(
        id=str(uuid.uuid4()),
        user_id=profile.id,
        weeks=weeks,
        goal=profile.goal,
        level=profile.level,
        sessions_per_week=profile.sessions_per_week,
    )


def _week_notes(week: int, phase: MesoPhase) -> str:
    if phase == MesoPhase.DELOAD:
        return "Semaine de deload — charges légères, focus récupération et mobilité."
    if phase == MesoPhase.ACCUMULATION:
        return f"Semaine {week} — Accumulation : volume modéré-haut, monte en reps avant d'ajouter du poids."
    if phase == MesoPhase.INTENSIFICATION:
        return f"Semaine {week} — Intensification : charges plus lourdes, séries plus courtes."
    return f"Semaine {week} — Peak : pousse les intensités, prépare le test de maxes."


def get_current_week_plan(program: Program, week_number: int) -> WeekPlan | None:
    """Get the plan for a specific week."""
    for week in program.weeks:
        if week.week_number == week_number:
            return week
    return None


def get_session_for_label(week_plan: WeekPlan, label: str) -> SessionTemplate | None:
    """Get a session by its label (A, B, C)."""
    for session in week_plan.sessions:
        if session.label.upper() == label.upper():
            return session
    return None
