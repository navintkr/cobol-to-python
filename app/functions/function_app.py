"""Azure Functions app - the batch side of the plant stores system.

Replaces the COBOL re-order report when STOREOPS is run as a scheduled batch
job (function code 'P' / paragraph 6000-REORDER-REPORT). Instead of a JCL
nightly run, an Azure Functions timer trigger calls the modernized API.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request

import azure.functions as func

app = func.FunctionApp()


def _fetch_reorder_lines() -> list[dict]:
    backend = os.environ.get("BACKEND_URL", "http://localhost:8000").rstrip("/")
    url = f"{backend}/api/parts/reorder-report"
    with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 - trusted internal URL
        return json.loads(resp.read().decode("utf-8"))


def _log_report(lines: list[dict]) -> None:
    logging.info("REORDER REPORT: %d part(s) at or below reorder point", len(lines))
    for line in lines:
        logging.info(
            "REORDER %s %-40s OH=%s RP=%s SUGGEST=%s",
            line["part_number"],
            line["description"],
            line["qty_on_hand"],
            line["reorder_point"],
            line["reorder_qty"],
        )


# Nightly at 02:00 UTC (NCRONTAB: sec min hour day month day-of-week)
@app.timer_trigger(
    schedule="0 0 2 * * *", arg_name="timer", run_on_startup=False, use_monitor=True
)
def nightly_reorder_report(timer: func.TimerRequest) -> None:
    if timer.past_due:
        logging.warning("Reorder timer is past due.")
    lines = _fetch_reorder_lines()
    _log_report(lines)


# On-demand HTTP trigger so the report can be run live during a demo.
@app.route(route="run-reorder-report", auth_level=func.AuthLevel.ANONYMOUS)
def run_reorder_report(req: func.HttpRequest) -> func.HttpResponse:
    lines = _fetch_reorder_lines()
    _log_report(lines)
    return func.HttpResponse(
        json.dumps({"count": len(lines), "lines": lines}),
        mimetype="application/json",
    )
