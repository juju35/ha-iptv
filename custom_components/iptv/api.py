"""Clients for the supported IPTV providers.

Two protocols, one normalised result so the sensors and the card do not care
which provider an account uses:

- Xtream Codes ``player_api.php`` (username / password), see :class:`XtreamClient`
- Stalker / Ministra portal (MAC address), see :class:`StalkerClient`

``async_get_data`` returns the same dict for both::

    {auth, status, exp_date, created_at, is_trial,
     active_cons, max_connections, channels, movies, series}

``exp_date`` and ``created_at`` are epoch seconds (or ``None``); the counts are
``None`` when the provider does not expose them.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
import time
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote, urlparse

import aiohttp

_LOGGER = logging.getLogger(__name__)

TIMEOUT = aiohttp.ClientTimeout(total=60)
# Some providers (CDN proxies) refuse some User-Agents (HTTP 403 / 461 / 512, or an
# HTML page instead of JSON). Xtream requests try these in order until one is
# accepted, then keep using it for the life of the client.
USER_AGENTS = (
    # First: the one used before 3.37.2, so a provider that worked then still gets it
    "Mozilla/5.0",
    "VLC/3.0.21 LibVLC/3.0.21",
    "Lavf/60.16.100",
    "IPTVSmarters/1.0.3",
    "okhttp/4.12.0",
    "Dalvik/2.1.0 (Linux; U; Android 13; SM-S918B Build/TP1A.220624.014)",
)
# Server-side failures that are a real outage, not a User-Agent filter: no retry
_OUTAGE_STATUSES = frozenset({404, 500, 502, 503, 504})


class IptvError(Exception):
    """Server unreachable or invalid answer."""


class IptvAuthError(IptvError):
    """Credentials refused."""


class IptvRedirectError(IptvError):
    """The server sent the request to another site (a blocking page, a wrong URL)."""

    def __init__(self, host: str) -> None:
        super().__init__(f"redirected to {host}")
        self.host = host


def _offsite(resp: Any, base: str) -> str | None:
    """Host of the site the answer came from, when a redirect left the server's host."""
    final = (getattr(getattr(resp, "url", None), "host", None) or "").lower()
    if not getattr(resp, "history", None) or not final:
        return None
    return final if final != (urlparse(base).hostname or "").lower() else None


def _safe_err(err: BaseException) -> str:
    """Describe an error without leaking the credentials.

    Xtream Codes sends the username and password in the query string, and the
    stream URLs carry them in the path: the text of an aiohttp error contains
    the request URL, so it is never used. An IptvError message is built here.
    """
    if isinstance(err, IptvError):
        return str(err) or type(err).__name__
    if isinstance(err, aiohttp.ClientResponseError) and err.status:
        return f"HTTP {err.status}"
    return type(err).__name__


def _elapsed_ms(start: float) -> int:
    return round((time.monotonic() - start) * 1000)


def normalize_url(url: str) -> str:
    """Strip spaces and trailing slashes, default to http://."""
    url = url.strip().rstrip("/")
    if "://" not in url:
        url = "http://" + url
    return url


# ── French lists ────────────────────────────────────────────────────────────

