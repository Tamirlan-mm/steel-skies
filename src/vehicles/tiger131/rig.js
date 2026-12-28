// The detailed Tiger on the nodes of a game tank.
//
// buildTankMesh's vehicle stays what it is: skeleton, hit volumes and fallback.
// This hangs the measured model under the same four live nodes, so pose, turret
// angle, gun laying and a turret that is blown off are inherited, never copied.
// Nothing here touches a gameplay node: the trunnion, the muzzle, the ports and
// the boxes are numbers of the tiger spec and hold for every tank of the type.
//
// Geometry keeps the model's own rest coordinates (gun forward and level); only
// the four nodes below carry an offset, so the sky table of the outside
// material can be looked up with the raw vertex position.
import * as THREE from 'three';
import { addShadowProxy, elevMinOver } from '../tanks.js';
import { wreckMaterial } from '../tankEntity.js';
import { markShared } from '../../core/materials.js';
import { sightHidesOwnTank, stationHidesOwnTurret } from '../interior/sight.js';
import { GroundShade } from './ground.js';

const FRAMES = ['hull', 'turret', 'gun', 'recoil'];
const DEG = Math.PI / 180;
const TAU = Math.PI * 2;

// model frame -> node: 1 cm down to the ground, 8.2 cm back so that the model's
// turret ring lies on turretGroup; then the ring's and the trunnions' own place
export const RIG_OFFSET = {
  hull: [0, -0.010, -0.082],
  turret: [0, -1.790, -0.282],
  gun: [0, -2.215, -1.462],
  recoil: [0, -2.215, -1.462],
};

// The outline over everything drawn, hull frame, gun forward (without the
// aerial). The ground is y 0.
export const RIG_OUTLINE = {
  min: [-1.853, 0, -3.046], max: [1.853, 3.05, 3.415], muzzle: 5.52, ground: 0,
};

// the shot: out .58 m in .07 s, home again over 1.2 s
export const RECOIL = { travel: 0.58, back: 0.07, home: 1.2 };
export function recoilTravel(t) {
  if (!(t >= 0) || t >= RECOIL.back + RECOIL.home) return 0;
  if (t < RECOIL.back) return RECOIL.travel * Math.sin((t / RECOIL.back) * Math.PI * 0.5);
  return RECOIL.travel * (1 - (t - RECOIL.back) / RECOIL.home) ** 1.6;
}
// the cam opens the breech over the last of the run-out and the case leaves
const WEDGE_OPEN = [0.55, 0.78];
const EJECT_AT = 0.76;
// reload fraction over which the wedge shuts behind the round (layer.js)
const WEDGE_SHUT = [0.8, 0.87];

// Exhaust shields, air filters and their hoses stand higher than a depressed
// barrel: over the rear the gun stops earlier (elevMin, by the spec's own
// numbers). The game's gun knows that stop; where it is still below it, as on
// its way there, the drawn one rides up as if on a cam. Both in radians.
export function rearLift(spec, yaw, pitch) {
  const least = elevMinOver(spec, yaw / DEG) * DEG;
  // (in front the gun may hang as low as the game lets it)
  return Math.abs(Math.atan2(Math.sin(yaw), Math.cos(yaw))) < REAR ? 0 : Math.max(0, least - pitch);
}
const REAR = 2.0;

// The aerial stands where the barrel sweeps over the right rear corner. It has a
// spring in its foot: the barrel lays it down to the rear, and it comes up again
// behind it. Turret angles to the right of the bow in degrees: [up, down] on the
// way in and [down, up] on the way out. Between the two inner ones the barrel is
// over the aerial's place or, further round, over the aerial lying there.
const AERIAL = { name: 'antenna_rod', in: [88, 108], out: [158, 177], lie: -88 };
export function aerialDown(yaw) {
  const a = (((-yaw / DEG) % 360) + 360) % 360;
  return smooth(AERIAL.in[0], AERIAL.in[1], a) * (1 - smooth(AERIAL.out[0], AERIAL.out[1], a));
}

// [angle shut, angle open] in degrees about the lid's own hinge. The two turret
// lids are modelled open, the others shut; tank.json may override.
const LIDS = {
  cupola_lid: [106, 0],
  loader_lid: [-90, 0],
  lid_driver: [0, 100],
  lid_radio: [0, 100],
  deck_hatch: [0, -72],
};
const LID_ALIAS = {
  commander: 'cupola_lid', loader: 'loader_lid', driver: 'lid_driver', radio: 'lid_radio', engine: 'deck_hatch',
};
const LID_TIME = 0.7; // s from shut to open

// Dark plugs under an open hatch and in the turret ring: without the inside sets
// there is nothing behind the hole. Model frame.
const PLUGS = [
  { lid: 'cupola_lid', frame: 'turret', at: [0.545, 2.86, -0.14], r: 0.26 },
  { lid: 'loader_lid', frame: 'turret', at: [-0.655, 2.6, 0.185], size: [0.54, 0.36] },
  { lid: 'lid_driver', frame: 'hull', at: [0.905, 1.765, 2.005], r: 0.24 },
  { lid: 'lid_radio', frame: 'hull', at: [-0.905, 1.765, 2.005], r: 0.24 },
  { lid: 'deck_hatch', frame: 'hull', at: [0, 1.7, -1.54], size: [1.1, 0.96] },
  // the ring: a burnt-out well from the race inwards, [radius, height] from the
  // rim to the bottom
  { ring: true, frame: 'hull', at: [0, 0, 0.282], well: [[0.965, 1.82], [0.955, 1.62], [0.9, 1.2], [0.7, 1.08], [0, 1.05]] },
  { ring: true, frame: 'turret', at: [0, 0, 0.282], well: [[1.12, 1.9], [0.97, 1.96], [0.86, 2.2], [0.7, 2.36], [0, 2.4]] },
];
// The turret's floor and a sheet across its open front, for their shadow alone:
// with nothing in it the sun would shine in beside the gun and out again on to
// the ring.
const FLOOR = { at: [0, 1.935, 0.282], r: 1.02 };
const FRONT = { at: [0, 2.24, 1.37], w: 1.96, h: 0.5 };

