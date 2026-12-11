import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
const root = process.env.PORTAL_ROOT || '.';
const read = path => readFileSync(join(root, path), 'utf8');
const registry = JSON.parse(read('registry.json'));
const html = read('index.html');
const approved = [
  ['paperwork', 'Paperwork', 'https://aksharghatole.github.io/Paperwork/', 'https://github.com/aksharghatole/Paperwork'],
  ['blind', 'Blind', 'https://aksharghatole.github.io/Blind/', 'https://github.com/aksharghatole/Blind'],
  ['devicebridge', 'DeviceBridge', 'https://devicebridge-4ncq.onrender.com/', 'https://github.com/aksharghatole/DeviceBridge']
];
test('registry contains only the three standalone apps in the approved order', () => {
  assert.deepEqual(registry.map(({id, name, url, repository}) => [id, name, url, repository]), approved);
  for (const app of registry) {
    assert.equal(new URL(app.url).protocol, 'https:');
    assert.ok(app.description.length > 0 && app.description.length <= 140);
    assert.equal(app.path, undefined);
  }
});
test('static HTML exactly matches registry and works without scripts or a registry request', () => {
  const links = [...html.matchAll(/<a class="launch-link" href="([^"]+)">([^<]+)<span[^>]*>[^<]*<\/span><\/a>\s*<p class="app-description">([^<]+)<\/p>/g)]
    .map(([, url, name, description]) => ({name, url, description}));
  assert.deepEqual(links, registry.map(({name, url, description}) => ({name, url, description})));
  assert.equal([...html.matchAll(/<a\s/g)].length, 3);
  assert.doesNotMatch(html, /<script\b|<iframe\b|href="apps\//i);
  assert.match(html, /aria-label="Apps"/);
  assert.ok(existsSync(join(root, 'packages/ui/portal.css')));
});
test('main has no active duplicate app source or app build workflows', () => {
  assert.equal(existsSync('apps'), false);
  assert.deepEqual(readdirSync('.github/workflows').sort(), ['ci-pages.yml']);
  const workflow = readFileSync('.github/workflows/ci-pages.yml', 'utf8');
  assert.match(workflow, /ref: c88d87b2771553a0007cbde1cbc5faeee3b03268/);
  assert.match(workflow, /path: legacy/);
  assert.match(workflow, /PORTAL_ROOT=legacy\/site node --test tests\/portal.test.mjs/);
});

test('launcher supports touch targets, keyboard focus and reduced motion', () => {
  const css = read('packages/ui/portal.css');
  assert.match(css, /\.launch-link\s*\{[^}]*min-height:\s*44px/);
  assert.match(css, /@media \(hover: hover\) and \(pointer: fine\)/);
  assert.match(css, /\.app-card:focus-within/);
  assert.match(css, /:focus-visible\s*\{[^}]*outline:/);
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)[\s\S]*\.app-card:hover\s*\{\s*transform: none;/);
});
