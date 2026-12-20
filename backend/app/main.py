import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ai_routes, chess_routes, game_routes, model_routes, user_routes
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.errors import register_error_handlers
from app.core.logging import setup_logging
from app.services import game_service
from app.services.registry import get_stockfish

settings = get_settings()
setup_logging(settings.log_level)
log = logging.getLogger("chessmind")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.auto_create_tables:
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        game_service.ensure_default_user(db)
    log.info("Stockfish: %s", get_stockfish().path or "NOT FOUND")
    yield
    get_stockfish().close()


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan,
              description="Hybrid chess AI: PyTorch policy/value network + Stockfish.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_methods=["*"], allow_headers=["*"])
register_error_handlers(app)
for r in (chess_routes, ai_routes, game_routes, model_routes, user_routes):
    app.include_router(r.router, prefix="/api")


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}
