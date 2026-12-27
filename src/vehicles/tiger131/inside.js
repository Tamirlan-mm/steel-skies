// The compartment of the detailed Tiger, around the player's eye.
//
// The same layer as every other tank's (interior/layer.js: frames, squashed
// depth, smoke, sparks, events), with the measured inside hung into it. The pack
// brings it in sets: 'turin' (gun, turret fittings), 'liner' (the bare walls),
// 'front' (the two seats ahead), 'bay' (stowage, floor, firewall). They come one
// by one and any of them may be missing: a plain stand-in is drawn in its place
// until the set is on the card, then steps aside (_sync).
//
// Two ways of drawing:
//   closed seat   the layer's own depth in front of the world, the world seen
//                 through holes stamped over the glass of slits and visor
//   head out      `view.world`: the same meshes at their true depth, so the
//                 compartment lies under the open hatch of the outside model
//
// Meshes, materials and textures belong to the pack's owner (index.js): this
// layer hangs them up and takes them down, and frees only what it made itself.
import * as THREE from 'three';
import { InteriorLayer, breechPhase } from '../interior/layer.js';
import {
  GeoBuilder, layerMaterial, layerMesh, lin, ORDER_HOLE, ORDER_GLASS, ORDER_BODY,
} from '../interior/common.js';
import { Pane, WorldCopy, glassUniforms, measuring } from '../interior/blockGlass.js';
import { RIG_OFFSET, recoilTravel } from './rig.js';

const SETS = ['liner', 'turin', 'front', 'bay'];
// parts of the outside sets that the crew sees from behind (_hangInner)
const INNER_PARTS = new Set(['cupola_lid', 'loader_lid', 'escape_lid', 'lid_driver', 'lid_radio', 'visor', 'hull_mg']);
const LID_ROLE = { cupola_lid: 'commander', loader_lid: 'loader', lid_driver: 'driver', lid_radio: 'radio' };
const ROUNDS = { AP: 'round_ap', HE: 'round_he' };
const ROUND_LEN = { AP: 0.869, HE: 0.932 };
const EJECT_AT = 0.76;     // s after the shot: the breech is nearly home and open
const HOLD_FROM = 0.5;     // the empty case is seen in the chamber from here on
const ELEV_TURNS = 10;     // turns of the handwheel per radian
const TRAV_TURNS = 6;
const TAU = Math.PI * 2;
// the exposure this compartment is painted for (layer.js INTERIOR_EXPOSURE is
// the simplified one's)
const EXPOSURE = 0.97;
const LAMP_COL = [1, 0.93, 0.82]; // the roof lamps
// at the glass the eye is set for the bright world in it: the compartment falls
// back by this much
const GLASS_EXPO = 0.6;
const NEAR_GLASS = 4; // the light through the glass on the frame round it
// daylight out of the panes on the pack's surfaces (materials.js uSlitPos,
// uSlitNor, uSlitCol): so many of them, that strong 25 cm ahead by a bright day
const SLITS = 4;
const SLIT_LIGHT = 0.6;
const SLIT_AHEAD = 0.3; // m before his eyes: the panes nearest to there count
// head out, the eye is set for the daylight outside: a dim room below
const WORLD_EXPO = 0.8;
// how many times brighter than the lamps' white a noon sky is. The daylight
// layers are baked under a sky of 1; with the lids open it wins over the lamps.
const SKY_LIGHT = 6;
// the round in the loader's hands, base of the case, gun frame: up from the
// rack, past his chest, over the bag's back plate, into the chamber
const RACK_AT = [-0.82, -0.86, -1.75];
const CHEST_AT = [-0.42, -0.3, -1.85];

const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();
const _x = new THREE.Vector3(1, 0, 0);
const _e = new THREE.Euler(0, 0, 0, 'YXZ');

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (a, b, x) => {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};

// Turn by `ang` about an axis through a point that stays where it is.
function about(out, p, axis, ang) {
  _q.setFromAxisAngle(axis, ang);
  out.makeRotationFromQuaternion(_q);
  _v.copy(p).applyMatrix4(out);
  return out.setPosition(p.x - _v.x, p.y - _v.y, p.z - _v.z);
}

const NO_CREW = { update() {}, dispose() {} };
const measured = new WeakMap(); // geometry -> window -> what measuring() found
const MEASURE_MS = 0.8;         // of a frame that looking for the panes may take

export class Tiger131Inside extends InteriorLayer {
  // `tank.detail` is the rig: its pack, its materials and its recoil clock.
  // (build() runs inside super(): nothing of this class may be a field.)
  constructor(scene, tank, def) {
    super(scene, tank, def);
    try {
      this._sync();
    } catch (e) {
      this.dispose();
      throw e;
    }
  }

  get detailed() {
    return true;
  }

