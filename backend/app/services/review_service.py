"""Engine-based game review (approximation, not a human annotation)."""
from __future__ import annotations

import math
from typing import Optional

import chess

from app.services.registry import get_stockfish

DISCLAIMER = ("Engine-based approximation: classifications come from Stockfish evaluations at a fixed depth and a win-probability "
              "model. Results can change with depth and hardware and have not been validated against human annotators.")
# Win-probability loss thresholds (percentage points). Similar in spirit to Lichess; tune as you like.
THRESHOLDS = {"inaccuracy": 6.0, "mistake": 12.0, "blunder": 20.0}


def win_pct(cp: int) -> float:
    """Centipawns (mover POV) -> win chance 0..100 (logistic model used by Lichess)."""
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * max(min(cp, 1000), -1000))) - 1)


def move_accuracy(loss: float) -> float:
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * loss) - 3.1669))


def classify(loss: float, played_is_best: bool, wp_before: float, wp_after: float, best_mate: Optional[int]) -> str:
    if loss >= THRESHOLDS["blunder"]:
        label = "blunder"
    elif loss >= THRESHOLDS["mistake"]:
        label = "mistake"
    elif loss >= THRESHOLDS["inaccuracy"]:
        label = "inaccuracy"
    else:
        return "best" if played_is_best else "good"
    # Missed opportunity: the mover had a clearly winning position (or a forced mate) and let it slip.
    if (wp_before >= 75 or (best_mate is not None and best_mate > 0)) and wp_after < 60:
        return "missed_opportunity"
    return label


def review_moves(uci_moves: list[str], depth: int) -> dict:
    sf = get_stockfish()
    board = chess.Board()
    positions = []  # one analysis per position: ply 0..n
    for ply in range(len(uci_moves) + 1):
        lines = sf.analyse(board, depth=depth, multipv=1) if not board.is_game_over() else []
        if lines:
            cp, mate, best = lines[0]["cp"], lines[0]["mate"], lines[0]["move"]
        else:  # terminal position
            cp = -10_000 if board.is_checkmate() else 0
            mate, best = (0 if board.is_checkmate() else None), None
        turn = board.turn
        cp_white = cp if turn == chess.WHITE else -cp
        mate_white = None if mate is None else (mate if turn == chess.WHITE else -mate)
        positions.append({"ply": ply, "fen": board.fen(), "turn": turn, "cp_mover": cp, "mate_mover": mate,
                          "cp_white": cp_white, "mate_white": mate_white, "best": best,
                          "best_san": board.san(best) if best else None, "depth": depth})
        if ply < len(uci_moves):
            board.push(chess.Move.from_uci(uci_moves[ply]))

    reviewed, board = [], chess.Board()
    for i, uci in enumerate(uci_moves):
        before, after = positions[i], positions[i + 1]
        move = chess.Move.from_uci(uci)
        mover = before["turn"]
        wp_before = win_pct(before["cp_mover"])
        # `after` is from the opponent's POV, so negate for the mover.
        wp_after = win_pct(-after["cp_mover"])
        loss = max(0.0, wp_before - wp_after)
        label = classify(loss, move == before["best"], wp_before, wp_after, before["mate_mover"])
        san = board.san(move)
        board.push(move)
        reviewed.append({"ply": i + 1, "san": san, "color": "white" if mover == chess.WHITE else "black",
                         "classification": label, "best_san": before["best_san"],
                         "eval_before_cp_white": before["cp_white"], "eval_after_cp_white": after["cp_white"],
                         "win_pct_loss": round(loss, 2)})

    evals = [{"ply": p["ply"], "cp_white": max(min(p["cp_white"], 1000), -1000), "mate_white": p["mate_white"]} for p in positions]
    return {**build_review(reviewed, evals, depth), "positions": positions}


def build_review(reviewed: list[dict], evals: list[dict], depth: int) -> dict:
    """Aggregate per-move results into accuracy, counts and a text summary."""
    def side(color: str):
        ms = [m for m in reviewed if m["color"] == color]
        acc = sum(move_accuracy(m["win_pct_loss"]) for m in ms) / len(ms) if ms else 100.0
        counts = {k: 0 for k in ("best", "good", "inaccuracy", "mistake", "blunder", "missed_opportunity")}
        for m in ms:
            counts[m["classification"]] += 1
        return round(acc, 1), counts

    wa, wc = side("white")
    ba, bc = side("black")
    summary = (f"White accuracy {wa}% ({wc['blunder']} blunders, {wc['mistake']} mistakes, {wc['inaccuracy']} inaccuracies); "
               f"Black accuracy {ba}% ({bc['blunder']} blunders, {bc['mistake']} mistakes, {bc['inaccuracy']} inaccuracies).")
    return {"depth": depth, "white_accuracy": wa, "black_accuracy": ba, "counts": {"white": wc, "black": bc},
            "evaluations": evals, "moves": reviewed, "summary": summary, "disclaimer": DISCLAIMER}
