"""
Database engine and session setup.

DATABASE_URL is read from the environment so the same code works
locally (docker-compose), in tests (SQLite override), and in
production (AWS RDS PostgreSQL) without any code changes.
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://loyaltyflow:loyaltyflow@localhost:5432/loyaltyflow",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
