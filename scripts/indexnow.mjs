// Tells Bing (and other IndexNow search engines) about every page on the site.
// Run after a deploy: node scripts/indexnow.mjs   (or pass specific paths: node scripts/indexnow.mjs /insights/new-post/)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITE } from '../src/site.mjs';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const key = fs.readdirSync(ROOT).map((f) => f.match(/^([0-9a-f]{32})\.txt$/)).find(Boolean)?.[1];
if (!key) throw new Error('IndexNow key file (32 hex chars + .txt) missing in the site root');
const args = process.argv.slice(2);
const paths = args.length ? args : JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts', 'pages.json'), 'utf8'));
const host = new URL(SITE.url).host;
const urlList = paths.map((p) => `${SITE.url}${p}`);
const res = await fetch('https://api.indexnow.org/indexnow', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
  body: JSON.stringify({ host, key, keyLocation: `${SITE.url}/${key}.txt`, urlList }),
});
console.log(`IndexNow: submitted ${urlList.length} URLs -> HTTP ${res.status} ${res.statusText}`);
if (res.status >= 300) { console.log(await res.text()); process.exitCode = 1; }
