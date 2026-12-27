// The gunner's telescope of a tank whose eyepiece is modelled (the Tiger's
// TZF 9b), as a machine: what the hands, the gun, the range plate and the eye do
// from frame to frame. Both battles drive one of these and hold no copy of it.
//
//   sightFor(battle)      the battle's one SightState
//     .begin(crew)        after crew.input(): Shift, going in and coming out.
//                         False = this tank has no such eyepiece, nothing done
//     .steer(lo, hi)      the mouse, while .up
//     .aim(dt)            range, aim ray, laying, while .up
//     .rayFrom(origin)    the frame the player comes out: the chase camera is
//                         not placed yet, so its ray starts where it will be
//     .check(crew)        first in updateCamera: which glass is up; writes
//                         battle.opticState
//     .camera(cam)        places the camera; returns the field of view wanted
//     .finish(dt, cam)    fills the state in; true while a glass is up
//     .hud(hud)           hands the state to the HUD; true = the old scope rests
//
// Terms (all world space): eye is the sight's own window beside the gun; D the
// direction the player asks for (camYaw, camPitch); T the direction from the eye
// to the place the loaded round reaches at the range in use. The tip of the
// triangle is drawn on T and nowhere else, so it tells the truth also while the
// turret is still turning, with the gun at its stop or a dead drive.
import * as THREE from 'three';
import { input } from '../../core/input.js';
import { clamp, wrapAngle } from '../../core/utils.js';
import { STRICH, kwkAngle, mgAngle } from '../../core/opticRing.js';
import { opticFor, opticSteps } from '../../ui/hud.js';
import { terrainHeight } from '../../world/terrain.js';
import { clipRayToScenery } from '../../combat/ballistics.js';
import { aimRay, chaseAim, groundAlong } from '../../game/aimRay.js';
import { gunSightOrigin } from './sight.js';

const DEG = Math.PI / 180;

// The gun falls at 9.8 (combat/ballistics.js), the machine gun's rounds as
// combat/bullets.js flies them: the MG 34 row, and its own gravity.
const GUN_G = 9.8;
const MG = Object.freeze({ v: 755, g: 3 });

export const SIGHT = Object.freeze({
  // how far the mouse may run ahead of the gun. By hand little: the picture
  // stops with the hand. In arcade a throw arrives whole, the turret catches up
  lead: Object.freeze({ arcade: 50 * DEG, hand: 6 * DEG }),
  // a gun further off than this (rad) that does not come nearer (rad/s) for this
  // long (s) is not going to
  stuckBy: 0.3 * DEG,
  stuckRate: 0.5 * DEG,
  stuck: 0.25,
  // ranges, m
  near: 12,             // the automatic range never comes closer
  far: 1400,
  step: 50,             // one touch of [ or ]
  gun: Object.freeze({ min: 100, max: 4000, start: 600 }),
  mg: Object.freeze({ min: 100, max: 1200, start: 400 }),
  hold: 0.3,            // s before a held key repeats
  rate: 12,             // steps a second then
  // smoothing, s
  tauRange: 0.06,
  tauShell: 0.1,
  tauRing: 0.12,        // the plate, turned by the automatic range
  tauHand: 0.06,        // ...and by hand
  ringWait: 0.15,       // a new range must last this long to move the plate
  // the eye: a damped spring, mm
  hz: 3.5,
  damp: 0.55,
  limit: Object.freeze({ arcade: 1.6, realistic: 2.6, simulator: 4.0 }),
  open: 18,             // mm from the eyepiece on the first frame
  openTime: 0.23,
  openAgain: 0.13,      // when the player left it under a second ago
  // his own shot, mm/s. It does not come as one blow: the tank goes back, the
  // head follows, and the shadow it draws is at its darkest once the flash is
  // out of the picture (shotTau, s)
  shotBack: 400,
  shotUp: 280,
  shotTau: 0.045,
  flash: 0.08,
  flashTau: 0.045,
  dazzleTau: 0.13,      // and the eye that shut against it opens again
  // what the hull does to the eye. mm/s for one rad/s of pitching or rolling
  // more, and for one m/s of speed lost or won
  pitchPush: 520,
  rollPush: 520,
  brakePush: 210,
  brace: 0.2,           // s
  // the shot rocks the hull and the gun with it: the whole picture jumps and
  // comes back, the lay does not change. Strich at the top, Hz, damping
  kick: 6.5,
  kickHz: 3.6,
  kickDamp: 0.5,
  veil: 0.05,           // the pass raises it itself with the sun near the axis
  haze: 0.35,
});

