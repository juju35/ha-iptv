"""IPTV integration: subscription sensors and the bundled Lovelace card."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, Platform
from homeassistant.core import CoreState, Event, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.typing import ConfigType

from .const import BADGE_URL, CARD_URL, DOMAIN, LOGO_URL, PANEL_URL, VERSION
from .coordinator import IptvConfigEntry, IptvCoordinator
from .dns import async_setup_dns
from .health import HealthMonitor
from .legacy_dashboard import async_check_legacy_dashboard
from .migrate import LEGACY_DOMAIN, async_migrate_legacy, async_restore_snapshot
from .naming import auto_title, is_auto_generated
from .notify_expiry import ExpiryNotifier, notification_id
from .panel import async_register_panel
from .registry_compat import get_device
from .services import async_register_services

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
# Set once the card is loaded, cleared when the last account removes its resource
CARD_LOADED = f"{DOMAIN}_card_loaded"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card, its logo and the sidebar panel, and load the card on every dashboard."""
    base = Path(__file__).parent
    # The release splits the card translations into <file>.i18n.<lang>.js files (scripts/split-frontend.mjs):
    # served next to the card, which fetches the one it needs. A git checkout has none.
    languages = await hass.async_add_executor_job(_language_files, base / "frontend")
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(CARD_URL, str(base / "frontend" / "iptv-card.js"), True),
            StaticPathConfig(LOGO_URL, str(base / "brand" / "icon@2x.png"), True),
            StaticPathConfig(PANEL_URL, str(base / "frontend" / "iptv-panel.js"), True),
            StaticPathConfig(BADGE_URL, str(base / "frontend" / "iptv-badge.js"), True),
            *(
                StaticPathConfig(f"{CARD_URL.rsplit('/', 1)[0]}/{name}", str(base / "frontend" / name), True)
                for name in languages
            ),
        ]
    )
    await async_setup_dns(hass)
    await async_register_panel(hass)
    # The sidebar badge module, loaded on every page (the panel's own JS loads only when the panel is open).
    add_extra_js_url(hass, f"{BADGE_URL}?v={VERSION}")

    async def _register(_: Event | None = None) -> None:
        if not hass.data.get(CARD_LOADED):
            await _async_load_card(hass)

    if hass.state is CoreState.running:
        await _register()
    else:
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _register)

    async_register_services(hass)

    # Accounts created before 3.0 under the former iptv_xtream domain
    await async_migrate_legacy(hass)
    return True


async def _async_load_card(hass: HomeAssistant) -> None:
    """Add the card to the dashboard resources, or load it on every page in YAML mode."""
    hass.data[CARD_LOADED] = True
    if not await _async_register_resource(hass):
        # Dashboard resources in YAML mode: load the card on every page instead
        add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")


def _storage_resources(hass: HomeAssistant) -> Any | None:
    """Return the dashboard resources collection when it is editable from the UI.

    hass.data["lovelace"] is a dataclass whose `mode` field became `resource_mode` in Home Assistant 2026.2.
    """
    lovelace = hass.data.get("lovelace")
    if getattr(lovelace, "resource_mode", getattr(lovelace, "mode", None)) != "storage":
        return None
    return getattr(lovelace, "resources", None)


async def _async_register_resource(hass: HomeAssistant) -> bool:
    """Add or update the card in Settings → Dashboards → Resources."""
    resources = _storage_resources(hass)
    if resources is None:
        return False
    url = f"{CARD_URL}?v={VERSION}"
    try:
        await resources.async_get_info()  # loads the collection from storage
        for item in list(resources.async_items()):
            if item.get("url", "").startswith(f"/{LEGACY_DOMAIN}/"):
                await resources.async_delete_item(item["id"])
        existing = [item for item in resources.async_items() if item.get("url", "").split("?")[0] == CARD_URL]
        if not existing:
            await resources.async_create_item({"res_type": "module", "url": url})
            return True
        if existing[0]["url"] != url:
            await resources.async_update_item(existing[0]["id"], {"res_type": "module", "url": url})
        for duplicate in existing[1:]:
            await resources.async_delete_item(duplicate["id"])
    except Exception:  # noqa: BLE001 - never block the integration on the card
        _LOGGER.exception("Could not register the IPTV card as a dashboard resource")
        return False
    return True


async def async_setup_entry(hass: HomeAssistant, entry: IptvConfigEntry) -> bool:
    """Set up one IPTV account."""
    await async_check_legacy_dashboard(hass)
    # The account title is the server name; rename accounts created before 3.5
    # unless the user renamed them (done before the update listener is added, so
    # it does not trigger a reload)
    data = dict(entry.data)
    if is_auto_generated(entry.title, data) and entry.title != auto_title(data):
        hass.config_entries.async_update_entry(entry, title=auto_title(data))

    # The resource is dropped with the last account (async_remove_entry) while
    # async_setup only runs once per start: an account added again restores it
    if hass.state is CoreState.running and not hass.data.get(CARD_LOADED):
        await _async_load_card(hass)

    coordinator = IptvCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    coordinator.health = HealthMonitor(hass, coordinator)
    entry.async_on_unload(coordinator.health.async_start())

    notifier = ExpiryNotifier(hass, entry.entry_id, entry.title, dict(entry.options))
    notifier.update(coordinator.data)
    entry.async_on_unload(coordinator.async_add_listener(lambda: notifier.update(coordinator.data)))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_restore_snapshot(hass, entry)
    entry.async_create_background_task(hass, coordinator.health.async_check_now(), f"{DOMAIN} first health check")
    # Reload on an options change only: the flows and services that change the
    # data reload the entry themselves (they also work while setup is retrying).
    # A new title renames the device and the expiration notification in place.
    options = dict(entry.options)
    title = entry.title

    async def _async_entry_updated(hass: HomeAssistant, entry: IptvConfigEntry) -> None:
        nonlocal title
        if dict(entry.options) != options:
            await hass.config_entries.async_reload(entry.entry_id)
            return
        if entry.title != title:
            title = entry.title
            registry = dr.async_get(hass)
            if device := get_device(registry, (DOMAIN, entry.entry_id), entry.entry_id):
                registry.async_update_device(device.id, name=entry.title)
            notifier.rename(entry.title, coordinator.data)

    entry.async_on_unload(entry.add_update_listener(_async_entry_updated))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: IptvConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: IptvConfigEntry) -> None:
    """Drop the account notification, and the card resource with the last account."""
    persistent_notification.async_dismiss(hass, notification_id(entry.entry_id))
    # Depending on the Home Assistant version, the removed entry may still be listed here
    if any(e.entry_id != entry.entry_id for e in hass.config_entries.async_entries(DOMAIN)):
        return
    if (resources := _storage_resources(hass)) is None:
        return
    hass.data[CARD_LOADED] = False
    for item in list(resources.async_items()):
        if item.get("url", "").split("?")[0] == CARD_URL:
            await resources.async_delete_item(item["id"])


def _language_files(frontend: Path) -> list[str]:
    """The translation files the release split out of the frontend files, if any."""
    return sorted(p.name for p in frontend.glob("*.i18n.*.js"))
