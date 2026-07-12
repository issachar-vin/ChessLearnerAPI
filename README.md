# ChessLearner API

The backend service for ChessLearner — an open source tool for learning chess openings. Provides opening catalog browsing, AI move generation, and Stockfish-powered post-game review through a stateless REST API.

## What it does

- Serves a catalog of **3,700+ named opening lines** (ECO A–E, sourced from lichess) with search
- Generates **AI moves** for three opponent modes: Guided (follows a named line), Sparring (plays the most common book move from a bundled Polyglot opening book), and Challenge (plays Stockfish's best move)
- Returns **real-time hints and previews** showing what each mode would play from any position
- Runs a **post-game Stockfish analysis** — per-move centipawn loss, accuracy scores, and classifications from brilliant to blunder

The service is **stateless** — no database. All opening data is bundled in the package.

## Tech stack

| | |
|---|---|
| Framework | FastAPI 0.115+ |
| Server | Uvicorn |
| Language | Python 3.11+ |
| Data validation | Pydantic v2 + pydantic-settings |
| Chess logic | python-chess (move validation, PGN/FEN/UCI, Polyglot book reading) |
| Chess engine | Stockfish (optional — degrades gracefully if not installed) |
| Opening data | lichess `chess-openings` TSV files + bundled Polyglot book |

## Prerequisites

- Python 3.11+
- Stockfish (optional — required only for Challenge mode and game review; installed automatically in Docker)

## Running locally

1. **Install the package and dev dependencies**

   ```bash
   pip install -e ".[dev]"
   ```

   With [uv](https://github.com/astral-sh/uv) (faster):

   ```bash
   uv venv && uv pip install -e ".[dev]"
   ```

   Or use the Makefile shortcut (also installs pre-commit hooks):

   ```bash
   make install
   ```

2. **Start the server**

   ```bash
   uvicorn app.main:app --reload
   ```

   The API is available at `http://localhost:8000`.

## Docker

A multi-stage Dockerfile is included. The production image installs Stockfish via `apt`.

```bash
# Dev image (with --reload)
docker build --target dev -t chess-learner-api:dev .
docker run -p 8000:8000 chess-learner-api:dev

# Production image
docker build --target production -t chess-learner-api:prod .
docker run -p 8000:8000 chess-learner-api:prod
```

## Configuration

Settings are managed by pydantic-settings and can be overridden with environment variables or a `.env` file.

| Variable | Default | Description |
|---|---|---|
| `CORS_ORIGINS` | `["http://localhost:5173","http://localhost:3000"]` | Allowed CORS origins |
| `BOOK_PATH` | `app/data/book.bin` | Path to the Polyglot opening book |
| `OPENINGS_DIR` | `app/data/openings` | Directory containing the TSV opening files |

## API endpoints

**Base URL:** `http://localhost:8000`

### Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |

### Openings

| Method | Path | Description |
|---|---|---|
| GET | `/api/openings` | List/search openings. Query params: `search` (string), `limit` (1–500, default 100) |
| GET | `/api/openings/{id}` | Get a single opening with its full move list |

### Game

| Method | Path | Description |
|---|---|---|
| POST | `/api/game/analyze` | Analyze the current position — returns hints, previews, and opening name |
| POST | `/api/game/ai-move` | Get the AI's next move for the selected mode |
| POST | `/api/game/review` | Run a Stockfish post-game analysis on a completed game |

Interactive API docs (Swagger UI) are available at `http://localhost:8000/docs`.

## Testing

```bash
make test        # Run pytest
make lint        # Ruff lint + format (auto-fix)
make check       # Lint + format check (no writes — used in CI)
```

Tests use `httpx` to drive the FastAPI app in-process and run without a Stockfish binary — challenge mode falls back to book/random moves, and review returns `engine_available: false`.

## Project structure

```
app/
├── main.py               # App factory, CORS, lifespan (loads catalog + book + Stockfish)
├── core/
│   └── config.py         # pydantic-settings configuration
├── data/
│   ├── book.bin          # Bundled Polyglot opening book
│   └── openings/         # ECO A–E TSV files from lichess chess-openings
├── models/
│   └── opening.py        # MoveEntry, CatalogEntry (internal models)
├── routers/
│   ├── openings.py       # /api/openings routes
│   └── game.py           # /api/game routes
├── schemas/
│   ├── opening.py        # Request/response schemas for openings
│   └── game.py           # Request/response schemas for game endpoints
└── services/
    ├── catalog_service.py # Loads TSV files; FEN-to-name index for live opening naming
    ├── book_service.py    # Polyglot book reader (top move, weighted moves)
    ├── chess_engine.py    # ChessEngineService (python-chess) + StockfishService (UCI)
    └── game_service.py    # Mode logic, previews, and game review
tests/
├── conftest.py
├── test_api.py
├── test_book_service.py
├── test_catalog_service.py
└── test_game_service.py
```

## How moves are generated

`game_service.py` computes what each mode would play from the current FEN:

- **Guided** — next move in the selected opening line, matched by FEN
- **Sparring** — highest-weight move from the Polyglot book (`book.bin`)
- **Challenge** — Stockfish best move

Each mode falls back to the next (guided → sparring → challenge → random legal move) if its own source has no move for the position. An optional `ai_opening_id` lets the opponent follow a specific opening line until it goes off-book, then revert to the requested mode.
