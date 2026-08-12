"""Pydantic v2 request/response schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PartCreate(BaseModel):
    part_number: str = Field(..., max_length=10)
    description: str = Field(..., max_length=40)
    warehouse_loc: str = Field(..., max_length=8)
    qty_on_hand: int = Field(0, ge=0)
    reorder_point: int = Field(0, ge=0)
    reorder_qty: int = Field(0, ge=0)
    unit_cost: Decimal = Field(Decimal("0"), ge=0)
    status_code: str = Field("A", max_length=1)


class PartOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    part_number: str
    description: str
    warehouse_loc: str
    qty_on_hand: int
    reorder_point: int
    reorder_qty: int
    unit_cost: Decimal
    status_code: str


class StockMovement(BaseModel):
    """Issue or receive request body."""

    quantity: int = Field(..., gt=0)
    reference: str | None = Field(None, max_length=20)


class MovementResult(BaseModel):
    message: str
    part: PartOut


class ReorderLine(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    part_number: str
    description: str
    qty_on_hand: int
    reorder_point: int
    reorder_qty: int


class TxnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    txn_id: int
    part_number: str
    txn_type: str
    txn_qty: int
    txn_reference: str | None
    txn_timestamp: datetime