let plugMat = null;
function plugMaterial() {
  if (!plugMat) {
    plugMat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide });
    plugMat.name = 'tiger dark plug';
    markShared(plugMat);
  }
  return plugMat;
}

// linear: soot at the rim, nothing to be seen further down
const SOOT = [0.0095, 0.008, 0.007];
const DEEP = [0.0018, 0.0015, 0.0015];
function plugGeometry(p) {
  let geo;
  if (p.well) geo = new THREE.LatheGeometry(p.well.map(([r, y]) => new THREE.Vector2(r, y)), 40);
  else {
    geo = p.r ? new THREE.CircleGeometry(p.r, 28) : new THREE.PlaneGeometry(p.size[0], p.size[1]);
    geo.rotateX(-Math.PI / 2);
  }
  const at = geo.attributes.position;
  const c = new Float32Array(at.count * 3);
  for (let i = 0; i < at.count; i++) {
    const k = p.well ? smooth(0, 0.45, Math.abs(at.getY(i) - p.well[0][1])) : 1;
    for (let j = 0; j < 3; j++) c[i * 3 + j] = SOOT[j] + (DEEP[j] - SOOT[j]) * k;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
  return geo;
}

const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const noRaycast = () => {}; // a million triangles without a tree
const _m = new THREE.Matrix4();
const _n = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _a = new THREE.Vector3();

const LEVELS = ['full', 'mid', 'low'];
const setsOf = (pack, level) => (level === 'full' ? pack.sets : pack[level]);

// Turn by `deg` about an axis through a point that stays where it is.
function about(out, p, axis, deg) {
  _q.setFromAxisAngle(_a.copy(axis).normalize(), deg * DEG);
  out.makeRotationFromQuaternion(_q);
  _a.copy(p).applyMatrix4(out);
  return out.setPosition(p.x - _a.x, p.y - _a.y, p.z - _a.z);
}

// ---------------------------------------------------------------------------
// the chain
// ---------------------------------------------------------------------------
// The pack holds every link where it lies at rest. Links are counted round the
// loop, forward along the ground, so rolling forward by one link puts link i
// where i - 1 was: at a whole number of links the chain is exactly the rest
// chain and its pins sit in the sprocket's teeth as modelled. Between two rest
// places a pin runs on the closed curve through all of them (Catmull-Rom), and
// a link points from its own pin to the next one's, so no gap opens on a bend.
export class Chain {
  constructor(layout, from, count) {
    this.n = count;
    this.from = from;
    this.x = layout[from * 16 + 12];
    this.sx = layout[from * 16] < 0 ? -1 : 1;
    this.y = new Float64Array(count);
    this.z = new Float64Array(count);
    let low = Infinity;
    for (let i = 0; i < count; i++) {
      this.y[i] = layout[(from + i) * 16 + 13];
      this.z[i] = layout[(from + i) * 16 + 14];
      low = Math.min(low, this.y[i]);
    }
    // the pitch on the ground, so that the lying links stand still on it
    let sum = 0;
    let k = 0;
    let loop = 0;
    // which neighbour a link points at (-Z of the link): the two sides are the
    // same part turned round
    let ahead = 0;
    let behind = 0;
    for (let i = 0; i < count; i++) {
      const j = (i + 1) % count;
      const h = (i + count - 1) % count;
      const dy = this.y[j] - this.y[i];
      const dz = this.z[j] - this.z[i];
      const d = Math.hypot(dy, dz);
      loop += d;
      if (this.y[i] < low + 0.0012 && this.y[j] < low + 0.0012) {
        sum += d;
        k++;
      }
      const by = -layout[(from + i) * 16 + 9];
      const bz = -layout[(from + i) * 16 + 10];
      ahead += by * dy + bz * dz;
      behind += by * (this.y[h] - this.y[i]) + bz * (this.z[h] - this.z[i]);
    }
    this.next = ahead >= behind ? 1 : -1;
    this.loop = loop;
    this.pitch = k ? sum / k : loop / count;
    this._y = new Float64Array(count);
    this._z = new Float64Array(count);
  }

  // Write this side's link matrices for a chain that has run `phase` links.
  write(out, phase) {
    const n = this.n;
    const whole = Math.floor(phase);
    const f = phase - whole;
    // Catmull-Rom weights at j - f, over j - 2 .. j + 1
    const t = 1 - f;
    const t2 = t * t;
    const t3 = t2 * t;
    const w0 = -0.5 * t3 + t2 - 0.5 * t;
    const w1 = 1.5 * t3 - 2.5 * t2 + 1;
    const w2 = -1.5 * t3 + 2 * t2 + 0.5 * t;
    const w3 = 0.5 * t3 - 0.5 * t2;
    const { y, z, _y: qy, _z: qz } = this;
    for (let j = 0; j < n; j++) {
      const a = (j + n - 2) % n;
      const b = (j + n - 1) % n;
      const d = (j + 1) % n;
      qy[j] = y[a] * w0 + y[b] * w1 + y[j] * w2 + y[d] * w3;
      qz[j] = z[a] * w0 + z[b] * w1 + z[j] * w2 + z[d] * w3;
    }
    const shift = ((whole % n) + n) % n;
    const sx = this.sx;
    for (let i = 0; i < n; i++) {
      const j = (i + n - shift) % n;
      const k = (j + n + this.next) % n;
      let dy = qy[k] - qy[j];
      let dz = qz[k] - qz[j];
      const l = Math.hypot(dy, dz) || 1;
      dy /= l;
      dz /= l;
      const o = (this.from + i) * 16;
      out[o] = sx; out[o + 1] = 0; out[o + 2] = 0; out[o + 3] = 0;
      out[o + 4] = 0; out[o + 5] = -dz * sx; out[o + 6] = dy * sx; out[o + 7] = 0;
      out[o + 8] = 0; out[o + 9] = -dy; out[o + 10] = -dz; out[o + 11] = 0;
      out[o + 12] = this.x; out[o + 13] = qy[j]; out[o + 14] = qz[j]; out[o + 15] = 1;
    }
  }
}

// One wheel instance turned by `ang` about its axle (its own origin): positive
// carries the top forward, as spinPoint in tanks.js.
function spinInto(out, rest, o, ang) {
  const c = Math.cos(ang);
  const s = Math.sin(ang);
  for (let k = 0; k < 12; k += 4) {
    const y = rest[o + k + 1];
    const z = rest[o + k + 2];
    out[o + k] = rest[o + k];
    out[o + k + 1] = y * c - z * s;
    out[o + k + 2] = y * s + z * c;
  }
}

// ---------------------------------------------------------------------------
// shadow bodies
// ---------------------------------------------------------------------------
// Position-only shapes for the world's shadow map, one per moving frame, from
// the pack's proxy.json; shared by every rig of the pack. Without that file
// plain stand-ins from the model's outline.
const proxyCache = new WeakMap();

function mergeSolids(list) {
  let nv = 0;
  let ni = 0;
  for (const g of list) {
    nv += g.attributes.position.count;
    ni += g.index ? g.index.count : g.attributes.position.count;
  }
  const pos = new Float32Array(nv * 3);
  const idx = nv < 65535 ? new Uint16Array(ni) : new Uint32Array(ni);
  let at = 0;
  let k = 0;
  for (const g of list) {
    const p = g.attributes.position;
    pos.set(p.array.subarray(0, p.count * 3), at * 3);
    const n = g.index ? g.index.count : p.count;
    const from = g.index ? g.index.array : null;
    for (let i = 0; i < n; i++) idx[k++] = (from ? from[i] : i) + at;
    at += p.count;
    g.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  return out;
}

const box = (x0, x1, y0, y1, z0, z1) => new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0)
  .translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);

