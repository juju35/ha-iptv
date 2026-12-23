// Unit tests for the sidebar panel: the panel file is evaluated with stubs, no browser needed.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';
import { checkTextContrast } from './contrast.mjs';
import { checkSerbianTables } from './serbian.mjs';
import { panelSource as source } from './source.mjs';

// attachShadow returns a root without elements: rendering is skipped (see _renderAccounts)
const shadow = { getElementById: () => null, querySelector: () => null };
const context = {
  HTMLElement: class {
    attachShadow() {
      this.shadowRoot = shadow;
      return shadow;
    }
  },
  customElements: { get: () => true, define() {} },
  structuredClone,
  CSS: { escape: (s) => String(s) },
  console: { ...console, error() {} },
  // Timers recorded, not run: the retry test calls them itself
  setTimeout: (fn, ms) => timers.push({ fn, ms }),
  clearTimeout() {},
};
const timers = [];
vm.createContext(context);
vm.runInContext(`${source}\nthis.panel = { IptvPanel, IptvPanelI18n, IPTV_PANEL_LIMITS, IPTV_PANEL_TABS, iptvPanelT, iptvPanelTone, iptvPanelSubscriptions, iptvPanelSummary, iptvPanelError };`, context);
const { IptvPanel, IptvPanelI18n, IPTV_PANEL_LIMITS, IPTV_PANEL_TABS, iptvPanelT, iptvPanelTone, iptvPanelSubscriptions, iptvPanelSummary, iptvPanelError } = context.panel;

const placeholders = (s) => [...String(s).matchAll(/\{\w+\}/g)].map((m) => m[0]).sort();

test('panel i18n parity: every language has exactly the English keys and placeholders', () => {
  const en = IptvPanelI18n.en;
  assert.deepEqual(Object.keys(IptvPanelI18n).sort(), ['bg', 'cs', 'da', 'de', 'el', 'en', 'es', 'fr', 'hu', 'it', 'lv', 'nl', 'pl', 'pt', 'ro', 'ru', 'sk', 'sl', 'sr', 'sr-Latn', 'sv', 'uk']);
  for (const lang of ['fr', 'de', 'es', 'it', 'nl', 'pt', 'pl', 'ro', 'da', 'sv', 'bg', 'ru', 'uk', 'hu', 'sk', 'cs', 'sl', 'lv', 'el', 'sr', 'sr-Latn']) {
    const strings = IptvPanelI18n[lang];
    assert.deepEqual(Object.keys(strings).sort(), Object.keys(en).sort(), `keys of ${lang}`);
    for (const key of Object.keys(en)) {
      assert.ok(strings[key], `${lang}.${key} is empty`);
      assert.deepEqual(placeholders(strings[key]), placeholders(en[key]), `placeholders of ${lang}.${key}`);
    }
  }
});

test('iptvPanelT fills placeholders and falls back to English', () => {
  assert.equal(iptvPanelT('fr', 'f_scan_hint', { min: 5, max: 1440 }), 'Rafraîchissement de l’abonnement, 5–1440 min');
  assert.equal(iptvPanelT('ja', 'save'), 'Save');
});

test('panel i18n Serbian: the Latin table is the Cyrillic one letter for letter, each in its own script', () => {
  checkSerbianTables(IptvPanelI18n);
});

test('the panel keeps a full code that has a table (sr-Latn), else its base, else English', () => {
  const panel = Object.create(IptvPanel.prototype);
  const lang = (language) => {
    panel._hass = { language };
    return panel._lang();
  };
  assert.equal(lang('fr-FR'), 'fr');
  assert.equal(lang('sr-Latn'), 'sr-Latn');
  assert.equal(lang('sr'), 'sr');
  assert.equal(panel._t('save'), 'Сачувај');
  lang('sr-Latn');
  assert.equal(panel._t('save'), 'Sačuvaj');
  lang('ja');
  assert.equal(panel._t('save'), 'Save');
});

test('the panel resolves Italian, Dutch, Portuguese and Polish codes', () => {
  const panel = Object.create(IptvPanel.prototype);
  const lang = (language) => {
    panel._hass = { language };
    return panel._lang();
  };
  assert.equal(lang('it-IT'), 'it');
  assert.equal(lang('nl-BE'), 'nl');
  assert.equal(lang('pt'), 'pt');
  // Brazilian Portuguese falls back to the European Portuguese table on purpose
  assert.equal(lang('pt-BR'), 'pt');
  assert.equal(panel._t('settings'), 'Definições');
  assert.equal(lang('pl-PL'), 'pl');
  assert.equal(lang('sr-Latn'), 'sr-Latn');
  assert.equal(lang('ja'), 'en');
});

test('the panel resolves the 12 languages added in 3.22.7', () => {
  const panel = Object.create(IptvPanel.prototype);
  const lang = (language) => {
    panel._hass = { language };
    return panel._lang();
  };
  for (const code of ['ro', 'da', 'sv', 'bg', 'ru', 'uk', 'hu', 'sk', 'cs', 'sl', 'lv', 'el']) {
    assert.equal(lang(code), code);
  }
  assert.equal(lang('sv-FI'), 'sv');
  assert.equal(panel._t('settings'), 'Inställningar');
  assert.equal(lang('el-CY'), 'el');
  assert.equal(panel._t('settings'), 'Ρυθμίσεις');
  assert.equal(lang('ja'), 'en');
});

