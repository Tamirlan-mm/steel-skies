// Runs inside the page: the game's own classes, driven by hand at 60 steps a
// second, with nothing drawn. The numbers are what the new engine must repeat.
import * as THREE from 'three';
import { Tank, penetrationForecast } from '/src/vehicles/tankEntity.js';
import { Plane } from '/src/vehicles/planeEntity.js';
import { TANK_SPECS, SURFACES } from '/src/vehicles/tanks.js';
import { PLANE_SPECS } from '/src/vehicles/planes.js';
import { ShellManager, intersectTank } from '/src/combat/ballistics.js';
import { terrainHeight } from '/src/world/terrain.js';

const DT = 1 / 60;
const r = (x, n = 3) => (Number.isFinite(x) ? +x.toFixed(n) : null);
const deg = (x) => (x * 180) / Math.PI;
const scene = new THREE.Scene();

// A tank on an even plane of a given climb: only its four contact points are
// replaced, everything behind them is the game's.
function tankOn(key, climb = 0) {
  const t = new Tank(scene, TANK_SPECS[key], 0, key, false);
  t.sampleGround = () => ({ pitch: -climb, roll: 0, slope: climb });
  t.setPose(0, 0, 0);
  t.bound = 1e6;
  t.aimPoint.set(0, terrainHeight(0, 0) + 2, 900);
  return t;
}
const drop = (o) => { scene.remove(o.group); };
function run(t, secs, surface, each) {
  const n = Math.round(secs / DT);
  for (let i = 1; i <= n; i++) {
    t.position.x = 0; t.position.z = 0; // the same spot of ground all the way
    t.update(DT, surface);
    if (each && each(i * DT, t) === false) return i * DT;
  }
  return secs;
}

function drive(key) {
  const out = {};
  const spec = TANK_SPECS[key];
  let t = tankOn(key);
  t.throttleInput = 1;
  let dist = 0;
  const rows = [];
  const at = {};
  run(t, 40, 'firm', (s) => {
    dist += t.speed * DT;
    for (const k of [0.5, 0.9]) if (!at[k] && t.speed >= spec.maxSpeed * k) at[k] = [r(s, 2), r(dist, 1)];
    if (Math.round(s * 60) % 30 === 0 && s <= 20) rows.push([r(s, 1), r(t.speed), r(dist, 2), t.gear, r(t.rpm), r(deg(t.hullPitch))]);
  });
  out.start = { columns: ['s', 'm/s', 'm', 'gear', 'rpm 0..1', 'pitch deg'], rows };
  out.top = r(t.speed);
  out.toHalf = at[0.5] || null;
  out.to90 = at[0.9] || null;
  // let go; full astern. From full speed both
  const stop = (input) => {
    const v = t.speed; let d = 0;
    t.throttleInput = input;
    const s = run(t, 40, 'firm', () => { d += t.speed * DT; return t.speed > 0.05; });
    const res = { from: r(v), s: r(s, 2), m: r(d, 2) };
    t.throttleInput = 1; run(t, 40, 'firm');
    return res;
  };
  out.coast = stop(0);
  out.brake = stop(-1);
  // full lock at full throttle
  t.steerInput = 1;
  run(t, 10, 'firm');
  let y = 0;
  run(t, 5, 'firm', () => { y += t.yawDelta; });
  out.turnAtSpeed = { degPerS: r(deg(y) / 5, 2), speed: r(t.speed), radius: r(t.speed / Math.max(1e-6, Math.abs(y) / 5), 2) };
  drop(t);
  t = tankOn(key);
  t.steerInput = 1;
  y = 0;
  run(t, 5, 'firm', () => { y += t.yawDelta; });
  out.pivotDegPerS = r(deg(y) / 5, 2);
  drop(t);
  t = tankOn(key);
  t.throttleInput = -1;
  run(t, 30, 'firm');
  out.reverse = r(-t.speed);
  drop(t);
  out.climb = [5, 10, 15, 20, 25, 30, 35].map((a) => {
    const c = tankOn(key, (a * Math.PI) / 180);
    c.throttleInput = 1;
    run(c, 30, 'firm');
    const v = r(c.speed); drop(c);
    return [a, v];
  });
  out.ground = Object.fromEntries(Object.keys(SURFACES).map((s) => {
    const c = tankOn(key);
    c.throttleInput = 1;
    let half = null;
    run(c, 30, s, (q) => { if (half === null && c.speed >= spec.maxSpeed * 0.5) half = r(q, 2); });
    const v = r(c.speed);
    drop(c);
    const p = tankOn(key);
    p.steerInput = 1;
    let a = 0;
    run(p, 3, s, () => { a += p.yawDelta; });
    drop(p);
    return [s, { top: v, toHalf: half, pivotDegPerS: r(deg(a) / 3, 2) }];
  }));
  return out;
}

