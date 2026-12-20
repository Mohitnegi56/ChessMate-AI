"""Neural inference service. PyTorch is imported lazily so the API still starts without it."""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Optional

import chess
import numpy as np

from app.core.errors import NeuralUnavailable
from app.ml.encoding import cp_to_value, encode_board, legal_move_indices, value_to_cp

log = logging.getLogger(__name__)


class NeuralService:
    def __init__(self, checkpoint_path: str):
        self.path = Path(checkpoint_path)
        self._model = None
        self._torch = None
        self._device = None
        self._meta: dict = {}
        self._error: Optional[str] = None
        self._lock = threading.Lock()

    # ---- loading -------------------------------------------------------
    def _load(self):
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            if not self.path.exists():
                self._error = f"No trained checkpoint at {self.path}. Run the notebooks in ml/notebooks first."
                raise NeuralUnavailable(self._error)
            try:
                import torch

                from app.ml.model import ChessNet
            except ImportError as exc:  # pragma: no cover - depends on environment
                self._error = "PyTorch is not installed in this environment."
                raise NeuralUnavailable(self._error) from exc
            try:
                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                ckpt = torch.load(self.path, map_location=device, weights_only=False)
                model = ChessNet(**ckpt["config"])
                model.load_state_dict(ckpt["model_state"])
                model.to(device).eval()
            except Exception as exc:
                self._error = f"Checkpoint could not be loaded: {exc}"
                raise NeuralUnavailable(self._error) from exc
            self._torch, self._device, self._model = torch, device, model
            self._meta = {k: v for k, v in ckpt.items() if k not in ("model_state",)}
            self._error = None
            log.info("Neural model loaded from %s on %s", self.path, device)

    @property
    def available(self) -> bool:
        try:
            self._load()
            return True
        except NeuralUnavailable:
            return False

    def status(self) -> dict:
        ok = self.available
        params = sum(p.numel() for p in self._model.parameters()) if ok else None
        return {
            "available": ok,
            "checkpoint_path": str(self.path),
            "checkpoint_exists": self.path.exists(),
            "device": str(self._device) if ok else None,
            "parameters": params,
            "config": self._meta.get("config") if ok else None,
            "trained_at": self._meta.get("trained_at") if ok else None,
            "error": None if ok else self._error,
        }

    # ---- inference -----------------------------------------------------
    def predict(self, board: chess.Board, top_k: int = 5) -> dict:
        """Masked softmax over LEGAL moves only + value in [-1, 1] (side-to-move POV)."""
        self._load()
        torch = self._torch
        pairs = legal_move_indices(board)
        if not pairs:
            return {"moves": [], "value": 0.0, "value_cp": 0.0, "latency_ms": 0.0}
        t0 = time.perf_counter()
        x = torch.from_numpy(encode_board(board)).unsqueeze(0).to(self._device)
        with torch.no_grad():
            logits, value = self._model(x)
        idx = torch.tensor([i for i, _ in pairs], device=self._device)
        probs = torch.softmax(logits[0][idx], dim=0).cpu().numpy()
        v = float(value.item())
        latency = (time.perf_counter() - t0) * 1000
        order = np.argsort(-probs)[:top_k]
        moves = [{"move": pairs[i][1], "uci": pairs[i][1].uci(), "san": board.san(pairs[i][1]), "prob": float(probs[i])} for i in order]
        return {"moves": moves, "value": v, "value_cp": value_to_cp(v), "latency_ms": latency}

    def all_probs(self, board: chess.Board) -> dict[str, float]:
        res = self.predict(board, top_k=10_000)
        return {m["uci"]: m["prob"] for m in res["moves"]}