test('panel limits match the options flow (const.py)', () => {
  const constants = readFileSync(new URL('../custom_components/iptv/const.py', import.meta.url), 'utf8');
  const value = (name) => Number(constants.match(new RegExp(`^${name} = (\\d+)`, 'm'))[1]);
  assert.deepEqual([...IPTV_PANEL_LIMITS.scan_interval], [value('MIN_SCAN_INTERVAL'), value('MAX_SCAN_INTERVAL')]);
  assert.deepEqual([...IPTV_PANEL_LIMITS.notify_days], [0, value('MAX_NOTIFY_DAYS')]);
  assert.deepEqual([...IPTV_PANEL_LIMITS.health_interval], [value('MIN_HEALTH_INTERVAL'), value('MAX_HEALTH_INTERVAL')]);
});

test('entry state tones', () => {
  assert.equal(iptvPanelTone('loaded'), 'good');
  assert.equal(iptvPanelTone('setup_retry'), 'warn');
  assert.equal(iptvPanelTone('setup_error'), 'bad');
});

// --- Panel state against changes made elsewhere (card, Configure, another admin) -------------------------
// The panel is instantiated without a DOM: rendering is a no-op (no #accounts box), and an account form is a
// fake element whose inputs keep the listeners the panel binds, so typing can be replayed.

function account(overrides = {}) {
  return {
    entry_id: 'e1',
    device_id: 'd1',
    title: 'Provider A',
    auto_title: 'provider-a.example',
    provider: 'xtream',
    url: 'http://provider-a.example',
    login: 'user-a',
    state: 'loaded',
    updated_at: '2026-10-31T10:00:00+00:00',
    options: { scan_interval: 60, notify_days: 7, health_interval: 5, stream_check: true },
    ...overrides,
  };
}

// A panel whose iptv/accounts returns `server.accounts` (deep-copied, like a fresh WebSocket answer)
function panelWith(server) {
  const panel = new IptvPanel();
  const calls = [];
  panel._hass = {
    language: 'en',
    callWS: async (msg) => {
      calls.push(msg);
      if (msg.type === 'iptv/accounts') return { accounts: structuredClone(server.accounts) };
      if (msg.type === 'iptv/get_credentials') return { ok: true, password: server.password };
      if (msg.type === 'iptv/update_account') return { ok: true, account: structuredClone(server.accounts[0]) };
      return { ok: true };
    },
  };
  return { panel, calls };
}

function fakeForm() {
  const listeners = {};
  const on = (key) => ({
    dataset: { key },
    addEventListener: (type, fn) => {
      listeners[`${key}:${type}`] = fn;
    },
  });
  const inputs = ['title', 'scan_interval', 'notify_days', 'health_interval'].map(on);
  const el = {
    querySelectorAll: (sel) => (sel === 'input' || sel === 'input[data-key]' ? inputs : []),
    querySelector: (sel) => {
      if (sel === 'ha-switch') return on('stream_check');
      if (sel === '[data-reveal]') return null;
      return { disabled: false, addEventListener() {} };
    },
  };
  const type = (key, value) => {
    inputs.find((i) => i.dataset.key === key).value = value;
    listeners[`${key}:input`]();
  };
  return { el, type };
}

test('a revealed password is forgotten when the account is updated elsewhere', async () => {
  const server = { accounts: [account()], password: 'old-secret' };
  const { panel } = panelWith(server);
  await panel._load();
  await panel._toggleSecret(panel._accounts[0]);
  assert.match(panel._credsHtml(panel._accounts[0]), /old-secret/);
  // Password changed with the card's edit button (or add_account / Reconfigure): updated_at moves
  server.accounts = [account({ updated_at: '2026-10-31T10:05:00+00:00' })];
  server.password = 'new-secret';
  await panel._load();
  const html = panel._credsHtml(panel._accounts[0]);
  assert.doesNotMatch(html, /old-secret/);
  assert.match(html, /••••••••/);
});

test('a revealed password stays shown across unrelated reloads (state change, same credentials)', async () => {
  const server = { accounts: [account()], password: 'secret' };
  const { panel } = panelWith(server);
  await panel._load();
  await panel._toggleSecret(panel._accounts[0]);
  server.accounts = [account({ state: 'setup_retry' })];
  await panel._load();
  assert.match(panel._credsHtml(panel._accounts[0]), /secret/);
});

test('an untouched form follows options changed elsewhere and keeps Save disabled', async () => {
  const server = { accounts: [account()] };
  const { panel } = panelWith(server);
  await panel._load();
  panel._accountHtml(panel._accounts[0]); // first render
  server.accounts = [account({ options: { ...account().options, scan_interval: 30 } })];
  await panel._load();
  const acc = panel._accounts[0];
  assert.equal(Number(panel._draft(acc).scan_interval), 30);
  assert.equal(panel._changed(acc), false);
  assert.match(panel._accountHtml(acc), /data-key="scan_interval" value="30"/);
});

test('Save only overrides the fields the user edited, not options changed elsewhere meanwhile', async () => {
  const server = { accounts: [account()] };
  const { panel, calls } = panelWith(server);
  await panel._load();
  panel._accountHtml(panel._accounts[0]);
  const form = fakeForm();
  panel._bind(panel._accounts[0], form.el);
  form.type('notify_days', '10');
  // Another admin sets the polling interval to 30 min, the list reloads and the form is bound again
  server.accounts = [account({ options: { ...account().options, scan_interval: 30 } })];
  await panel._load();
  const acc = panel._accounts[0];
  panel._bind(acc, fakeForm().el);
  assert.equal(Number(panel._draft(acc).notify_days), 10, 'the typed value is kept');
  assert.equal(panel._changed(acc), true);
  await panel._save(acc);
  const sent = calls.find((c) => c.type === 'iptv/update_account');
  assert.equal(sent.scan_interval, 30);
  assert.equal(sent.notify_days, 10);
  assert.equal(sent.title, 'Provider A');
});

