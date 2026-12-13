from __future__ import annotations

import asyncio
import ipaddress
import socket
from urllib.parse import urlparse

import httpx

from jobscout.utils.rate_limiter import DomainRateLimiter


def validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only absolute HTTP(S) URLs are permitted")
    host = parsed.hostname.lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("Local hosts are not permitted")
    try:
        addresses = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Private or reserved network destinations are not permitted")


class HttpClient:
    def __init__(self, timeout: float, user_agent: str, max_bytes: int = 5_000_000) -> None:
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.headers = {"User-Agent": user_agent, "Accept": "application/json, text/html;q=0.9"}
        self.rate_limiter = DomainRateLimiter()

    async def get_json(
        self,
        url: str,
        params: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> object:
        response = await self._request("GET", url, params=params, headers=headers)
        return response.json()

    async def post_json(
        self,
        url: str,
        payload: dict[str, object],
        headers: dict[str, str] | None = None,
    ) -> object:
        response = await self._request("POST", url, json=payload, headers=headers)
        return response.json()

    async def get_text(self, url: str) -> str:
        response = await self._request("GET", url)
        return response.text

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, object] | None = None,
        json: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        validate_public_url(url)
        domain = urlparse(url).netloc.lower()
        for attempt in range(3):
            await self.rate_limiter.wait(domain)
            try:
                request_headers = {**self.headers, **(headers or {})}
                async with httpx.AsyncClient(
                    timeout=self.timeout, headers=request_headers, follow_redirects=True
                ) as client:
                    response = await client.request(method, url, params=params, json=json)
                validate_public_url(str(response.url))
                if len(response.content) > self.max_bytes:
                    raise ValueError("Response exceeded configured size limit")
                if response.status_code in {429, 500, 502, 503, 504} and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    delay = (
                        float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                    )
                    await asyncio.sleep(min(delay, 30))
                    continue
                response.raise_for_status()
                return response
            except (httpx.TimeoutException, httpx.NetworkError):
                if attempt == 2:
                    raise
                await asyncio.sleep(2**attempt)
        raise RuntimeError("HTTP request failed after retries")
