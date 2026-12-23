"""Config flow for the IPTV integration (Xtream Codes or Stalker portal)."""

from __future__ import annotations

import math
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_PASSWORD, CONF_URL, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util

from .api import (
    IptvAuthError,
    IptvError,
    StalkerClient,
    XtreamClient,
    connect_error,
    normalize_mac,
    normalize_url,
    server_key,
    stalker_expiry,
    stalker_status,
    valid_mac,
    validate_catalogue,
)
from .const import (
    CONF_ADDED_AT,
    CONF_HEALTH_INTERVAL,
    CONF_MAC,
    CONF_NOTIFY_DAYS,
    CONF_NOTIFY_SERVICE,
    CONF_PROVIDER,
    CONF_SCAN_INTERVAL,
    CONF_STREAM_CHECK,
    CONF_UPDATED_AT,
    DEFAULT_HEALTH_INTERVAL,
    DEFAULT_NOTIFY_DAYS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STREAM_CHECK,
    DOMAIN,
    MAX_HEALTH_INTERVAL,
    MAX_NOTIFY_DAYS,
    MAX_SCAN_INTERVAL,
    MIN_HEALTH_INTERVAL,
    MIN_SCAN_INTERVAL,
    PROVIDER_STALKER,
    PROVIDER_XTREAM,
)
from .dns import DNS_CHOICES, DNS_CUSTOM, async_dns_manager, valid_dns_url
from .migrate import async_migrate_legacy
from .naming import auto_title, is_auto_generated
from .notify_add import async_send, notify_services

XTREAM_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        vol.Required(CONF_USERNAME): TextSelector(),
        vol.Required(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
    }
)
# Reconfigure / reauth: a blank password keeps the current one, which is never
# sent back to the browser as a suggested value
XTREAM_EDIT_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        vol.Required(CONF_USERNAME): TextSelector(),
        vol.Optional(CONF_PASSWORD): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
    }
)
STALKER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
        vol.Required(CONF_MAC): TextSelector(),
    }
)

DNS_SCHEMA = vol.Schema(
    {
        vol.Required("dns"): SelectSelector(
            SelectSelectorConfig(options=list(DNS_CHOICES), mode=SelectSelectorMode.DROPDOWN, translation_key="dns")
        ),
        vol.Optional("custom_url"): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
    }
)


def _validity(status: Any, exp: Any) -> float:
    """Comparable account validity: expiration epoch, inf if unlimited, -inf if unusable."""
    if str(status or "").lower() != "active":
        return -math.inf
    try:
        return float(int(exp)) if exp else math.inf
    except (TypeError, ValueError):
        return math.inf


def _entry_validity(entry: ConfigEntry) -> float:
    """Validity of a configured account, from its last refresh (-inf if it does not work)."""
    coordinator = getattr(entry, "runtime_data", None)
    data = getattr(coordinator, "data", None) or {}
    if not data.get("auth"):
        return -math.inf
    return _validity(data.get("status"), data.get("exp_date"))


def _fmt(validity: float) -> str:
    if validity == math.inf:
        return "∞"
    if validity == -math.inf:
        return "—"
    return dt_util.as_local(datetime.fromtimestamp(validity, tz=UTC)).date().isoformat()


