from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Game
from app.schemas.games import GameCreate, GameDetail, GameReview, GameSummary
from app.services import game_service as gs

router = APIRouter(prefix="/games", tags=["games"])


@router.post("", response_model=GameSummary, status_code=201)
def create_game(body: GameCreate, db: Session = Depends(get_db)):
    return gs.summary_dict(gs.save_game(db, body))


@router.get("", response_model=list[GameSummary])
def list_games(user_id: Optional[int] = None, limit: int = Query(50, ge=1, le=500), offset: int = 0, db: Session = Depends(get_db)):
    q = select(Game).order_by(Game.created_at.desc(), Game.id.desc()).limit(limit).offset(offset)
    if user_id is not None:
        q = q.where(Game.user_id == user_id)
    return [gs.summary_dict(g) for g in db.scalars(q)]


@router.get("/{game_id}", response_model=GameDetail)
def get_game(game_id: int, db: Session = Depends(get_db)):
    g = gs.get_game(db, game_id)
    return {**gs.summary_dict(g), "pgn": g.pgn, "final_fen": g.final_fen, "moves": g.moves}


@router.get("/{game_id}/review", response_model=GameReview)
def review(game_id: int, depth: Optional[int] = Query(None, ge=1, le=24), refresh: bool = False, db: Session = Depends(get_db)):
    return gs.get_review(db, gs.get_game(db, game_id), depth, refresh)


@router.get("/{game_id}/export", response_class=PlainTextResponse)
def export(game_id: int, db: Session = Depends(get_db)):
    g = gs.get_game(db, game_id)
    return PlainTextResponse(g.pgn, headers={"Content-Disposition": f'attachment; filename="chessmind_game_{g.id}.pgn"'})
