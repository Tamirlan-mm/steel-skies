// Tiger 131: the model pack. Fetches the files, has them decoded in a worker
// (decode.worker.js; on the page itself when no worker can start), builds the
// geometries and puts the atlases on a renderer.
//
// What stays in memory: the geometry arrays (once, shared by both renderers)
// and the COMPRESSED pictures. A decoded 4K picture is 64 MB, so pictures are
// decoded one at a time, uploaded, and let go; a lost context decodes again.
import * as THREE from 'three';
import { mediaUrl } from '../../core/assets.js';
import { markShared } from '../../core/materials.js';
import * as decoder from './decode.worker.js';

// a new bake gets a new folder, so a cached old file never meets a new one
export const PACK_DIR = 'tiger131/v1/';
const NET_JOBS = 4;
const HELLO_MS = 6000;    // a worker silent for this long is taken as blocked
const IDLE_MS = 15000;    // ...and one with nothing to do is let go
const FRAMES = ['hull', 'turret', 'gun', 'recoil'];

// ---------------------------------------------------------------------------
// the network: a few files at a time, one more try on a dropped connection
// ---------------------------------------------------------------------------
const net = { active: 0, line: [] };
function lane(fn) {
  return new Promise((resolve, reject) => {
    net.line.push({ fn, resolve, reject });
    pump();
  });
}
function pump() {
  while (net.active < NET_JOBS && net.line.length) {
    const j = net.line.shift();
    net.active++;
    j.fn().then(j.resolve, j.reject).finally(() => {
      net.active--;
      pump();
    });
  }
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// The file as a Blob. optional: null when the host does not have it (a dev
// server answers a missing file with the index page, status 200). An error from
// here says `missing`: the file did not come, which is no fault of the model's
// and may be asked for again later; `final` when the host says it has none.
function fetchBlob(rel, optional = false) {
  return lane(async () => {
    let res = null;
    for (let go = 0; ; go++) {
      try {
        res = await fetch(mediaUrl(PACK_DIR + rel), { priority: 'low' });
        const ok = res.ok && !/text\/html/i.test(res.headers.get('content-type') || '');
        if (ok) return await res.blob();
        if (optional && (res.ok || res.status === 404 || res.status === 403)) return null;
        if (res.ok || res.status < 500) throw Object.assign(new Error(`${rel}: ${res.ok ? 'not on this host' : res.status}`), { final: true });
        throw new Error(`${rel}: ${res.status}`);
      } catch (e) {
        if (e.final || go >= 1) {
          if (optional) return null;
          throw Object.assign(e instanceof Error ? e : new Error(String(e)), { missing: true, message: e.final ? e.message : `${rel}: ${(e && e.message) || e}` });
        }
        await wait(1200);
      }
    }
  });
}

// ---------------------------------------------------------------------------
// the decoder: a worker, or this thread
// ---------------------------------------------------------------------------
let worker = null; // null: not started; false: cannot start here
let jobId = 0;
let restAt = 0;
// on the page: hand the frame back whenever 8 ms are used up
async function rest() {
  if (performance.now() - restAt < 8) return;
  await wait(0);
  restAt = performance.now();
}
const here = (op, blob, opt) => decoder.run(op, blob, opt, rest);

function startWorker() {
  if (worker !== null) return worker || null;
  worker = false;
  if (typeof Worker !== 'function' || globalThis.__STEEL_SKIES_TIGER_WORKER__ === false) return null;
  try {
    const w = new Worker(new URL('./decode.worker.js', import.meta.url), { type: 'module' });
    const W = { w, jobs: new Map(), hello: 0, idle: 0 };
    W.hello = setTimeout(() => loseWorker(W, 'no answer'), HELLO_MS);
    w.onmessage = (ev) => {
      const m = ev.data || {};
      clearTimeout(W.hello);
      W.hello = 0;
      const j = W.jobs.get(m.id);
      if (!j) {
        if (m.result && m.result.close) m.result.close();
        return;
      }
      W.jobs.delete(m.id);
      restWorker(W);
      if (m.error) j.reject(new Error(m.error));
      else j.resolve(m.result);
    };
    w.onerror = (ev) => {
      if (ev && ev.preventDefault) ev.preventDefault();
      loseWorker(W, (ev && ev.message) || 'could not start');
    };
    w.onmessageerror = () => loseWorker(W, 'unreadable answer');
    worker = W;
  } catch (e) {
    worker = false;
  }
  return worker || null;
}

// whatever it was working on is done on the page instead
function loseWorker(W, why) {
  clearTimeout(W.hello);
  clearTimeout(W.idle);
  if (worker === W) worker = false;
  W.why = why;
  try { W.w.terminate(); } catch (e) { /* gone already */ }
  const jobs = [...W.jobs.values()];
  W.jobs.clear();
  for (const j of jobs) here(j.op, j.blob, j.opt).then(j.resolve, j.reject);
}

function restWorker(W) {
  clearTimeout(W.idle);
  if (W.jobs.size) return;
  W.idle = setTimeout(() => {
    if (W.jobs.size || worker !== W) return;
    W.w.terminate();
    worker = null; // the next job starts a new one
  }, IDLE_MS);
}

// (an error names the file: out of a worker comes only its text)
function decode(op, file, blob, opt = {}) {
  return send(op, blob, opt).catch((e) => {
    throw new Error(`${file}: ${(e && e.message) || e}`);
  });
}
function send(op, blob, opt) {
  const W = startWorker();
  if (!W) return here(op, blob, opt);
  return new Promise((resolve, reject) => {
    const id = ++jobId;
    W.jobs.set(id, { op, blob, opt, resolve, reject });
    clearTimeout(W.idle);
    try {
      W.w.postMessage({ id, op, blob, opt });
    } catch (e) {
      loseWorker(W, 'could not post');
    }
  });
}
// 'worker' | 'page' | 'idle', for the debug handle
export const decoderKind = () => (worker ? 'worker' : worker === false ? 'page' : 'idle');

// ---------------------------------------------------------------------------
// geometry
// ---------------------------------------------------------------------------
function makeGeometry(d) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(d.pos, 3));
  if (d.nor) g.setAttribute('normal', new THREE.BufferAttribute(d.nor, 4, true));
  if (d.uv) g.setAttribute('uv', new THREE.BufferAttribute(d.uv, 2, true));
  g.setIndex(new THREE.BufferAttribute(d.ix, 1));
  if (d.box) {
    g.boundingBox = new THREE.Box3(new THREE.Vector3(d.box[0], d.box[1], d.box[2]), new THREE.Vector3(d.box[3], d.box[4], d.box[5]));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
  } else {
    g.computeBoundingBox();
    g.computeBoundingSphere();
  }
  return markShared(g);
}

