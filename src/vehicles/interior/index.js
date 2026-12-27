import * as THREE from 'three';
import { input } from '../../core/input.js';
import { TOUCH_BUTTONS } from '../../core/touch.js';
import { wrapAngle, clamp } from '../../core/utils.js';
import { getMaterialQuality } from '../../core/materials.js';
import { mergeDef, tankInteriorDefinition, defineTankInterior, definedTankInteriors } from './registry.js';
import {
  deriveTankInterior, STATION_ORDER, STATION_LABEL, DEVICE_LABEL, DEVICE_DEFAULTS, limitsFor,
} from './stations.js';
import { InteriorLayer, breechPhase } from './layer.js';
import { gunSightOrigin, sightHidesOwnTank, stationHidesOwnTurret, detailMeshes } from './sight.js';
import { guard, failTiger } from '../tiger131/gate.js';

export { defineTankInterior, definedTankInteriors, breechPhase, STATION_ORDER };

// ===========================================================================
// TANK CREW STATIONS (wave 6, interior framework)
// ===========================================================================
// Level A: the player can sit at a crew station — gunner (the existing H-02
// sniper optic), commander (cupola vision blocks or periscope, hatch open on
// the wheel), driver (periscope or slit; the tank still drives), loader (the
// interior and the breech), bow gunner — cycled with the "crew station" key
// (KeyC, rebindable) and left with the "third person" key (KeyX); on a
// touch screen the CREW button cycles and the cycle ends in third person.
// Level B (layer.js): while in a station other than the gunner's, the tank's
// own simplified interior is drawn around the eye.
//
// For the battles the whole contract is stationsFor(battle):
//   updatePlayerControls:  const sv = stationsFor(this); sv.input(dt);
//                          mouse -> camYaw/camPitch only if !sv.ownsMouse,
//                          wheel -> sniper / dolly only if !sv.ownsMouse,
//                          aim ray origin: sv.aimOrigin(p, v) while sv.ownsMouse
//   updateCamera (first):  const viewing = sv.beginFrame(alive tank | null);
//                          ... else if (viewing) targetFov = sv.placeCamera(camera, p, dt)
//   updateHUD:             crosshair hidden while sv.viewing
// The turret holds the world direction it was laid on while the player looks
// round from another seat; firing still works from every station. Simulator
// adds the commander's aiming command (TankStations._layCommand): after sv.input
//                          if sv.ownsMouse && sv.laying: camYaw/camPitch = sv.layYaw/layPitch
//
// Per-vehicle data: src/vehicles/interior/<specId>.js (registry.js has the
// file format); resolveTankInterior(spec) merges it over stations.js's
// derived defaults. A tank that wears a detailed model (tank.detail) has an
// interior of its own, defined as '<specId>@<variant>', for as long as that
// model is the one drawn: modelChanged().

// ---- per-vehicle files: every ./<specId>.js beside this one (Vite). In node
// import.meta.glob does not exist, the call throws and nothing is loaded:
// a headless test imports the vehicle file it wants itself.
try {
  // eslint-disable-next-line no-undef
  import.meta.glob(['./*.js', '!./index.js', '!./registry.js', '!./common.js', '!./stations.js', '!./layer.js'], { eager: true });
} catch (e) {
  /* node: no glob */
}

// ---- the touch button (core/touch.js builds its buttons from this table at
// touch.init(), which runs after every module has loaded)
try {
  if (Array.isArray(TOUCH_BUTTONS) && !TOUCH_BUTTONS.some((b) => b && b.id === 'crew')) {
    const i = TOUCH_BUTTONS.findIndex((b) => b && b.id === 'sight');
    TOUCH_BUTTONS.splice(i >= 0 ? i + 1 : TOUCH_BUTTONS.length, 0,
      { id: 'crew', label: 'CREW', modes: 'tank', code: 'KeyC' },
      // simulator: the commander's aiming command (TankStations._layCommand);
      // hidden everywhere else by _syncLayButton
      { id: 'lay', label: 'LAY', modes: 'tank', code: 'Mouse2', aim: true });
  }
} catch (e) {
  /* a touch table without the hook: the keyboard still works */
}

export const STATION_HELP = 'C — crew stations · E — gunner: sight / look around · X — third person';

// simulator lock (TankStations._lockSeat): the seat a player is put back in
const LOCK_ORDER = ['commander', 'driver', 'gunner', 'loader', 'radio'];
const finite3 = (a) => Array.isArray(a) && a.length === 3 && a.every((v) => Number.isFinite(v));

// Fill in every station's device and limits, and drop anything malformed
// (a broken per-vehicle file must never take a battle down).
function normStation(key, st, b) {
  if (!st || typeof st !== 'object') return null;
  b = b || {};
  {
    const frame = st.frame === 'hull' || st.frame === 'turret' ? st.frame : b.frame || 'hull';
    const eye = finite3(st.eye) ? st.eye : b.eye;
    if (!finite3(eye)) return null;
    const type = st.device && DEVICE_DEFAULTS[st.device.type] ? st.device.type : st.device && st.device.type === 'sight' ? 'sight' : 'none';
    const device = { ...(DEVICE_DEFAULTS[type] || {}), ...(st.device || {}), type };
    const lim = limitsFor(type);
    const limits = {
      yaw: st.limits && 'yaw' in st.limits ? st.limits.yaw : lim.yaw,
      pitch: st.limits && st.limits.pitch ? st.limits.pitch : lim.pitch,
    };
    let hatch = null;
    if (st.hatch && finite3(st.hatch.eye)) {
      const hl = limitsFor('hatch');
      hatch = {
        eye: st.hatch.eye,
        fov: Number.isFinite(st.hatch.fov) ? st.hatch.fov : hl.fov,
        limits: {
          yaw: st.hatch.limits && 'yaw' in st.hatch.limits ? st.hatch.limits.yaw : hl.yaw,
          pitch: st.hatch.limits && st.hatch.limits.pitch ? st.hatch.limits.pitch : hl.pitch,
        },
      };
    }
    return {
      ...st,
      key,
      frame,
      eye,
      look: Array.isArray(st.look) && st.look.length >= 2 ? st.look : [0, 0],
      device,
      limits,
      fov: Number.isFinite(st.fov) ? st.fov : lim.fov,
      hatch,
      shake: Number.isFinite(st.shake) ? st.shake : 1,
      seat: finite3(st.seat) ? st.seat : null,
    };
  }
}

function finalize(def, base) {
  const out = { ...def, stations: {} };
  for (const key of Object.keys(def.stations || {})) {
    // only the seats the real tank had (wave 8: no bow gunner in an IS-2)
    const seats = def.crewRoles || base.crewRoles;
    if (Array.isArray(seats) && !seats.includes(key)) continue;
    const st = normStation(key, def.stations[key], base.stations[key]);
    if (!st) continue;
    // the gunner's look-around view (wave 7): his own vision device, or a
    // seated view in the turret, beside the sight (index.js gunnerLook)
    if (key === 'gunner') {
      const bg = base.stations.gunner || {};
      const bv = bg.vision || null;
      let src = st.vision === null ? null : st.vision || bv;
      // the derived seated eye follows a gunner's eye the vehicle file moved
      if (src && bv && finite3(src.eye) && finite3(bv.eye) && finite3(bg.eye)
        && src.eye.every((x, i) => Math.abs(x - bv.eye[i]) < 1e-9) && !st.eye.every((x, i) => Math.abs(x - bg.eye[i]) < 1e-9)) {
        src = { ...src, eye: [0, 1, 2].map((i) => st.eye[i] + (bv.eye[i] - bg.eye[i])) };
      }
      const v = src ? normStation('gunner_look', src, bv) : null;
      if (v) v.hatch = null;
      st.vision = v;
    }
    out.stations[key] = st;
  }
  if (!out.colors) out.colors = base.colors;
  else out.colors = { ...base.colors, ...out.colors };
  if (!out.layout || !out.layout.hull) out.layout = base.layout;
  return out;
}