# Whole-word markers of a French category ("FR | TF1", "[VOSTFR] Séries",
# "FRANCE 4K", "🇫🇷 Sport"); "AFRICA" or "FREE" do not match.
_FRENCH_RE = re.compile(r"(?<![A-Z0-9])(FR|FRA|FRANCE|FRENCH|FRAN[CÇ]AISE?S?|VF|VFF|VOSTFR)(?![A-Z0-9])")
# Categories well known in French lists, even without an FR marker: French
# channels and bouquets, and French-only category words (accented, so that
# English "CINEMA" or "SERIES" do not match).
_KNOWN_FRENCH_RE = re.compile(
    r"(?<![A-Z0-9])("
    r"TF1|M6|W9|TMC|TFX|TF1 SERIES FILMS|C8|CSTAR|NRJ ?12|GULLI|ARTE|LCI|LCP|BFM ?TV|BFM|CNEWS|"
    r"RMC|RMC STORY|RMC SPORT|CANAL ?\+|CANAL PLUS|CANALSAT|CINE ?\+|CINÉ ?\+|OCS|PARIS PREMIERE|"
    r"PARIS PREMIÈRE|TV5 ?MONDE|FRANCE ?TV|FRANCE ?INFO|MOLOTOV|SALTO|TELETOON|TÉLÉTOON|PIWI|"
    r"TIJI|CANAL J|LIGUE ?1|TOP 14|"
    r"SÉRIES?|CINÉMA|DESSINS? ANIMÉS?|DOCUMENTAIRES?|JEUNESSE|ENFANTS|ÉMISSIONS?|TÉLÉRÉALITÉ|"
    r"TÉLÉ-RÉALITÉ|ACTUALITÉS?|CHAÎNES?"
    r")(?![A-Z0-9])"
)
FRENCH_FLAG = "\U0001f1eb\U0001f1f7"
FRENCH_KINDS = ("live", "vod", "series")


def is_french(name: Any) -> bool:
    """True for a category name that looks French (marker or known French category)."""
    text = str(name or "")
    upper = text.upper()
    return FRENCH_FLAG in text or bool(_FRENCH_RE.search(upper)) or bool(_KNOWN_FRENCH_RE.search(upper))


def french_summary(categories: dict[str, list[str] | None]) -> dict[str, Any] | None:
    """Count the French categories per kind; None when no list could be read."""
    if all(names is None for names in categories.values()):
        return None
    summary: dict[str, Any] = {}
    examples: list[str] = []
    for kind in FRENCH_KINDS:
        names = categories.get(kind)
        french = [n for n in names or [] if is_french(n)]
        summary[kind] = None if names is None else len(french)
        examples += french[:3]
    summary["total"] = sum(v for k in FRENCH_KINDS if (v := summary[k]))
    summary["examples"] = examples[:6]
    return summary


# ── Video stream probe ──────────────────────────────────────────────────────

STREAM_TIMEOUT = aiohttp.ClientTimeout(total=15, sock_connect=6, sock_read=10)
# Stalker: channels tried before the stream is reported as not playing
STREAM_MAX_CHANNELS = 5
STREAM_MAX_SECONDS = 40  # no new channel after that
# Titles that portals put between the channels ("#### FRANCE ####", "=== SPORT ==="): nothing to play
_SEPARATOR_RE = re.compile(r"^\s*([#=*~_+•●▬═─━★☆|-])\1")
# A link without its stream number ("live.php?mac=…&stream=&extension=ts")
_NO_STREAM_RE = re.compile(r"([?&]stream=)(?=&|$)")
_STREAM_ID_RE = re.compile(r"(?:[?&]stream=|/ch/)(\d+)")


def _complete_link(url: str, channel: dict[str, Any]) -> str:
    """Put the stream number back in a link that lost it, from the channel's own command."""
    if not _NO_STREAM_RE.search(url):
        return url
    found = _STREAM_ID_RE.search(str(channel["cmd"]))
    number = found.group(1) if found else str(channel.get("id") or "")
    return _NO_STREAM_RE.sub(lambda m: m.group(1) + number, url) if number.isdigit() else url


async def _probe_stream(session: aiohttp.ClientSession, url: str, headers: dict[str, str]) -> dict[str, Any]:
    """Open a channel stream, read a little, and tell whether it plays.

    Opening a stream uses one of the account's connection slots, briefly.
    Returns {ok: bool, latency_ms, error}.
    """
    start = time.monotonic()
    try:
        async with session.get(url, headers=headers, timeout=STREAM_TIMEOUT, allow_redirects=True) as resp:
            if resp.status >= 400:
                return {"ok": False, "latency_ms": _elapsed_ms(start), "error": f"HTTP {resp.status}"}
            ctype = (resp.headers.get("Content-Type") or "").lower()
            chunk = await resp.content.read(16384)
            if not chunk:
                return {"ok": False, "latency_ms": _elapsed_ms(start), "error": "empty stream"}
            if ctype.startswith("text/") or "html" in ctype or "json" in ctype:
                return {"ok": False, "latency_ms": _elapsed_ms(start), "error": "not a media stream"}
            return {"ok": True, "latency_ms": _elapsed_ms(start), "error": None}
    except (TimeoutError, aiohttp.ClientError) as err:
        return {"ok": False, "latency_ms": None, "error": _safe_err(err)}


