// The panel's clipboard copy over plain HTTP (no Clipboard API): a hidden textarea and execCommand('copy'), always
// removed (a password never stays in the page), the focus given back; a failure throws, so no false success.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import vm from 'node:vm';
import { panelSource as source } from './source.mjs';

const run = ({ clipboard, execCommand }) => {
  const body = { children: [], appendChild(el) { this.children.push(el); el.parent = this; } };
  const focused = [];
  const previous = { focus: () => focused.push('previous') };
  const document = {
    body,
    activeElement: previous,
    execCommand,
    createElement: () => ({
      style: {},
      focus: () => focused.push('field'),
      select() {},
      remove() { body.children.splice(body.children.indexOf(this), 1); },
    }),
  };
  const context = {
    HTMLElement: class {},
    customElements: { get: () => true, define() {} },
    CSS: { escape: (s) => String(s) },
    navigator: { clipboard },
    document,
    console: { ...console, error() {} },
    setTimeout() {},
  };
  vm.createContext(context);
  vm.runInContext(`${source}\nthis.copy = iptvPanelCopyText;`, context);
  return { copy: context.copy, body, focused };
};

test('clipboard: the Clipboard API when it exists', async () => {
  const written = [];
  const { copy, body } = run({ clipboard: { writeText: async (t) => written.push(t) }, execCommand: () => false });
  await copy('secret');
  assert.deepEqual(written, ['secret']);
  assert.equal(body.children.length, 0);
});

test('clipboard: over plain HTTP, the textarea fallback, removed, focus given back', async () => {
  const copied = [];
  const { copy, body, focused } = run({ clipboard: undefined, execCommand: (cmd) => copied.push(cmd) > 0 });
  await copy('secret');
  assert.deepEqual(copied, ['copy']);
  assert.equal(body.children.length, 0);
  assert.equal(focused.at(-1), 'previous');
});

test('clipboard: the API refused, the fallback used', async () => {
  const { copy, body } = run({ clipboard: { writeText: async () => { throw new Error('denied'); } }, execCommand: () => true });
  await copy('secret');
  assert.equal(body.children.length, 0);
});

test('clipboard: neither works, it throws and leaves no textarea', async () => {
  const { copy, body } = run({ clipboard: undefined, execCommand: () => false });
  await assert.rejects(copy('secret'));
  assert.equal(body.children.length, 0);
});
