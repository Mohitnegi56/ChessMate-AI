"""Application settings, read from environment variables / .env."""
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

# ChessMindAI/backend/app/core/config.py -> project root is parents[3]
ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "ChessMind AI"
    database_url: str = "sqlite:///./chessmind.db"  # .env.example switches this to PostgreSQL
    auto_create_tables: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    stockfish_path: Optional[str] = None
    stockfish_threads: int = 2
    stockfish_hash_mb: int = 64

    model_checkpoint: str = str(ROOT / "ml" / "models" / "chessmind_best.pt")
    metrics_path: str = str(ROOT / "ml" / "evaluation" / "metrics.json")
    history_path: str = str(ROOT / "ml" / "evaluation" / "training_history.json")

    review_depth: int = 10
    log_level: str = "INFO"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
