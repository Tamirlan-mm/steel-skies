// Decodes a whole Tiger 131 pack in node with the game's own decoder and checks
// it: counts, bounds, NaN, index range, normals, instances, pivots, pictures.
//
//   node tools/tiger131/check_pack.mjs [folder]     default public/media/tiger131/v1
//
// Exit code 1 when something is wrong; what may be missing in a draft (the
// 4k folder, light maps, reduced meshes, probes) is only named. A size that is
// there has to be complete, inside sets too, and both sizes carry the same.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodeSet, decodeShade, decodeProxy, fromBase64 } from '../../src/vehicles/tiger131/decode.worker.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const dir = path.resolve(process.argv[2] || path.join(here, '../../public/media/tiger131/v1'));
const FRAMES = ['hull', 'turret', 'gun', 'recoil'];
const errors = [];
const notes = [];
const bad = (s) => errors.push(s);
const has = (f) => fs.existsSync(path.join(dir, f));
const text = (f) => fs.readFileSync(path.join(dir, f), 'utf8');
const num = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ' ');

function finite(a) {
  for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) return false;
  return true;
}

// one group against its own record in the file
function checkGroup(file, rec, g) {
  const at = `${file} ${g.name}`;
  const n = g.pos.length / 3;
  if (n !== rec.v || g.nor.length !== n * 4 || g.uv.length !== n * 2) bad(`${at}: ${n} vertices, the file says ${rec.v}`);
  if (g.ix.length !== rec.t * 3) bad(`${at}: ${g.ix.length / 3} triangles, the file says ${rec.t}`);
  if (!FRAMES.includes(g.frame)) bad(`${at}: frame ${g.frame}`);
  if (![...rec.lo, ...rec.size].every(Number.isFinite)) bad(`${at}: box ${rec.lo} ${rec.size}`);
  if (!finite(g.pos)) bad(`${at}: NaN in the positions`);

  // the positions fill the box the file states, to one step of the grid
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < g.pos.length; i++) {
    const k = i % 3;
    if (g.pos[i] < lo[k]) lo[k] = g.pos[i];
    if (g.pos[i] > hi[k]) hi[k] = g.pos[i];
  }
  const step = Math.max(...rec.size) / 65535 + 1e-5;
  for (let k = 0; k < 3; k++) {
    if (Math.abs(lo[k] - g.box[k]) > step || Math.abs(hi[k] - g.box[k + 3]) > step) {
      bad(`${at}: axis ${k} runs ${lo[k].toFixed(4)}..${hi[k].toFixed(4)}, the box ${g.box[k].toFixed(4)}..${g.box[k + 3].toFixed(4)}`);
    }
  }

  let top = 0;
  let used = 0;
  const seen = new Uint8Array(n);
  for (let i = 0; i < g.ix.length; i++) {
    const v = g.ix[i];
    if (v > top) top = v;
    if (v < n && !seen[v]) {
      seen[v] = 1;
      used++;
    }
  }
  if (top >= n) bad(`${at}: index ${top} of ${n}`);
  if (used < n) notes.push(`${at}: ${n - used} vertices no triangle uses`);
  let flat = 0;
  for (let i = 0; i < g.ix.length; i += 3) if (g.ix[i] === g.ix[i + 1] || g.ix[i + 1] === g.ix[i + 2] || g.ix[i] === g.ix[i + 2]) flat++;
  if (flat) notes.push(`${at}: ${flat} triangles with a repeated corner`);

  let worst = 0;
  for (let i = 0; i < n; i++) {
    const l = Math.hypot(g.nor[4 * i], g.nor[4 * i + 1], g.nor[4 * i + 2]) / 32767;
    worst = Math.max(worst, Math.abs(l - 1));
  }
  if (!(worst < 1e-3)) bad(`${at}: a normal ${worst.toFixed(4)} off unit length`);

  let many = 1;
  if (rec.layout && rec.layout.length) {
    many = rec.layout.length;
    if (!g.layout || g.layout.length !== many * 16 || !finite(g.layout)) bad(`${at}: instance matrices`);
    else {
      for (let i = 0; i < many; i++) {
        const m = g.layout.subarray(i * 16, i * 16 + 16);
        const det = m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]);
        // a mirrored part would show its back faces
        if (!(det > 0)) bad(`${at}: instance ${i} is mirrored or flat (${det.toFixed(3)})`);
        if (Math.abs(m[15] - 1) > 1e-6 || Math.abs(m[3]) + Math.abs(m[7]) + Math.abs(m[11]) > 1e-6) bad(`${at}: instance ${i} is no placement`);
      }
    }
  }
  if (g.pivot && (![...g.pivot.p, ...g.pivot.a].every(Number.isFinite) || Math.hypot(...g.pivot.a) < 1e-6)) bad(`${at}: pivot`);
  return { v: n, t: g.ix.length / 3, drawn: (g.ix.length / 3) * many, many, name: g.name };
}