const resolved = new WeakMap();

// The detailed model a tank is drawn with right now, null for the plain one.
export function tankVariant(tank) {
  const d = tank && tank.detail;
  return (d && d.level !== 'old' && d.variant) || null;
}

// The interior of one spec: the derived defaults with its per-vehicle file
// (if any) merged over them. Cached per spec object and variant; a variant
// nobody has defined gets the plain interior.
export function resolveTankInterior(spec, variant = null) {
  if (!spec) return null;
  if (variant && !tankInteriorDefinition(`${spec.id}@${variant}`)) variant = null;
  let all = resolved.get(spec);
  if (!all) resolved.set(spec, (all = new Map()));
  let r = all.get(variant);
  if (r) return r;
  const base = deriveTankInterior(spec);
  const defn = tankInteriorDefinition(variant ? `${spec.id}@${variant}` : spec.id);
  let over = null;
  if (defn) {
    try {
      over = typeof defn === 'function' ? defn(spec, base) : defn;
    } catch (e) {
      console.warn(`[interior] ${spec.id}: definition threw, using defaults`, e);
      over = null;
    }
  }
  r = finalize(over ? mergeDef(base, over) : base, base);
  r.source = over ? 'file' : 'default';
  r.variant = variant;
  all.set(variant, r);
  return r;
}

// ---------------------------------------------------------------------------
// the station camera maths (pure: frame matrix in, eye / aperture / look out)
// ---------------------------------------------------------------------------
const _e = new THREE.Vector3();
const _a = new THREE.Vector3();
const _d = new THREE.Vector3();
const _up = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _qf = new THREE.Quaternion();
const _eul = new THREE.Euler(0, 0, 0, 'YXZ');
const _m = new THREE.Matrix4();
const _s = new THREE.Vector3();
const _p = new THREE.Vector3();

/**
 * Where one station looks from. frameMatrix: the station frame's world matrix
 * (tank.group or tank.turretGroup). Returns into `out`:
 *   eye       world: where the interior is seen from (the crewman's eye)
 *   aperture  world: where the world is seen from (periscope head, the
 *             outside of a slit or block) — the camera goes here
 *   dir, up   world view direction and up (the head stays upright in the hull)
 *   view      Matrix4: frame * eye * look (a periscope's window rides it)
 */
export function stationPose(frameMatrix, st, yaw, pitch, hatchOpen, bob, out, ext = null) {
  const hatch = hatchOpen && st.hatch ? st.hatch : null;
  const dv = st.device || {};
  const type = hatch ? 'hatch' : dv.type;
  frameMatrix.decompose(_p, _qf, _s);
  _eul.set(-pitch, yaw, 0, 'YXZ');
  _q.setFromEuler(_eul);
  const dirL = _d.set(0, 0, 1).applyQuaternion(_q);
  const eyeL = _e.fromArray(hatch ? hatch.eye : st.eye);
  const apL = _a.copy(eyeL);
  if (type === 'periscope' && ext && ext.head) {
    // the head the outside model draws (wave 7): the world is seen from
    // just outside its window, so its own box never fills the view
    apL.fromArray(ext.head);
    apL.y += HEAD_UP;
    apL.x += Math.sin(yaw) * HEAD_FWD;
    apL.z += Math.cos(yaw) * HEAD_FWD;
  } else if (type === 'periscope' && ext && ext.through > 0) {
    // a sight through the armour (an MG ball's telescope): its objective
    // sits just outside the plate, along the look
    apL.addScaledVector(dirL, ext.through);
  } else if (type === 'periscope') {
    const rise = Number.isFinite(dv.rise) ? dv.rise : 0.24;
    const fwd = Number.isFinite(dv.fwd) ? dv.fwd : 0.06;
    apL.x += Math.sin(yaw) * fwd;
    apL.z += Math.cos(yaw) * fwd;
    apL.y += rise;
  } else if (type === 'blocks') {
    const lean = Number.isFinite(dv.lean) ? dv.lean : 0.12;
    const R = Number.isFinite(dv.radius) ? dv.radius : 0.3;
    const sx = Math.sin(yaw);
    const cz = Math.cos(yaw);
    apL.x = st.eye[0] + sx * (R + 0.16);
    apL.z = st.eye[2] + cz * (R + 0.16);
    eyeL.x += sx * lean;
    eyeL.z += cz * lean;
  } else if (type === 'slit') {
    const dist = Number.isFinite(dv.dist) ? dv.dist : 0.12;
    // through the plate: where the outside model's armour ends on the
    // station's line of sight (wave 7: the IS-2's visor looked into its
    // own cast nose), else the window plus 10 cm
    apL.addScaledVector(dirL, ext && ext.through > 0 ? ext.through : dist + 0.1);
  }
  out.view.makeRotationFromQuaternion(_q).setPosition(eyeL);
  out.view.premultiply(frameMatrix);
  if (bob) eyeL.add(bob);
  out.eye.copy(eyeL).applyMatrix4(frameMatrix);
  out.aperture.copy(apL).applyMatrix4(frameMatrix);
  out.dir.copy(dirL).applyQuaternion(_qf).normalize();
  out.up.copy(_up.set(0, 1, 0)).applyQuaternion(_qf).normalize();
  out.type = type;
  return out;
}

// ---------------------------------------------------------------------------
// the controller
// ---------------------------------------------------------------------------
const NEAR_STATION = 0.15;
// a periscope head's window: the aperture sits this far out of its centre
const HEAD_FWD = 0.1;
// ...and this far over its centre, at its window (the box is ~8 cm tall)
const HEAD_UP = 0.025;
// the gunner's look-around toggle (core/input.js action table)
export const KEY_GUNNER_VIEW = 'KeyE';
const NEAR_HATCH = 0.1;
const POS_SHAKE_STATION = 0.035;
// a head at thick glass (station.glass): how far it follows the look, m, how far
// round he looks before he goes to the next block, and how long that takes
const HEAD_UPDOWN = 0.02;
const HEAD_SIDE = 0.045;
const HAND_OVER = (38 * Math.PI) / 180;
const HAND_TIME = 0.22;
// the commander's field glasses, head out
const KEY_GLASSES = 'KeyB';

let lastController = null;

// ---------------------------------------------------------------------------
// where the OUTSIDE model puts a station's aperture (wave 7). The exterior
// (vehicles/tanks.js) draws one driver's periscope head on the hull roof and
// solid armour round every slit; a camera left behind the head or inside
// the plate sees the tank's own paint fill the window. Measured once per
// tank by casting rays at its own exterior meshes, in the station frame.
// ---------------------------------------------------------------------------
const _ray = new THREE.Raycaster();
const _ro = new THREE.Vector3();
const _rd = new THREE.Vector3();
const _rm = new THREE.Matrix3();

