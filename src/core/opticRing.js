// The range plate of the TZF 9b, the telescope of the Tiger. Plain numbers and
// strokes, no three import: the optic pass (core/optic.js), the canvas the low
// tier draws on and the tests all read the same plate.
//
// Everything is in Strich, 1/6400 of a circle, which is also the unit engraved
// on the glass. Angles are degrees clockwise from the top of the plate as it
// stands at range 0; x is right, y is up. The angles and sizes were measured by
// us on a tracing of the graticule of Tiger 131 and smoothed: the ring turns by
// a cam, so its steps grow evenly while the pen's do not.

export const STRICH = 0.00098175; // rad

// row i: i x 100 m
const KWK = [
  0, 2.6, 5.4, 8.3, 11.4, 14.6, 17.9, 21.4, 25.0, 28.8,
  32.6, 36.6, 40.7, 44.9, 49.1, 53.5, 57.9, 62.4, 67.0, 71.6,
  76.2, 80.9, 85.6, 90.3, 95.0, 99.7, 104.4, 109.2, 113.9, 118.7,
  123.6, 128.5, 133.5, 138.6, 143.9, 149.3, 154.9, 160.7, 166.8, 173.2,
  180.0,
];
// row i: (i + 1) x 100 m
const MG = [216.3, 222.2, 228.5, 235.7, 243.8, 253.1, 263.6, 275.5, 288.8, 303.4, 319.2, 336.1];

export const RING = Object.freeze({
  radius: 130,        // the circles of the range scale
  circle: 1.72,       // centre line of one circle: 4.0 outside with its line
  figures: 118.5,     // middle of the figures...
  figureHeight: 8.5,  // ...and their height
  labels: 140.5,      // "8,8 cm" and "M.G."
  tick: 223.5,        // the mark the MG scale is adjusted on
  wedge: 137,         // tip of the fixed pointer above the ring
  span: 304,          // side of the square ringSDF() covers
  reach: 3,           // distance ringSDF() can tell
});

function lookUp(table, i) {
  if (!(i > 0)) return table[0]; // also NaN
  const last = table.length - 1;
  if (i >= last) return table[last];
  const k = Math.floor(i);
  return table[k] + (table[k + 1] - table[k]) * (i - k);
}

// deg clockwise of a range on the gun's scale (0..4000 m) and on the machine
// gun's (100..1200 m): turn the plate back by it and that range is at the top
export function kwkAngle(rangeM) {
  return lookUp(KWK, rangeM / 100);
}
export function mgAngle(rangeM) {
  return lookUp(MG, rangeM / 100 - 1);
}

// ---------------------------------------------------------------------------
// Figures: the upright engraver's hand of the original, one stroke wide, on a
// field 5 wide and 8 high. A stroke is a list of points.
// ---------------------------------------------------------------------------
const arc = (cx, cy, rx, ry, from, to, n = 16) => {
  const out = [];
  for (let i = 0; i <= n; i++) {
    const a = ((from + ((to - from) * i) / n) * Math.PI) / 180;
    out.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]);
  }
  return out;
};
const GLYPHS = {
  0: [[...arc(2.5, 5.7, 2.1, 2.3, 180, 0), ...arc(2.5, 2.3, 2.1, 2.3, 0, -180), [0.4, 5.7]]],
  1: [[[1.0, 6.2], [2.9, 8], [2.9, 0]]],
  2: [[...arc(2.45, 5.8, 2.05, 2.2, 168, -38, 18), [0.4, 0], [4.7, 0]]],
  3: [[...arc(2.4, 6.05, 1.85, 1.95, 155, -90)], [...arc(2.4, 2.05, 2.15, 2.05, 90, -155)]],
  4: [[[2.9, 8], [0.3, 2.1], [4.8, 2.1]], [[3.5, 4.3], [3.5, 0]]],
  6: [arc(2.5, 2.45, 2.1, 2.45, 0, 360, 24), [[3.6, 8], [2.3, 6.35], [1.2, 4.6], [0.62, 3.35]]],
  8: [arc(2.5, 6.12, 1.75, 1.88, 0, 360, 22), arc(2.5, 2.12, 2.15, 2.12, 0, 360, 24)],
  ',': [[[1.1, 0.4], [0.5, -1.3]]],
  '.': [[[0.8, 0.05], [0.95, 0.05]]],
  ' ': [],
  c: [arc(2.5, 2.5, 1.95, 2.5, 48, 312)],
  m: [
    [[0.5, 0], [0.5, 5]],
    [...arc(1.75, 3.6, 1.25, 1.4, 180, 0, 10), [3.0, 0]],
    [...arc(4.25, 3.6, 1.25, 1.4, 180, 0, 10), [5.5, 0]],
  ],
  M: [[[0.4, 0], [0.4, 8], [2.9, 2.6], [5.4, 8], [5.4, 0]]],
  G: [[...arc(2.5, 5.7, 2.1, 2.3, 35, 180, 12), ...arc(2.5, 2.3, 2.1, 2.3, 180, 360, 14), [4.6, 3.9], [2.8, 3.9]]],
};
const ADVANCE = { ',': 2.0, '.': 2.0, ' ': 2.4, c: 5.6, m: 6.4, M: 6.6 };
const advance = (c) => ADVANCE[c] || 6.1;

