import chess

from app.services.book_service import BookService


def test_top_move_from_start(book: BookService) -> None:
    # gm2001.bin weights 1.e4 highest from the start position.
    assert book.top_move(chess.STARTING_FEN) == "e2e4"


def test_has_position(book: BookService) -> None:
    assert book.has_position(chess.STARTING_FEN) is True


def test_weighted_moves_sorted(book: BookService) -> None:
    moves = book.weighted_moves(chess.STARTING_FEN)
    weights = [w for _, w in moves]
    assert weights == sorted(weights, reverse=True)


def test_missing_book_is_empty() -> None:
    svc = BookService("/nonexistent/book.bin")
    svc.load()
    assert svc.available is False
    assert svc.top_move(chess.STARTING_FEN) is None
