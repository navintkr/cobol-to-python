"""Test fixtures. Forces a local SQLite database so tests need no Azure SQL."""

from __future__ import annotations

import os

# Must be set BEFORE importing the app so the engine binds to SQLite.
os.environ["DATABASE_URL"] = "sqlite:///./test_storeops.db"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Part


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as c:
        yield c


@pytest.fixture
def seed_parts():
    """Insert a small parts catalog mirroring the mainframe test data."""
    db = SessionLocal()
    db.add_all(
        [
            Part(
                part_number="BRG-0001",
                description="TAPERED ROLLER BEARING",
                warehouse_loc="A1-05-02",
                qty_on_hand=40,
                reorder_point=25,
                reorder_qty=100,
                unit_cost=12.50,
                status_code="A",
            ),
            Part(
                part_number="BLT-0002",
                description="HEX BOLT M12 GR8.8",
                warehouse_loc="B3-11-07",
                qty_on_hand=8,
                reorder_point=50,
                reorder_qty=500,
                unit_cost=0.35,
                status_code="A",
            ),
            Part(
                part_number="MTR-0003",
                description="OBSOLETE SERVO MOTOR",
                warehouse_loc="C2-01-01",
                qty_on_hand=0,
                reorder_point=5,
                reorder_qty=10,
                unit_cost=430.00,
                status_code="O",
            ),
        ]
    )
    db.commit()
    db.close()
