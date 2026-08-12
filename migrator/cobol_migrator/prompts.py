"""Prompt templates that drive the Copilot CLI through a TDD migration.

The prompts are intentionally explicit and phase-based so the migration is
repeatable in a live demo.  Each phase produces a concrete, verifiable
artifact (failing tests, then passing implementation, then frontend, then
the Azure Function batch job).
"""

from __future__ import annotations

from textwrap import dedent


SYSTEM_CONTEXT = dedent(
    """
    You are a mainframe modernization engineer. You migrate legacy IBM COBOL
    programs that use embedded DB2 SQL (EXEC SQL ... END-EXEC) into a modern
    Python stack:

      * Backend  : FastAPI (Python 3.11+), SQLAlchemy 2.0 ORM, Pydantic v2
      * Data      : Azure SQL (mssql+pyodbc). DB2 has ALREADY been migrated to
                    Azure SQL Hyperscale, so REPLACE every DB2 access with an
                    Azure SQL connection driven by an env connection string.
      * Frontend : Vue 3 + Vite single-page app calling the FastAPI JSON API
      * Batch     : COBOL batch paragraphs (e.g. re-order report) become an
                    Azure Functions timer-triggered function.

    Rules:
      * Follow strict, uncompromising Test-Driven Development. For every rule:
        RED (write a failing test) -> GREEN (minimum code to pass) -> REFACTOR
        (clean up with tests still green). Never write production code that is
        not demanded by a currently-failing test.
      * Tests are the migration contract. They must encode the COBOL business
        rules AND every edge case, boundary, and error path (see TEST MATRIX).
      * Preserve business logic faithfully: insufficient-stock checks, reorder
        thresholds, transaction history writes, status codes, COMMIT/ROLLBACK
        semantics (map to DB session commit/rollback), and fixed-width CHAR
        semantics from COBOL (trailing-space / case handling of keys).
      * Never hardcode secrets. Read the Azure SQL connection string from the
        AZURE_SQL_CONNECTIONSTRING environment variable, with a SQLite fallback
        for local tests.
      * Keep the file/folder layout exactly as instructed below.

    Test engineering standards (non-negotiable):
      * Arrange-Act-Assert structure; one behaviour per test; descriptive names
        that read as the rule (test_issue_blocked_when_quantity_exceeds_on_hand).
      * Each test cites the COBOL paragraph it protects in a one-line comment.
      * Use pytest fixtures for a fresh, isolated database per test (no shared
        state, deterministic, fast). Use a factory/seed helper for sample parts.
      * Use @pytest.mark.parametrize for boundary and equivalence classes rather
        than copy-pasted tests.
      * Test through the public HTTP API for behaviour, and add focused unit
        tests on the repository for pure business rules (both layers covered).
      * Assert the FULL contract: HTTP status, response body shape, AND the
        resulting database state (e.g. stock unchanged after a rejected issue,
        no STOCK_TXN row written on rollback).
      * Enforce coverage: repository + routes must reach >= 95% line coverage;
        the suite must fail CI below that (pytest --cov, fail-under=95).
      * Tests must be hermetic (no network, no real Azure SQL) and run in < 5s.
    """
).strip()


# Exhaustive edge-case catalogue the generated pytest suite MUST cover.
TEST_MATRIX = dedent(
    """
    TEST MATRIX - the suite must cover ALL of the following (group by feature):

    Stock enquiry (2000-STOCK-ENQUIRY):
      * found part returns 200 with the full record
      * unknown part returns 404 (SQLCODE 100)
      * part number is matched exactly; trailing spaces / case handled per COBOL
        fixed-width CHAR(10) semantics
      * list endpoint returns all parts, deterministically ordered by part number
      * list endpoint returns [] (not error) when catalogue is empty

    Issue part (3000-ISSUE-PART):
      * happy path decrements on-hand and returns 200
      * writes exactly one STOCK_TXN row with TXN_TYPE='I', quantity, timestamp,
        and the supplied reference
      * reference is optional (issue with no reference still succeeds + logs)
      * BOUNDARY: quantity == on_hand is allowed and drives stock to exactly 0
      * quantity == on_hand + 1 is blocked with 409 (insufficient stock)
      * quantity of 0 is rejected (422 validation)
      * negative quantity is rejected (422 validation)
      * non-integer / missing quantity is rejected (422)
      * unknown part returns 404
      * on ANY rejection, stock is UNCHANGED and NO STOCK_TXN row is written
        (ROLLBACK semantics of 9000-COMMIT-AND-EXIT)

    Receive part (4000-RECEIVE-PART):
      * happy path increments on-hand and returns 200
      * writes exactly one STOCK_TXN row with TXN_TYPE='R'
      * reference optional; zero / negative / missing quantity rejected (422)
      * unknown part returns 404 with stock unchanged and no txn written

    Add part (5000-ADD-PART):
      * happy path returns 201 and the part is retrievable
      * duplicate part number returns 409 (SQLCODE -803) and does not overwrite
      * field-length limits enforced: part_number<=10, description<=40,
        warehouse_loc<=8 (over-length -> 422)
      * status defaults to 'A' when omitted; invalid status code rejected
      * negative quantities / reorder values rejected (422)
      * numeric fields typed correctly (integer quantities, unit_cost 2 dp)

    Reorder report (6000-REORDER-REPORT):
      * includes parts where on_hand <= reorder_point AND status == 'A'
      * BOUNDARY: on_hand == reorder_point is INCLUDED; reorder_point+1 excluded
      * excludes obsolete ('O') and held ('H') parts even when below the point
      * excludes healthy parts (above reorder point)
      * ordered by part number; returns [] when nothing needs reordering

    Cross-cutting / integrity:
      * transactional integrity: a mid-operation failure leaves NO partial
        writes (part stock and STOCK_TXN both rolled back together)
      * a rejected issue never emits a STOCK_TXN row
      * business rules are parameterized across representative parts, not a
        single lucky example
      * inputs are parameterized; SQL is parameterized (no injection path)
      * health endpoint returns 200 for readiness probes
    """
).strip()


