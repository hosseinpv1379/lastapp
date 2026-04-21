"""
کلاینت async برای پنل 3x-ui.

مستندات مرجع:
https://www.postman.com/hsanaei/3x-ui/documentation/q1l5l0u/3x-ui

نکات مهم پیاده‌سازی:
- احراز هویت با POST به /login → session cookie
- مسیرهای اصلی: /panel/api/inbounds/... (مطابق ورژن‌های جدید 3x-ui)
- Body ها معمولاً JSON هستند ولی add/update client نیاز به field
  settings دارد که خودش رشتهٔ JSON است.
- session cookie در Redis با TTL کوتاه کش می‌شود.
"""

from __future__ import annotations

import asyncio
import json
import uuid as uuid_lib
from http.cookies import SimpleCookie
from typing import Any

import aiohttp
from loguru import logger
from tenacity import AsyncRetrying, RetryError, retry_if_exception_type, stop_after_attempt, wait_exponential

from bot.core.exceptions import PanelAPIError, PanelAuthError, PanelTimeoutError
from bot.core.redis_client import redis_client
from bot.domain.schemas.account import ClientConfig, TrafficInfo
from bot.domain.schemas.panel import InboundDetail, InboundInfo, ServerStats


SESSION_TTL_SECONDS = 55 * 60  # کمی کمتر از پیش‌فرض سشن پنل