function exteriorMeshes(tank) {
  const list = [];
  if (!tank || !tank.group || typeof tank.group.traverse !== 'function') return list;
  const detail = detailMeshes(tank);
  tank.group.traverse((o) => {
    if (!o.isMesh || !o.visible || !o.geometry || detail.has(o)) return;
    const m = o.material;
    if (!m || m.colorWrite === false || m.visible === false) return;
    if (o.name === 'contactShadow' || o.name === 'shadowProxy') return;
    list.push(o);
  });
  return list;
}

// first hit of a ray given in the frame node's local space; returns the
// local distance or -1
function castLocal(node, meshes, from, dir, far) {
  node.updateWorldMatrix(true, true);
  const mw = node.matrixWorld;
  _ro.fromArray(from).applyMatrix4(mw);
  _rd.fromArray(dir).applyMatrix3(_rm.setFromMatrix4(mw));
  const scale = _rd.length() || 1;
  _rd.divideScalar(scale);
  _ray.set(_ro, _rd);
  _ray.near = 0;
  _ray.far = far * scale;
  let hits = [];
  try {
    hits = _ray.intersectObjects(meshes, false);
  } catch (e) {
    hits = [];
  }
  return hits.length ? hits[0].distance / scale : -1;
}

export function stationApertures(tank, def) {
  const out = {};
  if (!tank || !def || !def.stations) return out;
  // measured beforehand: nothing to cast at
  if (def.apertures) return def.apertures;
  const meshes = exteriorMeshes(tank);
  if (!meshes.length) return out;
  const spec = tank.spec;
  const roof = spec.hull.trackH + spec.hull.h;
  const list = Object.entries(def.stations).map(([k, st]) => [k, st]);
  const gv = def.stations.gunner && def.stations.gunner.vision;
  if (gv) list.push(['gunner_look', gv]);
  for (const [key, st] of list) {
    const dv = st.device || {};
    const node = st.frame === 'turret' && tank.turretGroup ? tank.turretGroup : tank.group;
    const headAt = dv.type === 'periscope' && Array.isArray(dv.headAt) ? dv.headAt : null;
    if ((key === 'driver' && dv.type === 'periscope' && dv.rise !== 0 && st.frame === 'hull') || headAt) {
      // tanks.js: the driver's periscope box, centre (dx, deck + 0.04, dz),
      // or the head a station names (device.headAt [x, z] in its frame)
      const { w, len } = spec.hull;
      const t = spec.turret;
      const hd = spec.hullDraw; // the box is drawn with the hull (tanks.js)
      let dz = headAt ? headAt[1] : Math.min(len * 0.5 - 0.55, t.offZ + t.len * 0.5 + 0.42);
      if (hd && !headAt) dz = dz * hd.len + hd.z;
      const dx = headAt ? headAt[0] : spec.shape && spec.shape.driverRight ? -w * 0.2 : w * 0.2;
      // its expected top: 8 cm over the deck / turret roof it stands on
      const base = headAt ? st.eye[1] + (dv.rise || 0.25) + 0.04 : roof + 0.08;
      const d = castLocal(node, meshes, [dx, base + 1.5, dz], [0, -1, 0], 2.5);
      const top = d >= 0 ? base + 1.5 - d : NaN;
      if (Number.isFinite(top) && Math.abs(top - base) < 0.3
        && Math.hypot(dx - st.eye[0], dz - st.eye[2]) < 0.75) {
        out[key] = { head: [dx, top - 0.04, dz] };
      }
    } else if (dv.type === 'slit' || (dv.type === 'periscope' && dv.rise === 0)) {
      // along the station's own forward line of sight, from outside in
      const y0 = st.look ? st.look[0] || 0 : 0;
      const f = [Math.sin(y0), 0, Math.cos(y0)];
      const R = 2.5;
      const from = [st.eye[0] + f[0] * R, st.eye[1], st.eye[2] + f[2] * R];
      const d = castLocal(node, meshes, from, [-f[0], 0, -f[2]], R);
      if (d >= 0) {
        const thick = R - d;
        // an MG ball's telescope (a periscope with rise 0) looks past the
        // ball and the barrel stub in front of it, not into them
        const extra = dv.type === 'periscope' ? 0.35 : 0.035;
        if (thick > 0.04 && thick < 1.5) out[key] = { through: thick + extra };
      }
    }
  }
  return out;
}

export function stationsFor(battle) {
  if (!battle) return null;
  if (!battle._crewStations) battle._crewStations = new TankStations(battle);
  lastController = battle._crewStations;
  return battle._crewStations;
}

function stationPref() {
  let v = globalThis.__STEEL_SKIES_STATION__;
  if (v == null) {
    try {
      const q = typeof location !== 'undefined' && location.search ? new URLSearchParams(location.search) : null;
      if (q && q.has('station')) v = q.get('station');
    } catch (e) {
      v = null;
    }
  }
  if (!v) return null;
  if (typeof v === 'string') {
    const [station, mod] = v.split(':');
    return { station, hatch: mod === 'hatch', look: mod === 'look' };
  }
  return typeof v === 'object' && v.station ? { station: String(v.station), hatch: !!v.hatch, look: !!v.look } : null;
}

// a detailed interior that failed once is not tried again
let insideBad = false;
const HATCH_ROLES = ['commander', 'loader', 'driver', 'radio'];

export class TankStations {
  constructor(battle) {
    this.battle = battle;
    this.tank = null;
    this.def = null;
    this.layer = null;
    this.station = null; // null = third person
    this.hatch = false;
    // in the gunner's station: false = the sight (H-02 sniper view), true =
    // his look-around view (his vision device / seated in the turret)
    this.gunnerLook = false;
    this._ext = {};
    this._variant = null; // the model this.def was resolved for
    this._lids = {}; // role -> true while its hatch was asked open
    this.yaw = 0;
    this.pitch = 0;
    this.viewing = false;
    this.fov = 60;
    this._near = null;
    this._posAmp = null;
    this._bobT = 0;
    this._bob = new THREE.Vector3();
    this._pose = {
      eye: new THREE.Vector3(), aperture: new THREE.Vector3(), dir: new THREE.Vector3(),
      up: new THREE.Vector3(), view: new THREE.Matrix4(), type: 'none',
    };
    this._offset = new THREE.Vector3();
    this._tagKey = '';
    this._tag = null;
    this._touchBtn = null;
    this._crewSeen = null;
    this.layerMs = 0;
    // the eyes at the glass (_atGlass), and the field glasses
    this._head = { key: null, i: 0, t: 1, eye: new THREE.Vector3(), from: new THREE.Vector3(), ang: 0, ang0: 0 };
    this.glasses = false;
    this._mg = new THREE.Vector3();
    this._jobs = [];
  }

  // ---- the instrument he looks through: { kind, halfField, fov } or null. The
  // battle draws it (battle.opticState); kind 2 the bow gunner's KZF 2, 3 the
  // commander's field glasses.
  get optic() {
    const st = this.viewing ? this.current() : null;
    if (!st) return null;
    const out = this.hatch && st.hatch;
    if (out) return this.glasses && this.station === 'commander' ? st.glasses || null : null;
    return st.optic || null;
  }

  // Somebody draws it: then the compartment is out of sight behind the eyepiece.
  _opticUp() {
    const o = this.optic;
    const s = this.battle.opticState;
    return !!(o && s && s.kind === o.kind);
  }

  // ---- where the player's own hull machine gun shoots: along his look, while he
  // sits behind it. null: the battle's own aim.
  get mgPoint() {
    if (!this.viewing || this.station !== 'radio' || this.hatch) return null;
    return this._mg.copy(this._pose.aperture).addScaledVector(this._pose.dir, 400);
  }

