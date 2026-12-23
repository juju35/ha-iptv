# IPTV Integration — Agent Context

## Purpose
Home Assistant custom integration that tracks one or several IPTV subscriptions, through the Xtream Codes API (username / password) or a Stalker / Ministra portal (MAC address): status, expiration, days left, live channels / movies / series counts, connections, health.
Ships its own Lovelace card (`frontend/iptv-card.js`), served by the integration itself. Domain `iptv`, formerly `iptv_xtream`.

## Architecture

```
custom_components/iptv/
├── __init__.py        # Setup, card and logo static paths, dashboard resource, platforms
├── api.py             # Clients for the supported providers (Xtream Codes, Stalker portal)
├── coordinator.py     # DataUpdateCoordinator, one per account
├── dns.py             # Encrypted DNS (DoH / DoT) chosen in the panel: resolver, session (iptv_session), admin commands
│                      # iptv/dns_settings, iptv/update_dns_settings
├── entity.py          # Base entity: one device per account
├── sensor.py          # Subscription sensors (status, expiration, days left, counts, connections)
├── binary_sensor.py   # Subscription binary sensors
├── diagnostics.py     # Config entry diagnostics, credentials / URLs / MAC / title redacted
├── health.py          # Lightweight health check of one account (reachability, response time, optional stream)
├── naming.py          # Automatic account title: the server name
├── notify_add.py      # Sends the connection details of a new account to a notify service
├── notify_expiry.py   # Persistent notification before the subscription expires, iptv_expiring / iptv_expired events
├── panel.py           # Sidebar panel registration and its admin WebSocket commands
│                      # iptv/accounts, iptv/update_account, iptv/check_account, iptv/remove_account
├── services.py        # iptv.add_account / edit_account / remove_account / get_credentials services,
│                      # and the card's admin WebSocket commands iptv/add_account, edit_account, get_credentials
├── registry_compat.py # Device registry calls for HA before / since 2026.8 (single config entry per device)
├── migrate.py         # Moves accounts of the former iptv_xtream domain to iptv
├── config_flow.py     # Xtream Codes or Stalker portal, options
├── const.py           # Constants, VERSION (card cache-buster), CARD_URL / LOGO_URL
├── icons.json         # Entity and service icons
├── services.yaml / translations/{en,fr,de,es,it,nl,pt,pl,ro,da,sv,bg,ru,uk,hu,sk,cs,sl,lv,el,sr,sr-Latn}.json
├── brand/             # Integration icon and logo
├── frontend/iptv-card.js   # Vanilla JS cards (iptv-card, iptv-mini-card), no dependencies
└── frontend/iptv-panel.js  # Vanilla JS sidebar panel (iptv-panel), two tabs: the subscriptions drawn by the panel (no card inside), settings per account
```

## Card
- Served from `/iptv/iptv-card.js` (the integration logo is still served at `/iptv/logo.png`, the card no longer uses it) and added to the Lovelace resources at startup, URL versioned with `VERSION`. Removing the last account deletes the resource; `async_setup_entry` adds it again (`CARD_LOADED` flag in `hass.data`) when an account is added later without a restart. Falls back to `add_extra_js_url` when resources are in YAML mode. `_storage_resources()` reads the mode from the `hass.data["lovelace"]` dataclass, whose `mode` field became `resource_mode` in Home Assistant 2026.2.
- Popups (add, edit, confirmation) open at the top of the card, like the other ha-* cards.
- Header icon (both cards): `mdi:television-play` in a round `.badge` (40 px, 32 px on the mini card) tinted with the worst state of the subscriptions shown (`iptvWorstState`: error, warning, ok; idle when there are none).
- `iptv-mini-card` (`IptvMiniCard extends IptvCard`, same file): two lines (badge, title, global status pill; one chip per subscription), detail button (`zoom`, default true) rendering the full card's `_render()`, collapsed by an outside click (capture-phase document listener) except in a dialog or while a popup (`_modal`) is open, like ha-zoraxy and ha-room-card. Each element is defined under its own `customElements.get` guard, so an older copy already loaded on the page doesn't hide the mini card.
- Add, view and edit go through the admin WebSocket commands (`hass.callWS({type: 'iptv/…'})`), never `callService`: a service call fires a `call_service` event with its raw data, which the recorder stores, password included. Remove still uses the `iptv.remove_account` service (no secret). The services stay for automations, with a recorder warning in the README and service descriptions.