function makeGroup(d) {
  if (!FRAMES.includes(d.frame)) throw new Error(`group ${d.name}: frame ${d.frame}`);
  return {
    name: d.name,
    frame: d.frame,
    geometry: makeGeometry(d),
    layout: d.layout,
    pivot: d.pivot ? {
      p: new THREE.Vector3().fromArray(d.pivot.p),
      a: new THREE.Vector3().fromArray(d.pivot.a).normalize(),
    } : null,
  };
}

// The same arrays under a geometry of its own for one renderer: dispose() then
// frees that renderer's buffers and leaves the other renderer's alone (three
// keys a buffer by renderer and attribute, and frees by geometry).
function ownGeometry(g) {
  const o = new THREE.BufferGeometry();
  for (const k of Object.keys(g.attributes)) o.setAttribute(k, g.attributes[k]);
  o.setIndex(g.index);
  o.boundingBox = g.boundingBox;
  o.boundingSphere = g.boundingSphere;
  return markShared(o);
}
const ownGroups = (list) => list.map((g) => ({ ...g, geometry: ownGeometry(g.geometry) }));

// ---------------------------------------------------------------------------
// the pack
// ---------------------------------------------------------------------------
// Shared by both sizes: everything but the atlases. The inside sets are listed
// from the start (light, probe) but empty until loadInside() fills them in:
// the outside is wanted first, and they are half of the download.
let base = null;
const sizes = new Map(); // '2k' | '4k' -> Promise<pack>

