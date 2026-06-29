"""Weighted opening-move lookups backed by a Polyglot (.bin) book."""

import chess
import chess.polyglot


class BookService:
    def __init__(self, book_path: str) -> None:
        self._path = book_path
        self._reader: chess.polyglot.MemoryMappedReader | None = None

    def load(self) -> None:
        try:
            self._reader = chess.polyglot.open_reader(self._path)
        except FileNotFoundError:
            self._reader = None

    def close(self) -> None:
        if self._reader is not None:
            self._reader.close()
            self._reader = None

    @property
    def available(self) -> bool:
        return self._reader is not None

    def weighted_moves(self, fen: str) -> list[tuple[str, int]]:
        """All book moves from a position as (uci, weight), highest weight first."""
        if self._reader is None:
            return []
        try:
            board = chess.Board(fen)
        except ValueError:
            return []
        entries = [(e.move.uci(), e.weight) for e in self._reader.find_all(board)]
        entries.sort(key=lambda m: m[1], reverse=True)
        return entries

    def top_move(self, fen: str) -> str | None:
        moves = self.weighted_moves(fen)
        return moves[0][0] if moves else None

    def has_position(self, fen: str) -> bool:
        return bool(self.weighted_moves(fen))
