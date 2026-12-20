from typing import Literal, Optional

from pydantic import BaseModel, Field

AIMode = Literal["neural", "stockfish", "hybrid"]
Difficulty = Literal["beginner", "easy", "medium", "hard", "expert"]


class FenIn(BaseModel):
    fen: str = Field(..., examples=["rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"])


class MoveIn(FenIn):
    uci: str = Field(..., examples=["e2e4"])


class PredictIn(FenIn):
    mode: AIMode = "hybrid"
    difficulty: Difficulty = "medium"
    allow_fallback: bool = False
    # optional per-request overrides of the difficulty preset
    depth: Optional[int] = Field(None, ge=1, le=30)
    movetime: Optional[float] = Field(None, gt=0, le=30)
    hybrid_neural_weight: Optional[float] = Field(None, ge=0, le=1)


class AnalyzeIn(FenIn):
    depth: int = Field(14, ge=1, le=26)
    multipv: int = Field(3, ge=1, le=8)


class CandidatesIn(FenIn):
    top_k: int = Field(5, ge=1, le=20)
