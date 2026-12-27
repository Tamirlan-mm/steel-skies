// Tiger 131: what has to be worked out from the files once they are unpacked, so
// that nothing of it is left for a frame of a running battle. Runs in the workers
// that pack.js starts, on top of decode.worker.js (whose jobs it passes on), and
// on the page itself where no worker can start. No three, no DOM.
//
//   'levels'  an atlas as bytes, every mip level made here: the card then only
//             takes rows, a few at a time, and never has to build a chain of its
//             own out of 64 MB in the middle of a frame
//   'set'     with opt.light: the third level of detail out of the second
import { run as decode, decodeImage } from './decode.worker.js';

// ---------------------------------------------------------------------------
// an atlas and its mip levels
// ---------------------------------------------------------------------------
const STRIP = 256; // rows read back at a time
let toLinear = null; // 8 bit sRGB -> 0..65535
let toSrgb = null;   // the sum of four of those >> 4 -> 8 bit sRGB
function tables() {
  if (toLinear) return;
  toLinear = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    const c = i / 255;
    toLinear[i] = Math.round(65535 * (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  }
  toSrgb = new Uint8Array(16384);
  for (let i = 0; i < 16384; i++) {
    const l = i / 16383.75;
    toSrgb[i] = Math.round(255 * (l <= 0.0031308 ? l * 12.92 : 1.055 * l ** (1 / 2.4) - 0.055));
  }
}

const spare = []; // buffers that came back from the page
function room(bytes) {
  const i = spare.findIndex((b) => b.byteLength === bytes);
  return new Uint8Array(i < 0 ? bytes : spare.splice(i, 1)[0]);
}

// half the size, the mean of 2 x 2 (colour: of the light, as a card does it)
function halve(src, w, h, srgb) {
  const W = Math.max(1, w >> 1);
  const H = Math.max(1, h >> 1);
  const out = room(W * H * 4);
  const dx = w > 1 ? 4 : 0;
  const dy = h > 1 ? w * 4 : 0;
  let o = 0;
  for (let y = 0; y < H; y++) {
    let a = (h > 1 ? y * 2 : 0) * w * 4;
    for (let x = 0; x < W; x++, a += 2 * dx, o += 4) {
      const b = a + dx;
      const c = a + dy;
      const d = c + dx;
      if (srgb) {
        out[o] = toSrgb[(toLinear[src[a]] + toLinear[src[b]] + toLinear[src[c]] + toLinear[src[d]]) >> 4];
        out[o + 1] = toSrgb[(toLinear[src[a + 1]] + toLinear[src[b + 1]] + toLinear[src[c + 1]] + toLinear[src[d + 1]]) >> 4];
        out[o + 2] = toSrgb[(toLinear[src[a + 2]] + toLinear[src[b + 2]] + toLinear[src[c + 2]] + toLinear[src[d + 2]]) >> 4];
      } else {
        out[o] = (src[a] + src[b] + src[c] + src[d] + 2) >> 2;
        out[o + 1] = (src[a + 1] + src[b + 1] + src[c + 1] + src[d + 1] + 2) >> 2;
        out[o + 2] = (src[a + 2] + src[b + 2] + src[c + 2] + src[d + 2] + 2) >> 2;
      }
      out[o + 3] = 255;
    }
  }
  return { w: W, h: H, data: out };
}

// -> { w, h, levels: [{ w, h, data }] }, bottom row first, alpha 255 throughout
export async function imageLevels(blob, { layers = false, srgb = false } = {}) {
  if (typeof OffscreenCanvas !== 'function') throw new Error('no canvas here');
  tables();
  const bmp = await decodeImage(blob, layers);
  const w = bmp.width;
  const h = bmp.height;
  const data = room(w * h * 4);
  try {
    const c = new OffscreenCanvas(w, Math.min(h, STRIP)).getContext('2d', { willReadFrequently: true, alpha: false });
    if (!c) throw new Error('no canvas here');
    c.imageSmoothingEnabled = false;
    for (let y = 0; y < h; y += STRIP) {
      const n = Math.min(STRIP, h - y);
      c.drawImage(bmp, 0, y, w, n, 0, 0, w, n);
      data.set(c.getImageData(0, 0, w, n).data, y * w * 4);
    }
  } finally {
    bmp.close();
  }
  const levels = [{ w, h, data }];
  for (let l = levels[0]; l.w > 1 || l.h > 1;) {
    l = halve(l.data, l.w, l.h, srgb);
    levels.push(l);
  }
  return { w, h, levels };
}

// ---------------------------------------------------------------------------
// the light mesh
// ---------------------------------------------------------------------------
// A tank less than 110 pixels high shows nothing under three centimetres. The
// points of the middle mesh fall into cells of that size and every cell moves to
// one place, whatever part or patch of the atlas they belong to: so no seam
// opens. What the light sees (normal, atlas place) stays apart by patch and by
// the side a point faces. Everything that stands still in one frame of the tank
// becomes one mesh; of the instances only the chain keeps rolling.
const FAR_CELL = 0.055;
const LINK_CELL = 0.13;

function turned(pivot, deg) {
  if (!pivot || !deg) return null;
  const a = (deg * Math.PI) / 180;
  const l = Math.hypot(...pivot.a) || 1;
  const [x, y, z] = pivot.a.map((v) => v / l);
  const c = Math.cos(a);
  const s = Math.sin(a);
  const t = 1 - c;
  const [px, py, pz] = pivot.p;
  const m = [
    t * x * x + c, t * x * y + s * z, t * x * z - s * y, 0,
    t * x * y - s * z, t * y * y + c, t * y * z + s * x, 0,
    t * x * z + s * y, t * y * z - s * x, t * z * z + c, 0, 0, 0, 0, 1,
  ];
  m[12] = px - (m[0] * px + m[4] * py + m[8] * pz);
  m[13] = py - (m[1] * px + m[5] * py + m[9] * pz);
  m[14] = pz - (m[2] * px + m[6] * py + m[10] * pz);
  return m;
}

// patches of the atlas: points that hang together by triangles
function patches(ix, n) {
  const up = new Uint32Array(n);
  for (let i = 0; i < n; i++) up[i] = i;
  const root = (i) => {
    while (up[i] !== i) {
      up[i] = up[up[i]];
      i = up[i];
    }
    return i;
  };
  for (let i = 0; i < ix.length; i += 3) {
    const a = root(ix[i]);
    up[root(ix[i + 1])] = a;
    up[root(ix[i + 2])] = a;
  }
  for (let i = 0; i < n; i++) up[i] = root(i);
  return up;
}

// parts: [{ g, m }] a decoded group and where it stands (null: as it lies)
function cluster(parts, cell) {
  const cells = new Map();   // place -> index into sums
  const points = new Map();  // place, patch, side -> new vertex
  const at = [];             // sums of the cells: x, y, z, count
  const v = [];              // per new vertex: cell, nx, ny, nz, u, v, count
  const index = [];
  const seen = new Set();
  let base = 0;
  for (const { g, m } of parts) {
    const n = g.pos.length / 3;
    const patch = patches(g.ix, n);
    const to = new Int32Array(n);
    const of = new Int32Array(n);
    for (let i = 0; i < n; i++) {
      let x = g.pos[3 * i];
      let y = g.pos[3 * i + 1];
      let z = g.pos[3 * i + 2];
      let p = g.nor[4 * i] / 32767;
      let q = g.nor[4 * i + 1] / 32767;
      let r = g.nor[4 * i + 2] / 32767;
      if (m) {
        [x, y, z] = [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]];
        [p, q, r] = [m[0] * p + m[4] * q + m[8] * r, m[1] * p + m[5] * q + m[9] * r, m[2] * p + m[6] * q + m[10] * r];
      }
      const place = (Math.floor(x / cell) + 512) + (Math.floor(y / cell) + 512) * 1024 + (Math.floor(z / cell) + 512) * 1048576;
      let c = cells.get(place);
      if (c === undefined) {
        c = at.length / 4;
        cells.set(place, c);
        at.push(0, 0, 0, 0);
      }
      at[4 * c] += x;
      at[4 * c + 1] += y;
      at[4 * c + 2] += z;
      at[4 * c + 3]++;
      const ap = Math.abs(p);
      const aq = Math.abs(q);
      const ar = Math.abs(r);
      const side = ap > aq && ap > ar ? (p > 0 ? 0 : 1) : aq > ar ? (q > 0 ? 2 : 3) : r > 0 ? 4 : 5;
      const key = `${c}|${base + patch[i]}|${side}`;
      let k = points.get(key);
      if (k === undefined) {
        k = v.length / 7;
        points.set(key, k);
        v.push(c, 0, 0, 0, 0, 0, 0);
      }
      const o = 7 * k;
      v[o + 1] += p;
      v[o + 2] += q;
      v[o + 3] += r;
      v[o + 4] += g.uv[2 * i];
      v[o + 5] += g.uv[2 * i + 1];
      v[o + 6]++;
      to[i] = k;
      of[i] = c;
    }
    // (a mirrored instance would turn its triangles inside out)
    const flip = m && m[0] * (m[5] * m[10] - m[9] * m[6]) - m[4] * (m[1] * m[10] - m[9] * m[2]) + m[8] * (m[1] * m[6] - m[5] * m[2]) < 0;
    for (let i = 0; i < g.ix.length; i += 3) {
      const a = g.ix[i];
      const b = g.ix[i + (flip ? 2 : 1)];
      const c = g.ix[i + (flip ? 1 : 2)];
      if (of[a] === of[b] || of[b] === of[c] || of[a] === of[c]) continue;
      // the same three corners the same way round: once is enough
      const s = [of[a], of[b], of[c]];
      const f = s.indexOf(Math.min(...s));
      const key = `${s[f]}|${s[(f + 1) % 3]}|${s[(f + 2) % 3]}`;
      if (seen.has(key)) continue;
      seen.add(key);
      index.push(to[a], to[b], to[c]);
    }
    base += n;
  }
  // only what is still used
  const slot = new Map();
  const ix = [];
  for (const k of index) {
    if (!slot.has(k)) slot.set(k, slot.size);
    ix.push(slot.get(k));
  }
  const n = slot.size;
  const pos = new Float32Array(n * 3);
  const nor = new Int16Array(n * 4);
  const uv = new Uint16Array(n * 2);
  const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  for (const [k, i] of slot) {
    const o = 7 * k;
    const c = 4 * v[o];
    const l = 32767 / (Math.hypot(v[o + 1], v[o + 2], v[o + 3]) || 1);
    for (let j = 0; j < 3; j++) {
      const q = at[c + j] / at[c + 3];
      pos[3 * i + j] = q;
      nor[4 * i + j] = Math.round(v[o + 1 + j] * l);
      box[j] = Math.min(box[j], q);
      box[j + 3] = Math.max(box[j + 3], q);
    }
    uv[2 * i] = Math.round(v[o + 4] / v[o + 6]);
    uv[2 * i + 1] = Math.round(v[o + 5] / v[o + 6]);
  }
  return { pos, nor, uv, box, ix: n < 65535 ? new Uint16Array(ix) : new Uint32Array(ix) };
}