def connect_error(client: XtreamClient | StalkerClient, err: IptvError) -> str:
    """Error key of an unreachable server when adding or editing, reason in the log (no credentials)."""
    server = server_key(client.base)
    if isinstance(err, IptvRedirectError):
        _LOGGER.warning("IPTV: %s redirects to %s instead of answering (DNS block or wrong URL)", server, err.host)
        return "redirected"
    _LOGGER.warning("IPTV: %s did not answer: %s", server, err)
    return "cannot_connect"


def counts_ok(counts: dict[str, Any]) -> bool:
    """True when the channel / movie / series counts look like a real catalogue."""
    chans = counts.get("channels") or 0
    movies = counts.get("movies") or 0
    series = counts.get("series") or 0
    return chans > 0 and (movies > 0 or series > 0)


async def validate_catalogue(
    client: XtreamClient | StalkerClient,
) -> tuple[str | None, dict[str, Any] | None]:
    """Shared add/edit checks: French lists, video stream, catalogue counts.

    Returns (error key or None, French summary). The credentials must already
    have been verified by the caller.
    """
    french = await client.async_get_french()
    if french is None:
        return "french_unknown", None
    if not french["total"]:
        return "no_french_lists", french
    stream = await client.async_test_stream()
    if stream.get("ok") is False:
        return "stream_ko", french
    if not counts_ok(await client.async_get_counts()):
        return "empty_catalogue", french
    return None, french


def server_key(url: str) -> str:
    """``host:port`` of a server URL, to spot two accounts on the same server."""
    parsed = urlparse(normalize_url(url))
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError:  # out-of-range or non-numeric port: compare the raw host:port
        return parsed.netloc.rpartition("@")[2].lower()
    return f"{(parsed.hostname or '').lower()}:{port}"


# ── Xtream Codes ────────────────────────────────────────────────────────────

# The full live / VOD / series lists (several MB) are downloaded only to be
# counted: refresh the counters and the French summary at most this often,
# instead of on every account refresh.
CATALOG_MAX_AGE = 6 * 3600  # seconds


