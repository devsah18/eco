from typing import Dict, Any, List, Optional
import httpx
from config import settings


class SupabaseBackendClient:
    """Backend-only Supabase PostgREST client using SUPABASE_SERVICE_ROLE_KEY."""

    def __init__(self):
        self.base_url = f"{settings.SUPABASE_URL}/rest/v1" if settings.SUPABASE_URL else ""
        self.headers = {
            "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
            "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    @property
    def enabled(self) -> bool:
        return settings.supabase_configured

    async def select(self, table: str, params: Dict[str, str]) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{self.base_url}/{table}", headers=self.headers, params=params)
            resp.raise_for_status()
            return resp.json()

    async def insert(self, table: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{self.base_url}/{table}", headers=self.headers, json=payload)
            resp.raise_for_status()
            rows = resp.json()
            return rows[0] if rows else payload

    async def upsert(self, table: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        headers = {**self.headers, "Prefer": "resolution=merge-duplicates,return=representation"}
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(f"{self.base_url}/{table}", headers=headers, json=payload)
            resp.raise_for_status()
            rows = resp.json()
            return rows[0] if rows else payload

    async def update(self, table: str, params: Dict[str, str], payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(f"{self.base_url}/{table}", headers=self.headers, params=params, json=payload)
            resp.raise_for_status()
            return resp.json()

    async def delete(self, table: str, params: Dict[str, str]) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.delete(f"{self.base_url}/{table}", headers=self.headers, params=params)
            resp.raise_for_status()


supabase_db = SupabaseBackendClient()