function gun(key) {
  const out = {};
  const t = tankOn(key);
  run(t, 6, 'firm');
  out.dispersionStill = r(t.dispersion * 1000, 3);
  const g = terrainHeight(0, 0);
  if (t.spec.turretYawLimit == null) {
    t.aimPoint.set(900, g + 2, 0);
    let w = 0;
    out.quarterTurn = r(run(t, 60, 'firm', () => { w = Math.max(w, t.dispersion); return Math.abs(t.turretYaw - Math.PI / 2) > 0.01; }), 2);
    out.dispersionTurning = r(w * 1000, 3);
  }
  out.settle = r(run(t, 20, 'firm', () => t.dispersion > (out.dispersionStill / 1000) * 1.1), 2);
  t.throttleInput = 1;
  run(t, 20, 'firm');
  out.dispersionMoving = r(t.dispersion * 1000, 3);
  drop(t);
  const c = tankOn(key);
  run(c, 2, 'firm');
  out.recoilStroke = r(c.recoil());
  let back = 0;
  let rock = 0;
  run(c, 4, 'firm', (s) => { if (Math.abs(c.recoilZ) > 0.01) back = s; rock = Math.min(rock, c.hullPitch); });
  out.recoilHome = r(back, 2);
  out.rockDeg = r(deg(rock), 3);
  out.reload = c.spec.reload;
  drop(c);
  return out;
}

// One round of every kind: where it is after each hundred metres, and what
// plate it beats there, square on, seen by the damage model.
function shells(key) {
  const spec = TANK_SPECS[key];
  const out = {};
  for (const [type, shell] of Object.entries(spec.shells)) {
    const m = new ShellManager(scene);
    m.fire({ pos: new THREE.Vector3(0, 5000, 0), dir: new THREE.Vector3(0, 0, 1), shell, type, shooter: null });
    const s = m.shells[0];
    const rows = [];
    let next = 100;
    let time = 0;
    while (m.shells.length && next <= 2000 && time < 4.4) {
      const y0 = s.pos.y; const z0 = s.pos.z;
      m.update(DT, [], () => {});
      time += DT;
      while (s.pos.z >= next && next <= 2000) {
        const k = (next - z0) / (s.pos.z - z0);
        rows.push([next, r(time - DT + k * DT), r(5000 - (y0 + (s.pos.y - y0) * k))]);
        next += 100;
      }
    }
    for (const x of m.shells) scene.remove(x.mesh);
    out[type] = { kind: shell.kind, muzzle: shell.speed, path: { columns: ['m', 's', 'drop m'], rows } };
  }
  return out;
}

// Gun against armour: hull and turret, from the front, 30 and 60 degrees off, the side
// and the rear. The plate, what stands behind the slope, what the round beats.
function armour(shooter, target) {
  const a = TANK_SPECS[shooter];
  const t = tankOn(target);
  t.update(DT, 'firm');
  t.group.updateMatrixWorld(true);
  const out = {};
  for (const [type, shell] of Object.entries(a.shells)) {
    const rows = [];
    for (const part of ['hull', 'turret']) {
      const box = part === 'hull' ? t.hullBox : t.turretBox;
      const node = part === 'hull' ? t.group : t.turretGroup;
      const c = new THREE.Vector3(...["x", "y", "z"].map((k) => (box.min[k] + box.max[k]) / 2)).applyMatrix4(node.matrixWorld);
      for (const off of [0, 30, 60, 90, 180]) {
        const q = (off * Math.PI) / 180;
        const from = new THREE.Vector3(c.x + Math.sin(q) * 40, c.y, c.z + Math.cos(q) * 40);
        const hit = intersectTank(t, from, c.clone());
        if (!hit) { rows.push([part, off, null]); continue; }
        for (const dist of [100, 500, 1000]) {
          const f = penetrationForecast(t, hit, shell, type, dist);
          rows.push([part, off, dist, hit.zone, r(f.effArmor, 1), r(f.effPen, 1), r(f.ricochetChance, 2), f.verdict]);
        }
      }
    }
    out[type] = rows;
  }
  drop(t);
  return out;
}