// A slab whose top runs through four corners [x, y, z] (round the edge)
function plate(corners, thick) {
  const g = new THREE.BoxGeometry(1, 1, 1);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const c = corners[p.getZ(i) > 0 ? (p.getX(i) > 0 ? 1 : 0) : (p.getX(i) > 0 ? 2 : 3)];
    p.setXYZ(i, c[0], c[1] - (p.getY(i) > 0 ? 0 : thick), c[2]);
  }
  return g;
}

// The hull's plain bodies: the box with its sponsons, the guards over the
// tracks, the stacks and cleaners behind, and each track with its wheels as one slab inside the chain. A mesh
// thinned out for shadows leaves splinters of the running gear, and the sun
// came through between them.
const TRACK_IN = 1.045;
const TRACK_OUT = 1.775;
function hullSolids(pack) {
  const list = [box(-1.02, 1.02, 0.49, 1.4, -2.45, 3.05), box(-1.565, 1.565, 1.34, 1.81, -2.47, 2.52),
    box(-1.565, 1.565, 1.12, 1.4, -2.47, 0)];
  let link = null;
  for (const set of pack.sets.values()) link = link || set.groups.find((g) => g.name === 'link' && g.layout);
  for (const s of [1, -1]) {
    const x = (v) => v * s;
    // side guard, front guard and the flap behind: outer edge lower
    list.push(plate([[x(1.55), 1.48, 2.6], [x(1.853), 1.405, 2.6], [x(1.853), 1.125, -2.43], [x(1.55), 1.26, -2.43]], 0.03));
    list.push(plate([[x(1.0), 1.32, 3.41], [x(1.8), 1.31, 3.41], [x(1.8), 1.44, 2.6], [x(1.0), 1.44, 2.6]], 0.03));
    list.push(plate([[x(1.0), 1.13, -2.43], [x(1.8), 1.13, -2.43], [x(1.8), 0.85, -2.73], [x(1.0), 0.85, -2.73]], 0.03));
    // exhaust shroud, leaning back, and the two air cleaners beside it
    list.push(new THREE.CylinderGeometry(0.235, 0.22, 1.14, 14).rotateX(-0.16).translate(x(0.35), 1.42, -2.635));
    for (const c of [1.07, 1.42]) list.push(new THREE.CylinderGeometry(0.155, 0.155, 0.42, 12).translate(x(c), 1.81, -2.7));
    if (!link) {
      const a = Math.min(x(TRACK_IN), x(TRACK_OUT));
      const w = TRACK_OUT - TRACK_IN;
      list.push(box(a, a + w, 0.02, 0.96, -1.75, 2.35), box(a, a + w, 0.35, 1.0, -2.45, 3.25), box(a, a + w, 0.6, 1.25, 2.3, 3.35));
      continue;
    }
    // the chain's own loop, moved out to the pads
    const half = link.layout.length / 32;
    const c = new Chain(link.layout, link.layout[12] * s > 0 ? 0 : half, half);
    const pts = [];
    for (let i = 0; i < half; i += 2) {
      const j = (i + 2) % half;
      const h = (i + half - 2) % half;
      const dz = c.z[j] - c.z[h];
      const dy = c.y[j] - c.y[h];
      const l = Math.hypot(dz, dy) || 1;
      pts.push(new THREE.Vector2(c.z[i] + (dy / l) * 0.045, c.y[i] - (dz / l) * 0.045));
    }
    const area = THREE.ShapeUtils.area(pts);
    if (area < 0) {
      // round the other way: out was in
      for (let i = 0; i < pts.length; i++) {
        const k = i * 2;
        pts[i].set(2 * c.z[k] - pts[i].x, 2 * c.y[k] - pts[i].y);
      }
    }
    const n = pts.length;
    const pos = [];
    for (const e of [TRACK_IN, TRACK_OUT]) for (const q of pts) pos.push(x(e), q.y, q.x);
    const ix = [];
    for (const f of THREE.ShapeUtils.triangulateShape(pts, [])) ix.push(f[0], f[1], f[2], f[0] + n, f[2] + n, f[1] + n);
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      ix.push(i, j, j + n, i, j + n, i + n);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setIndex(ix);
    list.push(g);
  }
  return list;
}