  // ---- the vehicle
  attach(tank) {
    if (this.tank && this.tank.onInteriorEvent) this.tank.onInteriorEvent = null;
    if (this.tank) {
      sightHidesOwnTank(this.tank, false);
      stationHidesOwnTurret(this.tank, false);
      this._syncLids(false);
    }
    this._dropLayer();
    this.tank = tank || null;
    this._variant = tankVariant(tank);
    this._lids = {};
    this.def = tank && tank.spec ? resolveTankInterior(tank.spec, this._variant) : null;
    this.station = null;
    this.hatch = false;
    this.gunnerLook = false;
    this.commanderOut = false;
    this._crewSeen = tank && tank.crewAlive ? { ...tank.crewAlive } : null;
    this._measure();
    if (tank) {
      tank.onInteriorEvent = (type, a, b) => {
        if (this.viewing) this._layerCall('onEvent', type, a, b);
        // a hit: a commander riding head-out ducks back in (crew.js figure)
        if (type === 'hit' || type === 'pen') this.commanderOut = false;
      };
      const pref = stationPref();
      if (pref && pref.station !== 'gunner' && this.available(pref.station)) {
        this.enter(pref.station);
        this.hatch = pref.hatch && !!this.def.stations[pref.station].hatch;
      } else if (pref && pref.station === 'gunner') {
        this.enter('gunner');
        if (pref.look) this.lookAround(true);
      }
    }
  }

  _measure() {
    this._ext = {};
    if (!this.tank || !this.def) return;
    try {
      this._ext = stationApertures(this.tank, this.def);
    } catch (e) {
      this._ext = {};
    }
  }

  // The vehicle has changed its looks (tank.detail came up or went away): the
  // interior goes with it, the player stays where he sits, looking the same way.
  // Called after the swap; beginFrame notices one nobody reported.
  modelChanged(tank) {
    if (!tank || tank !== this.tank) return;
    this._variant = tankVariant(tank);
    const def = resolveTankInterior(tank.spec, this._variant);
    // what was hidden belonged to the other model; hidden anew next frame
    sightHidesOwnTank(tank, false);
    stationHidesOwnTurret(tank, false);
    this._dropLayer();
    this._lids = {};
    this.def = def;
    this._measure();
    if (this.station && !this.current()) this.exit();
    const st = this.current();
    if (this.hatch && !(st && st.hatch)) this.hatch = false;
  }

  _dropLayer() {
    const l = this.layer;
    this.layer = null;
    if (!l) return;
    if (!l.detailed) {
      l.dispose();
      return;
    }
    // (not through guard(): after a failure that one runs nothing any more)
    try {
      l.dispose();
    } catch (e) {
      insideBad = true;
      if (l.root) l.root.removeFromParent();
      failTiger(e);
    }
  }

  // Tell the layer that is up something from outside: the damage code and the
  // camera must not feel it when the detailed one fails.
  _layerCall(method, ...args) {
    const l = this.layer;
    if (!l) return;
    if (l.detailed) this._guarded(() => l[method](...args));
    else l[method](...args);
  }

  // Run a piece of the detailed interior. The first failure puts the plain
  // model back everywhere (gate.js); here the simplified layer takes over.
  _guarded(fn) {
    let ok = false;
    guard(() => {
      fn();
      ok = true;
    });
    if (!ok) {
      insideBad = true;
      this._dropLayer();
    }
    return ok;
  }

  // The interior of the vehicle as it is drawn now: a detailed model brings its
  // own (detail.createInside), everything else the simplified one.
  _ensureLayer(tank) {
    const d = this.def.variant ? tank.detail : null;
    const own = !insideBad && !!d && typeof d.createInside === 'function';
    if (this.layer && !!this.layer.detailed !== own) this._dropLayer();
    if (!this.layer && own) {
      this._guarded(() => {
        this.layer = d.createInside(this.battle.scene, this.def) || null;
      });
    }
    if (!this.layer) this.layer = new InteriorLayer(this.battle.scene, tank, this.def);
    return this.layer;
  }

  // The first look from a seat must not wait for shaders: once the inside of a
  // detailed model is on the card, its layer is built out of sight and its
  // programs go to the driver. One piece of this a frame: the player is driving.
  _warm(tank) {
    const jobs = this._jobs;
    if (jobs.length) {
      try {
        jobs.shift()();
      } catch (e) {
        jobs.length = 0; // then they compile on the first look, as before
      }
      return;
    }
    // (what it still has to work out, before anybody sits down)
    if (this.layer && !this.viewing && this.layer.toMeasure && this.layer.toMeasure.length) this._layerCall('_measure');
    if (this._warmed || this.layer || insideBad || !this.def || !this.def.variant) return;
    const v = tank.detail && tank.detail.view;
    const r = this.battle.renderer;
    if (!v || !v.insideUp || !v.insideUp.size || !r || typeof r.compile !== 'function') return;
    this._warmed = true;
    const l = this._ensureLayer(tank);
    l.setVisible(false);
    if (!l.detailed) return;
    for (let i = 0; i < 4; i++) this._jobs.push(() => { if (this.layer === l) l._fill(true); });
    const list = [];
    l.root.traverse((o) => { if (o.isMesh) list.push(o); });
    if (l.copy && l.copy.mesh && !v.toScreen) list.push(l.copy.mesh);
    this._compileLater(list, !!v.toScreen, l);
  }

