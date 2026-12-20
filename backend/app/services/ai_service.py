"""Neural / Stockfish / Hybrid move selection and position analysis."""
from __future__ import annotations

import math
import random
from typing import Optional

import chess

from app.chess.rules import game_phase, material
from app.core.errors import EngineUnavailable, NeuralUnavailable
from app.ml.encoding import cp_to_value
from app.services.registry import get_neural, get_stockfish

# Difficulty really changes engine / network behaviour (not just a label).
DIFFICULTY: dict[str, dict] = {
    "beginner": dict(skill=0, depth=1, movetime=0.05, temperature=1.6, top_k=8, hybrid_k=5, hybrid_depth=2, w_nn=0.85),
    "easy": dict(skill=4, depth=3, movetime=0.10, temperature=1.0, top_k=5, hybrid_k=4, hybrid_depth=4, w_nn=0.65),
    "medium": dict(skill=9, depth=6, movetime=0.30, temperature=0.5, top_k=3, hybrid_k=4, hybrid_depth=7, w_nn=0.45),
    "hard": dict(skill=15, depth=10, movetime=0.80, temperature=0.15, top_k=2, hybrid_k=5, hybrid_depth=10, w_nn=0.30),
    "expert": dict(skill=20, depth=14, movetime=2.00, temperature=0.0, top_k=1, hybrid_k=6, hybrid_depth=14, w_nn=0.20),
}


def _cfg(difficulty: str, overrides: Optional[dict] = None) -> dict:
    cfg = dict(DIFFICULTY.get(difficulty, DIFFICULTY["medium"]))
    cfg.update({k: v for k, v in (overrides or {}).items() if v is not None})
    return cfg


def _white_pov(cp: int, mate: Optional[int], turn: bool) -> tuple[int, Optional[int]]:
    return (cp, mate) if turn == chess.WHITE else (-cp, -mate if mate is not None else None)


def _pv_san(board: chess.Board, pv: list[chess.Move], limit: int = 8) -> list[str]:
    b, out = board.copy(), []
    for m in pv[:limit]:
        out.append(b.san(m))
        b.push(m)
    return out


def _fmt_eval(cp: int, mate: Optional[int]) -> str:
    return f"#{mate}" if mate is not None else f"{cp / 100:+.2f}"


# ---------------------------------------------------------------------------
# Mode 1: neural only
# ---------------------------------------------------------------------------
def neural_move(board: chess.Board, difficulty: str, overrides: Optional[dict] = None) -> dict:
    cfg = _cfg(difficulty, overrides)
    res = get_neural().predict(board, top_k=max(cfg["top_k"], 5))
    pool = res["moves"][: cfg["top_k"]]
    if cfg["temperature"] <= 0 or len(pool) == 1:
        chosen = pool[0]
    else:
        weights = [max(m["prob"], 1e-9) ** (1.0 / cfg["temperature"]) for m in pool]
        chosen = random.choices(pool, weights=weights, k=1)[0]
    rank = next(i for i, m in enumerate(res["moves"]) if m["uci"] == chosen["uci"]) + 1
    return {
        "move": chosen["uci"], "san": chosen["san"], "mode_used": "neural", "confidence": chosen["prob"],
        "eval_cp_white": None, "depth": None,
        "candidates": [{"uci": m["uci"], "san": m["san"], "neural_prob": m["prob"]} for m in res["moves"]],
        "explanation": (f"The network ranked {chosen['san']} #{rank} among legal moves with {chosen['prob']:.1%} probability "
                        f"(difficulty '{difficulty}' samples from its top {cfg['top_k']} at temperature {cfg['temperature']})."),
        "latency_ms": res["latency_ms"],
    }


# ---------------------------------------------------------------------------
# Mode 2: Stockfish only
# ---------------------------------------------------------------------------
def stockfish_move(board: chess.Board, difficulty: str, overrides: Optional[dict] = None) -> dict:
    cfg = _cfg(difficulty, overrides)
    sf = get_stockfish()
    res = sf.best_move(board, cfg["depth"], cfg["movetime"], cfg["skill"])
    cp_w, mate_w = _white_pov(res["cp"], res["mate"], board.turn)
    return {
        "move": res["move"].uci(), "san": board.san(res["move"]), "mode_used": "stockfish", "confidence": None,
        "eval_cp_white": cp_w, "mate_white": mate_w, "depth": res["depth"], "candidates": [],
        "explanation": (f"Stockfish (skill {cfg['skill']}, depth limit {cfg['depth']}, {cfg['movetime']}s) chose "
                        f"{board.san(res['move'])} with evaluation {_fmt_eval(res['cp'], res['mate'])} for the side to move."),
    }


