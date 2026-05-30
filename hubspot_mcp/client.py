"""HubSpot CRM v3 REST API client."""

import os
from typing import Any

import httpx

HUBSPOT_API_BASE_DEFAULT = "https://api.hubapi.com"
HUBSPOT_TOKEN_ENV = "HUBSPOT_ACCESS_TOKEN"
HUBSPOT_API_BASE_ENV = "HUBSPOT_API_BASE"
HUBSPOT_ALLOW_WRITE_ENV = "HUBSPOT_ALLOW_WRITE"


class HubspotAPIError(Exception):
    """Raised when the HubSpot API returns an error."""

    def __init__(self, message: str, status_code: int | None = None, response_body: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_body = response_body


class HubspotClient:
    """Async client for HubSpot CRM v3 REST API.

    Auth: Bearer token (Private App access token preferred; OAuth tokens also work).
    """

    def __init__(self):
        token = os.environ.get(HUBSPOT_TOKEN_ENV)
        if not token:
            raise ValueError("HUBSPOT_ACCESS_TOKEN environment variable is required")
        self._token = token
        self._base_url = os.environ.get(HUBSPOT_API_BASE_ENV, HUBSPOT_API_BASE_DEFAULT)
        self._write_actions_enabled = os.environ.get(HUBSPOT_ALLOW_WRITE_ENV, "false").lower() == "true"
        self._client: httpx.AsyncClient | None = None

    @property
    def write_actions_enabled(self) -> bool:
        return self._write_actions_enabled

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def _get_http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                headers=self._headers(),
                timeout=httpx.Timeout(30.0, connect=10.0),
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _handle_response(self, response: httpx.Response) -> dict[str, Any]:
        try:
            body = response.json() if response.content else {"success": True}
        except Exception:
            body = {"raw": response.text}

        if response.status_code >= 400:
            if response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "10")
                try:
                    retry_seconds = int(retry_after)
                except ValueError:
                    retry_seconds = 10
                return {"error": "rate_limited", "retry_after_seconds": retry_seconds}
            raise HubspotAPIError(
                message=f"HubSpot API error: {response.status_code}",
                status_code=response.status_code,
                response_body=body,
            )
        return body

    async def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        client = await self._get_http()
        response = await client.get(path, params=params)
        return self._handle_response(response)

    async def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        client = await self._get_http()
        response = await client.post(path, json=body)
        return self._handle_response(response)
