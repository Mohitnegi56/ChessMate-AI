from fastapi import APIRouter

import chess

from app.chess import rules
from app.schemas.common import FenIn, MoveIn

router = APIRouter(prefix="/chess", tags=["chess"])


@router.post("/validate")
def validate(body: FenIn):
    try:
        board = rules.board_from_fen(body.fen)
    except Exception as exc:  # InvalidFen
        return {"valid": False, "error": getattr(exc, "message", str(exc)), "fen": None}
    return {"valid": True, "error": None, "fen": board.fen(), "turn": "white" if board.turn else "black"}


@router.post("/legal-moves")
def legal_moves(body: FenIn):
    board = rules.board_from_fen(body.fen)
    moves = rules.legal_moves(board)
    return {"fen": board.fen(), "count": len(moves), "moves": moves}


@router.post("/make-move")
def make_move(body: MoveIn):
    board = rules.board_from_fen(body.fen)
    move = rules.parse_uci(board, body.uci)
    san = board.san(move)
    board.push(move)
    return {"san": san, "uci": body.uci, **rules.position_info(board)}


@router.post("/position")
def position(body: FenIn):
    return rules.position_info(rules.board_from_fen(body.fen))
