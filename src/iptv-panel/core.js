import { IptvPanelI18n } from "./i18n/iptvpaneli18n.js";

// Same limits as the options flow (const.py)
export var IPTV_PANEL_LIMITS = {
  scan_interval: [5, 1440],
  notify_days: [0, 60],
  health_interval: [1, 60],
};

export var IPTV_PANEL_TABS = ['accounts', 'settings'];
// Who the top bar is hidden for (iptv/panel_settings): nobody, everyone, non-administrators only
export var IPTV_PANEL_HIDE_TOOLBAR = ['off', 'all', 'non_admin'];
// The Panel entry of the Settings list (its own settings), beside the accounts
export var IPTV_PANEL_GENERAL = '__panel__';
// The Network entry of the Settings list, and the resolvers it offers (iptv/dns_settings)
export var IPTV_PANEL_NETWORK = '__network__';
export var IPTV_PANEL_DNS = ['system', 'cloudflare', 'quad9', 'google', 'custom'];
// Resolver names, the same in every language; the others are translated (dns_system, dns_custom)
export var IPTV_PANEL_DNS_NAMES = { cloudflare: 'Cloudflare (1.1.1.1)', quad9: 'Quad9 (9.9.9.9)', google: 'Google (8.8.8.8)' };
// Days left under which an active subscription is shown as expiring
export var IPTV_PANEL_WARNING_DAYS = 7;

// The subscriptions: the iptv entities of each device, by translation key, sorted by device name
export function iptvPanelSubscriptions(hass) {
  var byDevice = {};
  Object.values(hass?.entities || {}).forEach((entry) => {
    if (entry?.platform !== 'iptv' || !entry.translation_key || !entry.device_id) return;
    (byDevice[entry.device_id] ||= {})[entry.translation_key] = entry.entity_id;
  });
  return Object.entries(byDevice)
    .map(([device, ids]) => {
      var dev = hass?.devices?.[device];
      return { device, ids, name: dev?.name_by_user || dev?.name || '' };
    })
    .sort((a, b) => a.name.localeCompare(b.name));
}

// What a subscription looks like now, from its entity states; null without a status entity
export function iptvPanelSummary(hass, ids, now = Date.now()) {
  var states = hass?.states || {};
  var status = states[ids.status];
  if (!status) return null;
  if (status.state === 'unavailable') return { tone: 'bad', unavailable: true };
  var value = (key) => {
    var st = ids[key] && states[ids[key]];
    return st && !['unknown', 'unavailable'].includes(st.state) ? st.state : null;
  };
  var number = (key) => (value(key) === null ? null : Number(value(key)));
  var expires = value('expiration') ? Date.parse(value('expiration')) : null;
  var created = value('created') ? Date.parse(value('created')) : null;
  var daysLeft = expires ? Math.ceil((expires - now) / 86400000) : null;
  var raw = String(value('status') || '').toLowerCase();
  var auth = status.state !== 'invalid_auth';
  var active = auth && raw === 'active' && (daysLeft === null || daysLeft > 0);
  var tone = !active ? 'bad' : daysLeft !== null && daysLeft <= IPTV_PANEL_WARNING_DAYS ? 'warn' : 'good';
  // How much of the subscription is left: from its start date, else the shortest usual length that covers it
  var left = null;
  if (expires && created && expires > created) left = (expires - now) / (expires - created);
  else if (expires && expires > now) {
    var period = [30, 91, 182, 365].map((n) => n * 86400000).find((p) => p >= expires - now) || Math.ceil((expires - now) / (365 * 86400000)) * 365 * 86400000;
    left = (expires - now) / period;
  }
  var health = states[ids.health];
  var french = states[ids.french_lists]?.state;
  return {
    tone,
    status: !auth ? 'p_auth_failed' : ['active', 'expired', 'banned', 'disabled'].includes(raw) ? `p_status_${raw}` : 'p_status_unknown',
    expires,
    daysLeft,
    left: left === null ? null : Math.min(1, Math.max(0, left)),
    trial: value('trial') === 'on',
    counts: { channels: number('channels'), movies: number('movies'), series: number('series') },
    connections: [number('active_connections'), number('max_connections')],
    health:
      health && !['unknown', 'unavailable'].includes(health.state)
        ? { state: health.state, ms: health.attributes?.response_time_ms ?? null, at: health.attributes?.last_check || null }
        : null,
    french: french === 'on' ? true : french === 'off' ? false : null,
  };
}

