import pytest
from fastapi.testclient import TestClient

from backend import db, main


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test_stok.db"


@pytest.fixture
def client(db_path):
    app = main.create_app(db_path=db_path)
    with TestClient(app) as tc:
        yield tc


@pytest.fixture
def conn(db_path):
    c = db.connect(db_path)
    db.init_schema(c)
    try:
        yield c
    finally:
        c.close()
