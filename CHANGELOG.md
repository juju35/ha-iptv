# Changelog

## 3.44.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for the full card and the mini card. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

## 3.43.4 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster. Nothing else changes.

### Fixes
- Stalker: the video stream test tries up to 5 channels (the first of the portal, then the first of a few French genres) instead of only the first one, skips the titles that portals put between channels (`#### NEWS ####`), and fills in the stream number when the portal returns a link without it. A working account is no longer refused or shown as Stream KO for one of these reasons.

## 3.43.3 - 2026-12-30

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends the files of the integration compressed, 110 KB instead of 410 KB

## 3.43.2 - 2026-12-27

### Fixes
- With the classic header (`illustration: false`), a page scrolled to its end no longer moves up when the card is drawn again.
- When a value changes, the card is updated in place instead of being written again: hover, focus, scroll and animations are kept.

## 3.43.1 - 2026-12-26

### Fixes
- The dashboard no longer jumps back up when the card is drawn again.
- The keyboard focus stays on its button when the card is drawn again.

## 3.43.0 - 2026-12-25

### Features
- **Cards**: a round button at the top right of the header opens the panel on Subscriptions. Only the administrators see it, like the panel.

## 3.42.0 - 2026-12-23

### Features
- **Encrypted DNS**: a DNS picker in the panel (**Settings → Network**), and in the add flow for a first account — the network's (default), Cloudflare, Quad9, Google or a custom DNS over HTTPS address — for providers that the internet provider's DNS blocks. Every request of the integration goes through it: account and health checks, catalogue, channel stream test, adding or editing an account. Changing it checks every account again at once; the rest of Home Assistant keeps the network's DNS.

### Fixes
- The forms say that a server in `http://` receives the credentials unencrypted.

## 3.41.0 - 2026-12-22

### Features
- The illustrated header of the cards and of the panel is redrawn as a rooftop, at dusk and at night: the city, a satellite dish and a big screen on the parapet.
- The screen shows a mosaic of live channels while the subscriptions are fine, standby when there is none and a red cross when one is in error; its light and its animations are kept.
- The picture fades in right of the text, whatever the length of the title and the width of the card.

## 3.40.0 - 2026-12-22

### Features
- Add detail to the TV scene in the illustrated header.

## 3.39.1 - 2026-12-13

### Fixes
- **Copy over plain HTTP**: the panel's copy buttons (an account's login and password) failed when Home Assistant is reached over plain HTTP (its LAN address), where the browser has no Clipboard API; they now fall back to a hidden text field, removed at once so a password never stays in the page. The card's copy no longer shows its check mark when nothing was copied.

## 3.39.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:television-play + mdi:playlist-play).

## 3.38.10 - 2026-12-10

