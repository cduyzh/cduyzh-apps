import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(join(fileURLToPath(import.meta.url), '../..'));
const dist = join(root, 'dist');
const catalog = JSON.parse(await readFile(join(root, 'content/apps.json'), 'utf8'));
const read = (name) => readFile(join(dist, name), 'utf8');
const index = await read('index.html');
const chinese = await read('zh.html');
const redirect = await read('en.html');
const sitemap = await read('sitemap.xml');
const robots = await read('robots.txt');
const llms = await read('llms.txt');
const full = await read('llms-full.txt');

const required = ['index.html', 'zh.html', 'en.html', 'styles.css', 'robots.txt', 'sitemap.xml', 'llms.txt', 'llms-full.txt'];
for (const name of required) {
  const content = await read(name);
  assert.ok(content.trim(), `${name} must not be empty`);
}
for (const [name, html, lang, canonical] of [['index.html', index, 'en', 'https://apps.cduyzh.top/'], ['zh.html', chinese, 'zh-CN', 'https://apps.cduyzh.top/zh.html']]) {
  assert.match(html, new RegExp(`<html lang="${lang}">`), `${name} has its locale`);
  assert.match(html, new RegExp(`<link rel="canonical" href="${canonical.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}">`), `${name} has its canonical`);
  assert.match(html, /application\/ld\+json/, `${name} has JSON-LD`);
  assert.match(html, /og:image/, `${name} has social metadata`);
  assert.doesNotMatch(html, /\b(innovative|seamless|unlock|supercharge|empower|revolutionize)\b/i, `${name} avoids generic marketing filler`);
}
assert.match(redirect, /noindex|http-equiv="refresh"/, 'legacy English page redirects');
assert.match(sitemap, /xmlns:xhtml=/, 'sitemap includes language annotations');
for (const locale of Object.values(catalog.site.locales)) assert.match(sitemap, new RegExp(locale.path === '/' ? 'https://apps\\.cduyzh\\.top/' : locale.path.replaceAll('.', '\\.') ), 'sitemap has locale');
for (const sitemapPath of catalog.site.productSitemaps) {
  assert.match(robots, new RegExp(sitemapPath.replaceAll('.', '\\.')), `robots lists ${sitemapPath}`);
}
for (const app of catalog.apps) {
  for (const locale of Object.values(app.locales)) {
    assert.match(index + chinese, new RegExp(app.id), `${app.id} is present in rendered pages`);
    assert.match(llms + full, new RegExp(locale.description.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')), `${app.id} appears in discovery files`);
  }
}
assert.match(index, /fetchpriority="high"/, 'hero image has priority');
assert.match(index, /loading="lazy"/, 'below-fold images are lazy');
console.log(`Checked ${catalog.apps.length} apps, both locales, sitemap, robots and discovery files`);
