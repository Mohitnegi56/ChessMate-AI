import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.errors import InvalidMove
from app.models import Game, GameResult, Move, User
from app.schemas.games import GameCreate
from app.services import game_service as gs


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as session:
        yield session


def test_user_creation_and_unique_username(db):
    u = gs.create_user(db, "mohit")
    assert u.id and u.statistics.games_played == 0
    with pytest.raises(InvalidMove):
        gs.create_user(db, "mohit")


def test_save_game_builds_moves_pgn_result_and_stats(db):
    u = gs.create_user(db, "p1")
    g = gs.save_game(db, GameCreate(user_id=u.id, player_color="black", ai_mode="stockfish", difficulty="hard",
                                    moves=["f2f3", "e7e5", "g2g4", "d8h4"]))  # fool's mate: Black wins
    assert g.num_plies == 4 and [m.san for m in g.moves][-1] == "Qh4#"
    assert g.result.result == "0-1" and g.result.user_outcome == "win" and g.result.termination == "checkmate"
    assert "1. f3 e5 2. g4 Qh4#" in g.pgn
    stats = gs.user_statistics(db, u.id)
    assert (stats["games_played"], stats["wins"], stats["losses"]) == (1, 1, 0)
    assert stats["by_mode"]["stockfish"]["win"] == 1


def test_resignation_uses_supplied_result(db):
    u = gs.create_user(db, "p2")
    g = gs.save_game(db, GameCreate(user_id=u.id, player_color="white", moves=["e2e4", "e7e5"], result="0-1", termination="resignation"))
    assert g.result.user_outcome == "loss" and g.result.termination == "resignation"
    assert gs.user_statistics(db, u.id)["losses"] == 1


def test_illegal_recorded_move_is_rejected_and_nothing_saved(db):
    u = gs.create_user(db, "p3")
    with pytest.raises(InvalidMove):
        gs.save_game(db, GameCreate(user_id=u.id, moves=["e2e4", "e2e4"]))
    assert db.scalar(select(Game)) is None


def test_ply_unique_constraint_and_cascade_delete(db):
    u = gs.create_user(db, "p4")
    g = gs.save_game(db, GameCreate(user_id=u.id, moves=["e2e4", "e7e5"], result="1/2-1/2", termination="draw_agreement"))
    db.add(Move(game_id=g.id, ply=1, san="x", uci="x", fen_after="x"))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.delete(db.get(Game, g.id))
    db.commit()
    assert db.scalar(select(Move)) is None and db.scalar(select(GameResult)) is None
