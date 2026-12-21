# ChessMind AI

**Live app:** [ChessMate AI](https://chess-mate-ai.vercel.app/)

A hybrid chess application: a **custom PyTorch policy/value network** trained on **self-generated Stockfish-labelled data** (no external chess dataset), the **Stockfish** engine, and a **hybrid mode** that combines both. Interactive play, position analysis, game review and model reports in a React interface.

> **Honest scope note.** Training labels are Stockfish's decisions at a fixed search depth. The network learns to imitate that depth-limited engine; it does not discover chess strategy by itself. All metrics shown in the app come from `ml/evaluation/metrics.json`, which is written by the evaluation notebook. Until you train a model, the app says so instead of showing numbers.

## Features
- Play vs **Neural AI**, **Stockfish** or **Hybrid AI**; 5 difficulty levels that change real settings (Stockfish skill/depth/time, network sampling temperature, hybrid blend).
- Drag-and-drop and click-to-move, legal-move and last-move highlights, undo, flip, captured pieces, clocks, resign, draw offer, PGN export, FEN display.
- Analysis page: FEN input with validation, Stockfish lines with PVs, network move probabilities and value, neural-vs-Stockfish comparison, evaluation graph, text explanation.
- Game review: per-move classification (best / good / inaccuracy / mistake / blunder / missed opportunity), accuracy, evaluation graph. This is an engine-based approximation, not a validated annotation.
- Game history, dashboard statistics, model performance page, settings.

## Architecture
```
frontend (React/Vite/TS) --/api--> backend (FastAPI)
                                      |-- app/chess    rules, FEN/move validation (python-chess)
                                      |-- app/engine   Stockfish wrapper (UCI, thread-safe)
                                      |-- app/ml       encoding.py (shared with notebooks), model.py, inference.py
                                      |-- app/services AI modes, hybrid scoring, review, persistence
                                      '-- app/models   SQLAlchemy tables (PostgreSQL, Alembic migration included)
ml/notebooks 01..06  -> data, checkpoints, evaluation (JSON read by the API)
```
Tables: users, games, moves, game_results, analysis, user_statistics, model_metadata.

## Self-generated dataset
Notebook `01` builds positions with `python-chess` + Stockfish: random legal games, random openings continued by engine-guided moves, low-depth Stockfish self-play with randomised choice, and reduced-material variants; positions are sampled from different game stages. For each position it stores FEN, side to move, legal moves, Stockfish best move and evaluation, game id, position id, phase and metadata, as Parquet chunks.
It is **configurable** (`CM_NUM_POSITIONS`, default 20 000; `CM_DEPTH`, default 8), **seeded**, **resumable** (chunks + `progress.json`), **de-duplicated** (by pieces/turn/castling/en-passant), recovers from engine crashes, and starts with a **benchmark** cell. Notebook `02` validates every row against python-chess and splits **by game** (70/15/15) to avoid leakage.

## Model
Input: 19 x 8 x 8 planes from the side-to-move's perspective (own/opponent pieces, castling rights, en passant, colour, half-move clock). Network: 6 residual blocks x 64 channels (~4.76 M parameters). **Policy head:** 4168 outputs (64x64 from/to + 72 under-promotions), cross-entropy vs Stockfish's move. **Value head:** tanh, MSE vs `tanh(cp/400)`. Training uses AdamW, one-cycle LR schedule, gradient clipping, mixed precision on CUDA, early stopping and per-epoch checkpoints. Evaluation reports top-1/3/5 (legal-masked and unmasked), policy and value loss, a random-move baseline, per-phase accuracy and inference latency.

## Hybrid AI
1. Encode the position and run the network. 2. Keep the top-K legal moves. 3. Stockfish evaluates each candidate (search restricted to that root move). 4. Score = `w * (p / p_max) + (1 - w) * (tanh(cp/400) + 1) / 2`. 5. Play the best blend and return an explanation.
`w` and K depend on difficulty and `w` can be overridden in Settings. **Limitations:** hand-tuned weights, the network only influences which K moves are considered and a small share of the score, and the quality is bounded by the network and the search depth. If no checkpoint exists the API returns an error (HTTP 503); a Stockfish fallback is used only if you enable it, and is always labelled.

---
## Installation (Windows, PowerShell)
Requirements: Python 3.11, Node.js 20+, and optionally Docker Desktop. Run these commands from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt -r backend\requirements-ml.txt
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
Set-Location frontend
npm install
Set-Location ..
```

For NVIDIA CUDA, install the matching PyTorch build from the official PyTorch instructions instead of the CPU command above. Create a root `.env` with `DATABASE_URL=sqlite:///./chessmind.db` and `AUTO_CREATE_TABLES=true` for a simple local SQLite setup.

### Stockfish
Download a Windows build from https://stockfishchess.org/download/ and put the `.exe` in `stockfish\` (see [stockfish/README.txt](./stockfish/README.txt)). The executable is not included in this repository. The backend detects it automatically or you can set `STOCKFISH_PATH` in `.env`.

### Database (PostgreSQL)
For PostgreSQL, start the Compose database and configure `DATABASE_URL` in `.env` to point to it, then run the migration:

```powershell
docker compose up -d db
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
Set-Location ..
```

For a no-Docker local setup, use SQLite as described above.

## Train the model (optional)
Start JupyterLab from the project root:

```powershell
.\.venv\Scripts\python.exe -m jupyter lab ml\notebooks
```

Run notebooks in order: `01` (generate, benchmark first; ~20k positions) -> `02` (validate/split) -> `03` (encode) -> `04` (train) -> `05` (evaluate, writes `ml/evaluation/metrics.json`) -> `06` (inference + hybrid test). The best checkpoint is `ml/models/chessmind_best.pt`. Increase data later by setting `$env:CM_NUM_POSITIONS=50000` before starting Jupyter and rerunning 01 (it resumes), then 02-05. If you change the position count, rerun 02-05 so the splits and encodings are rebuilt.

## Run the app
Use two PowerShell terminals, starting from the project root.

**Backend:**
```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

The API is at http://127.0.0.1:8001 and its docs at http://127.0.0.1:8001/docs.

**Frontend:**
```powershell
Set-Location frontend
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). If that port is occupied, Vite selects another available port.

To run the full app in Docker (CPU PyTorch, Stockfish in the backend image), run `docker compose up --build` from the project root and open http://localhost:8080. The trained model directory is mounted read-only into the backend.

## Tests
Run the backend tests from the project root:

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest
```

Covers chess rules (incl. perft), FEN/PGN parsing, legal moves, move/feature encoding round-trips, Stockfish integration, neural inference (using a randomly initialised network *only* to test plumbing), hybrid selection, database operations, API endpoints, the full end-to-end flow (play Neural / Stockfish / Hybrid, save, retrieve, review, analyse a custom FEN) and an end-to-end run of notebooks 01-06 on a tiny configuration (marked `slow`).

## API (see `/docs` for schemas)
`POST /api/chess/{validate,legal-moves,make-move,position}` · `POST /api/ai/{predict,analyze,evaluate,candidates}` · `GET|POST /api/games`, `GET /api/games/{id}`, `/review`, `/export` · `GET /api/model/{status,metrics,performance}` · `GET|POST /api/users`, `GET /api/users/{id}/statistics`.

## Known limitations
See the About page. In short: imitation of depth-limited Stockfish, small dataset, heuristic hybrid weights, approximate review classification, no authentication (a local profile picker only), drawn games are claimed automatically by the standard rules, and promotions are always to a queen in the UI.