// groups: decodeGroup's records of one set; shut: group name -> degrees about its
// pivot (the lids, as modelled some of them stand open)
export function lightGroups(set, groups, shut = {}) {
  const out = [];
  const still = new Map(); // frame -> parts
  for (const g of groups) {
    if (g.name === 'link' && g.layout) {
      out.push({ name: g.name, frame: g.frame, layout: g.layout.slice(), pivot: null, ...cluster([{ g, m: null }], LINK_CELL) });
      continue;
    }
    const list = still.get(g.frame) || still.set(g.frame, []).get(g.frame);
    if (g.layout) {
      for (let i = 0; i < g.layout.length; i += 16) list.push({ g, m: Array.from(g.layout.subarray(i, i + 16)) });
    } else list.push({ g, m: turned(g.pivot, shut[g.name]) });
  }
  for (const [frame, parts] of still) {
    const d = cluster(parts, FAR_CELL);
    if (d.ix.length) out.push({ name: `${set} ${frame}`, frame, layout: null, pivot: null, ...d });
  }
  return out;
}

// ---------------------------------------------------------------------------
export async function run(op, blob, opt = {}, rest = null) {
  if (op === 'levels') return imageLevels(blob, opt);
  if (op === 'set' && opt.light) {
    const d = await decode(op, blob, opt, rest);
    d.light = lightGroups(d.set, d.groups, opt.shut);
    return d;
  }
  return decode(op, blob, opt, rest);
}
export { fromBase64 } from './decode.worker.js';

function movable(v, list = []) {
  if (!v || typeof v !== 'object') return list;
  if (ArrayBuffer.isView(v)) {
    if (!list.includes(v.buffer)) list.push(v.buffer);
  } else if (typeof ImageBitmap !== 'undefined' && v instanceof ImageBitmap) list.push(v);
  else for (const k of Object.keys(v)) movable(v[k], list);
  return list;
}

if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) {
  // (decode.worker.js has put its own handler here and said hello already)
  let line = Promise.resolve();
  globalThis.onmessage = (ev) => {
    const { id, op, blob, opt, back } = ev.data || {};
    if (back) {
      // used up on the page: the next picture is written into the same memory
      spare.push(...back);
      while (spare.length > 14) spare.shift(); // one picture's levels
      return;
    }
    line = line.then(async () => {
      try {
        const result = await run(op, blob, opt);
        globalThis.postMessage({ id, result }, movable(result));
      } catch (e) {
        globalThis.postMessage({ id, error: String((e && e.message) || e) });
      }
    });
  };
}