  // One mesh for every program (a material has one for its instanced meshes too),
  // one a frame, for a picture drawn into a buffer or straight onto the canvas (tone
  // mapping is part of the program).
  _compileLater(meshes, toScreen, layer = null) {
    const r = this.battle.renderer;
    if (!r || typeof r.compile !== 'function') return;
    const seen = new Set();
    const target = toScreen ? null : new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType });
    for (const o of meshes) {
      const kind = [o.material.uuid, !!o.isInstancedMesh, ...Object.keys(o.geometry.attributes).sort()].join();
      if (seen.has(kind)) continue;
      seen.add(kind);
      this._jobs.push(() => {
        if (layer && this.layer !== layer) return; // gone in the meantime
        const was = r.getRenderTarget();
        try {
          r.setRenderTarget(target);
          // (what hangs in no scene is drawn without its lights: another program)
          r.compile(o, this.battle.camera, o.parent ? this.battle.scene : null);
        } finally {
          r.setRenderTarget(was);
        }
      });
    }
    if (target) this._jobs.push(() => target.dispose());
  }

  // Tell the effects who has a glass before his eyes: his own shots are drawn for
  // it (combat/gunFire.js). Only where there is such a glass at all.
  _glassShots() {
    const fx = this.battle.effects;
    const t = this.tank;
    if (!fx || typeof fx.atGlass !== 'function') return;
    // (the Tiger alone has the eyepiece and the thick glass)
    const own = !!t && t.spec.id === 'tiger';
    const st = own && this.viewing && !this.hatch ? this.current() : null;
    const up = own && !!(this.battle.opticState || this.battle.sniper || (st && st.glass));
    // (once it is known where the picture goes)
    const v = own && t.detail && t.detail.view;
    if (own && !this._shots && (up || !v || v.told)) {
      this._shots = true;
      const made = fx.atGlass(t);
      if (made) this._compileLater(made, v ? v.toScreen : getMaterialQuality() === 'low');
    }
    fx.atGlass(up ? t : null);
  }

  // the lids of a detailed model: open over a head that is out
  _syncLids(viewing) {
    const d = this.tank && this.tank.detail;
    if (!d || typeof d.setLid !== 'function') return;
    for (const role of HATCH_ROLES) {
      const open = !!viewing && ((this.hatch && this.station === role) || (role === 'commander' && !!this.commanderOut));
      if (open === !!this._lids[role]) continue;
      this._lids[role] = open;
      guard(() => d.setLid(role, open ? 1 : 0));
    }
    const world = !!viewing && this.hatch && !!this.layer && !!this.layer.detailed;
    const key = viewing ? 1 + world : 0;
    if (key !== (this._lids.inside || 0) && typeof d.setInside === 'function') {
      this._lids.inside = key;
      guard(() => d.setInside(world, !!viewing));
    }
  }

  available(role) {
    const st = this.def && this.def.stations[role];
    const t = this.tank;
    if (!st || !t || t.alive === false) return false;
    const a = t.crewAlive ? t.crewAlive[(this.def.crewAliveKey && this.def.crewAliveKey[role]) || role] : 1;
    return !(a <= 0);
  }

  // a seat's name on this tank (def.stationLabels: the Stuart's commander loads)
  _label(role) {
    const own = this.def && this.def.stationLabels;
    return (own && own[role]) || STATION_LABEL[role] || role;
  }

  // the stations this tank offers right now, in cycle order
  stations() {
    return STATION_ORDER.filter((r) => this.available(r));
  }

  enter(role) {
    const b = this.battle;
    if (!role) return this.exit();
    if (!this.available(role)) return false;
    this.station = role;
    this.hatch = false;
    this.gunnerLook = false;
    if (role === 'gunner') {
      b.sniper = true;
      return true;
    }
    b.sniper = false;
    const st = this.def.stations[role];
    this.yaw = st.look[0] || 0;
    this.pitch = st.look[1] || 0;
    return true;
  }

  // the station definition in use (the gunner's look-around view is a
  // station of its own, stations.gunner.vision)
  current() {
    if (!this.def || !this.station) return null;
    const st = this.def.stations[this.station];
    if (this.station === 'gunner' && this.gunnerLook) return (st && st.vision) || null;
    return st || null;
  }

  // the key the layer files the active device under
  currentKey() {
    return this.station === 'gunner' && this.gunnerLook ? 'gunner_look' : this.station;
  }

  // gunner: sight <-> look-around (on = true / false; omitted = toggle)
  lookAround(on) {
    const b = this.battle;
    if (this.station !== 'gunner') return false;
    const st = this.def.stations.gunner;
    const want = on == null ? !this.gunnerLook : !!on;
    if (want && !(st && st.vision)) return false;
    this.gunnerLook = want;
    b.sniper = !want;
    if (want) {
      this.yaw = st.vision.look[0] || 0;
      this.pitch = st.vision.look[1] || 0;
    }
    return true;
  }

  exit() {
    this.station = null;
    this.hatch = false;
    this.gunnerLook = false;
    if (this.battle.sniper) this.battle.sniper = false;
    return true;
  }

  // Next station in the cycle; past the last one, back to third person
  // (simulator: round to the first station again — there is no outside).
  cycle() {
    // the gunner's sight steps on to his look-around view first
    if (this.station === 'gunner' && !this.gunnerLook && this.lookAround(true)) return true;
    const list = this.stations();
    if (!list.length) return this.exit();
    const i = this.station ? list.indexOf(this.station) : -1;
    if (i >= list.length - 1 && this.station) return this.locked ? this.enter(list[0]) : this.exit();
    return this.enter(list[i + 1]);
  }

  // ---- SIMULATOR camera lock (game/simRules.js): battle.simulator keeps the
  // player at a crew station for as long as the tank lives. X does nothing,
  // the cycle never ends in third person, leaving the gunner's sight (Shift)
  // goes back to the seat the player came from. The death cam and the
  // spectator are the battle's and stay as they are.
  get locked() {
    return !!(this.battle && this.battle.simulator);
  }

  // put a locked player back in a seat: the one he came from, else the
  // commander, the driver, the gunner (his look-around, else his sight)...
  _lockSeat() {
    const prev = this._prevSeat;
    if (prev === 'gunner_look' && this.available('gunner')) {
      this.enter('gunner');
      if (this.lookAround(true)) return true;
    } else if (prev && prev !== 'gunner' && this.available(prev)) return this.enter(prev);
    for (const r of LOCK_ORDER) {
      if (!this.available(r)) continue;
      if (r === 'gunner') {
        this.enter('gunner');
        this.lookAround(true);
        return true;
      }
      return this.enter(r);
    }
    return false;
  }

  _enforceLock() {
    if (!this.locked) return;
    const b = this.battle;
    const t = this.tank;
    if (!t || t.alive === false || !this.def || b.spectate || b.finished || b.sniper) return;
    if (!this.station || (this.station === 'gunner' && !this.gunnerLook)) this._lockSeat();
  }

  get ownsMouse() {
    return this.viewing;
  }

  _notify(text, sev = 'warn') {
    const b = this.battle;
    if (typeof b.notify === 'function') b.notify(text, sev);
    else if (b.hud && typeof b.hud.incomingMessage === 'function') b.hud.incomingMessage(text, sev);
  }

  // ---- per frame, from the battle's player controls (alive player only)
  input(dt) {
    const b = this.battle;
    const p = b.player;
    if (p !== this.tank) this.attach(p);
    this.laying = false; // (set below when the commander gives the order)
    this._syncLayButton();
    if (!p || p.alive === false) return;
    // the gunner's seat is the sniper view, whoever toggled it (Shift in
    // the look-around view goes back to the sight)
    if (b.sniper && this.station !== 'gunner') {
      if (this.station) this._prevSeat = this.station;
      this.station = 'gunner';
      this.gunnerLook = false;
    } else if (b.sniper && this.gunnerLook) {
      this._prevSeat = 'gunner_look';
      this.gunnerLook = false;
    } else if (!b.sniper && this.station === 'gunner' && !this.gunnerLook) this.station = null;
    this._enforceLock();
    if (input.pressed('KeyC')) this.cycle();
    if (input.pressed(KEY_GUNNER_VIEW) && this.station === 'gunner') this.lookAround();
    if (input.pressed('KeyX') && this.station && !this.locked) this.exit();
    // a crewman down: his seat is gone
    if (this.station && !this.available(this.station)) {
      const lost = this.station;
      const next = this.stations().find((r) => r !== 'gunner') || null;
      this._notify(`${this._label(lost)} knocked out — ${next ? this._label(next) : 'third person'}`, 'warn');
      if (next) this.enter(next);
      else this.exit();
      this._enforceLock();
    }
    this._pollCrew();
    this._warm(p);
    this._glassShots();
    if (!this.station || (this.station === 'gunner' && !this.gunnerLook)) return;
    const st = this.current();
    if (!st) return;
    const hatch = this.hatch && st.hatch;
    const lim = hatch ? st.hatch.limits : st.limits;
    const sens = 0.0022 * (this.fov / 60);
    this._layHead(st);
    this.yaw -= input.mouseDX * sens;
    this.pitch -= input.mouseDY * sens;
    if (lim.yaw) {
      const y0 = st.look[0] || 0;
      this.yaw = y0 + clamp(wrapAngle(this.yaw - y0), lim.yaw[0], lim.yaw[1]);
    } else this.yaw = wrapAngle(this.yaw);
    this.pitch = clamp(this.pitch, lim.pitch[0], lim.pitch[1]);
    if (!hatch || !st.glasses) this.glasses = false;
    else if (input.pressed(KEY_GLASSES)) this.glasses = !this.glasses;
    // the wheel: head up through the hatch / back down
    if (input.wheel !== 0 && st.hatch) {
      const up = input.wheel < 0;
      if (up !== this.hatch) {
        this.hatch = up;
        const l2 = up ? st.hatch.limits : st.limits;
        const y0 = st.look[0] || 0;
        if (l2.yaw) this.yaw = y0 + clamp(wrapAngle(this.yaw - y0), l2.yaw[0], l2.yaw[1]);
        this.pitch = clamp(this.pitch, l2.pitch[0], l2.pitch[1]);
      }
    }
    this._layCommand(st, hatch);
  }

  // ---- SIMULATOR: the commander's aiming command. Outside the sight the turret
  // holds its lay, so a man who can only look from inside would have to go to
  // the sight to turn the gun at all. The rule: at the commander's seat (with
  // his head out too) and at the gunner's own look-around view, RMB lays the gun
  // on the line of sight. The man at the sight does it at the real traverse
  // rate, so the order only works if the real gun can follow: the gunner's seat
  // staffed and the traverse drive working; a casemate gun swings no further
  // than it swings anyway ("turn the hull"). The driver, the loader and the
  // radio operator give no such order. A tap is an order (the gun finishes the
  // swing by itself); held, the gun keeps following the view.
  // The battle reads `laying`, `layYaw`, `layPitch` right after input().
  _laySeat() {
    return this.locked && (this.station === 'commander' || (this.station === 'gunner' && this.gunnerLook));
  }

  _layBlocked() {
    const t = this.tank;
    if (typeof t.staffed === 'function' && !t.staffed('gunner')) return `${this._label('gunner')} seat empty — the gun cannot follow`;
    if (t.modules && t.modules.traverse && !t.modules.traverse.ok) return 'Traverse drive out — the gun cannot follow';
    return null;
  }

  // a turret-frame seat rides the turret round: while the gun swings under an
  // order the man keeps his eyes on the bearing he gave
  _layHead(st) {
    const t = this.tank;
    const fy = st.frame === 'turret' ? t.yaw + t.turretYaw : t.yaw;
    if (this._layActive && this._layFy != null) this.yaw -= wrapAngle(fy - this._layFy);
    this._layFy = fy;
  }

  _layCommand(st, hatch) {
    this.laying = false;
    const seat = this._laySeat();
    const held = seat && input.rightDown;
    const t = this.tank;
    const pressed = held && !this._layHeld;
    this._layHeld = held;
    if (!seat) {
      this._layActive = false;
      return;
    }
    if (!held) {
      // the order stands until the gun has finished the swing
      if (this._layActive && !(t.turretRate > 1e-3)) this._layActive = false;
      return;
    }
    const why = this._layBlocked();
    if (why) {
      if (pressed) this._notify(why, 'warn');
      this._layActive = false;
      return;
    }
    const frameNode = st.frame === 'turret' && t.turretGroup ? t.turretGroup : t.group;
    frameNode.updateWorldMatrix(true, false);
    frameNode.matrixWorld.decompose(_p, _qf, _s);
    _eul.set(-this.pitch, this.yaw, 0, 'YXZ');
    _q.setFromEuler(_eul);
    _d.set(0, 0, 1).applyQuaternion(_q).applyQuaternion(_qf).normalize();
    this.layYaw = Math.atan2(_d.x, _d.z);
    this.layPitch = Math.asin(clamp(_d.y, -1, 1));
    this.laying = true;
    this._layActive = true;
    if (pressed && t.spec && t.spec.turretYawLimit != null &&
      Math.abs(wrapAngle(this.layYaw - t.yaw)) > t.spec.turretYawLimit) {
      this._notify('The gun cannot bear — turn the hull', 'warn');
    }
  }

  // knocked-out crewmen as interior events (the layer's own feedback)
  _pollCrew() {
    const t = this.tank;
    if (!t || !t.crewAlive || !this._crewSeen) return;
    for (const k of Object.keys(t.crewAlive)) {
      const was = this._crewSeen[k];
      const now = t.crewAlive[k];
      if (was > 0 && now <= 0 && this.viewing) this._layerCall('onEvent', 'crew', k);
      this._crewSeen[k] = now;
    }
  }

  // ---- the turret keeps its lay: aim from the gunner's sight, not the eye
  aimOrigin(tank, out) {
    if (tank && tank.gunGroup) return gunSightOrigin(tank, out);
    if (tank && typeof tank.turretWorldPos === 'function') return tank.turretWorldPos(out).add(_s.set(0, 0.9, 0));
    return out.copy(this.battle.camera.position);
  }

  // ---- first thing in updateCamera: is a station view up this frame?
  beginFrame(tank) {
    const b = this.battle;
    if (tank && tank !== this.tank) this.attach(tank);
    else if (this.tank && tankVariant(this.tank) !== this._variant) this.modelChanged(this.tank);
    if (b.sniper && this.station && this.station !== 'gunner') {
      this._prevSeat = this.station;
      this.station = 'gunner';
    }
    if (b.sniper && this.gunnerLook) {
      this._prevSeat = 'gunner_look';
      this.gunnerLook = false;
    }
    // simulator: never a frame of third person while the tank lives
    if (tank && tank === this.tank) this._enforceLock();
    const v = !!(tank && tank.alive !== false && this.def && this.station
      && (this.station !== 'gunner' || this.gunnerLook) && this.current()
      && !b.sniper && !b.spectate && !b.finished);
    if (!v && this.viewing) this._leave();
    this.viewing = v;
    // through the sight the outside model is not drawn (sight.js)
    if (this.tank) sightHidesOwnTank(this.tank, !!(b.sniper && tank === this.tank && tank.alive !== false && !b.spectate && !b.finished));
    // a closed seat in the turret: the outside shell would cut through the layer
    if (this.tank) {
      const seat = v ? this.current() : null;
      stationHidesOwnTurret(this.tank, !!(seat && seat.frame === 'turret' && !(this.hatch && seat.hatch) && !(this.tank.spec.shape && this.tank.spec.shape.openTurret)));
    }
    if (!v) this._layerCall('setVisible', false);
    this._syncLids(v);
    this._syncTag();
    return v;
  }

  _leave() {
    const cam = this.battle.camera;
    // the station view tilts camera.up with the hull: the world's again
    if (cam && cam.up) cam.up.set(0, 1, 0);
    if (cam && this._near != null) {
      cam.near = this._near;
      cam.updateProjectionMatrix();
    }
    this._near = null;
    const sh = this.battle.shake;
    if (sh && this._posAmp != null) sh.posAmp = this._posAmp;
    this._posAmp = null;
  }

  // The eyes at thick glass: they move against the look, so that the slit stays
  // before them, and go over to the next block when he turns too far for this one.
  // Everything in the station's frame; writes the pose anew. Returns the pane.
  _atGlass(panes, st, key, dt, frame, pose) {
    const h = this._head;
    const g = st.glass;
    const off = (i) => wrapAngle(this.yaw - panes[i].w.yaw);
    const nearest = () => {
      let best = 0;
      for (let i = 1; i < panes.length; i++) if (Math.abs(off(i)) < Math.abs(off(best))) best = i;
      return best;
    };
    if (h.key !== key || h.i >= panes.length || !this._glassWas) {
      h.key = key;
      h.i = nearest();
      h.t = 1;
    } else if (panes.length > 1 && Math.abs(off(h.i)) > HAND_OVER) {
      h.from.copy(h.eye);
      h.ang0 = h.ang;
      h.t = 0;
      h.i = nearest();
    }
    this._glassWas = true;
    const pane = panes[h.i];
    const a = pane.w.yaw;
    const sx = Math.sin(a);
    const cz = Math.cos(a);
    const deg = this.locked ? g.slitSim : g.slit;
    for (const p of panes) p.slitFor(deg, g.gap);
    const lever = pane.reach(g.gap);
    const x = clamp(-Math.tan(clamp(off(h.i), -1, 1)) * lever, -HEAD_SIDE, HEAD_SIDE);
    const y = clamp(-Math.tan(this.pitch) * lever, -HEAD_UPDOWN, HEAD_UPDOWN);
    _e.copy(pane.group.position);
    _e.x += -sx * g.gap + cz * x;
    _e.z += -cz * g.gap - sx * x;
    _e.y += y;
    h.ang = a;
    if (h.t < 1) {
      h.t = Math.min(1, h.t + dt / HAND_TIME);
      const k = h.t * h.t * (3 - 2 * h.t);
      _e.lerpVectors(h.from, _e, k);
      h.ang = h.ang0 + wrapAngle(a - h.ang0) * k;
    }
    h.eye.copy(_e);
    // the world is seen from outside the armour: the cupola turns with him, the
    // visor lies straight ahead
    if (panes.length > 1) {
      const R = (st.device.radius || 0.3) + 0.16;
      _a.set(st.eye[0] + Math.sin(h.ang) * R, st.eye[1], st.eye[2] + Math.cos(h.ang) * R);
    } else {
      const ext = this._ext[key];
      const R = g.gap + ((ext && ext.through) || 0.3);
      _a.copy(pane.group.position);
      _a.x += sx * (R - g.gap);
      _a.z += cz * (R - g.gap);
    }
    _eul.set(-this.pitch, this.yaw, 0, 'YXZ');
    pose.view.makeRotationFromQuaternion(_q.setFromEuler(_eul)).setPosition(_e).premultiply(frame);
    pose.eye.copy(_e).addScaledVector(this._bob, 0.5).applyMatrix4(frame);
    pose.aperture.copy(_a).applyMatrix4(frame);
    return pane;
  }

  /**
   * Place the camera at the station (base pose, before shake) and draw the
   * interior around it. Returns the field of view the battle eases to.
   */
  placeCamera(camera, tank, dt) {
    const st = this.current();
    if (!st) return 60;
    const key = this.currentKey();
    const hatch = this.hatch && st.hatch;
    // the head rides the hull: a little bob with speed and pitching
    this._bobT += dt;
    const sp = tank.spec && tank.spec.maxSpeed ? Math.min(1, Math.abs(tank.speed || 0) / tank.spec.maxSpeed) : 0;
    const a = (this.def.shake ?? 1) * st.shake * (0.006 * sp + 0.004 * Math.min(1, Math.abs(tank.hullPitchRate || 0)));
    this._bob.set(Math.sin(this._bobT * 7.3) * a * 0.6, Math.sin(this._bobT * 11.1 + 0.7) * a, 0);
    const frameNode = st.frame === 'turret' && tank.turretGroup ? tank.turretGroup : tank.group;
    frameNode.updateWorldMatrix(true, false);
    const pose = stationPose(frameNode.matrixWorld, st, this.yaw, this.pitch, hatch, this._bob, this._pose, this._ext[key] || null);
    let pane = null;
    if (st.glass && !hatch && this.def.variant) {
      const d0 = this.def;
      const l = this._ensureLayer(tank);
      if (this.def !== d0) return this.placeCamera(camera, tank, 0);
      const panes = l.seatPanes ? l.seatPanes(key) : null;
      if (panes) pane = this._atGlass(panes, st, key, dt, frameNode.matrixWorld, pose);
    }
    if (!pane) this._glassWas = false;
    camera.position.copy(pose.aperture);
    camera.up.copy(pose.up);
    camera.lookAt(_p.copy(pose.aperture).addScaledVector(pose.dir, 100));
    // near plane and positional shake sized for a head inside a hull
    const near = hatch ? NEAR_HATCH : NEAR_STATION;
    if (this._near == null) this._near = camera.near;
    if (Math.abs(camera.near - near) > 1e-6) {
      camera.near = near;
      camera.updateProjectionMatrix();
    }
    const sh = this.battle.shake;
    if (sh) {
      if (this._posAmp == null) this._posAmp = sh.posAmp;
      sh.posAmp = Math.min(this._posAmp, POS_SHAKE_STATION);
    }
    this.fov = hatch ? st.hatch.fov : st.fov;
    const optic = this.optic;
    const opticUp = this._opticUp();
    if (optic && (opticUp || optic.kind === 3)) this.fov = optic.fov;
    // level B: the interior around the eye (not with the head out of a hatch)
    const t0 = typeof performance !== 'undefined' ? performance.now() : 0;
    // the hatch stays as the player left it at the commander's station: from
    // the other seats his legs and torso are seen, standing out of it (wave 8)
    if (this.station === 'commander') this.commanderOut = !!this.hatch;
    const def = this.def;
    if (opticUp || (pose.type === 'hatch' && !(def.variant && this._ensureLayer(tank).detailed))) {
      this._layerCall('setVisible', false);
    } else {
      const layer = this._ensureLayer(tank);
      // (the detailed one failed and the vehicle is the plain one again)
      if (this.def !== def) return this.placeCamera(camera, tank, 0);
      this._offset.copy(pose.aperture).sub(pose.eye);
      const show = () => {
        layer.setVisible(true);
        layer.commanderOut = !!this.commanderOut;
        if (typeof window !== 'undefined' && window.innerHeight) layer.setPixelHeight(window.innerHeight);
      };
      const r = this.battle.renderer;
      const view = {
        key, station: st, offset: this._offset, viewMatrix: pose.view, pane,
        fov: this.fov, aspect: camera.aspect, exposure: r && Number.isFinite(r.toneMappingExposure) ? r.toneMappingExposure : 1.1,
      };
      if (!layer.detailed) {
        show();
        layer.update(dt, view);
      } else {
        // head out: the compartment lies under the open hatch, part of the
        // world and measured in its depth
        view.world = pose.type === 'hatch' ? camera : null;
        if (view.world) this._offset.set(0, 0, 0);
        const ok = this._guarded(() => {
          show();
          layer.update(dt, view);
        });
        if (!ok) return this.placeCamera(camera, tank, 0);
      }
    }
    this.layerMs = (typeof performance !== 'undefined' ? performance.now() : 0) - t0;
    return this.fov;
  }

  // ---- the little station tag and the touch button's lit state
  _syncTag() {
    // shown at every station, the gunner's sight too (its hint is the
    // look-around key)
    const sight = !this.viewing && this.station === 'gunner' && this.battle.sniper && !this.battle.spectate;
    const tid = this.tank && this.tank.spec ? `${this.tank.spec.id}@${this._variant || ''}` : '';
    const key = this.viewing ? `${tid}|${this.station}|${this.hatch ? 1 : 0}|${this.gunnerLook ? 1 : 0}|${this._layActive ? 1 : 0}|${this.glasses ? 1 : 0}` : sight ? `${tid}|gunner|sight` : '';
    if (key === this._tagKey) return;
    this._tagKey = key;
    // the HUD steps aside while a station view is up (markers hidden, damage
    // panel dimmed; ui/hud.js setCrewStation)
    const hud = this.battle && this.battle.hud;
    if (hud && typeof hud.setCrewStation === 'function') {
      try {
        hud.setCrewStation(this.viewing);
      } catch (e) {
        /* a stub HUD */
      }
    }
    if (typeof document === 'undefined' || !document.createElement) return;
    if (!this._tag) {
      const host = document.getElementById ? document.getElementById('app') : null;
      if (!host || !host.appendChild) return;
      const el = document.createElement('div');
      el.id = 'stationTag';
      el.className = 'hidden';
      host.appendChild(el);
      this._tag = el;
    }
    const el = this._tag;
    if (!key) {
      el.classList.add('hidden');
    } else {
      const st = sight ? this.def.stations.gunner : this.current();
      const dev = sight ? 'sight' : this.hatch && st.hatch ? 'hatch' : st.device.type;
      const seen = this.glasses && dev === 'hatch' ? 'FIELD GLASSES 6x30' : '';
      const hint = !sight && st.hatch ? ` · Scroll — ${this.hatch ? 'button up' : 'hatch'}` : '';
      const bino = !sight && this.hatch && st.glasses ? ` · B — ${this.glasses ? 'lower the glasses' : 'field glasses'}` : '';
      const look = this.station === 'gunner' && this.def.stations.gunner && this.def.stations.gunner.vision
        ? `E — ${sight ? 'look around' : 'sight'} · ` : '';
      // a gunner with no vision device of his own (Panther G, Tiger: the
      // real men had only the sight) — said so on the tag (wave 8)
      // (a definition may name what its seats look through: def.tags)
      const own = dev !== 'hatch' && this.def.tags && this.def.tags[sight ? 'sight' : this.currentKey()];
      const label = own || (this.station === 'gunner' && this.gunnerLook && st.device.type === 'none'
        ? (this.def.layout && this.def.layout.turret ? 'SEAT VIEW — no gunner periscope on this tank, sight only' : 'OPEN TOP')
        : DEVICE_LABEL[dev] || '');
      const lay = !sight && this._laySeat() ? ' · RMB — lay the gun here' : '';
      el.innerHTML = `<b>${this._label(this.station)}</b><span>${this._layActive && !sight ? 'GUN TRAVERSING' : seen || label}</span>` +
        `<i>${look}C — next · ${this.locked ? (sight ? 'Shift — leave the sight' : 'Shift — gunner sight') : 'X — third person'}${lay}${hint}${bino}</i>`;
      el.classList.remove('hidden');
    }
    try {
      if (!this._touchBtn && document.querySelector) this._touchBtn = document.querySelector('#touchUI [data-tc="crew"]');
      if (this._touchBtn && this._touchBtn.classList) this._touchBtn.classList.toggle('tcSel', !!key);
    } catch (e) {
      /* no touch layer */
    }
  }

  // the touch LAY button: only at a seat that can give the order (core/touch.js
  // only shows or hides its own context buttons, so this one is kept here)
  _syncLayButton() {
    if (typeof document === 'undefined' || !document.querySelector) return;
    try {
      if (this._layBtn === undefined) {
        this._layBtn = document.querySelector('#touchUI [data-tc="lay"]') || null;
        // beside the CREW button (style.css .tc-crew)
        if (this._layBtn && this._layBtn.style) this._layBtn.style.cssText += ';right:calc(var(--sr) + 222px);bottom:calc(var(--sb) + 82px);width:56px;height:40px;';
      }
      if (this._layBtn && this._layBtn.classList) this._layBtn.classList.toggle('tcOff', !this._laySeat());
    } catch (e) {
      /* no touch layer */
    }
  }

  // what the debug console and the tests read
  state() {
    return {
      tank: this.tank ? this.tank.spec.id : null,
      variant: this._variant,
      source: this.def ? this.def.source : null,
      station: this.station,
      hatch: this.hatch,
      gunnerLook: this.gunnerLook,
      apertures: this._ext,
      viewing: this.viewing,
      yaw: this.yaw,
      pitch: this.pitch,
      fov: this.fov,
      glasses: this.glasses,
      optic: this.optic,
      offered: this.def ? this.stations() : [],
      layerMs: this.layerMs,
      layer: this.layer ? { ...this.layer.stats, visible: this.layer.root.visible } : null,
    };
  }

  dispose() {
    if (this.tank && this.tank.onInteriorEvent) this.tank.onInteriorEvent = null;
    this._dropLayer();
    if (this._tag) this._tag.classList.add('hidden');
    const hud = this.battle && this.battle.hud;
    if (hud && typeof hud.setCrewStation === 'function') {
      try {
        hud.setCrewStation(false);
      } catch (e) {
        /* a stub HUD */
      }
    }
  }
}

