"""Gameplay logic: per-mode AI moves, learner hints, and live opening naming.

Three opponent modes share one position-based view of the board:
- guided    → the next move in the selected opening line
- sparring  → the most common book move (Polyglot weight)
- challenge → Stockfish's strongest move

Off the line / out of book, each mode falls back to the engine so play never stalls.
"""

import math

import chess

from app.models.opening import MoveEntry
from app.schemas.game import (
    AIMoveResponse,
    AnalyzeResponse,
    Mode,
    ModePreviews,
    MoveOption,
    MoveReview,
    ReviewResponse,
)
from app.services.book_service import BookService
from app.services.catalog_service import OpeningCatalogService
from app.services.chess_engine import ChessEngineService, StockfishService

_CHALLENGE_THINK_MS = 150
_PREVIEW_THINK_MS = 120

_PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def _material(board: chess.Board, color: chess.Color) -> int:
    """Material balance from `color`'s point of view."""
    return sum(
        val * (len(board.pieces(pt, color)) - len(board.pieces(pt, not color)))
        for pt, val in _PIECE_VALUES.items()
    )


def _win_pct(cp: int) -> float:
    """Expected score (0-100) for the side to move, from a centipawn eval."""
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def _move_accuracy(win_before: float, win_after: float) -> float:
    """Lichess-style per-move accuracy from the drop in win expectancy."""
    drop = max(0.0, win_before - win_after)
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * drop) - 3.1669))


def classify_move(
    cpl: int, is_best: bool, is_only_good: bool, is_sacrifice: bool
) -> str:
    if is_best:
        if is_sacrifice:
            return "brilliant"
        if is_only_good:
            return "great"
        return "best"
    if cpl <= 20:
        return "excellent"
    if cpl <= 50:
        return "good"
    if cpl <= 100:
        return "inaccuracy"
    if cpl <= 200:
        return "mistake"
    return "blunder"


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

    async def review(self, moves: list[str], think_ms: int) -> ReviewResponse:
        board = chess.Board()
        sans: list[str | None] = []
        fens = [board.fen()]
        valid: list[str] = []
        for uci in moves:
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                break
            if move not in board.legal_moves:
                break
            sans.append(board.san(move))
            board.push(move)
            valid.append(uci)
            fens.append(board.fen())

        if not self._sf.available:
            return ReviewResponse(
                engine_available=False,
                moves=[
                    MoveReview(
                        ply=i + 1,
                        uci=u,
                        san=sans[i],
                        classification="unknown",
                        cpl=0,
                        best_uci=None,
                        best_san=None,
                    )
                    for i, u in enumerate(valid)
                ],
            )

        evals = [
            await self._sf.evaluate(fen, think_ms=think_ms, multipv=2) for fen in fens
        ]

        reviews: list[MoveReview] = []
        accuracy: dict[chess.Color, list[float]] = {chess.WHITE: [], chess.BLACK: []}
        for i, uci in enumerate(valid):
            pre, post = evals[i], evals[i + 1]
            mover = chess.Board(fens[i]).turn
            best_cp, best_uci = pre[0] if pre else (0, None)
            second_cp = pre[1][0] if pre and len(pre) > 1 else None
            eval_after = -(post[0][0] if post else 0)  # mover's POV after the move
            cpl = min(1000, max(0, best_cp - eval_after))
            is_best = best_uci is not None and uci == best_uci
            is_only_good = (
                is_best
                and second_cp is not None
                and best_cp - second_cp >= 100
                and abs(best_cp) < 300
            )
            is_sacrifice = is_best and self._is_sacrifice(
                fens[i], fens[i + 1], post, eval_after
            )
            reviews.append(
                MoveReview(
                    ply=i + 1,
                    uci=uci,
                    san=sans[i],
                    classification=classify_move(
                        cpl, is_best, is_only_good, is_sacrifice
                    ),
                    cpl=cpl,
                    best_uci=best_uci,
                    best_san=self._engine.uci_to_san(fens[i], best_uci)
                    if best_uci
                    else None,
                )
            )
            accuracy[mover].append(
                _move_accuracy(_win_pct(best_cp), _win_pct(eval_after))
            )

        def avg(xs: list[float]) -> float | None:
            return round(sum(xs) / len(xs), 1) if xs else None

        return ReviewResponse(
            engine_available=True,
            moves=reviews,
            white_accuracy=avg(accuracy[chess.WHITE]),
            black_accuracy=avg(accuracy[chess.BLACK]),
        )

    def _is_sacrifice(
        self,
        fen_before: str,
        fen_after: str,
        post_eval: list[tuple[int, str | None]] | None,
        eval_after: int,
    ) -> bool:
        """A best move that concedes >=~a minor piece through the forced reply yet
        keeps the position playable — a working sacrifice (best-effort heuristic)."""
        if eval_after < -50 or not post_eval or post_eval[0][1] is None:
            return False
        before = chess.Board(fen_before)
        mover = before.turn
        after = chess.Board(fen_after)
        try:
            after.push(chess.Move.from_uci(post_eval[0][1]))
        except ValueError:
            return False
        return _material(before, mover) - _material(after, mover) >= 2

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
