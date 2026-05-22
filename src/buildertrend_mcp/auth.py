"""Pluggable authentication for the Buildertrend connector.

Buildertrend's API authentication varies by account type and partner status —
some accounts use a static API key, others a partner OAuth 2.0 client. Rather
than guess, the connector supports both behind one interface, selected by the
``BUILDERTREND_AUTH`` config value. Mock mode uses a no-op provider.

This module is deliberately self-contained so the live-mode auth path can be
exercised and reviewed without the rest of the connector.
"""

from __future__ import annotations

import time
from typing import Protocol

import httpx

from .errors import AuthenticationError, ConfigurationError


class AuthProvider(Protocol):
    """Anything that can authorize an outgoing Buildertrend request."""

    def headers(self) -> dict[str, str]:
        """Return headers to merge into the request (may trigger a refresh)."""
        ...


class NullAuth:
    """No-op provider used in mock mode."""

    def headers(self) -> dict[str, str]:
        return {}


class ApiKeyAuth:
    """Static API-key auth — the simplest Buildertrend account tier."""

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ConfigurationError("BUILDERTREND_API_KEY is required for api_key auth")
        self._api_key = api_key

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}


class OAuth2ClientCredentials:
    """OAuth 2.0 client-credentials grant with in-memory token caching.

    Tokens are fetched lazily on first use and refreshed automatically once
    they fall inside ``_refresh_skew`` seconds of expiry, so callers never see
    an expired token.
    """

    #: Refresh this many seconds before the token actually expires.
    _refresh_skew = 60.0

    def __init__(
        self,
        token_url: str,
        client_id: str,
        client_secret: str,
        scope: str | None = None,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        if not (token_url and client_id and client_secret):
            raise ConfigurationError(
                "OAuth2 auth needs BUILDERTREND_TOKEN_URL, _CLIENT_ID and _CLIENT_SECRET"
            )
        self._token_url = token_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._scope = scope
        self._http = http_client or httpx.Client(timeout=15.0)
        self._token: str | None = None
        self._expires_at = 0.0

    def _token_valid(self) -> bool:
        return self._token is not None and time.monotonic() < self._expires_at - self._refresh_skew

    def _fetch_token(self) -> None:
        data = {
            "grant_type": "client_credentials",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
        }
        if self._scope:
            data["scope"] = self._scope
        try:
            resp = self._http.post(self._token_url, data=data)
        except httpx.HTTPError as exc:  # network failure reaching the token endpoint
            raise AuthenticationError(f"could not reach token endpoint: {exc}") from exc

        if resp.status_code != 200:
            raise AuthenticationError(
                f"token endpoint rejected credentials (HTTP {resp.status_code})"
            )

        payload = resp.json()
        token = payload.get("access_token")
        if not token:
            raise AuthenticationError("token endpoint response had no access_token")
        self._token = token
        # Default to 1h if the server omits expires_in.
        self._expires_at = time.monotonic() + float(payload.get("expires_in", 3600))

    def headers(self) -> dict[str, str]:
        if not self._token_valid():
            self._fetch_token()
        return {"Authorization": f"Bearer {self._token}"}


def build_auth(
    *,
    mode: str,
    auth_kind: str,
    api_key: str | None,
    token_url: str | None,
    client_id: str | None,
    client_secret: str | None,
    scope: str | None,
) -> AuthProvider:
    """Construct the auth provider implied by the connector config."""
    if mode == "mock":
        return NullAuth()
    if auth_kind == "api_key":
        return ApiKeyAuth(api_key or "")
    if auth_kind == "oauth2":
        return OAuth2ClientCredentials(
            token_url or "", client_id or "", client_secret or "", scope
        )
    raise ConfigurationError(f"unknown BUILDERTREND_AUTH value: {auth_kind!r}")