async function loadBase() {
  const meta = JSON.parse(await (await fetchBlob('tank.json')).text());
  const names = Object.keys(meta.sets || {});
  const outside = names.filter((n) => !meta.sets[n].light);
  if (!outside.length) throw new Error('tank.json lists no outside set');
  const sets = new Map();
  for (const n of names) {
    const info = meta.sets[n];
    sets.set(n, { name: n, light: info.light || 0, probe: info.probe || null, groups: [], extra: {}, ready: false });
  }
  const mid = new Map();
  const probes = new Map();
  const put = async (n, into, file, optional) => {
    const blob = await fetchBlob(file, optional);
    if (!blob) return false;
    const d = await decode('set', file, blob);
    if (!d.groups.length) throw new Error(`${file}: no groups`);
    const s = into.get(n) || { ...sets.get(n), name: n };
    s.groups = d.groups.map(makeGroup);
    s.extra = d.extra;
    s.ready = true;
    into.set(n, s);
    return true;
  };
  const jobs = outside.map((n) => put(n, sets, `${n}.json`, false));
  // the reduced meshes come as a whole family: the first one tells
  jobs.push((async () => {
    if (!(await put(outside[0], mid, `${outside[0]}_mid.json`, true))) return;
    await Promise.all(outside.slice(1).map((n) => put(n, mid, `${n}_mid.json`, true)));
    // one missing would be a hole in the tank
    if (mid.size < outside.length) mid.clear();
  })());
  const wantProbes = new Set(names.map((n) => meta.sets[n].probe).filter(Boolean));
  const list = meta.probes && !Array.isArray(meta.probes) ? meta.probes : {};
  for (const p of wantProbes) {
    jobs.push(fetchBlob(list[p] || `probe_${p}.json`, true).then(async (b) => {
      if (b) probes.set(p, { bytes: decoder.fromBase64(JSON.parse(await b.text()).b64) });
    }));
  }
  const shade = fetchBlob('shade.json').then((b) => decode('shade', 'shade.json', b));
  const grain = fetchBlob('grain.webp');
  const proxy = fetchBlob('proxy.json', true).then(async (b) => {
    if (!b) return null;
    const raw = JSON.parse(await b.text());
    const d = await decode('proxy', 'proxy.json', b);
    const out = {};
    for (const k of Object.keys(d)) out[k] = { ...raw[k], geometry: makeGeometry(d[k]) };
    return out;
  });
  const all = await Promise.all([shade, grain, proxy, ...jobs]);
  return {
    meta, sets, mid, probes, shade: all[0], grainFile: all[1], proxy: all[2],
    outside, inside: names.filter((n) => meta.sets[n].light),
  };
}

const files = new Map(); // '<size>/<set>' -> Promise<{ c, n, o, l, layers }>
// (an inside set that the host has only small comes small: the 4K outside is
// on the tank by then and stays)
function fetchFiles(size, set) {
  const key = `${size}/${set.name}`;
  let p = files.get(key);
  if (p) return p;
  p = (async () => {
    const at = `${size}/${set.name}_`;
    // the light: three grey layers in one picture, or the older colour one
    const light = async () => {
      if (!set.light) return { l: null, layers: false };
      const g = await fetchBlob(`${at}g.webp`, true);
      return g ? { l: g, layers: false } : { l: await fetchBlob(`${at}l.webp`, true), layers: true };
    };
    try {
      const [c, n, o, l] = await Promise.all([fetchBlob(`${at}c.webp`), fetchBlob(`${at}n.webp`), fetchBlob(`${at}o.webp`), light()]);
      return { c, n, o, ...l };
    } catch (e) {
      if (size === '4k' && set.light && e.final) return fetchFiles('2k', set);
      throw e;
    }
  })();
  files.set(key, p);
  p.catch(() => files.delete(key));
  return p;
}

