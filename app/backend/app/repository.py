"""Business logic ported from COBOL program STOREOPS.

Each function maps directly to a COBOL paragraph:
  get_part        <- 2000-STOCK-ENQUIRY
  issue_part      <- 3000-ISSUE-PART   (insufficient-stock guard preserved)
  receive_part    <- 4000-RECEIVE-PART
  add_part        <- 5000-ADD-PART     (duplicate-part guard preserved)
  reorder_report  <- 6000-REORDER-REPORT
  _write_txn      <- 7000-WRITE-TRANSACTION
COMMIT/ROLLBACK (9000-COMMIT-AND-EXIT) map to the SQLAlchemy session used by
the FastAPI dependency: the route commits on success, the errors below cause a
rollback.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.models import Part, StockTxn
from app.schemas import PartCreate


class StoreError(Exception):
    """Base class for store business-rule violations."""


class PartNotFound(StoreError):
    def __init__(self, part_number: str) -> None:
        super().__init__(f"Part '{part_number}' not found")
        self.part_number = part_number


class InsufficientStock(StoreError):
    def __init__(self, part_number: str, on_hand: int, requested: int) -> None:
        super().__init__(
            f"Insufficient stock for '{part_number}': on hand {on_hand}, requested {requested}"
        )
        self.part_number = part_number
        self.on_hand = on_hand
        self.requested = requested


class DuplicatePart(StoreError):
    def __init__(self, part_number: str) -> None:
        super().__init__(f"Part '{part_number}' already exists")
        self.part_number = part_number


def list_parts(db: Session) -> list[Part]:
    return list(db.scalars(select(Part).order_by(Part.part_number)))


def get_part(db: Session, part_number: str) -> Part:
    part = db.get(Part, part_number)
    if part is None:
        raise PartNotFound(part_number)
    return part


def add_part(db: Session, data: PartCreate) -> Part:
    if db.get(Part, data.part_number) is not None:
        raise DuplicatePart(data.part_number)
    part = Part(
        part_number=data.part_number,
        description=data.description,
        warehouse_loc=data.warehouse_loc,
        qty_on_hand=data.qty_on_hand,
        reorder_point=data.reorder_point,
        reorder_qty=data.reorder_qty,
        unit_cost=data.unit_cost,
        status_code=data.status_code,
    )
    db.add(part)
    db.flush()
    return part


def issue_part(db: Session, part_number: str, quantity: int, reference: str | None) -> Part:
    part = get_part(db, part_number)
    # COBOL: IF HV-QTY-ON-HAND < HV-TXN-QTY -> INSUFFICIENT STOCK
    if part.qty_on_hand < quantity:
        raise InsufficientStock(part_number, part.qty_on_hand, quantity)
    part.qty_on_hand -= quantity
    _write_txn(db, part_number, models.TXN_ISSUE, quantity, reference)
    db.flush()
    return part


def receive_part(db: Session, part_number: str, quantity: int, reference: str | None) -> Part:
    part = get_part(db, part_number)
    part.qty_on_hand += quantity
    _write_txn(db, part_number, models.TXN_RECEIPT, quantity, reference)
    db.flush()
    return part


def reorder_report(db: Session) -> list[Part]:
    # COBOL: QTY_ON_HAND <= REORDER_POINT AND STATUS_CODE = 'A'
    stmt = (
        select(Part)
        .where(Part.qty_on_hand <= Part.reorder_point)
        .where(Part.status_code == models.STATUS_ACTIVE)
        .order_by(Part.part_number)
    )
    return list(db.scalars(stmt))


def _write_txn(
    db: Session, part_number: str, txn_type: str, quantity: int, reference: str | None
) -> StockTxn:
    txn = StockTxn(
        part_number=part_number,
        txn_type=txn_type,
        txn_qty=quantity,
        txn_reference=reference,
    )
    db.add(txn)
    return txn