  // ------------------------------------------------------------------ build
  build() {
    this.rig = this.tank.detail || null;
    // (there before the first _share(): that hands this block to the materials)
    const four = () => ({ value: Array.from({ length: SLITS }, () => new THREE.Vector3()) });
    this.u.uSlitPos = four();
    this.u.uSlitNor = four();
    this.u.uSlitCol = four();
    const C = this.def.colors;
    this.col = {};
    for (const k of Object.keys(C)) this.col[k] = lin(C[k]);
    this.frames.hull = this._group('ivHull');
    this.frames.turret = this._group('ivTurret');
    this.frames.gun = this._group('ivGun');

    this.up = new Set();      // sets of the pack that are hung up
    this.hung = [];           // their meshes
    this.wheels = {};         // handwheels, steering wheel, levers
    this.rounds = {};         // 'AP' | 'HE' -> mesh in the loader's hands
    this.standIn = { liner: [], turin: [], front: [], bay: [] };
    this.turned = { elev: 0, trav: 0, steer: 0, pitch: null, yaw: null };
    this.shotAge = Infinity;
    this.armed = false;       // a case is in the chamber
    this.held = null;
    this.caseGeo = null;
    this.world = false;
    this.squash = { k: this.u.uK.value, a: this.u.uIA.value, b: this.u.uIB.value };

    // what hangs on the pack's coordinates, and what is seen from a closed seat
    // only (windows, lids from below, the dark behind everything)
    this.hang = {};
    this.only = {};
    for (const f of ['hull', 'turret', 'gun']) {
      const n = new THREE.Group();
      n.position.fromArray(RIG_OFFSET[f]);
      this.frames[f].add(n);
      this.hang[f] = n;
      const o = new THREE.Group();
      this.frames[f].add(o);
      this.only[f] = o;
    }

    super._buildBreech();
    this.frames.gun.traverse((o) => { if (o.isMesh) this.standIn[this._isRound(o) ? 'bay' : 'turin'].push(o); });
    for (const [k, node] of [['recoil', this.breech.ringG], ['wedge', this.breech.blockG]]) {
      const n = new THREE.Group();
      n.position.fromArray(RIG_OFFSET.recoil);
      node.add(n);
      this.hang[k] = n;
    }

    // the stand-ins wait: only those of the sets that are not there are needed
    this.toStand = {
      turin: this._buildTurretFittings, liner: this._buildLiner, front: this._buildFront, bay: this._buildBay,
    };
    this._buildDrum();
    this._buildWindows();
    this._buildLids();
    // the dark beyond everything, seen in gaps only
    const back = new GeoBuilder();
    back.box(0, 1.6, 1.0, 5.2, 4.6, 7.6, lin(0x0b0b0a), { inside: true, shade: false });
    this.only.hull.add(layerMesh(back.build(), this.mats.lit));

    this._buildCases();
    this._buildSparks();
    this.crew = NO_CREW;
    // the light of the three baked layers: lamps, daylight with the lids shut,
    // daylight through an open hatch (linear, 1 = as baked)
    this.light = { lamp: new THREE.Vector3(1, 1, 1), day: new THREE.Vector3(), open: new THREE.Vector3(), hatch: 0 };
  }

  _isRound(o) {
    let p = o;
    while (p && p !== this.frames.gun) {
      if (p.name === 'ivRound') return true;
      p = p.parent;
    }
    return false;
  }

  // a stand-in mesh of one set
  _stand(set, frame, builder, mat = this.mats.lit) {
    const m = this._add(this.frames[frame], builder, mat);
    if (m) this.standIn[set].push(m);
    return m;
  }

  // The stand-ins of what has not arrived: all of them, or one (a frame).
  _fill(one = false) {
    for (const name of Object.keys(this.toStand)) {
      const make = this.toStand[name];
      delete this.toStand[name];
      if (this.up.has(name)) continue;
      make.call(this);
      if (one) return;
    }
  }

  // The drum of the cupola behind the glass of its slits. It stays when the set
  // is up: a model without the wall between two blocks would show the dark
  // beyond it there.
  _buildDrum() {
    const { wall } = this.col;
    const [x, , z] = this.def.stations.commander.eye;
    const b = new GeoBuilder();
    b.cyl(x, 0.95, z, 0.352, 0.27, [wall[0] * 0.86, wall[1] * 0.96, wall[2] * 0.8], { seg: 48, caps: false, inside: true });
    this.only.turret.add(layerMesh(b.build(), this.mats.lit));
  }

  // the bare armour from inside
  _buildLiner() {
    const { wall } = this.col;
    const D = this.def;
    const H = D.layout.hull;
    const T = D.layout.turret;
    const b = new GeoBuilder();
    const w = H.halfWidth;
    const l = H.lowerHalfWidth;
    const s = H.sponsonY;
    const plate = (x, a, c, k = 0.9) => b.quad([-x, a[0], a[1]], [x, a[0], a[1]], [x, c[0], c[1]], [-x, c[0], c[1]], wall.map((v) => v * k));
    // roof round the turret ring and the two hatches, driver's plate, the shelf
    // ahead of it, nose, firewall
    const y = H.roofY;
    const roof = (x0, x1, z0, z1) => b.quad([x0, y, z1], [x0, y, z0], [x1, y, z0], [x1, y, z1], wall);
    const ring = 0.95;
    const z0 = 0.2 - ring;
    const z1 = 0.2 + ring;
    roof(-w, w, H.rearZ, z0);
    roof(-w, -ring, z0, z1);
    roof(ring, w, z0, z1);
    roof(-0.65, 0.65, z1, H.glacisTopZ);
    for (const h of D.lids) {
      if (h.frame !== 'hull') continue;
      const [x, , z] = h.pos;
      const g = Math.sign(x);
      const near = x - g * h.r;
      const far = x + g * h.r;
      const at = (a, c, d, e) => roof(Math.min(a, c), Math.max(a, c), d, e);
      at(g * 0.65, near, z1, H.glacisTopZ);
      at(far, g * w, z1, H.glacisTopZ);
      at(near, far, z1, z - h.r);
      at(near, far, z + h.r, H.glacisTopZ);
    }
    plate(w, [y, H.glacisTopZ], [H.lowFrontY, H.frontZ]);
    plate(l, [H.lowFrontY, H.frontZ], [H.lowFrontY - 0.01, 3.167], 0.8);
    plate(l, [H.lowFrontY - 0.01, 3.167], [0.69, 2.902], 0.8);
    plate(l, [0.69, 2.902], [H.floorY, 2.544], 0.7);
    plate(l, [H.floorY, 2.544], [H.floorY, H.rearZ], 0.5);
    plate(w, [H.floorY, H.rearZ], [y, H.rearZ], 0.8);
    for (const g of [-1, 1]) {
      const side = (x, y0, y1, za, zb, k) => {
        const q = [[x, y0, za], [x, y0, zb], [x, y1, zb], [x, y1, za]];
        if (g < 0) q.reverse();
        b.quad(...q, wall.map((v) => v * k));
      };
      side(g * w, s, y, H.rearZ, H.frontZ, 0.95);
      side(g * l, H.floorY, s, H.rearZ, 3.12, 0.75);
      const a = [g * l, s, H.rearZ];
      const c = [g * w, s, H.rearZ];
      const d = [g * w, s, H.frontZ];
      const e = [g * l, s, H.frontZ];
      if (g > 0) b.quad(c, a, e, d, wall);
      else b.quad(a, c, d, e, wall);
    }
    this._stand('liner', 'hull', b);

    const t = new GeoBuilder();
    const cu = D.stations.commander.eye;
    t.insideTurret(0, T.cz, T.rx, T.rz, T.y0, T.y1, wall, wall, 36, { x: cu[0], z: cu[2], r: 0.31 });
    const lid = D.lids.find((l) => l.role === 'commander');
    const at = (i, r) => [cu[0] + Math.sin((i / 36) * TAU) * r, 1.078, cu[2] + Math.cos((i / 36) * TAU) * r];
    for (let i = 0; i < 36; i++) t.quad(at(i, lid.r), at(i, 0.345), at(i + 1, 0.345), at(i + 1, lid.r), wall);
    const m = this._stand('liner', 'turret', t);
    // the roof falls away ahead of the ring: a flat one would come out through
    // the plate above it, and is seen there from an open hatch
    const at3 = m.geometry.attributes.position;
    for (let i = 0; i < at3.count; i++) {
      const top = T.y1 - 0.01 - Math.max(0, at3.getZ(i) - 0.28) * 0.158;
      if (at3.getY(i) <= T.y1 + 0.001 && at3.getY(i) > top) at3.setY(i, top);
    }
  }

