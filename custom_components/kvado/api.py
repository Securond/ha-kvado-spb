"""API client for the KVADO mobile API."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

import aiohttp

from .const import API_BASE, API_HEADERS, REQUEST_TIMEOUT


class KvadoError(Exception):
    """Base KVADO API error."""


class KvadoAuthError(KvadoError):
    """Authentication failed."""


class KvadoConnectionError(KvadoError):
    """Cannot reach the KVADO API."""


class KvadoApiClient:
    """Thin async client around api.mobile.pc.kvado.ru."""

    def __init__(self, email: str, password: str) -> None:
        self._email = email
        self._password = password
        self._session_id: str | None = None

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{API_BASE}{path}"
        req_headers = dict(API_HEADERS)
        if self._session_id:
            req_headers["Session-Id"] = self._session_id
        if headers:
            req_headers.update(headers)

        try:
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(
                    method, url, headers=req_headers, json=payload
                ) as response:
                    if response.status == 401:
                        body = await response.text()
                        raise KvadoAuthError(self._error_text(body))
                    if response.status >= 500:
                        raise KvadoConnectionError(
                            f"KVADO API error {response.status}"
                        )
                    body = await response.text()
                    if response.status != 200:
                        raise KvadoError(
                            f"KVADO API returned {response.status}: {body[:200]}"
                        )
                    if not body:
                        return None
                    return json.loads(body)
        except KvadoError:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise KvadoConnectionError(str(err)) from err

    @staticmethod
    def _error_text(body: str) -> str:
        try:
            data = json.loads(body)
            message = data.get("message")
            if message:
                return str(message)
        except (ValueError, AttributeError):
            pass
        return body[:200] or "Authentication failed"

    async def async_authenticate(self) -> None:
        """Log in and keep the session id for further calls."""
        try:
            data = await self._request(
                "POST",
                "/2.0/authentication",
                payload={"login": self._email, "password": self._password},
            )
        except KvadoAuthError:
            raise
        session_id = (data or {}).get("sessionID")
        if not session_id:
            raise KvadoAuthError("No session id in authentication response")
        self._session_id = session_id

    async def async_get_accounts(self) -> list[dict[str, Any]]:
        data = await self._request("GET", "/2.0/profile/accounts")
        return list((data or {}).get("accounts", []))

    async def async_get_meters(
        self, account_id: str, organization_id: str
    ) -> list[dict[str, Any]]:
        data = await self._request(
            "GET",
            "/2.0/meters",
            headers={"Account-Id": account_id, "Organization-Id": organization_id},
        )
        return list((data or {}).get("meters", []))

    async def async_get_receipts(
        self, account_id: str, organization_id: str, year: int
    ) -> dict[str, Any]:
        data = await self._request(
            "GET",
            f"/3.0/receipts?year={year}",
            headers={"Account-Id": account_id, "Organization-Id": organization_id},
        )
        return dict(data or {})


    async def async_send_meter_readings(
        self,
        account_id: str,
        organization_id: str,
        meters: list[dict[str, Any]],
        confirm: bool = False,
    ) -> Any:
        """Submit meter readings for the account."""
        return await self._request(
            "POST",
            "/2.0/meters",
            headers={"Account-Id": account_id, "Organization-Id": organization_id},
            payload={"confirm": confirm, "meters": meters},
        )


class KvadoLkClient:
    """Client for the lk.kvado.ru website (used only to download receipt PDFs)."""

    BASE = "https://lk.kvado.ru"
    DEKSTOP_UA = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )

    def __init__(self, email: str, password: str) -> None:
        self._email = email
        self._password = password

    async def _async_login(self, session: aiohttp.ClientSession) -> None:
        async with session.get(f"{self.BASE}/login") as response:
            html = await response.text()
        tag = re.search(r"<input[^>]*YII_CSRF_TOKEN[^>]*>", html)
        if not tag:
            raise KvadoError("Не удалось получить CSRF-токен kvado.ru")
        csrf = re.search(r'value="([^"]+)"', tag.group(0))
        if not csrf:
            raise KvadoError("Не удалось получить CSRF-токен kvado.ru")
        data = {
            "YII_CSRF_TOKEN": csrf.group(1),
            "LoginForm[email]": self._email,
            "LoginForm[password]": self._password,
        }
        headers = {
            "Referer": f"{self.BASE}/login",
            "Origin": self.BASE,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        async with session.post(
            f"{self.BASE}/login", data=data, headers=headers, allow_redirects=True
        ) as response:
            if "/login" in str(response.url):
                raise KvadoAuthError("Неверный логин или пароль kvado.ru")

    async def async_get_page(self, path: str, params: dict[str, str] | None = None) -> str:
        """Fetch an arbitrary lk.kvado.ru page after login."""
        timeout = aiohttp.ClientTimeout(total=60)
        jar = aiohttp.CookieJar(unsafe=True)
        async with aiohttp.ClientSession(
            timeout=timeout,
            cookie_jar=jar,
            headers={"User-Agent": self.DEKSTOP_UA, "Accept-Language": "ru-RU,ru;q=0.9"},
        ) as session:
            await self._async_login(session)
            async with session.get(f"{self.BASE}{path}", params=params or {}) as response:
                return await response.text()

    async def async_get_receipt_pdf(
        self, year: int, organization_id: str, account_id: str, month: int
    ) -> bytes:
        """Download a receipt PDF for the given month."""
        timeout = aiohttp.ClientTimeout(total=90)
        jar = aiohttp.CookieJar(unsafe=True)
        async with aiohttp.ClientSession(
            timeout=timeout,
            cookie_jar=jar,
            headers={"User-Agent": self.DEKSTOP_UA, "Accept-Language": "ru-RU,ru;q=0.9"},
        ) as session:
            await self._async_login(session)
            params = {
                "year": str(year),
                "org_id": str(organization_id),
                "accounts_id": str(account_id),
                "months[]": str(month),
            }
            try:
                async with session.get(
                    f"{self.BASE}/account/getReceiptUrl", params=params
                ) as response:
                    url = (await response.text()).strip().strip('"')
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                raise KvadoConnectionError(str(err)) from err
            if not url or url == "0":
                raise KvadoError("Квитанция не сформирована")
            full_url = url if url.startswith("http") else f"{self.BASE}{url}"
            try:
                async with session.get(full_url) as response:
                    if response.status != 200:
                        raise KvadoError(
                            f"Не удалось скачать квитанцию ({response.status})"
                        )
                    return await response.read()
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                raise KvadoConnectionError(str(err)) from err