/**
 * The pack with the atlases of one size ('2k' | '4k'): the outside complete, the
 * inside sets listed but empty. Both sizes share every geometry.
 *   sets, mid   Map name -> { name, light, probe, groups, extra, ready }
 *   shade       { hull: { size, lo, hi, data }, turret }  (model frame)
 *   proxy       null, or per frame the file's record plus .geometry
 *   probes      Map name -> { bytes } (a Radiance .hdr file)
 *   grainFile   Blob · meta (tank.json) · outside, inside: set names
 *   size        the size really in hand ('2k' when the host has no 4k)
 */
export function fetchPack(size) {
  let p = sizes.get(size);
  if (p) return p;
  if (!base) {
    base = loadBase();
    base.catch(() => { base = null; });
  }
  p = base.then(async (b) => {
    try {
      await Promise.all(b.outside.map((n) => fetchFiles(size, b.sets.get(n))));
    } catch (e) {
      // a host that carries only the small atlases: those, on every machine
      if (size === '4k' && e.final) return fetchPack('2k');
      throw e;
    }
    return { ...b, size };
  });
  sizes.set(size, p);
  p.catch(() => sizes.delete(size));
  return p;
}

const insides = new Map(); // set -> Promise
// The geometry and the pictures of some inside sets (all of them by default).
export function loadInside(pack, names = pack.inside) {
  return Promise.all(names.filter((n) => pack.inside.includes(n)).map((n) => {
    const set = pack.sets.get(n);
    let p = insides.get(n);
    if (!p) {
      p = fetchBlob(`${n}.json`).then((b) => decode('set', `${n}.json`, b)).then((d) => {
        set.groups = d.groups.map(makeGroup);
        set.extra = d.extra;
        set.ready = true;
      });
      insides.set(n, p);
      p.catch(() => insides.delete(n));
    }
    return Promise.all([p, fetchFiles(pack.size, set)]);
  }));
}

// A renderer's own view of the pack (ownGeometry); refresh(name) takes over an
// inside set that has arrived since. dispose() frees that renderer's buffers.
export function packView(pack) {
  const sets = new Map();
  const mid = new Map();
  for (const [n, s] of pack.sets) sets.set(n, { ...s, groups: ownGroups(s.groups) });
  for (const [n, s] of pack.mid) mid.set(n, { ...s, groups: ownGroups(s.groups) });
  let proxy = null;
  if (pack.proxy) {
    proxy = {};
    for (const k of Object.keys(pack.proxy)) proxy[k] = { ...pack.proxy[k], geometry: ownGeometry(pack.proxy[k].geometry) };
  }
  return {
    ...pack, sets, mid, proxy,
    refresh(name) {
      const from = pack.sets.get(name);
      const to = sets.get(name);
      if (!from || !to || to.ready || !from.ready) return to || null;
      to.groups = ownGroups(from.groups);
      to.extra = from.extra;
      to.ready = true;
      return to;
    },
    dispose() {
      for (const m of [sets, mid]) for (const s of m.values()) for (const g of s.groups) g.geometry.dispose();
      if (proxy) for (const k of Object.keys(proxy)) proxy[k].geometry.dispose();
    },
  };
}

// ---------------------------------------------------------------------------
// textures
// ---------------------------------------------------------------------------
// bytes sent per frame while a battle is drawing: one 256-row band of a 4K atlas
const BAND_BYTES = 4 * 1024 * 1024;
const _src = new THREE.Vector2();
const _box = new THREE.Box2();

function nextFrame() {
  return new Promise((resolve) => {
    // a hidden tab draws no frames; the upload goes on there slowly
    let done = false;
    const go = () => {
      if (!done) {
        done = true;
        clearTimeout(t);
        resolve();
      }
    };
    const t = setTimeout(go, 250);
    if (typeof requestAnimationFrame === 'function') requestAnimationFrame(go);
  });
}
const nextTask = () => wait(0);

function atlas(srgb, renderer) {
  const t = new THREE.Texture();
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false; // decodeImage turned it
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return markShared(t);
}

// The textures of a set without a picture yet (version 0: three samples black).
// Materials can be built on them at once; uploadSet({ into }) fills them.
export function emptyTextures(set, renderer) {
  return { c: atlas(true, renderer), n: atlas(false, renderer), o: atlas(false, renderer), l: set.light ? atlas(false, renderer) : null };
}

