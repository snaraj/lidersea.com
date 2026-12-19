import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile, readdir } from 'node:fs/promises';
import test from 'node:test';

const artwork = new URL('../src/branding/lidersea-logo.png', import.meta.url);

test('the first-party branding category contains the unchanged official artwork', async () => {
  assert.deepEqual(await readdir(new URL('../src/branding/', import.meta.url)), ['lidersea-logo.png']);
  const png = await readFile(artwork);
  assert.equal(png.length, 73024);
  assert.equal(createHash('sha256').update(png).digest('hex'),
    'c308d3153ba88339aa36c541ef217341d24d43345283ae138b98e89482e5373b');
  assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
  assert.equal(png.readUInt32BE(16), 657);
  assert.equal(png.readUInt32BE(20), 73);
});

test('both headers use the same local artwork and reserve its intrinsic proportions', async () => {
  const [fallback, component] = await Promise.all([
    readFile(new URL('../index.html', import.meta.url), 'utf8'),
    readFile(new URL('../src/App.svelte', import.meta.url), 'utf8'),
  ]);
  assert.match(component, /import logo from '\.\/branding\/lidersea-logo\.png';/);
  for (const [source, expectedSource] of [[fallback, 'src="/src/branding/lidersea-logo.png"'], [component, 'src={logo}']]) {
    const brand = source.match(/<a class="brand"[^>]*>([\s\S]*?)<\/a>/);
    assert.ok(brand, 'an accessible home link must contain the artwork');
    assert.match(brand[0], /aria-label="LIDER SEA home"/);
    assert.match(brand[1].trim(), /^<img\b[^>]*\/?\s*>$/);
    assert.ok(brand[1].includes(expectedSource));
    for (const attribute of ['alt="LIDER SEA"', 'width="657"', 'height="73"']) assert.ok(brand[1].includes(attribute));
    assert.match(source, /aria-label="Call LIDER SEA at 410-982-4033"/);
    assert.match(source, /class="phone-label">Call<\/span>/);
  }
});
