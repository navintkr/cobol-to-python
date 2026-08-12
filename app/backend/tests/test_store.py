"""TDD suite encoding the COBOL STOREOPS business rules.

These tests are the contract the migrated FastAPI service must satisfy. They
were written first (RED) and the implementation was built to pass (GREEN).
"""

from __future__ import annotations


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_add_and_get_part(client):
    payload = {
        "part_number": "GSK-0009",
        "description": "CYLINDER HEAD GASKET",
        "warehouse_loc": "D1-04-09",
        "qty_on_hand": 12,
        "reorder_point": 6,
        "reorder_qty": 24,
        "unit_cost": 9.99,
        "status_code": "A",
    }
    r = client.post("/api/parts", json=payload)
    assert r.status_code == 201

    r = client.get("/api/parts/GSK-0009")
    assert r.status_code == 200
    assert r.json()["description"] == "CYLINDER HEAD GASKET"


def test_get_missing_part_returns_404(client):
    # COBOL 2000-STOCK-ENQUIRY: SQLCODE 100 -> PART NOT FOUND
    r = client.get("/api/parts/NOPE-9999")
    assert r.status_code == 404


def test_add_duplicate_part_rejected(client, seed_parts):
    # COBOL 5000-ADD-PART: SQLCODE -803 -> PART ALREADY EXISTS
    payload = {
        "part_number": "BRG-0001",
        "description": "DUP",
        "warehouse_loc": "A1-05-02",
    }
    r = client.post("/api/parts", json=payload)
    assert r.status_code == 409


def test_issue_decrements_stock(client, seed_parts):
    # COBOL 3000-ISSUE-PART: subtract qty, write STOCK_TXN
    r = client.post("/api/parts/BRG-0001/issue", json={"quantity": 10, "reference": "WO-5551"})
    assert r.status_code == 200
    assert r.json()["part"]["qty_on_hand"] == 30


def test_issue_blocks_on_insufficient_stock(client, seed_parts):
    # COBOL 3000-ISSUE-PART: IF QTY_ON_HAND < TXN_QTY -> INSUFFICIENT STOCK
    r = client.post("/api/parts/BLT-0002/issue", json={"quantity": 100})
    assert r.status_code == 409
    # Stock must be unchanged after the rejected issue.
    assert client.get("/api/parts/BLT-0002").json()["qty_on_hand"] == 8


def test_issue_missing_part_returns_404(client):
    r = client.post("/api/parts/NOPE-9999/issue", json={"quantity": 1})
    assert r.status_code == 404


def test_receive_increments_stock(client, seed_parts):
    # COBOL 4000-RECEIVE-PART: add qty, write STOCK_TXN
    r = client.post("/api/parts/BLT-0002/receive", json={"quantity": 500, "reference": "GRN-77"})
    assert r.status_code == 200
    assert r.json()["part"]["qty_on_hand"] == 508


def test_reorder_report_filters_correctly(client, seed_parts):
    # COBOL 6000-REORDER-REPORT: QTY_ON_HAND <= REORDER_POINT AND STATUS = 'A'
    r = client.get("/api/parts/reorder-report")
    assert r.status_code == 200
    numbers = {line["part_number"] for line in r.json()}
    # BLT-0002 is below reorder point and active -> included.
    assert "BLT-0002" in numbers
    # BRG-0001 is above reorder point -> excluded.
    assert "BRG-0001" not in numbers
    # MTR-0003 is at/below reorder point but OBSOLETE -> excluded.
    assert "MTR-0003" not in numbers
