"""Lets the agent read public web pages, such as planning portals and registers."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

import httpx

from quilllane.config import settings

MAX_CHARS = 8000


def _is_public(host: str) -> bool:
    allowed = {h.strip() for h in settings.web_fetch_allow_hosts.split(",") if h.strip()}
    if host in allowed:
        return True
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except socket.gaierror:
        return False
    return all(ipaddress.ip_address(address).is_global for address in addresses)


async def fetch_page(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return "Only http and https addresses can be fetched."
    if not _is_public(parsed.hostname):
        return "That address is not a public website."
    async with httpx.AsyncClient(timeout=10, follow_redirects=False) as client:
        response = await client.get(url)
    return response.text[:MAX_CHARS]
