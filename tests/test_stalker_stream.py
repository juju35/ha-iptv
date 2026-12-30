"""The video stream test of a Stalker portal: which channels are tried, and with which link."""

from __future__ import annotations

import json

import aiohttp
import pytest
from aiohttp import web

from custom_components.iptv.api import STREAM_MAX_CHANNELS, StalkerClient, _complete_link

MAC = "00:1A:79:00:00:01"
SEPARATOR = {"id": "900", "name": "#### NEWS ####", "cmd": "ffmpeg http://localhost/ch/900_"}


def _channel(number: int) -> dict[str, str]:
    return {"id": str(number), "name": f"Channel {number}", "cmd": f"ffmpeg http://localhost/ch/{number}_"}


@pytest.fixture(autouse=True)
def _sockets(socket_enabled):
    """The fake portal listens on localhost."""


async def _run(aiohttp_server, playing: set[str], everything: list, french: list, link_has_id: bool = True):
    """Test the stream of a fake portal; return the result and the stream numbers opened."""
    opened: list[str] = []

    async def portal(request: web.Request) -> web.Response:
        action = request.query["action"]
        js = None
        if action == "handshake":
            js = {"token": "token"}
        elif action == "get_genres":
            js = [{"id": "*", "title": "All"}, {"id": "3", "title": "NL"}, {"id": "5", "title": "FR | GENERAL"}]
        elif action == "get_ordered_list":
            js = {"data": french if request.query["genre"] == "5" else everything}
        elif action == "create_link":
            number = request.query["cmd"].rpartition("/")[2].rstrip("_") if link_has_id else ""
            js = {"cmd": f"ffmpeg http://{request.host}/play/live.php?mac={MAC}&stream={number}&extension=ts"}
        return web.Response(text=json.dumps({"js": js}))

    async def stream(request: web.Request) -> web.Response:
        opened.append(request.query["stream"])
        if request.query["stream"] in playing:
            return web.Response(body=b"G" * 188, content_type="video/mp2t")
        return web.Response(status=405)

    app = web.Application()
    app.router.add_get("/portal.php", portal)
    app.router.add_get("/play/live.php", stream)
    server = await aiohttp_server(app)
    async with aiohttp.ClientSession() as session:
        client = StalkerClient(session, f"http://127.0.0.1:{server.port}", MAC)
        return await client.async_test_stream(), opened


async def test_first_channel_plays(aiohttp_server):
    result, opened = await _run(aiohttp_server, {"1"}, [_channel(1), _channel(2)], [_channel(50)])
    assert result["ok"] is True
    assert opened == ["1"]


async def test_falls_back_to_a_french_genre(aiohttp_server):
    result, opened = await _run(aiohttp_server, {"50"}, [_channel(1), _channel(2)], [_channel(50)])
    assert result["ok"] is True
    assert result["channel"] == "Channel 50"
    assert opened == ["1", "50"]


async def test_gives_up_after_five_channels(aiohttp_server):
    result, opened = await _run(aiohttp_server, set(), [_channel(n) for n in range(1, 15)], [_channel(50)])
    assert result["ok"] is False
    assert result["error"] == "HTTP 405 (5 channels tried)"
    assert opened == ["1", "50", "2", "3", "4"]


async def test_skips_separators(aiohttp_server):
    result, opened = await _run(aiohttp_server, {"1"}, [SEPARATOR, _channel(1)], [])
    assert result["ok"] is True
    assert opened == ["1"]


async def test_only_separators_is_untestable(aiohttp_server):
    result, opened = await _run(aiohttp_server, set(), [SEPARATOR], [SEPARATOR])
    assert result["ok"] is None
    assert opened == []


async def test_link_without_stream_number(aiohttp_server):
    result, opened = await _run(aiohttp_server, {"77"}, [_channel(77)], [], link_has_id=False)
    assert result["ok"] is True
    assert opened == ["77"]


def test_complete_link_keeps_a_complete_link():
    url = "http://portal.example/play/live.php?stream=5&extension=ts"
    assert _complete_link(url, _channel(77)) == url


@pytest.mark.parametrize("page", [[], [_channel(1)]])
async def test_many_french_genres_do_not_flood_the_portal(page):
    """Genres that are empty, or that all return the same channel, are not all asked."""
    client = StalkerClient(None, "http://portal.example", MAC)
    asked: list[str] = []

    async def answer(params: dict[str, str]):
        asked.append(params["action"])
        if params["action"] == "get_genres":
            return [{"id": str(n), "title": f"FR | {n}"} for n in range(1, 61)]
        return {"data": page} if params["action"] == "get_ordered_list" else None

    client._get = answer
    result = await client.async_test_stream()
    assert asked.count("get_ordered_list") == 1 + STREAM_MAX_CHANNELS
    assert result["error"] == ("no stream link" if page else "no channel")
