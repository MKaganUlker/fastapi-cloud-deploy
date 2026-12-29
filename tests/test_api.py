from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app, get_session


def test_health_reports_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ready_when_database_answers(client):
    assert client.get("/ready").status_code == 200


def test_database_outage_fails_readiness_but_not_liveness(client):
    class BrokenSession:
        def execute(self, *_):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_session] = BrokenSession
    try:
        assert client.get("/ready").status_code == 503
        assert client.get("/health").status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_note_is_visible_to_another_client(client):
    r = client.post("/notes", json={"title": "deploy", "body": "ship it"})
    assert r.status_code == 201
    seen = TestClient(app).get(f"/notes/{r.json()['id']}").json()
    assert (seen["title"], seen["body"]) == ("deploy", "ship it")


def test_list_is_newest_first_and_limited(client):
    for t in ["one", "two", "three"]:
        client.post("/notes", json={"title": t})
    assert [n["title"] for n in client.get("/notes?limit=2").json()] == ["three", "two"]


def test_missing_note_is_404(client):
    assert client.get("/notes/999999").status_code == 404


def test_empty_title_is_rejected(client):
    assert client.post("/notes", json={"title": ""}).status_code == 422


def test_migrations_match_the_models(schema):
    command.check(schema)
