# ChessLearner Backend

FastAPI service that powers opening training. **Stateless — no database.** Openings come
from a bundled reference catalog, moves from a local Polyglot book, and best moves from
Stockfish. Python 3.11.

## Architecture

Layered: **router → service**, with services injected via FastAPI `Depends`
(see [app/dependencies.py](app/dependencies.py)). The singletons (catalog, book, engine,
Stockfish) are created in `app/main.py` and loaded in its lifespan.

- `app/main.py` — app factory, CORS, router registration; lifespan loads the book +
  catalog and starts/stops the persistent Stockfish process.
- `app/core/config.py` — pydantic-settings; paths to the book and openings dir.
- `app/data/` — **bundled reference data**: `book.bin` (Polyglot opening book) and
  `openings/*.tsv` (lichess `chess-openings` — names + lines).
- `app/models/opening.py` — `MoveEntry` (`ply/san/uci/fen`) and `CatalogEntry`. **Each
  move stores the FEN of the position after it** — position lookups match on FEN.
- `app/services/`
  - `catalog_service.py` — loads the TSVs into named `CatalogEntry` lines; `list`/`get`
    for the selector, `name_for_line` for live opening naming (deepest prefix match).
  - `book_service.py` — `chess.polyglot` reader; `top_move` / `weighted_moves` /
    `has_position`.
  - `chess_engine.py` — `ChessEngineService` (python-chess move/PGN/FEN handling) +
    `StockfishService` (persistent async UCI engine).
  - `game_service.py` — gameplay logic (below) plus `review` (Stockfish game analysis).
- `app/routers/` — `openings.py` (catalog list/get under `/api/openings`), `game.py`
  (`/api/game/analyze`, `/api/game/ai-move`, `/api/game/review`).

## How moves work

`game_service.py` builds a per-position view via `_previews`, computing what each mode
would play from the current FEN:
- **guided** → next move in the selected opening line (`_line_next_move`, FEN-matched).
- **sparring** → highest-weight book move (`book.top_move`).
- **challenge** → Stockfish `best_move`.

`/api/game/analyze` returns the learner's `recommended` move (guided → sparring →
challenge fallback), all three `previews`, `legal_moves`, `on_line`/`in_book` flags, and
the live `eco`/`name`.

`/api/game/ai-move` picks the opponent's move for the requested `mode` (guided/sparring/
challenge), each falling back to the engine when its own source is empty, and returns the
other modes' moves as `previews` for the UI's comparison arrows. An optional
`ai_opening_id` biases the opponent: while the position is still in that opening's line the
opponent plays it (FEN-matched, like guided), then reverts to the requested `mode` once
off-line.

`/api/game/review` (`GameService.review`) analyses a finished game: it evaluates every
position with Stockfish (multipv 2), scores each move's centipawn loss vs the engine's best,
and returns a per-move `classification` (`classify_move`: brilliant/great/best/excellent/
good/inaccuracy/mistake/blunder — brilliant/great are best-effort heuristics) plus per-side
accuracy. Without a Stockfish binary it still validates/names the moves (`classification`
`unknown`, `engine_available: false`).

**Engine:** Stockfish via `StockfishService`, started once at startup; the Dockerfile
installs the `stockfish` apt package. Strength is tuned only by think-time. If the binary
is missing, `best_move` returns None and callers fall back (book move, then
`random_legal_move`).

## Run / test / lint

From the repo root (`ChessLearner/`): `make start` (docker compose). Standalone:
`uvicorn app.main:app --reload`. Backend dev: `uv venv && uv pip install -e ".[dev]"`,
then `make test` (pytest) and `make lint` (ruff). Tests run with no Stockfish binary —
challenge previews resolve to None and the engine fallback is exercised.

## Maintenance

Keep this file current. When you change the service layout, the catalog/book/engine
wiring, the mode logic in `game_service.py`, or the data files, update the relevant
section here in the same change.
