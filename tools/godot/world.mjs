// node tools/godot/world.mjs <work folder> [seed x] [seed z]
// Lets the old game build its map and its T-34 and writes them down as numbers.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const need = (m) => { try { return createRequire(import.meta.url)(m); } catch { return createRequire('/opt/node22/lib/node_modules/')(m); } };
const { chromium } = need('playwright');
const out = path.resolve(process.argv[2]);
const seed = [Number(process.argv[3] || 0), Number(process.argv[4] || 0)];
fs.mkdirSync(out, { recursive: true });
const vite = await createServer({
  root, configFile: false, base: './', logLevel: 'error', cacheDir: path.join(root, 'node_modules/.vite-godot'),
  server: { port: 5789, strictPort: true, hmr: false, watch: null }, optimizeDeps: { include: ['three'] },
  plugins: [{ name: 'blank', configureServer(s) { s.middlewares.use((q, r, n) => { if (q.url !== '/blank.html') return n(); r.setHeader('content-type', 'text/html'); r.end('<!doctype html><title>export</title>'); }); } }],
});
await vite.listen();
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.error(String(e.stack || e).slice(0, 600)));
  await page.goto('http://localhost:5789/blank.html');
  const w = await page.evaluate(async (s) => (await import('/tools/godot/world_page.js')).world(s), seed);
  for (const [k, v] of Object.entries(w.files)) fs.writeFileSync(path.join(out, k), Buffer.from(v, 'base64'));
  delete w.files;
  fs.writeFileSync(path.join(out, 'world.json'), JSON.stringify(w));
  console.log(w.scene.map((r) => r.join(' ')).join('\n'));
  const t = await page.evaluate(async () => { const m = await import('/tools/godot/world_page.js'); return { ...m.tank('t34'), path: await m.tankPath('t34') }; });
  fs.writeFileSync(path.join(out, 't34.json'), JSON.stringify(t));
  const specs = await page.evaluate(async () => (await import('/tools/godot/world_page.js')).specs(['tiger', 't34']));
  fs.writeFileSync(path.join(root, 'godot/data/tanks.json'), JSON.stringify(specs, null, 1));
  console.log(Object.entries(t.geo).map(([k, g]) => `${k} ${g.n} ${JSON.stringify(g.extra)}`).join('\n'));
} finally { await browser.close(); await vite.close(); }
