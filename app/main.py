"""Small FastAPI service used as the deployable workload.

State is kept in memory on purpose: the point of this repository is the
container, infrastructure and deployment pipeline around the service.
"""

import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "dev")
APP_ENV = os.getenv("APP_ENV", "local")

app = FastAPI(title="fastapi-cloud-deploy", version=APP_VERSION)


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=2000)


class Note(NoteIn):
    id: int
    created_at: datetime


_notes: dict[int, Note] = {}


@app.get("/health")
def health() -> dict:
    """Liveness/readiness probe used by ECS, the load balancer and Kubernetes."""
    return {"status": "ok", "version": APP_VERSION, "env": APP_ENV}


@app.post("/notes", status_code=201, response_model=Note)
def create_note(data: NoteIn) -> Note:
    note = Note(id=len(_notes) + 1, created_at=datetime.now(timezone.utc), **data.model_dump())
    _notes[note.id] = note
    return note


@app.get("/notes", response_model=list[Note])
def list_notes() -> list[Note]:
    return list(_notes.values())


@app.get("/notes/{note_id}", response_model=Note)
def get_note(note_id: int) -> Note:
    if note_id not in _notes:
        raise HTTPException(status_code=404, detail="note not found")
    return _notes[note_id]
