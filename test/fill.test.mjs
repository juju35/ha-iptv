// The card is written in the same <ha-card> from one draw to the next: a new one stays empty until its own first render,
// and the layout reads in between would move the page's scroll position. Run on minimal DOM stand-ins.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import vm from 'node:vm';
import { cardSource } from './source.mjs';

const registry = new Map();
const element = (attributes = {}) => ({
  attrs: { ...attributes },
  get attributes() {
    return Object.entries(this.attrs).map(([name, value]) => ({ name, value }));
  },
  removeAttribute(name) {
    delete this.attrs[name];
  },
  setAttribute(name, value) {
    this.attrs[name] = value;
  },
});
const context = {
  HTMLElement: class {
    attachShadow() {
      this.shadowRoot = { innerHTML: '', querySelector: () => null, querySelectorAll: () => [] };
      return this.shadowRoot;
    }
  },
  CustomEvent: class {},
  customElements: { define: (name, cls) => registry.set(name, cls), get: (name) => registry.get(name) },
  document: { addEventListener() {}, removeEventListener() {}, createElement: () => element() },
  console: { info() {} },
};
context.window = context;
vm.createContext(context);
vm.runInContext(cardSource, context);

test('a redraw keeps the same <ha-card>', () => {
  const card = new (registry.get('iptv-card'))();
  const root = { innerHTML: '', querySelector: () => null };
  card._root = root;
  card._fill('<ha-card>first</ha-card>');
  assert.equal(root.innerHTML, '<ha-card>first</ha-card>');

  const removed = [];
  const placed = {};
  const style = { remove: () => removed.push('style') };
  const haCard = {
    ...element({ class: 'old', style: 'min-height: 9px' }),
    replaceChildren: (...nodes) => (placed.inside = nodes),
    before: (...nodes) => (placed.before = nodes),
    after: (...nodes) => (placed.after = nodes),
    remove: () => removed.push('ha-card'),
  };
  Object.defineProperty(haCard, 'attributes', { get: () => Object.entries(haCard.attrs).map(([name, value]) => ({ name, value })) });
  root.childNodes = [style, haCard];
  root.querySelector = () => haCard;
  const fresh = { ...element({ class: 'new' }), attributes: [{ name: 'class', value: 'new' }], childNodes: ['banner', 'body'] };
  context.document.createElement = () => ({ content: { childNodes: ['new style', fresh], querySelector: () => fresh } });
  card._fill('<ha-card>second</ha-card>');
  assert.equal(root.innerHTML, '<ha-card>first</ha-card>', 'not written over');
  assert.deepEqual(removed, ['style'], '<ha-card> stays');
  assert.deepEqual(haCard.attrs, { class: 'new' });
  assert.deepEqual({ ...placed }, { inside: ['banner', 'body'], before: ['new style'], after: [] });
});
