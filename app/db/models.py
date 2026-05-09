"""SQLAlchemy ORM models.

These are persistence models, separate from domain models.
The repository layer handles mapping between the two.
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, Text
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()


class UserRow(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    telegram_id = Column(Integer, unique=True, index=True, nullable=True)
    name = Column(String, default="")
    level = Column(String, default="intermediate")
    sessions_per_week = Column(Integer, default=3)
    goal = Column(String, default="recomposition")
    available_equipment = Column(JSON, default=list)
    injuries = Column(JSON, default=list)
    weight_kg = Column(Float, nullable=True)
    height_cm = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ProgramRow(Base):
    __tablename__ = "programs"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    data = Column(JSON)  # serialized Program
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Integer, default=1)


class ConversationRow(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    messages = Column(JSON, default=list)
    session_context = Column(JSON, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow)


class SessionLogRow(Base):
    __tablename__ = "session_logs"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    week_number = Column(Integer)
    session_label = Column(String)
    exercises_completed = Column(JSON, default=list)
    fatigue_score = Column(Integer, nullable=True)
    feedback = Column(Text, nullable=True)
    logged_at = Column(DateTime, default=datetime.utcnow)
