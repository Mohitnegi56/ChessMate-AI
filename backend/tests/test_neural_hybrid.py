import chess
import pytest

from app.core.errors import NeuralUnavailable
from app.services import ai_service as ai
from tests.conftest import needs_stockfish, needs_torch

pytestmark = needs_torch


def test_neural_predicts_only_legal_moves_and_probabilities_sum_to_one(neural):
    b = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    res = neural.predict(b, top_k=10_000)
    assert len(res["moves"]) == b.legal_moves.count()
    assert all(m["move"] in b.legal_moves for m in res["moves"])
    assert abs(sum(m["prob"] for m in res["moves"]) - 1) < 1e-4
    assert -1 <= res["value"] <= 1
    assert [m["prob"] for m in res["moves"]] == sorted((m["prob"] for m in res["moves"]), reverse=True)


def test_neural_works_for_black_to_move(neural):
    b = chess.Board()
    b.push_san("e4")
    res = neural.predict(b, top_k=5)
    assert all(m["move"] in b.legal_moves for m in res["moves"])


def test_missing_checkpoint_is_reported_not_faked(missing_neural):
    assert not missing_neural.available
    st = missing_neural.status()
    assert st["available"] is False and "No trained checkpoint" in st["error"]
    with pytest.raises(NeuralUnavailable):
        missing_neural.predict(chess.Board())


def test_neural_mode_returns_legal_move_with_confidence(neural):
    b = chess.Board()
    res = ai.predict_move(b, "neural", "expert")
    assert chess.Move.from_uci(res["move"]) in b.legal_moves
    assert 0 < res["confidence"] <= 1 and res["mode_used"] == "neural" and not res["fallback"]


@needs_stockfish
def test_stockfish_mode_respects_difficulty_settings():
    b = chess.Board()
    res = ai.predict_move(b, "stockfish", "easy")
    assert chess.Move.from_uci(res["move"]) in b.legal_moves and res["mode_used"] == "stockfish"
    # difficulty must change real engine parameters, not only a label
    depths = [ai.DIFFICULTY[k]["depth"] for k in ("beginner", "easy", "medium", "hard", "expert")]
    skills = [ai.DIFFICULTY[k]["skill"] for k in ("beginner", "easy", "medium", "hard", "expert")]
    assert depths == sorted(depths) and skills == sorted(skills) and len(set(depths)) == 5


@needs_stockfish
def test_hybrid_uses_neural_candidates_and_stockfish_scores(neural):
    b = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    res = ai.predict_move(b, "hybrid", "easy")
    neural_top = {m["uci"] for m in neural.predict(b, top_k=ai.DIFFICULTY["easy"]["hybrid_k"])["moves"]}
    assert res["mode_used"] == "hybrid" and not res["fallback"]
    assert res["move"] in neural_top, "hybrid must choose among the network's candidates"
    assert all({"neural_prob", "stockfish_cp", "combined_score"} <= set(c) for c in res["candidates"])
    assert res["candidates"][0]["uci"] == res["move"]


@needs_stockfish
def test_hybrid_weight_extremes(neural):
    b = chess.Board("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
    pure_nn = ai.hybrid_move(b, "easy", {"w_nn": 1.0})
    assert pure_nn["move"] == neural.predict(b, 1)["moves"][0]["uci"]
    pure_sf = ai.hybrid_move(b, "easy", {"w_nn": 0.0})
    best_cp = max(c["stockfish_cp"] for c in pure_sf["candidates"])
    chosen = next(c for c in pure_sf["candidates"] if c["uci"] == pure_sf["move"])
    assert chosen["stockfish_cp"] == best_cp


@needs_stockfish
def test_no_checkpoint_gives_error_or_explicitly_labelled_fallback(missing_neural):
    b = chess.Board()
    with pytest.raises(NeuralUnavailable):
        ai.predict_move(b, "hybrid", "easy")
    for mode in ("hybrid", "neural"):
        res = ai.predict_move(b, mode, "easy", allow_fallback=True)
        assert res["fallback"] is True and res["mode_used"] == "stockfish"
        assert res["explanation"].startswith("FALLBACK")
