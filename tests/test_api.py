import chess
from fastapi.testclient import TestClient

from app.main import app


def test_health_list_and_analyze() -> None:
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}

        listing = client.get("/api/openings", params={"search": "Italian", "limit": 5})
        assert listing.status_code == 200
        items = listing.json()
        assert len(items) >= 1
        opening_id = items[0]["id"]

        detail = client.get(f"/api/openings/{opening_id}")
        assert detail.status_code == 200
        assert detail.json()["id"] == opening_id

        analyze = client.post(
            "/api/game/analyze",
            json={"fen": chess.STARTING_FEN, "moves_played": [], "opening_id": None},
        )
        assert analyze.status_code == 200
        body = analyze.json()
        assert body["previews"]["sparring"]["uci"] == "e2e4"
        assert body["in_book"] is True


def test_unknown_opening_returns_404() -> None:
    with TestClient(app) as client:
        assert client.get("/api/openings/does-not-exist").status_code == 404
