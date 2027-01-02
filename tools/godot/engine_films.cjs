// The engine of a tank out of films of the tank herself: Tiger 131, or T-34-85s that still run.
//
// The films belong to those who shot them. Neither they nor what comes out of here may go into
// the repository or into any pack that is passed on: the loops are made on the player's own
// computer, from his own files, and lie beside the game there.
//
// Two rows of loops: one from an engine that has little to do, one from an engine that pulls
// (mud, a slope, full pedal). Every loop holds the same number of engine cycles and begins at
// the same place in the cycle, so any two of them can be faded into each other without beating.
//
// usage (in the folder that holds Материалы and steel-skies):
//   node steel-skies/tools/godot/engine_films.cjs <out folder> [tiger|t34]
const path = require('path');
const fs = require('fs');
const { chromium } = require(path.resolve('steel-skies/tools/tiger131/tools_js/node_modules/playwright-core'));
const OUT = process.argv[2], WHO = process.argv[3] || 'tiger';
const SETS = { tiger: {}, t34: {} };
const E = 'Материалы/Германия/Тигр/Видео/04_engine_start_and_mechanics/', D = 'Материалы/Германия/Тигр/Видео/01_driving_and_turning/';
SETS.tiger.F = {
  crank: E + '02_tiger131_hand_crank_engine_startup.mp4', runout: E + '06_tiger131_starting_engines_for_runout.mp4', rev: E + '08_tiger131_maybach_revving_closeup.mp4',
  day17: E + '12_tiger131_engine_sound_tiger_day_2017.mp4', mud: D + '02_tiger131_driving_in_mud_and_rain.mp4', full17: D + '09_tiger131_driving_tiger_day_2017_full.mp4',
  start18: E + '04_tiger131_engine_start_2018.mp4', museum: E + '03_tiger131_startup_tank_museum.mp4',
};
// row, film, from, to, revs; then, where the strokes come clean out of one film and the colour
// of a pulling engine out of another: that film, from, to
SETS.tiger.TAKE = [
  ['soft', 'museum', 51.5, 54.5, 530], ['soft', 'start18', 188.8, 192.8, 600], ['soft', 'crank', 111.5, 117.8, 701], ['soft', 'day17', 122.3, 126.0, 820],
  ['soft', 'day17', 115.3, 120.5, 969], ['soft', 'day17', 14.5, 19.5, 1122], ['soft', 'day17', 82.5, 85.8, 1261], ['soft', 'full17', 101.3, 103.8, 1445],
  ['hard', 'mud', 34.3, 36.8, 595], ['hard', 'crank', 111.5, 117.8, 702, 'mud', 65.8, 76.0], ['hard', 'mud', 53.3, 61.8, 846], ['hard', 'mud', 104.5, 107.0, 939],
  ['hard', 'full17', 203.3, 206.2, 1101, 'full17', 205.8, 210.3], ['hard', 'full17', 129.0, 131.8, 1251, 'full17', 92.8, 95.5], ['hard', 'full17', 101.3, 103.8, 1446, 'rev', 2.5, 7.3],
];
// films none of the loops came from: what they sound like at the same revs
SETS.tiger.JUDGE = [
  [D + '07_tiger131_drive_by_tiger_day_2017.mp4', 103.5, 109.3, 1045], [D + '07_tiger131_drive_by_tiger_day_2017.mp4', 78.3, 83.3, 1101], [D + '16_tiger131_tiger_day_2015_arena.mp4', 192.8, 199.3, 1062],
  [D + '05_tiger131_backing_up_reverse.mp4', 11.5, 17.0, 973], [D + '10_tiger131_action_hd_sound.mp4', 28.3, 30.8, 829], [D + '14_tiger131_tankfest_2009_driving.mp4', 354.5, 358.0, 870],
  [D + '12_tiger131_leaves_arena_turn.mp4', 3.0, 8.0, 1041], [E + '06_tiger131_starting_engines_for_runout.mp4', 3.8, 23.5, 707], [D + '14_tiger131_tankfest_2009_driving.mp4', 331.3, 334.3, 997],
];
// revs no film has, above the last loop of a row and below the first: the nearest one, turned faster or slower
SETS.tiger.FAR = { soft: [1950, 2550], hard: [1950, 2550] };
SETS.tiger.SLOW = { soft: [], hard: [] };
SETS.tiger.NAME = 'film';

