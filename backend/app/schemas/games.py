from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import AIMode, Difficulty


class GameCreate(BaseModel):
    user_id: int = 1
    player_color: str = Field("white", pattern="^(white|black)$")
    ai_mode: AIMode = "hybrid"
    difficulty: Difficulty = "medium"
    moves: list[str] = Field(..., description="UCI moves from the standard start position")
    result: Optional[str] = Field(None, pattern=r"^(1-0|0-1|1/2-1/2|\*)$", description="Needed only if the game did not end on the board (resign / draw)")
    termination: Optional[str] = Field(None, description="resignation, draw_agreement, timeout, ...")
    duration_seconds: int = 0


class MoveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ply: int
    san: str
    uci: str
    fen_after: str


class GameSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    player_color: str
    ai_mode: str
    difficulty: str
    num_plies: int
    duration_seconds: int
    created_at: datetime
    result: Optional[str] = None
    termination: Optional[str] = None
    user_outcome: Optional[str] = None


class GameDetail(GameSummary):
    pgn: str
    final_fen: str
    moves: list[MoveOut]


class ReviewMove(BaseModel):
    ply: int
    san: str
    color: str
    classification: str
    best_san: Optional[str]
    eval_before_cp_white: int
    eval_after_cp_white: int
    win_pct_loss: float


class GameReview(BaseModel):
    game_id: int
    depth: int
    white_accuracy: float
    black_accuracy: float
    counts: dict[str, dict[str, int]]
    evaluations: list[dict]
    moves: list[ReviewMove]
    summary: str
    disclaimer: str