class XtreamClient:
    """Query player_api.php for the account info and catalogue sizes."""

    def __init__(self, session: aiohttp.ClientSession, url: str, username: str, password: str) -> None:
        self._session = session
        self._base = normalize_url(url)
        self._endpoint = self._base + "/player_api.php"
        self._username = username
        self._password = password
        self._auth = {"username": username, "password": password}
        # Response time of the last account info request (ms), for the health check
        self.user_info_ms: int | None = None
        # No shared session state: a health check never waits for a refresh
        self.busy = False
        # Last catalogue counters + French summary, and when they were read
        self._catalog: dict[str, Any] | None = None
        self._catalog_at = 0.0
        # User-Agent accepted by the provider, found on the first refused request
        self._ua = USER_AGENTS[0]
        # Once one is accepted, a non-JSON answer is the action's, not a User-Agent filter
        self._ua_ok = False

    @property
    def base(self) -> str:
        """Normalised server URL (no credentials)."""
        return self._base

    @property
    def _headers(self) -> dict[str, str]:
        return {"User-Agent": self._ua}

    async def _get(self, action: str | None = None) -> Any:
        params = dict(self._auth)
        if action:
            params["action"] = action
        # The accepted User-Agent first, then the others when the provider filters it
        candidates = [self._ua, *(ua for ua in USER_AGENTS if ua != self._ua)]
        last: IptvError | None = None
        for ua in candidates:
            try:
                async with self._session.get(
                    self._endpoint, params=params, headers={"User-Agent": ua}, timeout=TIMEOUT
                ) as resp:
                    resp.raise_for_status()
                    offsite = _offsite(resp, self._base)
                    try:
                        result = await resp.json(content_type=None)
                    except ValueError:
                        if offsite:
                            # Not a User-Agent filter: every request lands on that site
                            raise IptvRedirectError(offsite) from None
                        raise
            except aiohttp.ClientResponseError as err:
                # from None: the chained aiohttp error would print the URL in a traceback
                last = IptvError(_safe_err(err))
                if err.status in _OUTAGE_STATUSES:
                    break
                continue
            except ValueError as err:  # HTML or garbage instead of JSON: maybe filtered
                if self._ua_ok:
                    # This User-Agent works for the other actions: the answer is this action's
                    raise IptvError(_safe_err(err)) from None
                last = IptvError(_safe_err(err))
                continue
            except aiohttp.ClientConnectionError as err:
                # Some providers drop the connection for a User-Agent they filter:
                # try the next one, until one has been accepted
                if self._ua_ok or isinstance(err, aiohttp.ClientConnectorError):
                    raise IptvError(_safe_err(err)) from None
                last = IptvError(_safe_err(err))
                continue
            except (TimeoutError, aiohttp.ClientError) as err:
                raise IptvError(_safe_err(err)) from None
            self._ua, self._ua_ok = ua, True
            return result
        raise last or IptvError("no answer")

    async def _count(self, action: str) -> int | None:
        try:
            result = await self._get(action)
        except IptvError:
            return None
        return len(result) if isinstance(result, list) else None

    async def _categories(self, action: str) -> list[str] | None:
        try:
            result = await self._get(action)
        except IptvError:
            return None
        if not isinstance(result, list):
            return None
        return [str(c.get("category_name", "")) for c in result if isinstance(c, dict)]

    async def async_get_french(self) -> dict[str, Any] | None:
        """French categories among the live, VOD and series categories."""
        live, vod, series = await asyncio.gather(
            self._categories("get_live_categories"),
            self._categories("get_vod_categories"),
            self._categories("get_series_categories"),
        )
        return french_summary({"live": live, "vod": vod, "series": series})

    async def async_get_counts(self) -> dict[str, Any]:
        """Channel / movie / series counts, for validating a real catalogue."""
        channels, movies, series = await asyncio.gather(
            self._count("get_live_streams"),
            self._count("get_vod_streams"),
            self._count("get_series"),
        )
        return {"channels": channels, "movies": movies, "series": series}

    async def async_test_stream(self) -> dict[str, Any]:
        """Probe the first live channel. ok True/False, or None when untestable."""
        try:
            streams = await self._get("get_live_streams")
        except IptvError as err:
            return {"ok": None, "channel": None, "latency_ms": None, "error": _safe_err(err)}
        first = (
            next((s for s in streams if isinstance(s, dict) and s.get("stream_id") is not None), None)
            if isinstance(streams, list)
            else None
        )
        if not first:
            return {"ok": None, "channel": None, "latency_ms": None, "error": "no channel"}
        sid = first["stream_id"]
        name = str(first.get("name") or sid)
        # Each credential is one path segment: # ? / % must not end it
        user, password = quote(self._username, safe=""), quote(self._password, safe="")
        url = f"{self._base}/live/{user}/{password}/{sid}.ts"
        res = await _probe_stream(self._session, url, self._headers)
        res["channel"] = name
        return res

    async def async_get_user_info(self) -> dict[str, Any]:
        """Return user_info, raise IptvAuthError if credentials are refused."""
        start = time.monotonic()
        self.user_info_ms = None
        try:
            data = await self._get()
        finally:
            self.user_info_ms = _elapsed_ms(start)
        info = data.get("user_info") if isinstance(data, dict) else None
        if not isinstance(info, dict):
            # A proxy or captive portal can answer valid but unrelated JSON:
            # unreachable server, not refused credentials (no reauth)
            raise IptvError("unexpected answer")
        if str(info.get("auth")) != "1":
            raise IptvAuthError
        return info

    def invalidate_catalog(self) -> None:
        """Re-read the catalogue on the next refresh (manual refresh from the card).

        The last values are kept as the fallback when that read fails.
        """
        self._catalog_at = float("-inf")

    async def _catalog_data(self) -> dict[str, Any]:
        """Counters and French summary, refreshed at most every CATALOG_MAX_AGE."""
        if self._catalog is not None and time.monotonic() - self._catalog_at < CATALOG_MAX_AGE:
            return self._catalog
        channels, movies, series, french = await asyncio.gather(
            self._count("get_live_streams"),
            self._count("get_vod_streams"),
            self._count("get_series"),
            self.async_get_french(),
        )
        catalog = {"channels": channels, "movies": movies, "series": series, "french": french}
        if any(v is not None for v in catalog.values()):
            self._catalog, self._catalog_at = catalog, time.monotonic()
            return catalog
        # Unreadable catalogue: keep the last known values, retry next refresh
        return self._catalog or catalog

    async def async_get_data(self) -> dict[str, Any]:
        """Return the account info plus live / VOD / series counts."""
        try:
            info = await self.async_get_user_info()
        except IptvAuthError:
            return {"auth": False}
        return {
            "auth": True,
            "status": info.get("status"),
            "exp_date": info.get("exp_date"),
            "created_at": info.get("created_at"),
            "is_trial": info.get("is_trial"),
            "active_cons": info.get("active_cons"),
            "max_connections": info.get("max_connections"),
            **await self._catalog_data(),
        }