test('a form edit is kept per account (two accounts)', async () => {
  const server = { accounts: [account(), account({ entry_id: 'e2', title: 'Provider B', auto_title: 'b.example' })] };
  const { panel } = panelWith(server);
  await panel._load();
  const form = fakeForm();
  panel._bind(panel._accounts[0], form.el);
  form.type('title', 'Renamed');
  await panel._load();
  const [a, b] = panel._accounts;
  assert.equal(panel._draft(a).title, 'Renamed');
  assert.equal(panel._changed(b), false);
});

// --- Re-rendering the account forms (fake shadow DOM) ----------------------------------------------------------
// A minimal shadow root: each innerHTML of #accounts replaces every element (like the browser does), the focused
// element is dropped when it leaves the tree, and focus()/setSelectionRange() are recorded.
function fakeShadow() {
  const root = { activeElement: null, generation: 0 };
  const make = (props) => {
    const el = {
      gen: root.generation,
      listeners: {},
      dataset: {},
      disabled: false,
      value: '',
      parentElement: { classList: { toggle() {} } },
      ...props,
      get isConnected() {
        return this.gen === root.generation;
      },
      addEventListener(type, fn) {
        this.listeners[type] = fn;
      },
      focus() {
        if (!this.disabled && this.isConnected) root.activeElement = this;
      },
      setSelectionRange(start, end, dir) {
        this.selection = [start, end, dir];
      },
    };
    return el;
  };
  const box = {
    cards: [],
    contains: (el) => !!el && el.gen === root.generation,
    // The account list and the back button of the master-detail layout: buttons that only take listeners
    querySelectorAll: () => [],
    querySelector(sel) {
      const id = sel.match(/data-id="([^"]+)"/)?.[1];
      if (!id) return { addEventListener() {}, focus() {} };
      return this.cards.find((c) => c.dataset.id === id) || null;
    },
    set innerHTML(html) {
      root.generation += 1;
      if (root.activeElement && !root.activeElement.isConnected) root.activeElement = null;
      this.html = html;
      this.cards = [...html.matchAll(/<ha-card class="account" data-id="([^"]+)">([\s\S]*?)<\/ha-card>/g)].map(
        ([, id, body]) => {
          const card = make({ dataset: { id } });
          const attr = (name) =>
            [...body.matchAll(new RegExp(`<(\\w[\\w-]*)([^>]*?)\\s${name}(?:="([^"]*)")?([^>]*)>`, 'g'))].map((m) =>
              make({
                tag: m[1],
                attrs: m[2] + m[4],
                dataset: { [name.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())]: m[3] ?? '' },
                disabled: /\sdisabled/.test(m[2] + m[4]),
                value: (m[2] + m[4]).match(/value="([^"]*)"/)?.[1] ?? '',
                closest: () => card,
              }),
            );
          card.parts = [...attr('data-key'), ...attr('data-do'), ...attr('data-copy'), ...attr('data-reveal')];
          card.querySelectorAll = (sel) =>
            card.parts.filter(
              (p) =>
                p.tag === 'input' &&
                (sel === 'input' || sel === 'input[data-key]' || (sel === 'input[type="number"]' && /type="number"/.test(p.attrs))),
            );
          card.querySelector = (sel) => {
            if (sel === 'ha-switch') return card.parts.find((p) => p.tag === 'ha-switch');
            const m = sel.match(/^\[(data-[\w-]+)(?:="([^"]*)")?\]$/);
            if (!m) return null;
            const key = m[1].slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase());
            return card.parts.find((p) => key in p.dataset && (m[2] == null || p.dataset[key] === m[2])) || null;
          };
          return card;
        },
      );
    },
  };
  root.getElementById = (id) => (id === 'accounts' ? box : null);
  root.querySelector = () => null;
  return { root, box };
}

function renderedPanel(server) {
  const { panel, calls } = panelWith(server);
  const { root, box } = fakeShadow();
  panel.shadowRoot = root;
  return { panel, calls, root, box };
}

const field = (box, id, key) => box.querySelector(`ha-card[data-id="${id}"]`).querySelector(`[data-key="${key}"]`);

test('typing in a form keeps the focus and the caret when another account changes state', async () => {
  const server = { accounts: [account(), account({ entry_id: 'e2', title: 'Provider B', auto_title: 'b.example' })] };
  const { panel, root, box } = renderedPanel(server);
  await panel._load();
  const input = field(box, 'e1', 'scan_interval');
  input.focus();
  input.value = '3';
  input.selectionStart = 1;
  input.selectionEnd = 1;
  input.listeners.input();
  // The other account is retried by Home Assistant (setup_retry): config_entries/subscribe reloads the list
  server.accounts[1].state = 'setup_retry';
  await panel._load();
  const now = field(box, 'e1', 'scan_interval');
  assert.equal(root.activeElement, now, 'the field being typed in is focused again');
  assert.equal(now.value, '3', 'the typed value is kept');
  assert.deepEqual(now.selection?.slice(0, 2), [1, 1], 'the caret is put back');
});

test('a number field whose selection cannot be read still gets the focus back', async () => {
  const { panel, root, box } = renderedPanel({ accounts: [account()] });
  await panel._load();
  const input = field(box, 'e1', 'notify_days');
  Object.defineProperty(input, 'selectionStart', {
    get() {
      throw new Error('InvalidStateError');
    },
  });
  input.focus();
  panel._renderAccounts();
  assert.equal(root.activeElement, field(box, 'e1', 'notify_days'));
});

