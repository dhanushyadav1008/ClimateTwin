import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

# Resolve DB path relative to THIS file, not the process's working directory.
# This is what makes the connection work identically whether the app is
# launched from backend/, from repo root, via pytest, or via uvicorn.
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_DB_PATH = os.path.join(_BACKEND_DIR, "..", "database", "climatetwin.db")
_DEFAULT_DB_PATH = os.path.abspath(_DEFAULT_DB_PATH)

# MVP: SQLite. For production, change DATABASE_URL to a PostgreSQL connection
# string — no other code in this file needs to change.
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_DEFAULT_DB_PATH}")

connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency — yields a DB session and ensures it's closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
