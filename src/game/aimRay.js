// What the player's aim meets, shared by the battles.
//
// marchToGround is the combined battle's old march, unchanged, moved here.
// aimRay is the ray of the telescope with a real eyepiece (interior/
// sightState.js): it asks the scenery first, then the ground, and only then for
// tanks, and only as far as that. The old order (tanks before the ground) finds
// a hull through a hill, and a sight that sets its own range would then read
// the distance to an enemy nobody can see.
import * as THREE from 'three';
import { terrainHeight } from '../world/terrain.js';
import { intersectTanks, clipRayToScenery } from '../combat/ballistics.js';
import { smoothMax } from './planeCamera.js';

// No hill the terrain builds reaches this high: a ray above it and climbing
// meets nothing.
const TERRAIN_CEILING = 160;

export const AIM_REACH = 1400; // m, the diagonal of the battle area and more

const _end = new THREE.Vector3();
const _ground = new THREE.Vector3();
const _v = new THREE.Vector3();

// Where the aim ray meets the ground. A coarse march brackets the crossing
// and a short bisection closes on it, which costs roughly a fifth of the
// samples the old fixed 240-step walk spent for the same accuracy - and
// terrainHeight is eight transcendentals plus a road sweep a time.
export function marchToGround(origin, dir, maxDist, out) {
  // climbing away from the map above every hill it can build: nothing there
  if (dir.y >= 0 && origin.y > TERRAIN_CEILING) return false;
  if (origin.y <= terrainHeight(origin.x, origin.z)) {
    out.set(origin.x, origin.y + 0.2, origin.z);
    return true;
  }
  const COARSE = 40;
  const step = maxDist / COARSE;
  let prevT = 0;
  for (let i = 1; i <= COARSE; i++) {
    const t = i * step;
    const x = origin.x + dir.x * t;
    const y = origin.y + dir.y * t;
    const z = origin.z + dir.z * t;
    if (y > terrainHeight(x, z)) {
      prevT = t;
      continue;
    }
    // six halvings take the 35 m bracket under a metre, finer than the
    // crosshair can resolve at any range this ray covers
    let lo = prevT;
    let hi = t;
    for (let k = 0; k < 6; k++) {
      const mid = (lo + hi) * 0.5;
      const mx = origin.x + dir.x * mid;
      const my = origin.y + dir.y * mid;
      const mz = origin.z + dir.z * mid;
      if (my <= terrainHeight(mx, mz)) hi = mid;
      else lo = mid;
    }
    const hx = origin.x + dir.x * hi;
    const hz = origin.z + dir.z * hi;
    out.set(hx, terrainHeight(hx, hz) + 0.2, hz);
    return true;
  }
  return false;
}

// Distance along the ray to the ground, or Infinity. The same question asked
// closely: from the height of a sight the ray skims the land, and a crest it
// clips can be a few metres deep, which a 35 m step walks over. The stride
// follows the clearance instead (no slope here is steeper than the stride
// assumes), so it is short only where the ground is near.
export function groundAlong(origin, dir, maxDist) {
  if (dir.y >= 0 && origin.y > TERRAIN_CEILING) return Infinity;
  let gap = origin.y - terrainHeight(origin.x, origin.z);
  if (gap <= 0) return 0;
  let t = 0;
  while (t < maxDist) {
    const next = Math.min(maxDist, t + Math.min(35, Math.max(2.5 + t * 0.004, gap * 1.2)));
    const g = origin.y + dir.y * next - terrainHeight(origin.x + dir.x * next, origin.z + dir.z * next);
    if (g > 0) {
      t = next;
      gap = g;
      continue;
    }
    let lo = t;
    let hi = next;
    while (hi - lo > 0.02) {
      const mid = (lo + hi) * 0.5;
      if (origin.y + dir.y * mid <= terrainHeight(origin.x + dir.x * mid, origin.z + dir.z * mid)) hi = mid;
      else lo = mid;
    }
    return hi;
  }
  return Infinity;
}

// ...and the point there, as the battles want it (0.2 m over the ground). The
// outside view of a tank with an eyepiece asks this way too, so that both views
// rest on the same point and changing between them moves nothing.
export function groundPoint(origin, dir, maxDist, out) {
  const t = groundAlong(origin, dir, maxDist);
  if (t === Infinity) return false;
  out.copy(origin).addScaledVector(dir, t);
  out.y = terrainHeight(out.x, out.z) + 0.2;
  return true;
}

// One record, refilled per call.
const res = { hit: false, ground: false, dist: 0, target: null };

/**
 * The line of a telescope from its own window. Scenery, then ground, then the
 * tanks this side of both, then smoke. `point` gets what the crosshair rests
 * on (on the ground 0.2 m above it, as the battles always had it).
 * Returns { hit, ground, dist, target }: hit is false when the ray ends in the
 * sky, target is an intersectTanks record or null.
 */
export function aimRay(battle, own, origin, dir, point) {
  _end.copy(origin).addScaledVector(dir, AIM_REACH);
  res.hit = !!clipRayToScenery(origin, _end);
  res.ground = false;
  res.dist = origin.distanceTo(_end);
  const g = groundAlong(origin, dir, res.dist);
  if (g < res.dist) {
    res.hit = res.ground = true;
    res.dist = g;
    _end.copy(origin).addScaledVector(dir, g);
  }
  let target = intersectTanks(battle.tanks, origin, _end, own);
  // a hull inside a smoke screen is not under the crosshair either
  if (target && battle.smokeVeils(origin, target.hit.point)) target = null;
  res.target = target;
  if (target) {
    res.hit = true;
    res.ground = false;
    point.copy(target.hit.point);
    res.dist = origin.distanceTo(point);
  } else {
    point.copy(_end);
    if (res.ground) point.y = terrainHeight(_end.x, _end.z) + 0.2;
  }
  return res;
}

// The chase camera's place for a view direction: behind and above the hull,
// lifted off the ground it would sink into. The battles place the camera so;
// here it answers where it is about to be.
export function chaseEye(tank, dir, dist, out) {
  const p = tank.position;
  out.set(p.x, p.y + 3.2, p.z).addScaledVector(dir, -dist);
  out.y = smoothMax(out.y, terrainHeight(out.x, out.z) + 1.4, 1.2);
  return out;
}

// The view direction from which the chase camera's own ray meets `target`:
// its place hangs on the direction, so it is closed in on. Leaves the eye in
// `eye` and returns the direction in `dir`.
export function chaseAim(tank, target, dist, dir, eye) {
  dir.subVectors(target, _v.set(tank.position.x, tank.position.y + 3.2, tank.position.z));
  if (!(dir.lengthSq() > 1)) dir.set(0, 0, 1);
  dir.normalize();
  for (let i = 0; i < 24; i++) {
    chaseEye(tank, dir, dist, eye);
    _ground.subVectors(target, eye).normalize();
    const off = _ground.distanceToSquared(dir);
    dir.copy(_ground);
    if (off < 1e-12) break;
  }
  chaseEye(tank, dir, dist, eye);
  return dir;
}