// One picture onto the card, then the decoded copy is let go. Whole: one call.
// Banded: storage first, then rows a few MB per frame. generateMipmaps has to be
// true when the storage is made (that fixes the number of levels) and again for
// the last band (that fills them); three only looks at it at those two moments.
async function upload(renderer, tex, bmp, bands, wanted, tick) {
  const w = bmp.width;
  const h = bmp.height;
  const size = { width: w, height: h };
  try {
    if (!bands()) {
      tex.image = bmp;
      tex.source.dataReady = true;
      tex.needsUpdate = true;
      renderer.initTexture(tex);
      await nextTask();
      return wanted();
    }
    tex.image = size;
    tex.source.dataReady = false;
    tex.needsUpdate = true;
    renderer.initTexture(tex);
    const src = new THREE.Texture(bmp);
    const max = renderer.capabilities.maxTextureSize;
    if (w > max || h > max) throw new Error(`atlas ${w}x${h}, the card takes ${max}`);
    const rows = Math.max(16, Math.floor(BAND_BYTES / (w * 4)));
    for (let y = 0; y < h;) {
      await tick();
      if (!wanted()) return false;
      // the hold may have begun or ended meanwhile: then all the rest at once
      const n = bands() ? Math.min(rows, h - y) : h - y;
      tex.generateMipmaps = y + n >= h;
      _box.min.set(0, y);
      _box.max.set(w, y + n);
      renderer.copyTextureToTexture(src, tex, _box, _src.set(0, y), 0);
      y += n;
    }
    return wanted();
  } finally {
    tex.generateMipmaps = true;
    // nothing may ever upload a closed picture: three makes empty storage of
    // this if the context is lost, and index.js starts over then
    if (tex.image === bmp || tex.image === size) {
      tex.image = size;
      tex.source.dataReady = false;
    }
    bmp.close();
  }
}

// a light map this set has no file for: an even, half-bright compartment
const flatLight = () => createImageBitmap(new ImageData(new Uint8ClampedArray([150, 60, 60, 255]), 1, 1));

/**
 * The atlases of one set on one renderer: { c, n, o, l } (l null outside), all
 * with mip levels. Null when stillWanted() turned false on the way; what was
 * made for this call is freed then, textures handed in through `into` are not.
 *   bands        false: a picture per task (nobody is drawing); true: a few MB
 *                per frame; or a function, asked before every step
 *   tick         what a banded step waits for (default: the next frame)
 */
export async function uploadSet(pack, setName, renderer, { bands = false, stillWanted = null, into = null, tick = nextFrame } = {}) {
  const set = pack.sets.get(setName);
  if (!set) throw new Error(`no set ${setName}`);
  const banded = typeof bands === 'function' ? bands : () => !!bands;
  const wanted = stillWanted || (() => true);
  const f = await fetchFiles(pack.size, set);
  const t = into || emptyTextures(set, renderer);
  try {
    for (const k of ['c', 'n', 'o', 'l']) {
      if (!t[k]) continue;
      if (!wanted()) break;
      const bmp = f[k] ? await decode('image', `${pack.size}/${setName} ${k}`, f[k], { layers: k === 'l' && f.layers }) : await flatLight();
      if (!wanted()) {
        bmp.close();
        break;
      }
      await upload(renderer, t[k], bmp, banded, wanted, tick);
    }
  } catch (e) {
    if (!into) disposeTextures(t);
    throw e;
  }
  if (!wanted()) {
    if (!into) disposeTextures(t);
    return null;
  }
  return t;
}

// the fine paint grain: one small tiling picture, whole
export async function uploadGrain(pack, renderer) {
  const t = atlas(false, renderer);
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.RepeatWrapping;
  await upload(renderer, t, await decode('image', 'grain.webp', pack.grainFile), () => false, () => true, nextTask);
  return t;
}

export function disposeTextures(set) {
  if (!set) return;
  if (set.isTexture) {
    set.dispose();
    return;
  }
  for (const k of Object.keys(set)) if (set[k] && set[k].isTexture) set[k].dispose();
}
