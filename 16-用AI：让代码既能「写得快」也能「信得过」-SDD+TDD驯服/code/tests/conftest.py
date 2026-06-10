import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import app  # noqa: E402


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "todos_test.db"
    # 应用读取 TODO_DB_PATH，因此每个测试都能使用全新的数据库文件。 / The app reads TODO_DB_PATH so each test gets a fresh database file.
    monkeypatch.setenv("TODO_DB_PATH", str(path))
    return path


@pytest.fixture()
def client(db_path):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def create_user(client):
    def _create_user(username="alice"):
        response = client.post("/users", json={"username": username})
        assert response.status_code == 201
        return response.json()

    return _create_user


@pytest.fixture()
def create_team(client):
    def _create_team(name="Engineering"):
        response = client.post("/teams", json={"name": name})
        assert response.status_code == 201
        return response.json()

    return _create_team
