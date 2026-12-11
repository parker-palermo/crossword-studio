"""Application configuration."""

import os
from dataclasses import dataclass
from pathlib import Path

from app.storage.repository import DEFAULT_DATABASE


@dataclass(frozen=True, slots=True)
class Settings:
    database_path: Path = DEFAULT_DATABASE
    host: str = "127.0.0.1"
    port: int = 8000
    frontend_origin: str = "http://localhost:5173"

    def __post_init__(self) -> None:
        if not 1 <= self.port <= 65535:
            raise ValueError("Port must be between 1 and 65535")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_path=Path(
                os.getenv(
                    "CROSSWORD_DATABASE",
                    str(DEFAULT_DATABASE),
                )
            ),
            host=os.getenv("CROSSWORD_HOST", "127.0.0.1"),
            port=int(os.getenv("CROSSWORD_PORT", "8000")),
            frontend_origin=os.getenv(
                "CROSSWORD_FRONTEND_ORIGIN",
                "http://localhost:5173",
            ),
        )
