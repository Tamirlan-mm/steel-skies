// Tiger 131: the model pack. Fetches the files, has them decoded in workers
// (cook.worker.js; on the page itself when none can start), builds the
// geometries and puts the atlases on a renderer.
//
// What stays in memory: the geometry arrays (once, shared by both renderers)
// and the COMPRESSED pictures. A decoded 4K picture is 64 MB, so pictures are
// decoded one or two at a time, uploaded, and let go; a lost context decodes
// again.
import * as THREE from 'three';
import { mediaUrl } from '../../core/assets.js';
import { markShared } from '../../core/materials.js';
import * as decoder from './cook.worker.js';

// a new bake gets a new folder, so a cached old file never meets a new one
export const PACK_DIR = 'tiger131/v2/';
const NET_JOBS = 4;
const HELLO_MS = 6000;    // a worker silent for this long is taken as blocked
const IDLE_MS = 15000;    // ...and one with nothing to do is let go
const FRAMES = ['hull', 'turret', 'gun', 'recoil'];
// The inside: the turret first (three of the five seats look into it), then the
// two seats in front, then the stowage. The engine room has no seat: nothing of
// it is asked for.
export const INSIDE_SETS = ['turin', 'liner', 'front', 'bay'];
// the lids that are modelled open, shut (rig.js LIDS): the light mesh is one piece
const SHUT = { cupola_lid: 106, loader_lid: -90 };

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
// tank.json may list what there is (`files`): then nothing is asked for in vain.
let listed = null;
function fetchBlob(rel, optional = false) {
  if (optional && listed && !listed.has(rel)) return Promise.resolve(null);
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
// the decoders: workers, or this thread
// ---------------------------------------------------------------------------
// Two where the machine has cores to spare: a 4K picture is a tenth of a second
// and more, and there are fifteen of them behind the loading screen.
const CROWD = typeof navigator !== 'undefined' && navigator.hardwareConcurrency >= 8 ? 2 : 1;
let workers = []; // false: none can start here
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
  if (typeof Worker !== 'function' || globalThis.__STEEL_SKIES_TIGER_WORKER__ === false) {
    workers = false;
    return null;
  }
  try {
    const w = new Worker(new URL('./cook.worker.js', import.meta.url), { type: 'module' });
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
    workers.push(W);
    return W;
  } catch (e) {
    workers = false;
    return null;
  }
}

// the one with the least to do; one more is started before two wait
function freeWorker() {
  if (!workers) return null;
  let best = null;
  for (const W of workers) if (!best || W.jobs.size < best.jobs.size) best = W;
  if ((!best || best.jobs.size) && workers.length < CROWD) return startWorker() || best;
  return best;
}

// whatever it was working on is done on the page instead
function loseWorker(W, why) {
  clearTimeout(W.hello);
  clearTimeout(W.idle);
  W.why = why;
  try { W.w.terminate(); } catch (e) { /* gone already */ }
  if (workers) {
    workers = workers.filter((o) => o !== W);
    if (!workers.length) workers = false;
  }
  const jobs = [...W.jobs.values()];
  W.jobs.clear();
  for (const j of jobs) here(j.op, j.blob, j.opt).then(j.resolve, j.reject);
}

function restWorker(W) {
  clearTimeout(W.idle);
  if (W.jobs.size) return;
  W.idle = setTimeout(() => {
    if (W.jobs.size || !workers || !workers.includes(W)) return;
    W.w.terminate();
    workers = workers.filter((o) => o !== W); // the next job starts a new one
  }, IDLE_MS);
}

