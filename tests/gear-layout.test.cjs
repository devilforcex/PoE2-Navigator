const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const css = fs.readFileSync(path.join(__dirname, '../web/build-view.css'), 'utf8');

test('equipment cards use bounded responsive columns, not implicit named tracks', () => {
  const rule = css.match(/(?:^|\n)\.nbv \.nbv-gear-grid\{([^}]+)\}/);
  assert.ok(rule, 'equipment grid must have its own layout');
  assert.match(rule[1], /grid-template-columns:repeat\(auto-fill,minmax\(min\(100%,16rem\),1fr\)\)/);
  assert.doesNotMatch(css, /grid-(?:template-areas|area)\s*:/);
});

test('expanded equipment spans the row without squeezing adjacent cards', () => {
  assert.match(css, /\.nbv \.nbv-gear-grid \.nbv-item\[open\]\{grid-column:1 \/ -1\}/);
  assert.match(css, /\.nbv \.nbv-gear-grid \.nbv-item\{min-width:0\}/);
});