  _buildTurretFittings() {
    const { metal, dark, seat, floor } = this.col;
    const D = this.def;
    const T = D.layout.turret;
    const b = new GeoBuilder();
    b.cyl(0, T.basketY - 0.015, 0, 0.73, 0.03, floor, { seg: 28 });
    b.cyl(0, 0.0, 0, 0.94, 0.08, metal, { seg: 36, caps: false, inside: true });
    for (const k of ['commander', 'gunner', 'loader']) {
      const [x, y, z] = D.stations[k].seat;
      b.box(x, y - 0.03, z, 0.34, 0.06, 0.32, seat);
      b.box(x, (y + T.basketY) / 2, z, 0.05, y - T.basketY, 0.05, metal);
    }
    for (const e of D.layout.extras) {
      if (e.frame !== 'turret') continue;
      if (e.cyl) b.cyl(e.pos[0], e.pos[1], e.pos[2], e.r, e.len, dark, { axis: e.axis, seg: 18 });
      else b.box(...e.pos, ...e.size, dark);
    }
    this._stand('turin', 'turret', b);
  }

  _buildFront() {
    const { metal, seat } = this.col;
    const dark = metal.map((v) => v * 0.45);
    const D = this.def;
    const L = D.layout;
    const b = new GeoBuilder();
    for (const k of ['driver', 'radio']) {
      const [x, y, z] = D.stations[k].seat;
      b.box(x, y - 0.03, z, 0.4, 0.07, 0.38, seat);
      b.box(x, y + 0.27, z - 0.22, 0.38, 0.48, 0.05, seat);
    }
    const g = L.transmission;
    b.box(...g.pos, ...g.size, metal);
    b.box(...L.radio.pos, ...L.radio.size, this.col.radio);
    for (const e of L.extras) {
      if (e.frame !== 'hull' || e.r === L.driverWheel.r) continue;
      if (e.cyl) b.cyl(e.pos[0], e.pos[1], e.pos[2], e.r, e.len, e.r < 0.05 ? dark : metal, { axis: e.axis, seg: 56 });
      else b.box(...e.pos, ...e.size, metal);
    }
    // the steering wheel: a rim and two spokes
    const wh = L.driverWheel;
    const n = 28;
    const at = (i) => [wh.pos[0] + Math.cos((i / n) * TAU) * wh.r, wh.pos[1] + Math.sin((i / n) * TAU) * wh.r, wh.pos[2]];
    for (let i = 0; i < n; i++) b.bar(at(i), at(i + 1), 0.024, dark);
    b.bar(at(0), at(n / 2), 0.02, dark);
    b.bar(at(n / 4), at((n * 3) / 4), 0.02, dark);
    // the frame of the visor's glass: a steel surround on four bolts, the glass
    // in its rubber, the pad for the driver's forehead above
    const v = D.windows.find((x) => x.set === 'front');
    const rubber = this.col.dark.map((c) => c * 3.2);
    const steel = this.col.wall.map((c) => c * 0.62);
    b.pushTR(v.pos, [-v.pitch, v.yaw, 0]);
    b.frame(v.w + 0.024, v.h + 0.024, 0.036, 0.022, steel, 0.012);
    b.frame(v.w, v.h, 0.012, 0.03, rubber, 0.012);
    for (const sx of [-1, 1]) {
      for (const sy of [-1, 1]) b.cyl(sx * (v.w / 2 + 0.031), sy * (v.h / 2 + 0.031), -0.013, 0.008, 0.012, metal, { axis: 'z', seg: 12 });
    }
    b.box(0, v.h / 2 + 0.078, -0.012, v.w + 0.05, 0.052, 0.034, rubber);
    b.box(0, v.h / 2 + 0.078, -0.034, v.w + 0.034, 0.038, 0.012, rubber);
    b.pop();
    this._stand('front', 'hull', b);
  }

  _buildBay() {
    const { metal, floor } = this.col;
    const L = this.def.layout;
    const H = L.hull;
    const b = new GeoBuilder();
    b.box(0, H.crewFloorY - 0.01, (H.rearZ + 1.1) / 2, H.lowerHalfWidth * 2, 0.02, 1.1 - H.rearZ, floor);
    for (const s of [-1, 1]) b.box(s * 0.62, 0.8, 1.75, 0.5, 0.02, 1.4, floor);
    this._stand('bay', 'hull', b);
    const r = new GeoBuilder();
    for (const k of L.racks) this._rack(r, k);
    const c = L.shaft;
    r.box(c.from[0], c.from[1], (c.from[2] + c.to[2]) / 2, c.size, c.size, c.to[2] - c.from[2], metal);
    this._stand('bay', 'hull', r);
  }

  // The thick glass of the slits and the visor (interior/blockGlass.js), at the
  // stated places until the set that brings the glass is up (_measure).
  _buildWindows() {
    this.glass = glassUniforms(this.u);
    this.copy = new WorldCopy();
    this.wantCopy = false;
    this.toMeasure = [];
    const hook = (pane) => (renderer, scene, camera) => {
      if (this.wantCopy) {
        this.wantCopy = false;
        this.copy.take(renderer);
        const t = this.copy.texture;
        this.glass.tWorld.value = t;
        this.glass.uHasWorld.value = t ? 1 : 0;
      }
      const rt = renderer.getRenderTarget();
      pane.look(camera, rt ? rt.height : renderer.domElement.height);
    };
    this.panes = this.def.windows.map((w, i) => {
      const pane = new Pane(w, this.glass, this.mats.hole, i);
      // (the hole is the first of the three to be drawn)
      pane.hole.onBeforeRender = hook(pane);
      this.only[w.frame].add(pane.group);
      return pane;
    });
    const at = (role) => this.panes.filter((p) => p.w.seat === role);
    this.seats = { commander: at('commander'), driver: at('driver') };
  }

