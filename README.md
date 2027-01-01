# ha-iptv

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![Marketplace Validation](https://github.com/juju35/ha-iptv/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-iptv/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-iptv/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-iptv/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-iptv/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-iptv/actions/workflows/lint.yml)
[![Release](https://img.shields.io/github/v/release/juju35/ha-iptv)](https://github.com/juju35/ha-iptv/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-iptv/blob/main/LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/custom_components/iptv/brand/icon.png" alt="IPTV" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-iptv">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

Home Assistant integration and Lovelace card that track one or several **IPTV subscriptions** using the **Xtream Codes API** or a **Stalker / Ministra portal** (MAC address): status, expiration date, days left, number of live channels, movies and series, and connections.

[![Open your Home Assistant instance and open a repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-iptv&category=integration)

## Features

- **Two provider types**: Xtream Codes (username / password) and Stalker / Ministra portal (MAC address)
- **Home Assistant integration** (UI setup, no YAML): one device per account with sensors you can use in automations
- **Lovelace card bundled with the integration**, added automatically to the dashboard resources (nothing to add by hand)
- Subscription status (Active, Expired, Banned, Disabled, invalid credentials) with color coding
- Expiration date, days left and a progress bar since the subscription started (estimated on Stalker portals)
- Number of live channels, movies (VOD) and series
- Active / maximum connections, trial badge
- Several providers in one card, one section per subscription
- Mini card (`custom:iptv-mini-card`): every provider on two lines, with a detail button showing the full card
- Orange warning when the subscription expires soon (configurable)
- Health check per account (reachability, response time and, optionally, a real channel's video stream), shown as a pill on the card
- French lists check: accounts without French categories are refused, and the card shows a French flag pill
- Optional notification with the connection details when an account is added
- Persistent notification a configurable number of days before expiration (7 by default)
- **Calendar** per account with its expiration day, for the Home Assistant calendar, calendar cards and calendar triggers
- `iptv_expiring` / `iptv_expired` events for automations
- **Encrypted DNS** (Cloudflare, Quad9, Google or your own), for providers that your internet provider's DNS blocks
- **Sidebar panel** (administrators), in two tabs: the subscriptions and their settings
- Visual editor, refresh button
- Fully compatible with Home Assistant dark mode
- English, French, German, Spanish, Italian, Dutch, European Portuguese, Polish, Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian, Greek and Serbian (Cyrillic and Latin), auto-detected

Home Assistant queries the Xtream server itself, so it works even when the server is plain `http://` without CORS headers or is only reachable from your network. Only a small summary is stored: the full channel, movie and series lists never reach the browser.

## Prerequisites

- Home Assistant 2025.6 or newer
- An IPTV subscription with **Xtream Codes API** access (server URL, username and password), **or** a **Stalker / Ministra portal** (portal URL and a registered MAC address)

> **Security note** — the Xtream Codes protocol sends the username and password in every URL (API calls, playlist, streams). With a provider URL in `http://`, they travel in clear on the network: prefer the provider's `https://` address when it has one. The integration keeps them on the Home Assistant side (only administrators can display them, they never reach the recorder or the notifications).

## Installation

<!-- ha-marketplace:exclude-start -->
### Via the Marketplace (recommended)

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-iptv&category=integration)

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-iptv` — Type: **Integration**
3. Open **IPTV** and click **Install**
4. Restart Home Assistant

### Manual

1. Download `iptv.zip` from the [latest release](https://github.com/juju35/ha-iptv/releases/latest)
2. Unzip it into `/config/custom_components/iptv/`
3. Restart Home Assistant
<!-- ha-marketplace:exclude-end -->

### Upgrading from 2.x (IPTV Xtream)

Version 3.0 renames the integration from **IPTV Xtream** (`iptv_xtream`) to **IPTV** (`iptv`), since it handles Stalker portals too. Your accounts are moved over with the same entity ids, so automations, history and statistics keep working:

1. Update the integration in the Marketplace and restart Home Assistant
2. **Settings → Devices & services → Add integration → IPTV** (or the button below): the existing accounts are moved and the flow closes with "N account(s) moved"

   [![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=iptv)
3. If `/config/custom_components/iptv_xtream/` is still there, delete it and restart

The data, options (refresh interval, notification delay), entity ids, entity names and icons, device name and area are carried over. The device ids change: they are replaced automatically in UI-managed dashboards (`device` / `devices` card options); update them by hand in YAML dashboards and in device-based automations.

### Upgrading from 1.x (shell_command)

Version 2.0 replaces the `shell_command` with a real integration, and the repository was renamed from `ha-iptv-card` to `ha-iptv`:

1. In **Settings → Marketplace**, uninstall the old **IPTV Subscription Card** (Dashboard) and remove the old `https://github.com/juju35/ha-iptv-card` repository, and the `/local/community/ha-iptv-card/iptv-card.js` or `/local/iptv-card.js` resource if it is still listed in **Settings → Dashboards → Resources**
2. Add `https://github.com/juju35/ha-iptv` as an **Integration** custom repository, install **IPTV**, restart and add your account
3. Remove `iptv_xtream:` from `shell_command:` in `configuration.yaml`
4. In your cards, remove `url`, `username`, `password`, `refresh_interval` and `service`: the card now reads the integration entities

### Removal

Delete the account in **Settings → Devices & services → IPTV**, then uninstall the integration in **Settings → Marketplace** and restart. Deleting the last account also removes the card resource. Remove the cards from your dashboards first, or they will show a "no subscription found" message.

## Configuration

[![Add the integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=iptv)

**Settings → Devices & services → Add integration → IPTV**, then choose the provider type.

**Xtream Codes** (username / password):

| Field | Description |
|---|---|
| Xtream server URL | Including the port, e.g. `http://your-server:8080` |
| Username | Xtream username |
| Password | Xtream password |

**Stalker / Ministra** (MAC address):

| Field | Description |
|---|---|
| Portal URL | Including the port, e.g. `http://your-portal:80` (the portal path like `/c/` or `/portal.php` is found automatically) |
| MAC address | The MAC registered with the provider, format `AA:BB:CC:DD:EE:FF` |

The credentials are checked before the account is added, the **video stream** of a test channel must play (it is opened briefly — this uses a connection slot), the **channel / movie / series counts** must look like a real catalogue (not empty), and so are the **French lists**: a provider whose live, VOD and series categories contain nothing French is refused. A category counts as French with a marker (`FR`, `FRA`, `FRANCE`, `FRENCH`, `FRANÇAIS`, `VF`, `VOSTFR`, 🇫🇷, as whole words) or when it is a category well known in French lists (TF1, M6, Canal+, Ciné+, Arte, BFM, RMC, OCS, Gulli, Ligue 1…, or French-only words such as Séries, Cinéma, Dessins animés, Documentaires, Jeunesse).

The credentials are stored in the config entry together with the server URL (username / password, or MAC address).

**Send the connection details** (optional, add form only): pick a notify service (e.g. `notify.mobile_app_phone`) and, once the account is added or an existing account on the same server takes the new credentials, it receives the provider name, server URL, username (or MAC address), expiration date and French category counts. The password is never sent: notifications are kept by the phone app and the push services. Leave it empty to send nothing; a failing service never blocks the account.

**Account already configured** (same URL and username, or same MAC address): the credentials are checked, then the existing account takes them (e.g. a new password) and is reloaded: same device, same entities, same "added" date, and its title is kept if you renamed it.

**Same server already configured** (same host and port): the new credentials are checked, then compared with the account already on that server. When the new account is valid longer (later expiration, unlimited, or the existing one no longer works), the existing account takes the new username / password or MAC address and is reloaded: same device, same entities, and its title is kept if you renamed it. Otherwise nothing changes and the flow says which account is valid longer. With several accounts on the server, the one valid the shortest is the one compared. Add the integration once per account; both provider types can live side by side and share the same card. The URL and credentials can be changed later with **⋮ → Reconfigure**, and with **Configure**:

| Option | Default | Description |
|---|---|---|
| Refresh interval | `60` min | How often the server is queried (minimum 5) |
| Notify before expiration | `7` days | Persistent notification when the subscription expires within this many days, `0` to disable |
| Health check interval | `5` min | How often the server is checked with a light request (account info only) |
| Test a channel's video stream | on | During each health check, briefly open a channel to confirm it plays (on a Stalker portal, up to 5 channels until one plays; uses one connection slot, skipped while every slot is in use; Stalker portals do not report their slots, so there it is skipped while a refresh is using the portal session); health shows `stream_ko` if it fails |

The notification names the account and its expiration date, is refreshed once a day while the account is in that window (dismissing it silences it until the next day), also reports an expired account, and disappears once the subscription is renewed.

> **Stalker portals** do not expose a start date, the connection counts or the trial flag, so those are shown as `—` (the expiration progress bar then assumes the shortest usual subscription length, 1, 3, 6 or 12 months, that covers the days left). Expiration and the live / VOD / series counts are read from the portal's `account_info` and `get_ordered_list` endpoints.

### Sidebar panel

The integration adds an **IPTV** entry to the sidebar, shown to administrators only (`/iptv-config`), with two tabs, each with its own address (`/iptv-config`, `/iptv-config/settings`), so a reload or a link comes back to the same tab:

The panel's top bar is the card's living room, across the page (as on the ENT ONE panel): its TV shows the worst state (a live channel while everything is fine or expiring, a red cross as soon as one subscription fails, a dark screen in standby when there is none), with the title and its status (*To fix* or *All fine*), the number of subscriptions and the next expiration; **Add account**, **Refresh** and **Devices & services** are the round buttons in its corner. The tabs sit under it, the active one underlined, Subscriptions with the number to fix.

- **Subscriptions**: drawn by the panel itself, at once, in the style of the card. On top, a filter by state (**All**, **To fix**, **Expiring soon**, **Active**) and four tiles: what to fix, the next expiration, how many answer (with the mean response time) and the connections in use — the To fix and expiring tiles filter too. Then one tile per subscription, the failing ones first, then the expiring ones: a glyph on its round icon (tick, exclamation mark, cross) and a coloured state line (a click opens the status entity), **Settings** (that account in the Settings tab) and **Remove account** at the top right, a message when something is wrong (server not answering, credentials refused, subscription ended, test channel down — with **Check now** — or the expiration coming), the expiration with the days left and how much of the subscription is left, channels, movies, series and connections (the slots as dots), then the health check, the French lists, the trial and when it was last checked; in a grid on a wide screen, one under the other on a phone;
- **Settings**, one page at a time: the list on the left — **General** (the **Panel** and **Network** entries) then **Accounts** (type, login, a glyph of their state on the icon, a • while one has unsaved changes) — and the chosen page on the right; on a phone, the list then the page, with **All accounts** to go back. An account's page opens on a banner with its state (the card's TV), its name, its server and **Check now**, then three groups of rows:
  - **Credentials**: username (or MAC address) and password, masked until you click the eye, with a copy button, and **Edit credentials** in place (server URL, username and password or MAC address; a blank password is kept);
  - **Account** (name — blank = the server name —, refresh interval, notification before expiration) and **Health check** (its interval, the stream test) — the same options and limits as **Configure**, saved with **Save**;
  - **Check now** (the stethoscope in the banner): refreshes the subscription and runs a health check right away (retries the setup of an account that failed to start);
  - **Remove**, for an account that never finished its setup (no device, so the card cannot list it), after a confirmation at the top of the account;
  - a link to the account's device. The cog in the top bar opens **Devices & services**.

  The **Panel** entry holds the panel's own settings, shared by every user: **Hide the top bar** — **No**, **For everyone** or **For non-administrators only**, saved as soon as it is chosen. The living-room banner is then hidden, the tabs stick to the top of the page, and on a phone the sidebar menu button moves in front of them.

  The **Network** entry holds the **DNS** the providers' servers are looked up with, for every account:

  | DNS | Lookup |
  |---|---|
  | Network's (default) | Home Assistant's usual DNS |
  | Cloudflare (1.1.1.1), Google (8.8.8.8) | DNS over HTTPS |
  | Quad9 (9.9.9.9) | DNS over TLS (port 853) |
  | Custom | DNS over HTTPS, at the `https://` address you enter (e.g. `https://dns.example.com/dns-query`); the server must accept HTTP/1.1 |

  The same picker is in **Add integration → IPTV → Encrypted DNS**, for a first account whose server is blocked (the panel only appears with an account).

  Choose an encrypted one when an account shows **Unreachable**, or a redirection to another site, because your internet provider's DNS blocks the server. It applies to all the integration's requests (account and health checks, catalogue, stream test, adding or editing an account), and changing it checks every account again. Only the lookup changes: it doesn't get around a block of the server's address, and your player still uses its own DNS. If the resolver doesn't answer, the accounts show as unreachable: the network's DNS is not used instead, except for local names (`tv`, `tv.local`, `tv.lan`…).

  The banners follow the theme: the night picture with a dark theme, the day one with a light theme. The animations stop when the device asks for reduced motion.

Saving a new name renames the device and the expiration notification in place; changing an option reloads that account once. The account list never carries the passwords: a password is fetched only when you show or copy it, through the admin-only `iptv/get_credentials` command, and forgotten when hidden or when you leave the page. To hide the entry, long-press the sidebar title and hide **IPTV**, like any other panel.

### Entities

Each account is a device named after its **server** (the host of the URL, e.g. `myserver.com`), with these entities. On a Stalker portal the start date, connection and trial entities stay `unknown`. `<account>` below is that name as an entity id, e.g. `sensor.myserver_com_status` for the server `myserver.com`; entity names follow your Home Assistant language. You can rename the device; accounts added before 3.5 are renamed to their server name on upgrade unless you had already renamed them.

| Entity | Description |
|---|---|
| `sensor.<account>_status` | `active`, `expired`, `banned`, `disabled` or `invalid_auth` |
| `sensor.<account>_expiration` | Expiration date (unknown for unlimited accounts) |
| `sensor.<account>_days_left` | Days left before expiration |
| `sensor.<account>_live_channels` | Number of live channels |
| `sensor.<account>_movies` | Number of movies (VOD) |
| `sensor.<account>_series` | Number of series |
| `sensor.<account>_active_connections` | Current connections |
| `sensor.<account>_max_connections` | Maximum simultaneous connections (diagnostic) |
| `sensor.<account>_created` | Subscription start date (diagnostic) |
| `binary_sensor.<account>_trial` | On for a trial account (diagnostic) |
| `binary_sensor.<account>_french_lists` | On when the provider has French categories (live, VOD or series); attributes `live`, `vod`, `series` (French category counts) and `examples` |
| `sensor.<account>_health` | Health check: `ok`, `degraded` (answer slower than 3 s), `auth_failed`, `unreachable` or `stream_ko` (the test channel does not play); attributes `response_time_ms`, `last_check`, `error`, `stream_ok`, `stream_channel` |
| `sensor.<account>_response_time` | Response time of the last health check, in ms (diagnostic) |
| `sensor.<account>_last_check` | Moment of the last health check (timestamp, diagnostic) |
| `calendar.<account>_expiration` | The expiration day as an all-day event (*provider expires*), in Home Assistant's calendar and calendar cards; none for an unlimited account. A calendar trigger with an `offset` (`-7:00:00:00`) makes a reminder a week before |
| `sensor.<account>_added` | When the account was added (timestamp, diagnostic) |
| `sensor.<account>_updated` | When the account's credentials were last changed (timestamp, diagnostic) |

Example automation, a reminder 7 days before expiration:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.my_account_days_left
    below: 8
actions:
  - action: notify.notify
    data:
      message: "IPTV subscription expires in {{ states('sensor.my_account_days_left') }} days"
```

#### Events

The integration fires an event on the Home Assistant bus when an account changes phase (never at startup or after a restart, only on a change seen while running):

| Event | When | Data |
|---|---|---|
| `iptv_expiring` | The subscription enters the **Notify before expiration** window | `entry_id`, `name`, `days_left`, `exp_date` (ISO 8601, UTC) |
| `iptv_expired` | The subscription expires (also fired when the notification is disabled, and when the server refuses the login of a line past its last known expiration date) | `entry_id`, `name`, `days_left` (`0`), `exp_date` |

Example automation:

```yaml
triggers:
  - trigger: event
    event_type: iptv_expiring
  - trigger: event
    event_type: iptv_expired
actions:
  - action: notify.notify
    data:
      message: >-
        {% if trigger.event.event_type == 'iptv_expired' %}{{ trigger.event.data.name }} has expired
        {% else %}{{ trigger.event.data.name }} expires in {{ trigger.event.data.days_left }} days{% endif %}
```

### Card

The card is available in the card picker as **IPTV Subscription Card**, with a visual editor. With no option it shows every IPTV subscription, one section per provider named after its device (rename the device to change it):

```yaml
type: custom:iptv-card
```

If a configured device no longer exists (for example after removing and re-adding an account, which gives it a new id), the card falls back to showing every subscription rather than an empty card.

The round button at the top right of the header opens the panel on **Subscriptions** (administrators, like the panel).

To show only some subscriptions, in a given order, list their devices (pick them in the visual editor):

```yaml
type: custom:iptv-card
devices:
  - 0123456789abcdef0123456789abcdef
  - fedcba9876543210fedcba9876543210
```

#### Options reference

| Option | Required | Default | Description |
|---|---|---|---|
| `devices` | ❌ | All IPTV devices | Devices of the accounts to show, in this order (pick them in the visual editor) |
| `device` | ❌ | — | Legacy single-device option, still read when `devices` is not set |
| `title` | ❌ | Auto (i18n) | Card title |
| `show_title` | ❌ | `true` | Show the title in the header (e.g. `false` under a section heading of your own) |
| `warning_days` | ❌ | `7` | Turns orange when fewer days than this are left |
| `illustration` | ❌ | `true` | Illustrated header (both cards): a rooftop at dusk with a satellite dish and a big screen that shows live channels while the subscriptions are fine, a red cross when one is in error and standby when there is none; the icon takes the state colour. `false` keeps the classic header |
| `animations` | ❌ | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `illustration_theme` | ❌ | `auto` | `auto` (follows the Home Assistant theme: night with a dark theme, day with a light theme), `day` or `night` |
| `language` | ❌ | Auto | Force language: `en`, `fr`, `de`, `es`, `it`, `nl`, `pt`, `pl`, `ro`, `da`, `sv`, `bg`, `ru`, `uk`, `hu`, `sk`, `cs`, `sl`, `lv`, `el`, `sr` or `sr-Latn` (auto-detects from HA settings) |

Each subscription shows a French flag pill (**FR** in green when French lists were found, **No FR** in red otherwise), a health pill next to its status, and the moment of its last health check: **Online** with the response time (green), **Slow** above 3 s (orange), **Unreachable** (red). The **+** button (card header) opens a popup to add a new account, the 👁 button on each subscription shows its server URL and credentials with a copy button for each (plus, for an Xtream Codes account, its **M3U playlist** and **EPG guide (XMLTV)** URLs, ready to paste into VLC, TiviMate or Jellyfin); the password and the password inside those URLs stay masked until you click the eye next to them, the copy button always copies the real value, and they are masked again each time the popup opens, the ✎ button edits them, and the 🗑 button removes the account (with confirmation). Adding or editing runs the same checks as the UI (credentials, French lists and video stream). The edit form is also available from **Settings → Devices & services → IPTV → ⋮ → Reconfigure**. The ⟳ button queries every shown server (re-reading the channel / movie / series counts and French lists, otherwise cached for 6 hours) and runs a health check right away. The add, view, edit and remove buttons are shown to Home Assistant administrators only. The card adds, views and edits accounts through admin-only WebSocket commands (`iptv/add_account`, `iptv/edit_account`, `iptv/get_credentials`), so the password never goes through a service call; removing uses the admin-only `iptv.remove_account` service.

### Mini card

`custom:iptv-mini-card` (**IPTV Subscription Mini Card** in the card picker, with a visual editor) shows the same subscriptions on two lines: the TV badge, title and a global status pill (**All active**, **1 expiring**, **1 expired**, **IPTV server unreachable**…), then one chip per provider with its days left. A chip is plain while the subscription is fine, orange when it expires within `warning_days`, red when it is expired, disabled, banned or its credentials are refused; it opens the days left entity (or the status entity when the account is not active).

```yaml
type: custom:iptv-mini-card
```

It takes the options of the full card, plus:

| Option | Required | Default | Description |
|---|---|---|---|
| `zoom` | ❌ | `true` | Detail button (top right): switches to the full card and back. `false` removes it |

In the full view, a click anywhere outside the card also brings back the compact view, unless it lands in a dialog opened from the card (more-info) or one of the card's popups (add, view, edit, remove) is open: close the popup first.

## Screenshots

While subscriptions reload, the card animates: the refresh button spins until the check finishes. It settles to a still card once done.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/refreshing-dark.gif">
  <img alt="refresh animation" src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/refreshing.gif" width="400">
</picture>

<img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/card.png" alt="iptv-card" width="400">

<img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/card-dark.png" alt="iptv-card, dark theme" width="400">

<img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/card-multi.png" alt="iptv-card with two providers" width="400">

<img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/card-multi-dark.png" alt="iptv-card with two providers, dark theme" width="400">

The sidebar entry carries a red badge with the number of failing accounts, like the notifications count — it disappears when every account is healthy:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/sidebar.png" alt="IPTV sidebar entry with the failing-accounts badge" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/sidebar-dark.png" alt="IPTV sidebar entry with the failing-accounts badge, dark theme" width="260"> |

**Sidebar panel**: while the subscriptions are fine, the TV of its top bar plays a live channel (light and dark themes):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel-live-dark.gif">
  <img alt="IPTV sidebar panel banner, the TV playing a live channel" src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel-live.gif" width="600">
</picture>

Its two tabs (light and dark themes) — one subscription expiring and one ended, so the banner shows its red cross and the tiles their messages:

| Subscriptions | Settings |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel.png" alt="IPTV sidebar panel, Subscriptions tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel-settings.png" alt="IPTV sidebar panel, Settings tab" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel-dark.png" alt="IPTV sidebar panel, Subscriptions tab, dark theme" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/panel-settings-dark.png" alt="IPTV sidebar panel, Settings tab, dark theme" width="400"> |

| Mini card | Zoomed in |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/mini.png" alt="iptv-mini-card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/mini-zoom.png" alt="iptv-mini-card zoomed in" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/mini-dark.png" alt="iptv-mini-card, dark theme" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-iptv/main/screenshots/mini-zoom-dark.png" alt="iptv-mini-card zoomed in, dark theme" width="400"> |

## How it works

For **Xtream Codes**, the integration polls the `player_api.php` endpoint for the account info (`user_info`) and the live, VOD and series lists (`get_live_streams`, `get_vod_streams`, `get_series`, fetched in parallel) and keeps only their sizes.

For a **Stalker / Ministra portal**, it performs the STB handshake with the MAC to get a session token, then reads `account_info/get_main_info` for the expiration and `itv` / `vod` / `series` `get_ordered_list` for the catalogue sizes. Only the summary is kept, never the channel lists.

The card is served by the integration at `/iptv/iptv-card.js` and registered in **Settings → Dashboards → Resources** when the integration starts (with YAML-managed resources, it is loaded on every page instead).

### Security notes

- The credentials are stored in Home Assistant's config entries, not in the dashboard configuration, and only administrators can read them back (`iptv.get_credentials` and the card's `iptv/get_credentials` command are admin-only). For an Xtream Codes account their response also carries `m3u_url` (`get.php?…&type=m3u_plus&output=ts`) and `xmltv_url` (`xmltv.php?…`): both contain the password, like the credentials themselves.
- The services `iptv.add_account`, `iptv.edit_account`, `iptv.remove_account` and `iptv.get_credentials` (admin-only) remain available for automations and scripts. **Service call data is stored by the recorder**: Home Assistant fires a `call_service` event with the raw data, so a password given to `iptv.add_account` or `iptv.edit_account` is written to the database (and its backups). Prefer the card, or the integration's **Reconfigure** form, which do not go through a service call. If you do call these services with a password, exclude the event from the recorder:

  ```yaml
  recorder:
    exclude:
      event_types:
        - call_service
  ```
- The reconfigure and re-authentication forms never send the current password to the browser: leave the field blank to keep it. The sidebar panel's commands (`iptv/accounts`, `iptv/update_account`, `iptv/check_account`, `iptv/remove_account`) are admin-only and never return the password either.
- **Download diagnostics** (device or integration page, ⋮ menu) gives the account's settings, last refresh and health check with the server URL, username, password, MAC address, title and the M3U / XMLTV URLs redacted: safe to attach to an issue.
- Error messages (logs, the `error` attribute of the health sensor) give the HTTP status or the error type, never the request URL, which carries the Xtream credentials.
- They are only sent to the Xtream server you configured, as `player_api.php` query parameters (that is how the Xtream API works, so prefer an `https://` URL when your provider offers one).

## Development

```bash
npm install --no-save --no-package-lock acorn@8.19.0
node scripts/build-frontend.mjs   # assembles src/<stem>/ into custom_components/iptv/frontend/<stem>.js
pip install playwright && playwright install chromium
python scripts/screenshots.py   # renders the card and panel PNGs, refreshing(-dark).gif and panel-live(-dark).gif (needs ffmpeg), light and dark, with mock subscriptions
```

The card and the panel are plain JavaScript served by the integration. Their source is split into ES modules under `src/iptv-card/` and `src/iptv-panel/` (entry `index.js`, translations one file per language in `i18n/`); `node scripts/build-frontend.mjs` assembles each into the classic script `custom_components/iptv/frontend/<stem>.js`, which is not committed (the release builds it). The modules share one scope, so top-level names stay unique across them, and a new module must be listed in its `index.js`.

### Releasing

1. Bump the version in `custom_components/iptv/manifest.json`, `VERSION` in `const.py`, `IPTV_CARD_VERSION` in `src/iptv-card/core.js` and `IPTV_PANEL_VERSION` in `src/iptv-panel/version.js`
2. Add a `## <version>` section at the top of [CHANGELOG.md](https://github.com/juju35/ha-iptv/blob/main/CHANGELOG.md)
3. Merge to `main`, then run the **Release** workflow by hand (`gh workflow run release.yml`): it creates the tag and the GitHub release with `iptv.zip` and the changelog section as notes

## Translations

The integration and the card auto-detect the language from your Home Assistant settings. Currently supported:

| Language | Code |
|---|---|
| English | `en` |
| Français | `fr` |
| Deutsch | `de` |
| Español | `es` |
| Italiano | `it` |
| Nederlands | `nl` |
| Português (Portugal); pt-BR uses the European Portuguese texts | `pt`, `pt-BR` |
| Polski | `pl` |
| Română | `ro` |
| Dansk | `da` |
| Svenska | `sv` |
| Български | `bg` |
| Русский | `ru` |
| Українська | `uk` |
| Magyar | `hu` |
| Slovenčina | `sk` |
| Čeština | `cs` |
| Slovenščina | `sl` |
| Latviešu | `lv` |
| Ελληνικά | `el` |
| Српски | `sr` |
| Srpski (latinica) | `sr-Latn` |

Contributions for additional languages are welcome!

## License

[MIT](https://github.com/juju35/ha-iptv/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>