# ── Stalker / Ministra portal ───────────────────────────────────────────────

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")

# Portal entry points, tried in order until the handshake returns a token.
STALKER_PORTALS = (
    "/portal.php",
    "/stalker_portal/server/load.php",
    "/c/portal.php",
)
STB_UA = (
    "Mozilla/5.0 (QtEmbedded; U; Linux; C) AppleWebKit/533.3 "
    "(KHTML, like Gecko) MAG250 stbapp ver: 2 rev: 250 Safari/533.3"
)
# Date formats seen in Stalker account info across panels.
_DATE_FORMATS = (
    "%B %d, %Y, %I:%M %p",
    "%B %d, %Y",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d.%m.%Y",
    "%d/%m/%Y",
)
# account_info fields that may hold the expiration, best first.
_EXPIRY_FIELDS = ("end_date", "expire_billing_date", "exp_date")
# Some panels write the expiration date in the ``phone`` field; only a dated
# string is read there, never digits (a real phone number is not an epoch).
_PHONE_FIELD = "phone"


def normalize_mac(mac: str) -> str:
    """Upper-case, colon-separated MAC."""
    return mac.strip().upper().replace("-", ":")


def valid_mac(mac: str) -> bool:
    """True for a well-formed ``AA:BB:CC:DD:EE:FF`` address."""
    return bool(MAC_RE.match(normalize_mac(mac)))


