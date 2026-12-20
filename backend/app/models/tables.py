"""SQLAlchemy ORM models."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    games: Mapped[list["Game"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    statistics: Mapped["UserStatistics"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


class Game(Base):
    __tablename__ = "games"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    player_color: Mapped[str] = mapped_column(String(5))
    ai_mode: Mapped[str] = mapped_column(String(16))
    difficulty: Mapped[str] = mapped_column(String(16))
    pgn: Mapped[str] = mapped_column(Text)
    final_fen: Mapped[str] = mapped_column(String(100))
    num_plies: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    user: Mapped[User] = relationship(back_populates="games")
    moves: Mapped[list["Move"]] = relationship(back_populates="game", cascade="all, delete-orphan", order_by="Move.ply")
    result: Mapped["GameResult"] = relationship(back_populates="game", uselist=False, cascade="all, delete-orphan")
    analysis: Mapped[list["Analysis"]] = relationship(back_populates="game", cascade="all, delete-orphan", order_by="Analysis.ply")


class Move(Base):
    __tablename__ = "moves"
    __table_args__ = (UniqueConstraint("game_id", "ply"), Index("ix_moves_game_ply", "game_id", "ply"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"))
    ply: Mapped[int] = mapped_column(Integer)
    san: Mapped[str] = mapped_column(String(16))
    uci: Mapped[str] = mapped_column(String(8))
    fen_after: Mapped[str] = mapped_column(String(100))
    game: Mapped[Game] = relationship(back_populates="moves")


class GameResult(Base):
    __tablename__ = "game_results"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), unique=True)
    result: Mapped[str] = mapped_column(String(8))          # 1-0, 0-1, 1/2-1/2, *
    termination: Mapped[str] = mapped_column(String(32))
    user_outcome: Mapped[str] = mapped_column(String(8), index=True)  # win / loss / draw / unfinished
    game: Mapped[Game] = relationship(back_populates="result")


class Analysis(Base):
    """One row per position of a reviewed game (ply 0 = start position)."""
    __tablename__ = "analysis"
    __table_args__ = (UniqueConstraint("game_id", "ply"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(ForeignKey("games.id", ondelete="CASCADE"), index=True)
    ply: Mapped[int] = mapped_column(Integer)
    fen: Mapped[str] = mapped_column(String(100))
    eval_cp_white: Mapped[int] = mapped_column(Integer)
    mate_white: Mapped[int | None] = mapped_column(Integer, nullable=True)
    best_move: Mapped[str | None] = mapped_column(String(8), nullable=True)
    best_san: Mapped[str | None] = mapped_column(String(16), nullable=True)
    played_san: Mapped[str | None] = mapped_column(String(16), nullable=True)
    classification: Mapped[str | None] = mapped_column(String(24), nullable=True)
    win_pct_loss: Mapped[float | None] = mapped_column(Float, nullable=True)
    depth: Mapped[int] = mapped_column(Integer, default=0)
    game: Mapped[Game] = relationship(back_populates="analysis")


class UserStatistics(Base):
    __tablename__ = "user_statistics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    games_played: Mapped[int] = mapped_column(Integer, default=0)
    wins: Mapped[int] = mapped_column(Integer, default=0)
    losses: Mapped[int] = mapped_column(Integer, default=0)
    draws: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    user: Mapped[User] = relationship(back_populates="statistics")


class ModelMetadata(Base):
    __tablename__ = "model_metadata"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), index=True)
    version: Mapped[str] = mapped_column(String(32))
    checkpoint_path: Mapped[str] = mapped_column(String(255))
    framework: Mapped[str] = mapped_column(String(32), default="pytorch")
    parameters: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
