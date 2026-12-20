import chess

from app.engine.stockfish import StockfishService
from tests.conftest import needs_stockfish


@needs_stockfish
def test_engine_analyses_and_returns_legal_moves():
    sf = StockfishService()
    try:
        assert "Stockfish" in sf.version()
        b = chess.Board()
        lines = sf.analyse(b, depth=6, multipv=3)
        assert len(lines) == 3 and all(l["move"] in b.legal_moves for l in lines)
        assert lines[0]["cp"] >= lines[2]["cp"]
    finally:
        sf.close()


@needs_stockfish
def test_best_move_finds_mate_in_one():
    sf = StockfishService()
    try:
        b = chess.Board("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")  # Ra8#
        res = sf.best_move(b, depth=6, movetime=None, skill=20)
        assert res["move"].uci() == "a1a8" and res["mate"] == 1
    finally:
        sf.close()


@needs_stockfish
def test_root_moves_restricts_search():
    sf = StockfishService()
    try:
        b = chess.Board()
        forced = chess.Move.from_uci("a2a3")
        res = sf.analyse(b, depth=5, root_moves=[forced])
        assert res[0]["move"] == forced
    finally:
        sf.close()


def test_missing_engine_raises_clear_error():
    import pytest

    from app.core.errors import EngineUnavailable

    sf = StockfishService(path="/definitely/not/stockfish")
    if sf.available:  # another engine was discovered on PATH; construct a service that cannot find one
        sf._path = None
    with pytest.raises(EngineUnavailable):
        sf.analyse(chess.Board())