  // the panes a crewman puts his eyes to, or null
  seatPanes(key) {
    const list = this.seats[key];
    return list && list.length ? list : null;
  }

  // Where the glass of a pane and the edge of its frame really are, a little of
  // it a frame; those of the seat he sits at first.
  _measure(seat = null) {
    if (!this.measuring) {
      let i = this.toMeasure.length - 1;
      if (seat) {
        const k = this.toMeasure.findIndex((p) => p.w.seat === seat);
        if (k >= 0) i = k;
      }
      const pane = this.toMeasure[i];
      if (!pane) return;
      const f = pane.w.frame;
      const parts = [];
      for (const m of this.hung) {
        if (m.isInstancedMesh || m.parent !== this.hang[f] || m.userData.set === 'bay' || !m.visible) continue;
        parts.push({ geometry: m.geometry, offset: RIG_OFFSET[f] });
      }
      // (the same model gives the same answer: the layer is built anew often enough)
      const key = parts.length ? parts[0].geometry : null;
      let known = key && measured.get(key);
      if (key && !known) measured.set(key, (known = new Map()));
      const had = known && known.get(pane.w);
      if (had && had.n === parts.length) {
        this.toMeasure.splice(i, 1);
        pane.place(had.m);
        return;
      }
      this.measuring = { pane, known, n: parts.length, run: measuring(parts, pane.w) };
    }
    const job = this.measuring;
    const end = performance.now() + MEASURE_MS;
    let r;
    do r = job.run.next(); while (!r.done && performance.now() < end);
    if (!r.done) return;
    this.measuring = null;
    const i = this.toMeasure.indexOf(job.pane);
    if (i < 0) return;
    this.toMeasure.splice(i, 1);
    if (job.known) job.known.set(job.pane.w, { n: job.n, m: r.value });
    job.pane.place(r.value);
  }

  // The lids from below. The outside model has the real ones, but it is not
  // drawn from a closed seat in the turret; `liner` may bring its own.
  _buildLids() {
    const { wall, metal, dark } = this.col;
    this.lidMeshes = [];
    this.inner = [];
    for (const l of this.def.lids) {
      const [x, y, z] = l.pos;
      const plate = (yy, h, c) => {
        const b = new GeoBuilder();
        if (l.r) b.cyl(x, yy, z, l.r, h, c, { seg: 32 });
        else b.box(x, yy, z, l.size[0], h, l.size[1], c);
        return b;
      };
      const b = plate(y, 0.02, wall.map((v) => v * 0.8));
      b.bar([x - 0.09, y - 0.022, z - 0.05], [x + 0.09, y - 0.022, z - 0.05], 0.016, metal);
      const m = layerMesh(b.build(), this.mats.lit);
      this.only[l.frame].add(m);
      m.userData.role = l.role;
      this.lidMeshes.push(m);
      if (l.role !== 'commander') continue;
      // the commander stands in his hatch: the sky (_cupolaHatch swaps them)
      this.cupolaLid = m;
      this.cupolaOpen = layerMesh(plate(y - 0.002, 0.002, dark).build(), this.mats.hole, ORDER_HOLE);
      this.cupolaOpen.visible = false;
      this.only[l.frame].add(this.cupolaOpen);
    }
  }

  // empty cases of the 8.8 cm: rim, body, shoulder, neck
  _buildCases() {
    const { brass } = this.col;
    const L = this.def.breech.caseLength;
    const g = new GeoBuilder();
    const ring = (r0, r1, a, c) => g.cyl(0, 0, (a + c) / 2 - L / 2, r0, c - a, brass, { axis: 'z', seg: 22, caps: false, r1 });
    ring(0.056, 0.056, 0, 0.007);
    ring(0.0515, 0.0475, 0.007, 0.462);
    ring(0.0475, 0.0455, 0.462, 0.492);
    ring(0.0455, 0.0455, 0.492, L);
    g.pushTR([0, 0, -L / 2]);
    for (let i = 0; i < 22; i++) {
      const p = (k, r) => [Math.cos((k / 22) * TAU) * r, Math.sin((k / 22) * TAU) * r, 0];
      g.tri([0, 0, 0], p(i + 1, 0.056), p(i, 0.056), brass.map((v) => v * 0.85));
    }
    g.pop();
    const plain = g.build();
    // open at the mouth: the soot inside, two thirds down
    const soot = this.col.dark.map((v) => v * 0.5);
    const t = new GeoBuilder();
    t.cyl(0, 0, L / 2 - 0.19, 0.0425, 0.38, soot, { axis: 'z', seg: 22, caps: false, inside: true });
    t.cyl(0, 0, L / 2 - 0.39, 0.0425, 0.02, soot, { axis: 'z', seg: 22 });
    const bore = t.build();
    for (let i = 0; i < 6; i++) {
      const mesh = new THREE.Group();
      mesh.visible = false;
      const m = layerMesh(plain, this.mats.lit);
      this.standIn.bay.push(m);
      mesh.add(m, layerMesh(bore, this.mats.lit));
      this.frames.gun.add(mesh);
      this.cases.push({ mesh, vel: new THREE.Vector3(), rest: true, age: 0, slot: 0, tilt: 0 });
    }
  }

  // The case cut from the pack's own round: everything behind the mouth.
  _caseOf(geometry) {
    const L = this.def.breech.caseLength;
    const src = geometry.attributes;
    const ix = geometry.index.array;
    const P = src.position.array;
    const to = new Map();
    const index = [];
    for (let i = 0; i < ix.length; i += 3) {
      if (P[ix[i] * 3 + 2] > L + 0.002 || P[ix[i + 1] * 3 + 2] > L + 0.002 || P[ix[i + 2] * 3 + 2] > L + 0.002) continue;
      for (let k = 0; k < 3; k++) {
        const v = ix[i + k];
        if (!to.has(v)) to.set(v, to.size);
        index.push(to.get(v));
      }
    }
    if (!index.length) return null;
    const g = new THREE.BufferGeometry();
    for (const k of Object.keys(src)) {
      const a = src[k];
      const n = a.itemSize;
      const arr = new a.array.constructor(to.size * n);
      for (const [v, w] of to) for (let c = 0; c < n; c++) arr[w * n + c] = a.array[v * n + c];
      g.setAttribute(k, new THREE.BufferAttribute(arr, n, a.normalized));
    }
    g.setIndex(index);
    return g.translate(0, 0, -L / 2);
  }

