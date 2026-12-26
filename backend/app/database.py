from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from .config import settings

# 1. Create the SQLAlchemy Engine
# This establishes the actual connection pool to your PostgreSQL instance
engine = create_engine(settings.DATABASE_URL)

# 2. Create a SessionLocal class
# Each instance of SessionLocal will be a single database transaction/session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Create the Declarative Base class
# Our database models (User, Inventory, etc.) will inherit from this class
Base = declarative_base()

# 4. Dependency Injection function for FastAPI endpoints
# This automatically handles opening and cleanly closing database connections per request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()