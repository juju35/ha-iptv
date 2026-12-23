"""Encrypted DNS: the resolver the integration uses to reach the providers.

Some internet providers block IPTV servers in their DNS. With an encrypted resolver chosen in the panel's
settings, every request of the integration (account checks, catalogue, stream test, adding or editing an
account) looks the names up there instead; the rest of Home Assistant keeps the network's DNS.

Requests keep the server's name (Host header, TLS certificate): only the lookup changes. There is no silent
fallback to the network's DNS when the resolver fails: the account shows as unreachable. Names that only
exist on the local network (``tv``, ``tv.local``, ``tv.lan``) still use the network's DNS.

The messages are RFC 1035 ones, sent over HTTPS (RFC 8484), or over TLS (RFC 7858) for Quad9, which only
accepts HTTP/2 for DNS over HTTPS, while aiohttp speaks HTTP/1.1.
"""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import logging
import secrets
import socket
import struct
from typing import Any

import aiohttp
import voluptuous as vol
from aiohttp.abc import AbstractResolver, ResolveResult
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_CLOSE
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util.ssl import get_default_context
from yarl import URL

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DNS_SYSTEM = "system"
DNS_CUSTOM = "custom"
# Each resolver by address, so reaching it needs no lookup; the second address is the fallback
DNS_HTTPS = {
    "cloudflare": ("https://1.1.1.1/dns-query", "https://1.0.0.1/dns-query"),
    "google": ("https://8.8.8.8/dns-query", "https://8.8.4.4/dns-query"),
}
DNS_TLS = {"quad9": ("dns.quad9.net", ("9.9.9.9", "149.112.112.112"))}
DNS_CHOICES = (DNS_SYSTEM, "cloudflare", "quad9", "google", DNS_CUSTOM)

DNS_STORE_KEY = f"{DOMAIN}.dns"
DNS_DATA = f"{DOMAIN}_dns"
LOOKUP_TIMEOUT = 5  # seconds, per resolver address
CACHE_TTL = 300  # seconds an address is kept
LOCAL_SUFFIXES = (".local", ".lan", ".home", ".internal", ".home.arpa", ".localhost")
MESSAGE_TYPE = "application/dns-message"
TYPE_A = 1
TYPE_AAAA = 28


# ── DNS messages ──


def build_query(host: str, rtype: int, ident: int = 0) -> bytes:
    """A recursive query for one record type of a host."""
    try:
        labels = host.rstrip(".").encode("idna").split(b".")
    except UnicodeError as err:
        raise ValueError("invalid host name") from err
    name = b"".join(bytes([len(label)]) + label for label in labels)
    return struct.pack("!6H", ident, 0x0100, 1, 0, 0, 0) + name + b"\0" + struct.pack("!2H", rtype, 1)


def _skip_name(message: bytes, offset: int) -> int:
    while (length := message[offset]) != 0:
        if length >= 0xC0:  # a pointer to an earlier name ends this one
            return offset + 2
        offset += length + 1
    return offset + 1


def parse_answer(message: bytes, rtype: int, ident: int = 0) -> list[str]:
    """The addresses of an answer; empty when the name does not exist. ValueError for a failed or odd answer."""
    try:
        got, flags, questions, answers = struct.unpack_from("!4H", message)
        if got != ident or not flags & 0x8000:
            raise ValueError("not the answer to this query")
        if (code := flags & 0x000F) not in (0, 3):
            raise ValueError(f"DNS error {code}")
        offset = 12
        for _ in range(questions):
            offset = _skip_name(message, offset) + 4
        found = []
        for _ in range(answers):
            offset = _skip_name(message, offset)
            kind, _cls, _ttl, size = struct.unpack_from("!2HIH", message, offset)
            offset += 10
            if kind == rtype:
                found.append(str(ipaddress.ip_address(message[offset : offset + size])))
            offset += size
    except (IndexError, struct.error) as err:
        raise ValueError("truncated DNS answer") from err
    return found


def _usable(address: str) -> bool:
    """False for the addresses a filtering resolver answers for a blocked name (0.0.0.0, 127.0.0.1…)."""
    ip = ipaddress.ip_address(address)
    return not (ip.is_unspecified or ip.is_loopback or ip.is_link_local)


def is_local_name(host: str) -> bool:
    """True for a name only the local network knows."""
    name = host.rstrip(".").lower()
    return "." not in name or name.endswith(LOCAL_SUFFIXES)


# ── Resolver ──