  // ----------------------------------------------------------- the pack's sets
  // is it on this card (index.js keeps the list)
  _isUp(name) {
    const v = this.rig.view;
    return !v || !v.insideUp || v.insideUp.has(name);
  }

  // Hang up what has arrived since the last frame.
  _sync() {
    const r = this.rig;
    if (!r || this.up.size === SETS.length || !r.pack || !r.mats || !r.mats.inside) return;
    for (const name of SETS) {
      if (this.up.has(name)) continue;
      const set = r.pack.sets.get(name);
      const mat = r.mats.inside.get(name);
      if (!set || !mat || !set.groups.length || !this._isUp(name)) continue;
      this._hangSet(name, set, mat);
    }
  }

  _hangSet(name, set, mat) {
    let lids = false;
    for (const g of set.groups) {
      const n = g.layout ? g.layout.length / 16 : 0;
      const mesh = n ? new THREE.InstancedMesh(g.geometry, mat, n) : new THREE.Mesh(g.geometry, mat);
      if (n) mesh.instanceMatrix.array.set(g.layout);
      this._dress(mesh, g.name, name);
      const at = g.frame !== 'recoil' ? this.hang[g.frame] : /wedge/.test(g.name) ? this.hang.wedge : this.hang.recoil;
      at.add(mesh);
      if (g.pivot && !n) this.wheels[g.name] = { mesh, p: g.pivot.p, a: g.pivot.a.clone().normalize() };
      if (/lid/.test(g.name)) lids = true;
      this.stats.tris += ((g.geometry.index ? g.geometry.index.count : 0) / 3) * (n || 1);
      for (const k of Object.keys(ROUNDS)) {
        if (g.name !== ROUNDS[k]) continue;
        // one more of these, for the loader's hands
        const one = this._dress(new THREE.Mesh(g.geometry, mat), g.name, name);
        one.visible = false;
        this.breech.roundG.add(one);
        this.rounds[k] = one;
        // and its case for the empty ones
        if (k !== 'AP') continue;
        this.caseGeo = this._caseOf(g.geometry);
        if (!this.caseGeo) continue;
        for (const c of this.cases) c.mesh.add(this._dress(new THREE.Mesh(this.caseGeo, mat), 'case', name));
      }
    }
    for (const m of this.standIn[name]) m.visible = false;
    // (a round without a case of its own keeps the plain one)
    if (name === 'bay' && !this.caseGeo) for (const c of this.cases) c.mesh.children[0].visible = true;
    const glassOf = { turin: 'turret', front: 'hull' }[name];
    if (glassOf) {
      // (what was being looked for among fewer parts is looked for again)
      this.measuring = null;
      for (const p of this.panes) if (p.w.frame === glassOf && !this.toMeasure.includes(p)) this.toMeasure.push(p);
    }
    if (lids) for (const m of this.lidMeshes) if (m !== this.cupolaLid) m.visible = false;
    this.up.add(name);
    if (name === 'turin') this._hangInner('turret');
    if (name === 'front') this._hangInner('fit');
  }

  // The real lids and the ball of the bow MG belong to the outside sets, which
  // are not drawn from a closed seat. Here they hang once more, for the crew's
  // side of them, in the pose the outside has.
  _hangInner(name) {
    const r = this.rig;
    const mat = r.mats.inner && r.mats.inner.get(name);
    const set = r.pack.sets.get(name);
    if (!mat || !set) return;
    for (const g of set.groups) {
      if (!INNER_PARTS.has(g.name) || g.layout) continue;
      const mesh = this._dress(new THREE.Mesh(g.geometry, mat), g.name, name);
      this.hang[g.frame].add(mesh);
      this.inner.push({ mesh, lid: r.lids[g.name], p: g.pivot && g.pivot.p, a: g.pivot && g.pivot.a.clone().normalize(), at: null });
      this.stats.tris += (g.geometry.index ? g.geometry.index.count : 0) / 3;
      const role = LID_ROLE[g.name];
      for (const m of this.lidMeshes) if (role && m.userData.role === role) m.visible = false;
      if (role === 'commander') this.cupolaLid = mesh; // _cupolaHatch() swaps this one now
    }
  }

  _poseInner() {
    for (const n of this.inner) {
      n.mesh.visible = !this.world && !(n.mesh === this.cupolaLid && this.cupolaOpen.visible);
      if (!n.lid || n.at === n.lid.k) continue;
      n.at = n.lid.k;
      about(n.mesh.matrix, n.p, n.a, ((n.lid.shut + (n.lid.open - n.lid.shut) * smooth(0, 1, n.lid.k)) * Math.PI) / 180);
      n.mesh.matrixWorldNeedsUpdate = true;
    }
  }

  _dress(mesh, name, set) {
    mesh.name = name;
    mesh.renderOrder = ORDER_BODY;
    mesh.castShadow = mesh.receiveShadow = false;
    mesh.matrixAutoUpdate = false;
    mesh.userData.rig = this.rig;
    mesh.userData.set = set;
    this.hung.push(mesh);
    return mesh;
  }

