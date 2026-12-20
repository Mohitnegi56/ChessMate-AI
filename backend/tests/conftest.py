import os
import sys
from pathlib import Path

# Configure the app for tests BEFORE it is imported.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AUTO_CREATE_TABLES"] = "true"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chess  # noqa: E402
import pytest  # noqa: E402

from app.engine.stockfish import find_stockfish  # noqa: E402

HAS_STOCKFISH = find_stockfish() is not None
needs_stockfish = pytest.mark.skipif(not HAS_STOCKFISH, reason="Stockfish executable not found")

try:
    import torch  # noqa: F401

    HAS_TORCH = True
except ImportError:  # pragma: no cover
    HAS_TORCH = False
needs_torch = pytest.mark.skipif(not HAS_TORCH, reason="PyTorch not installed")


@pytest.fixture(scope="session", autouse=True)
def _close_engine():
    yield
    from app.services.registry import get_stockfish

    get_stockfish().close()


@pytest.fixture(scope="session")
def untrained_checkpoint(tmp_path_factory):
    """A RANDOMLY INITIALISED network, used only to test the plumbing (loading, masking, hybrid wiring).
    Its predictions are meaningless and no metric in the project is derived from it."""
    if not HAS_TORCH:
        pytest.skip("PyTorch not installed")
    import torch

    from app.ml.model import ChessNet

    torch.manual_seed(0)
    net = ChessNet(channels=16, blocks=2)
    path = tmp_path_factory.mktemp("ckpt") / "random_init.pt"
    torch.save({"model_state": net.state_dict(), "config": net.config, "trained_at": "test"}, path)
    return path


@pytest.fixture()
def neural(untrained_checkpoint, monkeypatch):
    from app.api import ai_routes, model_routes
    from app.ml.inference import NeuralService
    from app.services import ai_service

    svc = NeuralService(str(untrained_checkpoint))
    for mod in (ai_service, ai_routes, model_routes):
        monkeypatch.setattr(mod, "get_neural", lambda svc=svc: svc)
    return svc


@pytest.fixture()
def missing_neural(tmp_path, monkeypatch):
    from app.api import ai_routes, model_routes
    from app.ml.inference import NeuralService
    from app.services import ai_service

    svc = NeuralService(str(tmp_path / "does_not_exist.pt"))
    for mod in (ai_service, ai_routes, model_routes):
        monkeypatch.setattr(mod, "get_neural", lambda svc=svc: svc)
    return svc


START = chess.STARTING_FEN
