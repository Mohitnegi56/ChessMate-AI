"""API tests, including the required end-to-end flow."""
import chess
import pytest
from fastapi.testclient import TestClient

from tests.conftest import needs_stockfish, needs_torch


@pytest.fixture()
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


def test_health_and_docs(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/openapi.json").status_code == 200


def test_chess_endpoints(client):
    v = client.post("/api/chess/validate", json={"fen": "garbage"}).json()
    assert v["valid"] is False and v["error"]
    assert client.post("/api/chess/validate", json={"fen": chess.STARTING_FEN}).json()["valid"] is True
    lm = client.post("/api/chess/legal-moves", json={"fen": chess.STARTING_FEN}).json()
    assert lm["count"] == 20
    mm = client.post("/api/chess/make-move", json={"fen": chess.STARTING_FEN, "uci": "e2e4"}).json()
    assert mm["san"] == "e4" and mm["turn"] == "black"
    bad = client.post("/api/chess/make-move", json={"fen": chess.STARTING_FEN, "uci": "e2e5"})
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_move"
    assert client.post("/api/chess/position", json={"fen": "bad"}).status_code == 422


def test_model_endpoints_report_missing_model_honestly(client, missing_neural):
    st = client.get("/api/model/status").json()
    assert st["neural"]["available"] is False and "checkpoint" in st["neural"]["error"].lower()
    m = client.get("/api/model/metrics").json()
    assert "available" in m  # either real metrics from the notebooks, or an explicit 'not available'


def test_ai_returns_503_when_checkpoint_missing(client, missing_neural):
    r = client.post("/api/ai/predict", json={"fen": chess.STARTING_FEN, "mode": "neural", "difficulty": "easy"})
    assert r.status_code == 503 and r.json()["code"] == "neural_unavailable"
    r = client.post("/api/ai/candidates", json={"fen": chess.STARTING_FEN})
    assert r.status_code == 503


def test_users_and_statistics(client):
    assert any(u["username"] == "player" for u in client.get("/api/users").json())
    u = client.post("/api/users", json={"username": "tester_1"}).json()
    assert client.post("/api/users", json={"username": "tester_1"}).status_code == 422
    assert client.get(f"/api/users/{u['id']}/statistics").json()["games_played"] == 0
    assert client.get("/api/users/9999/statistics").status_code == 404


def _play_ai_game(client, mode, difficulty, plies=4):
    """Human (White) plays fixed opening moves; the AI answers via the API each time."""
    board, moves = chess.Board(), []
    human = ["e2e4", "g1f3", "f1c4", "d2d3"]
    for i in range(plies // 2):
        client.post("/api/chess/make-move", json={"fen": board.fen(), "uci": human[i]}).raise_for_status()
        moves.append(human[i]); board.push_uci(human[i])
        r = client.post("/api/ai/predict", json={"fen": board.fen(), "mode": mode, "difficulty": difficulty})
        assert r.status_code == 200, r.text
        ai_move = r.json()["move"]
        assert chess.Move.from_uci(ai_move) in board.legal_moves
        moves.append(ai_move); board.push_uci(ai_move)
    return moves


@needs_torch
@needs_stockfish
def test_end_to_end_all_modes_save_retrieve_review_custom_fen(client, neural):
    """Start game -> play vs Neural, Stockfish, Hybrid -> save -> retrieve -> review -> analyse custom FEN."""
    uid = client.post("/api/users", json={"username": "e2e_user"}).json()["id"]
    saved = []
    for mode in ("neural", "stockfish", "hybrid"):
        moves = _play_ai_game(client, mode, "beginner")
        r = client.post("/api/games", json={"user_id": uid, "player_color": "white", "ai_mode": mode, "difficulty": "beginner",
                                            "moves": moves, "result": "0-1", "termination": "resignation", "duration_seconds": 42})
        assert r.status_code == 201, r.text
        saved.append(r.json()["id"])

    gid = saved[-1]
    g = client.get(f"/api/games/{gid}").json()
    assert g["num_plies"] == 4 and len(g["moves"]) == 4 and g["result"] == "0-1" and "1. e4" in g["pgn"]
    assert len(client.get("/api/games", params={"user_id": uid}).json()) == 3
    assert client.get(f"/api/games/{gid}/export").text.startswith("[Event")
    assert client.get("/api/games/99999").status_code == 404

    rv = client.get(f"/api/games/{gid}/review", params={"depth": 6})
    assert rv.status_code == 200, rv.text
    review = rv.json()
    assert len(review["moves"]) == 4 and len(review["evaluations"]) == 5
    assert 0 <= review["white_accuracy"] <= 100 and "approximation" in review["disclaimer"]
    again = client.get(f"/api/games/{gid}/review", params={"depth": 6}).json()  # served from the database
    assert [m["classification"] for m in again["moves"]] == [m["classification"] for m in review["moves"]]

    stats = client.get(f"/api/users/{uid}/statistics").json()
    assert stats["games_played"] == 3 and stats["losses"] == 3

    fen = "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"
    a = client.post("/api/ai/analyze", json={"fen": fen, "depth": 8, "multipv": 3}).json()
    assert len(a["stockfish"]["candidates"]) == 3 and a["neural"]["available"] is True and a["comparison"] is not None
    assert client.post("/api/ai/analyze", json={"fen": "nonsense"}).status_code == 422
    ev = client.post("/api/ai/evaluate", json={"fen": fen}).json()
    assert ev["stockfish"]["best_move"] and ev["neural"]["latency_ms"] >= 0


@needs_stockfish
def test_blunder_is_classified_in_review(client, missing_neural):
    """1.f3 e5 2.g4 Qh4# - White's 2nd move allows mate in one, which the review must flag."""
    uid = client.post("/api/users", json={"username": "review_user"}).json()["id"]
    gid = client.post("/api/games", json={"user_id": uid, "player_color": "white", "moves": ["f2f3", "e7e5", "g2g4", "d8h4"]}).json()["id"]
    review = client.get(f"/api/games/{gid}/review", params={"depth": 8}).json()
    assert review["moves"][2]["classification"] in ("blunder", "missed_opportunity") or review["moves"][2]["win_pct_loss"] > 20
    assert review["moves"][2]["win_pct_loss"] > 20 and review["moves"][3]["classification"] in ("best", "good")