  // ----------------------------------------------------------------- frame
  // Only the bow gunner's telescope rides the look; everybody else looks through
  // the glass that is there.
  device(key, st) {
    if (this.world) return this._none || (this._none = { group: null, type: 'none', view: false, d: {} });
    const had = this.devices.get(key);
    if (had) return had;
    const dv = st.device || {};
    let entry = { group: null, type: dv.type || 'none', view: false, d: dv };
    if (dv.type === 'periscope') {
      // just beyond the near plane, so the modelled eyepiece and its pad, which
      // do not turn with the look, never cut into the picture. Its field is the
      // telescope's own 18 degrees.
      const dist = 0.036;
      const r = dist * Math.tan((9 * Math.PI) / 180);
      const seg = 48;
      const p = (i, rr, z) => [Math.cos((i / seg) * TAU) * rr, Math.sin((i / seg) * TAU) * rr, z];
      const hole = new GeoBuilder();
      const glass = new GeoBuilder();
      const rim = new GeoBuilder();
      const rubber = lin(0x141311);
      for (let i = 0; i < seg; i++) {
        hole.tri([0, 0, dist], p(i, r, dist), p(i + 1, r, dist), rubber);
        glass.tri([0, 0, dist - 0.0002], p(i, r, dist - 0.0002), p(i + 1, r, dist - 0.0002), lin(0x7d9590));
        rim.quad(p(i, r * 1.16, dist), p(i + 1, r * 1.16, dist), p(i + 1, r, dist), p(i, r, dist), rubber);
        rim.quad(p(i, r * 1.22, dist + 0.0004), p(i + 1, r * 1.22, dist + 0.0004), p(i + 1, r * 1.16, dist + 0.0004), p(i, r * 1.16, dist + 0.0004), rubber.map((v) => v * 3));
      }
      const group = this._group(`ivView_${key}`);
      group.add(layerMesh(hole.build(), this.mats.scope || (this.mats.scope = layerMaterial(this.u, 'hole', { side: THREE.DoubleSide })), ORDER_HOLE));
      group.add(layerMesh(glass.build(), this.mats.glass, ORDER_GLASS));
      group.add(layerMesh(rim.build(), this.mats.rim || (this.mats.rim = layerMaterial(this.u, 'lit', { side: THREE.DoubleSide })), ORDER_BODY));
      group.visible = false;
      entry = { group, type: 'periscope', view: true, d: { ...dv, dist, w: r * 2, h: r * 2 } };
    }
    this.devices.set(key, entry);
    return entry;
  }

  // real glass keeps its size
  _fit() {
    return null;
  }

  update(dt, view) {
    this._sync();
    this._fill();
    const cam = view.world || null;
    if (!!cam !== this.world) {
      this.world = !!cam;
      if (this.activeDevice && this.activeDevice.group) this.activeDevice.group.visible = false;
      this.activeDevice = null;
      for (const f of Object.keys(this.only)) this.only[f].visible = !cam;
    }
    const u = this.u;
    if (cam) {
      // the camera's own depth
      const e = cam.projectionMatrix.elements;
      u.uK.value = 1;
      u.uIA.value = e[10];
      u.uIB.value = e[14];
    } else {
      u.uK.value = this.squash.k;
      u.uIA.value = this.squash.a;
      u.uIB.value = this.squash.b;
    }
    if (this.toMeasure.length) this._measure(view.key);
    this._turnWheels(dt);
    this._poseInner();
    super.update(dt, view);
    if (!cam) this._panes(view);
  }

  // Which panes are before the eyes, and what lights them where there is no copy
  // of the world to read.
  _panes(view) {
    const e = view.viewMatrix.elements;
    let any = false;
    for (const p of this.panes) {
      const m = p.group.matrixWorld.elements;
      const x = m[12] - this.offset.x - e[12];
      const y = m[13] - this.offset.y - e[13];
      const z = m[14] - this.offset.z - e[14];
      const d = Math.hypot(x, y, z);
      // behind him, or its back turned to him
      const on = d < 0.25 || ((x * e[8] + y * e[9] + z * e[10]) / d > 0.1 && x * m[8] + y * m[9] + z * m[10] > 0.01);
      p.group.visible = on;
      any = any || on;
    }
    this.wantCopy = any;
    const g = this.glass;
    const k = Math.min(1.2, this.day.sky * 0.5 + this.day.sun * 0.12);
    const sky = this.day.skyCol;
    g.uSkyCol.value.set(sky[0], sky[1], sky[2]).multiplyScalar(k);
    g.uGroundCol.value.set(sky[0] * 0.3 + 0.05, sky[1] * 0.3 + 0.05, sky[2] * 0.2 + 0.02).multiplyScalar(k);
    const ex = (this.block ? this.block.uExpo.value : 1);
    const c = this.light.lamp;
    g.uCabin.value.set(c.x * 0.75 * ex, c.y * 0.7 * ex, c.z * 0.55 * ex, 1);
  }

  // The handwheels follow the gun and the turret, the driver's the steering.
  _turnWheels(dt) {
    const t = this.tank;
    const w = this.turned;
    const pitch = t.gunPitch || 0;
    const yaw = t.turretYaw || 0;
    if (w.pitch !== null) {
      w.elev += (pitch - w.pitch) * ELEV_TURNS * TAU;
      let d = yaw - w.yaw;
      if (d > Math.PI) d -= TAU;
      else if (d < -Math.PI) d += TAU;
      w.trav += d * TRAV_TURNS * TAU;
    }
    w.pitch = pitch;
    w.yaw = yaw;
    const steer = Math.max(-1, Math.min(1, t.steerInput || 0));
    w.steer += (steer - w.steer) * Math.min(1, dt * 7);
    this._turn('elev_wheel', w.elev % TAU);
    this._turn('traverse_wheel', w.trav % TAU);
    // the axis points back at the driver: left is anticlockwise to him
    this._turn('steering_wheel', w.steer * 0.7);
    this._turn('lever_l', -0.3 * smooth(0.55, 1, w.steer));
    this._turn('lever_r', -0.3 * smooth(0.55, 1, -w.steer));
  }

  _turn(name, ang) {
    const w = this.wheels[name];
    if (!w || w.ang === ang) return;
    w.ang = ang;
    about(w.mesh.matrix, w.p, w.a, ang);
    w.mesh.matrixWorldNeedsUpdate = true;
  }

  // ---- the gun: everything runs on the rig's clock of the shot, so the breech
  // here and the barrel outside are one part
  _clock(dt) {
    const b = this.rig && this.rig.breech;
    if (b && b.age !== undefined) return b;
    // no rig: the same curve, started by the tank's own kick
    const z = this.tank.recoilZ || 0;
    if (z < -0.05 && z < (this._z || 0) - 0.04) this._own = 0;
    else this._own = (this._own ?? Infinity) + dt;
    this._z = z;
    const u = this._loaded();
    const opens = this._own < 60 ? smooth(0.55, 0.78, this._own) : smooth(0.02, 0.05, u);
    return { age: this._own, travel: recoilTravel(this._own), open: u < 1 ? opens * (1 - smooth(0.8, 0.87, u)) : 0 };
  }

