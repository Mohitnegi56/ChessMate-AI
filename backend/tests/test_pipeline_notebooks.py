"""Executes notebooks 01-06 on a tiny configuration in a temp folder (real Stockfish, real training loop on CPU)."""
import json
import os
from pathlib import Path

import pytest

from tests.conftest import needs_stockfish, needs_torch

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
NB_DIR = Path(__file__).resolve().parents[2] / "ml" / "notebooks"
pytestmark = [pytest.mark.slow, needs_stockfish, needs_torch]


def run(name, env):
    nb = nbformat.read(NB_DIR / name, as_version=4)
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        nbclient.NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(NB_DIR)}}).execute()
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def test_full_pipeline_small(tmp_path):
    env = {"CM_DATA_DIR": str(tmp_path / "data"), "CM_EVAL_DIR": str(tmp_path / "eval"), "CM_CKPT_DIR": str(tmp_path / "ckpt"),
           "CM_MODEL_DIR": str(tmp_path / "models"), "CM_BEST_PATH": str(tmp_path / "models" / "best.pt"),
           "CM_NUM_POSITIONS": "150", "CM_CHUNK": "50", "CM_BENCH_N": "5", "CM_EPOCHS": "2", "CM_BATCH": "64", "CM_CHANNELS": "16",
           "CM_BLOCKS": "2", "CM_N_COMPARE": "10", "MODEL_CHECKPOINT": str(tmp_path / "models" / "best.pt")}
    run("01_Stockfish_Data_Generation.ipynb", env)
    import pandas as pd

    pos = pd.read_parquet(tmp_path / "data" / "positions.parquet")
    assert len(pos) == 150 and pos["fen_key"].is_unique
    assert {"fen", "side_to_move", "legal_moves", "best_move_uci", "eval_cp", "game_id", "position_id", "phase"} <= set(pos.columns)

    # resumable: asking for more positions continues from the existing chunks
    env["CM_NUM_POSITIONS"] = "200"
    run("01_Stockfish_Data_Generation.ipynb", env)
    assert len(pd.read_parquet(tmp_path / "data" / "positions.parquet")) == 200

    run("02_Data_Validation_Preprocessing.ipynb", env)
    clean = pd.read_parquet(tmp_path / "data" / "positions_clean.parquet")
    groups = {s: set(clean.loc[clean.split == s, "game_id"]) for s in ("train", "val", "test")}
    assert not (groups["train"] & groups["test"]) and not (groups["train"] & groups["val"]) and not (groups["val"] & groups["test"])

    run("03_Feature_Encoding.ipynb", env)
    run("04_Model_Training.ipynb", env)
    assert (tmp_path / "models" / "best.pt").exists()
    run("05_Model_Evaluation.ipynb", env)
    metrics = json.loads((tmp_path / "eval" / "metrics.json").read_text())
    assert 0 <= metrics["test"]["top1"] <= metrics["test"]["top3"] <= metrics["test"]["top5"] <= 1
    run("06_Model_Inference.ipynb", env)
