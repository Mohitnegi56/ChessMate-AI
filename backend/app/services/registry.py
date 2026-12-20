"""Process-wide singletons for the engine and the neural model."""
from functools import lru_cache

from app.core.config import get_settings
from app.engine.stockfish import StockfishService
from app.ml.inference import NeuralService


@lru_cache
def get_stockfish() -> StockfishService:
    s = get_settings()
    return StockfishService(s.stockfish_path, s.stockfish_threads, s.stockfish_hash_mb)


@lru_cache
def get_neural() -> NeuralService:
    return NeuralService(get_settings().model_checkpoint)
