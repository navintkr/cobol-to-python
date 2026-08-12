"""Seed the database with sample manufacturing parts for demos.

Usage (from app/backend):
    python -m app.seed
Respects AZURE_SQL_CONNECTIONSTRING / DATABASE_URL, else uses local SQLite.
"""

from __future__ import annotations

from app.db import SessionLocal, init_db
from app.models import Part

SAMPLE_PARTS = [
    ("BRG-0001", "TAPERED ROLLER BEARING", "A1-05-02", 40, 25, 100, 12.50, "A"),
    ("BLT-0002", "HEX BOLT M12 GR8.8", "B3-11-07", 8, 50, 500, 0.35, "A"),
    ("SEA-0004", "NITRILE O-RING 50MM", "A2-08-04", 15, 40, 250, 0.80, "A"),
    ("FLT-0005", "HYDRAULIC RETURN FILTER", "D4-02-01", 60, 20, 40, 22.75, "A"),
    ("MTR-0003", "OBSOLETE SERVO MOTOR", "C2-01-01", 0, 5, 10, 430.00, "O"),
]


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        added = 0
        for pn, desc, loc, oh, rp, rq, cost, status in SAMPLE_PARTS:
            if db.get(Part, pn) is None:
                db.add(
                    Part(
                        part_number=pn,
                        description=desc,
                        warehouse_loc=loc,
                        qty_on_hand=oh,
                        reorder_point=rp,
                        reorder_qty=rq,
                        unit_cost=cost,
                        status_code=status,
                    )
                )
                added += 1
        db.commit()
        print(f"Seed complete. {added} part(s) inserted.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