def parse_expiry(value: Any) -> int | None:
    """Parse a Stalker expiration into epoch seconds, or None.

    Accepts an epoch (int or digit string) or one of the dated string formats;
    anything else yields None rather than a wrong date.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().lstrip("-").isdigit()):
        seconds = int(value)
        return seconds if seconds > 1_000_000 else None
    return _parse_date(value)


def _parse_date(value: Any) -> int | None:
    """Parse one of the dated string formats into epoch seconds, or None."""
    text = str(value or "").strip()
    for fmt in _DATE_FORMATS:
        try:
            return int(datetime.strptime(text, fmt).replace(tzinfo=UTC).timestamp())
        except ValueError:
            continue
    return None


def stalker_expiry(info: dict[str, Any]) -> int | None:
    """Expiration of a Stalker account (epoch seconds), None when unknown or unlimited."""
    found = next(
        (p for f in _EXPIRY_FIELDS if (p := parse_expiry(info.get(f))) is not None),
        None,
    )
    return found if found is not None else _parse_date(info.get(_PHONE_FIELD))


def stalker_status(info: dict[str, Any], exp_date: int | None, now: int) -> str:
    """Derive an Xtream-style status from the Stalker account info."""
    if str(info.get("blocked")) == "1" or str(info.get("status")) in ("0", "2"):
        return "banned"
    if exp_date is not None and exp_date < now:
        return "expired"
    return "active"


def extract_count(js: Any) -> int | None:
    """Pull a catalogue size from a ``get_ordered_list`` answer."""
    if not isinstance(js, dict):
        return None
    total = js.get("total_items")
    try:
        return int(total)
    except (TypeError, ValueError):
        data = js.get("data")
        return len(data) if isinstance(data, list) else None


class _StalkerRefused(ValueError):
    """The portal answered "Authorization failed." (a ValueError: the handshake skips it like bad JSON)."""


class StalkerClient:
    """Authenticate a MAC against a Stalker portal and read its account info."""

    def __init__(self, session: aiohttp.ClientSession, url: str, mac: str, tz: str | None = None) -> None:
        self._session = session
        self._base = normalize_url(url)
        self._mac = normalize_mac(mac)
        # Some panels use the STB timezone cookie for the EPG
        self._tz = tz or "Europe/Paris"
        self._portal: str | None = None
        self._token: str | None = None
        # The coordinator and the health check share this client: a handshake
        # replaces the token, so one operation runs at a time
        self._lock = asyncio.Lock()
        self._users = 0  # operations holding or waiting for the lock
        # Response time of the last account info request (ms), measured once the
        # lock is held: waiting for a refresh is not server latency
        self.user_info_ms: int | None = None

    @property
    def base(self) -> str:
        """Normalised portal URL."""
        return self._base

    def _headers(self, token: str | None = None) -> dict[str, str]:
        headers = {
            "User-Agent": STB_UA,
            "Referer": self._base + "/c/",
            "X-User-Agent": "Model: MAG250; Link: WiFi",
            "Cookie": f"mac={self._mac}; stb_lang=en; timezone={self._tz}",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def _call(self, portal: str, params: dict[str, str], token: str | None = None) -> Any:
        query = dict(params)
        query["JsHttpRequest"] = "1-xml"
        async with self._session.get(
            self._base + portal,
            params=query,
            headers=self._headers(token),
            timeout=TIMEOUT,
        ) as resp:
            resp.raise_for_status()
            offsite = _offsite(resp, self._base)
            text = await resp.text()
        if not text.strip():
            return None  # as aiohttp's resp.json() does for an empty body
        try:
            data = json.loads(text)
        except ValueError:
            if offsite:
                raise IptvRedirectError(offsite) from None
            # A refused MAC or token gets a plain "Authorization failed." instead of JSON
            if "authorization failed" in text.lower():
                raise _StalkerRefused from None
            raise
        return data.get("js") if isinstance(data, dict) else None

    async def _handshake(self) -> None:
        """Find the working portal path and get a session token."""
        redirected: IptvRedirectError | None = None
        for portal in STALKER_PORTALS:
            try:
                js = await self._call(portal, {"type": "stb", "action": "handshake", "token": ""})
            except IptvRedirectError as err:
                redirected = err
                continue
            except (TimeoutError, aiohttp.ClientError, ValueError):
                continue
            token = js.get("token") if isinstance(js, dict) else None
            if token:
                self._portal, self._token = portal, str(token)
                return
        raise redirected or IptvError("no Stalker portal answered the handshake")

    async def _get(self, params: dict[str, str]) -> Any:
        if not self._token or not self._portal:
            await self._handshake()
        assert self._portal is not None
        try:
            return await self._call(self._portal, params, self._token)
        except _StalkerRefused:
            raise IptvAuthError from None
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            raise IptvError(_safe_err(err)) from None

    async def _activate(self) -> None:
        """Call get_profile to validate the session; ignore if unsupported."""
        with contextlib.suppress(IptvError):
            await self._get(
                {
                    "type": "stb",
                    "action": "get_profile",
                    "hd": "1",
                    "stb_type": "MAG250",
                    "client_type": "STB",
                    "auth_second_step": "0",
                    "not_valid_token": "0",
                }
            )

    async def async_get_user_info(self) -> dict[str, Any]:
        """Return the account info, raise IptvAuthError if the MAC is refused."""
        async with self._use():
            start = time.monotonic()
            self.user_info_ms = None
            try:
                return await self._user_info()
            finally:
                self.user_info_ms = _elapsed_ms(start)

    @property
    def busy(self) -> bool:
        """True while another operation (a refresh) holds or waits for the client."""
        return self._users > 0 or self._lock.locked()

    @contextlib.asynccontextmanager
    async def _use(self) -> AsyncIterator[None]:
        """Run one operation at a time, counting the waiting ones (see busy)."""
        self._users += 1
        try:
            async with self._lock:
                yield
        finally:
            self._users -= 1

    async def _user_info(self) -> dict[str, Any]:
        await self._handshake()
        await self._activate()
        # A timeout or an HTTP error is a temporary failure (IptvError), not a refused MAC: only
        # "Authorization failed.", an empty answer or a blocked account raise IptvAuthError
        info = await self._get({"type": "account_info", "action": "get_main_info"})
        if not isinstance(info, dict) or not info or str(info.get("blocked")) == "1":
            raise IptvAuthError
        return info

    async def _categories(self, kind: str) -> list[str] | None:
        action = "get_genres" if kind == "itv" else "get_categories"
        try:
            js = await self._get({"type": kind, "action": action})
        except IptvError:
            return None
        if not isinstance(js, list):
            return None
        return [str(c.get("title", "")) for c in js if isinstance(c, dict)]

    async def async_get_french(self) -> dict[str, Any] | None:
        """French genres / categories among live, VOD and series."""
        async with self._use():
            return await self._french()

    async def _french(self) -> dict[str, Any] | None:
        if not self._token:
            await self._handshake()
        live, vod, series = await asyncio.gather(
            self._categories("itv"), self._categories("vod"), self._categories("series")
        )
        return french_summary({"live": live, "vod": vod, "series": series})

    async def async_get_counts(self) -> dict[str, Any]:
        """Channel / movie / series counts, for validating a real catalogue."""
        async with self._use():
            if not self._token:
                await self._handshake()
            channels, movies, series = await asyncio.gather(
                self._count("itv"), self._count("vod"), self._count("series")
            )
        return {"channels": channels, "movies": movies, "series": series}

    async def async_test_stream(self) -> dict[str, Any]:
        """Probe a few live channels via create_link. ok True/False/None."""
        async with self._use():
            return await self._test_stream()

    async def _channels(self, genre: str) -> list[dict[str, Any]]:
        """Playable channels on the first page of a genre ("*" for all of them)."""
        js = await self._get({"type": "itv", "action": "get_ordered_list", "genre": genre, "p": "1"})
        data = js.get("data") if isinstance(js, dict) else None
        if not isinstance(data, list):
            return []
        return [
            c
            for c in data
            if isinstance(c, dict) and c.get("cmd") and not _SEPARATOR_RE.match(str(c.get("name") or ""))
        ]

    async def _test_channels(self) -> AsyncIterator[dict[str, Any]]:
        """Channels to probe: the first of the portal, the first of each French genre, then the next ones."""
        first = await self._channels("*")
        for channel in first[:1]:
            yield channel
        with contextlib.suppress(IptvError):
            genres = await self._get({"type": "itv", "action": "get_genres"})
            french = [
                str(genre["id"])
                for genre in (genres if isinstance(genres, list) else [])
                if isinstance(genre, dict)
                and genre.get("id")
                and str(genre.get("censored")) != "1"
                and is_french(genre.get("title"))
            ]
            # One request each: a portal can have dozens of them, empty or all answered with the same list
            for genre_id in french[:STREAM_MAX_CHANNELS]:
                for channel in (await self._channels(genre_id))[:1]:
                    yield channel
        for channel in first[1:]:
            yield channel

    async def _test_stream(self) -> dict[str, Any]:
        """Probe channels until one plays: a single one can be off the air."""
        failed: dict[str, Any] | None = None
        unknown: dict[str, Any] = {"ok": None, "channel": None, "latency_ms": None, "error": "no channel"}
        seen: set[str] = set()
        start = time.monotonic()
        try:
            async with contextlib.aclosing(self._test_channels()) as channels:
                async for channel in channels:
                    if str(channel["cmd"]) in seen:
                        continue
                    seen.add(str(channel["cmd"]))
                    res = await self._probe_channel(channel)
                    if res["ok"]:
                        return res
                    if res["ok"] is False:
                        failed = failed or res
                    else:
                        unknown = res
                    if len(seen) >= STREAM_MAX_CHANNELS or time.monotonic() - start > STREAM_MAX_SECONDS:
                        break
        except IptvError as err:
            if not seen:
                unknown["error"] = _safe_err(err)
        if failed is None:
            return unknown
        tried = f" ({len(seen)} channels tried)" if len(seen) > 1 else ""
        return {**failed, "error": f"{failed['error']}{tried}"}

    async def _probe_channel(self, first: dict[str, Any]) -> dict[str, Any]:
        """Ask the portal for a channel's link and open it. ok True/False/None."""
        name = str(first.get("name") or first.get("id") or "")
        try:
            link = await self._get(
                {
                    "type": "itv",
                    "action": "create_link",
                    "cmd": str(first["cmd"]),
                    "forced_storage": "0",
                    "disable_ad": "0",
                }
            )
        except IptvError as err:
            return {"ok": None, "channel": name, "latency_ms": None, "error": _safe_err(err)}
        cmd = link.get("cmd") if isinstance(link, dict) else None
        url = cmd.split()[-1] if isinstance(cmd, str) and cmd else None
        if not url or "://" not in url:
            return {"ok": False, "channel": name, "latency_ms": None, "error": "no stream link"}
        url = _complete_link(url, first)
        # create_link can hand the stream to another host (CDN / load
        # balancer), and _probe_stream follows redirects: the session token
        # and the MAC cookie are only sent to the portal host itself
        headers = (
            self._headers(self._token)
            if urlparse(url).netloc == urlparse(self._base).netloc
            else {"User-Agent": STB_UA}
        )
        res = await _probe_stream(self._session, url, headers)
        res["channel"] = name
        return res

    async def _count(self, kind: str) -> int | None:
        params = {"type": kind, "action": "get_ordered_list", "p": "1"}
        params["genre" if kind == "itv" else "category"] = "*"
        try:
            return extract_count(await self._get(params))
        except IptvError:
            return None

    def invalidate_catalog(self) -> None:
        """No catalogue cache on a Stalker portal: every refresh reads it."""

    async def async_get_data(self) -> dict[str, Any]:
        """Return the account info plus live / VOD / series counts."""
        async with self._use():
            try:
                info = await self._user_info()
            except IptvAuthError:
                return {"auth": False}
            channels, movies, series, french = await asyncio.gather(
                self._count("itv"), self._count("vod"), self._count("series"), self._french()
            )
        exp_date = stalker_expiry(info)
        now = int(datetime.now(UTC).timestamp())
        return {
            "auth": True,
            "status": stalker_status(info, exp_date, now),
            "exp_date": exp_date,
            "created_at": None,
            "is_trial": None,
            "active_cons": None,
            "max_connections": None,
            "channels": channels,
            "movies": movies,
            "series": series,
            "french": french,
        }
