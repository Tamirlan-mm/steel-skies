// Tiger 131 pack decoder. Three users run this one file: the worker (the
// message handler at the bottom), the main thread when no worker can start
// (pack.js imports the functions) and tools/tiger131/check_pack.mjs in node.
// So: no three, no DOM, nothing at import but the handler.
//
// GEOMETRY FILE (<set>.json): { set, inside, groups, extra, b64 }, b64 = gzip.
// Per group: position u16x3 in the group's box, normal u16x2 (octahedral), uv
// u16x2, every component as zigzag deltas with the low bytes first and then the
// high bytes; then the index as (highest so far - index), 24 bits in 3 planes.
//
// FRAMES: the files are in the model frame (x, y, z) with z up and the nose at
// -y (F = -y). three's vehicle frame here is (x, z, F). Pivots are written as
// [[x, F, z], [axis x, F, z]] already.

export function fromBase64(s) {
  if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(s);
  const t = atob(s);
  const b = new Uint8Array(t.length);
  for (let i = 0; i < t.length; i++) b[i] = t.charCodeAt(i);
  return b;
}

export async function gunzip(bytes) {
  const s = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  try {
    return new Uint8Array(await new Response(s).arrayBuffer());
  } catch (e) {
    // the browser calls this "Failed to fetch"
    throw new Error('damaged: does not unpack');
  }
}

// 4x4 row matrices of the model frame -> three's column order and frame
const FROM = [0, 2, 1, 3]; // three axis <- model axis
const SIGN = [1, 1, -1, 1];
function layoutMatrices(rows) {
  const out = new Float32Array(rows.length * 16);
  for (let n = 0; n < rows.length; n++) {
    const m = rows[n];
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        out[n * 16 + c * 4 + r] = SIGN[r] * SIGN[c] * m[FROM[r] * 4 + FROM[c]];
      }
    }
  }
  return out;
}

// One group out of the unpacked bytes. Returns plain typed arrays:
//   pos Float32 x3 · nor Int16 x4 (normalised, w = 0: a whole 8 bytes a vertex)
//   uv Uint16 x2 (normalised, exactly the file's values) · ix Uint16 / Uint32
//   box [min x,y,z, max x,y,z] · layout Float32 16*n or null · pivot or null
export function decodeGroup(b, g) {
  const n = g.v;
  const m = g.t * 3;
  let k = g.at;
  const need = k + n * 14 + m * 3;
  if (need > b.length) throw new Error(`group ${g.name}: ${need} bytes wanted, ${b.length} in the file`);
  const col = () => {
    const a = new Uint16Array(n);
    let v = 0;
    for (let i = 0; i < n; i++) {
      const z = b[k + i] | (b[k + n + i] << 8);
      v = (v + ((z >>> 1) ^ -(z & 1))) & 65535;
      a[i] = v;
    }
    k += 2 * n;
    return a;
  };
  const X = col();
  const Y = col();
  const Z = col();
  const A = col();
  const B = col();
  const S = col();
  const T = col();
  const pos = new Float32Array(n * 3);
  const nor = new Int16Array(n * 4);
  const uv = new Uint16Array(n * 2);
  const [lx, ly, lz] = g.lo;
  const kx = g.size[0] / 65535;
  const ky = g.size[1] / 65535;
  const kz = g.size[2] / 65535;
  for (let i = 0; i < n; i++) {
    pos[3 * i] = lx + X[i] * kx;
    pos[3 * i + 1] = lz + Z[i] * kz;
    pos[3 * i + 2] = -(ly + Y[i] * ky);
    let p = A[i] / 32767.5 - 1;
    let q = B[i] / 32767.5 - 1;
    const w = 1 - Math.abs(p) - Math.abs(q);
    if (w < 0) {
      const t = p;
      p = (1 - Math.abs(q)) * (t >= 0 ? 1 : -1);
      q = (1 - Math.abs(t)) * (q >= 0 ? 1 : -1);
    }
    const l = 32767 / Math.hypot(p, q, w);
    nor[4 * i] = Math.round(p * l);
    nor[4 * i + 1] = Math.round(w * l);
    nor[4 * i + 2] = Math.round(-q * l);
    uv[2 * i] = S[i];
    uv[2 * i + 1] = T[i];
  }
  // 65535 is the restart index of WebGL2, so a short index stops below it
  const ix = n < 65535 ? new Uint16Array(m) : new Uint32Array(m);
  let hi = 0;
  for (let i = 0; i < m; i++) {
    const v = hi - (b[k + i] | (b[k + m + i] << 8) | (b[k + 2 * m + i] << 16));
    if (v < 0 || v >= n) throw new Error(`group ${g.name}: index ${v} of ${n} vertices`);
    ix[i] = v;
    if (v >= hi) hi = v + 1;
  }
  const pivot = Array.isArray(g.pivot) && g.pivot.length === 2
    ? { p: [g.pivot[0][0], g.pivot[0][2], g.pivot[0][1]], a: [g.pivot[1][0], g.pivot[1][2], g.pivot[1][1]] }
    : null;
  return {
    name: g.name, frame: g.frame || 'hull', pos, nor, uv, ix,
    box: [lx, lz, -(ly + g.size[1]), lx + g.size[0], lz + g.size[2], -ly],
    layout: Array.isArray(g.layout) && g.layout.length ? layoutMatrices(g.layout) : null,
    pivot,
  };
}

