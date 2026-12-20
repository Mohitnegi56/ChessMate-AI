"""Thread-safe wrapper around a single Stockfish process (UCI via python-chess)."""
from __future__ import annotations

import atexit
import glob
import logging
import os
import shutil
import threading
from typing import Optional

import chess
import chess.engine

from app.core.config import ROOT
from app.core.errors import EngineUnavailable

log = logging.getLogger(__name__)
MATE_CP = 10_000


def find_stockfish(explicit: Optional[str] = None) -> Optional[str]:
    candidates = [explicit, os.environ.get("STOCKFISH_PATH"), shutil.which("stockfish"), shutil.which("stockfish.exe"),
                  "/usr/games/stockfish", "/usr/local/bin/stockfish", "/opt/homebrew/bin/stockfish"]
    candidates += glob.glob(str(ROOT / "stockfish" / "**" / "stockfish*"), recursive=True)
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK) or (c and c.lower().endswith(".exe") and os.path.isfile(c)):
            return c
    return None


def score_parts(pov_score: chess.engine.PovScore) -> tuple[int, Optional[int]]:
    """(centipawns, mate_in) from the side-to-move's point of view."""
    rel = pov_score.relative
    return rel.score(mate_score=MATE_CP), rel.mate()


class StockfishService:
    def __init__(self, path: Optional[str] = None, threads: int = 2, hash_mb: int = 64):
        self._path = find_stockfish(path)
        self._threads, self._hash = threads, hash_mb
        self._engine: Optional[chess.engine.SimpleEngine] = None
        self._skill: Optional[int] = None
        self._lock = threading.RLock()
        atexit.register(self.close)

    @property
    def path(self) -> Optional[str]:
        return self._path

    @property
    def available(self) -> bool:
        return self._path is not None

    def _ensure(self) -> chess.engine.SimpleEngine:
        if self._path is None:
            raise EngineUnavailable(
                "Stockfish was not found. Put the executable in ChessMindAI/stockfish/ or set STOCKFISH_PATH in .env."
            )
        if self._engine is None:
            try:
                self._engine = chess.engine.SimpleEngine.popen_uci(self._path)
            except Exception as exc:
                raise EngineUnavailable(f"Stockfish could not be started: {exc}") from exc
            opts = {}
            if "Threads" in self._engine.options:
                opts["Threads"] = self._threads
            if "Hash" in self._engine.options:
                opts["Hash"] = self._hash
            self._engine.configure(opts)
            self._skill = None
        return self._engine

    def _set_skill(self, eng: chess.engine.SimpleEngine, skill: int) -> None:
        if self._skill != skill and "Skill Level" in eng.options:
            eng.configure({"Skill Level": skill})
            self._skill = skill

    def _run(self, fn):
        with self._lock:
            for attempt in (1, 2):
                try:
                    return fn(self._ensure())
                except (chess.engine.EngineTerminatedError, BrokenPipeError):
                    log.warning("Stockfish process died; restarting (attempt %d)", attempt)
                    self._engine = None
            raise EngineUnavailable("Stockfish keeps terminating unexpectedly.")

    @staticmethod
    def _limit(depth: Optional[int], movetime: Optional[float]) -> chess.engine.Limit:
        return chess.engine.Limit(depth=depth, time=movetime)

    # ---- public API ----------------------------------------------------
    def version(self) -> Optional[str]:
        try:
            return self._run(lambda e: e.id.get("name"))
        except EngineUnavailable:
            return None

    def analyse(self, board: chess.Board, depth: Optional[int] = 12, movetime: Optional[float] = None,
                multipv: int = 1, skill: int = 20, root_moves: Optional[list[chess.Move]] = None) -> list[dict]:
        """Returns one dict per principal variation: move, cp, mate, depth, pv (all POV side-to-move)."""
        def go(eng):
            self._set_skill(eng, 20 if skill >= 20 else skill)
            kw = {"multipv": multipv}
            if root_moves:
                kw["root_moves"] = root_moves
            infos = eng.analyse(board, self._limit(depth, movetime), **kw)
            if isinstance(infos, dict):
                infos = [infos]
            out = []
            for info in infos:
                if "score" not in info or not info.get("pv"):
                    continue
                cp, mate = score_parts(info["score"])
                out.append({"move": info["pv"][0], "cp": cp, "mate": mate, "depth": info.get("depth", 0), "pv": info["pv"]})
            return out

        return self._run(go)

    def best_move(self, board: chess.Board, depth: int, movetime: Optional[float], skill: int) -> dict:
        def go(eng):
            self._set_skill(eng, skill)
            res = eng.play(board, self._limit(depth, movetime), info=chess.engine.INFO_ALL)
            cp, mate = (score_parts(res.info["score"]) if "score" in res.info else (0, None))
            return {"move": res.move, "cp": cp, "mate": mate, "depth": res.info.get("depth", depth)}

        return self._run(go)

    def close(self) -> None:
        with self._lock:
            if self._engine is not None:
                try:
                    self._engine.quit()
                except Exception:  # pragma: no cover
                    pass
                self._engine = None
