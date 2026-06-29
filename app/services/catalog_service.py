"""The named-opening catalog, loaded from the lichess chess-openings TSV files.

Each TSV row is one named line (eco, name, pgn). On load we expand every line into
its move list (so positions can be matched by FEN) and index each line's terminal
position so the current opening can be named live as moves are played.
"""

from __future__ import annotations

import csv
from pathlib import Path

import chess

from app.models.opening import CatalogEntry, MoveEntry
from app.services.chess_engine import ChessEngineService


def _fen4(fen: str) -> str:
    return " ".join(fen.split()[:4])


class OpeningCatalogService:
    def __init__(self, openings_dir: str, engine: ChessEngineService) -> None:
        self._dir = Path(openings_dir)
        self._engine = engine
        self._entries: list[CatalogEntry] = []
        self._by_id: dict[str, CatalogEntry] = {}
        self._name_by_fen: dict[str, tuple[str, str]] = {}

    def load(self) -> None:
        entries: list[CatalogEntry] = []
        name_by_fen: dict[str, tuple[str, str]] = {}
        for tsv in sorted(self._dir.glob("*.tsv")):
            with tsv.open(encoding="utf-8") as fh:
                for row in csv.DictReader(fh, delimiter="\t"):
                    pgn = row["pgn"].strip()
                    moves = [
                        MoveEntry(
                            ply=m["ply"], san=m["san"], uci=m["uci"], fen=m["fen"]
                        )
                        for m in self._engine.parse_pgn(pgn)
                    ]
                    entry = CatalogEntry(
                        id=str(len(entries)),
                        eco=row["eco"].strip(),
                        name=row["name"].strip(),
                        pgn=pgn,
                        moves=moves,
                    )
                    entries.append(entry)
                    if moves:
                        name_by_fen.setdefault(
                            _fen4(moves[-1].fen), (entry.eco, entry.name)
                        )
        self._entries = entries
        self._by_id = {e.id: e for e in entries}
        self._name_by_fen = name_by_fen

    def list(self, search: str | None = None, limit: int = 100) -> list[CatalogEntry]:
        items = self._entries
        if search:
            q = search.lower()
            items = [e for e in items if q in e.name.lower() or q in e.eco.lower()]
        return items[:limit]

    def get(self, opening_id: str) -> CatalogEntry | None:
        return self._by_id.get(opening_id)

    def name_for_line(self, uci_moves: list[str]) -> tuple[str, str] | None:
        """Deepest named opening that is a prefix of the moves played, or None."""
        board = chess.Board()
        best: tuple[str, str] | None = None
        for uci in uci_moves:
            try:
                board.push_uci(uci)
            except (ValueError, AssertionError):
                break
            hit = self._name_by_fen.get(_fen4(board.fen()))
            if hit is not None:
                best = hit
        return best
