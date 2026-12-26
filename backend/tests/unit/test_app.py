from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<div id=root></div>", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    return TestClient(create_app(Settings(frontend_dist=dist)))


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.head("/health").status_code == 200


def test_react_routes_return_the_index_page(client: TestClient) -> None:
    assert "id=root" in client.get("/orders/123").text


@pytest.mark.parametrize("path", ["/api/unknown"])
def test_backend_paths_never_fall_back_to_react(client: TestClient, path: str) -> None:
    assert client.get(path, follow_redirects=False).status_code == 404


def test_cannot_read_files_outside_the_build(client: TestClient) -> None:
    assert client.get("/%2e%2e/secret.txt").text != "secret"
