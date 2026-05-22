"""Business logic for opening lookup, AI moves, and PGN import."""

from datetime import datetime, timezone

from app.models.opening import Opening
from app.repositories.opening_repository import OpeningRepository
from app.schemas.game import AnalyzeResponse, AIMoveResponse
from app.schemas.opening import ImportOpeningRequest
from app.services.chess_engine import ChessEngineService, StockfishService


class OpeningService:
    def __init__(
        self,
        repo: OpeningRepository,
        engine: ChessEngineService,
        stockfish: StockfishService,
    ) -> None:
        self._repo = repo
        self._engine = engine
        self._sf = stockfish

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
        Return the optimal next move for the learner and the expected counter.
        - In-book: pulls from the stored opening sequence.
        - Off-book: uses Stockfish so the purple hint never disappears.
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
            # Off book — ask Stockfish for the best move hint
            sf_move = await self._sf.best_move(fen, think_ms=80)
            sf_san = self._engine.uci_to_san(fen, sf_move) if sf_move else None
            return AnalyzeResponse(
                is_in_opening=False,
                optimal_move=sf_move,
                optimal_move_san=sf_san,
                counter_move=None,
                counter_move_san=None,
                legal_moves=legal_moves,
                opening_move_index=len(moves_played),
                message="Off book — Stockfish recommendation" if sf_move else "Off book",
            )

        # In book: next move in the sequence is the theory optimal
        next_index = move_index + 1
        optimal_move = None
        optimal_move_san = None
        counter_move = None
        counter_move_san = None

        if next_index < len(moves):
            theory = moves[next_index]
            optimal_move = theory["uci"]
            optimal_move_san = theory["san"]
        else:
            # End of stored book — Stockfish continues the hint seamlessly
            optimal_move = await self._sf.best_move(fen, think_ms=80)
            optimal_move_san = self._engine.uci_to_san(fen, optimal_move) if optimal_move else None

        # Counter move is the opponent's response two plies ahead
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
        Return the AI's next move.
        - countering_enabled=True  → Stockfish plays the actual best response
        - countering_enabled=False → follows opening theory (plays into the opening)
        Off-book always falls back to Stockfish regardless of the toggle.
        """
        opening_doc = await self._repo.find_by_id(opening_id)
        if not opening_doc:
            return AIMoveResponse(move=None, move_san=None, is_in_opening=False)

        moves = opening_doc.get("moves", [])
        move_index = self._find_position_in_opening(fen, moves)

        if move_index is not None:
            next_index = move_index + 1
            if next_index < len(moves):
                if not countering_enabled:
                    # Practice mode: follow the book
                    book_entry = moves[next_index]
                    return AIMoveResponse(
                        move=book_entry["uci"],
                        move_san=book_entry["san"],
                        is_in_opening=True,
                    )
                # Counter mode: Stockfish finds the sharpest reply
                sf_move = await self._sf.best_move(fen, think_ms=150)
                if sf_move:
                    return AIMoveResponse(
                        move=sf_move,
                        move_san=self._engine.uci_to_san(fen, sf_move),
                        is_in_opening=True,
                    )
                # Stockfish unavailable — fall back to book
                book_entry = moves[next_index]
                return AIMoveResponse(
                    move=book_entry["uci"],
                    move_san=book_entry["san"],
                    is_in_opening=True,
                )

        # Off book: always use Stockfish
        sf_move = await self._sf.best_move(fen, think_ms=150)
        if sf_move:
            return AIMoveResponse(
                move=sf_move,
                move_san=self._engine.uci_to_san(fen, sf_move),
                is_in_opening=False,
            )
        # Last resort fallback
        fallback = self._engine.random_legal_move(fen)
        return AIMoveResponse(
            move=fallback,
            move_san=self._engine.uci_to_san(fen, fallback) if fallback else None,
            is_in_opening=False,
        )

    def _find_position_in_opening(self, fen: str, moves: list[dict]) -> int | None:
        if self._engine.fens_match_ignoring_clocks(fen, self._engine.STARTING_FEN):
            return -1
        for i, move in enumerate(moves):
            if self._engine.fens_match_ignoring_clocks(fen, move["fen"]):
                return i
        return None
