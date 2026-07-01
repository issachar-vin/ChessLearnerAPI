import asyncio

import chess

from app.schemas.game import Mode
from app.services.catalog_service import OpeningCatalogService
from app.services.game_service import GameService, classify_move


def _italian(catalog: OpeningCatalogService):
    return next(e for e in catalog.list("Italian Game", 500) if len(e.moves) >= 2)


def test_guided_preview_follows_line(
    game_service: GameService, catalog: OpeningCatalogService
) -> None:
    entry = _italian(catalog)
    fen_after_first = entry.moves[0].fen
    resp = asyncio.run(
        game_service.analyze(
            fen=fen_after_first,
            moves_played=[entry.moves[0].uci],
            opening_id=entry.id,
        )
    )
    assert resp.on_line is True
    assert resp.previews.guided.uci == entry.moves[1].uci
    assert resp.recommended.uci == entry.moves[1].uci


def test_sparring_preview_from_start(game_service: GameService) -> None:
    resp = asyncio.run(game_service.analyze(chess.STARTING_FEN, [], None))
    assert resp.previews.sparring.uci == "e2e4"
    assert resp.in_book is True
    assert resp.on_line is False


def test_ai_move_sparring_uses_book(game_service: GameService) -> None:
    resp = asyncio.run(
        game_service.ai_move(chess.STARTING_FEN, [], Mode.sparring, None)
    )
    assert resp.move == "e2e4"


def test_ai_move_challenge_falls_back_without_engine(
    game_service: GameService,
) -> None:
    # No Stockfish in tests, so challenge falls back to a legal engine move.
    resp = asyncio.run(
        game_service.ai_move(chess.STARTING_FEN, [], Mode.challenge, None)
    )
    legal = {m.uci() for m in chess.Board().legal_moves}
    assert resp.move in legal


def test_ai_move_guided_uses_line(
    game_service: GameService, catalog: OpeningCatalogService
) -> None:
    entry = _italian(catalog)
    resp = asyncio.run(
        game_service.ai_move(
            fen=entry.moves[0].fen,
            moves_played=[entry.moves[0].uci],
            mode=Mode.guided,
            opening_id=entry.id,
        )
    )
    assert resp.move == entry.moves[1].uci


def test_classify_move_tiers() -> None:
    assert (
        classify_move(0, is_best=True, is_only_good=False, is_sacrifice=True)
        == "brilliant"
    )
    assert (
        classify_move(0, is_best=True, is_only_good=True, is_sacrifice=False) == "great"
    )
    assert (
        classify_move(0, is_best=True, is_only_good=False, is_sacrifice=False) == "best"
    )
    assert (
        classify_move(15, is_best=False, is_only_good=False, is_sacrifice=False)
        == "excellent"
    )
    assert (
        classify_move(40, is_best=False, is_only_good=False, is_sacrifice=False)
        == "good"
    )
    assert (
        classify_move(80, is_best=False, is_only_good=False, is_sacrifice=False)
        == "inaccuracy"
    )
    assert (
        classify_move(150, is_best=False, is_only_good=False, is_sacrifice=False)
        == "mistake"
    )
    assert (
        classify_move(600, is_best=False, is_only_good=False, is_sacrifice=False)
        == "blunder"
    )


def test_review_without_engine_lists_moves(game_service: GameService) -> None:
    # No Stockfish in tests: review still validates and names every move.
    resp = asyncio.run(game_service.review(["e2e4", "e7e5"], think_ms=50))
    assert resp.engine_available is False
    assert [m.san for m in resp.moves] == ["e4", "e5"]
    assert all(m.classification == "unknown" for m in resp.moves)


def test_ai_move_opening_bias_overrides_mode(
    game_service: GameService, catalog: OpeningCatalogService
) -> None:
    # While in the opponent's chosen opening, the bias wins over the requested mode.
    entry = _italian(catalog)
    resp = asyncio.run(
        game_service.ai_move(
            fen=entry.moves[0].fen,
            moves_played=[entry.moves[0].uci],
            mode=Mode.challenge,
            opening_id=None,
            ai_opening_id=entry.id,
        )
    )
    assert resp.move == entry.moves[1].uci
