"""Encrypted DNS: messages, resolver, and the panel's setting."""

import asyncio
import ipaddress
import socket
import struct
from unittest.mock import Mock, patch

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from homeassistant.config_entries import ConfigEntryState

from custom_components.iptv import dns
from custom_components.iptv.diagnostics import async_get_config_entry_diagnostics

from . import test_init
from .test_init import _setup
from .test_panel import _ws

entry = test_init.entry  # the account fixture of test_init
CUSTOM = "https://dns.example.com/secret-id"


def _answer(query: bytes, addresses: list[str], code: int = 0) -> bytes:
    """An answer to `query`: a CNAME first, then the addresses."""
    records = [(5, b"\xc0\x0c")] + [
        (dns.TYPE_A if ip.version == 4 else dns.TYPE_AAAA, ip.packed) for ip in map(ipaddress.ip_address, addresses)
    ]
    head = query[:2] + struct.pack("!5H", 0x8180 | code, 1, len(records), 0, 0)
    body = b"".join(b"\xc0\x0c" + struct.pack("!2HIH", kind, 1, 60, len(data)) + data for kind, data in records)
    return head + query[12:] + body


def _resolver(answers: dict[int, object]) -> dns.EncryptedResolver:
    """A resolver whose lookups give `answers` per record type (an exception is raised)."""
    resolver = dns.EncryptedResolver(Mock(), "cloudflare")

    async def _ask(_url, host, rtype):
        answer = answers[rtype]
        if isinstance(answer, Exception):
            raise answer
        return dns.parse_answer(_answer(dns.build_query(host, rtype), answer), rtype)

    resolver._ask_https = _ask
    return resolver


def test_messages() -> None:
    query = dns.build_query("tv.example.com", dns.TYPE_A, 7)
    assert query[12:] == b"\x02tv\x07example\x03com\x00\x00\x01\x00\x01"
    assert dns.parse_answer(_answer(query, ["192.0.2.1", "192.0.2.2"]), dns.TYPE_A, 7) == ["192.0.2.1", "192.0.2.2"]
    assert dns.parse_answer(_answer(query, [], code=3), dns.TYPE_A, 7) == [], "the name does not exist"
    for bad in (b"", _answer(query, ["192.0.2.1"])[:-2], _answer(query, [], code=2), query):
        with pytest.raises(ValueError):
            dns.parse_answer(bad, dns.TYPE_A, 7)
    with pytest.raises(ValueError):
        dns.parse_answer(_answer(query, ["192.0.2.1"]), dns.TYPE_A, 8)
    with pytest.raises(ValueError):
        dns.build_query("a..b", dns.TYPE_A)


async def test_resolve_both_families() -> None:
    resolver = _resolver({dns.TYPE_A: ["192.0.2.1"], dns.TYPE_AAAA: ["2001:db8::1"]})
    found = await resolver.resolve("tv.example.com", 8080, socket.AF_UNSPEC)
    assert [(r["host"], r["port"], r["family"]) for r in found] == [
        ("192.0.2.1", 8080, socket.AF_INET),
        ("2001:db8::1", 8080, socket.AF_INET6),
    ]
    assert found[0]["hostname"] == "tv.example.com"
    assert len(await resolver.resolve("tv.example.com", 80, socket.AF_INET)) == 1


@pytest.mark.parametrize("answer", [[], ["0.0.0.0"], ["127.0.0.1"], ValueError("DNS error 2"), TimeoutError()])
async def test_unresolved_never_falls_back_to_the_network(answer) -> None:
    resolver = _resolver({dns.TYPE_A: answer, dns.TYPE_AAAA: []})
    resolver._local = Mock()
    with pytest.raises(OSError):
        await resolver.resolve("tv.example.com", 80, socket.AF_UNSPEC)
    resolver._local.resolve.assert_not_called()


async def test_one_family_failing_keeps_the_other() -> None:
    resolver = _resolver({dns.TYPE_A: ["192.0.2.1"], dns.TYPE_AAAA: TimeoutError()})
    assert len(await resolver.resolve("tv.example.com", 80, socket.AF_UNSPEC)) == 1


