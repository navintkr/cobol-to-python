"""FastAPI application - the online face of the plant stores system.

Routes replace the CICS transaction functions dispatched by
1000-EVALUATE-FUNCTION in STOREOPS.cbl.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app import config, repository
from app.db import get_db, init_db
from app.schemas import (
    MovementResult,
    PartCreate,
    PartOut,
    ReorderLine,
    StockMovement,
)

logger = logging.getLogger("storeops")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Never let a transient DB issue take the whole web app down; /health must
    # stay green so the App Service reports healthy during a live demo.
    try:
        init_db()
    except Exception:  # noqa: BLE001
        logger.exception("init_db failed at startup; continuing (DB calls will retry).")
    yield


app = FastAPI(
    title=config.APP_TITLE,
    description=config.APP_DESCRIPTION,
    version=config.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": config.APP_TITLE}


@app.get("/api/parts", response_model=list[PartOut], tags=["parts"])
def list_parts(db: Session = Depends(get_db)) -> list[PartOut]:
    return repository.list_parts(db)


# Note: static path declared before the {part_number} route so it is not shadowed.
@app.get("/api/parts/reorder-report", response_model=list[ReorderLine], tags=["parts"])
def reorder_report(db: Session = Depends(get_db)) -> list[ReorderLine]:
    """6000-REORDER-REPORT: parts at/below reorder point and still active."""
    return repository.reorder_report(db)


@app.get("/api/parts/{part_number}", response_model=PartOut, tags=["parts"])
def get_part(part_number: str, db: Session = Depends(get_db)) -> PartOut:
    try:
        return repository.get_part(db, part_number)
    except repository.PartNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


@app.post("/api/parts", response_model=PartOut, status_code=status.HTTP_201_CREATED, tags=["parts"])
def add_part(data: PartCreate, db: Session = Depends(get_db)) -> PartOut:
    try:
        part = repository.add_part(db, data)
        db.commit()
        db.refresh(part)
        return part
    except repository.DuplicatePart as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@app.post("/api/parts/{part_number}/issue", response_model=MovementResult, tags=["stock"])
def issue_part(
    part_number: str, body: StockMovement, db: Session = Depends(get_db)
) -> MovementResult:
    try:
        part = repository.issue_part(db, part_number, body.quantity, body.reference)
        db.commit()
        db.refresh(part)
        return MovementResult(message="PART ISSUED", part=PartOut.model_validate(part))
    except repository.PartNotFound as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except repository.InsufficientStock as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@app.post("/api/parts/{part_number}/receive", response_model=MovementResult, tags=["stock"])
def receive_part(
    part_number: str, body: StockMovement, db: Session = Depends(get_db)
) -> MovementResult:
    try:
        part = repository.receive_part(db, part_number, body.quantity, body.reference)
        db.commit()
        db.refresh(part)
        return MovementResult(message="PART RECEIVED", part=PartOut.model_validate(part))
    except repository.PartNotFound as exc:
        db.rollback()
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc


# Serve the built Vue SPA (frontend build output copied to app/static) so the
# API and UI are a single Azure App Service. Mounted last so /api and /health win.
_STATIC_DIR = Path(__file__).resolve().parent / "static"
if _STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_STATIC_DIR), html=True), name="spa")
