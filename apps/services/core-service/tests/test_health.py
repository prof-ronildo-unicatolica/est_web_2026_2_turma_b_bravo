"""Testes da rota GET /health (PostgreSQL + MongoDB)."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.database import get_db, get_mongo_db
from app.main import app

URL = "/api/v1/health"


def _db(falha=False):
    db = MagicMock()
    if falha:
        db.execute.side_effect = Exception("postgres fora do ar")
    return db


def _mongo(falha=False):
    mongo = MagicMock()
    mongo.command = AsyncMock()
    if falha:
        mongo.command.side_effect = Exception("mongo fora do ar")
    return mongo


@pytest.fixture
def client_health():
    """Cliente com get_db e get_mongo_db substituiveis por teste."""

    def configurar(db, mongo):
        app.dependency_overrides[get_db] = lambda: db
        app.dependency_overrides[get_mongo_db] = lambda: mongo
        return TestClient(app)

    yield configurar
    app.dependency_overrides.clear()


def test_health_tudo_saudavel(client_health):
    r = client_health(_db(), _mongo()).get(URL)

    assert r.status_code == 200
    assert r.json() == {
        "status": "healthy",
        "postgres": "healthy",
        "mongodb": "healthy",
    }


def test_health_postgres_fora_retorna_503(client_health):
    r = client_health(_db(falha=True), _mongo()).get(URL)

    assert r.status_code == 503
    detalhe = r.json()["detail"]
    assert detalhe["status"] == "unhealthy"
    assert detalhe["postgres"].startswith("error:")
    assert detalhe["mongodb"] == "healthy"


def test_health_mongo_fora_retorna_503(client_health):
    r = client_health(_db(), _mongo(falha=True)).get(URL)

    assert r.status_code == 503
    detalhe = r.json()["detail"]
    assert detalhe["postgres"] == "healthy"
    assert detalhe["mongodb"].startswith("error:")


def test_health_os_dois_fora_retorna_503(client_health):
    r = client_health(_db(falha=True), _mongo(falha=True)).get(URL)

    assert r.status_code == 503
    detalhe = r.json()["detail"]
    assert detalhe["postgres"].startswith("error:")
    assert detalhe["mongodb"].startswith("error:")