// (an error names the file: out of a worker comes only its text)
function decode(op, file, blob, opt = {}) {
  return send(op, blob, opt).catch((e) => {
    throw new Error(`${file}: ${(e && e.message) || e}`);
  });
}
function send(op, blob, opt) {
  const W = freeWorker();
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
// the memory of a picture that is on the card, for the next one
function giveBack(pic) {
  const W = workers && workers[0];
  if (!W) return;
  const list = pic.levels.map((l) => l.data.buffer);
  try {
    W.w.postMessage({ back: list }, list);
  } catch (e) {
    /* let go here, then */
  }
}
// 'worker' | 'page' | 'idle', for the debug handle
export const decoderKind = () => (!workers ? 'page' : workers.length ? 'worker' : 'idle');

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
  listed = Array.isArray(meta.files) && meta.files.length ? new Set(meta.files) : null;
  const names = Object.keys(meta.sets || {});
  const outside = names.filter((n) => !meta.sets[n].light);
  if (!outside.length) throw new Error('tank.json lists no outside set');
  const sets = new Map();
  for (const n of names) {
    const info = meta.sets[n];
    sets.set(n, { name: n, light: info.light || 0, layerScale: Array.isArray(info.layers) && info.layers.length === 3 ? info.layers : null, probe: info.probe || null, groups: [], extra: {}, ready: false });
  }
  const mid = new Map();
  const low = new Map();
  const shut = { ...SHUT };
  for (const k of Object.keys(shut)) if (meta.lids && meta.lids[k]) [shut[k]] = meta.lids[k];
  const probes = new Map();
  const put = async (n, into, file, optional) => {
    const blob = await fetchBlob(file, optional);
    if (!blob) return false;
    // the third level is worked out of the second unless the pack brings its own
    const d = await decode('set', file, blob, { light: into === mid && !meta.low, shut });
    if (d.light && d.light.length) low.set(n, { ...sets.get(n), groups: d.light.map(makeGroup), extra: {}, ready: true });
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
    if (meta.low) await Promise.all(outside.map((n) => put(n, low, `${n}_low.json`, true)));
    if (low.size < outside.length) low.clear();
  })());
  const wantProbes = new Set(INSIDE_SETS.map((n) => meta.sets[n] && meta.sets[n].probe).filter(Boolean));
  const list = meta.probes && !Array.isArray(meta.probes) ? meta.probes : {};
  for (const p of wantProbes) {
    // (a pack that names its probes has no others)
    if (Object.keys(list).length && !list[p]) continue;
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
    meta, sets, mid, low, probes, shade: all[0], grainFile: all[1], proxy: all[2],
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
 *   sets, mid, low  Map name -> { name, light, probe, groups, extra, ready }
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
  const low = new Map();
  for (const [n, s] of pack.sets) sets.set(n, { ...s, groups: ownGroups(s.groups) });
  for (const [n, s] of pack.mid) mid.set(n, { ...s, groups: ownGroups(s.groups) });
  for (const [n, s] of pack.low) low.set(n, { ...s, groups: ownGroups(s.groups) });
  let proxy = null;
  if (pack.proxy) {
    proxy = {};
    for (const k of Object.keys(pack.proxy)) proxy[k] = { ...pack.proxy[k], geometry: ownGeometry(pack.proxy[k].geometry) };
  }
  return {
    ...pack, sets, mid, low, proxy,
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
      for (const m of [sets, mid, low]) for (const s of m.values()) for (const g of s.groups) g.geometry.dispose();
      if (proxy) for (const k of Object.keys(proxy)) proxy[k].geometry.dispose();
    },
  };
}

// ---------------------------------------------------------------------------
// textures
// ---------------------------------------------------------------------------
// Bytes sent per frame while a battle is drawing. A copy of this size out of
// plain memory is a fraction of a millisecond for the page and for the browser's
// own graphics process.
const BAND_BYTES = 2 * 1024 * 1024;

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

// A whole picture in one call: only while nobody is drawing.
async function uploadBitmap(renderer, tex, bmp) {
  const size = { width: bmp.width, height: bmp.height };
  try {
    tex.image = bmp;
    tex.source.dataReady = true;
    tex.needsUpdate = true;
    renderer.initTexture(tex);
    await nextTask();
  } finally {
    // nothing may ever upload a closed picture: three makes empty storage of
    // this if the context is lost, and index.js starts over then
    tex.image = size;
    tex.source.dataReady = false;
    bmp.close();
  }
}

