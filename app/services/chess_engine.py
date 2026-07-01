"""Chess logic using python-chess — move validation, FEN handling, PGN parsing, Stockfish."""

import contextlib
import io
import shutil

import chess
import chess.engine
import chess.pgn


class ChessEngineService:
    STARTING_FEN = chess.STARTING_FEN

    def get_legal_moves(self, fen: str) -> list[str]:
        """Return all legal UCI moves from a position."""
        board = chess.Board(fen)
        return [move.uci() for move in board.legal_moves]

    def apply_moves(self, uci_moves: list[str]) -> chess.Board:
        """Apply a sequence of UCI moves from the starting position."""
        board = chess.Board()
        for uci in uci_moves:
            board.push_uci(uci)
        return board

    def fen_after_moves(self, uci_moves: list[str]) -> str:
        return self.apply_moves(uci_moves).fen()

    def uci_to_san(self, fen: str, uci: str) -> str | None:
        """Convert a UCI move string to SAN for the given position."""
        try:
            board = chess.Board(fen)
            move = chess.Move.from_uci(uci)
            return board.san(move)
        except Exception:
            return None

    def is_legal_move(self, fen: str, uci: str) -> bool:
        try:
            board = chess.Board(fen)
            move = chess.Move.from_uci(uci)
            return move in board.legal_moves
        except Exception:
            return False

    def parse_pgn(self, pgn_text: str) -> list[dict]:
        """Parse a PGN string into a list of move entries with FENs."""
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        if game is None:
            raise ValueError("Invalid PGN")

        moves = []
        board = game.board()

        for ply, node in enumerate(game.mainline(), start=1):
            move = node.move
            san = board.san(move)
            uci = move.uci()
            board.push(move)
            moves.append(
                {
                    "ply": ply,
                    "san": san,
                    "uci": uci,
                    "fen": board.fen(),
                    "comment": node.comment.strip() if node.comment else None,
                    "is_main_line": True,
                }
            )

        return moves

    def extract_pgn_headers(self, pgn_text: str) -> dict[str, str]:
        """Extract PGN headers (ECO, White, Black, Event, etc.)."""
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        if game is None:
            return {}
        return dict(game.headers)

    def fens_match_ignoring_clocks(self, fen1: str, fen2: str) -> bool:
        """Compare FENs ignoring half-move clock and full-move number."""
        return " ".join(fen1.split()[:4]) == " ".join(fen2.split()[:4])

    def random_legal_move(self, fen: str) -> str | None:
        """Pick a pseudo-random legal move (fallback when Stockfish unavailable)."""
        import random

        board = chess.Board(fen)
        legal = list(board.legal_moves)
        if not legal:
            return None
        center_squares = {chess.E4, chess.E5, chess.D4, chess.D5}
        good_moves = [m for m in legal if m.to_square in center_squares]
        captures = [m for m in legal if board.is_capture(m)]
        pool = good_moves or captures or legal
        return random.choice(pool).uci()


class StockfishService:
    """Persistent async Stockfish engine wrapper. Call start() on app startup."""

    # /usr/games is where Debian's stockfish package lands and is not on PATH.
    _STOCKFISH_PATHS = [
        "/usr/games/stockfish",
        "/usr/bin/stockfish",
        "/usr/local/bin/stockfish",
    ]

    def __init__(self) -> None:
        self._transport: chess.engine.Transport | None = None
        self._engine: chess.engine.Protocol | None = None

    async def start(self) -> None:
        path = shutil.which("stockfish")
        if path is None:
            for candidate in self._STOCKFISH_PATHS:
                if shutil.which(candidate):
                    path = candidate
                    break
        if path is None:
            return
        try:
            self._transport, self._engine = await chess.engine.popen_uci(path)
        except Exception:
            self._engine = None

    async def stop(self) -> None:
        if self._engine:
            with contextlib.suppress(Exception):
                await self._engine.quit()
            self._engine = None

    @property
    def available(self) -> bool:
        return self._engine is not None

    async def best_move(self, fen: str, think_ms: int = 100) -> str | None:
        """Return the best UCI move for the given position, or None if unavailable."""
        if not self._engine:
            return None
        try:
            board = chess.Board(fen)
            result = await self._engine.play(
                board, chess.engine.Limit(time=think_ms / 1000)
            )
            return result.move.uci() if result.move else None
        except Exception:
            return None

    async def evaluate(
        self, fen: str, think_ms: int = 100, multipv: int = 1
    ) -> list[tuple[int, str | None]] | None:
        """Top `multipv` lines as (score_cp, best_uci), score from the side to move's
        POV in centipawns (mate scored as a large value). None if unavailable."""
        if not self._engine:
            return None
        try:
            board = chess.Board(fen)
            info = await self._engine.analyse(
                board, chess.engine.Limit(time=think_ms / 1000), multipv=multipv
            )
            lines = info if isinstance(info, list) else [info]
            out: list[tuple[int, str | None]] = []
            for line in lines:
                score = line["score"].relative.score(mate_score=100_000)
                pv = line.get("pv")
                out.append((score, pv[0].uci() if pv else None))
            return out
        except Exception:
            return None
