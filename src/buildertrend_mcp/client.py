"""Buildertrend API client.

One client, two modes:

* ``mock``  — serves the bundled sample dataset. No credentials, fully offline.
* ``live``  — issues real HTTP calls against the Buildertrend REST API.

Both modes share the same retry/backoff wrapper and the same typed-error
surface, so behaviour the MCP tools rely on (error handling, not-found
semantics) is identical whichever mode is active. Switching to a real account
is a config change, not a code change.
"""

from __future__ import annotations

import logging
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from . import mock_data
from .auth import build_auth
from .config import Config
from .errors import (
    APIUnavailableError,
    AuthenticationError,
    BuildertrendError,
    NotFoundError,
    RateLimitError,
    WriteAccessError,
)

log = logging.getLogger("buildertrend_mcp.client")


@dataclass
class _Op:
    """A single API operation, with both a mock and a live realisation."""

    method: str
    path: str
    mock: Callable[[], Any]
    params: dict[str, Any] = field(default_factory=dict)
    json_body: dict[str, Any] | None = None


class BuildertrendClient:
    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.from_env()
        self._auth = build_auth(
            mode=self.config.mode,
            auth_kind=self.config.auth_kind,
            api_key=self.config.api_key,
            token_url=self.config.token_url,
            client_id=self.config.client_id,
            client_secret=self.config.client_secret,
            scope=self.config.scope,
        )
        self._http: httpx.Client | None = None
        if self.config.mode == "live":
            self._http = httpx.Client(
                base_url=self.config.base_url,
                timeout=self.config.request_timeout,
            )

    # -- retry/backoff -----------------------------------------------------

    def _backoff_delay(self, attempt: int, exc: BuildertrendError) -> float:
        """Exponential backoff with jitter; honours a server Retry-After."""
        if isinstance(exc, RateLimitError) and exc.retry_after is not None:
            return exc.retry_after
        base = self.config.retry_base_delay * (2 ** attempt)
        return base + random.uniform(0, base * 0.25)

    def _request(self, op: _Op) -> Any:
        """Run an operation, retrying transient failures up to ``max_retries``."""
        attempt = 0
        while True:
            try:
                return self._execute(op)
            except BuildertrendError as exc:
                if not exc.retryable or attempt >= self.config.max_retries:
                    raise
                delay = self._backoff_delay(attempt, exc)
                log.warning(
                    "%s %s failed (%s); retry %d/%d in %.2fs",
                    op.method, op.path, exc.code, attempt + 1,
                    self.config.max_retries, delay,
                )
                time.sleep(delay)
                attempt += 1

    def _execute(self, op: _Op) -> Any:
        if self.config.mode == "mock":
            return op.mock()
        return self._execute_live(op)

    def _execute_live(self, op: _Op) -> Any:
        """Issue a real HTTP request and map the response onto typed errors."""
        assert self._http is not None
        try:
            resp = self._http.request(
                op.method,
                op.path,
                params=op.params or None,
                json=op.json_body,
                headers=self._auth.headers(),
            )
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            # Network-level failure — transient, let the retry wrapper handle it.
            raise APIUnavailableError(f"network error calling {op.path}: {exc}") from exc

        if resp.status_code == 401:
            raise AuthenticationError("Buildertrend rejected the credentials (HTTP 401)")
        if resp.status_code == 403:
            raise AuthenticationError("credentials lack scope for this resource (HTTP 403)")
        if resp.status_code == 404:
            raise NotFoundError(f"resource not found: {op.path}")
        if resp.status_code == 429:
            retry_after = resp.headers.get("Retry-After")
            raise RateLimitError(
                "Buildertrend rate limit hit (HTTP 429)",
                retry_after=float(retry_after) if retry_after else None,
            )
        if resp.status_code >= 500:
            raise APIUnavailableError(f"Buildertrend server error (HTTP {resp.status_code})")
        if resp.status_code >= 400:
            raise BuildertrendError(f"unexpected response (HTTP {resp.status_code}): {resp.text[:200]}")

        return resp.json()

    # -- internal helpers --------------------------------------------------

    def _job_or_404(self, job_id: str) -> dict[str, Any]:
        job = mock_data.get_job(job_id)
        if job is None:
            raise NotFoundError(f"no job with id {job_id!r}")
        return job

    @staticmethod
    def _summary(job: dict[str, Any]) -> dict[str, Any]:
        """Light projection of a job — the fields useful in a list view."""
        return {
            "id": job["id"],
            "name": job["name"],
            "status": job["status"],
            "address": job["address"],
            "project_manager": job["project_manager"],
            "contract_value": job["contract_value"],
            "start_date": job["start_date"],
            "estimated_completion": job["estimated_completion"],
            "percent_complete": job["percent_complete"],
        }

    # -- read operations ---------------------------------------------------

    def list_jobs(self, status: str | None = None) -> list[dict[str, Any]]:
        """Job summaries, optionally filtered by status (case-insensitive)."""
        def _mock() -> list[dict[str, Any]]:
            jobs = mock_data.all_jobs()
            if status:
                wanted = status.strip().lower()
                jobs = [j for j in jobs if j["status"].lower() == wanted]
            return [self._summary(j) for j in jobs]

        return self._request(_Op("GET", "/jobs", _mock, params={"status": status} if status else {}))

    def get_job(self, job_id: str) -> dict[str, Any]:
        """Full detail for one job."""
        return self._request(_Op("GET", f"/jobs/{job_id}", lambda: self._job_or_404(job_id)))

    def get_schedule(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            return {"job_id": job_id, "job_name": job["name"], "schedule": job["schedule"]}

        return self._request(_Op("GET", f"/jobs/{job_id}/schedule", _mock))

    def get_budget(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            budget = job["budget"]
            est = budget["estimated_cost"]
            actual = budget["actual_cost"]
            return {
                "job_id": job_id,
                "job_name": job["name"],
                "contract_value": job["contract_value"],
                "cost_to_date": actual,
                "cost_remaining_vs_estimate": round(est - actual, 2),
                **budget,
            }

        return self._request(_Op("GET", f"/jobs/{job_id}/budget", _mock))

    def get_purchase_orders(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            return {"job_id": job_id, "purchase_orders": job["purchase_orders"]}

        return self._request(_Op("GET", f"/jobs/{job_id}/purchase-orders", _mock))

    def get_change_orders(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            return {"job_id": job_id, "change_orders": job["change_orders"]}

        return self._request(_Op("GET", f"/jobs/{job_id}/change-orders", _mock))

    def get_selections(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            return {"job_id": job_id, "selections": job["selections"]}

        return self._request(_Op("GET", f"/jobs/{job_id}/selections", _mock))

    def get_daily_logs(self, job_id: str, limit: int | None = None) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            logs = sorted(job["daily_logs"], key=lambda x: x["date"], reverse=True)
            if limit is not None:
                logs = logs[:limit]
            return {"job_id": job_id, "daily_logs": logs}

        return self._request(_Op("GET", f"/jobs/{job_id}/daily-logs", _mock))

    def get_contacts(self, job_id: str) -> dict[str, Any]:
        def _mock() -> dict[str, Any]:
            job = self._job_or_404(job_id)
            return {"job_id": job_id, "contacts": job["contacts"]}

        return self._request(_Op("GET", f"/jobs/{job_id}/contacts", _mock))

    def get_upcoming_milestones(self, within_days: int = 30) -> dict[str, Any]:
        """Schedule items starting or ending within ``within_days`` of today,
        gathered across every job — Buildertrend has no single endpoint for
        this, so the connector composes it client-side."""
        from datetime import date, timedelta

        def _mock() -> dict[str, Any]:
            today = date(2026, 5, 22)
            horizon = today + timedelta(days=within_days)
            upcoming: list[dict[str, Any]] = []
            for job in mock_data.all_jobs():
                for item in job["schedule"]:
                    if item["status"] == "Complete":
                        continue
                    end = date.fromisoformat(item["end"])
                    if today <= end <= horizon:
                        upcoming.append({
                            "job_id": job["id"],
                            "job_name": job["name"],
                            "milestone": item["item"],
                            "start": item["start"],
                            "end": item["end"],
                            "status": item["status"],
                        })
            upcoming.sort(key=lambda x: x["end"])
            return {"within_days": within_days, "as_of": today.isoformat(), "milestones": upcoming}

        return self._request(_Op("GET", "/schedule/upcoming", _mock, params={"within_days": within_days}))

    # -- write operations --------------------------------------------------

    def create_todo(
        self, job_id: str, task: str, assignee: str | None = None, due: str | None = None
    ) -> dict[str, Any]:
        """Create a to-do on a job. Requires write-scoped API access; the
        connector refuses unless ``BUILDERTREND_ENABLE_WRITES`` is set."""
        if not self.config.enable_writes:
            raise WriteAccessError(
                "writes are disabled — set BUILDERTREND_ENABLE_WRITES=true and use a "
                "write-scoped Buildertrend credential to enable create/update tools"
            )

        def _mock() -> dict[str, Any]:
            todo = mock_data.add_todo(job_id, task, assignee, due)
            if todo is None:
                raise NotFoundError(f"no job with id {job_id!r}")
            return {"job_id": job_id, "created": todo}

        return self._request(
            _Op(
                "POST",
                f"/jobs/{job_id}/todos",
                _mock,
                json_body={"task": task, "assignee": assignee, "due": due},
            )
        )

    def close(self) -> None:
        if self._http is not None:
            self._http.close()
