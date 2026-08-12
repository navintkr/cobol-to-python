#!/usr/bin/env bash
# App Service (Linux, Python) startup command.
# 1) Install the Microsoft ODBC Driver 18 so pyodbc can reach Azure SQL
#    (this is the DB2 -> Azure SQL connection swap made real).
# 2) Seed demo data (idempotent).
# 3) Launch the FastAPI app (which also serves the built Vue SPA).
set -e

if [ -n "$AZURE_SQL_CONNECTIONSTRING" ]; then
  if ! command -v odbcinst >/dev/null 2>&1 || ! odbcinst -q -d | grep -qi "ODBC Driver 18"; then
    echo "Installing Microsoft ODBC Driver 18 for SQL Server..."
    curl -sSL -O https://packages.microsoft.com/config/debian/12/packages-microsoft-prod.deb || true
    dpkg -i packages-microsoft-prod.deb || true
    apt-get update || true
    ACCEPT_EULA=Y apt-get install -y msodbcsql18 unixodbc || echo "WARN: ODBC driver install failed; app will fall back."
  fi
else
  echo "AZURE_SQL_CONNECTIONSTRING not set; using local SQLite (no ODBC driver needed)."
fi

echo "Seeding demo data (idempotent)..."
python -m app.seed || echo "WARN: seed skipped."

echo "Starting Gunicorn..."
exec gunicorn app.main:app \
  --worker-class uvicorn.workers.UvicornWorker \
  --workers 2 \
  --bind 0.0.0.0:8000 \
  --timeout 120