def migration_prompt(source_dir: str, target_dir: str) -> str:
    """Full end-to-end TDD migration prompt for the Copilot CLI."""
    return dedent(
        f"""
        {SYSTEM_CONTEXT}

        TASK: Migrate the legacy COBOL in `{source_dir}` to a modern app in `{target_dir}`.

        Read every .cbl and .cpy file under `{source_dir}` and the DB2 DDL in
        `{source_dir}/db2/schema.sql`. Understand the PART_MASTER / STOCK_TXN
        data model and the STOREOPS business functions:
          Q = stock enquiry, I = issue part (decrement, block if insufficient),
          R = receive part (increment), A = add part, P = reorder report
          (parts with QTY_ON_HAND <= REORDER_POINT and STATUS_CODE = 'A').

        Produce this layout under `{target_dir}` and follow TDD phases in order:

        {TEST_MATRIX}

        PHASE 1 - RED (write failing tests FIRST, before any implementation)
          {target_dir}/backend/tests/conftest.py   (fixtures: isolated DB per
            test, TestClient, a parts factory/seed helper)
          {target_dir}/backend/tests/test_store.py  (API behaviour tests)
          {target_dir}/backend/tests/test_repository.py (unit tests for pure
            business rules: issue/receive/reorder/add guards)
          {target_dir}/backend/pytest.ini or pyproject (configure --cov with
            fail-under=95)
          Implement EVERY item in the TEST MATRIX above using parametrization
          for boundaries and equivalence classes. Each test cites its COBOL
          paragraph. Run pytest and CONFIRM the suite fails (red) because no
          implementation exists yet - paste the failing summary as evidence.

        PHASE 2 - GREEN (implement backend to pass)
          {target_dir}/backend/app/config.py       (reads AZURE_SQL_CONNECTIONSTRING)
          {target_dir}/backend/app/db.py            (SQLAlchemy engine/session)
          {target_dir}/backend/app/models.py        (Part, StockTxn ORM)
          {target_dir}/backend/app/schemas.py       (Pydantic models)
          {target_dir}/backend/app/repository.py    (business rules from COBOL)
          {target_dir}/backend/app/main.py          (FastAPI routes)
          {target_dir}/backend/requirements.txt
          Re-run pytest until ALL tests pass AND coverage >= 95%. Do not add
          any code that is not required by a failing test.

        PHASE 3 - FRONTEND
          {target_dir}/frontend/  (Vue 3 + Vite): list parts, issue/receive
          dialogs, and a reorder-report view calling the FastAPI API.

        PHASE 4 - BATCH -> AZURE FUNCTION
          {target_dir}/functions/function_app.py    (timer trigger that runs the
          reorder report nightly, reusing the backend repository logic).

        Finish by printing: (1) the RED run summary (tests failing before
        implementation), (2) the GREEN run summary with the coverage percentage,
        and (3) a table mapping each COBOL paragraph to the new module and the
        tests that protect it.
        """
    ).strip()


def explain_prompt(source_dir: str) -> str:
    """Read-only analysis prompt: summarize the COBOL before migrating."""
    return dedent(
        f"""
        {SYSTEM_CONTEXT}

        Do NOT write any files. Read the COBOL under `{source_dir}` and produce a
        concise modernization brief: data model, each business function, the DB2
        calls, and how each maps to FastAPI routes, SQLAlchemy models, and the
        Azure Function batch job. Flag anything risky for the migration.
        """
    ).strip()