// The V-2 of the T-34-85. Its films tell the revolutions at half their worth, for the two banks
// sound so much alike that only every second line of the cycle is heard: 860 at idle, not 430.
const A = 'Материалы/СССР/Т-34-85/Видео/01_driving_and_turning/', B = 'Материалы/СССР/Т-34-85/Видео/04_engine_start_and_mechanics/';
SETS.t34.F = {
  m44: B + '04_t34_85_mod1944_startup.mp4', rev: B + '01_t34_85_engine_startup_and_reversing.mp4', cold: B + '02_t34_85_cold_start_loud_sound.mp4',
  len1: B + '05_t34_85_engine_start_leningrad_museum_1.mp4', ramp: A + '05_t34_85_climbing_truck_ramp.mp4', man2: A + '09_t34_85_driving_maneuvers_2.mp4', test: A + '02_t34_85_testing_fully_restored.mp4',
};
SETS.t34.TAKE = [
  ['soft', 'm44', 23.0, 28.0, 746], ['soft', 'man2', 80.5, 85.2, 856], ['soft', 'man2', 130.3, 143.5, 918], ['soft', 'man2', 236.5, 248.2, 1012],
  ['soft', 'len1', 41.2, 47.8, 1077], ['soft', 'man2', 199.3, 203.3, 1156], ['soft', 'man2', 175.8, 179.3, 1262],
  ['hard', 'rev', 119.2, 124.0, 728], ['hard', 'ramp', 32.0, 36.4, 794], ['hard', 'cold', 110.3, 115.0, 966], ['hard', 'rev', 153.2, 156.0, 1131],
  ['hard', 'test', 87.0, 89.5, 1392], ['hard', 'test', 108.8, 111.3, 1602], ['hard', 'test', 145.2, 148.0, 1746], ['hard', 'test', 70.0, 72.5, 1935],
];
SETS.t34.JUDGE = [
  [A + '03_t34_85_action_tiger_day_2021.mp4', 63.2, 70.0, 1190], [A + '07_t34_85_restored_driving_russia.mp4', 1.8, 4.8, 1421], [A + '07_t34_85_restored_driving_russia.mp4', 32.0, 34.8, 1562],
  [A + '11_t34_85_splash_mud_water.mp4', 10.4, 14.0, 1956], [A + '11_t34_85_splash_mud_water.mp4', 18.0, 20.8, 1831], [B + '06_t34_85_engine_start_leningrad_museum_2.mp4', 57.0, 59.8, 1102],
];
SETS.t34.FAR = { soft: [1600, 1950], hard: [] };
SETS.t34.SLOW = { soft: [600], hard: [600] };
SETS.t34.NAME = 'ft34';
const { F, TAKE, JUDGE, FAR, SLOW, NAME } = SETS[WHO];