// The levels a worker has made (cook.worker.js), a few rows per frame. three
// makes the empty storage; the rows go past it, because its own copy between
// textures asks the card five questions each time, and every question waits until
// the graphics process has done all it was given before.
async function uploadLevels(renderer, tex, pic, bands, wanted, tick) {
  const { w, h, levels } = pic;
  const max = renderer.capabilities.maxTextureSize;
  if (w > max || h > max) throw new Error(`atlas ${w}x${h}, the card takes ${max}`);
  tex.image = { width: w, height: h };
  tex.mipmaps = levels.map((l) => ({ width: l.w, height: l.h, data: null }));
  tex.generateMipmaps = false;
  tex.source.dataReady = false;
  tex.needsUpdate = true;
  renderer.initTexture(tex);
  const gl = renderer.getContext();
  const { state } = renderer;
  let l = 0;
  let y = 0;
  while (l < levels.length) {
    await tick();
    if (!wanted() || gl.isContextLost()) return;
    const to = renderer.properties.get(tex).__webglTexture;
    if (!to) return;
    state.activeTexture(gl.TEXTURE0);
    state.bindTexture(gl.TEXTURE_2D, to);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    // the hold may have begun or ended meanwhile: then all the rest at once
    let room = bands() ? BAND_BYTES : Infinity;
    while (l < levels.length && room > 0) {
      const v = levels[l];
      const row = v.w * 4;
      const n = Math.min(v.h - y, Math.max(1, Math.floor(room / row)));
      gl.texSubImage2D(gl.TEXTURE_2D, l, 0, y, v.w, n, gl.RGBA, gl.UNSIGNED_BYTE, v.data, y * row);
      room -= n * row;
      y += n;
      if (y >= v.h) {
        l++;
        y = 0;
      }
    }
  }
  giveBack(pic);
}

// a light map this set has no file for: an even, half-bright compartment
const flatLight = () => createImageBitmap(new ImageData(new Uint8ClampedArray([150, 60, 60, 255]), 1, 1));

// As a bitmap while nobody draws (the card makes the levels), as bytes with their
// levels while a battle runs. A browser whose workers cannot read a picture back
// gets bitmaps all the way.
let noLevels = false;
async function picture(file, blob, opt, bands) {
  if (bands() && !noLevels) {
    try {
      return await decode('levels', file, blob, opt);
    } catch (e) {
      noLevels = true;
    }
  }
  return decode('image', file, blob, opt);
}
async function put(renderer, tex, pic, again, bands, wanted, tick) {
  // (unpacked for the loading screen, and the battle has begun meanwhile)
  if (pic.close && pic.width > 64 && bands() && !noLevels) {
    pic.close();
    pic = await again();
  }
  if (!wanted()) {
    if (pic.close) pic.close();
    return;
  }
  if (pic.levels) await uploadLevels(renderer, tex, pic, bands, wanted, tick);
  else await uploadBitmap(renderer, tex, pic);
}

/**
 * The atlases of one set on one renderer: { c, n, o, l } (l null outside), all
 * with mip levels. Null when stillWanted() turned false on the way; what was
 * made for this call is freed then, textures handed in through `into` are not.
 *   bands        false: a picture per task (nobody is drawing); true: a little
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
  const list = ['c', 'n', 'o', 'l'].filter((k) => t[k]);
  const get = (k) => (f[k] ? picture(`${pack.size}/${setName} ${k}`, f[k], { layers: k === 'l' && f.layers, srgb: k === 'c' }, banded) : flatLight());
  let next = null;
  try {
    for (let i = 0; i < list.length && wanted(); i++) {
      const k = list[i];
      const p = next || get(k);
      // the next one is unpacked meanwhile, while there is nobody to disturb
      next = CROWD > 1 && !banded() && i + 1 < list.length ? get(list[i + 1]) : null;
      if (next) next.catch(() => {});
      await put(renderer, t[k], await p, () => get(k), banded, wanted, tick);
    }
  } catch (e) {
    if (!into) disposeTextures(t);
    throw e;
  } finally {
    if (next) next.then((q) => { if (q.close) q.close(); }, () => {});
  }
  if (t.l) t.l.userData.none = !f.l;
  if (!wanted()) {
    if (!into) disposeTextures(t);
    return null;
  }
  return t;
}

// the fine paint grain: one small tiling picture
export async function uploadGrain(pack, renderer, { bands = false, stillWanted = null, tick = nextFrame } = {}) {
  const t = atlas(false, renderer);
  t.wrapS = THREE.RepeatWrapping;
  t.wrapT = THREE.RepeatWrapping;
  const banded = typeof bands === 'function' ? bands : () => !!bands;
  const get = () => picture('grain.webp', pack.grainFile, {}, banded);
  await put(renderer, t, await get(), get, banded, stillWanted || (() => true), tick);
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