class XUIClient:
    """کلاینت async پنل 3x-ui با retry خودکار و کش session."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        path: str = "/",
        use_https: bool = True,
        server_id: int | None = None,
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        scheme = "https" if use_https else "http"
        self._base_url = f"{scheme}://{host}:{port}{self._normalize_path(path)}"
        self._username = username
        self._password = password
        self._server_id = server_id or hash((host, port, username))
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._max_retries = max_retries
        self._session: aiohttp.ClientSession | None = None
        self._cookie_header: str | None = None
        self._lock = asyncio.Lock()

    # ───────── lifecycle ─────────
    async def __aenter__(self) -> XUIClient:
        await self._ensure_session()
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self._timeout, trust_env=True)
        return self._session

    # ───────── auth ─────────
    @property
    def _cookie_key(self) -> str:
        return f"xui:session:{self._server_id}"

    async def login(self, force: bool = False) -> str:
        """ورود به پنل و ذخیرهٔ cookie در Redis."""
        if not force:
            cached = await redis_client.client.get(self._cookie_key)
            if cached:
                self._cookie_header = cached
                return cached

        async with self._lock:
            if not force:
                cached = await redis_client.client.get(self._cookie_key)
                if cached:
                    self._cookie_header = cached
                    return cached

            session = await self._ensure_session()
            url = f"{self._base_url}login"
            try:
                async with session.post(
                    url,
                    data={"username": self._username, "password": self._password},
                ) as resp:
                    if resp.status >= 500:
                        raise PanelAPIError(f"پنل خطای {resp.status} برگرداند")
                    try:
                        payload = await resp.json(content_type=None)
                    except Exception:
                        payload = {}
                    if not payload.get("success", False):
                        msg = payload.get("msg", "احراز هویت ناموفق")
                        raise PanelAuthError(f"Login failed: {msg}")

                    # cookie ممکن است در Set-Cookie مستقیم یا در cookie jar باشد
                    raw = resp.headers.get("Set-Cookie", "")
                    cookies = SimpleCookie()
                    cookies.load(raw)
                    parts: list[str] = []
                    for key, morsel in cookies.items():
                        parts.append(f"{key}={morsel.value}")
                    if not parts and session.cookie_jar:
                        for c in session.cookie_jar:
                            parts.append(f"{c.key}={c.value}")
                    cookie_header = "; ".join(parts)
                    if not cookie_header:
                        raise PanelAuthError("کوکی جلسه در پاسخ پنل یافت نشد")

                    self._cookie_header = cookie_header
                    await redis_client.client.set(self._cookie_key, cookie_header, ex=SESSION_TTL_SECONDS)
                    logger.info(f"🔐 لاگین موفق به پنل {self._base_url}")
                    return cookie_header
            except aiohttp.ClientConnectorError as e:
                raise PanelAPIError(f"عدم اتصال به پنل: {e}") from e
            except asyncio.TimeoutError as e:
                raise PanelTimeoutError() from e

    # ───────── low-level request ─────────
    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        json_body: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """درخواست با retry نمایی و auto re-login در 401/403."""
        url = f"{self._base_url}{endpoint.lstrip('/')}"
        if self._cookie_header is None:
            await self.login()

        async def _do_once() -> dict[str, Any]:
            session = await self._ensure_session()
            headers = {"Cookie": self._cookie_header or "", "Accept": "application/json"}
            try:
                async with session.request(
                    method,
                    url,
                    json=json_body,
                    data=data,
                    params=params,
                    headers=headers,
                ) as resp:
                    if resp.status in (401, 403):
                        raise PanelAuthError("جلسهٔ پنل منقضی شد")
                    if 500 <= resp.status < 600:
                        body = await resp.text()
                        raise PanelAPIError(f"Panel 5xx: {resp.status} — {body[:120]}")
                    try:
                        return await resp.json(content_type=None)
                    except Exception as e:
                        text = await resp.text()
                        raise PanelAPIError(f"پاسخ نامعتبر از پنل: {text[:200]}") from e
            except asyncio.TimeoutError as e:
                raise PanelTimeoutError() from e
            except aiohttp.ClientConnectorError as e:
                raise PanelAPIError(f"اتصال به پنل قطع است: {e}") from e

        try:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(self._max_retries),
                wait=wait_exponential(multiplier=1, min=1, max=10),
                retry=retry_if_exception_type((PanelAPIError, PanelTimeoutError, PanelAuthError)),
                reraise=True,
            ):
                with attempt:
                    try:
                        return await _do_once()
                    except PanelAuthError:
                        # re-login یکبار
                        await self.login(force=True)
                        return await _do_once()
        except RetryError as e:
            raise PanelAPIError("پنل پس از چند بار تلاش پاسخ نداد") from e
        return {}

    # ───────── public API ─────────
    async def get_inbounds(self) -> list[InboundInfo]:
        data = await self._request("POST", "panel/api/inbounds/list")
        items = data.get("obj", []) or []
        return [InboundInfo.model_validate(x) for x in items]

    async def get_inbound(self, inbound_id: int) -> InboundDetail:
        data = await self._request("GET", f"panel/api/inbounds/get/{inbound_id}")
        if not data.get("success"):
            raise PanelAPIError(data.get("msg", "دریافت inbound ناموفق بود"))
        return InboundDetail.model_validate(data["obj"])

    async def add_client(self, inbound_id: int, client: ClientConfig) -> bool:
        """افزودن کلاینت جدید. 3x-ui انتظار دارد settings رشتهٔ JSON باشد."""
        settings_obj = {"clients": [client.to_panel_dict()]}
        body = {"id": inbound_id, "settings": json.dumps(settings_obj)}
        resp = await self._request("POST", "panel/api/inbounds/addClient", json_body=body)
        return bool(resp.get("success"))

    async def update_client(
        self, inbound_id: int, client_uuid: str, client: ClientConfig
    ) -> bool:
        settings_obj = {"clients": [client.to_panel_dict()]}
        body = {"id": inbound_id, "settings": json.dumps(settings_obj)}
        resp = await self._request(
            "POST", f"panel/api/inbounds/updateClient/{client_uuid}", json_body=body
        )
        return bool(resp.get("success"))

    async def delete_client(self, inbound_id: int, client_uuid: str) -> bool:
        resp = await self._request(
            "POST", f"panel/api/inbounds/{inbound_id}/delClient/{client_uuid}"
        )
        return bool(resp.get("success"))

    async def reset_client_traffic(self, inbound_id: int, email: str) -> bool:
        resp = await self._request(
            "POST", f"panel/api/inbounds/{inbound_id}/resetClientTraffic/{email}"
        )
        return bool(resp.get("success"))

    async def get_client_traffic(self, email: str) -> TrafficInfo | None:
        resp = await self._request("GET", f"panel/api/inbounds/getClientTraffics/{email}")
        obj = resp.get("obj")
        if not obj:
            return None
        if isinstance(obj, list):
            obj = obj[0] if obj else None
        return TrafficInfo.model_validate(obj) if obj else None

    async def get_client_traffics_by_id(self, client_uuid: str) -> list[TrafficInfo]:
        resp = await self._request("GET", f"panel/api/inbounds/getClientTrafficsById/{client_uuid}")
        items = resp.get("obj", []) or []
        if isinstance(items, dict):
            items = [items]
        return [TrafficInfo.model_validate(x) for x in items]

    async def set_client_expiry(
        self, inbound_id: int, client_uuid: str, expiry_ms: int
    ) -> bool:
        """تغییر تاریخ انقضای کلاینت از طریق updateClient."""
        detail = await self.get_inbound(inbound_id)
        clients = json.loads(detail.settings or "{}").get("clients", [])
        target = next((c for c in clients if c.get("id") == client_uuid), None)
        if not target:
            return False
        target["expiryTime"] = expiry_ms
        body = {"id": inbound_id, "settings": json.dumps({"clients": [target]})}
        resp = await self._request(
            "POST", f"panel/api/inbounds/updateClient/{client_uuid}", json_body=body
        )
        return bool(resp.get("success"))

    async def bulk_add_clients(
        self, inbound_id: int, clients: list[ClientConfig]
    ) -> list[tuple[ClientConfig, bool, str | None]]:
        """افزودن گروهی با کنترل همزمانی محدود."""
        sem = asyncio.Semaphore(5)

        async def _one(c: ClientConfig) -> tuple[ClientConfig, bool, str | None]:
            async with sem:
                try:
                    ok = await self.add_client(inbound_id, c)
                    return c, ok, None
                except Exception as e:  # noqa: BLE001
                    return c, False, str(e)

        return await asyncio.gather(*[_one(c) for c in clients])

    async def get_server_status(self) -> ServerStats:
        resp = await self._request("POST", "server/status")
        obj = resp.get("obj", {}) or {}
        return ServerStats.model_validate(obj)

    async def ping(self) -> bool:
        """تست سریع اتصال/لاگین."""
        try:
            await self.login(force=True)
            return True
        except Exception as e:  # noqa: BLE001
            logger.warning(f"ping failed: {e}")
            return False

    # ───────── helpers ─────────
    @staticmethod
    def _normalize_path(path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        if not path.endswith("/"):
            path = path + "/"
        return path

    @staticmethod
    def new_client_uuid() -> str:
        return str(uuid_lib.uuid4())