const at = (deg, r) => {
  const a = (deg * Math.PI) / 180;
  return [Math.sin(a) * r, Math.cos(a) * r];
};

// text centred on the plate at an angle and a radius, its head outward
function writeText(out, text, deg, r, h) {
  const k = h / 8;
  let wide = -1.1;
  for (const c of text) wide += advance(c);
  const [ox, oy] = at(deg, r);
  const a = (-deg * Math.PI) / 180;
  const cs = Math.cos(a);
  const sn = Math.sin(a);
  let pen = -wide / 2;
  for (const c of text) {
    for (const stroke of GLYPHS[c]) {
      out.push(stroke.map(([u, v]) => {
        const x = (u + pen) * k;
        const y = (v - 4) * k;
        return [ox + x * cs - y * sn, oy + x * sn + y * cs];
      }));
    }
    pen += advance(c);
  }
}

let plate = null; // { circles: [[x, y]], lines: [stroke] }
function buildPlate() {
  if (plate) return plate;
  const circles = [];
  const lines = [];
  const scale = (table, first) => table.forEach((deg, i) => {
    const hundred = i + first;
    circles.push(at(deg, RING.radius));
    if (hundred % 2 === 0) writeText(lines, String(hundred), deg, RING.figures, RING.figureHeight);
  });
  scale(KWK, 0);
  scale(MG, 1);
  lines.push([at(RING.tick, RING.radius - 2.5), at(RING.tick, RING.radius + 2.5)]);
  writeText(lines, '8,8 cm', 96.5, RING.labels, RING.figureHeight);
  writeText(lines, 'M.G.', 278, RING.labels, RING.figureHeight);
  plate = { circles, lines };
  return plate;
}

// Every stroke of the plate as a list of points, range 0 at the top. The
// circles are closed 24-gons, round enough at any size a screen can show.
export function ringStrokes() {
  const p = buildPlate();
  return [
    ...p.circles.map(([x, y]) => arc(x, y, RING.circle, RING.circle, 0, 360, 24)),
    ...p.lines.map((s) => s.map(([x, y]) => [x, y])),
  ];
}

// N x N bytes, rows from the bottom up: the distance to the nearest stroke's
// centre line, 0..255 = 0..RING.reach Strich, over RING.span Strich a side with
// the axis in the middle. The distances are exact, so the lines stay round and
// of one width at every angle of the ring.
export function ringSDF(N = 1024) {
  const { circles, lines } = buildPlate();
  const per = N / RING.span; // texels per Strich
  const half = RING.span / 2;
  const reach = RING.reach;
  const d = new Float32Array(N * N).fill(reach);
  const splat = (x0, y0, x1, y1, dist) => {
    const c0 = Math.max(0, Math.floor((x0 - reach + half) * per));
    const c1 = Math.min(N - 1, Math.ceil((x1 + reach + half) * per));
    const r0 = Math.max(0, Math.floor((y0 - reach + half) * per));
    const r1 = Math.min(N - 1, Math.ceil((y1 + reach + half) * per));
    for (let r = r0; r <= r1; r++) {
      const y = (r + 0.5) / per - half;
      for (let c = c0; c <= c1; c++) {
        const v = dist((c + 0.5) / per - half, y);
        const k = r * N + c;
        if (v < d[k]) d[k] = v;
      }
    }
  };
  for (const [cx, cy] of circles) {
    const e = RING.circle;
    splat(cx - e, cy - e, cx + e, cy + e, (x, y) => Math.abs(Math.sqrt((x - cx) ** 2 + (y - cy) ** 2) - e));
  }
  for (const s of lines) {
    for (let i = 1; i < s.length; i++) {
      const [ax, ay] = s[i - 1];
      const dx = s[i][0] - ax;
      const dy = s[i][1] - ay;
      const len2 = dx * dx + dy * dy;
      if (!(len2 > 0)) continue;
      splat(Math.min(ax, ax + dx), Math.min(ay, ay + dy), Math.max(ax, ax + dx), Math.max(ay, ay + dy), (x, y) => {
        const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / len2));
        const ex = x - ax - t * dx;
        const ey = y - ay - t * dy;
        return Math.sqrt(ex * ex + ey * ey);
      });
    }
  }
  const out = new Uint8Array(N * N);
  for (let i = 0; i < out.length; i++) out[i] = Math.round((d[i] / reach) * 255);
  return out;
}