test('typing in account B is not interrupted by Check now on account A', async () => {
  const server = { accounts: [account(), account({ entry_id: 'e2', title: 'Provider B', auto_title: 'b.example' })] };
  const { panel, root, box } = renderedPanel(server);
  await panel._load();
  // Check now started on A, then B selected in the list while it runs: A's result redraws, B keeps the focus
  const checking = panel._check(panel._accounts[0]);
  panel._select('e2');
  field(box, 'e2', 'title').focus();
  await checking;
  assert.equal(root.activeElement, field(box, 'e2', 'title'));
});

test('settings: one account at a time, the first by default, another chosen in the list; a draft survives the switch', async () => {
  const server = { accounts: [account(), account({ entry_id: 'e2', title: 'Provider B', auto_title: 'b.example' })] };
  const { panel, box } = renderedPanel(server);
  await panel._load();
  assert.deepEqual(box.cards.map((c) => c.dataset.id), ['e1']);
  assert.match(box.html, /data-select="e1"[\s\S]*data-select="e2"/);
  assert.match(box.html, /class="md-item good active"/);
  field(box, 'e1', 'title').value = 'Renamed';
  field(box, 'e1', 'title').listeners.input();
  panel._select('e2');
  assert.deepEqual(box.cards.map((c) => c.dataset.id), ['e2']);
  assert.match(box.html, /class="md open"/, 'on a phone, the detail shows');
  assert.match(box.html, /Provider A •/, 'an unsaved account is marked in the list');
  panel._select('e1');
  assert.equal(field(box, 'e1', 'title').value, 'Renamed');
});

test('settings: Edit credentials opens in place, prefilled; Save sends the fields and reloads the accounts', async () => {
  const server = { accounts: [account({ device_id: 'd1' })] };
  const { panel, box, calls } = renderedPanel(server);
  panel._hass.callWS = async (msg) => {
    calls.push(msg);
    if (msg.type === 'iptv/accounts') return { accounts: server.accounts };
    if (msg.type === 'iptv/edit_account' && !msg.url) return { ok: true, provider: 'xtream', url: 'http://a', username: 'me' };
    return { ok: true };
  };
  await panel._load();
  assert.match(box.html, /data-cred-edit/);
  await panel._openCredEdit(panel._accounts[0]);
  assert.match(box.html, /data-k="url" type="url" value="http:\/\/a"/);
  assert.match(box.html, /data-k="password" type="password" value=""[^>]*placeholder="Leave blank to keep"/);
  assert.doesNotMatch(box.html, /data-cred-edit/);
  const inputs = [
    { dataset: { k: 'url' }, value: 'http://b ' },
    { dataset: { k: 'username' }, value: 'me' },
    { dataset: { k: 'password' }, value: '' },
  ];
  const form = { querySelectorAll: () => inputs, querySelector: () => ({ textContent: '' }) };
  await panel._submitCredEdit(panel._accounts[0], { closest: () => form, disabled: false, textContent: '' });
  const sent = calls.filter((c) => c.type === 'iptv/edit_account').at(-1);
  assert.deepEqual(JSON.parse(JSON.stringify(sent)), { type: 'iptv/edit_account', device_id: 'd1', url: 'http://b', username: 'me' });
  assert.equal(panel._credEdit, null);
  assert.match(box.html, /data-cred-edit/);
});

test('the focused Check now button gets the focus back once the check is over', async () => {
  const { panel, root, box } = renderedPanel({ accounts: [account()] });
  await panel._load();
  box.querySelector('ha-card[data-id="e1"]').querySelector('[data-do="check"]').focus();
  await panel._check(panel._accounts[0]);
  const button = box.querySelector('ha-card[data-id="e1"]').querySelector('[data-do="check"]');
  assert.equal(button.disabled, false);
  assert.equal(root.activeElement, button);
});

test('nothing is focused by a re-render when the focus was elsewhere', async () => {
  const { panel, root } = renderedPanel({ accounts: [account()] });
  await panel._load();
  await panel._load();
  assert.equal(root.activeElement, null);
});

test('a removed account does not break the focus restore', async () => {
  const server = { accounts: [account()] };
  const { panel, root, box } = renderedPanel(server);
  await panel._load();
  field(box, 'e1', 'title').focus();
  server.accounts = [];
  await panel._load();
  assert.equal(root.activeElement, null);
});

// --- Language of the bundled card ----------------------------------------------------------------------------

test('a Save button disabled after saving does not grab the focus on a later render', async () => {
  const server = { accounts: [account()] };
  const { panel, root, box } = renderedPanel(server);
  await panel._load();
  const input = field(box, 'e1', 'notify_days');
  input.value = '10';
  input.listeners.input();
  box.querySelector('ha-card[data-id="e1"]').querySelector('[data-do="save"]').focus();
  server.accounts = [account({ options: { ...account().options, notify_days: 10 } })];
  await panel._save(panel._accounts[0]);
  assert.equal(root.activeElement, null, 'the disabled Save button cannot keep the focus');
  await panel._load();
  assert.equal(root.activeElement, null);
  assert.ok(!panel._pendingFocus, "no focus is left waiting for the button");
});

