"""Repository layer — abstracts all database access.

Domain code never touches SQLAlchemy directly.
To switch from SQLite to PostgreSQL, only this layer + engine config changes.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import UserRow, ProgramRow, ConversationRow, SessionLogRow
from app.models.domain import (
    UserProfile, Program, Conversation, ChatMessage, SessionContext,
    Level, Goal, Equipment,
)


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[UserProfile]:
        stmt = select(UserRow).where(UserRow.telegram_id == telegram_id)
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def get_by_id(self, user_id: str) -> Optional[UserProfile]:
        stmt = select(UserRow).where(UserRow.id == user_id)
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def create(self, profile: UserProfile) -> UserProfile:
        row = UserRow(
            id=profile.id,
            telegram_id=profile.telegram_id,
            name=profile.name,
            level=profile.level.value,
            sessions_per_week=profile.sessions_per_week,
            goal=profile.goal.value,
            available_equipment=[e.value for e in profile.available_equipment],
            injuries=profile.injuries,
            weight_kg=profile.weight_kg,
            height_cm=profile.height_cm,
            created_at=profile.created_at,
        )
        self.db.add(row)
        await self.db.flush()
        return profile

    async def update_profile(self, profile: UserProfile) -> UserProfile:
        stmt = (
            update(UserRow)
            .where(UserRow.id == profile.id)
            .values(
                name=profile.name,
                level=profile.level.value,
                sessions_per_week=profile.sessions_per_week,
                goal=profile.goal.value,
                available_equipment=[e.value for e in profile.available_equipment],
                injuries=profile.injuries,
                weight_kg=profile.weight_kg,
                height_cm=profile.height_cm,
            )
        )
        await self.db.execute(stmt)
        return profile

    @staticmethod
    def _to_domain(row: UserRow) -> UserProfile:
        return UserProfile(
            id=row.id,
            telegram_id=row.telegram_id,
            name=row.name or "",
            level=Level(row.level),
            sessions_per_week=row.sessions_per_week,
            goal=Goal(row.goal),
            available_equipment=[Equipment(e) for e in (row.available_equipment or [])],
            injuries=row.injuries or [],
            weight_kg=row.weight_kg,
            height_cm=row.height_cm,
            created_at=row.created_at,
        )


class ProgramRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active(self, user_id: str) -> Optional[Program]:
        stmt = (
            select(ProgramRow)
            .where(ProgramRow.user_id == user_id, ProgramRow.is_active == 1)
            .order_by(ProgramRow.created_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()
        if not row:
            return None
        return Program.model_validate(row.data)

    async def save(self, program: Program):
        # Deactivate previous programs
        stmt = (
            update(ProgramRow)
            .where(ProgramRow.user_id == program.user_id, ProgramRow.is_active == 1)
            .values(is_active=0)
        )
        await self.db.execute(stmt)

        row = ProgramRow(
            id=program.id,
            user_id=program.user_id,
            data=program.model_dump(mode="json"),
            created_at=program.created_at,
            is_active=1,
        )
        self.db.add(row)
        await self.db.flush()


class ConversationRepository:
    MAX_HISTORY = 50  # keep last N messages for context window management

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(self, user_id: str) -> Conversation:
        stmt = select(ConversationRow).where(ConversationRow.user_id == user_id)
        result = await self.db.execute(stmt)
        row = result.scalar_one_or_none()

        if row:
            messages = [ChatMessage(**m) for m in (row.messages or [])]
            ctx = SessionContext(**row.session_context) if row.session_context else None
            return Conversation(user_id=user_id, messages=messages, session_context=ctx)

        conv = Conversation(user_id=user_id)
        new_row = ConversationRow(
            id=str(uuid.uuid4()),
            user_id=user_id,
            messages=[],
            session_context=None,
        )
        self.db.add(new_row)
        await self.db.flush()
        return conv

    async def append_message(self, user_id: str, message: ChatMessage):
        conv = await self.get_or_create(user_id)
        conv.messages.append(message)

        # Trim to keep context window manageable
        trimmed = conv.messages[-self.MAX_HISTORY:]

        stmt = (
            update(ConversationRow)
            .where(ConversationRow.user_id == user_id)
            .values(
                messages=[m.model_dump(mode="json") for m in trimmed],
                updated_at=datetime.utcnow(),
            )
        )
        await self.db.execute(stmt)

    async def update_session_context(self, user_id: str, ctx: SessionContext):
        stmt = (
            update(ConversationRow)
            .where(ConversationRow.user_id == user_id)
            .values(session_context=ctx.model_dump(mode="json"))
        )
        await self.db.execute(stmt)

    async def clear(self, user_id: str):
        stmt = (
            update(ConversationRow)
            .where(ConversationRow.user_id == user_id)
            .values(messages=[], session_context=None, updated_at=datetime.utcnow())
        )
        await self.db.execute(stmt)


class SessionLogRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_session(
        self,
        user_id: str,
        week_number: int,
        session_label: str,
        exercises: list[dict],
        fatigue_score: Optional[int] = None,
        feedback: Optional[str] = None,
    ):
        row = SessionLogRow(
            id=str(uuid.uuid4()),
            user_id=user_id,
            week_number=week_number,
            session_label=session_label,
            exercises_completed=exercises,
            fatigue_score=fatigue_score,
            feedback=feedback,
        )
        self.db.add(row)
        await self.db.flush()

    async def get_recent(self, user_id: str, limit: int = 10) -> list[dict]:
        stmt = (
            select(SessionLogRow)
            .where(SessionLogRow.user_id == user_id)
            .order_by(SessionLogRow.logged_at.desc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        rows = result.scalars().all()
        return [
            {
                "week": r.week_number,
                "session": r.session_label,
                "exercises": r.exercises_completed,
                "fatigue": r.fatigue_score,
                "feedback": r.feedback,
                "date": r.logged_at.isoformat(),
            }
            for r in rows
        ]
