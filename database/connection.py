import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.base import Base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./library.db")

# Fix for Render/Postgres connection scheme prefix mismatch
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    # Import core models so SQLAlchemy can register their metadata
    import core.models
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
