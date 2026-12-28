// Runs inside the page: the old game builds its Bocage map and its T-34, and hands
// them over as plain numbers. world.mjs starts it, world_glb.py turns it into files.
import * as THREE from 'three';
import { setTerrainSeed, terrainHeight, terrainSkirtHeight, terrainFeatures, terrainSlope, roadDistanceAt, buildTerrain, WORLD_SIZE } from '/src/world/terrain.js';
import { composePreset, setActivePreset } from '/src/world/presets.js';
import { landUseFor } from '/src/world/landuse.js';
import { setupEnvironment, allProps, clearKeepOuts } from '/src/world/scenery.js';
import { buildingKit } from '/src/world/buildings.js';
import { buildTankMesh, TANK_SPECS, mgMountsFor } from '/src/vehicles/tanks.js';
import { MG_TYPES } from '/src/combat/bullets.js';

const b64 = (a) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); };
const f32 = (a) => b64(a instanceof Float32Array ? a : Float32Array.from(a));
function geo(g, extra = {}) {
  const o = { n: g.attributes.position.count, extra };
  const names = { position: 'pos', normal: 'nor', uv: 'uv', color: 'col', aBelt: 'belt', aSpin: 'spin', aZone: 'zone', aMkUv: 'mkuv' };
  if (!g.attributes.normal) g.computeVertexNormals();
  for (const k of Object.keys(names)) {
    const a = g.attributes[k];
    if (!a) continue;
    const v = new Float32Array(a.count * a.itemSize);
    for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) v[i * a.itemSize + c] = a.getComponent(i, c);
    o[names[k]] = f32(v); o[`${names[k]}N`] = a.itemSize;
  }
  const m = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: o.n }, (_, i) => i);
  o.ix = b64(m);
  return o;
}

export function world(seed) {
  setTerrainSeed(seed[0], seed[1]);
  let s = 1; Math.random = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  const preset = composePreset('meadow', 'noon', 'clear');
  setActivePreset(preset);
  const feat = terrainFeatures();
  const scene = new THREE.Scene();
  scene.add(buildTerrain(WORLD_SIZE, 130, preset));
  clearKeepOuts();
  setupEnvironment(scene, { preset });
  const lu = landUseFor(feat, preset, { terrainHeight, terrainSlope, roadDistanceAt });
  const out = { seed, files: {}, geo: {} };
  // ground: one metre over 1024 m, then 16 m out to 4 km
  const N = 1025; const H = new Float32Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) H[j * N + i] = terrainHeight(i - 512, j - 512);
  out.files['height.f32'] = b64(H);
  const M = 513; const F = new Float32Array(M * M);
  for (let j = 0; j < M; j++) for (let i = 0; i < M; i++) { const x = (i - 256) * 16; const z = (j - 256) * 16; F[j * M + i] = Math.max(Math.abs(x), Math.abs(z)) < 512 ? terrainHeight(x, z) : terrainSkirtHeight(x, z); }
  out.files['far.f32'] = b64(F);
  // what grows and lies where, half a metre a point
  const P = 2048; const A = new Uint8Array(P * P * 4); const B = new Uint8Array(P * P * 4);
  const cl = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
  const st = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  const q = { x: 0, y: 0, z: 0, w: 0 };
  for (let j = 0; j < P; j++) for (let i = 0; i < P; i++) {
    const x = (i + 0.5) / 2 - 512; const z = (j + 0.5) / 2 - 512; const k = (j * P + i) * 4;
    const h = terrainHeight(x, z); const g = terrainSlope(x, z);
    const town = 1 - st(0.45, 0.8, Math.hypot(x - feat.town.x, z - feat.town.z) / feat.town.radius);
    const wet = st(-4.5, -8.5, h) * (1 - st(0.07, 0.14, g));
    A[k] = cl(Math.max(st(0.34, 0.6, g) * 0.8, wet * 0.4, town * 0.45));
    A[k + 1] = cl(st(0.42, 0.75, g));
    A[k + 2] = cl(Math.min(1, roadDistanceAt(x, z) / 16));
    A[k + 3] = cl(lu.woodAt(x, z));
    const p = lu.parcelAt(x, z, q) || q;
    const crop = p.crop ?? p.y; const edge = p.edgeDist ?? p.z; const ang = p.rowAngle ?? p.w; const hash = p.hash ?? p.x;
    B[k] = Math.round(crop) * 40; B[k + 1] = cl(Math.min(1, edge / 10));
    B[k + 2] = cl((((ang % Math.PI) + Math.PI) % Math.PI) / Math.PI); B[k + 3] = cl(hash);
  }
  out.files['ground_a.rgba'] = b64(A); out.files['ground_b.rgba'] = b64(B);
  // everything that stands on it
  out.scene = [];
  scene.traverse((o) => { if (o.isMesh) out.scene.push([o.name, o.isInstancedMesh ? 'inst' : o.isBatchedMesh ? 'batch' : 'mesh', o.count ?? 0, o.geometry.attributes.position?.count ?? 0]); });
  const inst = (o) => ({ m: f32(o.instanceMatrix.array.slice(0, o.count * 16)), c: o.instanceColor ? f32(o.instanceColor.array.slice(0, o.count * 3)) : null, n: o.count });
  out.inst = {};
  scene.traverse((o) => { if (o.isInstancedMesh && o.name) { let n = o.name; while (out.inst[n]) n += '+'; out.inst[n] = inst(o); out.geo[n] = geo(o.geometry); } });
  for (const n of ['hedge-banks', 'wires', 'poles']) { const o = scene.getObjectByName(n); if (o && o.isMesh && !o.isInstancedMesh) out.geo[n] = geo(o.geometry); }
  out.props = allProps().filter((p) => p.kind !== 'hedge').map((p) => ({ kind: p.kind, species: p.species, role: p.role, x: +p.x.toFixed(3), y: +p.y.toFixed(3), z: +p.z.toFixed(3), r: +p.r.toFixed(2), h: +p.h.toFixed(2), arch: p.archetype, yaw: p.building ? p.building.yaw : (p.slots && p.slots[0] ? 2 * Math.atan2(p.slots[0].qy || 0, p.slots[0].qw ?? 1) : 0), s: p.building ? p.building.s : 1, tint: p.slots && p.building ? p.slots.map((t) => { const c = new THREE.Color(); t.mesh.getColorAt(t.index, c); return c.toArray(); }) : undefined }));
  const kit = buildingKit(preset.architecture, 'high');
  for (const k of new Set(out.props.filter((p) => p.arch).map((p) => p.arch))) {
    const a = kit.archetypes.find((t) => t.key === k);
    for (const part of ['walls', 'roof', 'trim']) out.geo[`house:${k}:${part}`] = geo(a.parts[part], { w: a.w, d: a.d, h: a.h });
    out.geo[`house:${k}:ruin`] = geo(a.ruin.walls); out.geo[`house:${k}:rubble`] = geo(a.ruin.rubble);
  }
  out.pic = {};
  const cv = (t) => t && t.image && t.image.toDataURL ? t.image.toDataURL('image/png').split(',')[1] : null;
  out.pic.trim_c = cv(kit.materials.trim.map); out.pic.trim_n = cv(kit.materials.trim.normalMap); out.pic.trim_r = cv(kit.materials.trim.roughnessMap);
  out.features = JSON.parse(JSON.stringify(feat));
  out.orchards = lu.orchards && lu.orchards.length; out.woods = JSON.parse(JSON.stringify(lu.woods || []));
  return out;
}

