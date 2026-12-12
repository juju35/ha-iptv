// ha-* charter: no filled button. The card's popup buttons and the panel's buttons and filter chips are outlines on a
// see-through face; the action of a block has an accent outline and accent text, a removal the same in red.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { cardSource, panelSource } from './source.mjs';

const rule = (css, sel) => css.match(new RegExp(`(?:^|\\n)\\s*${sel.replace(/[.()[\]]/g, '\\$&')} \\{([^}]*)\\}`))?.[1] ?? '';
const OUTLINE = /border:1px solid color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/;

test('charter: no filled button in the card popups', () => {
  assert.match(rule(cardSource, '.modal button.act'), /background:transparent/);
  assert.match(rule(cardSource, '.modal button.act'), OUTLINE);
  assert.match(rule(cardSource, '.modal button.act'), /border-radius:18px/);
  for (const sel of ['.modal button.primary', '.modal button.danger']) {
    assert.doesNotMatch(rule(cardSource, sel), /background/, sel);
    assert.match(rule(cardSource, sel), /60%, transparent\)/, sel);
  }
});

test('charter: no filled button in the panel, tiles with a 10 px radius', () => {
  for (const sel of ['.act', '.fchip', '.ico-btn']) {
    assert.match(rule(panelSource, sel), /background:transparent/, sel);
  }
  for (const sel of ['.fchip', '.ico-btn']) assert.match(rule(panelSource, sel), OUTLINE, sel);
  for (const sel of ['.act.quiet', '.act.bad', '.fchip.on', '.ico-btn.bad']) assert.doesNotMatch(rule(panelSource, sel), /background/, sel);
  assert.match(rule(panelSource, '.otile'), /border-radius:10px/);
});