class IptvConfigFlow(ConfigFlow, domain=DOMAIN):
    """Pick a provider, ask for its credentials, and check them."""

    VERSION = 1

    # ── credential checks ──

    async def _check_xtream(self, data: dict[str, Any], french: bool = False) -> dict[str, str]:
        client = XtreamClient(
            (await async_dns_manager(self.hass)).session(),
            data[CONF_URL],
            data[CONF_USERNAME],
            data[CONF_PASSWORD],
        )
        return await self._check(client, french)

    async def _check_stalker(self, data: dict[str, Any], french: bool = False) -> dict[str, str]:
        client = StalkerClient(
            (await async_dns_manager(self.hass)).session(),
            data[CONF_URL],
            data[CONF_MAC],
            tz=self.hass.config.time_zone,
        )
        return await self._check(client, french)

    async def _check(self, client: XtreamClient | StalkerClient, french: bool = False) -> dict[str, str]:
        """Check the credentials and, for a new account, the French lists."""
        try:
            info = await client.async_get_user_info()
        except IptvAuthError:
            return {"base": "invalid_auth"}
        except IptvError as err:
            return {"base": connect_error(client, err)}
        if isinstance(client, StalkerClient):
            exp = stalker_expiry(info)
            now = int(dt_util.utcnow().timestamp())
            self._validity = _validity(stalker_status(info, exp, now), exp)
        else:
            self._validity = _validity(info.get("status"), info.get("exp_date"))
        if french:
            error, self._french = await validate_catalogue(client)
            if error:
                return {"base": error}
        return {}

    def _create_or_replace(self, data: dict[str, Any]) -> ConfigFlowResult:
        """New account, unless the same server is already configured.

        The same URL and login already configured takes the checked credentials.
        On a known server the account with the shortest validity gets the new
        credentials when the new account is valid longer; otherwise nothing changes.
        """
        if (existing := self._same_login()) is not None:
            return self._update(existing, data, "credentials_updated", {"title": existing.title})
        title = auto_title(data)
        server = server_key(data[CONF_URL])
        same = [
            e
            for e in self._async_current_entries(include_ignore=False)
            if CONF_URL in e.data and server_key(e.data[CONF_URL]) == server
        ]
        now = dt_util.utcnow().replace(microsecond=0).isoformat()
        if not same:
            data = {**data, CONF_ADDED_AT: now}
            self._notify(title, data, updated=False)
            return self.async_create_entry(title=title, data=data)
        existing = min(same, key=_entry_validity)
        current = _entry_validity(existing)
        new = getattr(self, "_validity", -math.inf)
        placeholders = {"title": existing.title, "current": _fmt(current), "new": _fmt(new)}
        if new <= current:
            return self.async_abort(reason="existing_longer", description_placeholders=placeholders)
        return self._update(existing, data, "account_updated", placeholders)

    def _same_login(self) -> ConfigEntry | None:
        """The account with this URL and login (unique id), when it is already configured."""
        return next(
            (e for e in self._async_current_entries(include_ignore=False) if e.unique_id == self.unique_id),
            None,
        )

    def _update(
        self, existing: ConfigEntry, data: dict[str, Any], reason: str, placeholders: dict[str, str]
    ) -> ConfigFlowResult:
        """Give an existing account the checked credentials, reload it and say so.

        Same URL and login (e.g. a new password): credentials_updated; another
        account on the same server, valid longer: account_updated.
        """
        now = dt_util.utcnow().replace(microsecond=0).isoformat()
        data = {
            **data,
            CONF_ADDED_AT: existing.data.get(CONF_ADDED_AT, now),
            CONF_UPDATED_AT: now,
        }
        self.hass.config_entries.async_update_entry(
            existing,
            unique_id=self.unique_id,
            # Keep a title the user chose; refresh the generated one
            title=auto_title(data) if is_auto_generated(existing.title, dict(existing.data)) else existing.title,
            data=data,
        )
        self.hass.config_entries.async_schedule_reload(existing.entry_id)
        self._notify(existing.title, data, updated=True)
        return self.async_abort(reason=reason, description_placeholders=placeholders)

    def _notify(self, title: str, data: dict[str, Any], updated: bool) -> None:
        """Send the connection details when a notify service was picked (optional)."""
        service = getattr(self, "_notify_service", None)
        if not service:
            return
        self.hass.async_create_task(
            async_send(
                self.hass,
                service,
                title,
                data,
                getattr(self, "_validity", None),
                getattr(self, "_french", None),
                updated=updated,
            ),
            f"iptv notify {title}",
        )

    def _prepare(self, user_input: dict[str, Any], provider: str) -> None:
        """Common add-form handling: notify service apart, normalised URL, provider."""
        self._notify_service = user_input.pop(CONF_NOTIFY_SERVICE, None)
        user_input[CONF_URL] = normalize_url(user_input[CONF_URL])
        user_input[CONF_PROVIDER] = provider

    def _suggested(self, user_input: dict[str, Any] | None) -> dict[str, Any] | None:
        """Form values shown again after an error, notify service included."""
        if user_input is None:
            return None
        service = getattr(self, "_notify_service", None)
        return {**user_input, CONF_NOTIFY_SERVICE: service} if service else user_input

    def _add_schema(self, schema: vol.Schema) -> vol.Schema:
        """Add form: the credentials plus an optional notify service."""
        services = notify_services(self.hass)
        if not services:
            return schema
        return schema.extend(
            {
                vol.Optional(CONF_NOTIFY_SERVICE): SelectSelector(
                    SelectSelectorConfig(options=services, mode=SelectSelectorMode.DROPDOWN, custom_value=True)
                )
            }
        )

    # ── migration from the former iptv_xtream domain ──

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Re-create a legacy account as is, without checking the server."""
        await self.async_set_unique_id(import_data["unique_id"])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=import_data["title"],
            data=import_data["data"],
            options=import_data["options"],
        )

    # ── add from the card (service-driven, no form) ──

    async def async_step_card_add(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Create an account from the card's add popup, with the add checks."""
        provider = data.get(CONF_PROVIDER, PROVIDER_XTREAM)
        user_input: dict[str, Any] = {
            CONF_URL: normalize_url(data[CONF_URL]),
            CONF_PROVIDER: provider,
        }
        if provider == PROVIDER_STALKER:
            user_input[CONF_MAC] = normalize_mac(data.get(CONF_MAC, ""))
            if not valid_mac(user_input[CONF_MAC]):
                return self.async_abort(reason="invalid_mac")
            await self.async_set_unique_id(f"{user_input[CONF_URL]}|{user_input[CONF_MAC]}".lower())
            errors = await self._check_stalker(user_input, french=True)
        else:
            user_input[CONF_USERNAME] = data.get(CONF_USERNAME, "")
            user_input[CONF_PASSWORD] = data.get(CONF_PASSWORD, "")
            await self.async_set_unique_id(f"{user_input[CONF_URL]}|{user_input[CONF_USERNAME]}".lower())
            errors = await self._check_xtream(user_input, french=True)
        if errors:
            return self.async_abort(reason=errors["base"])
        return self._create_or_replace(user_input)

    # ── new entry ──

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        # Upgrading from iptv_xtream (< 3.0): move the existing accounts instead
        if count := await async_migrate_legacy(self.hass):
            return self.async_abort(reason="migrated", description_placeholders={"count": str(count)})
        return self.async_show_menu(step_id="user", menu_options=[PROVIDER_XTREAM, PROVIDER_STALKER, "dns"])

    async def async_step_dns(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The DNS the servers are looked up with, for every account; then back to the provider type.

        The panel has the same picker, but only once a first account is there.
        """
        manager = await async_dns_manager(self.hass)
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input.get("custom_url", "").strip()
            custom = user_input["dns"] == DNS_CUSTOM
            if not custom or valid_dns_url(url):
                await manager.async_update(user_input["dns"], url if custom else None)
                return await self.async_step_user()
            errors["custom_url"] = "dns_url"
        return self.async_show_form(
            step_id="dns",
            data_schema=self.add_suggested_values_to_schema(DNS_SCHEMA, user_input or manager.settings),
            errors=errors,
            description_placeholders={"example": "https://dns.example.com/dns-query"},
        )

    async def async_step_xtream(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._prepare(user_input, PROVIDER_XTREAM)
            await self.async_set_unique_id(f"{user_input[CONF_URL]}|{user_input[CONF_USERNAME]}".lower())
            errors = await self._check_xtream(user_input, french=True)
            if not errors:
                return self._create_or_replace(user_input)
        return self.async_show_form(
            step_id="xtream",
            data_schema=self.add_suggested_values_to_schema(
                self._add_schema(XTREAM_SCHEMA), self._suggested(user_input)
            ),
            errors=errors,
        )

    async def async_step_stalker(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._prepare(user_input, PROVIDER_STALKER)
            user_input[CONF_MAC] = normalize_mac(user_input[CONF_MAC])
            if not valid_mac(user_input[CONF_MAC]):
                errors = {"base": "invalid_mac"}
            else:
                await self.async_set_unique_id(f"{user_input[CONF_URL]}|{user_input[CONF_MAC]}".lower())
                errors = await self._check_stalker(user_input, french=True)
                if not errors:
                    return self._create_or_replace(user_input)
        return self.async_show_form(
            step_id="stalker",
            data_schema=self.add_suggested_values_to_schema(
                self._add_schema(STALKER_SCHEMA), self._suggested(user_input)
            ),
            errors=errors,
        )

    # ── reconfigure and re-authentication (same provider as the entry) ──

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._async_edit(self._get_reconfigure_entry(), "reconfigure", user_input)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """The server refused the credentials: ask for new ones."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._async_edit(self._get_reauth_entry(), "reauth_confirm", user_input)

    async def _async_edit(
        self, entry: ConfigEntry, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Check the new URL and credentials, then update the entry and its unique id."""
        stalker = entry.data.get(CONF_PROVIDER) == PROVIDER_STALKER
        schema = STALKER_SCHEMA if stalker else XTREAM_EDIT_SCHEMA
        errors: dict[str, str] = {}
        if user_input is not None:
            if not stalker and not user_input.get(CONF_PASSWORD):
                user_input[CONF_PASSWORD] = entry.data.get(CONF_PASSWORD, "")
            user_input[CONF_URL] = normalize_url(user_input[CONF_URL])
            user_input[CONF_PROVIDER] = entry.data.get(CONF_PROVIDER, PROVIDER_XTREAM)
            if stalker:
                user_input[CONF_MAC] = normalize_mac(user_input[CONF_MAC])
                if not valid_mac(user_input[CONF_MAC]):
                    errors = {"base": "invalid_mac"}
                else:
                    errors = await self._check_stalker(user_input, french=True)
            else:
                errors = await self._check_xtream(user_input, french=True)
            if not errors:
                login = user_input[CONF_MAC] if stalker else user_input[CONF_USERNAME]
                unique_id = f"{user_input[CONF_URL]}|{login}".lower()
                if any(
                    other.entry_id != entry.entry_id and other.unique_id == unique_id
                    for other in self._async_current_entries(include_ignore=False)
                ):
                    return self.async_abort(reason="already_configured")
                user_input[CONF_ADDED_AT] = entry.data.get(CONF_ADDED_AT)
                user_input[CONF_UPDATED_AT] = dt_util.utcnow().replace(microsecond=0).isoformat()
                # Not async_update_reload_and_abort: HA reports it for an entry with an update listener
                # (ours only reloads on an options change, data changes reload here).
                self.hass.config_entries.async_update_entry(entry, unique_id=unique_id, data=user_input)
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                reason = "reconfigure_successful" if self.source == SOURCE_RECONFIGURE else "reauth_successful"
                return self.async_abort(reason=reason)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(
                schema, {k: v for k, v in (user_input or entry.data).items() if k != CONF_PASSWORD}
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return IptvOptionsFlow()


class IptvOptionsFlow(OptionsFlow):
    """Polling and health check intervals, expiration notification."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=1,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_NOTIFY_DAYS,
                        default=self.config_entry.options.get(CONF_NOTIFY_DAYS, DEFAULT_NOTIFY_DAYS),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=0,
                            max=MAX_NOTIFY_DAYS,
                            step=1,
                            unit_of_measurement="d",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_HEALTH_INTERVAL,
                        default=self.config_entry.options.get(CONF_HEALTH_INTERVAL, DEFAULT_HEALTH_INTERVAL),
                    ): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_HEALTH_INTERVAL,
                            max=MAX_HEALTH_INTERVAL,
                            step=1,
                            unit_of_measurement="min",
                            mode=NumberSelectorMode.BOX,
                        )
                    ),
                    vol.Required(
                        CONF_STREAM_CHECK,
                        default=self.config_entry.options.get(CONF_STREAM_CHECK, DEFAULT_STREAM_CHECK),
                    ): BooleanSelector(),
                }
            ),
        )
