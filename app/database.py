import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Read the database address from an environment variable.
# Default: a local SQLite file, so it works with no setup.
# For PostgreSQL later: postgresql+psycopg://user:password@host:5432/dbname
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./transfers.db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def get_db():
    """Give each request its own database session, and close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()