const lab = () => {
  const R = 32000, CYC = 128;
  const C = Array.from({ length: 17 }, (_, k) => 31.5 * 2 ** (k / 2));
  const fft = (re, im, inv) => {
    const n = re.length;
    for (let i = 1, j = 0; i < n; i++) { let k = n >> 1; for (; j & k; k >>= 1) j ^= k; j ^= k; if (i < j) { let q = re[i]; re[i] = re[j]; re[j] = q; q = im[i]; im[i] = im[j]; im[j] = q; } }
    for (let L = 2; L <= n; L <<= 1) {
      const an = (inv ? 2 : -2) * Math.PI / L, h = L >> 1, c = new Float64Array(h), s = new Float64Array(h);
      for (let k = 0; k < h; k++) { c[k] = Math.cos(an * k); s[k] = Math.sin(an * k); }
      for (let i = 0; i < n; i += L) for (let k = 0; k < h; k++) { const u = i + k, v = u + h, tr = re[v] * c[k] - im[v] * s[k], ti = re[v] * s[k] + im[v] * c[k]; re[v] = re[u] - tr; im[v] = im[u] - ti; re[u] += tr; im[u] += ti; }
    }
    if (inv) for (let i = 0; i < n; i++) { re[i] /= n; im[i] /= n; }
  };
  const W = 16384;
  // mean power in half-octave bands, dB under the strongest
  const bands = (x) => {
    const P = new Float64Array(W / 2), re = new Float64Array(W), im = new Float64Array(W);
    for (let t = 0; t + W <= x.length; t += W / 2) { for (let k = 0; k < W; k++) { re[k] = x[t + k] * (0.5 - 0.5 * Math.cos(2 * Math.PI * k / W)); im[k] = 0; } fft(re, im); for (let k = 0; k < W / 2; k++) P[k] += re[k] ** 2 + im[k] ** 2; }
    const b = C.map(c => { let s = 1e-12; for (let k = Math.ceil(c / 2 ** 0.25 * W / R); k < c * 2 ** 0.25 * W / R; k++) s += P[k]; return 10 * Math.log10(s); });
    const m = Math.max(...b); return b.map(v => v - m);
  };
  // a ring of sound with its bands moved by g dB; no seam, the whole ring goes through at once
  const tint = (x, g) => {
    let n = 1; while (n < x.length) n <<= 1;
    // overlapping pieces round the ring
    const L = 8192, H = L / 4, y = new Float64Array(x.length), re = new Float64Array(L), im = new Float64Array(L);
    const at = f => { const q = Math.min(C.length - 1.001, Math.max(0, Math.log2(Math.max(f, 1) / 31.5) * 2)), k = Math.floor(q); return g[k] + (g[k + 1] - g[k]) * (q - k); };
    const G = new Float64Array(L); for (let k = 0; k <= L / 2; k++) { const f = k * R / L; G[k] = f < 22 || f > 13500 ? 0 : 10 ** (at(f) / 20); if (k && k < L / 2) G[L - k] = G[k]; }
    const steps = Math.round(x.length / H), hop = x.length / steps; const sum = new Float64Array(x.length);
    for (let s = 0; s < steps; s++) {
      const a = Math.round(s * hop);
      for (let k = 0; k < L; k++) { re[k] = x[(a + k) % x.length] * Math.sin(Math.PI * (k + 0.5) / L); im[k] = 0; }
      fft(re, im); for (let k = 0; k < L; k++) { re[k] *= G[k]; im[k] *= G[k]; } fft(re, im, true);
      for (let k = 0; k < L; k++) { const w = Math.sin(Math.PI * (k + 0.5) / L), i = (a + k) % x.length; y[i] += re[k] * w; sum[i] += w * w; }
    }
    for (let i = 0; i < y.length; i++) y[i] /= sum[i];
    return y;
  };
  const films = {};
  const film = async (k) => {
    if (!films[k]) {
      const raw = await (await fetch('http://snd.local/' + k)).arrayBuffer(), a = await new OfflineAudioContext(1, 8, R).decodeAudioData(raw), x = new Float32Array(a.length);
      for (let c = 0; c < a.numberOfChannels; c++) { const y = a.getChannelData(c); for (let i = 0; i < x.length; i++) x[i] += y[i] / a.numberOfChannels; }
      films[k] = x;
    }
    return films[k];
  };
  const cut = (x, a, b) => {      // and the rumble of the wind out of it
    const y = Float64Array.from(x.subarray(Math.max(0, Math.floor(a * R)), Math.floor(b * R))); let l1 = 0, l2 = 0; const q = 1 - Math.exp(-2 * Math.PI * 24 / R);
    for (let i = 0; i < y.length; i++) { l1 += q * (y[i] - l1); const u = y[i] - l1; l2 += q * (u - l2); y[i] = u - l2; }
    return y;
  };
  const lowpass = (x, f) => { const y = new Float64Array(x.length); let a = 0, b = 0; const q = 1 - Math.exp(-2 * Math.PI * f / R); for (let i = 0; i < x.length; i++) { a += q * (x[i] - a); b += q * (a - b); y[i] = b; } return y; };
  const lerp = (x, p) => { const i = Math.floor(p), u = p - i; if (i < 1 || i + 2 >= x.length) return 0; const a = x[i - 1], b = x[i], c = x[i + 1], d = x[i + 2]; return b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a))); };
  const like = (a, b) => { let s = 0, p = 0, q = 0; for (let i = 0; i < a.length; i++) { s += a[i] * b[i]; p += a[i] ** 2; q += b[i] ** 2; } return s / Math.sqrt(p * q + 1e-20); };

  // Where every cycle of the engine begins, in samples. The revs wander by a few in a hundred;
  // each cycle is laid on the mean of its neighbours until they agree.
  const cycles = (x, revs) => {
    const low = lowpass(x, 420), T0 = 120 / revs * R, K = 512;
    // the period, first over the whole piece
    let best = [T0, -1];
    for (let T = T0 * 0.965; T < T0 * 1.035; T += 1) { let s = 0, p = 0, q = 0; for (let i = 0; i + T < low.length; i += 3) { const u = low[i], v = low[Math.floor(i + T)]; s += u * v; p += u * u; q += v * v; } const r = s / Math.sqrt(p * q); if (r > best[1]) best = [T, r]; }
    const n = Math.floor(low.length / best[0]) - 1; let at = Array.from({ length: n + 1 }, (_, i) => 60 + i * best[0]);
    const shape = (a, b) => { const y = new Float64Array(K); for (let k = 0; k < K; k++) y[k] = lerp(low, a + (b - a) * k / K); return y; };
    let mean;
    for (let pass = 0; pass < 7; pass++) {
      const S = []; for (let i = 0; i < n; i++) S.push(shape(at[i], at[i + 1]));
      const slide = new Float64Array(n + 1);
      for (let i = 0; i < n; i++) {
        mean = new Float64Array(K); for (let j = Math.max(0, i - 5); j <= Math.min(n - 1, i + 5); j++) if (j !== i) for (let k = 0; k < K; k++) mean[k] += S[j][k];
        let b = [0, -2]; const most = pass < 3 ? 20 : 8;
        for (let d = -most; d <= most; d++) { let s = 0; for (let k = 0; k < K; k++) s += S[i][(k + d + K) % K] * mean[k]; if (s > b[1]) b = [d, s]; }
        slide[i] = b[0] / K * (at[i + 1] - at[i]);
      }
      slide[n] = slide[n - 1];
      const soft = slide.map((_, i) => { let s = 0, w = 0; for (let j = Math.max(0, i - 3); j <= Math.min(n, i + 3); j++) { const g = Math.exp(-((j - i) ** 2) / 4); s += slide[j] * g; w += g; } return s / w; });
      at = at.map((v, i) => v + soft[i]);
    }
    const S = []; for (let i = 0; i < n; i++) if (at[i] > 2 && at[i + 1] + 3 < low.length) S.push([i, shape(at[i], at[i + 1])]);
    const all = new Float64Array(K); for (const s of S) for (let k = 0; k < K; k++) all[k] += s[1][k];
    return { at, use: S.map(s => s[0]), agree: S.reduce((q, s) => q + like(s[1], all), 0) / S.length, all, period: best[0] };
  };

  // one ring of CYC cycles, laid together from runs of good cycles in a changing order
  const ring = (x, revs, seed) => {
    const c = cycles(x, revs), M = Math.round(120 / revs * R), one = [];
    for (const i of c.use) { const y = new Float64Array(M * 2); for (let k = 0; k < 2 * M; k++) { const q = k / M, a = c.at[i], b = c.at[i + 1] ?? a, d = c.at[i + 2] ?? b + (b - a); y[k] = lerp(x, q < 1 ? a + (b - a) * q : b + (d - b) * (q - 1)); } one.push(y); }
    // a voice, a shout or a click: cycles louder in the middle bands than their neighbours
    const mid = one.map(y => { const l = lowpass(y, 380), h = lowpass(y, 3000); let s = 0; for (let k = 0; k < M; k++) s += (h[k] - l[k]) ** 2; return 10 * Math.log10(s / M + 1e-12); });
    const tot = one.map(y => { let s = 0; for (let k = 0; k < M; k++) s += y[k] ** 2; return Math.sqrt(s / M); });
    const order = mid.slice().sort((a, b) => a - b), usual = order[Math.floor(order.length * 0.4)];
    const good = mid.map(v => v < usual + 2.2);
    let r = seed; const rnd = () => { r = (r * 1103515245 + 12345) % 2147483648; return r / 2147483648; };
    const plan = []; let last = -9, guard = 0;
    while (plan.length < CYC && guard++ < 9999) {
      const s = Math.floor(rnd() * (one.length - 1)); if (!good[s] || Math.abs(s - last) < Math.min(4, one.length / 5)) continue;
      const len = 3 + Math.floor(rnd() * 6);
      for (let j = 0; j < len && s + j < one.length - 1 && good[s + j] && plan.length < CYC; j++) { plan.push(s + j); last = s + j; }
    }
    const y = new Float64Array(CYC * M), fade = Math.floor(M * 0.5);
    for (let i = 0; i < CYC; i++) {
      const a = plan[i], p = plan[(i + CYC - 1) % CYC], g = 1 / tot[a], gp = 1 / tot[p];
      for (let k = 0; k < M; k++) {
        let v = one[a][k] * g;
        if (p + 1 !== a && k < fade) { const w = 0.5 - 0.5 * Math.cos(Math.PI * k / fade); v = v * w ** 0.75 + one[p][M + k] * gp * (1 - w) ** 0.75; }
        y[i * M + k] = v;
      }
    }
    return { y, M, revs, agree: c.agree, seen: one.length, kept: good.filter(Boolean).length };
  };
  const turned = (o, part) => { const n = o.y.length, d = Math.round(part * o.M), y = new Float64Array(n); for (let i = 0; i < n; i++) y[i] = o.y[(i + d) % n]; o.y = y; };
  const mean = (o, K = 384) => { const l = lowpass(o.y, 420), m = new Float64Array(K); for (let c = 0; c < CYC; c++) for (let k = 0; k < K; k++) m[k] += l[Math.floor((c + k / K) * o.M)]; return m; };
  return { R, CYC, C, bands, tint, film, cut, ring, turned, mean, like };
};