class EncryptedResolver(AbstractResolver):
    """aiohttp resolver asking an encrypted DNS server."""

    def __init__(self, session: aiohttp.ClientSession, choice: str, custom_url: str = "") -> None:
        self._session = session
        self._https = (custom_url,) if choice == DNS_CUSTOM else DNS_HTTPS.get(choice, ())
        self._tls_name, self._tls = DNS_TLS.get(choice, ("", ()))
        self._local = aiohttp.ThreadedResolver()

    async def resolve(
        self, host: str, port: int = 0, family: socket.AddressFamily = socket.AF_INET
    ) -> list[ResolveResult]:
        """The host's addresses, IPv4 first; OSError when it has none or the resolver fails."""
        if is_local_name(host):
            return await self._local.resolve(host, port, family)
        wanted = [
            (rtype, fam)
            for rtype, fam in ((TYPE_A, socket.AF_INET), (TYPE_AAAA, socket.AF_INET6))
            if family in (fam, socket.AF_UNSPEC)
        ]
        answers = await asyncio.gather(*(self._lookup(host, rtype) for rtype, _ in wanted), return_exceptions=True)
        found: list[ResolveResult] = []
        failed: BaseException | None = None
        for (_rtype, fam), answer in zip(wanted, answers, strict=True):
            if isinstance(answer, BaseException):
                failed = answer
                continue
            found += [
                ResolveResult(hostname=host, host=address, port=port, family=fam, proto=0, flags=socket.AI_NUMERICHOST)
                for address in answer
                if _usable(address)
            ]
        if found:
            return found
        raise OSError(None, "Encrypted DNS lookup failed" if failed else "Name not found by the encrypted DNS")

    async def close(self) -> None:
        """Nothing to close: the session is Home Assistant's."""

    async def _lookup(self, host: str, rtype: int) -> list[str]:
        """Ask the resolver's addresses in turn, until one answers."""
        error: Exception = OSError("no encrypted resolver")
        for server in (*self._https, *self._tls):
            try:
                async with asyncio.timeout(LOOKUP_TIMEOUT):
                    if self._tls:
                        return await self._ask_tls(server, host, rtype)
                    return await self._ask_https(server, host, rtype)
            except (TimeoutError, OSError, EOFError, ValueError, aiohttp.ClientError) as err:
                # The error type only: a custom URL can carry a personal identifier
                _LOGGER.debug("Encrypted DNS lookup failed: %s", type(err).__name__)
                error = err
        raise error

    async def _ask_https(self, url: str, host: str, rtype: int) -> list[str]:
        async with self._session.post(
            url,
            data=build_query(host, rtype),
            headers={"Accept": MESSAGE_TYPE, "Content-Type": MESSAGE_TYPE},
            allow_redirects=False,
        ) as resp:
            if resp.status != 200:
                raise ValueError(f"HTTP {resp.status}")
            return parse_answer(await resp.read(), rtype)

    async def _ask_tls(self, address: str, host: str, rtype: int) -> list[str]:
        ident = secrets.randbelow(0x10000)
        query = build_query(host, rtype, ident)
        reader, writer = await asyncio.open_connection(
            address, 853, ssl=get_default_context(), server_hostname=self._tls_name
        )
        try:
            writer.write(struct.pack("!H", len(query)) + query)
            await writer.drain()
            (size,) = struct.unpack("!H", await reader.readexactly(2))
            return parse_answer(await reader.readexactly(size), rtype, ident)
        finally:
            writer.close()
            with contextlib.suppress(OSError):
                await writer.wait_closed()


def _loopback_host(host: str | None) -> bool:
    name = (host or "").rstrip(".").lower()
    if name == "localhost" or name.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        return False
    return ip.is_loopback or ip.is_unspecified


async def _block_loopback_redirect(
    request: aiohttp.ClientRequest, handler: aiohttp.ClientHandlerType
) -> aiohttp.ClientResponse:
    """Refuse a provider's redirect to this machine, as Home Assistant's own session does.

    A name that resolves to it is already refused by the resolver.
    """
    resp = await handler(request)
    if 300 <= resp.status < 400 and not _loopback_host(request.url.host):
        try:
            target = URL(resp.headers.get("Location", "")).host
        except ValueError:
            target = None
        if _loopback_host(target):
            resp.close()
            raise aiohttp.ClientError("redirect to a loopback address")
    return resp


# ── Setting and session ──


