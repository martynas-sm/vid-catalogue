import os
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(raw_url: str) -> str:
    if raw_url.startswith("postgres://"):
        return "postgresql+psycopg://" + raw_url[len("postgres://") :]
    if raw_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + raw_url[len("postgresql://") :]
    return raw_url


_raw_db_url = os.getenv("DATABASE_URL", "").strip()
if _raw_db_url:
    SQLALCHEMY_DATABASE_URL = _normalize_database_url(_raw_db_url)
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=300,
    )
else:
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{BASE_DIR / 'app.db'}"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )

IS_POSTGRES: bool = engine.dialect.name == "postgresql"


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    import models  # noqa: F401
    from models.base import Base

    if IS_POSTGRES:
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    if inspector.has_table("annotations"):
        existing_cols = {col["name"] for col in inspector.get_columns("annotations")}
        if "embedding" not in existing_cols:
            with engine.begin() as conn:
                if IS_POSTGRES:
                    conn.execute(
                        text(
                            "ALTER TABLE annotations ADD COLUMN IF NOT EXISTS embedding vector(768)"
                        )
                    )
                else:
                    conn.execute(text("ALTER TABLE annotations ADD COLUMN embedding TEXT"))

    if IS_POSTGRES:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_transcript_chunks_embedding_hnsw "
                    "ON transcript_chunks USING hnsw (embedding vector_cosine_ops)"
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_annotations_embedding_hnsw "
                    "ON annotations USING hnsw (embedding vector_cosine_ops)"
                )
            )


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
