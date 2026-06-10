from __future__ import annotations

from app.core.config import settings

try:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
except ModuleNotFoundError:  # pragma: no cover
    create_engine = None
    sessionmaker = None


if create_engine and sessionmaker:
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
else:  # pragma: no cover
    engine = None
    SessionLocal = None


def get_session():
    if SessionLocal is None:
        raise RuntimeError("sqlalchemy_not_installed")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
