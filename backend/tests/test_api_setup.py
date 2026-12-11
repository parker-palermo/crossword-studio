"""Configuration and HTTP application integration tests."""

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app import __version__
from app.config import Settings
from app.main import create_app
from app.server import main
from app.storage.repository import DEFAULT_DATABASE, PuzzleRepository


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(database_path=tmp_path / "test.sqlite3")


def test_default_settings() -> None:
    config = Settings()

    assert config.database_path == DEFAULT_DATABASE
    assert config.host == "127.0.0.1"
    assert config.port == 8000
    assert config.frontend_origin == "http://localhost:5173"


def test_environment_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CROSSWORD_DATABASE", "test.db")
    monkeypatch.setenv("CROSSWORD_HOST", "localhost")
    monkeypatch.setenv("CROSSWORD_PORT", "9000")
    monkeypatch.setenv(
        "CROSSWORD_FRONTEND_ORIGIN",
        "http://localhost:3000",
    )

    config = Settings.from_env()

    assert config.database_path == Path("test.db")
    assert config.host == "localhost"
    assert config.port == 9000
    assert config.frontend_origin == "http://localhost:3000"


@pytest.mark.parametrize("port", [0, -1, 65536])
def test_invalid_port(port: int) -> None:
    with pytest.raises(ValueError, match="Port"):
        Settings(port=port)


@pytest.mark.parametrize("port", [1, 65535])
def test_boundary_ports(port: int) -> None:
    assert Settings(port=port).port == port


def test_invalid_environment_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CROSSWORD_PORT", "invalid")

    with pytest.raises(ValueError):
        Settings.from_env()


def test_health(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "application": "crossword-studio",
        "version": __version__,
    }


def test_database_created_on_startup(settings: Settings) -> None:
    application = create_app(settings)

    assert not settings.database_path.exists()

    with TestClient(application):
        assert settings.database_path.is_file()
        assert isinstance(
            application.state.repository,
            PuzzleRepository,
        )


def test_openapi(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/health" in response.json()["paths"]
    assert response.json()["info"]["version"] == __version__


def test_documentation(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/redoc").status_code == 200


def test_unknown_route(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        assert client.get("/missing").status_code == 404


def test_allowed_origin(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.options(
            "/api/health",
            headers={
                "Origin": settings.frontend_origin,
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == settings.frontend_origin


def test_disallowed_origin(settings: Settings) -> None:
    with TestClient(create_app(settings)) as client:
        response = client.options(
            "/api/health",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_independent_application_instances(tmp_path: Path) -> None:
    first = create_app(Settings(database_path=tmp_path / "first.db"))
    second = create_app(Settings(database_path=tmp_path / "second.db"))

    with TestClient(first), TestClient(second):
        assert first.state.repository.path != second.state.repository.path


def test_default_application_factory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "environment.db"
    monkeypatch.setenv("CROSSWORD_DATABASE", str(path))

    with TestClient(create_app()) as client:
        assert client.get("/api/health").status_code == 200
        assert path.is_file()


def test_server_launcher() -> None:
    with (
        patch("app.server.Settings.from_env") as config,
        patch("app.server.uvicorn.run") as run,
    ):
        config.return_value = Settings(port=9000)
        main()

        run.assert_called_once_with(
            "app.main:create_app",
            factory=True,
            host="127.0.0.1",
            port=9000,
        )
