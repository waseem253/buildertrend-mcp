"""Verification suite for the Buildertrend MCP connector.

Covers three things a reviewer cares about:
  1. Every read tool returns correct data in mock mode.
  2. Failure paths behave — not-found, write-gating, retry/backoff.
  3. The MCP server itself registers and runs the tools.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from buildertrend_mcp import mock_data
from buildertrend_mcp.client import BuildertrendClient, _Op
from buildertrend_mcp.config import Config
from buildertrend_mcp.errors import APIUnavailableError, NotFoundError, WriteAccessError


@pytest.fixture(autouse=True)
def _fresh_dataset():
    """Restore the sample dataset before every test."""
    mock_data.reset()
    yield
    mock_data.reset()


def _client(**overrides) -> BuildertrendClient:
    base = dict(mode="mock", retry_base_delay=0.001)
    base.update(overrides)
    return BuildertrendClient(Config(**base))


# -- read operations -------------------------------------------------------


def test_list_jobs_returns_all_five():
    jobs = _client().list_jobs()
    assert len(jobs) == 5
    assert {j["id"] for j in jobs} == {"BT-2041", "BT-2052", "BT-2068", "BT-2071", "BT-1998"}
    # list view is a summary, not the heavy nested collections
    assert "schedule" not in jobs[0]


def test_list_jobs_filters_by_status():
    in_progress = _client().list_jobs(status="in progress")
    assert len(in_progress) == 3
    assert all(j["status"] == "In Progress" for j in in_progress)


def test_get_job_returns_full_record():
    job = _client().get_job("BT-2041")
    assert job["name"].startswith("Hargrove")
    assert len(job["schedule"]) == 7
    assert job["budget"]["projected_margin_pct"] == 18.5


def test_get_budget_adds_derived_fields():
    budget = _client().get_budget("BT-2041")
    assert budget["cost_to_date"] == 92_640.00
    assert budget["cost_remaining_vs_estimate"] == pytest.approx(151_900.00 - 92_640.00)
    assert len(budget["lines"]) == 8


def test_schedule_pos_cos_selections_logs_contacts():
    c = _client()
    assert len(c.get_schedule("BT-2052")["schedule"]) == 7
    assert len(c.get_purchase_orders("BT-2041")["purchase_orders"]) == 4
    assert len(c.get_change_orders("BT-2041")["change_orders"]) == 2
    assert len(c.get_selections("BT-2041")["selections"]) == 4
    assert len(c.get_contacts("BT-2041")["contacts"]) == 3


def test_daily_logs_respects_limit_and_orders_newest_first():
    logs = _client().get_daily_logs("BT-2041", limit=2)["daily_logs"]
    assert len(logs) == 2
    assert logs[0]["date"] >= logs[1]["date"]


def test_upcoming_milestones_spans_jobs_and_excludes_complete():
    result = _client().get_upcoming_milestones(within_days=45)
    milestones = result["milestones"]
    assert milestones, "expected at least one upcoming milestone"
    assert all(m["status"] != "Complete" for m in milestones)
    # sorted soonest-first
    ends = [m["end"] for m in milestones]
    assert ends == sorted(ends)


# -- failure paths ---------------------------------------------------------


def test_unknown_job_raises_not_found():
    with pytest.raises(NotFoundError):
        _client().get_job("BT-9999")


def test_writes_blocked_by_default():
    with pytest.raises(WriteAccessError):
        _client().create_todo("BT-2041", "Order tile")


def test_write_succeeds_when_enabled():
    c = _client(enable_writes=True)
    before = len(c.get_job("BT-2041")["todos"])
    created = c.create_todo("BT-2041", "Order tile", assignee="Dana Reyes", due="2026-06-01")
    assert created["created"]["task"] == "Order tile"
    assert created["created"]["id"].startswith("TD-")
    assert len(c.get_job("BT-2041")["todos"]) == before + 1


def test_retry_recovers_from_transient_failures():
    """A retryable error should be retried until it succeeds."""
    c = _client(max_retries=3)
    real_execute = c._execute
    attempts = {"n": 0}

    def flaky(op: _Op):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise APIUnavailableError("simulated upstream blip")
        return real_execute(op)

    c._execute = flaky
    jobs = c.list_jobs()
    assert attempts["n"] == 3  # failed twice, succeeded on the third
    assert len(jobs) == 5


def test_retry_gives_up_after_max_attempts():
    """A persistently failing call exhausts retries then raises."""
    c = _client(max_retries=2)
    attempts = {"n": 0}

    def always_fail(op: _Op):
        attempts["n"] += 1
        raise APIUnavailableError("upstream down")

    c._execute = always_fail
    with pytest.raises(APIUnavailableError):
        c.list_jobs()
    assert attempts["n"] == 3  # 1 initial + 2 retries


def test_non_retryable_error_is_not_retried():
    """A not-found is final — it must not burn retries."""
    c = _client(max_retries=3)
    attempts = {"n": 0}
    real_execute = c._execute

    def counting(op: _Op):
        attempts["n"] += 1
        return real_execute(op)

    c._execute = counting
    with pytest.raises(NotFoundError):
        c.get_job("BT-0000")
    assert attempts["n"] == 1


# -- MCP server ------------------------------------------------------------


def test_mcp_server_registers_every_tool():
    from buildertrend_mcp.server import mcp

    tools = asyncio.run(mcp.list_tools())
    names = {t.name for t in tools}
    expected = {
        "list_jobs", "get_job_details", "get_job_schedule", "get_job_budget",
        "get_purchase_orders", "get_change_orders", "get_selections",
        "get_daily_logs", "get_job_contacts", "get_upcoming_milestones",
        "create_todo",
    }
    assert names == expected
    # every tool must carry a docstring — Claude relies on it
    assert all(t.description for t in tools)


def test_mcp_tool_call_returns_valid_json():
    from buildertrend_mcp.server import mcp

    result = asyncio.run(mcp.call_tool("list_jobs", {"status": "In Progress"}))
    # FastMCP returns (content_blocks, structured_result); the text block
    # carries our JSON string.
    content = result[0] if isinstance(result, tuple) else result
    text = content[0].text
    parsed = json.loads(text)
    assert isinstance(parsed, list)
    assert len(parsed) == 3


def test_mcp_tool_call_surfaces_errors_as_json():
    from buildertrend_mcp.server import mcp

    result = asyncio.run(mcp.call_tool("get_job_details", {"job_id": "BT-9999"}))
    content = result[0] if isinstance(result, tuple) else result
    parsed = json.loads(content[0].text)
    assert parsed["error"] == "not_found"
