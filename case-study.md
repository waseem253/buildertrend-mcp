# Buildertrend MCP Connector — Claude ↔ Buildertrend

**Repository:** https://github.com/waseem253/buildertrend-mcp

## The problem

A residential building / home-additions company runs its day-to-day on
Buildertrend — jobs, budgets, schedules, selections, change orders. The team
also runs operations through Anthropic's Claude (Cowork desktop), which can
reach external systems through MCP (Model Context Protocol) connectors.

What was missing was the bridge: a way for Claude to *read* Buildertrend
directly, so a manager could ask "is the Hargrove job on budget?" or "what
milestones land in the next two weeks?" in plain language instead of clicking
through the platform.

## The build

An MCP server (Python, FastMCP) that wraps the Buildertrend API and exposes it
to Claude as **11 tools** — list jobs, job details, schedules, budgets with
margin tracking, purchase orders, change orders, selections, daily logs,
contacts, a cross-job upcoming-milestones view, and one gated write tool.

It runs in two modes behind one codebase. **Mock mode** serves a realistic
Buildertrend-shaped sample dataset with zero credentials — clone, install, and
it works offline. **Live mode** issues real HTTP calls to the Buildertrend
REST API. Both share the same retry/backoff logic and the same typed-error
surface, so going live is a configuration change, not a rewrite.

## Architecture

```
Claude (Cowork / Desktop)
   → MCP server · 11 tools (FastMCP, stdio)
   → Buildertrend client · mode router
        → retry + backoff (429 / 5xx / timeout · exponential + jitter)
        → auth · API key  |  OAuth 2.0 client-credentials
   → live: Buildertrend REST API   ·   mock: Buildertrend-shaped dataset
```

Authentication is pluggable because Buildertrend's API auth varies by account
type — the connector supports both a static API key and an OAuth 2.0
client-credentials flow. Write operations are built but gated behind an
environment flag, so nothing writes until a write-scoped credential is
confirmed.

## Why it matters

- **Resilient by design** — transient failures (429, 5xx, timeouts) retry with
  exponential backoff and jitter; permanent errors (404, 401) fail fast; tools
  return structured JSON errors instead of crashing the MCP session.
- **Honest about access** — Buildertrend's API is partner/plan-gated. The
  connector ships read-complete and write-gated, with the feasibility
  trade-offs documented rather than over-promised.
- **Verifiable** — 16-test suite covering every tool, the not-found path, the
  write gate and the retry logic; plus a credential-free demo and a verified
  stdio handshake.

## Stack

Python · MCP / Model Context Protocol (FastMCP) · REST APIs · OAuth 2.0 · httpx · pytest

---

**Waseem Iftikhar** — AI / Backend Engineer