function planeAt(key, alt, speed) {
  const p = new Plane(scene, PLANE_SPECS[key], 0, key, false);
  if (speed) p.speed = speed;
  p.setPose(0, alt, 0, 0);
  p.setGear(false, true);
  p.checkContact = () => {};  // clear of the ground: only the air is asked
  p.clampBounds = () => {};
  return p;
}
function fly(p, secs, each) {
  const n = Math.round(secs / DT);
  for (let i = 1; i <= n; i++) { p.update(DT); if (each && each(i * DT) === false) return i * DT; }
  return secs;
}
function plane(key) {
  const spec = PLANE_SPECS[key];
  const out = { minSpeed: spec.minSpeed, maxSpeed: spec.maxSpeed };
  // hold a height with the stick, as a pilot would
  const hold = (p, alt) => {
    const climb = Math.max(-6, Math.min(6, (alt - p.position.y) * 0.15));
    const want = climb / Math.max(p.speed, 1) - p.vel.y / Math.max(p.speed, 1);
    p.controls.pitch = Math.max(-1, Math.min(1, -want * 4));
  };
  let p = planeAt(key, 1000);
  p.throttle = 1;
  const rows = [];
  fly(p, 90, (s) => { hold(p, 1000); if (Math.round(s * 60) % 300 === 0) rows.push([r(s, 0), r(p.speed, 2), r(p.position.y, 1)]); });
  out.level = { columns: ['s', 'm/s', 'm up'], rows };
  drop(p);
  p = planeAt(key, 1500);
  p.controls.roll = 1;
  let last = p.bankAngle(); let sum = 0;
  fly(p, 3, (s) => { const b = p.bankAngle(); let d = b - last; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; last = b; if (s > 1) sum += Math.abs(d); });
  out.rollDegPerS = r(deg(sum) / 2, 1);
  drop(p);
  p = planeAt(key, 2500);
  p.throttle = 1;
  const pull = [];
  fly(p, 6, (s) => { p.controls.pitch = -1; if (Math.round(s * 60) % 30 === 0) pull.push([r(s, 1), r(p.speed, 1), r(p.position.y, 1), r(p.gLoad, 2), r(deg(p.aoa), 1), p.stalled ? 1 : 0]); });
  out.pullUp = { columns: ['s', 'm/s', 'm up', 'g', 'aoa deg', 'stalled'], rows: pull };
  drop(p);
  p = planeAt(key, 3000);
  p.throttle = 0;
  const y0 = 3000; let far = 0;
  fly(p, 30, () => { p.controls.pitch = 0; far += Math.hypot(p.vel.x, p.vel.z) * DT; });
  out.glide30s = { lost: r(y0 - p.position.y, 1), flown: r(far, 1), speed: r(p.speed, 1) };
  drop(p);
  // the mouse: a point 90 degrees to the left, 1 km off, level
  p = planeAt(key, 1500);
  p.throttle = 1;
  const aim = new THREE.Vector3();
  let done = null;
  fly(p, 30, (s) => {
    aim.set(p.position.x + 1000, 1500, p.position.z);
    p.steerTowards(aim, DT);
    if (done === null && p.dir.x > 0.985) done = [r(s, 2), r(p.speed, 1), r(p.position.y - 1500, 1)];
  });
  out.mouseTurn90 = { columns: ['s', 'm/s', 'height change m'], row: done };
  out.stall = r(p.stallSpeedNow(), 2);
  drop(p);
  return out;
}

export function measure() {
  const tanks = Object.keys(TANK_SPECS);
  const out = { step: DT, tanks: {}, planes: {}, armour: {} };
  for (const k of tanks) out.tanks[k] = { mass: TANK_SPECS[k].mass, drive: drive(k), gun: gun(k), shells: shells(k) };
  // the first battle of the new game is fought with the Tiger
  for (const k of tanks) {
    if (k === 'tiger') continue;
    out.armour[`tiger>${k}`] = armour('tiger', k);
    out.armour[`${k}>tiger`] = armour(k, 'tiger');
  }
  for (const k of Object.keys(PLANE_SPECS)) out.planes[k] = plane(k);
  return out;
}
