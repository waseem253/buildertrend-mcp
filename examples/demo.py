"""Human-runnable demo — no Claude, no credentials required.

Runs the connector in mock mode and prints the kind of cross-job briefing
Claude would assemble by calling these tools. Run it with:

    .venv/bin/python examples/demo.py

It exercises the same client the MCP server uses, so a green run here means
the tools work.
"""

from __future__ import annotations

import json

from buildertrend_mcp.client import BuildertrendClient
from buildertrend_mcp.config import Config


def money(n: float) -> str:
    return f"${n:,.0f}"


def main() -> None:
    client = BuildertrendClient(Config(mode="mock"))

    print("=" * 70)
    print("  Buildertrend MCP connector — demo (mock mode)")
    print("=" * 70)

    print("\n[1] Active jobs\n")
    active = client.list_jobs(status="In Progress")
    for job in active:
        print(f"  {job['id']}  {job['name']}")
        print(f"           {job['percent_complete']}% complete · "
              f"contract {money(job['contract_value'])} · "
              f"due {job['estimated_completion']}")

    print("\n[2] Margin check across active jobs\n")
    for job in active:
        budget = client.get_budget(job["id"])
        spent_pct = budget["actual_cost"] / budget["estimated_cost"] * 100
        print(f"  {job['id']}  margin {budget['projected_margin_pct']}%  ·  "
              f"spent {money(budget['actual_cost'])} of "
              f"{money(budget['estimated_cost'])} est ({spent_pct:.0f}%)")

    print("\n[3] Milestones ending in the next 30 days\n")
    upcoming = client.get_upcoming_milestones(within_days=30)
    for m in upcoming["milestones"]:
        print(f"  {m['end']}  {m['job_id']}  {m['milestone']}  ({m['status']})")

    print("\n[4] Selections still awaiting a client decision (BT-2041)\n")
    for sel in client.get_selections("BT-2041")["selections"]:
        if sel["status"] == "Awaiting Client":
            print(f"  - {sel['selection']}  (due {sel['due']})")

    print("\n[5] Latest daily log (BT-2041)\n")
    latest = client.get_daily_logs("BT-2041", limit=1)["daily_logs"][0]
    print(f"  {latest['date']} — {latest['author']} — {latest['weather']}")
    print(f"  {latest['notes']}")

    print("\n[6] Error handling — asking for a job that does not exist\n")
    from buildertrend_mcp.errors import BuildertrendError
    try:
        client.get_job("BT-0000")
    except BuildertrendError as exc:
        print(f"  handled cleanly -> {exc.as_tool_error()}")

    print("\n" + "=" * 70)
    print("  Demo complete. Same client backs the MCP server in server.py.")
    print("=" * 70)


if __name__ == "__main__":
    main()