export function tank(key) {
  const spec = TANK_SPECS[key];
  const t = buildTankMesh(spec);
  const out = { spec: JSON.parse(JSON.stringify(spec)), geo: {}, at: {} };
  t.group.updateMatrixWorld(true);
  out.at.turret = t.turretGroup.position.toArray(); out.at.gun = t.gunGroup.position.toArray(); out.at.muzzle = t.muzzle.position.toArray();
  out.hullBox = [t.hullBox.min.toArray(), t.hullBox.max.toArray()]; out.turretBox = [t.turretBox.min.toArray(), t.turretBox.max.toArray()];
  const frame = (o) => { for (let p = o.parent; p; p = p.parent) { if (p === t.gunGroup.userData.recoilGroup) return 'recoil'; if (p === t.gunGroup) return 'gun'; if (p === t.turretGroup) return 'turret'; if (p === t.group) return 'hull'; } return '?'; };
  let i = 0;
  t.group.traverse((o) => {
    if (!o.isMesh || o.name === 'contactShadow' || o.name === 'shadowProxy') return;
    const g = o.geometry.clone(); g.morphAttributes = {};
    g.applyMatrix4(new THREE.Matrix4().compose(o.position, o.quaternion, o.scale));
    const m = o.material;
    out.geo[`${frame(o)}_${o.name || i}_${i++}`] = geo(g, { frame: frame(o), name: o.name, mat: m.name, color: m.color ? m.color.toArray() : null, rough: m.roughness, metal: m.metalness, flat: !!m.flatShading });
  });
  return out;
}
export async function tankPath(key) {
  const { beltPath } = await import('/src/vehicles/tanks.js');
  const p = beltPath(TANK_SPECS[key].chassis);
  return { data: f32(p.data), perim: p.perim, samples: p.samples };
}

// The numbers the fight runs on: one row per tank, nothing of the look.
export function specs(keys) {
  const out = { mg: MG_TYPES };
  for (const k of keys) {
    const t = tank(k); const m = mgMountsFor(TANK_SPECS[k]);
    const { markings, desc, price, color, scheme, shape, hullDraw, gunDraw, ...spec } = t.spec;
    out[k] = { ...spec, at: t.at, hullBox: t.hullBox, turretBox: t.turretBox, mgMounts: m };
  }
  return out;
}
