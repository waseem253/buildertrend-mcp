# Buildertrend MCP Connector

An [MCP](https://modelcontextprotocol.io) server that wraps the **Buildertrend**
construction-management API and exposes it to **Claude** — Claude Cowork
desktop, Claude Desktop, or any MCP client. Ask Claude about your jobs,
schedules, budgets and selections in plain language; it reads the answer
straight from Buildertrend.

This repository is a **working proof-of-concept**. It runs today against a
bundled sample dataset (no Buildertrend account needed), and switches to a live
account with a config change — see [Going live](#going-live).

> **Built by Waseem Iftikhar** as a demonstration connector. The sample data
> models a fictional residential builder, "Cornerstone Residential".

---

## What Claude can do with it

| Tool | What it returns |
|---|---|
| `list_jobs` | All jobs — status, address, contract value, % complete. Start here. |
| `get_job_details` | Full record for one job, every collection included. |
| `get_job_schedule` | Phases with start/end dates and status. |
| `get_job_budget` | Estimated vs actual vs committed cost, margin, cost lines, allowances. |
| `get_purchase_orders` | POs with vendor, amount, billing status. |
| `get_change_orders` | Change orders with description, amount, approval status. |
| `get_selections` | Client selections — choice, status, due date. |
| `get_daily_logs` | Site logs, newest first (optional `limit`). |
| `get_job_contacts` | Homeowners, architects, engineers tied to a job. |
| `get_upcoming_milestones` | Milestones ending within N days, across **all** jobs. |
| `create_todo` | Create a to-do **(write — gated, see below)**. |

Example things to ask Claude once it is connected:

- *"Which jobs are active and how far along is each one?"*
- *"Is the Hargrove job tracking on budget? What's been spent vs estimated?"*
- *"What selections are still waiting on a client decision?"*
- *"What milestones land in the next two weeks across all jobs?"*

---

## Quick start (mock mode — no credentials)

Requires Python 3.10+.

```bash
git clone https://github.com/waseem253/buildertrend-mcp.git
cd buildertrend-mcp

python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Check it works — this prints a project briefing assembled from the tools:

```bash
python examples/demo.py
```

Run the test suite:

```bash
pip install pytest
pytest -q
```

---

## Connecting it to Claude

Claude launches the server as a subprocess over stdio. After `pip install -e .`
the `buildertrend-mcp` command is on your PATH.

**Claude Desktop / Cowork** — add this to your MCP config
(`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "buildertrend": {
      "command": "/absolute/path/to/buildertrend-mcp/.venv/bin/buildertrend-mcp"
    }
  }
}
```

Restart Claude. The eleven tools above appear and Claude can call them.

To run it without installing, point at the module instead:

```json
{
  "mcpServers": {
    "buildertrend": {
      "command": "/absolute/path/to/.venv/bin/python",
      "args": ["-m", "buildertrend_mcp"],
      "env": { "PYTHONPATH": "/absolute/path/to/buildertrend-mcp/src" }
    }
  }
}
```

---

## Going live

The connector has two modes, set by `BUILDERTREND_API_MODE`:

| Mode | Behaviour |
|---|---|
| `mock` *(default)* | Serves the bundled sample dataset. Offline, no credentials. |
| `live` | Issues real HTTP calls to the Buildertrend REST API. |

Switching is **configuration only** — no code changes. `mock` and `live` share
the same retry logic, the same typed errors and the same not-found semantics,
so behaviour is consistent.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `BUILDERTREND_API_MODE` | `mock` | `mock` or `live`. |
| `BUILDERTREND_BASE_URL` | `https://api.buildertrend.com/v1` | Live API base URL. |
| `BUILDERTREND_AUTH` | `api_key` | `api_key` or `oauth2`. |
| `BUILDERTREND_API_KEY` | — | API key, when `BUILDERTREND_AUTH=api_key`. |
| `BUILDERTREND_TOKEN_URL` | — | OAuth 2.0 token endpoint, when `BUILDERTREND_AUTH=oauth2`. |
| `BUILDERTREND_CLIENT_ID` | — | OAuth 2.0 client id. |
| `BUILDERTREND_CLIENT_SECRET` | — | OAuth 2.0 client secret. |
| `BUILDERTREND_SCOPE` | — | OAuth 2.0 scope (optional). |
| `BUILDERTREND_MAX_RETRIES` | `3` | Retries for transient failures. |
| `BUILDERTREND_ENABLE_WRITES` | `false` | Must be `true` to allow `create_todo`. |