async function checkSet(file, inside) {
  const raw = text(file);
  const j = JSON.parse(raw);
  const d = await decodeSet(raw);
  const sum = { groups: d.groups.length, v: 0, t: 0, drawn: 0, links: 0 };
  if (d.inside !== inside) notes.push(`${file}: inside ${d.inside}, tank.json says ${inside}`);
  if (!d.groups.length) bad(`${file}: no groups`);
  d.groups.forEach((g, i) => {
    const s = checkGroup(file, j.groups[i], g);
    sum.v += s.v;
    sum.t += s.t;
    sum.drawn += s.drawn;
    if (g.name === 'link') sum.links += s.many;
  });
  const names = new Set(d.groups.map((g) => g.name));
  if (names.size < d.groups.length) bad(`${file}: two groups of one name`);
  console.log(`  ${file.padEnd(18)} ${String(sum.groups).padStart(3)} groups ${num(sum.v).padStart(10)} vertices ${num(sum.t).padStart(10)} triangles ${num(sum.drawn).padStart(10)} drawn`);
  return sum;
}

// width and height out of a webp header (VP8, VP8L, VP8X)
function webpSize(file) {
  const fd = fs.openSync(path.join(dir, file), 'r');
  const b = Buffer.alloc(32);
  fs.readSync(fd, b, 0, 32, 0);
  fs.closeSync(fd);
  if (b.toString('latin1', 0, 4) !== 'RIFF' || b.toString('latin1', 8, 12) !== 'WEBP') return null;
  const kind = b.toString('latin1', 12, 16);
  if (kind === 'VP8 ') return [b.readUInt16LE(26) & 16383, b.readUInt16LE(28) & 16383];
  if (kind === 'VP8L') {
    const n = b.readUInt32LE(21);
    return [(n & 16383) + 1, ((n >>> 14) & 16383) + 1];
  }
  if (kind === 'VP8X') return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
  return null;
}
function checkPicture(file, side) {
  const s = webpSize(file);
  if (!s) bad(`${file}: not a webp`);
  else if (side && (s[0] !== side || s[1] !== side)) bad(`${file}: ${s.join('x')}, wanted ${side}`);
}

if (!has('tank.json')) {
  console.error(`no pack in ${dir}`);
  process.exit(1);
}
const meta = JSON.parse(text('tank.json'));
const names = Object.keys(meta.sets || {});
const outside = names.filter((n) => !meta.sets[n].light);
const inside = names.filter((n) => meta.sets[n].light);
console.log(`${dir}\n  outside: ${outside.join(' ') || '-'}\n  inside:  ${inside.join(' ') || '-'}`);
if (!outside.length) bad('tank.json: no outside set');

const total = { groups: 0, v: 0, t: 0, drawn: 0, links: 0 };
const add = (to, s) => { for (const k of Object.keys(to)) to[k] += s[k]; };
const say = (t) => `${t.groups} groups, ${num(t.v)} vertices, ${num(t.t)} triangles, ${num(t.drawn)} drawn, ${t.links} links`;
const tryIt = async (file, fn) => {
  if (!has(file)) {
    bad(`${file}: missing`);
    return null;
  }
  try {
    return await fn();
  } catch (e) {
    bad(`${file}: ${e.message}`);
    return null;
  }
};

for (const n of outside) {
  const s = await tryIt(`${n}.json`, () => checkSet(`${n}.json`, false));
  if (s) add(total, s);
}
console.log(`  = outside ${say(total)}`);
if (total.links % 2 || !total.links) bad(`${total.links} track links`);

