# Design decisions

* **Single encoding module.** `backend/app/ml/encoding.py` is imported by the notebooks and the API, so training and serving cannot drift apart. Round-trip tests cover every legal move of random games, both colours and under-promotions.
* **Side-to-move perspective.** Boards are mirrored for Black so one network handles both colours; value targets are from the mover's point of view and converted to White's point of view only for display.
* **Legal-move masking** happens at inference; the network never selects an illegal move.
* **No silent fallback.** Missing checkpoint = HTTP 503 `neural_unavailable`. The Stockfish fallback is opt-in per request/setting and labelled in the response and UI.
* **Notebook-first ML.** All data generation/training code lives in notebooks. Only production inference code (encoding, model class, loader) is in the backend.
* **Review model.** Win% = logistic(cp); classification by win-percentage loss (6 / 12 / 20 points for inaccuracy / mistake / blunder); accuracy uses the Lichess-style formula. Thresholds are in `review_service.py`.
* **Database.** SQLAlchemy 2 models; Alembic migration `0001` creates all tables (verified up/down on SQLite; written to be PostgreSQL-compatible).
