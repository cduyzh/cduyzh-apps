import { createHash } from 'node:crypto';
import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  renderDiscovery,
  renderEnglishRedirect,
  renderPage,
  renderRobots,
  renderSitemap,
} from '../src/render.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const output = join(root, 'dist');
const catalog = JSON.parse(await readFile(join(root, 'content/apps.json'), 'utf8'));
const style = await readFile(join(root, 'styles.css'));
const styleVersion = createHash('sha256').update(style).digest('hex').slice(0, 12);

await rm(output, { recursive: true, force: true });
await mkdir(join(output, 'assets'), { recursive: true });
await cp(join(root, 'assets'), join(output, 'assets'), { recursive: true });
await writeFile(join(output, 'index.html'), renderPage(catalog, 'en', styleVersion));
await writeFile(join(output, 'zh.html'), renderPage(catalog, 'zh-CN', styleVersion));
await writeFile(join(output, 'en.html'), renderEnglishRedirect(catalog.site));
await writeFile(join(output, 'styles.css'), style);
await writeFile(join(output, 'sitemap.xml'), renderSitemap(catalog.site));
await writeFile(join(output, 'robots.txt'), renderRobots(catalog.site));
await writeFile(join(output, 'llms.txt'), renderDiscovery(catalog));
await writeFile(join(output, 'llms-full.txt'), renderDiscovery(catalog, true));
console.log(`Built ${output} with styles ${styleVersion}`);