// The message of an error code from the add or edit command; an unknown one is a generic failure
export function iptvPanelError(lang, code) {
  var key = `p_err_${code || 'generic'}`;
  return iptvPanelT(lang, IptvPanelI18n.en[key] ? key : 'p_err_generic');
}

export function iptvPanelT(lang, key, vars) {
  var table = IptvPanelI18n[lang] || IptvPanelI18n.en;
  var text = table[key] || IptvPanelI18n.en[key] || key;
  Object.entries(vars || {}).forEach(([k, v]) => {
    text = text.replace(`{${k}}`, v);
  });
  return text;
}

export function iptvPanelEsc(value) {
  var map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(value ?? '').replace(/[&<>"']/g, (ch) => map[ch]);
}

// How bad a subscription is now: bad (refused, ended, unreachable, its stream down), warn (expiring) or good.
// `alert` names the message the tile shows for it.
export function iptvPanelSeverity(summary) {
  if (!summary || summary.unavailable) return { tone: 'bad', alert: 'p_alert_unreachable' };
  var health = summary.health?.state;
  if (summary.status === 'p_auth_failed' || health === 'auth_failed') return { tone: 'bad', alert: 'p_alert_auth' };
  if (summary.tone === 'bad') return { tone: 'bad', alert: 'p_alert_ended' };
  if (health === 'unreachable') return { tone: 'bad', alert: 'p_alert_unreachable' };
  if (health === 'stream_ko') return { tone: 'bad', alert: 'p_alert_stream' };
  if (summary.tone === 'warn') return { tone: 'warn', alert: 'p_alert_expiring' };
  return { tone: 'good', alert: null };
}

// The picture of a state, as on the card: a live channel, a dark screen in standby, a red cross
export function iptvPanelScene(tone) {
  return { bad: 'offline', idle: 'idle' }[tone] || 'playing';
}

// A small glyph on a tile's round icon: a tick, an exclamation mark or a cross, in a dot of the state colour
export function iptvPanelGlyph(tone) {
  var d = { good: 'M7 12.5l3 3 7-7', warn: 'M12 7v6M12 16.5v.5' }[tone] || 'M8 8l8 8M16 8l-8 8';
  return `<span class="st-badge" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="${d}"/></svg></span>`;
}

// Tone of a config entry state, for its pill
export function iptvPanelTone(state) {
  if (state === 'loaded') return 'good';
  if (state === 'setup_retry' || state === 'not_loaded') return 'warn';
  return 'bad';
}

// Copies text to the clipboard. The Clipboard API exists only in a secure context (HTTPS, localhost): over plain HTTP
// (Home Assistant reached by its LAN address) it falls back to a hidden textarea and execCommand('copy'), always removed
// (a password never stays in the page), then gives the focus back. Throws when neither works, so that the caller never
// shows a false success.
export async function iptvPanelCopyText(text, root) {
  try {
    if (!navigator.clipboard?.writeText) throw new Error('Clipboard API unavailable');
    await navigator.clipboard.writeText(text);
  } catch (error) {
    var previous = root?.activeElement || document.activeElement;
    var field = document.createElement('textarea');
    field.value = text;
    field.readOnly = true;
    field.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    document.body.appendChild(field);
    try {
      field.focus({ preventScroll: true });
      field.select();
      if (!document.execCommand?.('copy')) throw error;
    } finally {
      field.remove();
      previous?.focus?.({ preventScroll: true });
    }
  }
}
