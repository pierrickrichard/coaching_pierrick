"""Domain models for the IRON Coach application.

These are pure business objects, decoupled from the database layer.
They represent the core concepts of the training domain.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


# ── Enums ────────────────────────────────────────────────────────────────────


class MuscleGroup(str, Enum):
    CHEST = "chest"
    BACK = "back"
    SHOULDERS = "shoulders"
    QUADS = "quads"
    HAMSTRINGS = "hamstrings"
    GLUTES = "glutes"
    BICEPS = "biceps"
    TRICEPS = "triceps"
    CORE = "core"
    REAR_DELTS = "rear_delts"


class MovementPattern(str, Enum):
    PUSH_HORIZONTAL = "push_horizontal"
    PUSH_VERTICAL = "push_vertical"
    PULL_HORIZONTAL = "pull_horizontal"
    PULL_VERTICAL = "pull_vertical"
    SQUAT = "squat"
    HINGE = "hinge"
    ISOLATION_ARMS = "isolation_arms"
    ISOLATION_LEGS = "isolation_legs"
    ISOLATION_SHOULDERS = "isolation_shoulders"


class Equipment(str, Enum):
    BARBELL = "barbell"
    DUMBBELL = "dumbbell"
    CABLE = "cable"
    MACHINE = "machine"
    BODYWEIGHT = "bodyweight"
    BAND = "band"
    BENCH = "bench"


class Goal(str, Enum):
    HYPERTROPHY = "hypertrophy"
    STRENGTH = "strength"
    RECOMPOSITION = "recomposition"
    FAT_LOSS = "fat_loss"


class Level(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class MesoPhase(str, Enum):
    ACCUMULATION = "accumulation"
    INTENSIFICATION = "intensification"
    PEAK = "peak"
    DELOAD = "deload"


# ── Exercise catalog ─────────────────────────────────────────────────────────


class Exercise(BaseModel):
    """A single exercise from the catalog."""

    id: str
    name: str
    muscle_primary: MuscleGroup
    muscle_secondary: list[MuscleGroup] = []
    pattern: MovementPattern
    equipment: list[Equipment]
    difficulty: int = Field(ge=1, le=5)
    equivalence_group: str  # exercises with same group can substitute each other


# ── Program structure ────────────────────────────────────────────────────────


class PrescribedExercise(BaseModel):
    """One exercise within a session, with programming parameters."""

    exercise_id: str
    exercise_name: str
    sets: int
    reps_min: int
    reps_max: int
    rpe: float = Field(ge=1, le=10)
    rest_seconds: int = 120
    notes: str = ""
    order: int = 0


class SessionTemplate(BaseModel):
    """A planned session (e.g., Push day)."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    label: str  # "A", "B", "C"
    name: str  # "Push + Quadriceps"
    exercises: list[PrescribedExercise]


class WeekPlan(BaseModel):
    """One week of training."""

    week_number: int
    meso_phase: MesoPhase
    sessions: list[SessionTemplate]
    notes: str = ""


class Program(BaseModel):
    """A full mesocycle program."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    weeks: list[WeekPlan]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    goal: Goal
    level: Level
    sessions_per_week: int


# ── User ─────────────────────────────────────────────────────────────────────


class UserProfile(BaseModel):
    """User profile and preferences."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    telegram_id: Optional[int] = None
    name: str = ""
    level: Level = Level.INTERMEDIATE
    sessions_per_week: int = 3
    goal: Goal = Goal.RECOMPOSITION
    available_equipment: list[Equipment] = list(Equipment)
    injuries: list[str] = []
    weight_kg: Optional[float] = None
    height_cm: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ── Session adjustments (real-time) ──────────────────────────────────────────


class SessionContext(BaseModel):
    """Context provided by the user before/during a session."""

    fatigue_score: Optional[int] = Field(None, ge=1, le=10)
    available_minutes: Optional[int] = None
    unavailable_equipment: list[Equipment] = []
    notes: str = ""


# ── Chat ─────────────────────────────────────────────────────────────────────


class ChatMessage(BaseModel):
    """A single message in a conversation."""

    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Conversation(BaseModel):
    """A conversation thread with a user."""

    user_id: str
    messages: list[ChatMessage] = []
    session_context: Optional[SessionContext] = None
