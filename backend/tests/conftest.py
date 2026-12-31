"""Shared pytest fixtures for HireDesk backend tests."""
import os
import sys
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from db.database import Base

TEST_DATABASE_URL = "sqlite:///./test_hiredesk.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def sample_ticket():
    return {
        "id": "TK-TEST-001",
        "title": "Test salary issue",
        "description": "My salary was not deposited this month",
        "category": "salary",
        "priority": "urgent",
        "owner": "emp001",
    }


@pytest.fixture
def sample_policy_ticket():
    return {
        "id": "TK-TEST-002",
        "title": "What is the remote work policy?",
        "description": "Can I work from home 3 days a week?",
        "category": "policy",
        "priority": "medium",
        "owner": "emp001",
    }


@pytest.fixture
def sample_grievance_ticket():
    return {
        "id": "TK-TEST-003",
        "title": "Workplace harassment complaint",
        "description": "I need to report inappropriate behavior from a colleague",
        "category": "grievance",
        "priority": "urgent",
        "owner": "emp001",
    }
