"""Client de l'API locale CrowdSec : uniquement la connexion et la lecture."""
from __future__ import annotations

import asyncio

import aiohttp

# CrowdSec refuse la connexion (401) si le User-Agent ne contient pas exactement
# un « / » ; celui de Home Assistant en contient plusieurs.
USER_AGENT = "ha-crowdsec-radar/v0.1.0"


class CrowdSecError(Exception):
    """API injoignable ou réponse inattendue."""


class CrowdSecAuthError(CrowdSecError):
    """Identifiants refusés."""


class CrowdSecClient:
    def __init__(self, session, url: str, machine: str, password: str) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._machine = machine
        self._password = password
        self._token: str | None = None

    async def _request(self, method, path, headers=None, **kwargs):
        try:
            async with self._session.request(
                method, f"{self._url}/v1{path}",
                headers={"User-Agent": USER_AGENT, **(headers or {})},
                timeout=aiohttp.ClientTimeout(total=20), **kwargs
            ) as response:
                if response.status in (401, 403):
                    raise CrowdSecAuthError("Identifiants refusés")
                if response.status >= 400:
                    raise CrowdSecError(f"Réponse HTTP {response.status}")
                return await response.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise CrowdSecError(f"API CrowdSec injoignable : {err}") from err

    async def login(self) -> None:
        data = await self._request(
            "POST", "/watchers/login",
            json={"machine_id": self._machine, "password": self._password},
        )
        if not isinstance(data, dict) or not data.get("token"):
            raise CrowdSecError("Jeton absent de la réponse")
        self._token = data["token"]

    async def alerts(self, hours: int) -> list:
        if self._token is not None:
            try:
                return await self._alerts(hours)
            except CrowdSecAuthError:
                self._token = None  # jeton expiré
        await self.login()
        return await self._alerts(hours)

    async def _alerts(self, hours: int) -> list:
        data = await self._request(
            "GET", "/alerts",
            params={"since": f"{hours}h", "limit": "1000", "include_capi": "false"},
            headers={"Authorization": f"Bearer {self._token}"},
        )
        return data or []