// The text of a <set>.json -> { set, inside, extra, groups }. `rest` (main
// thread only) is awaited between groups so the page keeps drawing.
export async function decodeSet(text, rest = null) {
  const j = JSON.parse(text);
  const b = await gunzip(fromBase64(j.b64));
  j.b64 = null;
  const groups = [];
  for (const g of j.groups) {
    if (rest) await rest();
    groups.push(decodeGroup(b, g));
  }
  return { set: j.set, inside: !!j.inside, extra: j.extra || {}, groups };
}

// shade.json: how much sky each point round the tank sees, one RGBA table for
// the hull and one for the turret (lo, hi in the model frame)
export async function decodeShade(text) {
  const j = JSON.parse(text);
  const out = {};
  for (const k of ['hull', 'turret']) {
    const t = j[k];
    const data = await gunzip(fromBase64(t.b64));
    if (data.length !== t.size[0] * t.size[1] * t.size[2] * 4) throw new Error(`shade ${k}: ${data.length} bytes for ${t.size}`);
    out[k] = { size: t.size, lo: t.lo, hi: t.hi, data };
  }
  return out;
}

// proxy.json: position-only shadow bodies, one per frame
export function decodeProxy(text) {
  const j = JSON.parse(text);
  const out = {};
  for (const k of Object.keys(j)) {
    const q = j[k];
    if (!q || !q.b64p || !q.b64i) continue;
    const p = fromBase64(q.b64p);
    const u = new Uint16Array(p.buffer, p.byteOffset, p.byteLength >> 1);
    const n = (u.length / 3) | 0;
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      pos[3 * i] = q.lo[0] + (u[3 * i] / 65535) * q.size[0];
      pos[3 * i + 1] = q.lo[2] + (u[3 * i + 2] / 65535) * q.size[2];
      pos[3 * i + 2] = -(q.lo[1] + (u[3 * i + 1] / 65535) * q.size[1]);
    }
    const raw = fromBase64(q.b64i);
    const ix = n < 65536 ? new Uint16Array(raw.buffer, raw.byteOffset, raw.byteLength >> 1)
      : new Uint32Array(raw.buffer, raw.byteOffset, raw.byteLength >> 2);
    for (let i = 0; i < ix.length; i++) if (ix[i] >= n) throw new Error(`proxy ${k}: index ${ix[i]} of ${n}`);
    out[k] = { pos, ix };
  }
  return out;
}

// An atlas as an ImageBitmap, bottom row first: three ignores flipY for
// bitmaps, so the picture is turned here. layers: the light map is an older
// one in colour; its brightness becomes the red layer (the lamps), nothing in
// green and blue (the two daylight layers).
const BITMAP = { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
export async function decodeImage(blob, layers = false) {
  const bmp = await createImageBitmap(blob, BITMAP);
  if (!layers) return bmp;
  const w = bmp.width;
  const h = bmp.height;
  const cv = typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(w, h)
    : Object.assign(document.createElement('canvas'), { width: w, height: h });
  const c = cv.getContext('2d', { willReadFrequently: true });
  c.drawImage(bmp, 0, 0);
  bmp.close();
  const im = c.getImageData(0, 0, w, h);
  const d = im.data;
  for (let i = 0; i < d.length; i += 4) {
    d[i] = Math.round(d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11);
    d[i + 1] = 0;
    d[i + 2] = 0;
  }
  return createImageBitmap(im, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
}

export async function run(op, blob, opt = {}, rest = null) {
  if (op === 'set') return decodeSet(await blob.text(), rest);
  if (op === 'shade') return decodeShade(await blob.text());
  if (op === 'proxy') return decodeProxy(await blob.text());
  if (op === 'image') return decodeImage(blob, !!opt.layers);
  throw new Error(`unknown job ${op}`);
}

// everything big in a result moves to the page instead of being copied
function movable(v, list = []) {
  if (!v || typeof v !== 'object') return list;
  if (ArrayBuffer.isView(v)) {
    if (!list.includes(v.buffer)) list.push(v.buffer);
  } else if (typeof ImageBitmap !== 'undefined' && v instanceof ImageBitmap) list.push(v);
  else for (const k of Object.keys(v)) movable(v[k], list);
  return list;
}

if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope) {
  // one job at a time: two 4K pictures side by side would be 128 MB
  let line = Promise.resolve();
  globalThis.onmessage = (ev) => {
    const { id, op, blob, opt } = ev.data || {};
    line = line.then(async () => {
      try {
        const result = await run(op, blob, opt);
        globalThis.postMessage({ id, result }, movable(result));
      } catch (e) {
        globalThis.postMessage({ id, error: String((e && e.message) || e) });
      }
    });
  };
  globalThis.postMessage({ hello: true });
}
