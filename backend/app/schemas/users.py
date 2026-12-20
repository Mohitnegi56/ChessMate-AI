from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    created_at: datetime


class StatsOut(BaseModel):
    user_id: int
    games_played: int
    wins: int
    losses: int
    draws: int
    win_rate: float
    by_mode: dict[str, dict[str, int]]
