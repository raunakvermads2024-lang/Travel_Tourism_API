
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    # Vercel's function filesystem is read-only except for /tmp. This SQLite
    # fallback keeps a preview deployable, but it is ephemeral. Production
    # deployments should set DATABASE_URL to a durable database.
    "sqlite:////tmp/tourism.db" if os.getenv("VERCEL")
    else f"sqlite:///{(BASE_DIR / 'tourism.db').as_posix()}",
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


# Database connection function
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