const make = async ({ TAKE, FAR, SLOW }) => {
  const L = window.lab, names = [...new Set(TAKE.map(t => t[1]))], rows = { soft: [], hard: [] }, log = [];
  for (const [row, f, a, b, revs, g, c, d] of TAKE) {
    const o = L.ring(L.cut(await L.film(f), a, b), revs, Math.round(revs * 7 + a));
    if (g) { const want = L.bands(L.cut(await L.film(g), c, d)), have = L.bands(o.y); o.y = L.tint(o.y, want.map((v, k) => L.C[k] < 130 ? 0 : Math.max(-14, Math.min(14, v - have[k])))); }
    o.b = L.bands(o.y); o.row = row; rows[row].push(o);
    log.push(`${row} ${revs}: cycles heard ${o.seen}, used ${o.kept}, agree ${o.agree.toFixed(2)}`);
  }
  // each film has its own distance and microphone: every loop is drawn most of the way to
  // the smooth line that all the loops of its row follow as the revs rise
  for (const row of ['soft', 'hard']) {
    const S = rows[row], X = S.map(o => Math.log2(o.revs / 900));
    // the note climbs with the revs: compare the bands at the same multiple of the firing, not at the same pitch
    const fit = L.C.map((_, k) => {
      const Y = S.map(o => o.b[k]), n = X.length, sx = X.reduce((a, b) => a + b, 0), sy = Y.reduce((a, b) => a + b, 0), xx = X.reduce((a, b) => a + b * b, 0), xy = X.reduce((a, b, i) => a + b * Y[i], 0);
      const g = (n * xy - sx * sy) / (n * xx - sx * sx) * 0.8; return [(sy - g * sx) / n, g];
    });
    S.forEach((o, i) => { const g = fit.map(([a, s], k) => Math.max(-9, Math.min(9, (a + s * X[i] - o.b[k]) * (L.C[k] < 130 ? 0.25 : 0.7)))); o.y = L.tint(o.y, g); o.b = L.bands(o.y); });
    // beyond the revs any film has: the same engine turned faster or slower, half its colour kept in place
    const stretch = (from, revs) => {
      const M = Math.round(120 / revs * L.R), y = new Float64Array(M * L.CYC), n = from.y.length;
      for (let i = 0; i < y.length; i++) { const p = i * from.M / M, a = Math.floor(p), u = p - a; y[i] = from.y[a % n] * (1 - u) + from.y[(a + 1) % n] * u; }
      const o = { y, M, revs, row, agree: from.agree, far: true }; o.b = L.bands(y);
      o.y = L.tint(y, o.b.map((v, k) => L.C[k] < 180 ? 0 : Math.max(-8, Math.min(8, 0.5 * (from.b[k] - v))))); o.b = L.bands(o.y); return o;
    };
    const top = S[S.length - 1], low = S[0];
    S.push(...FAR[row].map(v => stretch(top, v)), ...SLOW[row].map(v => stretch(low, v)));
  }
  // the same stroke of the same cylinder first in all of them
  const all = [...rows.soft, ...rows.hard].sort((a, b) => a.revs - b.revs); let ref = null; const step = 384;
  for (const o of all) {
    if (ref) { const m = L.mean(o); let b = [0, -2]; for (let d = 0; d < step; d++) { const q = new Float64Array(step); for (let k = 0; k < step; k++) q[k] = m[(k + d) % step]; const s = L.like(q, ref); if (s > b[1]) b = [d, s]; } L.turned(o, b[0] / step); o.fits = b[1]; }
    ref = L.mean(o);
  }
  const out = [];
  for (const o of all) {
    let s = 0; for (const v of o.y) s += v * v; const g = 0.16 / Math.sqrt(s / o.y.length), pcm = new Int16Array(o.y.length); let peak = 0;
    for (let i = 0; i < pcm.length; i++) { const v = Math.tanh(o.y[i] * g * 1.1) / 1.1; peak = Math.max(peak, Math.abs(v)); pcm[i] = v * 32767; }
    let t = ''; const u = new Uint8Array(pcm.buffer); for (let i = 0; i < u.length; i += 32768) t += String.fromCharCode(...u.subarray(i, i + 32768));
    out.push({ name: `${o.row}_${o.revs}`, data: btoa(t), secs: pcm.length / L.R, peak, fits: o.fits, b: o.b, revs: o.revs, row: o.row, far: !!o.far });
  }
  return { log, out };
};
const judge = async ([i, a, b, revs]) => { const L = window.lab; return L.bands(L.cut(await L.film('j' + i), a, b)); };

