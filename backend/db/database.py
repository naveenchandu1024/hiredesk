import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()  # always load .env from the working directory

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./hiredesk.db"
)

# Render gives postgres:// — force postgresql+psycopg2:// for SQLAlchemy 2.x
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg2" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def get_engine():
    return engine


def get_session():
    return SessionLocal()


def get_base():
    return Base


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    from db.Models import (
        User, Ticket, CaseEvent, Approval, Attachment, Project, Milestone,
        Task, Policy, SavedView, Notification, SLAConfig, AgentRegistry,
        AuditLog, Run, RunStep, IdempotencyKey,
    )
    Base.metadata.create_all(bind=engine)
    db_display = DATABASE_URL.split("@")[1] if "@" in DATABASE_URL else DATABASE_URL
    print(f"Tables created in: {db_display}")
