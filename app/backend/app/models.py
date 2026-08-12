"""ORM models mapped from the DB2 PART_MASTER / STOCK_TXN tables."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

# Legacy STATUS_CODE values from copybook PARTREC.cpy
STATUS_ACTIVE = "A"
STATUS_OBSOLETE = "O"
STATUS_HELD = "H"

# STOCK_TXN.TXN_TYPE values from STOREOPS.cbl
TXN_ISSUE = "I"
TXN_RECEIPT = "R"


class Part(Base):
    """Maps to DB2 table PART_MASTER."""

    __tablename__ = "part_master"

    part_number: Mapped[str] = mapped_column(String(10), primary_key=True)
    description: Mapped[str] = mapped_column("part_desc", String(40), nullable=False)
    warehouse_loc: Mapped[str] = mapped_column(String(8), nullable=False)
    qty_on_hand: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reorder_point: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reorder_qty: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit_cost: Mapped[float] = mapped_column(Numeric(9, 2), nullable=False, default=0)
    status_code: Mapped[str] = mapped_column(String(1), nullable=False, default=STATUS_ACTIVE)

    transactions: Mapped[list["StockTxn"]] = relationship(
        back_populates="part", cascade="all, delete-orphan"
    )


class StockTxn(Base):
    """Maps to DB2 table STOCK_TXN."""

    __tablename__ = "stock_txn"

    txn_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    part_number: Mapped[str] = mapped_column(
        String(10), ForeignKey("part_master.part_number"), nullable=False
    )
    txn_type: Mapped[str] = mapped_column(String(1), nullable=False)
    txn_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    txn_reference: Mapped[str | None] = mapped_column(String(20), nullable=True)
    txn_timestamp: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    part: Mapped["Part"] = relationship(back_populates="transactions")