(async () => {
  const b = await chromium.launch({ channel: 'chrome', headless: true }), p = await b.newPage();
  await p.route('http://snd.local/**', r => {
    const n = decodeURIComponent(new URL(r.request().url()).pathname.slice(1));
    if (n === '') return r.fulfill({ contentType: 'text/html', body: '<p>x</p>' });
    return r.fulfill({ contentType: 'video/mp4', body: fs.readFileSync(n[0] === 'j' && JUDGE[+n.slice(1)] ? JUDGE[+n.slice(1)][0] : F[n]) });
  });
  await p.goto('http://snd.local/');
  await p.evaluate(`window.lab = (${lab.toString()})()`);
  const { log, out } = await p.evaluate(make, { TAKE, FAR, SLOW });
  console.log(log.join('\n'));
  fs.mkdirSync(OUT, { recursive: true });
  for (const o of out) {
    fs.writeFileSync(path.join(OUT, `mot_${NAME}_${o.name}.bin`), Buffer.from(o.data, 'base64'));
    console.log(`${o.name.padEnd(10)} ${o.secs.toFixed(1)} s  peak ${o.peak.toFixed(2)}  fits the one before ${(o.fits ?? 1).toFixed(2)}  ${o.b.map(v => Math.round(-v)).join(' ')}`);
  }
  // the judges: at their revs, between the two nearest loops of either row
  const near = (row, revs) => { const S = out.filter(o => o.row === row).sort((x, y) => x.revs - y.revs); let i = S.findIndex(o => o.revs >= revs); if (i < 1) i = 1; const u = Math.log(revs / S[i - 1].revs) / Math.log(S[i].revs / S[i - 1].revs); return S[i].b.map((v, k) => S[i - 1].b[k] * (1 - u) + v * u); };
  const zero = v => { const m = v.slice(2, 13).reduce((a, c) => a + c, 0) / 11; return v.map(c => c - m); };
  for (let i = 0; i < JUDGE.length; i++) {
    const real = zero(await p.evaluate(judge, [i, ...JUDGE[i].slice(1)]));
    const off = row => Math.sqrt(zero(near(row, JUDGE[i][3])).slice(2, 13).reduce((s, v, k) => s + (v - real[k + 2]) ** 2, 0) / 11).toFixed(1);
    console.log(`judge ${JUDGE[i][0].split('/').pop().slice(0, 34)} ${JUDGE[i][3]}: off by, dB: soft ${off('soft')}, hard ${off('hard')} | ${real.map(v => Math.round(v)).join(' ')}`);
  }
  await b.close();
})();