def valid_dns_url(url: str) -> bool:
    """True for an https:// address with a host."""
    try:
        parsed = URL(url)
    except ValueError:
        return False
    return parsed.scheme == "https" and bool(parsed.host)


class DnsManager:
    """The chosen resolver, shared by every account, and the HTTP session that uses it."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, DNS_STORE_KEY, private=True)
        self._session: aiohttp.ClientSession | None = None
        self._closing = False
        self.choice = DNS_SYSTEM
        self.custom_url = ""

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        choice, url = stored.get("dns"), stored.get("custom_url") or ""
        self.custom_url = url if valid_dns_url(url) else ""
        if choice in DNS_CHOICES and (choice != DNS_CUSTOM or self.custom_url):
            self.choice = choice

    async def _async_close(self, _: Event) -> None:
        if self._session is not None:
            await self._session.close()

    @property
    def settings(self) -> dict[str, str]:
        return {"dns": self.choice, "custom_url": self.custom_url}

    @callback
    def session(self) -> aiohttp.ClientSession:
        """Home Assistant's session with the network's DNS, else one with the encrypted resolver."""
        shared = async_get_clientsession(self._hass)
        if self.choice == DNS_SYSTEM:
            return shared
        if self._session is None:
            if not self._closing:
                self._closing = True
                self._hass.bus.async_listen_once(EVENT_HOMEASSISTANT_CLOSE, self._async_close)
            self._session = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(
                    resolver=EncryptedResolver(shared, self.choice, self.custom_url),
                    ssl=get_default_context(),
                    ttl_dns_cache=CACHE_TTL,
                ),
                middlewares=(_block_loopback_redirect,),
            )
        return self._session

    async def async_update(self, choice: str, custom_url: str | None) -> None:
        """Save the choice, then check every account again through it."""
        before = self.settings
        self.choice = choice
        if custom_url is not None:
            self.custom_url = custom_url
        if self.settings == before:
            return
        await self._store.async_save(self.settings)
        old, self._session = self._session, None
        self._hass.async_create_task(self._async_apply(old), f"{DOMAIN} DNS change")

    async def _async_apply(self, old: aiohttp.ClientSession | None) -> None:
        """Reload the accounts on the new session, then close the one they used."""
        entries: list[ConfigEntry] = [e for e in self._hass.config_entries.async_entries(DOMAIN) if not e.disabled_by]
        results = await asyncio.gather(
            *(self._hass.config_entries.async_reload(e.entry_id) for e in entries), return_exceptions=True
        )
        for result in results:
            if isinstance(result, Exception):
                _LOGGER.warning("Could not reload an IPTV account after the DNS change: %s", type(result).__name__)
        if old is not None:
            await old.close()


@callback
def iptv_session(hass: HomeAssistant) -> aiohttp.ClientSession:
    """The HTTP session for the providers, with the chosen DNS."""
    manager: DnsManager = hass.data[DNS_DATA]
    return manager.session()


async def async_dns_manager(hass: HomeAssistant) -> DnsManager:
    """The setting, loaded once: the add flow of the first account runs before the integration is set up."""
    if DNS_DATA not in hass.data:
        manager = DnsManager(hass)
        await manager.async_load()
        hass.data.setdefault(DNS_DATA, manager)
    return hass.data[DNS_DATA]


async def async_setup_dns(hass: HomeAssistant) -> None:
    """Load the setting (before any account) and register its commands."""
    await async_dns_manager(hass)
    websocket_api.async_register_command(hass, _ws_dns_settings)
    websocket_api.async_register_command(hass, _ws_update_dns_settings)


# Administrators only, unlike iptv/panel_settings: a custom URL can carry a personal identifier
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/dns_settings"})
@websocket_api.require_admin
@callback
def _ws_dns_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_result(msg["id"], hass.data[DNS_DATA].settings)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/update_dns_settings",
        vol.Required("dns"): vol.In(DNS_CHOICES),
        vol.Optional("custom_url"): str,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_update_dns_settings(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    manager: DnsManager = hass.data[DNS_DATA]
    url = msg["custom_url"].strip() if "custom_url" in msg else None
    if msg["dns"] == DNS_CUSTOM and not valid_dns_url(manager.custom_url if url is None else url):
        connection.send_result(msg["id"], {"ok": False, "error": "dns_url"})
        return
    await manager.async_update(msg["dns"], url if msg["dns"] == DNS_CUSTOM else None)
    connection.send_result(msg["id"], {"ok": True, "settings": manager.settings})
