from pathlib import Path

from pydantic_settings import BaseSettings

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class Settings(BaseSettings):
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    book_path: str = str(_DATA_DIR / "book.bin")
    openings_dir: str = str(_DATA_DIR / "openings")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
