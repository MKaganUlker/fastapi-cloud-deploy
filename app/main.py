"""Small FastAPI service used as the deployable workload.

The service itself holds no state: notes live in PostgreSQL, so any number of
replicas can serve the same data.
"""

import os
from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import NoteRow, SessionLocal

APP_VERSION = os.getenv("APP_VERSION", "dev")
APP_ENV = os.getenv("APP_ENV", "local")

app = FastAPI(title="fastapi-cloud-deploy", version=APP_VERSION)


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


Db = Annotated[Session, Depends(get_session)]


class NoteIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=2000)


class Note(NoteIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


@app.get("/health")
def health() -> dict:
    """Liveness: the process answers. Does not touch the database, so an outage there
    does not make the platform restart healthy containers."""
    return {"status": "ok", "version": APP_VERSION, "env": APP_ENV}


@app.get("/ready")
def ready(db: Db) -> dict:
    """Readiness: only receive traffic while the database is reachable."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="database unavailable") from exc
    return {"status": "ready"}


@app.post("/notes", status_code=201, response_model=Note)
def create_note(data: NoteIn, db: Db) -> NoteRow:
    row = NoteRow(**data.model_dump())
    db.add(row)
    db.commit()
    return row


@app.get("/notes", response_model=list[Note])
def list_notes(db: Db, limit: Annotated[int, Field(ge=1, le=100)] = 50) -> list[NoteRow]:
    """Newest first."""
    return list(db.scalars(select(NoteRow).order_by(NoteRow.id.desc()).limit(limit)))


@app.get("/notes/{note_id}", response_model=Note)
def get_note(note_id: int, db: Db) -> NoteRow:
    row = db.get(NoteRow, note_id)
    if row is None:
        raise HTTPException(status_code=404, detail="note not found")
    return row
