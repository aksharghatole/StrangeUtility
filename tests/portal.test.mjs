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
function assertLauncherLinks(html) {
  const links = [...html.matchAll(/<a class="launch-link" aria-describedby="([^"]+)" href="([^"]+)">([^<]+)<span[^>]*>[^<]*<\/span><\/a>\s*<p class="app-description" id="([^"]+)">([^<]+)<\/p>/g)]
    .map(([, describedBy, url, name, id, description]) => {
      assert.equal(describedBy, id);
      assert.ok(id);
      return {name, url, description};
    });
  assert.deepEqual(links, registry.map(({name, url, description}) => ({name, url, description})));
  assert.equal([...html.matchAll(/<a\s/g)].length, 3);
  assert.doesNotMatch(html, /<script\b|<iframe\b|href="apps\//i);
  assert.match(html, /aria-label="Apps"/);
}

test('static HTML exactly matches registry and works without scripts or a registry request', () => {
  assertLauncherLinks(html);
  assert.ok(existsSync(join(root, 'packages/ui/portal.css')));
});

test('destination integrity rejects missing, duplicate, mismatched and inaccessible links', () => {
  const card = html.match(/<article class="app-card">[\s\S]*?<\/article>/)[0];
  const url = registry[0].url;
  const mutations = [
    ['missing', html.replace(card, '')],
    ['duplicate', html.replace(card, card + card)],
    ['wrong destination', html.replace(url, registry[1].url)],
    ['insecure destination', html.replace(url, url.replace('https:', 'http:'))],
    ['missing description association', html.replace(/ aria-describedby="[^"]+"/, '').replace(/ id="paperwork-description"/, '')],
    ['keyboard exclusion', html.replace('class="launch-link"', 'class="launch-link" tabindex="-1"')],
  ];
  for (const [name, candidate] of mutations) {
    assert.notEqual(candidate, html, name);
    assert.throws(() => assertLauncherLinks(candidate), {name: 'AssertionError'}, name);
  }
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

test('forced colors preserve link and focus affordances', () => {
  const css = read('packages/ui/portal.css');
  const forced = css.split('@media (forced-colors: active)')[1];
  assert.ok(forced);
  assert.match(forced, /\.launch-link\s*\{[^}]*color:\s*LinkText;[^}]*text-decoration:\s*underline;/);
  assert.match(forced, /:focus-visible\s*\{[^}]*outline-color:\s*Highlight;/);
});

test('launcher respects default font size and wraps enlarged labels', () => {
  const css = read('packages/ui/portal.css');
  assert.match(css, /body\s*\{[^}]*font:\s*1rem\//);
  assert.match(css, /h1\s*\{[^}]*overflow-wrap:\s*anywhere/);
  assert.match(css, /\.launch-link\s*\{[^}]*overflow-wrap:\s*anywhere/);
  assert.match(css, /\.app-description\s*\{[^}]*overflow-wrap:\s*anywhere/);
});

test('launcher declares language and hides decorative arrows from assistive technology', () => {
  assert.match(html, /<html lang="en">/);
  const arrows = [...html.matchAll(/<span class="arrow"[^>]*>/g)];
  assert.equal(arrows.length, approved.length);
  for (const [tag] of arrows) assert.match(tag, /aria-hidden="true"/);
  assert.match(html, /<meta name="viewport" content="width=device-width, initial-scale=1">/);
  assert.doesNotMatch(html, /user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:[,"])/i);
});

test('current launcher associates each app with its description', () => {
  for (const app of registry) {
    assert.ok(html.includes('aria-describedby="' + app.id + '-description"'));
    assert.equal(html.split('id="' + app.id + '-description"').length, 2);
  }
});

function assertLauncherPrivacy(page) {
  const policy = page.match(/<meta http-equiv="Content-Security-Policy" content="([^"]+)">/);
  assert.ok(policy, 'enforce a Content Security Policy');
  const directives = policy[1].split(';').map(d => d.trim().split(/\s+/));
  assert.deepEqual(directives, [
    ['default-src', "'none'"],
    ['style-src', "'self'"],
    ['base-uri', "'none'"],
    ['form-action', "'none'"],
  ]);
  assert.match(page, /<meta name="referrer" content="no-referrer">/);
  // Meta CSP takes effect only after parsing it; place it before any resource.
  assert.ok(page.indexOf(policy[0]) < page.indexOf('<link rel="stylesheet"'));
  const resources = [...page.matchAll(/<(?:link|script|iframe|img|object|embed|base|form|meta)\b[^>]*>/gi)];
  const allowed = [
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    policy[0],
    '<meta name="referrer" content="no-referrer">',
    '<meta name="description" content="Launch a StrangeUtility app.">',
    '<meta name="theme-color" content="#f4f2ed" media="(prefers-color-scheme: light)">',
    '<meta name="theme-color" content="#151d19" media="(prefers-color-scheme: dark)">',
    '<link rel="stylesheet" href="packages/ui/portal.css">'
  ];
  assert.deepEqual(resources.map(([tag]) => tag), allowed);
}

test('launcher makes no external resource requests and suppresses referrer disclosure', () => {
  assertLauncherPrivacy(html);
});

test('privacy guard rejects external resources, prefetches, weakened policies and redirects', () => {
  for (const candidate of [
    html.replace("'none'", "'self' https:"),
    html.replace('content="no-referrer"', 'content="origin"'),
    html.replace('</head>', '<link rel="preconnect" href="https://example.com"></head>'),
    html.replace('</head>', '<meta http-equiv="refresh" content="0;url=https://example.com"></head>'),
    html.replace('</body>', '<img src="https://example.com/pixel"></body>'),
    html.replace('</head>', '<base href="https://example.com/"></head>'),
  ]) {
    assert.notEqual(candidate, html);
    assert.throws(() => assertLauncherPrivacy(candidate), { name: 'AssertionError' });
  }
});


test('launcher links remain identifiable without color and card focus is visible', () => {
  const css = read('packages/ui/portal.css');
  assert.match(css, /\.launch-link\s*\{[^}]*text-decoration:\s*underline/);
  assert.match(css, /\.app-card:focus-within\s*\{[^}]*outline:\s*2px solid/);
  assert.match(css.split('@media (forced-colors: active)')[1], /\.app-card:focus-within\s*\{[^}]*outline-color:\s*Highlight/);
});
