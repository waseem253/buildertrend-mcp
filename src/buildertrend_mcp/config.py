"""Connector configuration, loaded once from the environment.

Every knob has a safe default so the connector runs out of the box in mock
mode with no environment set up at all.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from .errors import ConfigurationError

_VALID_MODES = {"mock", "live"}
_VALID_AUTH = {"api_key", "oauth2"}


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    mode: str = "mock"
    base_url: str = "https://api.buildertrend.com/v1"
    auth_kind: str = "api_key"
    api_key: str | None = None
    token_url: str | None = None
    client_id: str | None = None
    client_secret: str | None = None
    scope: str | None = None
    max_retries: int = 3
    retry_base_delay: float = 0.5
    request_timeout: float = 20.0
    enable_writes: bool = False

    @classmethod
    def from_env(cls) -> "Config":
        mode = os.getenv("BUILDERTREND_API_MODE", "mock").strip().lower()
        if mode not in _VALID_MODES:
            raise ConfigurationError(
                f"BUILDERTREND_API_MODE must be one of {sorted(_VALID_MODES)}, got {mode!r}"
            )

        auth_kind = os.getenv("BUILDERTREND_AUTH", "api_key").strip().lower()
        if auth_kind not in _VALID_AUTH:
            raise ConfigurationError(
                f"BUILDERTREND_AUTH must be one of {sorted(_VALID_AUTH)}, got {auth_kind!r}"
            )

        try:
            max_retries = int(os.getenv("BUILDERTREND_MAX_RETRIES", "3"))
        except ValueError as exc:
            raise ConfigurationError("BUILDERTREND_MAX_RETRIES must be an integer") from exc

        return cls(
            mode=mode,
            base_url=os.getenv("BUILDERTREND_BASE_URL", cls.base_url),
            auth_kind=auth_kind,
            api_key=os.getenv("BUILDERTREND_API_KEY"),
            token_url=os.getenv("BUILDERTREND_TOKEN_URL"),
            client_id=os.getenv("BUILDERTREND_CLIENT_ID"),
            client_secret=os.getenv("BUILDERTREND_CLIENT_SECRET"),
            scope=os.getenv("BUILDERTREND_SCOPE"),
            max_retries=max(0, max_retries),
            enable_writes=_flag("BUILDERTREND_ENABLE_WRITES", False),
        )
