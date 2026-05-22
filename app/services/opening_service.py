"""Business logic for opening lookup, AI moves, and PGN import."""

from datetime import datetime, timezone

from app.models.opening import Opening
from app.repositories.opening_repository import OpeningRepository
from app.schemas.game import AnalyzeResponse, AIMoveResponse
from app.schemas.opening import ImportOpeningRequest
from app.services.chess_engine import ChessEngineService


class OpeningService:
    def __init__(
        self,
        repo: OpeningRepository,
        engine: ChessEngineService,
    ) -> None:
        self._repo = repo
        self._engine = engine

    async def list_openings(self) -> list[dict]:
        docs = await self._repo.find_all_summaries()
        return [
            {
                "id": doc["_id"],
                "eco": doc["eco"],
                "name": doc["name"],
                "description": doc.get("description"),
                "user_plays": doc.get("user_plays", "white"),
                "tags": doc.get("tags", []),
                "move_count": len(doc.get("moves", [])),
            }
            for doc in docs
        ]

    async def get_opening(self, opening_id: str) -> dict | None:
        return await self._repo.find_by_id(opening_id)

    async def import_opening(self, req: ImportOpeningRequest) -> str:
        """Parse a PGN string and store the opening in the database."""
        moves_raw = self._engine.parse_pgn(req.pgn)
        headers = self._engine.extract_pgn_headers(req.pgn)

        eco = req.eco or headers.get("ECO", "???")
        name = req.name or headers.get("Event") or headers.get("White", "Unknown Opening")

        opening = Opening(
            eco=eco,
            name=name,
            description=req.description,
            pgn=req.pgn.strip(),
            user_plays=req.user_plays,
            moves=moves_raw,  # type: ignore[arg-type]
            tags=req.tags,
            created_at=datetime.now(timezone.utc),
        )
        return await self._repo.insert(opening.to_doc())

    async def delete_opening(self, opening_id: str) -> bool:
        return await self._repo.delete_by_id(opening_id)

    async def analyze_position(
        self,
        opening_id: str,
        fen: str,
        moves_played: list[str],
        countering_enabled: bool,
    ) -> AnalyzeResponse:
        """
        Given the current board state, determine:
        - Whether we're still in the opening book
        - The optimal next move for the learner
        - The expected opponent counter-move
        """
        opening_doc = await self._repo.find_by_id(opening_id)
        legal_moves = self._engine.get_legal_moves(fen)

        if not opening_doc:
            return AnalyzeResponse(
                is_in_opening=False,
                optimal_move=None,
                optimal_move_san=None,
                counter_move=None,
                counter_move_san=None,
                legal_moves=legal_moves,
                opening_move_index=0,
                message="Opening not found",
            )

        moves = opening_doc.get("moves", [])
        move_index = self._find_position_in_opening(fen, moves)

        if move_index is None:
            # Off book
            return AnalyzeResponse(
                is_in_opening=False,
                optimal_move=None,
                optimal_move_san=None,
                counter_move=None,
                counter_move_san=None,
                legal_moves=legal_moves,
                opening_move_index=len(moves_played),
                message="Off book — no opening hint available",
            )

        # The next move in the sequence is the optimal move for the current side
        next_index = move_index + 1
        optimal_move = None
        optimal_move_san = None
        counter_move = None
        counter_move_san = None

        if next_index < len(moves):
            theory_move = moves[next_index]
            optimal_move = theory_move["uci"]
            optimal_move_san = theory_move["san"]

        # Counter move is two moves ahead (opponent's response to optimal)
        counter_index = next_index + 1
        if counter_index < len(moves):
            counter = moves[counter_index]
            counter_move = counter["uci"]
            counter_move_san = counter["san"]

        return AnalyzeResponse(
            is_in_opening=True,
            optimal_move=optimal_move,
            optimal_move_san=optimal_move_san,
            counter_move=counter_move,
            counter_move_san=counter_move_san,
            legal_moves=legal_moves,
            opening_move_index=move_index,
        )

    async def get_ai_move(
        self,
        opening_id: str,
        fen: str,
        moves_played: list[str],
        countering_enabled: bool,
    ) -> AIMoveResponse:
        """
        Return the AI's next move UCI string.
        - countering_enabled=True  → opponent plays best counter (theory or heuristic)
        - countering_enabled=False → opponent plays into the opening (follows book)
        In both cases: if in book, follow theory; if off book, use fallback.
        """
        opening_doc = await self._repo.find_by_id(opening_id)
        if not opening_doc:
            return AIMoveResponse(move=None, move_san=None, is_in_opening=False)

        moves = opening_doc.get("moves", [])
        move_index = self._find_position_in_opening(fen, moves)

        if move_index is not None:
            next_index = move_index + 1
            if next_index < len(moves):
                ai_move_entry = moves[next_index]
                return AIMoveResponse(
                    move=ai_move_entry["uci"],
                    move_san=ai_move_entry["san"],
                    is_in_opening=True,
                )

        # Off book: use heuristic fallback
        fallback_uci = self._engine.random_legal_move(fen)
        fallback_san = (
            self._engine.uci_to_san(fen, fallback_uci) if fallback_uci else None
        )
        return AIMoveResponse(
            move=fallback_uci,
            move_san=fallback_san,
            is_in_opening=False,
        )

    def _find_position_in_opening(
        self, fen: str, moves: list[dict]
    ) -> int | None:
        """
        Return the index of the last move that led to `fen` in the moves list.
        -1 means we're at the starting position (before any move in the opening).
        None means the position is not in this opening's book.
        """
        # Check if this is the starting position
        if self._engine.fens_match_ignoring_clocks(fen, self._engine.STARTING_FEN):
            return -1

        for i, move in enumerate(moves):
            if self._engine.fens_match_ignoring_clocks(fen, move["fen"]):
                return i

        return None
