"""Backend-only Supabase PostgREST & Storage HTTP client (service-role key).

Security invariant: The service-role key is strictly kept on the backend and
must never be exposed to frontend code or API responses.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import httpx

from ..core.config import Settings, get_settings


class SupabaseNotConfiguredError(RuntimeError):
    """Raised when Supabase URL or service-role key is missing."""


class SupabaseAPIError(RuntimeError):
    """Raised when Supabase PostgREST or Storage returns an error response."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class SupabaseClient:
    """Thin async REST/Storage client over Supabase HTTP APIs using httpx."""

    def __init__(self, settings: Settings) -> None:
        self.url = settings.supabase_url.rstrip("/")
        self.service_key = settings.supabase_service_role_key.strip()
        self.timeout = 20.0

    @property
    def is_configured(self) -> bool:
        return bool(self.url and self.service_key)

    def _require_configured(self) -> None:
        if not self.is_configured:
            raise SupabaseNotConfiguredError(
                "Supabase backend credentials are not configured. "
                "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in backend/.env."
            )

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        self._require_configured()
        headers = {
            "apikey": self.service_key,
            "Authorization": f"Bearer {self.service_key}",
            "Content-Type": "application/json",
        }
        if extra:
            headers.update(extra)
        return headers

    def _handle_error(self, response: httpx.Response) -> None:
        try:
            payload = response.json()
            message = payload.get("message") or payload.get("error") or str(payload)
        except Exception:
            message = response.text or f"HTTP {response.status_code}"
        raise SupabaseAPIError(status_code=response.status_code, detail=message)

    # ------------------------------------------------------------------
    # PostgREST table operations
    # ------------------------------------------------------------------

    async def select(
        self,
        table: str,
        params: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        self._require_configured()
        endpoint = f"{self.url}/rest/v1/{table}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(endpoint, headers=self._headers(), params=params)
        if resp.status_code >= 400:
            self._handle_error(resp)
        data = resp.json()
        return data if isinstance(data, list) else []

    async def select_with_count(
        self,
        table: str,
        params: dict[str, str] | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        self._require_configured()
        endpoint = f"{self.url}/rest/v1/{table}"
        headers = self._headers({"Prefer": "count=exact"})
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(endpoint, headers=headers, params=params)
        if resp.status_code >= 400:
            self._handle_error(resp)
        items = resp.json() if resp.content else []
        total = len(items)
        content_range = resp.headers.get("content-range", "")
        if "/" in content_range:
            raw_total = content_range.split("/")[-1]
            if raw_total.isdigit():
                total = int(raw_total)
        return items if isinstance(items, list) else [], total

    async def insert(self, table: str, payload: dict[str, Any]) -> dict[str, Any]:
        self._require_configured()
        endpoint = f"{self.url}/rest/v1/{table}"
        headers = self._headers({"Prefer": "return=representation"})
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
        if resp.status_code >= 400:
            self._handle_error(resp)
        rows = resp.json()
        return rows[0] if isinstance(rows, list) and rows else payload

    async def update(
        self,
        table: str,
        filters: dict[str, str],
        payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        self._require_configured()
        endpoint = f"{self.url}/rest/v1/{table}"
        headers = self._headers({"Prefer": "return=representation"})
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.patch(endpoint, headers=headers, params=filters, json=payload)
        if resp.status_code >= 400:
            self._handle_error(resp)
        rows = resp.json()
        return rows if isinstance(rows, list) else []

    async def delete(self, table: str, filters: dict[str, str]) -> None:
        self._require_configured()
        endpoint = f"{self.url}/rest/v1/{table}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.delete(endpoint, headers=self._headers(), params=filters)
        if resp.status_code >= 400:
            self._handle_error(resp)

    # ------------------------------------------------------------------
    # Private Storage operations
    # ------------------------------------------------------------------

    async def upload_file(
        self,
        bucket: str,
        object_path: str,
        data: bytes,
        content_type: str,
        upsert: bool = False,
    ) -> str:
        self._require_configured()
        endpoint = f"{self.url}/storage/v1/object/{bucket}/{object_path.lstrip('/')}"
        headers = self._headers(
            {
                "Content-Type": content_type,
                "x-upsert": "true" if upsert else "false",
            }
        )
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(endpoint, headers=headers, content=data)
        if resp.status_code >= 400:
            self._handle_error(resp)
        return object_path.lstrip("/")

    async def create_signed_url(
        self,
        bucket: str,
        object_path: str,
        expires_in: int = 3600,
    ) -> str | None:
        self._require_configured()
        clean_path = object_path.lstrip("/")
        endpoint = f"{self.url}/storage/v1/object/sign/{bucket}/{clean_path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                endpoint,
                headers=self._headers(),
                json={"expiresIn": expires_in},
            )
        if resp.status_code >= 400:
            return None
        signed = resp.json().get("signedURL") or resp.json().get("signedUrl")
        if not signed:
            return None
        if signed.startswith("http"):
            return signed
        return f"{self.url}/storage/v1{signed}"

    async def delete_file(self, bucket: str, object_path: str) -> None:
        self._require_configured()
        endpoint = f"{self.url}/storage/v1/object/{bucket}/{object_path.lstrip('/')}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.delete(endpoint, headers=self._headers())
        if resp.status_code >= 400 and resp.status_code != 404:
            self._handle_error(resp)


@lru_cache(maxsize=1)
def get_supabase_client() -> SupabaseClient:
    return SupabaseClient(get_settings())
