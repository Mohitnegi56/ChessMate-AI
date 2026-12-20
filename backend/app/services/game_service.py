"""Game persistence, statistics and review caching."""
from __future__ import annotations

import io
from typing import Optional

import chess
import chess.pgn
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import InvalidMove, NotFound
from app.models import Analysis, Game, GameResult, Move, User, UserStatistics
from app.schemas.games import GameCreate
from app.services import review_service


def ensure_default_user(db: Session) -> User:
    user = db.scalar(select(User).where(User.username == "player"))
    if not user:
        user = User(username="player", statistics=UserStatistics())
        db.add(user)
        db.commit()
    return user


def create_user(db: Session, username: str) -> User:
    if db.scalar(select(User).where(User.username == username)):
        raise InvalidMove(f"Username '{username}' already exists")
    user = User(username=username, statistics=UserStatistics())
    db.add(user)
    db.commit()
    return user


def _outcome_for_user(result: str, player_color: str) -> str:
    if result == "1/2-1/2":
        return "draw"
    if result == "*":
        return "unfinished"
    return "win" if (result == "1-0") == (player_color == "white") else "loss"


def save_game(db: Session, data: GameCreate) -> Game:
    user = db.get(User, data.user_id)
    if not user:
        raise NotFound(f"User {data.user_id} not found")
    board, rows = chess.Board(), []
    for i, uci in enumerate(data.moves):
        try:
            move = chess.Move.from_uci(uci)
        except ValueError as exc:
            raise InvalidMove(f"Move {i + 1} '{uci}' is not valid UCI") from exc
        if move not in board.legal_moves:
            raise InvalidMove(f"Move {i + 1} '{uci}' is illegal in the recorded position")
        san = board.san(move)
        board.push(move)
        rows.append(Move(ply=i + 1, san=san, uci=uci, fen_after=board.fen()))

    outcome = board.outcome(claim_draw=True)
    if outcome:
        result, termination = outcome.result(), outcome.termination.name.lower()
    else:
        result, termination = data.result or "*", data.termination or "unfinished"

    pgn_game = chess.pgn.Game.from_board(board)
    pgn_game.headers.update({"Event": "ChessMind AI game", "White": user.username if data.player_color == "white" else f"ChessMind {data.ai_mode}/{data.difficulty}",
                             "Black": user.username if data.player_color == "black" else f"ChessMind {data.ai_mode}/{data.difficulty}", "Result": result})
    pgn = str(pgn_game)

    game = Game(user_id=user.id, player_color=data.player_color, ai_mode=data.ai_mode, difficulty=data.difficulty, pgn=pgn,
                final_fen=board.fen(), num_plies=len(rows), duration_seconds=data.duration_seconds, moves=rows,
                result=GameResult(result=result, termination=termination, user_outcome=_outcome_for_user(result, data.player_color)))
    db.add(game)
    stats = user.statistics or UserStatistics(user_id=user.id)
    user.statistics = stats
    if game.result.user_outcome != "unfinished":
        stats.games_played += 1
        stats.wins += game.result.user_outcome == "win"
        stats.losses += game.result.user_outcome == "loss"
        stats.draws += game.result.user_outcome == "draw"
    db.commit()
    return game


def get_game(db: Session, game_id: int) -> Game:
    game = db.get(Game, game_id)
    if not game:
        raise NotFound(f"Game {game_id} not found")
    return game


def summary_dict(g: Game) -> dict:
    return {"id": g.id, "user_id": g.user_id, "player_color": g.player_color, "ai_mode": g.ai_mode, "difficulty": g.difficulty,
            "num_plies": g.num_plies, "duration_seconds": g.duration_seconds, "created_at": g.created_at,
            "result": g.result.result if g.result else None, "termination": g.result.termination if g.result else None,
            "user_outcome": g.result.user_outcome if g.result else None}


def user_statistics(db: Session, user_id: int) -> dict:
    user = db.get(User, user_id)
    if not user:
        raise NotFound(f"User {user_id} not found")
    st = user.statistics or UserStatistics()
    by_mode: dict[str, dict[str, int]] = {}
    for g in user.games:
        if not g.result or g.result.user_outcome == "unfinished":
            continue
        d = by_mode.setdefault(g.ai_mode, {"win": 0, "loss": 0, "draw": 0})
        d[g.result.user_outcome] += 1
    played = st.games_played or 0
    return {"user_id": user_id, "games_played": played, "wins": st.wins or 0, "losses": st.losses or 0, "draws": st.draws or 0,
            "win_rate": round((st.wins or 0) / played, 3) if played else 0.0, "by_mode": by_mode}


def get_review(db: Session, game: Game, depth: Optional[int] = None, refresh: bool = False) -> dict:
    depth = depth or get_settings().review_depth
    rows = list(game.analysis)
    if rows and not refresh and rows[0].depth == depth and len(rows) == game.num_plies + 1:
        reviewed = []
        for prev, cur in zip(rows, rows[1:]):
            reviewed.append({"ply": cur.ply, "san": cur.played_san, "color": "white" if cur.ply % 2 == 1 else "black",
                             "classification": cur.classification, "best_san": prev.best_san,
                             "eval_before_cp_white": prev.eval_cp_white, "eval_after_cp_white": cur.eval_cp_white,
                             "win_pct_loss": cur.win_pct_loss})
        evals = [{"ply": r.ply, "cp_white": max(min(r.eval_cp_white, 1000), -1000), "mate_white": r.mate_white} for r in rows]
        return {"game_id": game.id, **review_service.build_review(reviewed, evals, depth)}

    res = review_service.review_moves([m.uci for m in game.moves], depth)
    game.analysis.clear()
    db.flush()
    by_ply = {m["ply"]: m for m in res["moves"]}
    for p in res["positions"]:
        mv = by_ply.get(p["ply"])
        game.analysis.append(Analysis(ply=p["ply"], fen=p["fen"], eval_cp_white=p["cp_white"], mate_white=p["mate_white"],
                                      best_move=p["best"].uci() if p["best"] else None, best_san=p["best_san"],
                                      played_san=mv["san"] if mv else None, classification=mv["classification"] if mv else None,
                                      win_pct_loss=mv["win_pct_loss"] if mv else None, depth=depth))
    db.commit()
    res.pop("positions")
    return {"game_id": game.id, **res}
