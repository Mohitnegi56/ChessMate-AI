"""Position and move encoding (NumPy only, no PyTorch needed).

Single source of truth: the notebooks and the API both import this module.

Board planes (19 x 8 x 8), always from the SIDE-TO-MOVE's perspective.
When Black is to move, the board is mirrored vertically so the mover's pawns always advance "up".

  0-5   own pieces:      P N B R Q K
  6-11  opponent pieces: P N B R Q K
  12    own king-side castling right      13  own queen-side castling right
  14    opp king-side castling right      15  opp queen-side castling right
  16    en-passant target square (single 1)
  17    1.0 if White is to move (keeps the absolute colour)
  18    half-move clock / 100 (clipped to 1)

Move index (policy size 4168), also in the mover's perspective:
  0..4095     from_square * 64 + to_square   (queen promotions and normal moves)
  4096..4167  under-promotions: 4096 + ((piece-2)*3 + (file_delta+1))*8 + from_file
              piece in {knight=2, bishop=3, rook=4}; file_delta in {-1,0,+1}
"""
from __future__ import annotations

import math
from typing import Optional

import chess
import numpy as np

NUM_PLANES = 19
POLICY_SIZE = 4096 + 72
VALUE_SCALE_CP = 400.0


def _sq(square: int, turn: bool) -> int:
    return square if turn == chess.WHITE else chess.square_mirror(square)


def encode_board(board: chess.Board) -> np.ndarray:
    turn = board.turn
    planes = np.zeros((NUM_PLANES, 8, 8), dtype=np.float32)
    for square, piece in board.piece_map().items():
        s = _sq(square, turn)
        offset = 0 if piece.color == turn else 6
        planes[offset + piece.piece_type - 1, s // 8, s % 8] = 1.0
    opp = not turn
    planes[12, :, :] = float(board.has_kingside_castling_rights(turn))
    planes[13, :, :] = float(board.has_queenside_castling_rights(turn))
    planes[14, :, :] = float(board.has_kingside_castling_rights(opp))
    planes[15, :, :] = float(board.has_queenside_castling_rights(opp))
    if board.ep_square is not None:
        s = _sq(board.ep_square, turn)
        planes[16, s // 8, s % 8] = 1.0
    planes[17, :, :] = 1.0 if turn == chess.WHITE else 0.0
    planes[18, :, :] = min(board.halfmove_clock / 100.0, 1.0)
    return planes


def move_to_index(move: chess.Move, turn: bool) -> int:
    f, t = _sq(move.from_square, turn), _sq(move.to_square, turn)
    if move.promotion and move.promotion != chess.QUEEN:
        delta = chess.square_file(t) - chess.square_file(f)
        return 4096 + ((move.promotion - 2) * 3 + (delta + 1)) * 8 + chess.square_file(f)
    return f * 64 + t


def index_to_move(index: int, board: chess.Board) -> Optional[chess.Move]:
    """Decode a policy index into a LEGAL move for `board`, or None."""
    turn = board.turn
    if not 0 <= index < POLICY_SIZE:
        return None
    if index >= 4096:
        rest = index - 4096
        file_from = rest % 8
        group = rest // 8
        delta = group % 3 - 1
        promo = group // 3 + 2
        f, t = 6 * 8 + file_from, 7 * 8 + file_from + delta
        if not 0 <= file_from + delta <= 7:
            return None
        move = chess.Move(_sq(f, turn), _sq(t, turn), promotion=promo)
    else:
        f, t = index // 64, index % 64
        from_sq, to_sq = _sq(f, turn), _sq(t, turn)
        move = chess.Move(from_sq, to_sq)
        piece = board.piece_at(from_sq)
        if piece and piece.piece_type == chess.PAWN and chess.square_rank(to_sq) in (0, 7):
            move.promotion = chess.QUEEN
    return move if move in board.legal_moves else None


def legal_move_indices(board: chess.Board) -> list[tuple[int, chess.Move]]:
    return [(move_to_index(m, board.turn), m) for m in board.legal_moves]


def cp_to_value(cp: float) -> float:
    """Centipawns (side-to-move POV) -> value target in [-1, 1]."""
    return math.tanh(cp / VALUE_SCALE_CP)


def value_to_cp(value: float) -> float:
    value = max(min(value, 0.999), -0.999)
    return math.atanh(value) * VALUE_SCALE_CP