# ---------------------------------------------------------------------------
# Mode 3: hybrid  (neural proposes, Stockfish verifies, scores are blended)
# ---------------------------------------------------------------------------
def hybrid_move(board: chess.Board, difficulty: str, overrides: Optional[dict] = None) -> dict:
    cfg = _cfg(difficulty, overrides)
    neural, sf = get_neural(), get_stockfish()
    pred = neural.predict(board, top_k=cfg["hybrid_k"])
    cands = pred["moves"]
    if not cands:
        raise ValueError("No legal moves.")
    top_prob = max(c["prob"] for c in cands)
    w_nn = cfg["w_nn"]
    scored = []
    for c in cands:
        # Stockfish evaluates the position AFTER this specific candidate (root move restricted).
        info = sf.analyse(board, depth=cfg["hybrid_depth"], multipv=1, root_moves=[c["move"]])[0]
        sf_value = cp_to_value(info["cp"])                    # [-1, 1], side-to-move POV
        nn_part = c["prob"] / top_prob                         # [0, 1], best neural move = 1
        sf_part = (sf_value + 1.0) / 2.0                       # [0, 1]
        score = w_nn * nn_part + (1.0 - w_nn) * sf_part
        scored.append({**c, "sf_cp": info["cp"], "sf_mate": info["mate"], "sf_depth": info["depth"],
                       "nn_part": nn_part, "sf_part": sf_part, "score": score})
    scored.sort(key=lambda s: s["score"], reverse=True)
    best = scored[0]
    nn_best = max(scored, key=lambda s: s["prob"])
    cp_w, mate_w = _white_pov(best["sf_cp"], best["sf_mate"], board.turn)
    if best["uci"] == nn_best["uci"]:
        why = f"{best['san']} was both the network's favourite ({best['prob']:.1%}) and acceptable to Stockfish ({_fmt_eval(best['sf_cp'], best['sf_mate'])})."
    else:
        why = (f"The network preferred {nn_best['san']} ({nn_best['prob']:.1%}, Stockfish {_fmt_eval(nn_best['sf_cp'], nn_best['sf_mate'])}), "
               f"but {best['san']} scored higher after blending ({_fmt_eval(best['sf_cp'], best['sf_mate'])} at depth {best['sf_depth']}).")
    return {
        "move": best["uci"], "san": best["san"], "mode_used": "hybrid", "confidence": best["prob"],
        "eval_cp_white": cp_w, "mate_white": mate_w, "depth": best["sf_depth"],
        "candidates": [{"uci": s["uci"], "san": s["san"], "neural_prob": s["prob"], "stockfish_cp": s["sf_cp"],
                        "stockfish_mate": s["sf_mate"], "combined_score": s["score"]} for s in scored],
        "explanation": why + f" Blend: {w_nn:.0%} neural / {1 - w_nn:.0%} Stockfish over the network's top {len(cands)} legal moves.",
        "latency_ms": pred["latency_ms"],
    }