test('state-coloured text of the panel reaches 4.5:1 in light and dark themes', () => {
  checkTextContrast(IptvPanel.STYLE, '--tone-text', 0.15);
  assert.match(IptvPanel.STYLE, /\.pill \{[^}]*[^-]color:var\(--tone-text\)/);
  assert.match(IptvPanel.STYLE, /\.msg\.good, \.msg\.bad \{ color:var\(--tone-text\)/);
});

test('on a phone the credential label shrinks to its text, so a MAC address is not cut', () => {
  const css = IptvPanel.STYLE;
  // Wide: a 130 px column so the values line up
  assert.match(css, /\.cred > span \{ width:130px;/);
  const narrow = css.match(/@media \(max-width: 4\d\dpx\) \{([^@]*?)\n {4}\}/)?.[1] || '';
  assert.match(narrow, /\.cred > span \{[^}]*width:auto/);
  assert.match(narrow, /\.cred > span \{[^}]*max-width:40%/);
});

// --- Removing an account that never finished its setup ----------------------------------------------------------

const card = (box, id) => box.querySelector(`ha-card[data-id="${id}"]`);
const action = (box, id, name) => card(box, id).querySelector(`[data-do="${name}"]`);

test('only an account without a device offers Remove (the card removes the others)', async () => {
  const { panel } = panelWith({ accounts: [] });
  assert.doesNotMatch(panel._accountHtml(account()), /data-do="remove"/);
  assert.match(panel._accountHtml(account({ device_id: null, state: 'setup_error' })), /data-do="remove"/);
});

test('Remove asks first at the top of the account, as a dialog, focus on Cancel then back on Remove', async () => {
  const server = { accounts: [account({ device_id: null, state: 'setup_error' })] };
  const { panel, calls, root, box } = renderedPanel(server);
  await panel._load();
  action(box, 'e1', 'remove').focus();
  panel._askRemove(panel._accounts[0]);
  const html = box.html.slice(box.html.indexOf('<ha-card'));
  assert.ok(html.indexOf('class="body"') < html.indexOf('class="confirm"'), 'the confirmation is under the banner');
  assert.ok(html.indexOf('class="confirm"') < html.indexOf('class="group"'), 'the confirmation is at the top of the account');
  assert.match(html, /role="dialog" aria-modal="true" aria-labelledby="cf-t-e1" aria-describedby="cf-m-e1"/);
  assert.match(html, /id="cf-m-e1">Provider A never finished its setup/);
  assert.equal(root.activeElement, action(box, 'e1', 'cancel'));
  assert.equal(calls.filter((c) => c.type === 'iptv/remove_account').length, 0, 'nothing removed yet');
  panel._closeConfirm(panel._accounts[0]);
  assert.equal(action(box, 'e1', 'cancel'), null);
  assert.equal(root.activeElement, action(box, 'e1', 'remove'));
});

test('confirming removes the account by its config entry and reloads the list', async () => {
  const server = { accounts: [account({ device_id: null, state: 'setup_error' }), account({ entry_id: 'e2' })] };
  const { panel, calls, box } = renderedPanel(server);
  await panel._load();
  panel._askRemove(panel._accounts[0]);
  server.accounts = [account({ entry_id: 'e2' })];
  await panel._remove(panel._accounts[0]);
  assert.deepEqual(
    calls.filter((c) => c.type === 'iptv/remove_account').map((c) => ({ ...c })),
    [{ type: 'iptv/remove_account', entry_id: 'e1' }],
  );
  assert.equal(card(box, 'e1'), null);
  assert.ok(card(box, 'e2'));
});

test('tabs: the address picks the tab, a selection updates the address and hides the other panel', () => {
  const plain = (x) => JSON.parse(JSON.stringify(x));
  const panels = Object.fromEntries(IPTV_PANEL_TABS.map((t) => [`tab-${t}`, { hidden: false }]));
  const buttons = IPTV_PANEL_TABS.map((t) => ({
    dataset: { tab: t },
    attrs: {},
    classes: new Set(),
    setAttribute(k, v) { this.attrs[k] = v; },
    focus() { this.focused = true; },
  }));
  for (const b of buttons) b.classList = { toggle: (c, on) => (on ? b.classes.add(c) : b.classes.delete(c)) };
  const root = { getElementById: (id) => panels[id] || null, querySelector: () => null, querySelectorAll: (sel) => (sel === '.tab' ? buttons : []) };
  const urls = [];
  context.history = { state: null, replaceState: (_s, _t, url) => urls.push(url) };
  const panel = Object.create(IptvPanel.prototype);
  panel.shadowRoot = root;
  panel._tab = 'accounts';
  panel._panel = { url_path: 'iptv-config' };
  assert.deepEqual(plain(IPTV_PANEL_TABS), ['accounts', 'settings']);
  // The route from Home Assistant: /iptv-config/settings
  panel.route = { path: '/settings' };
  assert.equal(panel._tab, 'settings');
  assert.deepEqual(plain(IPTV_PANEL_TABS.map((t) => panels[`tab-${t}`].hidden)), [true, false]);
  // An unknown path: Subscriptions
  panel.route = { path: '/nope' };
  assert.equal(panel._tab, 'accounts');
  // A click: the address follows, Subscriptions is the base address
  panel._goTab('settings', true);
  assert.deepEqual(plain(urls), ['/iptv-config/settings']);
  assert.deepEqual(plain(buttons.map((b) => b.attrs['aria-selected'])), ['false', 'true']);
  assert.deepEqual(plain(buttons.map((b) => b.classes.has('active'))), [false, true]);
  assert.deepEqual(plain(buttons.map((b) => b.tabIndex)), [-1, 0]);
  assert.ok(buttons[1].focused);
  panel._goTab('accounts');
  assert.equal(urls.at(-1), '/iptv-config');
  panel._goTab('nope');
  assert.equal(panel._tab, 'accounts');
  delete context.history;
});

test('a failed account list is tried again after 2 s, 5 s, 15 s then every 30 s, and when the connection is back', async () => {
  timers.length = 0;
  const panel = Object.create(IptvPanel.prototype);
  panel._renderAccounts = () => {};
  panel._drafts = {};
  panel._secrets = {};
  let fail = true;
  panel._hass = { callWS: async () => { if (fail) throw new Error('unknown_command'); return { accounts: [] }; } };
  panel._accounts = null;
  for (let i = 0; i < 5; i++) await panel._load();
  assert.deepEqual(timers.map((t) => t.ms), [2000, 5000, 15000, 30000, 30000]);
  // Never listed: no "No account", the error for the Retry note.
  assert.equal(panel._accounts, null);
  assert.equal(panel._loadError, 'unknown_command');
  let loads = 0;
  panel._load = async () => { loads++; };
  panel.isConnected = false;
  timers[0].fn();
  assert.equal(loads, 0);
  panel.isConnected = true;
  timers[0].fn();
  assert.equal(loads, 1);
  delete panel._load;
  fail = false;
  await panel._load();
  assert.equal(panel._failed, false);
  const listeners = new Map();
  panel._hass.connection = { addEventListener: (t, f) => listeners.set(t, f), removeEventListener: (t, f) => listeners.get(t) === f && listeners.delete(t) };
  panel._watchConnection(true);
  panel._load = async () => { loads++; };
  listeners.get('ready')();
  assert.equal(loads, 2);
  panel._watchConnection(false);
  assert.equal(listeners.size, 0);
});

// --- Opening the panel: the account list does not wait for the card ------------------------------------------

test('panel, narrow, route and hass set before the element was defined go through the setters once it is', () => {
  // In the release the element is defined once the page's language file is in: Home Assistant has already set
  // these on the element, as plain properties that hide the setters.
  const panel = Object.create(IptvPanel.prototype);
  let started = 0;
  panel._start = () => started++;
  panel._subscribe = () => {};
  panel._watchConnection = () => {};
  panel._showTab = (tab) => {
    panel._tab = tab;
  };
  const hass = { language: 'fr' };
  const tab = IPTV_PANEL_TABS[1];
  const before = { panel: { url_path: 'x' }, narrow: true, route: { path: `/${tab}` }, hass };
  for (const [name, value] of Object.entries(before)) {
    Object.defineProperty(panel, name, { value, writable: true, enumerable: true, configurable: true });
  }
  panel.connectedCallback();
  assert.equal(started, 1, 'the panel starts');
  assert.equal(panel._hass, hass);
  assert.equal(panel._narrow, true);
  assert.equal(panel._panel, before.panel);
  assert.equal(panel._tab, tab, 'the tab of the address');
  for (const name of Object.keys(before)) assert.ok(!Object.hasOwn(panel, name), name);
  const next = { language: 'fr' };
  panel.hass = next;
  assert.equal(panel._hass, next, 'later updates reach the setter');
  assert.equal(started, 1);
});

const NOW = Date.parse('2026-11-10T12:00:00Z');
const subsHass = (extra = {}) => ({
  language: 'en',
  entities: {
    'sensor.a_status': { platform: 'iptv', translation_key: 'status', device_id: 'dA', entity_id: 'sensor.a_status' },
    'sensor.a_expiration': { platform: 'iptv', translation_key: 'expiration', device_id: 'dA', entity_id: 'sensor.a_expiration' },
    'sensor.a_channels': { platform: 'iptv', translation_key: 'channels', device_id: 'dA', entity_id: 'sensor.a_channels' },
    'sensor.a_active': { platform: 'iptv', translation_key: 'active_connections', device_id: 'dA', entity_id: 'sensor.a_active' },
    'sensor.a_max': { platform: 'iptv', translation_key: 'max_connections', device_id: 'dA', entity_id: 'sensor.a_max' },
    'sensor.a_health': { platform: 'iptv', translation_key: 'health', device_id: 'dA', entity_id: 'sensor.a_health' },
    'sensor.b_status': { platform: 'iptv', translation_key: 'status', device_id: 'dB', entity_id: 'sensor.b_status' },
    'sensor.other': { platform: 'zha', translation_key: 'status', device_id: 'dZ', entity_id: 'sensor.other' },
  },
  devices: { dA: { name: 'Zeta TV' }, dB: { name: 'Alpha', name_by_user: 'Alpha IPTV' } },
  states: {
    'sensor.a_status': { state: 'Active' },
    'sensor.a_expiration': { state: '2026-11-15T12:00:00+00:00' },
    'sensor.a_channels': { state: '1234' },
    'sensor.a_active': { state: '1' },
    'sensor.a_max': { state: '2' },
    'sensor.a_health': { state: 'ok', attributes: { response_time_ms: 230 } },
    'sensor.b_status': { state: 'invalid_auth' },
    ...extra,
  },
});

test('subscriptions: the iptv entities grouped by device and sorted by name; a summary from their states', () => {
  const hass = subsHass();
  const subs = iptvPanelSubscriptions(hass);
  assert.deepEqual(JSON.parse(JSON.stringify(subs.map((s) => s.name))), ['Alpha IPTV', 'Zeta TV']);
  assert.equal(subs[1].ids.channels, 'sensor.a_channels');
  const a = iptvPanelSummary(hass, subs[1].ids, NOW);
  assert.equal(a.tone, 'warn', 'active, 5 days left: expiring');
  assert.equal(a.status, 'p_status_active');
  assert.equal(a.daysLeft, 5);
  assert.deepEqual(JSON.parse(JSON.stringify(a.connections)), [1, 2]);
  assert.equal(a.counts.channels, 1234);
  assert.equal(a.health.ms, 230);
  assert.ok(a.left > 0 && a.left < 1);
  const b = iptvPanelSummary(hass, subs[0].ids, NOW);
  assert.equal(b.tone, 'bad');
  assert.equal(b.status, 'p_auth_failed');
  const far = iptvPanelSummary(subsHass({ 'sensor.a_expiration': { state: '2027-11-15T12:00:00+00:00' } }), subs[1].ids, NOW);
  assert.equal(far.tone, 'good');
  assert.equal(iptvPanelSummary(subsHass({ 'sensor.a_status': { state: 'unavailable' } }), subs[1].ids, NOW).unavailable, true);
  assert.equal(iptvPanelSummary(hass, {}, NOW), null);
});

test('subscriptions: a card shows the state, the expiration and the catalogue, escapes the name, offers Settings and Remove', () => {
  const panel = new IptvPanel();
  const hass = subsHass();
  hass.devices.dA.name = '<Zeta>';
  panel._hass = hass;
  const html = panel._subCard(iptvPanelSubscriptions(hass).find((s) => s.device === 'dA'));
  assert.match(html, /&#60;Zeta&#62;|&lt;Zeta&gt;/);
  assert.match(html, /data-device="dA"/);
  assert.match(html, /Active/);
  assert.match(html, /1\/2/);
  assert.match(html, /data-settings/);
  assert.doesNotMatch(html, /data-edit/);
  assert.match(html, /data-del/);
  assert.match(html, /230 ms/);
  panel._subForms = { dA: { kind: 'delete' } };
  assert.match(panel._subCard(iptvPanelSubscriptions(hass).find((s) => s.device === 'dA')), /data-del-submit/);

});

test('subscriptions: add and edit errors read as their message, an unknown code as a generic failure', () => {
  assert.equal(iptvPanelError('en', 'invalid_auth'), 'Credentials refused');
  assert.equal(iptvPanelError('fr', 'cannot_connect'), IptvPanelI18n.fr.p_err_cannot_connect);
  assert.equal(iptvPanelError('en', 'already_in_progress'), IptvPanelI18n.en.p_err_generic);
  assert.equal(iptvPanelT('en', 'none', { add: 'Add account' }), 'No account yet: add one with “Add account” in the Subscriptions tab.');
});

test('subscriptions: Add sends the provider and the fields; an error keeps the form with its message', async () => {
  const panel = new IptvPanel();
  const sent = [];
  panel._hass = {
    language: 'en',
    callWS: async (msg) => {
      sent.push(msg);
      return { ok: false, error: 'invalid_auth' };
    },
  };
  panel._adding = { provider: 'xtream' };
  const inputs = [
    { dataset: { k: 'url' }, value: ' http://srv ' },
    { dataset: { k: 'username' }, value: 'me' },
    { dataset: { k: 'password' }, value: ' p w ' },
  ];
  const err = { textContent: '' };
  const form = { querySelectorAll: () => inputs, querySelector: () => err };
  const button = { closest: () => form, disabled: false, textContent: '' };
  await panel._submitAdd(button);
  assert.deepEqual(JSON.parse(JSON.stringify(sent)), [{ type: 'iptv/add_account', provider: 'xtream', url: 'http://srv', username: 'me', password: ' p w ' }]);
  assert.equal(err.textContent, 'Credentials refused');
  assert.equal(button.disabled, false);
  assert.ok(panel._adding, 'the form stays open');
});

test('top bar: hidden for nobody, everyone or non-administrators only; the panel config gives the first value', () => {
  const panel = new IptvPanel();
  const attrs = {};
  panel.panel = { config: { hide_toolbar: 'non_admin' } };
  assert.equal(panel._toolbarHidden(), false, 'non-administrators only: not hidden before the user is known');
  panel._panelSettings = { hide_toolbar: 'off' };
  panel.toggleAttribute = (name, on) => {
    attrs[name] = on;
  };
  panel._hass = { language: 'en', user: { is_admin: true } };
  assert.equal(panel._toolbarHidden(), false, 'off by default');
  panel.panel = { url_path: 'iptv-config', config: { hide_toolbar: 'non_admin' } };
  assert.equal(panel._toolbarHidden(), false, 'an administrator keeps it');
  assert.equal(attrs['hide-toolbar'], false);
  panel._hass = { language: 'en', user: { is_admin: false } };
  panel._applyToolbar();
  assert.equal(attrs['hide-toolbar'], true, 'a non-administrator does not');
  panel.panel = { config: { hide_toolbar: 'all' } };
  panel._hass = { language: 'en', user: { is_admin: true } };
  assert.equal(panel._toolbarHidden(), true, 'everyone');
  panel.panel = { config: { hide_toolbar: 'bogus' } };
  assert.equal(panel._panelSettings.hide_toolbar, 'all', 'an unknown value is ignored');
});

test('top bar: the setting is read on load and saved for everyone; a failed save goes back', async () => {
  const panel = new IptvPanel();
  const calls = [];
  let fail = false;
  panel._hass = {
    language: 'en',
    user: { is_admin: true },
    callWS: async (msg) => {
      calls.push(msg);
      if (msg.type === 'iptv/panel_settings') return { hide_toolbar: 'all' };
      if (msg.type === 'iptv/update_panel_settings') {
        if (fail) throw new Error('unknown_error');
        return { ok: true, settings: { hide_toolbar: msg.hide_toolbar } };
      }
      return { accounts: [] };
    },
  };
  await panel._loadPanelSettings();
  assert.equal(panel._panelSettings.hide_toolbar, 'all');
  await panel._savePanelSettings({ hide_toolbar: 'non_admin' });
  assert.equal(calls.at(-1).type, 'iptv/update_panel_settings');
  assert.equal(calls.at(-1).hide_toolbar, 'non_admin');
  assert.equal(panel._panelSettings.hide_toolbar, 'non_admin');
  assert.equal(panel._generalStatus.tone, 'good');
  fail = true;
  await panel._savePanelSettings({ hide_toolbar: 'off' });
  assert.equal(panel._panelSettings.hide_toolbar, 'non_admin', 'back to the saved value');
  assert.equal(panel._generalStatus.tone, 'bad');
});

test('redesign: tiles sorted by severity with their message; the banner counts them and shows the red cross', () => {
  const panel = new IptvPanel();
  // The tiles count the days from now: an expiration 5 days ahead
  const hass = subsHass({ 'sensor.a_expiration': { state: new Date(Date.now() + 4.5 * 86400000).toISOString() } });
  panel._hass = hass;
  const subs = iptvPanelSubscriptions(hass);
  const b = panel._subCard(subs.find((s) => s.device === 'dB'));
  assert.match(b, /class="alert bad"/);
  assert.match(b, /refuses the credentials: edit them in Settings/);
  assert.match(b, /data-check/);
  const a = panel._subCard(subs.find((s) => s.device === 'dA'));
  assert.match(a, /class="alert warn"/, 'expiring: a message, no Check now');
  assert.doesNotMatch(a, /data-check/);
  assert.match(a, /Active · 5 days left/);
  assert.match(a, /class="slots warn"><i class="on"><\/i><i class=""><\/i>/, 'the connection slots as dots');
  const rows = subs.map((sub) => {
    const summary = iptvPanelSummary(hass, sub.ids);
    return { sub, summary, sev: summary.status === 'p_auth_failed' ? { tone: 'bad' } : { tone: 'warn' } };
  });
  const counts = { good: 0, warn: 1, bad: 1 };
  const hero = panel._heroHtml(rows, counts);
  assert.match(hero, /class="name">IPTV</, 'the top bar carries the panel title');
  assert.match(hero, /To fix: 1/);
  assert.match(hero, /2 subscriptions/);
  assert.match(hero, /class="scene offline"/);
  assert.match(hero, /data-add/);
  assert.match(hero, /data-refresh/);
  assert.match(hero, /href="\/config\/integrations\/integration\/iptv"/, 'Devices & services in its corner');
  assert.match(panel._heroHtml([], { good: 0, warn: 0, bad: 0 }), /No subscription yet[\s\S]*class="scene idle"/);
  const overview = panel._overviewHtml(rows, counts);
  assert.match(overview, /data-filter="" aria-pressed="true">All: 2/, 'the state filter, All chosen');
  assert.match(overview, /data-filter="bad"[^>]*><i class="dot bad"><\/i>To fix: 1/);
  assert.match(overview, /data-filter="warn"[^>]*><i class="dot warn"><\/i>Expiring soon: 1/);
  assert.doesNotMatch(overview, /data-filter="good"/, 'no chip for a state nobody is in');
  assert.match(overview, /class="otile bad" data-filter="bad">[\s\S]*pbadge">1</, 'the To fix tile, with its count');
  assert.match(overview, /Next expiration[\s\S]*5 days left/);
  assert.equal(panel._overviewHtml([], { good: 0, warn: 0, bad: 0 }), '', 'nothing over an empty list');
});

test('redesign: the Settings list starts with the Panel entry, which says who the top bar is hidden for', () => {
  const panel = new IptvPanel();
  panel._hass = { language: 'en' };
  panel._panelSettings = { hide_toolbar: 'non_admin' };
  assert.match(panel._generalItem(), /data-select="__panel__"[\s\S]*Hide the top bar · For non-admins/);
  const page = panel._generalHtml();
  assert.match(page, /role="radiogroup"/);
  assert.match(page, /value="non_admin" data-general="hide_toolbar" checked/);
  assert.match(page, /Administrators keep the bar/);
});

test('network: the Settings list offers the DNS picker; a choice is saved at once, a custom one with its address', async () => {
  const panel = new IptvPanel();
  const calls = [];
  let answer = { dns: 'system', custom_url: '' };
  panel._hass = {
    language: 'en',
    callWS: async (msg) => {
      calls.push(JSON.parse(JSON.stringify(msg)));
      return answer;
    },
  };
  await panel._loadDns();
  assert.match(panel._networkItem(), /data-select="__network__"[\s\S]*DNS · Network&#39;s \(default\)|DNS · Network's \(default\)/);
  const page = panel._networkHtml();
  assert.match(page, /<select data-dns="choice">/);
  assert.match(page, /value="system" selected/);
  assert.equal(page.match(/<option /g).length, 5);
  assert.doesNotMatch(page, /data-dns="url"/, 'the address only for a custom resolver');

  answer = { ok: true, settings: { dns: 'quad9', custom_url: '' } };
  await panel._saveDns({ dns: 'quad9' });
  assert.deepEqual(calls.at(-1), { type: 'iptv/update_dns_settings', dns: 'quad9' });
  assert.match(panel._networkItem(), /Quad9 \(9\.9\.9\.9\)/);
  assert.equal(panel._dnsStatus.tone, 'good');

  panel._dnsDraft = { url: 'http://"x' };
  assert.match(panel._networkHtml(), /value="custom" selected[\s\S]*data-dns="url" value="http:\/\/&quot;x"[\s\S]*data-dns="save"/);
  answer = { ok: false, error: 'dns_url' };
  await panel._saveDns({ dns: 'custom', custom_url: 'http://"x' });
  assert.equal(panel._dnsStatus.text, 'Enter an https:// address');
  assert.equal(panel._dnsDraft.url, 'http://"x', 'what was typed stays');
  assert.equal(panel._dns.dns, 'quad9');
});
