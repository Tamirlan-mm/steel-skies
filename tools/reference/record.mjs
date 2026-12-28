// node tools/reference/record.mjs [out.json]
// Records how the three.js game drives, shoots and flies, so that the new engine can
// be checked against it number by number.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const need = (m) => { try { return createRequire(import.meta.url)(m); } catch { return createRequire('/opt/node22/lib/node_modules/')(m); } };
const { chromium } = need('playwright');
const vite = await createServer({
  root, configFile: false, base: './', logLevel: 'error', cacheDir: path.join(root, 'node_modules/.vite-reference'),
  server: { port: 5788, strictPort: true, hmr: false, watch: null }, optimizeDeps: { include: ['three'] },
  plugins: [{ name: 'blank', configureServer(s) { s.middlewares.use((q, r, n) => { if (q.url !== '/blank.html') return n(); r.setHeader('content-type', 'text/html'); r.end('<!doctype html><title>reference</title>'); }); } }],
});
await vite.listen();
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.error(String(e.stack || e).slice(0, 600)));
  await page.goto('http://localhost:5788/blank.html');
  const got = await page.evaluate(async () => {
    // same dice every time
    let s = 1; Math.random = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
    return (await import('/tools/reference/measure.js')).measure();
  });
  const out = path.resolve(process.argv[2] || path.join(here, 'old_game.json'));
  // rows of numbers on one line each
  fs.writeFileSync(out, `${JSON.stringify(got, null, 1).replace(/\[\s+([^[\]{}]*?)\s+\]/g, (m, a) => `[${a.replace(/\s*\n\s*/g, ' ')}]`)}\n`);
  console.log(out, (fs.statSync(out).size / 1024).toFixed(0), 'KB');
} finally { await browser.close(); await vite.close(); }