### Fixes
- Translations of the card and the panel: a card built before its language file had loaded, and not yet on the page (the masonry view adds its cards one by one, a cached view keeps them detached, the iOS app's cold start), stayed in English. Every element given a config is now redrawn once the file is in, attached or not. A file that fails to load is fetched again after 1, 2, 4, 8 then 16 s, and the language picked in Home Assistant is fetched at once along with the page's.
- Buttons follow the ha-* charter: the card's popup buttons and the panel's buttons (Check now, Save, Create, Remove, Cancel…), filter chips and account settings / delete buttons are outlined on a see-through face instead of a tinted fill; the action of a block with an accent outline and accent text, a removal the same in red, the others neutral; 18 px radius (round icon buttons), 13 px medium text, same height. The card's stat tiles and the panel's overview tiles have a 10 px radius.
- Folded top bar: the tab pills and the round buttons look as in the other ha-* panels — a thin grey outline at rest, the selected tab and the active button outlined in the accent (1.5 px) with the icon in the accent, without a tinted fill.

## 3.38.9 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 3.38.8 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 3.38.7 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 3.38.6 - 2026-11-28

### Fixes
- A repair in **Settings → Repairs** while the Marketplace still holds this repository as the **Dashboard** entry it was before it became an integration — from its files in `www/community/`, or from the Marketplace's records when nothing is left there (an install that failed, or one uninstalled and installed again, which keeps its category). Every install and update of that entry fails with *"The installed content has no iptv.zip"*; the repair says to remove the repository under **Add from link → Added from links** and add it again as an **Integration**.

## 3.38.5 - 2026-11-25

### Fixes
- Adding or editing an account: a server that redirects to another site instead of answering (a DNS blocking page, a wrong URL) now gets its own error, "The server redirects to another site instead of answering (DNS block or wrong URL)", instead of "Cannot reach the server". On a Stalker portal the redirect is kept across the three portal paths tried; on Xtream it is not retried with the other User-Agents (the redirect does not depend on them). A portal moved to another host that still answers JSON keeps working.
- The reason a server is unreachable or redirects is written to the log when an account is added or edited (server `host:port` and the error or the site it redirects to, never the credentials), so a refused add can be explained afterwards.
- Xtream: `Mozilla/5.0`, the User-Agent sent before 3.37.2, is tried first again, then the others. Until one has been accepted, a connection dropped by the provider (server disconnected, reset) also moves on to the next User-Agent; a server that cannot be reached at all (DNS, refused connection) and timeouts are still not retried.

## 3.38.4 - 2026-11-24

### Maintenance
- The frontend source is split into ES modules: `src/iptv-card/` and `src/iptv-panel/` (entry `index.js` in each), cut at their sections, with the translations in one file per language (`i18n/<lang>.js`). `scripts/build-frontend.mjs` assembles them back, in their original order, into the same `iptv-card.js` and `iptv-panel.js` the integration serves; they are no longer committed. The release zip is unchanged.

## 3.38.3 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 3.38.2 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 3.38.1 - 2026-11-21

### Fixes
- Panel: the folded top bar keeps the exact room of the top bar and the tabs after a jump down the page (the tabs already stuck at the top), its round buttons keep their icons, and Home Assistant's menu button in it no longer stands in for the panel's own.

## 3.38.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept.

## 3.37.3 - 2026-11-20

### Fixes
- **Sidebar badge**: once the entity registry is loaded, only the health sensors of the IPTV integration are counted; a sensor of another integration (or one without a unique id) reading "unreachable" no longer shows up as a failing IPTV account.
- **Card popups**: an open popup (edit, add, remove, credentials) closes without doing anything when the card leaves the page (another view, a conditional card hidden).
- **Mini card**: the zoomed view comes back compact when the card leaves the page, and a tap elsewhere on iOS (Safari and the companion app, where a tap on something not clickable sends no click) folds it too.

## 3.37.2 - 2026-11-20

### Fixes
- **Xtream Codes, providers that filter the User-Agent**: when a provider refuses a request (HTTP 403, 461, 512 or an HTML page), the integration now tries other player User-Agents (VLC, Lavf, IPTV Smarters, okhttp, Android, Mozilla) and keeps the first one accepted, instead of showing "server unreachable" while the account is fine. Real outages (HTTP 404, 500, 502, 503, 504) and timeouts are not retried, and once a User-Agent is accepted a non-JSON answer to one action no longer tries the others.

## 3.37.1 - 2026-11-19

### Fixes
- **Panel, aligned with the other ha-* panels**: the name in the top bar at 20 px, as on the ENT ONE, GitHub and Smart Comfort panels; **Hide the top bar** worded as everywhere else — No, For everyone, For non-admins — in every language.

## 3.37.0 - 2026-11-19

### Features
- **Sidebar panel laid out like the ENT ONE panel**: the living-room banner is the panel's top bar, across the page — the TV showing the worst state, the title with its status, how many subscriptions and the next expiration, and Add, Refresh and Devices & services as round buttons in its corner (the blue toolbar is gone). The tabs sit under it, sticky, the active one underlined; Subscriptions shows how many need fixing. *Hide the top bar* hides this banner, the tabs staying.
- **Subscriptions**: a filter by state (All, To fix, Expiring soon, Active) and four tiles over the subscriptions — to fix, next expiration, how many answer (with the mean response time), connections in use; the To fix and expiring tiles filter too.

## 3.36.0 - 2026-11-19

### Features
- **Sidebar panel redesign**, in the style of the card and the other ha-* cards.
  - **Subscriptions**: a living-room banner whose TV shows the worst state (live channel, red cross, standby), with the number of subscriptions, how many are active, expiring or failing, and the next expiration; Add and Refresh as round buttons in its corner. One calm tile per subscription, the failing ones first: a glyph of state on its icon, a coloured state line, Settings and Remove at the top right, a message saying what is wrong (with Check now for that subscription), the connection slots as dots, and when it was last checked.
  - **Settings**: the list is split into General (the Panel entry, which now holds the top bar setting as three choices) and Accounts. An account's page opens on a banner with its state, its server and Check now, then its Credentials, Account and Health check settings as groups of rows.
  - Night pictures with a dark theme; animations stop with reduced motion.
- README: a GIF of the panel's banner (its live TV), light and dark, generated by the screenshots script.

## 3.35.1 - 2026-11-19

### Fixes
- Hidden top bar: no more flash when the panel opens. Saving the setting now updates the panel config right away (open frontends fetch it again), so the bar is hidden from the first render instead of after reading the setting; with **For non-administrators only**, an administrator no longer sees it hidden then shown.

## 3.35.0 - 2026-11-19

### Features
- **Hide the panel's top bar.** New **Panel** section at the top of the Settings tab: **Hide the top bar** for nobody, everyone or non-administrators only. The setting is shared by every user (stored in `.storage/iptv.panel`, read through the new `iptv/panel_settings` command, changed by administrators with `iptv/update_panel_settings`); the tabs then stick to the top of the page and, on a phone, the sidebar menu button moves in front of them.

## 3.34.1 - 2026-11-18

### Fixes
- Illustrated header: `auto` now follows the Home Assistant theme alone — a light theme keeps the day picture after sunset, a dark theme still shows the night one.

## 3.34.0 - 2026-11-17

### Features
- **Illustrated header on the IPTV card and mini card.** A 90 px banner with a wall-mounted TV over its cabinet, standing on a parquet strip: the TV shows a live channel while the subscriptions are fine (or expiring soon), a red cross when one is unreachable, expired or refused, and a dark screen with its standby light when there is none. The round icon keeps the state colour (green, orange, red, grey when idle). The picture switches to night with `sun.sun` or with the dark theme, forced with `illustration_theme: day | night`; `illustration: false` keeps the classic header. Animations stop with reduced motion. Both visual editors expose the two new options.
- **Status pill and header buttons.** On the illustrated header the status pill (a dot and its label in the state colour) follows the title only when the whole title and its whole label fit on that row (measured, in every language), else it takes a line of its own under the other pills (which then keep one line), and keeps its dot alone when its label does not fit there or above the floor, and on cards of 200 px or less; the full card with several subscriptions shows the summary pill on the classic header too, where the same measure puts it under the whole title rather than cut either. The add, refresh and expand / collapse buttons are 24 px frosted round buttons on one line in the banner's top-right corner, the TV standing under them.
- Night picture with the dark theme even while the sun is up.

## 3.33.1 - 2026-11-15

### Maintenance
- Added a README screenshot of the sidebar entry with its failing-accounts badge (light and dark), generated by the screenshots script.

## 3.33.0 - 2026-11-15

### Features
- **A count of the failing accounts on the sidebar.** The IPTV item in the sidebar now carries a red badge with the number of accounts whose health check is failing (unreachable, authentication failed or stream KO; a slow "degraded" account still works, so it does not count), like the notifications count. It disappears when every account is healthy, and is read from the accounts' health sensors for every administrator, even with the panel closed.

## 3.32.0 - 2026-11-12

### Features
- `show_title` option (also in the visual editor) hides the card's title (full and mini cards), for a card placed under a section heading of its own (asked in juju35/ha-vehicle-card#72).

## 3.31.0 - 2026-11-10

### Improvements
- Panel, **Settings** tab: one account at a time. The accounts are listed on the left (type, login, a dot for their state, a • while one has unsaved changes), the chosen one on the right; on a phone, the list then the account, with **All accounts** to go back.
- **Edit credentials** moves to the Settings tab, in place in the account's credentials; on the Subscriptions tab, each card's **Settings** button opens its account there. The two tabs no longer repeat the same cards: Subscriptions shows the state of the subscriptions, Settings sets up one account.

## 3.30.0 - 2026-11-10

### Improvements
- Panel, **Subscriptions** tab: drawn by the panel itself instead of embedding the card, so it shows at the first opening. One card per subscription — state, expiration with the days left and how much of the subscription is left, channels, movies, series, connections, health check, French lists, trial — with **Add account**, **Edit credentials** and **Remove account** in place and **Refresh**; in a grid on a wide screen, one under the other on a phone.
- Panel shown at once: the release keeps its languages in the panel file instead of a separate file to wait for.

## 3.29.5 - 2026-11-10

### Fixes
- Panel empty on its first opening (fine when coming back to it): in the release, the panel is only defined once the page's language file has loaded, and Home Assistant had already handed it the connection, the address and the layout by then; they were lost and nothing was drawn. They are now taken up when the panel is defined.

## 3.29.4 - 2026-11-10

### Performance
- Panel opens faster: the account list loads alongside the card instead of after it.

## 3.29.3 - 2026-11-09

### Improvements
- Panel: while the accounts load, *Loading…*; if they can't be listed, the error with a **Retry** button (tried again on its own meanwhile) instead of *No account*.

## 3.29.2 - 2026-11-09

### Fixes
- Panel sometimes empty when opened: a load that failed (Home Assistant still starting after a restart or an update, the connection coming back after the app resumed) left the account list empty until the page was reloaded. It is now tried again after 2 s, 5 s, 15 s, then every 30 s while the panel is shown, and again as soon as the connection is back.

## 3.29.1 - 2026-11-09

### Maintenance
- No code change: released again to check the installation from the Marketplace.

## 3.29.0 - 2026-11-09

### Features
- **Calendar** per account (`calendar.<account>_expiration`): the expiration day as an all-day event (*provider expires*, in Home Assistant's language), in the Home Assistant calendar and calendar cards, and for calendar triggers (a reminder a week before with an `offset`). None for an unlimited account.

## 3.28.0 - 2026-11-09

### Performance
- **Translations load on demand**: in the release zip, the frontend files keep English only (`iptv-card.js` 129 KB → 69 KB, `iptv-panel.js` 68 KB → 38 KB) and each other language is its own `<file>.i18n.<lang>.js` file next to them, fetched the first time a card or the panel needs it. Home Assistant loads the card on every dashboard, so each page used to download and parse all 22 languages to use one. The cards and panel are defined once the page's language has arrived (a few milliseconds), so they render translated from the start.

### Maintenance
- The Marketplace now installs the release zip (`zip_release`), like the other ha-* integrations: the split files are only in it.
- The repository keeps every language in the sources: the release runs `scripts/split-frontend.mjs` before building the zip, and the Validate workflow checks the split on a copy (every table is rebuilt from the split files and compared).

## 3.27.0 - 2026-11-08

### What's new
- **Sidebar panel in tabs**: **Subscriptions** (the card) and **Settings** (one block per account) under the toolbar, instead of two columns, laid out like Smart Comfort's and Battery Monitor's panels; each tab has its own address (`/iptv-config/settings`), so a reload or a link comes back to it, and the arrow keys move between tabs.

## 3.26.0 - 2026-11-08

### What's new
- **Remove an account that never started**: the sidebar panel now shows a **Remove** button, with a confirmation at the top of the account, for an account whose setup never finished (no device, so the card cannot list it); it uses the new admin-only `iptv/remove_account` command.

### Fixes
- Adding an account that is already configured (same URL and username, or same MAC address), from the integration page or the card, no longer stops with "already configured": the credentials are checked, then the existing account takes them (a new password, for example) and is reloaded, keeping its name and its "added" date.
- An expired subscription whose login is then refused by the server is still reported as expired: `iptv_expired` is fired and the expiration notification stays, instead of disappearing.
- Removing an account no longer risks keeping the card resource when it was the last account, whatever the Home Assistant version.

## 3.25.0 - 2026-11-07

### What's new
- **Expiration events**: `iptv_expiring` is fired when a subscription enters the notification window and `iptv_expired` when it expires, with `entry_id`, `name`, `days_left` and `exp_date`, for automations (see the README).

### Security
- The 👁 popup of the card now masks the password and the password inside the M3U / XMLTV URLs until you click the eye next to them; copy always takes the real value, and the popup opens masked again every time.

## 3.24.0 - 2026-11-07

### What's new
- **Diagnostics**: each account can now be downloaded as diagnostics (device or integration page, ⋮ → **Download diagnostics**), with its settings, last refresh and health check; the server URL, username, password, MAC address, title and playlist / guide URLs are redacted.

## 3.23.0 - 2026-11-07

### What's new
- **Playlist and guide URLs**: for an Xtream Codes account, the 👁 popup of the card now also shows the **M3U playlist** and the **EPG guide (XMLTV)** URLs, each with its copy button, ready to paste into VLC, TiviMate or Jellyfin. `iptv.get_credentials` and the `iptv/get_credentials` command (admin-only) return them as `m3u_url` and `xmltv_url`. Translated in every language of the card.

## 3.22.8 - 2026-11-04

### Documentation
- README: images and links use absolute URLs, so the screenshots, icons, badges and links display in HACS (relative paths broke there).
- README: screenshots get a display size, so cards no longer show oversized in HACS and on GitHub.

## 3.22.7 - 2026-11-04

### Changes
- Added Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian and Greek translations: integration (`ro`, `da`, `sv`, `bg`, `ru`, `uk`, `hu`, `sk`, `cs`, `sl`, `lv`, `el`), card, sidebar panel and notifications; the card editor offers **Română**, **Dansk**, **Svenska**, **Български**, **Русский**, **Українська**, **Magyar**, **Slovenčina**, **Čeština**, **Slovenščina**, **Latviešu** and **Ελληνικά**.

## 3.22.6 - 2026-11-02

### Fixes
- Mini card: the header badge keeps its full size (40 px) in the compact view, like the full card.

## 3.22.5 - 2026-11-01

### Fixes
- Card: in the Sections view, a new card now takes the full width of the section (12 columns, 6 at least) and the mini card half of it (6 columns), instead of 6 columns (4 at least), where the title disappeared and the figures were cut ("9…", "5…").
- Card: on a narrow card the title always keeps a few characters and every button stays inside the card; the status pill keeps its whole label ("Ready" was cut to "Re…" at 320 px) and is only truncated when the room really runs out (its label stays in the tooltip). The figure tiles drop their icon, then go two per row, instead of cutting 5-digit numbers; in a card with several subscriptions, the pills go under the subscription name instead of cutting it.
- Card: at phone width (6 columns of a section, about 160 to 180 px), the title and its status pill get a line of their own under the logo and buttons, the last check and its buttons wrap instead of pushing the remove button out of the card, and the mini card hides its logo and truncates a long subscription name rather than cut its chip at the card's edge.
- Card: in a layout card, a button card or any container that sizes the card from its content (inline-block, grid `auto` column), the card no longer collapses to about 24 px wide; in a two-column grid it still shrinks to its column without spilling over.
- Card: when the card moves the focus (into a popup, around it with Tab, or back to the detail button), the page no longer scrolls.
- Card: the add, edit, view and remove popups no longer spill over the next card: the card grows to hold the popup while it is open, so a click outside the popup always closes it.
- Card: the popups are dialogs for the keyboard and screen readers: the focus moves into the popup (first field, first copy button, or **Cancel** when removing an account), Tab stays inside it, Escape closes it, and the focus then returns to the button that opened it.
- Card: the view, edit and remove buttons are 24 px, easier to hit on a phone.
- Sidebar panel: on a phone, the credential labels only take their own width, so a MAC address is shown in full.
- Serbian: the "Unknown" subscription status now agrees with "pretplata" (Непозната / Nepoznata), like the other statuses.

### Maintenance
- README screenshots are rewritten whenever any of their pixels changed (a figure, an icon, a shade of colour), and only then, not on every screenshots run. The refresh GIF is now rendered deterministically: its spinner, inside the card's shadow root, was not paused and turned at random from one frame to the next.

## 3.22.4 - 2026-11-01

### Changes
- Added Italian, Dutch, European Portuguese and Polish translations: integration (`it`, `nl`, `pt`, `pl`), card, sidebar panel and notifications; the card editor offers **Italiano**, **Nederlands**, **Português (Portugal)** and **Polski**. Brazilian Portuguese (`pt-BR`) uses the European Portuguese texts (the integration ships `pt-BR.json`, a copy of `pt.json`).

### Fixes
- Sidebar panel: a Home Assistant language without a table (e.g. `ja`) now resolves to English, like the card and the notifications.

## 3.22.3 - 2026-11-01

### Changes
- Added Serbian (Cyrillic and Latin) translations: integration (`sr`, `sr-Latn`), card, sidebar panel and notifications. With Home Assistant in `sr-Latn`, the card, the panel and the notifications pick the Latin script; the card editor offers **Српски** and **Srpski (latinica)**.

## 3.22.2

### Fixes
- Sidebar panel: typing in an account's settings no longer loses the focus (and the following keystrokes) when another account changes state, for example while Home Assistant retries an unreachable server, or during **Save** / **Check now** on another account; the caret stays where it was, and a focused **Check now** button gets the focus back when the check is over.
- Sidebar panel: the bundled card now switches language with Home Assistant, like the rest of the panel, instead of keeping the language it opened with.
- Card: the chips, days left and expiration figures that open an entity can be reached with Tab and opened with Enter or Space, and keep the focus when the card refreshes.
- Card and panel: text in a state colour (status chips, days left, error messages, account state, save and check messages) is darkened in light themes and lightened in dark themes to stay readable (at least 4.5:1); icons and backgrounds keep the state colour.
- Card: with "reduce motion" turned on in the system, the refresh icon no longer spins (it is dimmed while refreshing) and the expiration bar no longer slides.

### Maintenance
- The README refresh GIF is only rewritten when the animation really changed, not on every screenshots run; the Ruff and Biome versions used by the CI are read from `.pre-commit-config.yaml`.

## 3.22.1

### Fixes
- Sidebar panel: a password shown with the eye button is hidden again when the account's credentials change elsewhere (card edit button, `iptv.add_account`, Reconfigure), so the panel no longer shows or copies the old password.
- Sidebar panel: a settings form now follows options changed elsewhere (Configure, another administrator) for the fields you have not edited; **Save** no longer turns on by itself and only sends back the values you changed, instead of reverting the others.

## 3.22.0

### Changes
- Sidebar panel: each account shows its username (or MAC address) and, for Xtream accounts, its password, masked until the eye button is clicked; both can be copied. The password is fetched on demand through the admin-only `iptv/get_credentials` command and kept in the page's memory only while shown (never in `iptv/accounts`).

## 3.21.0

### Changes
- Sidebar panel **IPTV** (administrators only, `/iptv-config`): the subscriptions with the bundled card (add, view, edit, remove) and, for each account, a settings form (name, refresh interval, notification before expiration, health check interval, stream test) with a **Check now** action that refreshes the subscription and runs a health check. English, French, German and Spanish.
- New admin-only WebSocket commands `iptv/accounts`, `iptv/update_account` and `iptv/check_account` behind the panel; none of them returns a password.

### Maintenance
- The option limits are shared constants used by both the options flow and the panel; the Release workflow also checks the panel version.

## 3.20.2

### Fixes
- The card is added back to the dashboard resources when an account is added after the last one was removed, without restarting Home Assistant (dashboards showed "Custom element doesn't exist: iptv-card" until the next restart).

## 3.20.1

### Fixes
- Stalker: the `trial` binary sensor now stays `unknown` (the portal does not report it) instead of showing `off`.
- The card's ⟳ button also re-reads the Xtream channel / movie / series counts and French lists, which are otherwise cached for 6 hours.
- German and Spanish: the expiration notification and the connection details sent after adding an account are now translated, with local date formats (they were sent in English).
- `iptv.add_account`: the `provider` field only accepts `xtream` or `stalker`; any other value is refused instead of creating an Xtream account with an invalid provider.
- Card: a failed refresh (connection lost, server error) is caught and shown in the ⟳ button tooltip; an unexpected error reason (e.g. two accounts added at once) shows the generic error message instead of a raw key.
- Spanish: "Recorder" kept as the integration name in the service descriptions, and the unknown status agrees with *suscripción* ("Desconocida").
- Spanish: the health sensor is named "Estado del servidor" instead of "Salud" (entity IDs are generated from the English name and do not change).

### Maintenance
- Screenshots workflow: fork-safe checkout, Playwright pinned to 1.64.1, retried Chromium download, explicit failure after three failed apt attempts, and runs when the workflow itself changes.
- Screenshots workflow: after pushing refreshed screenshots, it re-runs Lint, Validate and HACS on the PR branch through `workflow_dispatch` (a push made with `GITHUB_TOKEN` does not trigger `pull_request` workflows); Lint can now be run manually.
- README: refresh button behaviour and the mini card's "IPTV server unreachable" pill label.

## 3.20.0

### Changes
- German and Spanish translations: the integration (config flow, options, entities, services) and the card (including the mini card and its visual editor, whose language selector now offers Deutsch and Español).

## 3.19.0

### Changes
- `days_left` sensor: `state_class: measurement`, so Home Assistant keeps long-term statistics for the days left on each subscription.
- Xtream: the catalogue counters (channels, films, series and their categories) are refreshed at most every 6 hours instead of on every refresh, which avoids downloading several MB each time; the account info is still read on every refresh, and an unreadable catalogue keeps the last values and retries.
- Stalker: the STB cookie uses the Home Assistant time zone (Europe/Paris as a fallback).

### Fixes
- Xtream: an unexpected answer (a proxy or captive portal returning unrelated JSON) is now a temporary error instead of an authentication failure, so it no longer starts a reauthentication flow or shows `invalid_auth`.
- Stalker: the session token and MAC cookie are only sent to the stream probe when the stream is on the portal host, never to a third-party CDN.
- Health: an authentication error or a failed refresh resets `stream_ok` / `stream_channel`, so the sensor no longer shows `unreachable` with a stale `stream_ok: true`.
- Migration: a legacy `iptv_xtream` snapshot is cleared when the import is aborted instead of staying in memory.
- Card: the add and refresh button titles are escaped like the other titles, and the credentials popup no longer writes the password into the copy button's attribute.

### Maintenance
- README: refresh animation GIF and dark-theme screenshot of the full card.
- Screenshots workflow: hardened apt handling, only pushes on pull requests from this repository, manual runs upload the screenshots as an artifact.

## 3.18.0

### Fixes
- Card: `iptvEsc` now also escapes the apostrophe (`'` → `&#39;`), aligning it with standard HTML escaping. Values that may come from the provider (test channel name, device name, displayed URL or credentials) are interpolated inside double-quoted attributes, so there is no visible rendering change; this removes any residual risk should an attribute ever be delimited by apostrophes.

## 3.17.0
### Changes
- Card and mini card: the header shows a TV icon in a round badge, green, orange or red after the worst state of the subscriptions shown, instead of the integration logo, like the other cards.
- Mini card: the title uses the full card's size (16 px, line height 1.25) instead of 14 px; a long title still ends with an ellipsis.
- Card with one subscription: the status pill (Active, Expired…) sits in the header row, right of the title and before the + and refresh buttons; the trial, French flag and health pills stay under the title.
- Card with one subscription: the status pill is centred on the title line instead of the whole title block, so it stays level with the title when the French flag and health pills sit under it.
- Add, edit and remove popups: the Save / Create and Delete buttons are tinted with the primary or error colour instead of filled.
- Card and mini card: 12 px around the content (was 8 px at the top and 10 px on the sides) and 8 px between the header and the body; the mini card badge sits at the top, 12 px from the edges.

## 3.16.0

### Changes
- New mini card, `custom:iptv-mini-card`, served by the integration with the full card: the logo, title and a global status pill (all active, expiring, expired, unavailable) on one line, then one chip per provider with its days left, orange when it expires within `warning_days` and red when it is expired or in error. A chip opens its entity.
- Its detail button (top right, `zoom: false` removes it) switches it to the full card and back; a click elsewhere on the page brings back the compact view, except in a dialog opened from the card or while one of its popups is open. Visual editor with the full card's fields and the detail button.
- Each card is registered on its own, so a page that still runs an older copy of the card file gets the mini card too.

### Maintenance
- Screenshots of the mini card (light and dark, compact and zoomed in); test that the served file defines both cards.

## 3.15.1

### Fixes
- On Home Assistant 2025.6 to 2026.1, the card is added to the dashboard resources again instead of being loaded as an extra script on every page.

### Maintenance
- New tests for the dashboard resource; the duplication check runs on Node 22.

## 3.15.0

### Changes
- Compatible with Home Assistant 2026.8 and later (2026.10 included): the account device is looked up with the new device registry API, which gives a device a single config entry. Home Assistant 2025.6 is still supported.
- The card adds, shows and edits accounts through admin-only WebSocket commands instead of the `iptv.add_account`, `iptv.edit_account` and `iptv.get_credentials` actions, so the password never shows up in a `call_service` event, and so in the recorder database, any more.
- The `iptv.add_account` and `iptv.edit_account` actions stay available for automations, but Home Assistant stores their data, password included, in the database: their descriptions and the README now say so, recommend the card or **Reconfigure** instead, and show how to exclude `call_service` events from the recorder.
- The reconfigure and re-authentication forms no longer send the current password to the browser. For Xtream, leave the password blank to keep the current one.
- Renaming the account renames its device and its expiration notification right away, without reloading it.
- Stalker: the health check skips the video stream test while a refresh is using the portal session, since Stalker portals do not report their connection slots.
- The URL field of the reconfigure and re-authentication forms is labelled "Server or portal URL", which also fits Stalker accounts.

### Fixes
- Stalker: the health check measures the server's own response time, so waiting for a running refresh no longer shows the account as slow, and checks no longer pile up when the portal is unreachable.
- Xtream: a username or password with special characters (`#`, `?`, `/`, `%`, spaces) no longer breaks the video stream test.
- Reconfigure and re-authentication reload the account without the Home Assistant deprecation warning reported since 2026.10.

### Maintenance
- Tests run on Home Assistant 2026.10 and on the minimum version (2025.6), and fail on any deprecated Home Assistant call; new tests for the fixes.

## 3.14.0

### Changes
- Requires Home Assistant 2025.6 or newer (was 2025.2).
- Account management is reserved to administrators: the `get_credentials`, `add_account`, `edit_account` and `remove_account` actions refuse other users, and the card shows the add, view, edit and remove buttons only to administrators.
- The optional **Send the connection details to** notification never contains the password any more: it keeps the provider, server, username or MAC address, expiration and French counts.
- When the server refuses the credentials, Home Assistant also offers to re-authenticate the account in **Settings → Devices & services**.
- The health check no longer opens a stream when every connection slot of the account is in use, so it no longer reports a false `stream_ko` or kicks the viewer off.
- The add step is titled "Xtream Codes" instead of "IPTV Codes".

### Fixes
- The password no longer shows up in error messages, logs or the `error` attribute of the health sensor when the server answers with an error (HTTP 401, 500…): only the HTTP status or the error type is kept.
- Stalker: a phone number in the `phone` field is no longer read as an expiration date, which showed the account as expired.
- Stalker: a timeout or server error no longer counts as refused credentials, and the refresh and the health check no longer replace each other's token.
- Reconfigure, the same-server update and editing an account reload it once instead of twice (one catalogue download and stream probe less).
- Reconfigure updates the account's unique id and refuses an account that is already configured.
- A server URL with an invalid port gives "cannot connect" instead of an unknown error.
- Card: editing an account that cannot be read shows the error instead of an empty form.
- The `iptv_xtream` migration no longer logs a title that could contain the username.

### Maintenance
- Test suite (pytest) with a test job in CI.
- CI hardening: actions pinned by commit SHA, read-only token, Dependabot for actions, duplication check with PR annotations.

## 3.13.7

### Changes
- Entity and service icons declared in `icons.json`, like the other ha-* integrations: the status and health sensors change icon with their state (expired, banned, unreachable…).
- The card shows a live preview in the card picker.

### Maintenance
- Same `.gitignore` as the other ha-* integrations.

## 3.13.6

### Changes
- Card: expiration date in 14 px, the value size of the other ha-* cards.

### Maintenance
- Removed `strings.json`, a copy of `translations/en.json` that Home Assistant does not read for custom integrations.
- Added `AGENT.md`, like the other ha-* integrations.

## 3.13.5

### Changes
- Popup titles in medium weight, like the rest of the card.

## 3.13.4

### Fixes
- Card popups (add, view, edit, delete) sit at the top of the card instead of its vertical middle, so they stay in view without scrolling when the subscriptions list is long.
- The popup backdrop now covers the card itself (the card is its positioning context), with its rounded corners, instead of whatever positioned element wrapped it.

## 3.13.3

### Maintenance
- Tooling only, no functional change: ruff/Biome/pre-commit, a Lint CI with duplication and dead-code checks, and internal modernizations.

## 3.13.2

### Maintenance
- Internal clean-up, no functional change: the shared add/edit checks (French lists, stream, catalogue counts) are factored into `validate_catalogue` instead of being duplicated in the config flow and the services; the card de-duplicates its HTML escaping, service calls and popup creation into helpers.

## 3.13.1

### Fixes
- When a provider has no connection limit, the connections tile is hidden instead of showing "—"; the grid keeps its fourth column empty so the tiles stay aligned with the other subscriptions.

## 3.13.0

### What's new
- Adding or editing an account also checks that the channel / movie / series counts look like a real catalogue; an empty provider is refused (`empty_catalogue`).
- New 👁 button on each subscription: a popup shows the server URL and username / password (or MAC) with a copy-to-clipboard button for each value. Backed by the `iptv.get_credentials` service.

### Changes
- More space between the view / edit / delete buttons on each subscription.

## 3.12.0

### What's new
- Manage accounts straight from the card: the **+** button in the header adds a new account (provider type, then credentials or MAC), the 🗑 button on each subscription removes it after a confirmation. Adding runs the same checks as the UI (credentials, French lists, video stream).
- New `iptv.add_account` and `iptv.remove_account` services behind these buttons (alongside `iptv.edit_account`).

## 3.11.0

### What's new
- Edit an account's credentials or MAC address from the card: the ✎ button on each subscription opens a popup with the server URL and username / password (or MAC) pre-filled (never the password). Saving runs the same checks as adding an account — credentials, French lists and video stream — and refuses the change if any fails. New `iptv.edit_account` service backs it.
- The native **Reconfigure** flow (Settings → Devices & services) now runs those same checks too.

## 3.10.0

### What's new
- Video stream check: the health check can open a real channel briefly to confirm it plays (Xtream and Stalker). On failure the health sensor reports `stream_ko` and the card pill turns red. The health sensor gains `stream_ok` and `stream_channel` attributes.
- Adding an account is refused when the test channel's video stream does not play.
- New **Test a channel's video stream** option (Configure, on by default) to enable or disable the periodic stream check per account. Opening a stream uses one of the account's connection slots, so disable it on accounts limited to a single connection if it interferes.

## 3.9.0

### Fixes
- The card no longer reserves empty space beneath it: its grid height follows the content (`rows: auto`) instead of a fixed estimate that was too large for the compact layout.

### Changes
- Slightly tighter layout (smaller paddings and tiles), for a shorter card.

## 3.8.0

### Changes
- More compact card: expiration date and days left share one line, the four tiles (channels, movies, series, connections) are a single row of icon + number with the label kept as a tooltip, and paddings are tighter. About 25 % shorter with two subscriptions; the last health check stays visible.

## 3.7.0

### Fixes
- The card no longer ends up empty when its configured `device` / `devices` no longer exist (e.g. after removing and re-adding an account, which changes the device id): it falls back to showing every subscription. A configuration that still matches at least one subscription is left untouched.

## 3.6.0

### What's new
- The date and time of the action are stored when an account is added (`added_at`) and each time its credentials change — same-server update or reconfigure (`updated_at`). Two diagnostic timestamp sensors expose them: `sensor.<account>_added` and `sensor.<account>_updated`.
- New `sensor.<account>_last_check` (timestamp) with the moment of the last health check, also shown on the card under each subscription.

## 3.5.0

### Changes
- An account is now named after its server (the host of the URL, e.g. `myserver.com`) instead of `<username> @ <server>`. Accounts added earlier are renamed on upgrade, unless you had renamed them yourself; the device name drives the card section titles.

## 3.4.0

### What's new
- Optional **Send the connection details to** field in the add form (Xtream and Stalker): the chosen notify service receives the provider, server URL, username / password or MAC address, expiration and French category counts once the account is added, or when an existing account on the same server takes the new credentials. Not stored; a failing or missing service never blocks the account.

## 3.3.0

### What's new
- French lists check: on each refresh the live, VOD and series categories are read and those that look French are counted, by marker (`FR`, `FRANCE`, `VF`, `VOSTFR`, 🇫🇷…) or as a category well known in French lists (TF1, M6, Canal+, Ciné+, Arte, BFM, Ligue 1…, Séries, Cinéma, Dessins animés…). New `binary_sensor.<account>_french_lists` with the counts per kind and a few examples.
- Adding an account is refused when the provider has no French list, or when its categories cannot be read.
- The card shows a French flag pill per subscription: **FR** (green) or **No FR** (red).

## 3.2.0

### What's new
- Health check per account: every 5 minutes (**Configure → Health check interval**), only the account info is requested and its response time measured. New `sensor.<account>_health` (`ok`, `degraded` above 3 s, `auth_failed`, `unreachable`) with `response_time_ms`, `last_check` and `error` attributes, and `sensor.<account>_response_time` (diagnostic).
- The health sensor stays available when the server is down, and a check that finds the server back refreshes the account data right away.
- The card shows a health pill next to the status (Online · response time, Slow, Unreachable); ⟳ also runs a health check.

## 3.1.0

### What's new
- Adding an account on a server that is already configured (same host and port) no longer creates a second account: once the new credentials are checked, they replace those of the existing account if the new one is valid longer (later expiration, unlimited, or the existing one no longer works). Same device and entities; a renamed title is kept. Otherwise nothing changes.

## 3.0.0

### Breaking changes
- The integration is renamed from **IPTV Xtream** (`iptv_xtream`) to **IPTV** (`iptv`): it handles Xtream Codes and Stalker portals. The card is now served at `/iptv/iptv-card.js` and the release asset is `iptv.zip`.

### What's new
- Migration from `iptv_xtream`: **Add integration → IPTV** moves the existing accounts (data, options, title) and keeps their entity ids, entity names and icons, device name and area. Old device ids are replaced by the new ones in UI-managed dashboards, and the old card resource and notifications are removed.
- Stalker devices show "Stalker portal" as manufacturer instead of "Xtream Codes".

## 2.5.0

### What's new
- Persistent notification when a subscription expires within a configurable number of days (**Configure → Notify before expiration**, 7 by default, `0` to disable), one per account.
- The notification is refreshed once a day while in that window, also reports an expired subscription, and is dismissed when the subscription is renewed or the account is removed.

## 2.4.1

### Fixes
- Stalker accounts show the expiration bar again. Without a start date, the card assumes the shortest usual subscription length (1, 3, 6 or 12 months, then whole years) that covers the days left.

## 2.4.0

### What's new
- **Stalker / Ministra portals** are supported alongside Xtream Codes: add an account with a portal URL and a MAC address. The provider type is chosen when adding the integration.
- The portal path (`/portal.php`, `/stalker_portal/server/load.php`, `/c/portal.php`) is detected automatically via the STB handshake.
- Stalker accounts expose status, expiration, days left and the live / VOD / series counts; the start date, connections and trial flag are not provided by the protocol and show as `—`.

### Changes
- Config flow starts with a provider menu (Xtream Codes / Stalker). Existing Xtream accounts are untouched and keep working.
- Screenshot mock data is fully anonymised; the multi-provider screenshot now shows a Stalker account next to an Xtream one.

## 2.3.0

### What's new
- The card shows several subscriptions: one section per provider, named after its device, with its own status pills, expiration and tiles.
- New `devices` option (multiple device picker in the visual editor) to choose which subscriptions to show and in which order; without it, every IPTV Xtream subscription is shown.
- The ⟳ button refreshes every shown subscription; the default title becomes "IPTV subscriptions" when there are several.

### Changes
- A card without `device` used to show only the first subscription found: it now shows all of them. The `device` option is still read when `devices` is not set; with a single subscription the card looks the same as before.

## 2.2.1

### Fixes
- The card header shows the integration logo instead of a generic icon; the integration serves it at `/iptv_xtream/logo.png`.

## 2.2.0

### Changes
- More compact layout with the same information, like the other ha-* cards: 12 px card padding, 36 px header icon, 16 px name and 12 px subtitle, 11 px pills, tighter tiles and sections.
- The four tiles (channels, movies, series, connections) on one row instead of two, figure next to the icon and label underneath; 4 px expiration bar.

## 2.1.1

### Maintenance
- CHANGELOG headings use the same plain English set as the other ha-* repositories.

## 2.1.0

### What's new
- Header shared with the other cards: 40 px icon tinted by the subscription status, 18 px name, status and trial as pills under the name.
- Colours follow the theme (`success`, `warning`, `error`) with Home Assistant's defaults as fallback, tints with `color-mix`.
- Tiles, labels and numbers use the same sizes as the other cards; sections view support (`getGridOptions`).

### Maintenance
- Pushing a new version to `main` publishes the release with `iptv_xtream.zip`; release notes can be rewritten with the **Update release notes** workflow.
- Merged branches are deleted by the **Clean up branches** workflow.
- README follows the same plan as the other repositories.

## 2.0.3

### Maintenance
- Python bytecode (`__pycache__`) is no longer shipped with the integration.
- `python scripts/screenshots.py` renders the README screenshot with a mock subscription.

## 2.0.2

### Fixes
- The card is now added to **Settings → Dashboards → Resources** when the integration is set up (and kept up to date on upgrades), so it shows up in the card picker without adding anything by hand. It is removed with the last account. Dashboards whose resources are managed in YAML still get the card loaded on every page.

## 2.0.1

### Fixes
- Clicking an item of the card (status, expiration, channels, movies, series, connections) now opens the details of the matching entity, with its history.

## 2.0.0

**IPTV Xtream is now a real Home Assistant integration.** The `shell_command` is gone: Home Assistant queries your Xtream server itself, and the card is installed with the integration.

### Breaking changes
- The repository is now a HACS **Integration** (it was a Dashboard plugin) and was renamed from `ha-iptv-card` to `ha-iptv`.
- The card no longer takes `url`, `username`, `password`, `refresh_interval` or `service`: it reads the entities of the integration.
- `shell_command.iptv_xtream` is no longer used.

### What's new
- **Setup from the UI**: Settings → Devices & services → Add integration → IPTV Xtream. The credentials are checked before the account is added, and can be changed later with *Reconfigure*.
- **One device per account** with sensors you can use in automations: status, expiration, days left, live channels, movies, series, active and max connections, subscription start and trial.
- **Refresh interval** set in the integration options (60 minutes by default, minimum 5).
- **Card bundled and loaded automatically**: no dashboard resource to add. With one account, `type: custom:iptv-card` is enough; with several, pick the account in the visual editor.
- The ⟳ button of the card asks the integration to query the server right away.
- The password is no longer stored in the dashboard configuration.
- English and French translations for the integration and its entities.

### Upgrading from 1.x
1. In HACS, remove the **IPTV Subscription Card** and the old `https://github.com/juju35/ha-iptv-card` custom repository, and the old card resource in Settings → Dashboards → Resources if it is still listed.
2. Add `https://github.com/juju35/ha-iptv` as an **Integration** custom repository, install **IPTV Xtream** and restart Home Assistant.
3. Add your account in Settings → Devices & services.
4. Remove `iptv_xtream:` from `shell_command:` in `configuration.yaml`.
5. In your cards, remove `url`, `username`, `password`, `refresh_interval` and `service`.

Requires Home Assistant 2025.2 or newer.

## 1.1.0

- Movie (VOD) and series counts next to live channels.

## 1.0.0

- First release: Lovelace card showing the status, expiration and live channel count of an Xtream Codes subscription, through `shell_command.iptv_xtream`.