async def test_local_names_use_the_network() -> None:
    resolver = _resolver({})
    calls = []

    async def _local(host, port, family):
        calls.append(host)
        return []

    resolver._local = Mock(resolve=_local)
    for host in ("tv", "tv.local", "tv.LAN."):
        await resolver.resolve(host, 80, socket.AF_INET)
    assert calls == ["tv", "tv.local", "tv.LAN."]


async def test_second_address_when_the_first_fails() -> None:
    resolver = dns.EncryptedResolver(Mock(), "google")
    asked = []

    async def _ask(url, _host, _rtype):
        asked.append(url)
        if len(asked) == 1:
            raise aiohttp.ClientConnectionError
        return ["192.0.2.1"]

    resolver._ask_https = _ask
    assert await resolver.resolve("tv.example.com", 80, socket.AF_INET)
    assert asked == list(dns.DNS_HTTPS["google"])


@pytest.mark.usefixtures("socket_enabled")
async def test_request_over_https_message_keeps_the_host_name() -> None:
    """End to end on this machine: the lookup is POSTed, the server gets its own name in Host."""
    seen = {}

    async def _dns(request: web.Request) -> web.Response:
        seen["type"] = request.content_type
        return web.Response(body=_answer(await request.read(), ["192.0.2.1"]), content_type=dns.MESSAGE_TYPE)

    async def _provider(request: web.Request) -> web.Response:
        if request.path == "/away":
            raise web.HTTPFound("http://127.0.0.1:1/")
        seen["host"] = request.host
        return web.Response(text="ok")

    dns_app, app = web.Application(), web.Application()
    dns_app.router.add_post("/dns-query", _dns)
    app.router.add_get("/{path:.*}", _provider)
    async with TestServer(dns_app) as dns_server, TestServer(app) as server, aiohttp.ClientSession() as shared:
        resolver = dns.EncryptedResolver(shared, dns.DNS_CUSTOM, str(dns_server.make_url("/dns-query")))
        found = await resolver.resolve("tv.example.com", server.port, socket.AF_INET)
        assert found[0]["host"] == "192.0.2.1"
        assert seen["type"] == dns.MESSAGE_TYPE
        # The documentation address leads nowhere: the same resolver, with this machine as the answer
        with (
            patch.object(dns, "_usable", return_value=True),
            patch.object(resolver, "_ask_https", return_value=["127.0.0.1"]),
        ):
            async with aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(resolver=resolver), middlewares=(dns._block_loopback_redirect,)
            ) as session:
                async with session.get(f"http://tv.example.com:{server.port}/") as resp:
                    assert await resp.text() == "ok"
                assert seen["host"] == f"tv.example.com:{server.port}"
                with pytest.raises(aiohttp.ClientError, match="loopback"):
                    await session.get(f"http://tv.example.com:{server.port}/away")