const midNames = outside.filter((n) => has(`${n}_mid.json`));
if (midNames.length === outside.length && midNames.length) {
  const mid = { groups: 0, v: 0, t: 0, drawn: 0, links: 0 };
  for (const n of midNames) {
    const s = await tryIt(`${n}_mid.json`, () => checkSet(`${n}_mid.json`, false));
    if (s) add(mid, s);
  }
  console.log(`  = reduced ${say(mid)}`);
  if (mid.links !== total.links) bad(`the reduced track has ${mid.links} links, the full one ${total.links}`);
} else if (midNames.length) bad(`reduced meshes only for ${midNames.join(' ')}`);
else notes.push('no reduced meshes');

if (inside.length) {
  const room = { groups: 0, v: 0, t: 0, drawn: 0, links: 0 };
  for (const n of inside) {
    const s = await tryIt(`${n}.json`, () => checkSet(`${n}.json`, true));
    if (s) add(room, s);
  }
  console.log(`  = inside ${say(room)}`);
}

await tryIt('shade.json', async () => {
  const d = await decodeShade(text('shade.json'));
  for (const k of ['hull', 'turret']) {
    const t = d[k];
    if (![...t.lo, ...t.hi].every(Number.isFinite) || t.lo.some((v, i) => !(v < t.hi[i]))) bad(`shade ${k}: box ${t.lo} ${t.hi}`);
    console.log(`  shade ${k}: ${t.size.join(' x ')}`);
  }
});
if (has('proxy.json')) {
  await tryIt('proxy.json', async () => {
    const d = decodeProxy(text('proxy.json'));
    for (const f of FRAMES) {
      if (!d[f]) bad(`proxy.json: no ${f}`);
      else if (!finite(d[f].pos)) bad(`proxy.json ${f}: NaN`);
    }
    console.log(`  shadow bodies: ${FRAMES.filter((f) => d[f]).map((f) => `${f} ${num(d[f].ix.length / 3)}`).join(', ')} triangles`);
  });
} else notes.push('no proxy.json');

const listed = meta.probes && !Array.isArray(meta.probes) ? meta.probes : {};
for (const p of new Set(inside.map((n) => meta.sets[n].probe).filter(Boolean))) {
  const f = listed[p] || `probe_${p}.json`;
  if (!has(f)) {
    notes.push(`no ${f}`);
    continue;
  }
  await tryIt(f, async () => {
    const b = fromBase64(JSON.parse(text(f)).b64);
    if (String.fromCharCode(...b.subarray(0, 2)) !== '#?') bad(`${f}: not a Radiance picture`);
  });
}

if (!has('grain.webp')) bad('grain.webp: missing');
else checkPicture('grain.webp', 0);
let sizes = 0;
const lit = {}; // size -> inside sets with a light map
for (const [size, side] of [['2k', 2048], ['4k', 4096]]) {
  if (!has(size)) {
    notes.push(`no ${size} folder`);
    continue;
  }
  sizes++;
  lit[size] = new Set();
  let bytes = 0;
  for (const n of names) {
    for (const k of ['c', 'n', 'o']) {
      const f = `${size}/${n}_${k}.webp`;
      if (!has(f)) bad(`${f}: missing`);
      else {
        checkPicture(f, side);
        bytes += fs.statSync(path.join(dir, f)).size;
      }
    }
    if (!meta.sets[n].light) continue;
    const l = ['g', 'l'].map((k) => `${size}/${n}_${k}.webp`).find(has);
    if (!l) notes.push(`${size}/${n}: no light map`);
    else {
      lit[size].add(n);
      checkPicture(l, 0);
      bytes += fs.statSync(path.join(dir, l)).size;
    }
  }
  console.log(`  ${size}: ${(bytes / 1048576).toFixed(1)} MB of pictures`);
}
if (!sizes) bad('no pictures at all');
if (sizes === 2) {
  for (const n of inside) {
    if (lit['2k'].has(n) !== lit['4k'].has(n)) bad(`${n}: a light map in ${lit['2k'].has(n) ? '2k' : '4k'} only`);
  }
} else if (lit['4k']) bad('a 4k folder without the 2k one: the respawn hangar and most machines take 2k');

for (const s of notes) console.log(`  note: ${s}`);
for (const s of errors) console.error(`  WRONG: ${s}`);
console.log(errors.length ? `${errors.length} errors` : 'the pack is sound');
process.exit(errors.length ? 1 : 0);
