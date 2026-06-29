"""Gameplay logic: per-mode AI moves, learner hints, and live opening naming.

Three opponent modes share one position-based view of the board:
- guided    → the next move in the selected opening line
- sparring  → the most common book move (Polyglot weight)
- challenge → Stockfish's strongest move

Off the line / out of book, each mode falls back to the engine so play never stalls.
"""

from app.models.opening import MoveEntry
from app.schemas.game import (
    AIMoveResponse,
    AnalyzeResponse,
    Mode,
    ModePreviews,
    MoveOption,
)
from app.services.book_service import BookService
from app.services.catalog_service import OpeningCatalogService
from app.services.chess_engine import ChessEngineService, StockfishService

_CHALLENGE_THINK_MS = 150
_PREVIEW_THINK_MS = 120


class GameService:
    def __init__(
        self,
        catalog: OpeningCatalogService,
        book: BookService,
        engine: ChessEngineService,
        stockfish: StockfishService,
    ) -> None:
        self._catalog = catalog
        self._book = book
        self._engine = engine
        self._sf = stockfish

    async def analyze(
        self, fen: str, moves_played: list[str], opening_id: str | None
    ) -> AnalyzeResponse:
        previews = await self._previews(fen, opening_id, think_ms=_PREVIEW_THINK_MS)
        recommended = (
            previews.guided.uci or previews.sparring.uci or previews.challenge.uci
        )
        name = self._catalog.name_for_line(moves_played)
        return AnalyzeResponse(
            recommended=self._option(fen, recommended),
            previews=previews,
            legal_moves=self._engine.get_legal_moves(fen),
            on_line=previews.guided.uci is not None,
            in_book=self._book.has_position(fen),
            eco=name[0] if name else None,
            name=name[1] if name else None,
        )

    async def ai_move(
        self,
        fen: str,
        moves_played: list[str],
        mode: Mode,
        opening_id: str | None,
        ai_opening_id: str | None = None,
    ) -> AIMoveResponse:
        previews = await self._previews(fen, opening_id, think_ms=_CHALLENGE_THINK_MS)
        # While the position is still in the opponent's chosen opening, follow it;
        # off the line, fall through to the learner-selected mode.
        ai_line = self._line_next_move(fen, ai_opening_id)
        if ai_line:
            move = ai_line
        elif mode is Mode.guided:
            move = previews.guided.uci or previews.challenge.uci
        elif mode is Mode.sparring:
            move = previews.sparring.uci or previews.challenge.uci
        else:
            move = previews.challenge.uci or self._engine.random_legal_move(fen)
        name = self._catalog.name_for_line(moves_played)
        return AIMoveResponse(
            move=move,
            move_san=self._engine.uci_to_san(fen, move) if move else None,
            previews=previews,
            on_line=previews.guided.uci is not None,
            in_book=self._book.has_position(fen),
            eco=name[0] if name else None,
            name=name[1] if name else None,
        )

    async def _previews(
        self, fen: str, opening_id: str | None, think_ms: int
    ) -> ModePreviews:
        guided = self._line_next_move(fen, opening_id)
        sparring = self._book.top_move(fen)
        challenge = await self._sf.best_move(fen, think_ms=think_ms)
        return ModePreviews(
            guided=self._option(fen, guided),
            sparring=self._option(fen, sparring),
            challenge=self._option(fen, challenge),
        )

    def _line_next_move(self, fen: str, opening_id: str | None) -> str | None:
        if opening_id is None:
            return None
        entry = self._catalog.get(opening_id)
        if entry is None:
            return None
        index = self._find_in_line(fen, entry.moves)
        if index is None:
            return None
        next_index = index + 1
        if next_index < len(entry.moves):
            return entry.moves[next_index].uci
        return None

    def _find_in_line(self, fen: str, moves: list[MoveEntry]) -> int | None:
        if self._engine.fens_match_ignoring_clocks(fen, self._engine.STARTING_FEN):
            return -1
        for i, move in enumerate(moves):
            if self._engine.fens_match_ignoring_clocks(fen, move.fen):
                return i
        return None

    def _option(self, fen: str, uci: str | None) -> MoveOption:
        if not uci:
            return MoveOption(uci=None, san=None)
        return MoveOption(uci=uci, san=self._engine.uci_to_san(fen, uci))
