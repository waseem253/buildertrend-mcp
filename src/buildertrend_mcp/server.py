"""MCP server exposing Buildertrend project data to Claude.

Each ``@mcp.tool`` is a thin, well-documented wrapper over :class:`BuildertrendClient`.
The docstrings matter: Claude reads them to decide which tool to call, so they
state plainly what each tool returns and what argument it needs.

Every tool returns a JSON string. On failure it returns a JSON object with an
``error`` code instead of raising — a failed tool call should give Claude
something it can reason about, never crash the session.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import BuildertrendClient
from .config import Config
from .errors import BuildertrendError

log = logging.getLogger("buildertrend_mcp.server")

mcp = FastMCP(
    "buildertrend",
    instructions=(
        "Read-only access to a Buildertrend construction-management account: "
        "jobs, schedules, budgets, purchase orders, change orders, selections, "
        "daily logs and contacts. Start with list_jobs to discover job ids, then "
        "drill into a specific job. All money is USD; all dates are ISO-8601."
    ),
)

_client_instance: BuildertrendClient | None = None


def _client() -> BuildertrendClient:
    """Lazily build a single shared client from environment config."""
    global _client_instance
    if _client_instance is None:
        _client_instance = BuildertrendClient(Config.from_env())
    return _client_instance


def _run(tool: str, fn: Callable[[], Any]) -> str:
    """Execute a client call and serialise the result, turning any failure
    into a structured JSON error rather than an exception."""
    try:
        return json.dumps(fn(), indent=2, default=str)
    except BuildertrendError as exc:
        return json.dumps({"error": exc.code, "message": str(exc), "tool": tool}, indent=2)
    except Exception as exc:  # never let an unexpected bug kill the MCP session
        log.exception("unexpected error in tool %s", tool)
        return json.dumps(
            {"error": "internal_error", "message": str(exc), "tool": tool}, indent=2
        )


# -- read tools ------------------------------------------------------------


@mcp.tool()
def list_jobs(status: str | None = None) -> str:
    """List construction jobs with their status, address, contract value and
    completion percentage.

    Use this first to discover job ids for the other tools.

    Args:
        status: Optional filter, e.g. "In Progress", "Pre-Construction",
            "Completed". Case-insensitive. Omit to list every job.
    """
    return _run("list_jobs", lambda: _client().list_jobs(status))


@mcp.tool()
def get_job_details(job_id: str) -> str:
    """Get the full record for one job: status, key dates, contract value,
    project manager, and every related collection (schedule, budget, POs,
    change orders, selections, daily logs, contacts).

    Args:
        job_id: Job id from list_jobs, e.g. "BT-2041".
    """
    return _run("get_job_details", lambda: _client().get_job(job_id))


@mcp.tool()
def get_job_schedule(job_id: str) -> str:
    """Get the schedule for one job — every phase with start date, end date
    and status (Complete / In Progress / Not Started).

    Args:
        job_id: Job id from list_jobs, e.g. "BT-2052".
    """
    return _run("get_job_schedule", lambda: _client().get_schedule(job_id))


@mcp.tool()
def get_job_budget(job_id: str) -> str:
    """Get the budget for one job: contract value, estimated vs actual vs
    committed cost, projected margin, per-category cost lines, and open
    provisional allowances. Use this to help track margins.

    Args:
        job_id: Job id from list_jobs, e.g. "BT-2041".
    """
    return _run("get_job_budget", lambda: _client().get_budget(job_id))


@mcp.tool()
def get_purchase_orders(job_id: str) -> str:
    """Get all purchase orders for one job, with vendor, amount and billing
    status.

    Args:
        job_id: Job id from list_jobs.
    """
    return _run("get_purchase_orders", lambda: _client().get_purchase_orders(job_id))


@mcp.tool()
def get_change_orders(job_id: str) -> str:
    """Get all change orders for one job, with description, amount and
    approval status.

    Args:
        job_id: Job id from list_jobs.
    """
    return _run("get_change_orders", lambda: _client().get_change_orders(job_id))


@mcp.tool()
def get_selections(job_id: str) -> str:
    """Get the client selections for one job (finishes, fixtures, materials),
    with the chosen option, status and due date. Useful for spotting
    selections still awaiting a client decision.

    Args:
        job_id: Job id from list_jobs.
    """
    return _run("get_selections", lambda: _client().get_selections(job_id))


@mcp.tool()
def get_daily_logs(job_id: str, limit: int | None = None) -> str:
    """Get daily logs for one job (most recent first), with date, author,
    weather and site notes.

    Args:
        job_id: Job id from list_jobs.
        limit: Optional cap on how many recent logs to return.
    """
    return _run("get_daily_logs", lambda: _client().get_daily_logs(job_id, limit))


@mcp.tool()
def get_job_contacts(job_id: str) -> str:
    """Get the customer and contact details tied to one job (homeowners,
    architects, engineers) with role, email and phone.

    Args:
        job_id: Job id from list_jobs.
    """
    return _run("get_job_contacts", lambda: _client().get_contacts(job_id))


@mcp.tool()
def get_upcoming_milestones(within_days: int = 30) -> str:
    """List schedule milestones ending within the next N days across ALL
    jobs, soonest first. Completed items are excluded. Use this for a
    cross-job "what's coming up" view.

    Args:
        within_days: Look-ahead window in days. Defaults to 30.
    """
    return _run(
        "get_upcoming_milestones", lambda: _client().get_upcoming_milestones(within_days)
    )


# -- write tools (gated) ---------------------------------------------------


@mcp.tool()
def create_todo(
    job_id: str, task: str, assignee: str | None = None, due: str | None = None
) -> str:
    """Create a to-do on a job.

    This is a WRITE operation. It requires a write-scoped Buildertrend
    credential and the connector must be started with
    BUILDERTREND_ENABLE_WRITES=true — otherwise it returns a
    write_access_required error.

    Args:
        job_id: Job id from list_jobs.
        task: What the to-do says.
        assignee: Optional name to assign it to.
        due: Optional due date, ISO-8601 (YYYY-MM-DD).
    """
    return _run("create_todo", lambda: _client().create_todo(job_id, task, assignee, due))


def main() -> None:
    """Console-script / ``python -m`` entry point. Runs over stdio."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    mcp.run()


if __name__ == "__main__":
    main()