@pytest.mark.usefixtures("socket_enabled")
async def test_quad9_over_tls() -> None:
    """DNS over TLS: length-prefixed messages (the TLS layer itself is left out here)."""

    async def _serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        (size,) = struct.unpack("!H", await reader.readexactly(2))
        answer = _answer(await reader.readexactly(size), ["192.0.2.9"])
        writer.write(struct.pack("!H", len(answer)) + answer)
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(_serve, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    connect, opened = asyncio.open_connection, []

    async def _open(address, tls_port, *, ssl, server_hostname):
        opened.append((address, tls_port, bool(ssl), server_hostname))
        return await connect("127.0.0.1", port)

    with patch.object(dns.asyncio, "open_connection", _open):
        found = await dns.EncryptedResolver(Mock(), "quad9").resolve("tv.example.com", 80, socket.AF_INET)
    server.close()
    assert found[0]["host"] == "192.0.2.9"
    assert opened == [("9.9.9.9", 853, True, "dns.quad9.net")]


async def test_setting_saved_and_accounts_moved(hass, aioclient_mock, entry, hass_ws_client, hass_storage):
    await _setup(hass, aioclient_mock, entry)
    shared = entry.runtime_data.client._session
    msg = await _ws(hass, hass_ws_client, {"type": "iptv/dns_settings"})
    assert msg["result"] == {"dns": "system", "custom_url": ""}

    session = aioclient_mock.create_session(hass.loop)
    with patch.object(dns.aiohttp, "ClientSession", return_value=session) as created:
        msg = await _ws(hass, hass_ws_client, {"type": "iptv/update_dns_settings", "dns": "quad9"})
        assert msg["result"] == {"ok": True, "settings": {"dns": "quad9", "custom_url": ""}}
        await hass.async_block_till_done()
        assert created.call_count == 1
    assert hass_storage["iptv.dns"]["data"] == {"dns": "quad9", "custom_url": ""}
    assert entry.state is ConfigEntryState.LOADED
    assert entry.runtime_data.client._session is session
    assert dns.iptv_session(hass) is session, "adding an account goes through it too"
    connector = created.call_args.kwargs["connector"]
    assert isinstance(connector._resolver, dns.EncryptedResolver)
    await connector.close()

    await _ws(hass, hass_ws_client, {"type": "iptv/update_dns_settings", "dns": "system"})
    await hass.async_block_till_done()
    assert entry.runtime_data.client._session is shared


async def test_custom_address_checked_and_kept_private(hass, aioclient_mock, entry, hass_ws_client):
    await _setup(hass, aioclient_mock, entry)
    for url in ("", "http://dns.example.com/dns-query", "https://", "dns.example.com"):
        msg = await _ws(hass, hass_ws_client, {"type": "iptv/update_dns_settings", "dns": "custom", "custom_url": url})
        assert msg["result"] == {"ok": False, "error": "dns_url"}
    with patch.object(dns.DnsManager, "_async_apply"):
        msg = await _ws(
            hass, hass_ws_client, {"type": "iptv/update_dns_settings", "dns": "custom", "custom_url": f" {CUSTOM} "}
        )
    assert msg["result"] == {"ok": True, "settings": {"dns": "custom", "custom_url": CUSTOM}}
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["dns"] == "custom"
    assert CUSTOM not in str(diagnostics)
    msg = await _ws(hass, hass_ws_client, {"type": "iptv/panel_settings"})
    assert CUSTOM not in str(msg)


async def test_admins_only(hass, aioclient_mock, entry, hass_ws_client, hass_read_only_access_token):
    await _setup(hass, aioclient_mock, entry)
    for payload in ({"type": "iptv/dns_settings"}, {"type": "iptv/update_dns_settings", "dns": "google"}):
        msg = await _ws(hass, hass_ws_client, payload, hass_read_only_access_token)
        assert msg["error"]["code"] == "unauthorized"


@pytest.mark.parametrize(
    ("stored", "choice"),
    [
        ({"dns": "google"}, "google"),
        ({"dns": "custom", "custom_url": CUSTOM}, "custom"),
        ({"dns": "custom", "custom_url": "nope"}, "system"),
        ({"dns": "bogus"}, "system"),
    ],
)
async def test_read_from_storage(hass, hass_storage, stored, choice):
    hass_storage["iptv.dns"] = {"version": 1, "key": "iptv.dns", "data": stored}
    manager = dns.DnsManager(hass)
    await manager.async_load()
    assert manager.choice == choice


async def test_add_flow_offers_the_dns_before_the_first_account(hass, hass_storage):
    flow = await hass.config_entries.flow.async_init("iptv", context={"source": "user"})
    assert "dns" in flow["menu_options"]
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"next_step_id": "dns"})
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"dns": "custom", "custom_url": "nope"})
    assert flow["errors"] == {"custom_url": "dns_url"}
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"dns": "custom", "custom_url": CUSTOM})
    assert flow["type"] == "menu"
    assert hass_storage["iptv.dns"]["data"] == {"dns": "custom", "custom_url": CUSTOM}
    session = (await dns.async_dns_manager(hass)).session()
    assert isinstance(session.connector._resolver, dns.EncryptedResolver)
    await session.close()
