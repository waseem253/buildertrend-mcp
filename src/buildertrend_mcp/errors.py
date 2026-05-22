"""Typed error hierarchy for the Buildertrend connector.

Every failure path surfaces as one of these so the MCP layer can turn it into a
clear, actionable message for Claude instead of leaking a raw stack trace.
"""

from __future__ import annotations


class BuildertrendError(Exception):
    """Base class for every error this connector raises."""

    #: Short, stable code Claude (or a human) can branch on.
    code = "buildertrend_error"
    #: Whether retrying the same request might succeed.
    retryable = False

    def as_tool_error(self) -> str:
        """Render a one-line message safe to hand back to the model."""
        return f"[{self.code}] {self}"


class ConfigurationError(BuildertrendError):
    """The connector is misconfigured (missing env vars, bad mode, etc.)."""

    code = "configuration_error"


class AuthenticationError(BuildertrendError):
    """Credentials were rejected, or a token could not be obtained/refreshed."""

    code = "authentication_error"


class NotFoundError(BuildertrendError):
    """The requested job/record does not exist."""

    code = "not_found"


class RateLimitError(BuildertrendError):
    """Buildertrend returned HTTP 429 — back off and retry."""

    code = "rate_limited"
    retryable = True

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        #: Seconds the server asked us to wait, if it told us.
        self.retry_after = retry_after


class APIUnavailableError(BuildertrendError):
    """A transient upstream failure (5xx, timeout, connection reset)."""

    code = "api_unavailable"
    retryable = True


class WriteAccessError(BuildertrendError):
    """A write was attempted without write-scoped API access."""

    code = "write_access_required"