  // reload progress, 1 = ready
  _loaded() {
    const t = this.tank;
    if (!(t.reload > 0)) return 1;
    if (Number.isFinite(t.reloadFrac)) return clamp01(t.reloadFrac);
    const total = t.reloadTotal > 0 ? t.reloadTotal : t.spec.reload || 1;
    return clamp01(1 - t.reload / total);
  }

  _animateBreech(dt) {
    const fx = this.fx;
    const b = this.breech;
    const D = this.def.breech;
    const c = this._clock(dt);
    const was = this.shotAge;
    this.shotAge = c.age;
    if (c.age < was && c.age < 0.5) {
      fx.gunFlash = 1;
      this.armed = true;
      if (this.held) this.held = null;
    }
    b.ringG.position.z = -c.travel;
    b.blockG.position.y = -D.openTravel * c.open;

    // the empty case: in the chamber while the wedge drops, then out
    if (this.armed && c.age >= HOLD_FROM && c.age < 20) {
      if (!this.held) {
        this.held = this.cases[this.caseNext];
        this.caseNext = (this.caseNext + 1) % this.cases.length;
        this.held.rest = true;
        this.held.mesh.visible = true;
        this.held.mesh.rotation.set(0, 0, 0);
      }
      const k = this.held;
      k.mesh.position.set(D.pos[0], D.pos[1], D.seatZ + D.caseLength / 2 - c.travel);
      if (c.age >= EJECT_AT) {
        this.held = null;
        this.armed = false;
        k.rest = false;
        k.age = 0;
        k.slot = (this.slot = ((this.slot ?? -1) + 1) % 6);
        k.vel.set((Math.random() - 0.5) * 0.1, 0.12, -3.4 - Math.random() * 0.5);
        k.tilt = (Math.random() - 0.5) * 0.12;
        // fumes come out after it
        fx.smoke = Math.min(0.7, fx.smoke + 0.09);
      }
    }

    // the next round: up from the rack, over the bag, home; it stays in the
    // chamber until the wedge has closed behind it
    const u = this._loaded();
    const ph = breechPhase(u);
    this.breechNow = ph;
    const g = b.roundG;
    const inChamber = ph.phase === 'close' && c.open > 0.02;
    if (!ph.round && !inChamber) {
      g.visible = false;
      return;
    }
    const kind = this.tank.shellType === 'HE' ? 'HE' : 'AP';
    for (const k of Object.keys(this.rounds)) this.rounds[k].visible = k === kind;
    this._poseRound(g, ph.round ? ph.round.t : 1, ph.round ? ph.round.ram : 1, ROUND_LEN[kind], D);
    g.position.z -= c.travel;
    g.visible = true;
  }

  _poseRound(g, t, ram, len, D) {
    const mouth = D.pos[2] - D.size[2] / 2;
    // over the back plate of the bag, nose down into the breech; level once the
    // rim is past the plate
    const z0 = mouth - len + 0.02;
    const place = (z, out) => {
      const y = 0.16 * (1 - smooth(D.bag.rear + 0.03, D.bag.rear + 0.32, z));
      out.set(-0.05 * (1 - smooth(z0, D.bag.rear + 0.3, z)), y, z);
      return z < mouth ? Math.atan2(y, mouth - z) : 0;
    };
    if (ram > 0) {
      const a = place(z0 + (D.seatZ - z0) * ram, g.position);
      g.quaternion.setFromAxisAngle(_x, a);
      return;
    }
    const a = place(z0, _v);
    _q.setFromAxisAngle(_x, a);
    // a bow through the loader's hands
    _v2.fromArray(CHEST_AT);
    const p = g.position.fromArray(RACK_AT);
    const s = 1 - t;
    p.multiplyScalar(s * s).addScaledVector(_v2, 2 * s * t).addScaledVector(_v, t * t);
    _q2.setFromEuler(_e.set(-0.35, 0.25, 0));
    g.quaternion.copy(_q2).slerp(_q, smooth(0.15, 0.95, t));
  }

  // Cases fly back onto the bag's plate and drop into it (gun frame: the bag
  // hangs on the rails of the cradle).
  _animateCases(dt) {
    const B = this.def.breech.bag;
    const half = this.def.breech.caseLength / 2;
    for (const c of this.cases) {
      if (c.rest || !c.mesh.visible) continue;
      c.age += dt;
      const p = c.mesh.position;
      const r = c.mesh.rotation;
      const zRear = B.rear + half + 0.006;
      // it leaves the breech in a straight line, the guide carries it
      if (p.z < this.def.breech.pos[2] - 0.15) c.vel.y -= 9.8 * dt;
      p.addScaledVector(c.vel, dt);
      if (p.z < zRear) {
        p.z = zRear;
        c.vel.z = Math.abs(c.vel.z) * 0.12;
      }
      const zFront = B.front - half;
      if (c.vel.z > 0 && p.z > zFront) {
        p.z = Math.max(zRear, zFront);
        c.vel.z *= -0.2;
      }
      const col = c.slot % 3;
      const x = [-0.115, 0.115, 0][col];
      const floor = B.floor + 0.056 + (c.slot > 2 ? 0.1 : 0) + (col === 2 ? 0.03 : 0);
      const down = clamp01((0 - p.y) / 0.5);
      p.x += (x - p.x) * Math.min(1, dt * 9 * down);
      // the rim goes first
      r.x += (-0.35 * down * (1 - down) * 4 + c.tilt * down * 0.5 - r.x) * Math.min(1, dt * 14);
      r.y += (c.tilt * down - r.y) * Math.min(1, dt * 10);
      r.z += c.vel.x * dt * 6;
      if (p.y < floor) {
        p.y = floor;
        if (Math.abs(c.vel.y) < 0.5 || c.age > 3) {
          c.rest = true;
          r.x = c.tilt * 0.15;
        } else {
          c.vel.y *= -0.22;
          c.vel.x = 0;
        }
      }
    }
  }