// ---------------------------------------------------------------------------
// debug console: __STEEL_SKIES_INTERIOR__ (always present; it only reads and
// drives the running battle's station controller)
//   .state()                 the controller's state
//   .enter('driver'[, true]) sit at a station (true: hatch open)
//   .cycle() / .exit()
//   .respawn('sherman76'[, 'loader'])  respawn the player in that vehicle
//                            (debug only: the old one is left as a wreck)
//   .hit('pen')              fire an interior event (hit | pen | fire)
// __STEEL_SKIES_STATION__ = 'commander' | 'commander:hatch' (or ?station=
// in the address) puts every new player tank straight into that station.
// ---------------------------------------------------------------------------
try {
  globalThis.__STEEL_SKIES_INTERIOR__ = {
    get controller() {
      return lastController;
    },
    state() {
      return lastController ? lastController.state() : null;
    },
    enter(role, hatch = false) {
      const c = lastController;
      if (!c) return false;
      if (c.battle.player !== c.tank) c.attach(c.battle.player);
      const ok = c.enter(role);
      if (ok && hatch && c.def.stations[role] && c.def.stations[role].hatch) c.hatch = true;
      return ok;
    },
    // the gunner's look-around view (true) / sight (false); omitted: toggle
    look(on) {
      const c = lastController;
      if (!c) return false;
      if (c.battle.player !== c.tank) c.attach(c.battle.player);
      if (c.station !== 'gunner') c.enter('gunner');
      return c.lookAround(on);
    },
    cycle() {
      return lastController ? lastController.cycle() : false;
    },
    exit() {
      return lastController ? lastController.exit() : false;
    },
    respawn(specId, station = null) {
      const c = lastController;
      if (!c) return false;
      const b = c.battle;
      if (b.player && b.player.alive !== false && typeof b.player.destroy === 'function') b.player.destroy(false);
      if (station) globalThis.__STEEL_SKIES_STATION__ = station;
      if (b.playerIsPlane !== undefined) b.playerRespawn(/^(zero|spitfire|fw190|bf109g6|il2|p51|yak3)$/.test(specId) ? 'air' : 'tank', specId);
      else b.playerRespawn(specId);
      return true;
    },
    hit(type = 'pen') {
      const c = lastController;
      const t = c && c.tank;
      if (!t || !c.layer) return false;
      const p = t.position.clone().add(new THREE.Vector3(0, 1.4, 0));
      c._layerCall('onEvent', type, type === 'pen' ? p : 1, new THREE.Vector3(Math.sin(t.yaw), 0, Math.cos(t.yaw)).negate());
      return true;
    },
  };
} catch (e) {
  /* frozen global */
}
