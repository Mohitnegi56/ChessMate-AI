from fastapi import APIRouter

from app.chess.rules import board_from_fen
from app.core.errors import InvalidMove
from app.schemas.common import AnalyzeIn, CandidatesIn, FenIn, PredictIn
from app.services import ai_service
from app.services.registry import get_neural

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/predict")
def predict(body: PredictIn):
    board = board_from_fen(body.fen)
    if board.is_game_over():
        raise InvalidMove("The game is already over in this position.")
    overrides = {"depth": body.depth, "movetime": body.movetime, "w_nn": body.hybrid_neural_weight}
    if body.depth:
        overrides["hybrid_depth"] = body.depth
    return ai_service.predict_move(board, body.mode, body.difficulty, overrides, body.allow_fallback)


@router.post("/analyze")
def analyze(body: AnalyzeIn):
    return ai_service.analyse_position(board_from_fen(body.fen), body.depth, body.multipv)


@router.post("/evaluate")
def evaluate(body: FenIn):
    return ai_service.evaluate_position(board_from_fen(body.fen))


@router.post("/candidates")
def candidates(body: CandidatesIn):
    board = board_from_fen(body.fen)
    pred = get_neural().predict(board, top_k=body.top_k)
    return {"fen": board.fen(), "value": pred["value"], "latency_ms": pred["latency_ms"],
            "candidates": [{"uci": m["uci"], "san": m["san"], "prob": m["prob"]} for m in pred["moves"]]}