// the labels of the glasses a crew station can raise (kinds 2 and 3)
const GLASS_LABEL = { 2: 'KZF 2 · 1.8×', 3: '6×30 · 8.5°' };

const _dir = new THREE.Vector3();
const _gun = new THREE.Vector3();
const _p = new THREE.Vector3();
const _right = new THREE.Vector3();
const _up = new THREE.Vector3();
const _look = new THREE.Vector3();
const _sun = new THREE.Vector3();

const ease = (dt, tau) => 1 - Math.exp(-dt / tau);
const aimDir = (yaw, pitch, out) => out.set(
  Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
const yawOf = (d) => Math.atan2(d.x, d.z);
const pitchOf = (d) => Math.atan2(d.y, Math.hypot(d.x, d.z));

// Turning the gun up by the drop of the round, in Strich: the shift of the
// aiming marks on the plate at a set range.
export function plateShift(range, v, g) {
  return (0.5 * Math.asin(clamp((g * range) / (v * v), -1, 1))) / STRICH;
}

// The place a round fired now reaches when it is `range` away from the eye.
export function roundAt(tank, eye, range, v, g, mg, out) {
  if (mg) tank.coaxWorld(out);
  else tank.muzzleWorld(out);
  tank.gunDirection(_gun);
  const ahead = (out.x - eye.x) * _gun.x + (out.y - eye.y) * _gun.y + (out.z - eye.z) * _gun.z;
  const t = Math.max(0, range - ahead) / v;
  out.addScaledVector(_gun, v * t);
  out.y -= 0.5 * g * t * t;
  return out;
}

// The line of the help panel for a tank with such a sight, '' for the rest.
export function sightHelp(spec, byHand) {
  if (!spec || !opticFor(spec).views) return '';
  return `
      <span>In the sight: RMB (hold) — look closely · N — gun / MG scale${byHand ? ' · [ / ] — range' : ''}</span>`;
}

export function sightFor(battle) {
  return battle._sight || (battle._sight = new SightState(battle));
}

export class SightState {
  constructor(battle) {
    this.battle = battle;
    this.tank = null;
    this.eyepiece = null;  // the entry of OPTICS, when this tank has the new one
    this.up = false;       // the telescope is in use
    this.glass = 0;        // kind of the glass that is up now, 0 = none
    this.optic = null;     // ...and what a crew station says of its own
    this.cutFov = false;   // this frame's field of view is a cut, not a glide
    this.left = false;     // came out to the chase camera in this very frame
    this.close = false;    // the right button is held
    this.plate = 0;        // Strich the aiming marks hang down
    this.mg = false;       // the MG scale is in use
    this.set = { gun: SIGHT.gun.start, mg: SIGHT.mg.start }; // by hand
    this.range = SIGHT.gun.start; // the one the gun is laid with, m
    this.v = 773;
    this.g = GUN_G;
    this.ringTo = SIGHT.gun.start; // the range the plate is turned to
    this.ringT = 0;
    this.ringDeg = kwkAngle(SIGHT.gun.start);
    this.hold = 0;
    this.called = 0;       // m to what the crosshair rests on, 0 = sky
    this.onGround = false; // aimPoint lies 0.2 m over the ground
    this.lay = { point: new THREE.Vector3(), v: 773, g: GUN_G, mg: false };
    this.eye = new THREE.Vector3();
    this.tip = new THREE.Vector3(0, 0, 1);
    this.axis = new THREE.Vector3(0, 0, 1);
    this.exitEye = new THREE.Vector3();
    this.block = '';       // the seat whose closed vision block is up

    // the eye behind the eyepiece
    this.pos = new Float64Array(3);
    this.vel = new Float64Array(3);
    this.openT = 1;
    this.openFor = SIGHT.openTime;
    this.awayT = 1e9;
    this.flash = 0;
    this.dazzle = 0;
    this.push = new Float64Array(6); // the shot on its way to the head, 2 x xyz
    this.rock = { up: 0, side: 0, vUp: 0, vSide: 0 }; // Strich, Strich/s
    this.tipYaw = this.tipPitch = 0; // last frame's
    this.stuckT = 0;
    this.skipJolt = false;
    this.turn = 0;
    this.last = { pitch: 0, roll: 0, speed: 0, brake: 0 };
    this.sunT = 0;
    this.sunSeen = false;

    // the one object the optic pass and the HUD read
    this.state = {
      kind: 1, halfField: 12.5, ringDeg: 0, plate: 0,
      eye: { x: 0, y: 0, z: 0 },
      veil: SIGHT.veil, haze: SIGHT.haze, flash: 0, dazzle: 0, sun: null,
      text: { left: '', right: '', call: '' },
    };
    this.sun = { x: 0, y: 1, z: 0 };
    this._textKey = '';
    if (battle.opticState === undefined) battle.opticState = null;
    this._tapShake();
  }

  // Everything that would rattle the camera reaches the eye instead: the
  // battle's shake hears it first, whatever its slider says.
  _tapShake() {
    const shake = this.battle.shake;
    if (!shake || shake.__sight) return;
    shake.__sight = true;
    const add = shake.add;
    shake.add = (amp, dur, freq, age) => {
      this._jolt(amp);
      return add.call(shake, amp, dur, freq, age);
    };
  }

  // Range by hand is the realistic player's; a phone has no keys to spare.
  get automatic() {
    const b = this.battle;
    return !(b.realistic || b.simulator) || !!input.touchEngaged;
  }

  get viewYaw() {
    return yawOf(this.axis);
  }

  _take(tank) {
    const had = this.eyepiece;
    this._drop();
    this.tank = tank;
    const o = tank && tank.spec && !tank.spec.aa && tank.gunGroup ? opticFor(tank.spec) : null;
    this.eyepiece = o && o.views ? o : null;
    if (this.eyepiece) {
      this.battle.sniperStep = this.eyepiece.start || 0;
      this.set.gun = SIGHT.gun.start;
      this.set.mg = SIGHT.mg.start;
      this.mg = false;
      this.range = this.ringTo = SIGHT.gun.start;
      this.ringDeg = kwkAngle(this.ringTo);
      this._shell(0);
    } else if (had) this.battle.sniperStep = 0;
  }

  // Not in use any more, whatever the reason.
  _drop() {
    if (this.tank) this.tank.lay = null;
    if (!this.up) return;
    this.up = false;
    this.awayT = 0;
    this.close = false;
    const cam = this.battle.camera;
    if (cam && cam.up) cam.up.set(0, 1, 0);
  }

  _step() {
    const steps = opticSteps(this.tank.spec);
    const b = this.battle;
    b.sniperStep = clamp(b.sniperStep ?? this.eyepiece.start, 0, steps.length - 1);
    return steps[b.sniperStep];
  }

  get fov() {
    return this.close ? this.eyepiece.close : this._step().fov;
  }

  // The round in use, eased: a change of shell turns the gun, it does not kick
  // the picture.
  _shell(dt) {
    const p = this.tank;
    const s = p.spec.shells[p.shellType];
    const v = this.mg ? MG.v : (s && s.speed) || 773;
    const g = this.mg ? MG.g : GUN_G;
    const k = dt > 0 ? ease(dt, SIGHT.tauShell) : 1;
    this.v += (v - this.v) * k;
    this.g += (g - this.g) * k;
  }

  // Is the gun coming after the hand? A dead drive, a gunner out of his seat or
  // the gun at its stop leave it where it is, and then the range, the mark and
  // the round must belong to the ground under the tip, not to some other piece
  // the player asks for in vain. True = ask along the tip.
  _behind(dt) {
    const b = this.battle;
    const ty = yawOf(this.tip);
    const tp = pitchOf(this.tip);
    if (this.tank.effTraverse === 0) b.camYaw = ty; // no hand moves it sideways
    const c = Math.cos(tp);
    const x = wrapAngle(b.camYaw - ty) * c;
    const y = b.camPitch - tp;
    const off = Math.hypot(x, y);
    const came = off > 0 ? (wrapAngle(ty - this.tipYaw) * c * x + (tp - this.tipPitch) * y) / off : 0;
    this.tipYaw = ty;
    this.tipPitch = tp;
    if (off < SIGHT.stuckBy || came > SIGHT.stuckRate * dt) this.stuckT = 0;
    else this.stuckT += dt;
    return this.stuckT > SIGHT.stuck;
  }

  _tip() {
    gunSightOrigin(this.tank, this.eye);
    roundAt(this.tank, this.eye, this.range, this.v, this.g, this.mg, _p);
    this.tip.subVectors(_p, this.eye).normalize();
  }

  // ---- after crew.input(dt), before anything reads the mouse
  begin(crew) {
    const b = this.battle;
    if (b.player !== this.tank) this._take(b.player);
    this.left = false;
    if (!this.eyepiece) return false;
    if (input.pressed('ShiftLeft') || input.pressed('ShiftRight')) b.sniper = !b.sniper;
    if (b.sniper && !this.up) this._enter();
    else if (!b.sniper && this.up) this._leave(crew);
    return true;
  }

  // The point the crosshair rested on. (A point on the ground is kept a hand
  // above it for the gun's sake; the ray itself met the ground.)
  _target(out) {
    const p = this.tank;
    out.copy(p.aimPoint);
    if (!this.battle.aimTarget
      && Math.abs(out.y - 0.2 - terrainHeight(out.x, out.z)) < 0.02) out.y -= 0.2;
    return out;
  }

  // Frame 0 is already the sight, laid on what the outside view was laid on, so
  // this frame's mouse still counts and nothing under the crosshair moves.
  _enter() {
    const b = this.battle;
    const p = this.tank;
    this.up = true;
    this.close = false;
    this._open(this.awayT < 1 ? SIGHT.openAgain : SIGHT.openTime);
    gunSightOrigin(p, this.eye);
    const d = _dir.subVectors(this._target(_p), this.eye);
    const dist = d.length();
    if (dist > 1) {
      b.camYaw = yawOf(d);
      b.camPitch = pitchOf(d);
      if (this.automatic) {
        // (the plate stands there already: it has nothing to turn from)
        this.range = this.ringTo = clamp(dist, SIGHT.near, this.mg ? SIGHT.mg.max : SIGHT.far);
        this.ringT = 0;
        this.ringDeg = this._ringAt();
      }
    }
    this.stuckT = 0;
    this._shell(0);
    this._tip();
    b.fov = this.fov;
    this.cutFov = true;
  }

  _leave(crew) {
    const b = this.battle;
    const p = this.tank;
    this._drop();
    // to a seat in the tank: the turret keeps its lay, the picture is a cut (a
    // glide would start on a wall of the tank seen through the telescope's
    // narrow field, which is a black frame)
    if (crew.locked || (crew.station && (crew.station !== 'gunner' || crew.gunnerLook))) {
      this.cutFov = true;
      return;
    }
    this._target(_p);
    if (_p.distanceTo(p.position) > 6) {
      chaseAim(p, _p, b.camDist, _dir, this.exitEye);
      b.camYaw = yawOf(_dir);
      b.camPitch = pitchOf(_dir);
      this.left = true;
    }
    b.viewSpring?.reset(b.camYaw, b.camPitch);
  }

  rayFrom(origin) {
    return this.left ? origin.copy(this.exitEye) : origin;
  }

  // ---- the hands
  // The demanded direction follows the mouse, but not further ahead of the gun
  // than the lead: past it the picture stops with the hand instead of running
  // on after it. A lead that came about some other way (going in with the
  // turret behind, the hull turning under it) is left alone.
  steer(lo, hi) {
    const b = this.battle;
    const sens = 0.0022 * (b.fov / 60);
    const dx = input.mouseDX;
    const dy = input.mouseDY;
    if (dx === 0 && dy === 0) return;
    const ty = yawOf(this.tip);
    const tp = pitchOf(this.tip);
    const c = Math.cos(tp);
    const x0 = wrapAngle(b.camYaw - ty) * c;
    const y0 = b.camPitch - tp;
    let x = x0 - dx * sens * c;
    let y = clamp(b.camPitch - dy * sens, Math.min(lo, b.camPitch), Math.max(hi, b.camPitch)) - tp;
    const r = Math.hypot(x, y);
    const max = Math.max(this.automatic ? SIGHT.lead.arcade : SIGHT.lead.hand, Math.hypot(x0, y0));
    if (r > max) {
      x *= max / r;
      y *= max / r;
    }
    b.camYaw = wrapAngle(ty + x / c);
    b.camPitch = tp + y;
  }

  _keys(dt) {
    this.close = input.rightDown;
    if (input.pressed('KeyN')) {
      this.mg = !this.mg;
      this.ringT = SIGHT.ringWait; // the plate goes at once
    }
    const up = input.down('BracketRight');
    const down = input.down('BracketLeft');
    if (this.automatic) return;
    const lim = this.mg ? SIGHT.mg : SIGHT.gun;
    const key = this.mg ? 'mg' : 'gun';
    let n = (input.pressed('BracketRight') ? 1 : 0) - (input.pressed('BracketLeft') ? 1 : 0);
    if (n !== 0) this.hold = -SIGHT.hold;
    else if (up !== down) {
      this.hold += dt;
      while (this.hold >= 1 / SIGHT.rate) {
        this.hold -= 1 / SIGHT.rate;
        n += up ? 1 : -1;
      }
    }
    if (n !== 0) this.set[key] = clamp(this.set[key] + n * SIGHT.step, lim.min, lim.max);
  }

  // ---- range, ray, laying
  aim(dt) {
    const b = this.battle;
    const p = this.tank;
    this._keys(dt);
    this._shell(dt);
    this._tip();
    const behind = this._behind(dt);
    aimDir(b.camYaw, b.camPitch, _dir);
    const r = aimRay(b, p, this.eye, behind ? this.tip : _dir, p.aimPoint);
    b.aimTarget = r.target;
    b.aimDist = p.position.distanceTo(p.aimPoint);
    this.called = r.hit ? b.aimDist : 0;

    const auto = this.automatic;
    const top = this.mg ? SIGHT.mg.max : SIGHT.far;
    const want = auto
      ? clamp(r.hit ? r.dist : this.range, SIGHT.near, top)
      : this.mg ? this.set.mg : this.set.gun;
    // (on the logarithm: a step from 50 to 100 m counts like 500 to 1000)
    this.range *= Math.pow(want / this.range, ease(dt, SIGHT.tauRange));
    this._ring(dt, auto, auto ? this.range : want);

    this.lay.point.copy(this.eye).addScaledVector(_dir, this.range);
    this.lay.v = this.v;
    this.lay.g = this.g;
    this.lay.mg = this.mg;
    p.lay = this.lay;
    p.manualAim = false;
  }

  _ringAt() {
    return this.mg ? mgAngle(clamp(this.ringTo, 100, 1200)) : kwkAngle(this.ringTo);
  }

  // The plate is a heavy brass thing: it does not follow every tuft of grass.
  _ring(dt, auto, range) {
    if (!auto) this.ringTo = range;
    else if (Math.abs(range - this.ringTo) > Math.max(25, 0.04 * this.ringTo)) {
      this.ringT += dt;
      if (this.ringT >= SIGHT.ringWait) this.ringTo = range;
    } else this.ringT = 0;
    const deg = this._ringAt();
    this.ringDeg += (deg - this.ringDeg) * ease(dt, auto ? SIGHT.tauRing : SIGHT.tauHand);
  }

  // ---- the picture
  // First in updateCamera, behind crew.beginFrame(): which glass is at the
  // player's eye this frame, his gunner's own or one a crew station raises
  // (stationsFor(battle).optic). It must be known before a camera is placed, so
  // that the first frame is the glass and no compartment flashes up. A dead
  // tank, a spectator, a new vehicle or a sight switched off elsewhere leaves
  // nothing of it behind.
  check(crew) {
    const b = this.battle;
    const p = b.player;
    const alive = !!(p && p.alive !== false) && !b.spectate;
    let kind = 0;
    this.optic = null;
    this.block = '';
    if (alive && b.sniper && this.eyepiece && p === this.tank) kind = 1;
    else {
      if (this.up) this._drop();
      if (alive && crew && crew.viewing) this.optic = crew.optic || null;
      if (this.optic) kind = this.optic.kind;
      // closed down behind his glass block: the HUD steps back there as well
      else if (alive && crew && crew.viewing && !crew.hatch && this._ownGlass(p)) this.block = crew.station;
    }
    if (kind !== this.glass) {
      // (in and out of the gunner's: _enter and _leave say what is a cut)
      if (kind > 1) this._open(SIGHT.openTime);
      if (kind > 1 || (this.glass > 1 && !kind)) this.cutFov = true;
      this.glass = kind;
    }
    if (kind) {
      this.state.kind = kind;
      b.opticState = this.state;
    } else b.opticState = null;
  }

  _ownGlass(p) {
    return !!(p.spec && !p.spec.aa && opticFor(p.spec).views);
  }

  // The eye comes up to the glass.
  _open(time) {
    const p = this.battle.player;
    this.openFor = time;
    this.openT = 0;
    this.pos.fill(0);
    this.vel.fill(0);
    this.push.fill(0);
    this.rock.up = this.rock.side = this.rock.vUp = this.rock.vSide = 0;
    this.flash = this.dazzle = 0;
    this.last.pitch = p.pitchVel || 0;
    this.last.roll = p.rollVel || 0;
    this.last.speed = p.speed || 0;
    this.last.brake = 0;
    this.sunT = 0;
  }

  // The arcade player's axis is the tip itself, dead centre, with the horizon
  // level. Set by hand, the plate hangs lower by the range, as the
  // real one does, and the whole picture leans with the gun.
  camera(cam) {
    const b = this.battle;
    if (!this.eyepiece || b.player !== this.tank) return 0;
    if (!this.up) this._enter(); // switched on from elsewhere since begin()
    this._tip();
    this.axis.copy(this.tip);
    this.plate = 0;
    cam.up.set(0, 1, 0);
    if (!this.automatic) {
      this.plate = plateShift(this.range, this.v, this.g);
      _up.set(0, 1, 0).transformDirection(this.tank.gunGroup.matrixWorld);
      _right.crossVectors(this.tip, _up).normalize();
      _up.crossVectors(_right, this.tip);
      const a = this.plate * STRICH;
      this.axis.multiplyScalar(Math.cos(a)).addScaledVector(_up, Math.sin(a));
      cam.up.copy(_up);
    }
    // the hull rocks under the shot, and gun and sight with it. Only the picture:
    // the axis the compass and the next lay start from stays where it was
    _look.copy(this.axis);
    const k = this.rock;
    if (k.up !== 0 || k.side !== 0) {
      const m = this._move() * STRICH;
      _right.crossVectors(this.axis, cam.up).normalize();
      _up.crossVectors(_right, this.axis);
      _look.addScaledVector(_up, k.up * m).addScaledVector(_right, k.side * m);
    }
    cam.position.copy(this.eye);
    cam.lookAt(_look.add(this.eye));
    return this.fov;
  }

  // ---- the eye
  // The player's own gun: the tank jumps back under the man's brow. (The
  // battle's shake gets its share as well, for the moment he looks up.)
  shot() {
    if (!this.glass) return;
    this.skipJolt = true;
    if (this.glass === 1) {
      // the machine gun or a second round may fall into the last one's tail
      this.push[2] += SIGHT.shotBack;
      this.push[1] += SIGHT.shotUp;
      this.flash = SIGHT.flash;
      this.dazzle = 0.35;
      // up, and a little to a side that is never twice the same
      this.turn = (this.turn + 2.39996) % (Math.PI * 2);
      const w = Math.PI * 2 * SIGHT.kickHz * 1.83 * SIGHT.kick; // v0 for that top
      this.rock.vUp += w;
      this.rock.vSide += w * 0.35 * Math.cos(this.turn);
    } else this.vel[2] += SIGHT.shotBack * 0.6;
  }

  _jolt(amp) {
    if (this.skipJolt) {
      this.skipJolt = false;
      return;
    }
    if (!this.glass || !(amp > 0)) return;
    // no two in the same direction, and no dice: the golden angle round
    this.turn = (this.turn + 2.39996) % (Math.PI * 2);
    const v = Math.min(140, 150 * amp);
    this.vel[0] += Math.cos(this.turn) * v;
    this.vel[1] += Math.sin(this.turn) * v;
    this.vel[2] += v * 0.35;
  }

  // the player's SIGHT MOVEMENT: 0 a still eye, 1 as built, 2 twice that
  _move() {
    const m = this.battle.sightMove;
    return clamp(Number.isFinite(m) ? m : 1, 0, 2);
  }

  _spring(dt) {
    const p = this.battle.player;
    const st = this.last;
    const x = this.pos;
    const v = this.vel;
    // the sight goes with the hull, the head follows late
    const pitch = p.pitchVel || 0;
    const roll = p.rollVel || 0;
    const speed = p.speed || 0;
    // (a man braces himself: the head goes with the jerk of the brake and is
    // back at the glass while the tank still slows down)
    const slow = clamp(st.speed - speed, -1, 1) * Math.sign(st.speed || speed || 1);
    const lost = slow - st.brake * dt;
    if (dt > 0) st.brake += (slow / dt - st.brake) * ease(dt, SIGHT.brace);
    v[1] += (pitch - st.pitch) * SIGHT.pitchPush + lost * SIGHT.brakePush * 0.5;
    v[2] += Math.abs(pitch - st.pitch) * SIGHT.pitchPush * 0.6 + lost * SIGHT.brakePush;
    v[0] += (roll - st.roll) * SIGHT.rollPush;
    st.pitch = pitch;
    st.roll = roll;
    st.speed = speed;
    const w = Math.PI * 2 * SIGHT.hz;
    const n = Math.max(1, Math.ceil(Math.min(dt, 0.1) * 240));
    const h = Math.min(dt, 0.1) / n;
    const q = this.push;
    const f = 1 - Math.exp(-h / SIGHT.shotTau);
    for (let i = 0; i < n; i++) {
      for (let k = 0; k < 3; k++) {
        const a = q[k] * f;
        const d = q[k + 3] * f;
        q[k] -= a;
        q[k + 3] += a - d;
        v[k] += d;
        v[k] += (-w * w * x[k] - 2 * SIGHT.damp * w * v[k]) * h;
        x[k] += v[k] * h;
      }
    }
    const b = this.battle;
    const max = b.simulator ? SIGHT.limit.simulator : b.realistic ? SIGHT.limit.realistic : SIGHT.limit.arcade;
    const r = Math.hypot(x[0], x[1]);
    if (r > max) {
      // against the rubber: it stays there, it does not bounce
      x[0] *= max / r;
      x[1] *= max / r;
      const out = (v[0] * x[0] + v[1] * x[1]) / max;
      if (out > 0) {
        v[0] -= (out * x[0]) / max;
        v[1] -= (out * x[1]) / max;
      }
    }
    const c = this.rock;
    if (c.up !== 0 || c.side !== 0 || c.vUp !== 0 || c.vSide !== 0) {
      const wk = Math.PI * 2 * SIGHT.kickHz;
      for (let i = 0; i < n; i++) {
        c.vUp += (-wk * wk * c.up - 2 * SIGHT.kickDamp * wk * c.vUp) * h;
        c.up += c.vUp * h;
        c.vSide += (-wk * wk * c.side - 2 * SIGHT.kickDamp * wk * c.vSide) * h;
        c.side += c.vSide * h;
      }
      if (Math.hypot(c.up, c.side) < 0.02 && Math.hypot(c.vUp, c.vSide) < 0.5) c.up = c.side = c.vUp = c.vSide = 0;
    }
    const move = this._move();
    const u = clamp(this.openT / this.openFor, 0, 1);
    const eye = this.state.eye;
    eye.x = x[0] * move;
    eye.y = x[1] * move;
    eye.z = Math.max(0, x[2] * move) + SIGHT.open * Math.min(1, move) * (1 - u) * (1 - u);
    this.state.flash = this.flash;
    this.state.dazzle = this.dazzle > 0.01 ? this.dazzle : 0;
    // (after the picture: the first frame is the first of the opening)
    this.openT += dt;
    this.flash *= Math.exp(-dt / SIGHT.flashTau);
    this.dazzle *= Math.exp(-dt / SIGHT.dazzleTau);
  }

  // The sun's direction, or null when it stands behind a hill, a house or a
  // cloud. The land is asked a few times a second and only when it matters.
  _sunlight(dt, cam) {
    const pre = this.battle.preset;
    const d = pre && pre.sunDir;
    if (!d || !(d.y > 0) || pre.todKey === 'overcast' || (pre.weather && pre.weather.sunMul < 0.6)) return null;
    _sun.set(d.x, d.y, d.z).normalize();
    cam.getWorldDirection(_look);
    if (_look.dot(_sun) < 0.85) return null;
    this.sunT -= dt;
    if (this.sunT <= 0) {
      this.sunT = 0.12;
      this.sunSeen = groundAlong(cam.position, _sun, 900) === Infinity
        && !clipRayToScenery(cam.position, _look.copy(cam.position).addScaledVector(_sun, 900));
    }
    if (!this.sunSeen) return null;
    this.sun.x = _sun.x;
    this.sun.y = _sun.y;
    this.sun.z = _sun.z;
    return this.sun;
  }

  // Last in updateCamera: this frame's numbers into the state. Says whether a
  // glass is at the player's eye (then the shake leaves the camera alone).
  finish(dt, cam) {
    const s = this.state;
    this.awayT += dt;
    const kind = this.glass;
    if (!kind) return false;
    const own = kind === 1;
    s.halfField = own ? this.eyepiece.field / 2 : this.optic.halfField;
    s.ringDeg = own ? this.ringDeg : 0;
    s.plate = own ? this.plate : 0;
    this._spring(dt);
    s.sun = this._sunlight(dt, cam);
    this._text(kind);
    return true;
  }

  // What stands beside the glass. Rebuilt only when a figure changes.
  _text(kind) {
    const b = this.battle;
    const t = this.state.text;
    if (kind !== 1) {
      if (this._textKey === kind) return;
      this._textKey = kind;
      t.left = t.call = '';
      t.right = GLASS_LABEL[kind] || '';
      return;
    }
    const range = Math.round((this.automatic ? this.ringTo : this.mg ? this.set.mg : this.set.gun) / 10) * 10;
    const call = b.realistic && !b.simulator && this.called > 0 ? Math.round(this.called / 10) * 10 : 0;
    const shell = this.mg ? 'MG' : this.tank.shellType;
    if (this._textKey !== 1 || this._r !== range || this._c !== call || this._s !== shell) {
      this._textKey = 1;
      this._r = range;
      this._c = call;
      this._s = shell;
      t.left = `${shell} · ${range} m`;
      t.call = call ? `Commander: ${call} m` : '';
      t.right = this._step().label;
    }
  }

  // Behind a vision block: the driver's speed, the others' round in the breech.
  _blockText(seat) {
    const p = this.battle.player;
    const t = this.state.text;
    const kmh = Math.round(Math.abs(p.speed || 0) * 3.6);
    const n = p.ammo ? p.ammo[p.shellType] : 0;
    const key = seat === 'driver' ? `${kmh}k` : seat === 'radio' ? -1 : `${p.shellType}${n}`;
    if (this._textKey === key) return;
    this._textKey = key;
    t.left = seat === 'driver' ? `${kmh} km/h` : seat === 'radio' ? '' : `${p.shellType} · ${n} left`;
    t.right = t.call = '';
  }

  // ---- the HUD's part. True: a glass is up, the old scope, its marks and the
  // gun marker stay away.
  hud(hud) {
    const b = this.battle;
    const s = this.glass ? this.state : null;
    if (typeof hud.setGlass !== 'function') return !!s;
    const seat = s ? '' : this.block;
    if (seat) this._blockText(seat);
    hud.setGlass(s, b.camera.fov, !!b.opticDrawn, seat, this.state.text);
    return !!s;
  }
}