  // ---- light. The simplified parts take the layer's lamps. The pack's meshes
  // carry theirs baked in three grey layers, each with a colour of its own
  // (materials.js uCabin, uDay, uHatch), and take from the lamps what is not in
  // there: the window at hand, the flash of the gun, fire, spall.
  _light(dt, view) {
    super._light(dt, view);
    const u = this.u;
    const L = this.light;
    const day = clamp01((this.day.sun * 0.25 + this.day.sky * 0.6) / 1.6);
    // (the dome light of the layer with its flicker, 0.9 when it burns)
    const lamp = this.fx.domeOut ? 0 : u.uLampCol.value[0].x / 0.9;
    L.lamp.fromArray(LAMP_COL).multiplyScalar(lamp);
    const sky = this.day.skyCol;
    const top = Math.max(sky[0], sky[1], sky[2], 1e-3);
    L.day.set(sky[0] / top, sky[1] / top, sky[2] / top).multiplyScalar(day * SKY_LIGHT);
    // a lid takes its time to swing, and the light comes with it
    const want = view.world || this.commanderOut ? 1 : 0;
    L.hatch += (want - L.hatch) * Math.min(1, dt * 4);
    L.open.copy(L.day).multiplyScalar(L.hatch);
    if (view.world) {
      u.uExpo.value = WORLD_EXPO;
    } else if (this.activeDevice && this.activeDevice.type === 'none') {
      // no glass before the eyes: the slit in the wall beside him
      const w = this._nearWindow(view.station);
      if (w) {
        u.uLampPos.value[1].set(w.pos[0] - Math.sin(w.yaw) * 0.05, w.pos[1], w.pos[2] - Math.cos(w.yaw) * 0.05).applyMatrix4(this.frames[w.frame].matrix);
        u.uLampR.value[1] = 0.3;
      }
    }
    if (view.pane) {
      // the light that comes in through the glass before him: from the slit onto
      // the steel round it, gone a hand's breadth away
      const p = view.pane;
      u.uLampPos.value[1].set(0, 0.004, -0.045).applyMatrix4(p.group.matrix).applyMatrix4(this.frames[p.w.frame].matrix);
      // (at dusk the eye opens up)
      const k = NEAR_GLASS * Math.sqrt(day);
      u.uLampCol.value[1].set((sky[0] * 0.2 + 0.62) * k, (sky[1] * 0.2 + 0.6) * k, (sky[2] * 0.2 + 0.54) * k);
      u.uLampR.value[1] = 0.1;
      u.uExpo.value *= GLASS_EXPO;
    }
    this._slits(view);
    this._share(view);
  }

  // The panes that shine on what is before him: the nearest ones. The set of them
  // changes behind his back only, so no light is seen to jump.
  _slits(view) {
    const u = this.u;
    const e = view.viewMatrix.elements;
    const list = this.near || (this.near = this.panes.map((pane) => ({ pane, m: new THREE.Matrix4(), d: 0 })));
    for (const n of list) {
      const g = n.pane.group;
      n.m.compose(g.position, g.quaternion, g.scale).premultiply(this.frames[n.pane.w.frame].matrix);
      const m = n.m.elements;
      // (view matrix: the eye without the layer's offset, his look along its z)
      n.d = Math.hypot(
        m[12] - this.offset.x - e[12] - e[8] * SLIT_AHEAD,
        m[13] - this.offset.y - e[13] - e[9] * SLIT_AHEAD,
        m[14] - this.offset.z - e[14] - e[10] * SLIT_AHEAD,
      );
    }
    list.sort((a, b) => a.d - b.d);
    for (let i = 0; i < SLITS; i++) {
      const n = list[i];
      const col = u.uSlitCol.value[i];
      if (!n) {
        col.setScalar(0);
        continue;
      }
      const m = n.m.elements;
      u.uSlitPos.value[i].set(m[12], m[13], m[14]);
      u.uSlitNor.value[i].set(-m[8], -m[9], -m[10]).normalize();
      // (the eye takes the light of the day for white, as on the walls of the slit)
      const d = this.light.day;
      const g = (d.x * 0.3 + d.y * 0.5 + d.z * 0.2) * 0.65;
      col.set(d.x * 0.35 + g * 1.04, d.y * 0.35 + g, d.z * 0.35 + g * 0.94).multiplyScalar(SLIT_LIGHT / SKY_LIGHT);
    }
  }

  _nearWindow(st) {
    if (this._nearFor === st) return this._near;
    this._nearFor = st;
    let best = Infinity;
    this._near = null;
    for (const w of this.def.windows) {
      if (w.frame !== st.frame) continue;
      const d = Math.hypot(w.pos[0] - st.eye[0], w.pos[1] - st.eye[1], w.pos[2] - st.eye[2]);
      if (d < best) {
        best = d;
        this._near = w;
      }
    }
    return this._near;
  }

  // The pack's materials read this layer's uniform block, except that they have
  // an exposure of their own.
  _share(view) {
    const m = this.rig && this.rig.mats;
    if (!m || !m.U || !m.bindLayer) return;
    if (!this.block) {
      this.block = { ...this.u, uExpo: { value: 1 } };
      m.bindLayer(this.block);
    }
    const ex = Number.isFinite(view.exposure) && view.exposure > 0 ? view.exposure : 1.1;
    this.block.uExpo.value = view.world ? WORLD_EXPO : Math.min(1.6, Math.max(0.35, (EXPOSURE / ex) ** 0.85)) * (view.pane ? GLASS_EXPO : 1);
    m.U.uCabin.value.copy(this.light.lamp);
    m.U.uDay.value.copy(this.light.day);
    m.U.uHatch.value.copy(this.light.open);
    if (m.touch) m.touch();
  }

  // ------------------------------------------------------------------- end
  dispose() {
    for (const m of this.hung) {
      m.removeFromParent();
      if (m.isInstancedMesh) m.dispose();
    }
    this.hung.length = 0;
    for (const p of this.panes || []) p.dispose();
    if (this.copy) this.copy.dispose();
    if (this.caseGeo) this.caseGeo.dispose();
    const m = this.block && this.rig.mats;
    if (m) {
      this.block = null;
      m.bindLayer(null);
      m.U.uCabin.value.fromArray(LAMP_COL);
      m.U.uDay.value.setScalar(0);
      m.U.uHatch.value.setScalar(0);
    }
    super.dispose();
  }
}

// what index.js puts on a rig: detail.createInside(scene, def)
export function insideOf(tank) {
  return (scene, def) => new Tiger131Inside(scene, tank, def);
}
