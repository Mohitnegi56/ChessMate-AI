"""Thin, tested wrappers around python-chess used by the API and services."""
from __future__ import annotations

import chess

from app.core.errors import InvalidFen, InvalidMove

PIECE_VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


def board_from_fen(fen: str) -> chess.Board:
    """Parse and validate a FEN. Raises InvalidFen with a human-readable reason."""
    fen = (fen or "").strip()
    if fen.lower() in ("start", "startpos"):
        return chess.Board()
    try:
        board = chess.Board(fen)
    except ValueError as exc:
        raise InvalidFen(f"Could not parse FEN: {exc}") from exc
    status = board.status()
    if status != chess.STATUS_VALID:
        problems = [s.name.lower().replace("_", " ") for s in chess.Status if status & s]
        raise InvalidFen("Illegal position: " + ", ".join(problems))
    return board


def parse_uci(board: chess.Board, uci: str) -> chess.Move:
    try:
        move = chess.Move.from_uci(uci)
    except ValueError as exc:
        raise InvalidMove(f"'{uci}' is not valid UCI notation") from exc
    if move not in board.legal_moves:
        raise InvalidMove(f"'{uci}' is not a legal move in this position")
    return move


def legal_moves(board: chess.Board) -> list[dict]:
    out = []
    for m in board.legal_moves:
        out.append(
            {
                "uci": m.uci(),
                "san": board.san(m),
                "from_square": chess.square_name(m.from_square),
                "to_square": chess.square_name(m.to_square),
                "promotion": chess.piece_symbol(m.promotion) if m.promotion else None,
                "is_capture": board.is_capture(m),
            }
        )
    return out


def material(board: chess.Board) -> dict:
    w = sum(v * len(board.pieces(p, chess.WHITE)) for p, v in PIECE_VALUES.items())
    b = sum(v * len(board.pieces(p, chess.BLACK)) for p, v in PIECE_VALUES.items())
    return {"white": w, "black": b, "balance": w - b}


def game_phase(board: chess.Board) -> str:
    """Opening / middlegame / endgame from remaining non-pawn material and move number."""
    non_pawn = sum(
        PIECE_VALUES[p] * (len(board.pieces(p, chess.WHITE)) + len(board.pieces(p, chess.BLACK)))
        for p in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN)
    )
    if non_pawn <= 20:
        return "endgame"
    if board.fullmove_number <= 10 and non_pawn >= 56:
        return "opening"
    return "middlegame"


def outcome_info(board: chess.Board) -> dict:
    outcome = board.outcome(claim_draw=True)
    return {
        "is_game_over": outcome is not None,
        "result": outcome.result() if outcome else None,
        "termination": outcome.termination.name.lower() if outcome else None,
        "winner": ("white" if outcome.winner else "black") if outcome and outcome.winner is not None else None,
    }


def position_info(board: chess.Board) -> dict:
    return {
        "fen": board.fen(),
        "turn": "white" if board.turn == chess.WHITE else "black",
        "is_check": board.is_check(),
        "legal_move_count": board.legal_moves.count(),
        "material": material(board),
        "phase": game_phase(board),
        **outcome_info(board),
    }