## Sidebar panel
- Registered in `async_setup` (`panel_custom`, `require_admin`) at `/iptv-config` — its own path, not `/iptv`, so the frontend's panel route never shadows the files served under `/iptv/`. Module served from `/iptv/iptv-panel.js?v=VERSION`; `IPTV_PANEL_VERSION` is bumped with the others.
- Settings tab: master-detail — the accounts listed (`_listItem`: type, login, state dot, • when a draft differs; arrow keys), the selected one (`_selected`, the first by default; `_mdOpen` shows it alone under 720 px with **All accounts** to go back) with its credentials and form. Edit credentials is inline in the credentials block (`_credEdit`, `iptv/edit_account`: prefill with the device id alone, then the fields; a blank password is kept); a success forgets the shown password and reloads the accounts.
- Top bar = the living-room banner across the page (`#hero` in `.topbar`, `_heroHtml`: title + status chip, count and next expiration, Add / Refresh / Devices & services; its ha-menu-button kept across redraws); `hide-toolbar` hides `.topbar`. Over the subscriptions `_overviewHtml`: state filter chips (`_filter`, `data-filter`) and four tiles. Two tabs under the top bar (`IPTV_PANEL_TABS` = accounts, settings; `_goTab` shows one and writes its address `/iptv-config/<tab>` with `history.replaceState`, the `route` setter opens the tab of the address; arrow keys between tabs; sections `#tab-<name>`, hidden when not selected). The Subscriptions tab is drawn by the panel itself, without the card (no duplicated code: jscpd is blocking): `iptvPanelSubscriptions` groups the iptv entities by device (once per registry object), `iptvPanelSummary` reads one subscription's states (tone, status key, expiration, days left, share left, counts, connections, health, French lists, trial; expiring under `IPTV_PANEL_WARNING_DAYS`); the cards are redrawn only when one of their states changes (or the hour turns), and not while a form is open in them. Add (`iptv/add_account`) and Remove (the `remove_account` action) are inline forms; a card's Settings button opens the Settings tab on its account (`_openSettings`); errors through `iptvPanelError` (`p_err_<code>`, else generic). The panel also adds a settings form per account through `iptv/accounts` (no password), `iptv/update_account` (title first: renamed in place, then options: one reload; blank title = `auto_title`; same limits as the options flow via the `MIN_* / MAX_*` constants) and `iptv/check_account` (refresh + `health.async_check_now`, or a reload when the entry is not loaded). Credentials block per account: login from `iptv/accounts`; the Xtream password is fetched with `iptv/get_credentials` (device id) only on show / copy, kept in `_secrets` while shown, dropped on hide and on disconnect. It follows `config_entries/subscribe` to reload the list when an account changes; drafts survive re-renders, and typing only refreshes the buttons.

## Encrypted DNS
- Every request to a provider uses `iptv_session(hass)` (`dns.py`), never `async_get_clientsession`: Home Assistant's shared session with the network's DNS, else a session whose connector resolves through the chosen resolver (URL, Host and TLS name unchanged). The setting (`.storage/iptv.dns`) is global; a change reloads the accounts, then closes the previous session. The custom URL can carry a personal identifier: admin-only commands, never in the panel config, the logs or the diagnostics.
- aiohttp speaks HTTP/1.1 only and Quad9 requires HTTP/2 for DoH: Quad9 goes over TLS (port 853).

## Health check
- A Stalker client runs one operation at a time (asyncio lock; the coordinator and the health check share its token). The health latency is measured by the client once it holds the lock (`user_info_ms`), a tick is skipped while the previous check still runs, and the stream probe is skipped when the slots are all in use or, with unknown occupancy (Stalker), while a refresh holds or waits for the client (`busy`).

## Renaming
- The update listener reloads only on an options change. A title change renames the device (`async_update_device`) and the expiration notification in place, without a reload.
- Reconfigure / reauth update the entry and call `async_schedule_reload` themselves, not `async_update_reload_and_abort`: HA reports that helper for an entry with an update listener (breaks in 2026.12).

## Device registry
- Always go through `registry_compat.py` (`get_device`, `entry_for_device`), never `async_get_device` or `DeviceEntry.config_entries` directly. HA 2026.8 gives a device one config entry (`config_entry_id`, lookups by `async_get_device_by_identifier(identifier, entry_id)`, `async_get_device_and_config_entry_for_domain`) and reports the old calls (reading `config_entries` reports since 2026.10); hacs.json still allows 2025.6, so the helpers pick the API by `hasattr` on the class / module, never by reading the deprecated attribute.

## Tests
`pip install -r requirements_test.txt && pytest` (job `tests`, Python 3.14 = latest Home Assistant; HA 2026.3+ needs Python 3.14); job `pytest-min-ha` runs the suite on HA 2025.6. An autouse fixture (`tests/conftest.py`, `no_deprecated_calls`) fails any test during which Home Assistant reports a deprecated call naming `iptv`, and CI turns those reports into annotations; `tests/test_registry_compat.py` covers both registry APIs with fakes.

## Release
The Marketplace installs `iptv.zip` (`zip_release`), built from the split frontend; it also serves manual installation. Bump the version in manifest.json, const.py (`VERSION`), `IPTV_CARD_VERSION` in the card and `IPTV_PANEL_VERSION` in the panel, add the CHANGELOG.md section, and push to main: the Release workflow publishes `vX.Y.Z` (tag, notes from the CHANGELOG, `iptv.zip`) when that tag doesn't exist yet, and fails if the four versions differ.

## Translations
The frontend files keep every language in the sources. The release runs `scripts/split-frontend.mjs` before building the zip: English stays in each file, every other language goes to `<file>.i18n.<lang>.js` next to it, fetched when a card first needs it (`scripts/i18n-split.mjs`; the panel is kept whole: split, it would only be defined once its language file is in, and Home Assistant does not wait for a panel as it does for a card; it rebuilds every table to check the split, and the Validate job runs it on a copy with `--check`). `_language_files()` in `__init__.py` serves those files next to the card; a git checkout has none (the sources hold every language).
