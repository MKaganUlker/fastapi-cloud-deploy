from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_ok():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_create_and_read_note():
    r = client.post("/notes", json={"title": "deploy", "body": "ship it"})
    assert r.status_code == 201
    note_id = r.json()["id"]
    assert client.get(f"/notes/{note_id}").json()["title"] == "deploy"


def test_missing_note_is_404():
    assert client.get("/notes/9999").status_code == 404


def test_empty_title_is_rejected():
    assert client.post("/notes", json={"title": ""}).status_code == 422
