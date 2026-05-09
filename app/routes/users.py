"""User and program management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.engine import get_db
from app.db.repository import UserRepository, ProgramRepository
from app.models.domain import UserProfile, Goal, Level, Equipment
from app.services.periodization import generate_program

router = APIRouter(prefix="/api/users", tags=["users"])


class CreateUserRequest(BaseModel):
    name: str = ""
    level: Level = Level.INTERMEDIATE
    sessions_per_week: int = 3
    goal: Goal = Goal.RECOMPOSITION
    weight_kg: Optional[float] = None
    height_cm: Optional[int] = None


class UserResponse(BaseModel):
    id: str
    name: str
    level: str
    sessions_per_week: int
    goal: str


@router.post("/", response_model=UserResponse)
async def create_user(req: CreateUserRequest, db: AsyncSession = Depends(get_db)):
    """Create a new user and generate their program."""
    user_repo = UserRepository(db)
    program_repo = ProgramRepository(db)

    profile = UserProfile(
        name=req.name,
        level=req.level,
        sessions_per_week=req.sessions_per_week,
        goal=req.goal,
        weight_kg=req.weight_kg,
        height_cm=req.height_cm,
        available_equipment=list(Equipment),
    )
    await user_repo.create(profile)

    program = generate_program(profile)
    await program_repo.save(program)

    return UserResponse(
        id=profile.id,
        name=profile.name,
        level=profile.level.value,
        sessions_per_week=profile.sessions_per_week,
        goal=profile.goal.value,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get user profile."""
    user_repo = UserRepository(db)
    profile = await user_repo.get_by_id(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse(
        id=profile.id,
        name=profile.name,
        level=profile.level.value,
        sessions_per_week=profile.sessions_per_week,
        goal=profile.goal.value,
    )


@router.get("/{user_id}/program")
async def get_program(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get active program for a user."""
    program_repo = ProgramRepository(db)
    program = await program_repo.get_active(user_id)
    if not program:
        raise HTTPException(status_code=404, detail="No active program")

    return program.model_dump(mode="json")
