"""Chess logic using python-chess — move validation, FEN handling, PGN parsing."""

import chess
import chess.pgn
import io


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
        ply = 0

        for node in game.mainline():
            move = node.move
            san = board.san(move)
            uci = move.uci()
            board.push(move)
            ply += 1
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
        """Pick a pseudo-random legal move (fallback when off book)."""
        import random

        board = chess.Board(fen)
        legal = list(board.legal_moves)
        if not legal:
            return None
        # Prefer captures and center moves as a simple heuristic
        center_squares = {chess.E4, chess.E5, chess.D4, chess.D5}
        good_moves = [m for m in legal if m.to_square in center_squares]
        captures = [m for m in legal if board.is_capture(m)]
        pool = good_moves or captures or legal
        return random.choice(pool).uci()