def predict_move(board: chess.Board, mode: str, difficulty: str, overrides: Optional[dict] = None,
                 allow_fallback: bool = False) -> dict:
    """Entry point. Never pretends: a fallback is only used on request and is labelled."""
    mode = mode.lower()
    try:
        if mode == "neural":
            return {**neural_move(board, difficulty, overrides), "fallback": False}
        if mode == "stockfish":
            return {**stockfish_move(board, difficulty, overrides), "fallback": False}
        if mode == "hybrid":
            return {**hybrid_move(board, difficulty, overrides), "fallback": False}
    except NeuralUnavailable as exc:
        if not allow_fallback:
            raise
        res = stockfish_move(board, difficulty, overrides)
        res["fallback"] = True
        res["explanation"] = f"FALLBACK: neural model unavailable ({exc.message}). " + res["explanation"]
        return res
    raise ValueError(f"Unknown AI mode '{mode}'")


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------
def explain_position(board: chess.Board, cp_white: Optional[int], mate_white: Optional[int], best_san: Optional[str]) -> str:
    mat = material(board)
    parts = [f"{game_phase(board).capitalize()} position, {'White' if board.turn else 'Black'} to move."]
    if mat["balance"] == 0:
        parts.append("Material is equal.")
    else:
        side = "White" if mat["balance"] > 0 else "Black"
        parts.append(f"{side} is ahead by {abs(mat['balance'])} points of material.")
    if mate_white is not None:
        parts.append(f"Stockfish sees a forced mate in {abs(mate_white)} for {'White' if mate_white > 0 else 'Black'}.")
    elif cp_white is not None:
        a = abs(cp_white)
        label = "roughly equal" if a < 30 else "slightly better for" if a < 100 else "clearly better for" if a < 300 else "winning for"
        parts.append(f"Stockfish rates it {label} {'White' if cp_white > 0 else 'Black'}." if a >= 30 else "Stockfish rates it roughly equal.")
    if board.is_check():
        parts.append("The side to move is in check.")
    if best_san:
        parts.append(f"Best move according to Stockfish: {best_san}.")
    parts.append("This is an engine-generated summary, not a human annotation.")
    return " ".join(parts)


def analyse_position(board: chess.Board, depth: int = 14, multipv: int = 3) -> dict:
    sf = get_stockfish()
    lines = sf.analyse(board, depth=depth, multipv=multipv)
    sf_out = {"available": True, "depth": depth, "candidates": []}
    for i, ln in enumerate(lines):
        cp_w, mate_w = _white_pov(ln["cp"], ln["mate"], board.turn)
        sf_out["candidates"].append({"rank": i + 1, "uci": ln["move"].uci(), "san": board.san(ln["move"]),
                                     "cp_white": cp_w, "mate_white": mate_w, "depth": ln["depth"], "pv": _pv_san(board, ln["pv"])})
    top = sf_out["candidates"][0] if sf_out["candidates"] else None
    sf_out["best_move"] = top["uci"] if top else None
    sf_out["best_san"] = top["san"] if top else None
    sf_out["cp_white"] = top["cp_white"] if top else None
    sf_out["mate_white"] = top["mate_white"] if top else None

    neural = get_neural()
    nn_out: dict = {"available": False, "error": None}
    comparison = None
    try:
        pred = neural.predict(board, top_k=5)
        v_white = pred["value"] if board.turn == chess.WHITE else -pred["value"]
        nn_out = {"available": True, "error": None, "value_white": v_white, "latency_ms": pred["latency_ms"],
                  "top_moves": [{"uci": m["uci"], "san": m["san"], "prob": m["prob"]} for m in pred["moves"]]}
        if top:
            sf_ucis = [c["uci"] for c in sf_out["candidates"]]
            nn_top = pred["moves"][0]["uci"] if pred["moves"] else None
            comparison = {
                "same_top_move": nn_top == top["uci"],
                "neural_top_in_stockfish_top": nn_top in sf_ucis,
                "neural_top": nn_top, "stockfish_top": top["uci"],
                "stockfish_value_white": cp_to_value(top["cp_white"]),
                "neural_value_white": v_white,
                "value_gap": abs(v_white - cp_to_value(top["cp_white"])),
            }
    except NeuralUnavailable as exc:
        nn_out = {"available": False, "error": exc.message}
    return {"fen": board.fen(), "stockfish": sf_out, "neural": nn_out, "comparison": comparison,
            "explanation": explain_position(board, sf_out["cp_white"], sf_out["mate_white"], sf_out["best_san"])}


def evaluate_position(board: chess.Board, depth: int = 12) -> dict:
    sf = get_stockfish().analyse(board, depth=depth, multipv=1)
    out = {"fen": board.fen(), "stockfish": None, "neural": None}
    if sf:
        cp_w, mate_w = _white_pov(sf[0]["cp"], sf[0]["mate"], board.turn)
        out["stockfish"] = {"cp_white": cp_w, "mate_white": mate_w, "depth": sf[0]["depth"], "best_move": sf[0]["move"].uci()}
    try:
        p = get_neural().predict(board, top_k=1)
        out["neural"] = {"value_white": p["value"] if board.turn else -p["value"], "latency_ms": p["latency_ms"]}
    except NeuralUnavailable as exc:
        out["neural"] = {"available": False, "error": exc.message}
    return out
