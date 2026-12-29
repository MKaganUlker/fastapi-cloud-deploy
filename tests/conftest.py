"""Runs against DATABASE_URL when set (PostgreSQL in CI), otherwise a temporary SQLite file.

The schema always comes from the Alembic migrations, so they are tested too.
"""

import os
import tempfile

import pytest

if "DATABASE_URL" not in os.environ:
    _tmp = tempfile.mkdtemp(prefix="notes-test-").replace("\\", "/")
    os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import NoteRow, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema():
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    yield cfg


@pytest.fixture(autouse=True)
def empty_table(schema):
    with SessionLocal() as s:
        s.query(NoteRow).delete()
        s.commit()


@pytest.fixture
def client():
    return TestClient(app)
