"""Configuration - resolves the database URL.

Priority:
  1. DATABASE_URL (a full SQLAlchemy URL) - used by CI/tests.
  2. AZURE_SQL_CONNECTIONSTRING (an ODBC connection string) - used in Azure.
     This REPLACES the legacy DB2 connection; the customer already migrated
     DB2 -> Azure SQL Hyperscale.
  3. Local SQLite fallback so the app and tests run with zero infrastructure.
"""

from __future__ import annotations

import os
import urllib.parse


def get_database_url() -> str:
    explicit = os.getenv("DATABASE_URL")
    if explicit:
        return explicit

    odbc = os.getenv("AZURE_SQL_CONNECTIONSTRING")
    if odbc:
        params = urllib.parse.quote_plus(odbc)
        return f"mssql+pyodbc:///?odbc_connect={params}"

    return "sqlite:///./storeops.db"


def is_sqlite(url: str) -> bool:
    return url.startswith("sqlite")


# App metadata
APP_TITLE = "Plant Stores API"
APP_DESCRIPTION = "Spare-part inventory service modernized from COBOL STOREOPS."
APP_VERSION = "1.0.0"

# CORS origins for the Vue frontend (comma-separated env override).
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:3000",
).split(",")
