"""Database access. PostgreSQL in every deployment; tests may point DATABASE_URL at SQLite."""

import os
from datetime import datetime, timezone

from sqlalchemy import URL, DateTime, String, Text, create_engine, make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def database_url() -> URL:
    """DATABASE_URL wins; otherwise the URL is built from DB_* parts.

    The parts exist because Kubernetes and ECS inject the password as a separate secret,
    and URL.create escapes any special characters in it.
    """
    if url := os.getenv("DATABASE_URL"):
        return make_url(url)
    return URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "app"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "notes"),
    )


engine = create_engine(database_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class NoteRow(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
