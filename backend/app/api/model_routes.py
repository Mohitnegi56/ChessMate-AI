import json
from pathlib import Path

from fastapi import APIRouter

from app.core.config import get_settings
from app.services.registry import get_neural, get_stockfish

router = APIRouter(prefix="/model", tags=["model"])


def _read_json(path: str):
    p = Path(path)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


@router.get("/status")
def status():
    sf = get_stockfish()
    return {"neural": get_neural().status(),
            "stockfish": {"available": sf.available, "path": sf.path, "version": sf.version() if sf.available else None}}


@router.get("/metrics")
def metrics():
    data = _read_json(get_settings().metrics_path)
    if data is None:
        return {"available": False, "message": "No evaluation results yet. Run ml/notebooks/05_Model_Evaluation.ipynb after training.", "metrics": None}
    return {"available": True, "message": None, "metrics": data}


@router.get("/performance")
def performance():
    history = _read_json(get_settings().history_path)
    return {"available": history is not None, "history": history,
            "message": None if history else "No training history yet. Run ml/notebooks/04_Model_Training.ipynb."}
