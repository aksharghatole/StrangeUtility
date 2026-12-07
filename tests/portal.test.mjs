import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { launchLinks, activeProductLinks } from '../portal/portal.js';

test('portal exposes only launchable app destinations', () => {
  const links = launchLinks([
    { id: 'local', name: 'Local app', status: 'testing', path: 'apps/local/', source: 'https://github.com/source', notes: 'Hidden details' },
    { id: 'hosted', name: 'Hosted app', status: 'stable', existingUrl: 'https://example.com/app' },
    { id: 'queued', name: 'Queued app', status: 'queued', path: 'apps/queued/' },
    { id: 'source-only', name: 'Source only', status: 'testing', source: 'https://github.com/source' },
    { id: 'unsafe', name: 'Unsafe', status: 'stable', existingUrl: 'javascript:alert(1)' },
    { id: 'bad-path', name: 'Bad path', status: 'stable', path: 'https://example.com/' },
  ]);

  assert.deepEqual(links, [
    { name: 'Local app', description: 'Open this app.', href: 'apps/local/' },
    { name: 'Hosted app', description: 'Open this app.', href: 'https://example.com/app' },
  ]);
});

test('portal cards show launch links and short descriptions without filters or extra navigation', () => {
  const html = readFileSync('index.html', 'utf8');
  const source = readFileSync('portal/portal.js', 'utf8');
  assert.match(html, /<section id="apps" class="app-list" aria-label="Apps"><\/section>/);
  assert.match(source, /description\.textContent = app\.description/);
  assert.match(source, /rawDescription\.slice\(0, 137\)/);
  assert.doesNotMatch(html, /source and issues|search applications|category/i);
  assert.doesNotMatch(source, /app\.notes|app\.source|androidRelease|apkWorkflow/);
});

test('portal trims descriptions and caps their display length', () => {
  const [app] = launchLinks([{ id: 'local', name: 'Local app', path: 'apps/local/', description: `  ${'A'.repeat(200)}  ` }]);
  assert.equal(app.description.length, 138);
  assert.equal(app.description, `${'A'.repeat(137)}…`);
});

test('main portal exposes exactly the three flagship products', () => {
  const registry = JSON.parse(readFileSync('registry.json', 'utf8'));
  assert.deepEqual(activeProductLinks(registry).map(app => app.name), ['Paperwork', 'Blind', 'DeviceBridge']);
  assert.equal(activeProductLinks(null).length, 0);
  assert.equal(activeProductLinks([{id:'new-tool', name:'New tool', path:'apps/new-tool/', status:'stable'}]).length, 0);
  assert.match(readFileSync('portal/portal.js','utf8'), /activeProductLinks\(await response\.json\(\)\)/);
});

test('flagship web navigation links to the other products and portal in separate, isolated tabs', () => {
  const registry = JSON.parse(readFileSync('registry.json', 'utf8'));
  const root = 'https://aksharghatole.github.io/StrangeUtility/';
  const appFiles = {paperwork:'apps/paperwork/index.html',blind:'apps/blind/index.html',devicebridge:'apps/devicebridge/public/index.html'};
  const products = registry.filter(app => Object.hasOwn(appFiles, app.id));
  assert.equal(products.length, 3);
  for (const app of products) {
    const html = readFileSync(appFiles[app.id], 'utf8');
    const nav = html.match(/<nav class="suite-nav"[^>]*>(.*?)<\/nav>/s);
    assert.ok(nav, app.id);
    assert.match(nav[0], /aria-label="StrangeUtility products"/);
    const anchors = [...nav[1].matchAll(/<a\s+([^>]+)>/g)].map(match => match[1]);
    const expected = [root, ...products.filter(peer => peer.id !== app.id).map(peer => peer.existingUrl || root + peer.path)];
    assert.deepEqual(anchors.map(a => a.match(/href="([^"]+)"/)?.[1]).sort(), expected.sort());
    for (const attrs of anchors) {
      assert.match(attrs, /target="_blank"/);
      assert.match(attrs, /rel="noopener noreferrer"/);
      assert.match(attrs, /aria-label="[^"]+\(opens in new tab\)"/);
    }
  }
  const blind = readFileSync(appFiles.blind, 'utf8');
  assert.match(blind, /id="suiteNav" hidden/);
  assert.match(blind, /if\(!window\.BlindNative\)\{\s*\$\('suiteNav'\)\.hidden=false/);
});