Two auth strategies are supported (`src/buildertrend_mcp/auth.py`) because
Buildertrend's authentication **varies by account type** — see the honest note
below.

---

## A straight answer on Buildertrend API access

Buildertrend's API is **not openly self-service**. From current research:

- API access is **customer-first**: you generally need a Buildertrend account
  on a qualifying plan, then request API credentials through their
  support / developer process.
- Buildertrend runs a **partner program** and is rolling out an API-based
  integration Marketplace.
- **Exactly what a given account can do — read scope, write scope, OAuth vs API
  key — depends on the plan tier and partner status.**

**What that means for this connector:**

- The **read-only scope** (jobs, schedules, budgets, POs, change orders,
  selections, daily logs, contacts) is achievable as soon as the account's plan
  includes API access. This is the recommended first milestone.
- The **write features** (`create_todo`, and later create/update of schedule
  items or daily logs) require a **write-scoped** credential. They are built but
  gated behind `BUILDERTREND_ENABLE_WRITES` so nothing writes until that access
  is confirmed.
- **Action for the account owner:** confirm with Buildertrend support whether
  your plan tier includes API access, and which auth method (API key or OAuth 2.0)
  it issues. The connector already supports both.
- **If full API access is not available** on the account, the fallback is
  Buildertrend's scheduled report / data exports as a read source — slower and
  read-only, but workable. That path is not implemented here; it would be scoped
  once the account's actual access level is known.

This connector does not scrape the Buildertrend web UI. Scraping is brittle and
against their terms; it is not a path this project will take.

---

## How failures are handled

Robustness is the point of a connector, so failure handling is explicit:

- **Typed errors** — every failure is one of a small set of error types
  (`src/buildertrend_mcp/errors.py`): `authentication_error`, `not_found`,
  `rate_limited`, `api_unavailable`, `write_access_required`,
  `configuration_error`.
- **Automatic retry with backoff** — transient failures (HTTP 429, 5xx,
  timeouts, connection resets) are retried with exponential backoff and jitter,
  up to `BUILDERTREND_MAX_RETRIES`. A server `Retry-After` header is honoured.
- **No pointless retries** — a `not_found` or `authentication_error` is final
  and fails fast; retries are never burned on errors that cannot recover.
- **Tools never crash the session** — every tool catches errors and returns a
  structured JSON `{"error": ...}` object, so Claude gets something it can
  reason about instead of a dropped connection.

The retry behaviour is covered directly by the test suite
(`test_retry_recovers_from_transient_failures`,
`test_retry_gives_up_after_max_attempts`,
`test_non_retryable_error_is_not_retried`).

---

## Project layout

```
src/buildertrend_mcp/
  server.py      MCP server — 11 tool definitions
  client.py     Buildertrend client — mock + live, retry/backoff wrapper
  auth.py       Pluggable auth — API key or OAuth 2.0 client-credentials
  config.py     Environment-driven configuration
  errors.py     Typed error hierarchy
  mock_data.py  Sample dataset shaped like the Buildertrend domain model
examples/demo.py   Runnable, credential-free demo
tests/test_server.py  Verification suite (16 tests)
docs/             Architecture + sequence diagrams
```

## Limitations (proof-of-concept)

- Live mode is **wired but unverified against a real account** — it needs a
  Buildertrend credential to exercise, which is the first thing to obtain.
- The live HTTP paths assume a conventional REST shape; exact endpoint paths and
  payloads are aligned during integration once API docs for the account tier
  are available.
- Read scope is complete; write scope ships one representative tool
  (`create_todo`) as the pattern for the later create/update milestone.

## License

MIT