// What the file's hull body says about everything but tracks and guards.
function withoutRunningGear(src) {
  const p = src.attributes.position;
  const at = p.array;
  const ix = src.index.array;
  const out = new Uint8Array(p.count);
  for (let i = 0; i < p.count; i++) {
    const y = at[3 * i + 1];
    out[i] = y < 0.46 || (Math.abs(at[3 * i]) > 1.0 && y < 1.5 && at[3 * i + 2] > -2.75) ? 1 : 0;
  }
  const keep = new Uint32Array(ix.length);
  let n = 0;
  for (let i = 0; i < ix.length; i += 3) {
    if (out[ix[i]] || out[ix[i + 1]] || out[ix[i + 2]]) continue;
    keep[n++] = ix[i];
    keep[n++] = ix[i + 1];
    keep[n++] = ix[i + 2];
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', p);
  g.setIndex(new THREE.BufferAttribute(keep.subarray(0, n), 1));
  return g;
}

function standInProxies(pack) {
  const tube = (r, z0, z1, y) => new THREE.CylinderGeometry(r, r, z1 - z0, 16)
    .rotateX(Math.PI / 2).translate(0, y, (z0 + z1) / 2);
  const drum = new THREE.CylinderGeometry(1.16, 1.16, 0.83, 28).translate(0, 2.235, 0.282);
  const cup = new THREE.CylinderGeometry(0.4, 0.4, 0.28, 18).translate(0.545, 2.79, -0.14);
  return {
    hull: mergeSolids(hullSolids(pack)),
    turret: mergeSolids([drum, cup, box(-0.8, 0.8, 1.85, 2.6, 0.9, 1.55), box(-0.7, 0.7, 1.97, 2.65, -1.28, -0.7)]),
    gun: mergeSolids([box(-0.735, 0.85, 1.94, 2.49, 1.45, 1.75), tube(0.155, 1.7, 2.65, 2.215)]),
    recoil: mergeSolids([tube(0.09, 2.6, 5.05, 2.215), tube(0.142, 5.05, 5.6, 2.215)]),
  };
}

export function proxiesOf(pack) {
  let set = proxyCache.get(pack);
  if (set) return set;
  const src = pack.proxy || {};
  let spare = null;
  set = {};
  for (const f of FRAMES) {
    const given = src[f] && src[f].geometry;
    let g = given || (spare || (spare = standInProxies(pack)))[f];
    if (given && f === 'hull') g = mergeSolids([withoutRunningGear(given), ...hullSolids(pack)]);
    g.computeBoundingBox();
    g.computeBoundingSphere();
    markShared(g);
    set[f] = g;
  }
  proxyCache.set(pack, set);
  return set;
}

// The hangar runs no shadow gate, and after a battle the gated material is
// left switched off: the stage's bodies wear one of their own.
let stageProxyMat = null;
function stageProxyMaterial() {
  if (!stageProxyMat) {
    stageProxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
    stageProxyMat.name = 'shadow proxy (stage)';
    stageProxyMat.shadowSide = THREE.DoubleSide;
    markShared(stageProxyMat);
  }
  return stageProxyMat;
}

// ---------------------------------------------------------------------------
export class TigerRig {
  // `tank`: a Tank, or a stand-in with group, turretGroup, gunGroup and
  // recoilGroup (the hangar). `pack`: pack.js. `mats`: materials.js.
  constructor(tank, pack, mats) {
    this.tank = tank;
    this.pack = pack;
    this.mats = mats;
    this.variant = '131';
    this.level = 'old';
    this.stage = !!(mats && mats.kind === 'stage');
    this.disposed = false;
    this.wrecked = false;
    this.blown = false;      // the turret has left its ring
    this.exhaust = null;     // hull frame, while the detailed model is shown
    this.meshes = [];        // what is drawn at this level (shadow map, checks)

    const gun = tank.gunGroup;
    this.at = {
      hull: tank.group,
      turret: tank.turretGroup,
      gun,
      recoil: tank.recoilGroup || (gun.userData && gun.userData.recoilGroup),
    };
    this.nodes = {};
    for (const f of FRAMES) {
      const n = new THREE.Group();
      n.name = `tiger131 ${f}`;
      n.userData.tigerNode = true;
      n.position.fromArray(RIG_OFFSET[f]);
      n.visible = false;
      this.at[f].add(n);
      this.nodes[f] = n;
    }

    this.levels = { full: null, mid: null, low: null };
    this._bent = 0;          // the aerial: 0 up .. 1 down
    // chain and wheels: metres run, unwrapped; doubles hold a day's driving
    this.total = [0, 0, 0, 0]; // belt L, belt R, wheels L, wheels R
    this._last = null;
    this._wrap = (tank.runningGear && tank.runningGear.wrap) || 500;
    this._ran = true;

    // the shot
    this.shotAge = Infinity;
    this._z = tank.recoilZ || 0;
    // what the inside of the gun reads: metres back, seconds since the shot,
    // how far the wedge is open, and whether the case left on this tick
    this.breech = { travel: 0, age: Infinity, open: 0, eject: false };

    // lids, all shut
    this.lids = {};
    const table = { ...LIDS, ...((pack.meta && pack.meta.lids) || {}) };
    for (const k of Object.keys(LIDS)) {
      this.lids[k] = { shut: table[k][0], open: table[k][1], want: 0, k: 0, plug: null };
    }
    this.insideShown = false; // an inside set is drawn behind the open hatches
    this.seated = false;      // the player's eye is inside
    this.ringPlugs = [];
    this._buildPlugs();

    this._collectOld();
    this._buildProxies();
    this.ground = null;
    if (mats && mats.ground) {
      this.ground = new GroundShade(this, mats.ground, this.stage);
      this.nodes.hull.add(this.ground.mesh);
    }
    if (tank.alive === false) this.onDestroyed(!!tank.exploded);
  }

  // ------------------------------------------------------------------ build
  // The outside sets of one level under their nodes. Instance matrices are this
  // tank's own; geometry and materials are everybody's.
  _build(level) {
    const sets = setsOf(this.pack, level);
    if (!sets || !sets.size) return null;
    const L = { holders: {}, meshes: [], spin: [], links: null, hoses: [], lids: {}, rod: null, ran: null };
    for (const f of FRAMES) {
      const h = new THREE.Group();
      h.name = `${level} ${f}`;
      h.visible = false;
      L.holders[f] = h;
    }
    for (const [name, set] of sets) {
      if (set.light || set.inside) continue;
      const mat = this.mats.out.get(name);
      if (!mat) continue;
      const roll = (set.extra && set.extra._ROLL) || {};
      // The middle mesh wears the whole barrel, 3 900 triangles against 1 300: the
      // driver and the bow gunner have the muzzle brake right before their glass.
      const whole = level === 'mid' && this.pack.sets.get(name);
      for (const it of set.groups) {
        const g = (it.name === 'barrel' && whole && whole.groups.find((w) => w.name === 'barrel')) || it;
        const n = g.layout ? g.layout.length / 16 : 0;
        let o;
        if (n) {
          o = new THREE.InstancedMesh(g.geometry, this._dress(mat.inst || mat.mesh), n);
          o.instanceMatrix.array.set(g.layout);
          this._bound(o, g);
          const moves = g.name === 'link' || roll[g.name];
          if (moves) o.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
          if (g.name === 'link') {
            const half = n / 2;
            L.links = { mesh: o, sides: this._sides(g.layout, half) };
          } else if (roll[g.name]) {
            L.spin.push({ mesh: o, rest: g.layout, r: roll[g.name], name: g.name, n });
          }
        } else {
          o = new THREE.Mesh(g.geometry, this._dress(mat.mesh));
        }
        // (written as an instance or as a plain part)
        if (g.name === AERIAL.name && g.pivot && n <= 1) {
          o.frustumCulled = false; // its bounds are those of the upright rod
          L.rod = { mesh: o, p: g.pivot.p, a: g.pivot.a, k: 0, rest: n ? g.layout : null };
        }
        o.name = g.name;
        o.matrixAutoUpdate = false;
        o.castShadow = false;
        o.receiveShadow = true;
        o.raycast = noRaycast;
        o.userData.rig = this;
        o.userData.set = name;
        if (mat.depth) o.customDepthMaterial = mat.depth;
        if (g.name === 'hoses') L.hoses.push(o);
        if (this.lids[g.name] && g.pivot && !n) L.lids[g.name] = { mesh: o, p: g.pivot.p, a: g.pivot.a };
        L.holders[g.frame].add(o);
        L.meshes.push(o);
      }
    }
    // the sprocket's teeth follow the chain, not a radius that is a hair off
    const drive = L.spin.find((s) => s.name === 'sprocket');
    if (drive && L.links) {
      const teeth = Math.round((TAU * drive.r) / L.links.sides[0].pitch);
      drive.teeth = teeth;
    }
    for (const f of FRAMES) this.nodes[f].add(L.holders[f]);
    this._writeRun(L);
    this._writeLids(L);
    this._writeRod(L);
    return L;
  }

  // links 0 .. half-1 are one side, the rest the other; [left, right]
  _sides(layout, half) {
    const a = new Chain(layout, 0, half);
    const b = new Chain(layout, half, half);
    return a.x > b.x ? [a, b] : [b, a];
  }

  // Bounds over all instances; the parts turn in place, so they hold.
  _bound(mesh, g) {
    if (!g.geometry.boundingBox) g.geometry.computeBoundingBox();
    const all = new THREE.Box3();
    const one = new THREE.Box3();
    for (let i = 0; i < g.layout.length; i += 16) {
      all.union(one.copy(g.geometry.boundingBox).applyMatrix4(_m.fromArray(g.layout, i)));
    }
    mesh.boundingBox = all.expandByScalar(0.1);
    mesh.boundingSphere = all.getBoundingSphere(new THREE.Sphere());
  }

  _dress(mat) {
    return this.wrecked ? wreckMaterial(mat, mat.userData.coatY ?? 0.136) : mat;
  }

  _buildPlugs() {
    for (const p of PLUGS) {
      const o = new THREE.Mesh(plugGeometry(p), plugMaterial());
      o.name = 'tiger plug';
      o.position.fromArray(p.at);
      o.visible = false;
      o.castShadow = o.receiveShadow = false;
      o.raycast = noRaycast;
      this.nodes[p.frame].add(o);
      if (p.ring) this.ringPlugs.push(o);
      else this.lids[p.lid].plug = o;
    }
    this.blockers = [
      [new THREE.CircleGeometry(FLOOR.r, 40).rotateX(-Math.PI / 2), FLOOR],
      [new THREE.PlaneGeometry(FRONT.w, FRONT.h), FRONT],
    ].map(([geo, { at }]) => {
      const o = new THREE.Mesh(geo, plugMaterial());
      o.name = 'tiger plug';
      o.position.fromArray(at);
      o.visible = false;
      o.raycast = noRaycast;
      this.nodes.turret.add(o);
      return o;
    });
  }

  // The procedural vehicle's meshes, which this model takes turns with. The
  // contact shadow stays for both, the shadow proxies are swapped apart.
  // Only what the builder made: other things hang on a tank too.
  _collectOld() {
    const made = this.tank.builderGeos;
    this.old = [];
    this.oldShown = [];
    this.oldCasters = [];
    this.contact = null;
    this.tank.group.traverse((o) => {
      if (!o.isMesh || o.userData.rig || o.name === 'tiger plug') return;
      if (o.name === 'contactShadow') {
        this.contact = o;
        return;
      }
      if (o.name === 'shadowProxy' || (made && !made.has(o.geometry))) return;
      this.old.push(o);
    });
    this.contactWas = !this.contact || this.contact.visible;
  }

  // On the game's own nodes and named like the others: a seat in the turret
  // hides the turret's meshes but keeps its shadow.
  _buildProxies() {
    const geo = proxiesOf(this.pack);
    const mat = this.stage ? stageProxyMaterial() : null;
    this.proxies = FRAMES.map((f) => {
      const o = addShadowProxy(this.at[f], geo[f], THREE.DoubleSide, mat);
      o.position.fromArray(RIG_OFFSET[f]);
      o.castShadow = false;
      o.userData.tigerProxy = true;
      return o;
    });
  }

  // ------------------------------------------------------------------ levels
  // Which mesh a level is really drawn with: the next finer one stands in for a
  // family the pack does not have.
  _key(level) {
    const p = this.pack;
    if (level === 'low' && p.low && p.low.size) return 'low';
    return level !== 'full' && p.mid && p.mid.size ? 'mid' : 'full';
  }

  // Build a level ahead of its use, a few milliseconds each: true when there was
  // something to do.
  prepare(level) {
    if (this.disposed || level === 'old') return false;
    const key = this._key(level);
    if (this.levels[key]) return false;
    this.levels[key] = this._build(key);
    return !!this.levels[key];
  }
  has(level) {
    return level === 'old' || !!this.levels[this._key(level)];
  }

  // What throws this tank's own shadow: the middle meshes while the whole ones
  // are drawn (they lie within a few millimetres of them, a quarter of the
  // triangles), else what is drawn.
  get casters() {
    const L = this.level === 'full' && this.levels.mid;
    return L ? L.meshes : this.meshes;
  }

  // 'full' | 'mid' | 'low' | 'old'. A plain flip of flags.
  show(level) {
    if (this.disposed) return this.level;
    let L = null;
    if (level !== 'old') {
      const key = this._key(level);
      L = this.levels[key] || (this.levels[key] = this._build(key));
      if (!L) level = 'old';
    }
    if (level === this.level) return level;
    const was = this.level;
    const tank = this.tank;
    // a sight or a closed seat has hidden part of the vehicle: give it back
    // first, the camera code hides the new nodes on its next frame
    sightHidesOwnTank(tank, false);
    stationHidesOwnTurret(tank, false);

    for (const k of LEVELS) {
      const lv = this.levels[k];
      if (lv) for (const f of FRAMES) lv.holders[f].visible = lv === L;
    }
    for (const f of FRAMES) this.nodes[f].visible = !!L;
    this.meshes = L ? L.meshes : [];
    if (was === 'old') {
      // (a decal says no by itself while it wears another view's material)
      this.oldShown = this.old.map((o) => o.visible || o.name === 'hullMarks' || o.name === 'turMarks');
      for (const o of this.old) o.visible = false;
    }
    if (level === 'old') this.old.forEach((o, i) => { o.visible = this.oldShown[i]; });
    this._casters(level !== 'old');
    this._contact(level !== 'old');
    this.exhaust = level !== 'old' ? EXHAUST : null;
    this.level = level;
    if (L) {
      this._ran = true;
      this._run();
      this._lidsNow();
      this._plugs();
    }
    return level;
  }

  // Who casts into the world's shadow map. gateTankShadows keeps a list of a
  // tank's casters and may have them switched off right now: put them back on
  // and let it make a new list.
  _casters(on) {
    const ud = this.tank.group.userData;
    const st = ud.shadowGate;
    if (st) {
      if (!st.on) for (const o of st.list) o.castShadow = true;
      delete ud.shadowGate;
    }
    if (on) {
      if (!this.oldCasters.length) {
        this.tank.group.traverse((o) => {
          if (o.isMesh && o.castShadow && !o.userData.tigerProxy && !o.userData.rig) this.oldCasters.push(o);
        });
      }
      for (const o of this.oldCasters) o.castShadow = false;
    } else {
      for (const o of this.oldCasters) o.castShadow = true;
      this.oldCasters.length = 0;
    }
    for (const o of this.proxies) o.castShadow = on;
  }

  // the old vehicle's dark disc under the belly gives way to a shade of our own
  _contact(on) {
    if (this.contact) this.contact.visible = on && this.ground ? false : this.contactWas;
    if (on && this.ground) this.ground.update();
  }

  // ------------------------------------------------------------------ motion
  // The tank's running totals (tankEntity runTracks), metres, left = +X. They
  // fold back at runningGear.wrap; here only the steps count, so the fold is
  // never seen.
  run(beltL, beltR, wheelL = beltL, wheelR = beltR) {
    const now = [beltL, beltR, wheelL, wheelR];
    const last = this._last;
    if (!last) {
      this.total = now.slice();
      this._last = now;
      this._ran = true;
    } else {
      for (let i = 0; i < 4; i++) {
        let d = now[i] - last[i];
        if (d === 0) continue;
        if (Math.abs(d) > this._wrap * 0.5) d -= Math.sign(d) * this._wrap;
        this.total[i] += d;
        last[i] = now[i];
        this._ran = true;
      }
    }
    if (this._ran && this.level !== 'old') this._run();
  }

  // where the turret stands, for the sky table and the shadow map
  get turretYaw() {
    return this.at.turret.rotation.y;
  }

  // the meshes on the screen and, where those are others, the ones that throw
  // the tank's own shadow
  _shown() {
    const on = this._on || (this._on = []);
    on.length = 0;
    if (this.level === 'old') return on;
    const L = this.levels[this._key(this.level)];
    if (L) on.push(L);
    if (this.level === 'full' && this.levels.mid && this.levels.mid !== L) on.push(this.levels.mid);
    return on;
  }
  _run() {
    this._ran = false;
    for (const L of this._shown()) this._writeRun(L);
  }
  _lidsNow() {
    for (const L of this._shown()) this._writeLids(L);
    for (const L of this._shown()) this._writeRod(L);
  }

  _writeRun(L) {
    const t = this.total;
    if (L.ran && L.ran[0] === t[0] && L.ran[1] === t[1] && L.ran[2] === t[2] && L.ran[3] === t[3]) return;
    L.ran = t.slice();
    let phase = null;
    if (L.links) {
      const [l, r] = L.links.sides;
      phase = [t[0] / l.pitch, t[1] / r.pitch];
      const out = L.links.mesh.instanceMatrix;
      l.write(out.array, phase[0]);
      r.write(out.array, phase[1]);
      out.needsUpdate = true;
    }
    for (const s of L.spin) {
      const out = s.mesh.instanceMatrix;
      // sprocket and idler turn with the chain, road wheels with the ground
      const driven = s.name === 'sprocket' || s.name === 'idler';
      for (let i = 0; i < s.n; i++) {
        const o = i * 16;
        const side = s.rest[o + 12] > 0 ? 0 : 1;
        const ang = s.teeth && phase
          ? ((phase[side] / s.teeth) % 1) * TAU
          : (t[driven ? side : side + 2] / s.r) % TAU;
        spinInto(out.array, s.rest, o, ang);
      }
      out.needsUpdate = true;
    }
  }

  // A shot left the gun (also seen by itself, from the tank's recoil).
  fired() {
    this.shotAge = 0;
    this.breech.eject = false;
  }

  // 0 shut .. 1 open; a lid takes its time. Seat names work as well.
  setLid(name, k, now = false) {
    const lid = this.lids[LID_ALIAS[name] || name];
    if (!lid) return;
    lid.want = Math.min(1, Math.max(0, +k || 0));
    if (now) {
      lid.k = lid.want;
      this._lidsNow();
      this._plugs();
    }
  }

  // Every frame, for living tanks and for wrecks alike: a gun that was still
  // back when its crew died comes home all the same.
  tick(dt, tank = this.tank) {
    if (this.disposed) return;
    const b = this.breech;
    const z = tank.recoilZ || 0;
    if (z < -0.05 && z < this._z - 0.04 && this.shotAge > 0.04) this.fired();
    else if (this.shotAge < Infinity) this.shotAge += dt;
    this._z = z;
    if (this.shotAge > 30) this.shotAge = Infinity;
    const s = recoilTravel(this.shotAge);
    const was = b.age;
    b.travel = s;
    b.age = this.shotAge;
    b.eject = was < EJECT_AT && b.age >= EJECT_AT && b.age < EJECT_AT + 1;
    b.open = this._wedge(tank);
    // recoilGroup carries the game's own short kick: take it back out, or a
    // wreck would keep it for good
    const lift = this.blown ? 0 : rearLift(tank.spec, this.turretYaw, -this.at.gun.rotation.x);
    this._pose(2, lift, 0, 0);
    this._pose(3, lift, s, this.at.recoil.position.z);

    if (!this.wrecked && tank.alive === false) this.onDestroyed(!!tank.exploded);
    if (this.ground && this.level !== 'old') this.ground.update();
    if (tank.beltRunL !== undefined) this.run(tank.beltRunL, tank.beltRunR, tank.wheelRunL, tank.wheelRunR);

    let moved = false;
    for (const k of Object.keys(this.lids)) {
      const lid = this.lids[k];
      if (lid.k === lid.want) continue;
      const step = dt / LID_TIME;
      lid.k = lid.want > lid.k ? Math.min(lid.want, lid.k + step) : Math.max(lid.want, lid.k - step);
      moved = true;
    }
    // (a turret in the air bends nothing)
    const bent = this.blown ? 0 : aerialDown(this.turretYaw);
    if (bent !== this._bent) {
      this._bent = bent;
      moved = true;
    }
    if (moved) {
      this._lidsNow();
      this._plugs();
    }
  }

  // How low the gun may go with the turret at `yawDeg` off the bow, degrees.
  elevMin(yawDeg) {
    return elevMinOver(this.tank.spec, yawDeg);
  }

  // gun and recoil node (and their shadow proxies): the trunnion is the origin of
  // gunGroup, so a lift turns the offset with it
  _pose(i, lift, back, own) {
    const f = FRAMES[i];
    const [x, y, z0] = RIG_OFFSET[f];
    const z = z0 - back;
    const c = Math.cos(lift);
    const s = Math.sin(lift);
    for (const o of [this.nodes[f], this.proxies[i]]) {
      o.rotation.x = -lift;
      o.position.set(x, y * c + z * s, z * c - y * s - own);
    }
  }

  // The wedge: thrown open as the gun comes home, open while the loader works,
  // shut by the round. A load that no shot began (a changed shell) opens it by
  // the clock of the reload alone.
  _wedge(tank) {
    if (!(tank.reload > 0)) return 0;
    const u = Number.isFinite(tank.reloadFrac) ? tank.reloadFrac : 0;
    const opens = this.shotAge < Infinity ? smooth(WEDGE_OPEN[0], WEDGE_OPEN[1], this.shotAge) : smooth(0.02, 0.05, u);
    return opens * (1 - smooth(WEDGE_SHUT[0], WEDGE_SHUT[1], u));
  }

  _writeLids(L) {
    for (const k of Object.keys(L.lids)) {
      const { mesh, p, a } = L.lids[k];
      const lid = this.lids[k];
      about(mesh.matrix, p, a, lid.shut + (lid.open - lid.shut) * smooth(0, 1, lid.k));
      mesh.matrixWorldNeedsUpdate = true;
    }
    const deck = this.lids.deck_hatch.k > 0;
    for (const o of L.hoses) o.visible = !deck; // they lie across the hatch
  }

  _writeRod(L) {
    const r = L.rod;
    if (!r || r.k === this._bent) return;
    r.k = this._bent;
    about(_m, r.p, r.a, AERIAL.lie * r.k);
    if (r.rest) {
      _m.multiply(_n.fromArray(r.rest));
      _m.toArray(r.mesh.instanceMatrix.array);
      r.mesh.instanceMatrix.needsUpdate = true;
    } else {
      r.mesh.matrix.copy(_m);
      r.mesh.matrixWorldNeedsUpdate = true;
    }
  }

  // the inside sets are up (or gone): the plugs would stand in front of them.
  // seated: the eye is in there itself, whatever is drawn around it.
  setInside(on, seated = on) {
    this.insideShown = !!on;
    this.seated = !!seated;
    this._plugs();
  }

  _plugs() {
    for (const k of Object.keys(this.lids)) {
      const lid = this.lids[k];
      if (lid.plug) lid.plug.visible = lid.k > 0 && !this.insideShown;
    }
    // (the turret's front plate stands ten centimetres over the deck: with nothing
    // in the ring the meadow behind the tank would show through there)
    for (const o of this.ringPlugs) o.visible = this.blown || !this.seated;
  }

  // ------------------------------------------------------------------ death
  // The burnt twins of the live materials (tankEntity destroy() has dressed
  // whatever was hanging on the tank; this covers a wreck met later and the
  // level that is not built yet). The turret flies with turretGroup.
  onDestroyed(exploded) {
    this.wrecked = true;
    this.blown = !!exploded;
    for (const k of LEVELS) {
      const L = this.levels[k];
      if (!L) continue;
      for (const o of L.meshes) {
        if (!(o.material.userData && o.material.userData.wreckOf)) o.material = this._dress(o.material);
      }
    }
    this.setInside(false);
  }

  // ------------------------------------------------------------------ end
  // Back to the old vehicle, everything of ours off the tank. Geometry,
  // materials and textures belong to the pack's owner; the instance buffers
  // and the plugs are ours.
  dispose() {
    if (this.disposed) return;
    this.show('old');
    this.disposed = true;
    for (const k of LEVELS) {
      const L = this.levels[k];
      if (L) for (const o of L.meshes) if (o.isInstancedMesh) o.dispose();
    }
    for (const k of Object.keys(this.lids)) if (this.lids[k].plug) this.lids[k].plug.geometry.dispose();
    for (const o of this.ringPlugs) o.geometry.dispose();
    for (const o of this.blockers) o.geometry.dispose();
    if (this.ground) this.ground.dispose();
    for (const f of FRAMES) this.nodes[f].removeFromParent();
    for (const o of this.proxies) o.removeFromParent();
    delete this.tank.group.userData.shadowGate;
    this.meshes = [];
    this.levels = { full: null, mid: null, low: null };
    if (this.tank.detail === this) this.tank.detail = null;
  }
}

// between the two stacks behind the rear plate, hull frame
const EXHAUST = new THREE.Vector3(0, 2.03, -2.82);

// Frees the shadow bodies made for a pack (its owner calls this with the rest).
export function disposeRigPack(pack) {
  const set = proxyCache.get(pack);
  if (!set) return;
  for (const f of FRAMES) set[f].dispose();
  proxyCache.delete(pack);
}
