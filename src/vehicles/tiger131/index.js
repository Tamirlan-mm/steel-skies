// Tiger 131 in the game: everything behind gate.js.
//
// ONE OWNER. This file alone decides what of the model is on a graphics card.
// There are two renderers, the battle's and the hangar stage's, and each gets a
// VIEW: its own textures, materials, buffers and rigs over one shared pack in
// main memory. A view goes through
//
//   waiting    the pack is still downloading or being unpacked
//   uploading  atlases, buffers and programs go to the card; nothing is shown
//   ready      rigs may be put on tanks
//   (gone)     everything given back; whoever still works for it stops
//
// and the pack behind them: idle > fetching > decoded. A file that does not come
// is no error: the old Tiger (or the stand-in for one inside set) stays until it
// does, and it is asked for again. Any other error anywhere ends in gate.js
// failTiger(), which calls rollback() here: the old Tiger is back on every tank
// and stays for the session.
//
// Nothing changes on screen while a view is being prepared. The swap is a flip
// of visible flags (rig.show) at one moment of battle.update (tickBattle), or
// between two frames of the hangar; it is never made from inside a frame that
// is being drawn, except to go BACK to the old model.
//
// A battle may be running while all this goes on (the files came late, a tank
// spawns). Then a frame gets one piece of it at a time, small enough to go
// unnoticed: some rows of a picture, one buffer, one program, one rig. Programs
// are given to the browser's own compiler and asked for only when it says they
// are done, and the card is not asked anything that makes it stop and answer.
import * as THREE from 'three';
import { assetsEnabled } from '../../core/assets.js';
import { sunCaster } from '../../world/scenery.js';
import { sightHidesOwnTank, stationHidesOwnTurret } from '../interior/sight.js';
import { wreckMaterial } from '../tankEntity.js';
import { failTiger, isTiger, tigerGtao, tigerFailure } from './gate.js';
import {
  fetchPack, loadInside, packView, emptyTextures, uploadSet, uploadGrain, disposeTextures, decoderKind, INSIDE_SETS,
} from './pack.js';
import { createMaterials, probeFromHDR, TankShadow } from './materials.js';
import { TigerRig, disposeRigPack, proxiesOf } from './rig.js';
import { insideOf } from './inside.js';

// ---- levels of detail, by the tank's height in the picture (pixels) ----
const TANK_H = 3.0;       // m, ground to cupola
const FULL_H = 420;       // the whole mesh from here up
const MID_H = 110;        // the middle one from here up, the light one below
const OLD_H = 32;         // the old Tiger below: a tenth of the light one's triangles
const HOLD = 1.15;        // a level is kept until 15 % past its limit
const MAX_FULL = 2;       // whole meshes at once, the player's own among them
const LEVEL_EVERY = 0.25; // s between looks at the distances
const SHADOWS = 2;        // tanks with a shadow map of their own
const SLICE_MS = 3;       // of a drawn frame that preparing may take
const FEED_BYTES = 1.5 * 1024 * 1024; // of buffers a frame
const SETTLE_MS = 1500;   // frames after a swap say nothing about the machine
const AGAIN = [4000, 60000]; // ms before a file is asked for again: twice as long each time
const REHEARSAL = 29;     // a layer nothing else in the game uses
const FILES_WAIT = 12000; // ms the loading screen waits for the files of the player's own Tiger

const views = { battle: null, stage: null };
const packs = new Map();  // size -> { promise, pack }
let lastFailure = '';

const now = () => performance.now();
const safe = (fn) => {
  try {
    return fn();
  } catch (e) {
    return undefined;
  }
};

// ---------------------------------------------------------------------------
// the pack in main memory
// ---------------------------------------------------------------------------
function loadPack(size) {
  let p = packs.get(size);
  if (!p) {
    if (!assetsEnabled()) return Promise.reject(new Error('photo assets are switched off'));
    p = { pack: null, promise: null };
    packs.set(size, p);
    p.promise = fetchPack(size).then((pack) => {
      p.pack = pack;
      return pack;
    });
    p.promise.catch(() => { if (packs.get(size) === p) packs.delete(size); });
  }
  return p.promise;
}
const packInHand = (size) => packs.get(size)?.pack || null;

// ---- files that did not come
let lacking = ''; // the last one, for the console and report()
function noteMissing(e) {
  if (lacking !== e.message) console.info(`[tiger131] not here yet, the old one stands in: ${e.message}`);
  lacking = e.message;
}
// Until it is time to ask again, or someone has a reason to think it may have
// changed (v.nudge). A file the host says it has none of waits for that alone.
function pauseFor(v, ms) {
  return new Promise((r) => {
    let t = 0;
    v.nudge = () => {
      clearTimeout(t);
      v.nudge = null;
      r();
    };
    if (ms < Infinity) t = setTimeout(v.nudge, ms);
  });
}
const nudge = (v) => { if (v && v.nudge) v.nudge(); };
if (typeof addEventListener === 'function') {
  addEventListener('online', () => {
    nudge(views.battle);
    nudge(views.stage);
  });
}
// The pack for a view, however long it takes; null when the view has gone.
async function patientPack(v) {
  for (let ms = AGAIN[0]; !v.gone; ms = Math.min(ms * 2, AGAIN[1])) {
    try {
      return await loadPack(v.asked);
    } catch (e) {
      if (!e || !e.missing) throw e;
      noteMissing(e);
      if (!v.gone) await pauseFor(v, e.final ? Infinity : ms);
    }
  }
  return null;
}

const insideNames = (pack) => INSIDE_SETS.filter((n) => pack.inside.includes(n));
const insideDone = new Set(); // '<size>/<set>' in memory
async function fetchInside(pack, name) {
  await loadInside(pack, [name]);
  insideDone.add(`${pack.size}/${name}`);
}

// gate.js prefetchTiger: the outside, then, unhurried, the inside
export async function fetchAhead(size) {
  const pack = await loadPack(size);
  (async () => {
    for (const n of insideNames(pack)) await fetchInside(pack, n);
  })().catch(() => { /* asked for again by the battle that needs it */ });
  return true;
}

// ---------------------------------------------------------------------------
// a view
// ---------------------------------------------------------------------------
function openView(kind, owner, renderer, scene, camera, asked) {
  watchContext(renderer);
  const v = {
    kind, owner, renderer, scene, camera,
    asked,                 // the size wanted; pack.size is what there is
    state: 'waiting',
    gone: false,
    toScreen: false,       // drawn straight to the canvas (no post chain)
    told: false,           // ...and that is known, not guessed
    hold: null,            // true while nobody draws: upload whole pictures
    base: null,            // the pack in main memory
    pack: null,            // packView: this renderer's geometries
    tex: null,             // Map set -> { c, n, o, l }
    grain: null,
    mats: null,
    probes: [],            // render targets: what the inside reflects
    probe: null,           // the rig the programs are tried on
    rt: null,
    shadows: [],           // TankShadow, one per slot
    shadowOf: [],          // the rig in each slot
    stamp: 1,              // battle: update count; the shadow maps follow it
    shadowStamp: 0,
    entries: new Map(),    // tank -> entry (battle)
    stageRig: null,        // { rig, e, built, root, drop } (hangar)
    maxFull: MAX_FULL,
    levelT: 0,
    sliceT: 0,
    live: false,
    expect: false,         // battle: there is a Tiger on the field
    lookKey: '',           // what the levels were last picked for
    insideJobs: null,      // Map set -> Promise
    insideUp: new Set(),   // inside sets on the card
    busy: 0,               // uploads and compiles under way
    quiet: 0,              // until this time a slow frame is ours
    job: null,
    feed: null,            // scene and material that carry buffers to the card
    nudge: null,           // ends the wait for a file that did not come
    prevHook: null,
    hook: null,
  };
  hookScene(v);
  v.job = build(v).catch((e) => {
    if (!v.gone) failTiger(e);
    return false;
  });
  return v;
}

const drawingNobody = (v) => !!v.hold && !!safe(v.hold);

function uploadOptions(v) {
  return { bands: () => !drawingNobody(v), stillWanted: () => !v.gone };
}

// The next frame, or the next task while nobody draws.
function beat(v) {
  return new Promise((r) => {
    if (drawingNobody(v) || typeof requestAnimationFrame !== 'function') {
      setTimeout(() => {
        v.sliceT = now();
        r();
      }, 0);
      return;
    }
    let t = 0;
    const go = () => {
      if (t < 0) return;
      clearTimeout(t);
      t = -1;
      v.sliceT = now();
      r();
    };
    t = setTimeout(go, 250); // a hidden tab
    requestAnimationFrame(go);
  });
}
// Between two pieces of work: goes straight on until the slice is used up.
function step(v) {
  return now() - v.sliceT < (drawingNobody(v) ? 12 : SLICE_MS) ? Promise.resolve() : beat(v);
}

async function build(v) {
  const pack = await patientPack(v);
  if (!pack || v.gone) return false;
  v.state = 'uploading';
  v.busy++;
  try {
    const r = v.renderer;
    v.base = pack;
    v.pack = packView(pack);
    v.tex = new Map();
    // the inside materials are built with the rest, on textures that are still
    // empty; buildInside() fills them if this view ever needs them
    for (const s of v.pack.sets.values()) v.tex.set(s.name, emptyTextures(s, r));
    for (const n of pack.outside) {
      if (!(await uploadSet(pack, n, r, { ...uploadOptions(v), into: v.tex.get(n) }))) return false;
    }
    const grain = await uploadGrain(pack, r, uploadOptions(v));
    if (v.gone) {
      disposeTextures(grain);
      return false;
    }
    v.grain = grain;
    v.pack.grain = grain;
    v.mats = createMaterials(v.pack, v.tex, { kind: v.kind, gtao: v.kind === 'battle' && tigerGtao(), grain });
    v.mats.setSkyShare(skyShare(v));
    if (v.kind === 'stage') v.mats.setStageLight(...stageLight(v));
    await rehearse(v);
    if (v.gone) return false;
    checkCard(v);
    await readyRigs(v);
    if (v.gone) return false;
    v.state = 'ready';
    v.quiet = now() + SETTLE_MS;
    return true;
  } finally {
    v.busy--;
  }
}

// The card said it ran out: better the old Tiger than a lost context. Asked behind
// the loading screen alone: the answer waits for everything the card has to do.
function checkCard(v) {
  if (!drawingNobody(v)) return;
  const gl = v.renderer.getContext();
  if (gl.isContextLost()) return;
  for (let i = 0; i < 6; i++) {
    const e = gl.getError();
    if (e === gl.NO_ERROR) return;
    if (e === gl.OUT_OF_MEMORY) throw new Error('the card is out of memory');
  }
}

// ---------------------------------------------------------------------------
// the inside sets (the player's own Tiger, in battle only)
// ---------------------------------------------------------------------------
// One whose files do not come is left out and asked for again: inside.js draws a
// stand-in in its place, and the outside is no worse for it.
function buildInside(v) {
  if (v.insideJobs) return;
  v.insideJobs = new Map();
  const out = []; // names left out
  let final = true;
  const one = async (n) => {
    try {
      await oneInside(v, n);
    } catch (e) {
      if (!e || !e.missing) throw e;
      noteMissing(e);
      final = final && !!e.final;
      out.push(n);
    }
  };
  let line = Promise.resolve();
  for (const n of insideNames(v.base)) {
    line = line.then(() => one(n));
    v.insideJobs.set(n, line);
  }
  line.then(async () => {
    for (let ms = AGAIN[0]; out.length && !v.gone; ms = Math.min(ms * 2, AGAIN[1])) {
      await pauseFor(v, final ? Infinity : ms);
      final = true;
      for (const n of out.splice(0)) if (!v.gone) await one(n);
    }
  }).catch((e) => { if (!v.gone) failTiger(e); });
}

async function oneInside(v, name) {
  if (v.gone) return;
  await fetchInside(v.base, name);
  if (v.gone) return;
  v.busy++;
  try {
    if (!(await uploadSet(v.base, name, v.renderer, { ...uploadOptions(v), into: v.tex.get(name) }))) return;
    v.mats.setLight(name, !!v.tex.get(name).l && !v.tex.get(name).l.userData.none);
    await makeProbe(v, name);
    if (v.gone) return;
    const set = v.pack.refresh(name);
    await feed(v, set.groups.map((g) => g.geometry));
    if (v.gone) return;
    // its programs, on throw-away meshes: one as a part, one as many
    const root = new THREE.Group();
    const seat = v.mats.inside.get(name);
    for (const many of [false, true]) {
      const g = set.groups.find((q) => !!q.layout === many);
      if (!g) continue;
      const o = many ? new THREE.InstancedMesh(g.geometry, seat, g.layout.length / 16) : new THREE.Mesh(g.geometry, seat);
      if (many) o.instanceMatrix.array.set(g.layout);
      root.add(o);
    }
    try {
      await tryOut(v, root, root.children.slice());
    } finally {
      for (const o of root.children) if (o.isInstancedMesh) o.dispose();
    }
    if (v.gone) return;
    checkCard(v);
    v.insideUp.add(name);
    v.quiet = now() + SETTLE_MS;
  } finally {
    v.busy--;
  }
}
// The reflections of the compartment a set belongs to, made once per view.
async function makeProbe(v, name) {
  const p = v.base.sets.get(name).probe;
  const file = p && v.base.probes.get(p);
  if (!file || v.probes.some((q) => q.name === p) || typeof v.mats.setProbe !== 'function') return;
  const target = await probeFromHDR(v.renderer, file.bytes, () => beat(v), () => !v.gone);
  if (!target) return;
  if (v.gone) {
    target.dispose();
    return;
  }
  v.probes.push({ name: p, target });
  v.mats.setProbe(p, target);
}

// ---------------------------------------------------------------------------
// the rehearsal: programs and buffers before anything is shown
// ---------------------------------------------------------------------------
// Buffers go up by themselves, a little per frame; then a rig on bare nodes is
// compiled against the real scene (lights, fog, environment) and one mesh of
// every material is drawn into a few pixels. A material that does not work fails
// here, unseen, instead of on the player's tank. The burnt twins, the shadow maps
// and what draws them come with it: nothing is left for the moment of a kill.
async function rehearse(v) {
  const { pack } = v;
  await beat(v);
  proxiesOf(pack);
  for (const m of [pack.sets, pack.mid, pack.low]) {
    const list = [];
    for (const s of m.values()) if (!s.light) for (const g of s.groups) list.push(g.geometry);
    await feed(v, list);
    if (v.gone) return;
  }
  const stub = {
    group: new THREE.Group(), turretGroup: new THREE.Group(), gunGroup: new THREE.Group(), recoilGroup: new THREE.Group(),
    alive: true, recoilZ: 0,
  };
  stub.group.add(stub.turretGroup);
  stub.turretGroup.add(stub.gunGroup);
  stub.gunGroup.add(stub.recoilGroup);
  stub.gunGroup.userData.recoilGroup = stub.recoilGroup;
  stub.turretGroup.position.set(0, 1.78, 0.2);
  stub.gunGroup.position.set(0, 0.425, 1.18);
  const rig = new TigerRig(stub, v.pack, v.mats);
  v.probe = rig;
  try {
    await beat(v);
    if (v.gone) return;
    if (rig.show('full') !== 'full') throw new Error('the outside sets make no model');
    rig.tick(0, stub);
    // the shadow maps, each with a first shadow of one small part: from here on
    // the shadow sampler of the materials has a depth texture on it (a draw
    // without one is thrown away)
    const all = rig.meshes;
    const size = (o) => o.geometry.index.count;
    const least = (list) => list.reduce((a, o) => (!a || size(o) < size(a) ? o : a), null);
    const small = [least(all.filter((o) => !o.isInstancedMesh)), least(all.filter((o) => o.isInstancedMesh))].filter(Boolean);
    for (let i = v.kind === 'stage' ? 0 : SHADOWS - 1; i >= 0; i--) {
      await beat(v);
      if (v.gone) return;
      const s = v.shadows[i] = new TankShadow(v.renderer);
      await compileSoon(v, s.trials(small), s.scene, s.camera, s.target);
      await beat(v);
      if (v.gone) return;
      rig.meshes = small;
      drawShadow(v, i, rig);
      rig.meshes = all;
      if (i) s.update(null);
    }
    for (const t of v.mats.textures()) {
      await beat(v);
      if (v.gone) return;
      v.renderer.initTexture(t);
    }
    // one mesh for every material: they are the same ones at every level
    const one = new Map();
    for (const o of all) if (!one.has(o.material)) one.set(o.material, o);
    const list = [...one.values()];
    if (rig.ground && rig.ground.mesh.visible) list.push(rig.ground.mesh);
    rig.ringPlugs[0].visible = true;
    list.push(rig.ringPlugs[0]);
    await compileCaster(v);
    await tryOut(v, stub.group, list);
    for (const o of one.values()) {
      if (v.gone) return;
      await beat(v);
      o.material = wreckMaterial(o.material, o.material.userData.coatY);
      await tryOut(v, stub.group, [o]);
    }
  } finally {
    if (v.shadows[0]) v.shadows[0].update(null);
    v.probe = null;
    rig.dispose();
  }
}

// The rigs of the tanks on the field, hidden, while nobody draws: the first frame
// then only flips flags.
async function readyRigs(v) {
  if (v.kind !== 'battle') return;
  for (const t of tigersOf(v.owner).slice()) {
    if (t.detail) continue;
    const e = entryOf(v, t);
    e.own = t === v.owner.player;
    e.fresh = true;
    for (;;) {
      await beat(v);
      if (v.gone || !drawingNobody(v) || !readyRig(v, e)) break;
    }
    if (v.gone || !drawingNobody(v)) return;
  }
}
// One piece of a tank's rig: true when there was one missing.
const ORDER = { own: ['full', 'mid', 'low'], other: ['low', 'mid', 'full'] };
function readyRig(v, e) {
  if (!e.rig) {
    dress(v, e);
    return true;
  }
  for (const l of ORDER[e.own ? 'own' : 'other']) if (e.rig.prepare(l)) return true;
  return false;
}

// ---- buffers
// three sends all of a geometry when it is first drawn: five megabytes and more
// for a hull. A buffer belongs to its attribute, not to the geometry, so each one
// goes up in a geometry of its own, some every frame.
const NOWHERE = new THREE.Sphere();
async function feed(v, geometries) {
  if (!v.feed) {
    const scene = new THREE.Scene();
    scene.matrixWorldAutoUpdate = false;
    const mat = new THREE.ShaderMaterial({
      vertexShader: 'void main() { gl_Position = vec4(position * 1e-6 + 2.0, 1.0); }',
      fragmentShader: 'void main() { gl_FragColor = vec4(0.0); }', depthTest: false, depthWrite: false,
    });
    mat.colorWrite = false;
    v.feed = { scene, mat, eye: new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1) };
    const o = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)), mat);
    await compileSoon(v, [o], scene, v.feed.eye, smallTarget(v));
    o.geometry.dispose();
  }
  let load = [];
  let bytes = 0;
  const send = async () => {
    if (!load.length) return;
    await beat(v);
    if (v.gone) return;
    const { scene, eye: cam, mat } = v.feed;
    for (const g of load) {
      const o = new THREE.Mesh(g, mat);
      o.frustumCulled = false;
      scene.add(o);
    }
    drawInto(v, smallTarget(v), scene, cam);
    scene.clear();
    for (const g of load) {
      // what is freed with a geometry is what it still has
      g.attributes = {};
      g.index = null;
      g.dispose();
    }
    load = [];
    bytes = 0;
  };
  for (const g of geometries) {
    const pos = g.attributes.position;
    for (const a of [...Object.values(g.attributes), g.index]) {
      if (!a) continue;
      if (bytes && bytes + a.array.byteLength > FEED_BYTES) await send();
      if (v.gone) return;
      const one = new THREE.BufferGeometry();
      one.setAttribute('position', pos);
      if (a === g.index) one.setIndex(a);
      else if (a !== pos) one.setAttribute('extra', a);
      one.setDrawRange(0, 3);
      // (or three works one out for each of these, over all its corners, to sort by)
      one.boundingSphere = NOWHERE;
      load.push(one);
      bytes += a.array.byteLength;
    }
  }
  await send();
}

function smallTarget(v) {
  if (!v.rt) {
    v.rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: false });
  }
  return v.rt;
}
function drawInto(v, target, scene, camera) {
  const r = v.renderer;
  const prev = r.getRenderTarget();
  const { autoClear } = r;
  const sm = r.shadowMap;
  const { autoUpdate, needsUpdate } = sm;
  const { checkShaderErrors } = r.debug;
  r.debug.checkShaderErrors = false;
  sm.autoUpdate = false;
  sm.needsUpdate = false;
  r.autoClear = true;
  try {
    r.setRenderTarget(target);
    r.render(scene, camera);
  } finally {
    r.setRenderTarget(prev);
    r.autoClear = autoClear;
    r.debug.checkShaderErrors = checkShaderErrors;
    sm.autoUpdate = autoUpdate;
    sm.needsUpdate = needsUpdate;
  }
}

const drawn = (m) => m && m.visible !== false && m.colorWrite !== false;

// ---- programs
// Handed to the compiler one a frame (the text alone takes three a millisecond or
// two), then left alone until all of them are linked. `target` decides tone
// mapping and colour space of a program.
async function compileSoon(v, meshes, scene, camera, target, noWait = false) {
  const { renderer } = v;
  const wait = [];
  for (const o of meshes) {
    if (!noWait) await step(v);
    if (v.gone) return;
    const prev = renderer.getRenderTarget();
    try {
      renderer.setRenderTarget(target);
      renderer.compile(o, camera, scene);
    } finally {
      renderer.setRenderTarget(prev);
    }
    const p = renderer.properties.get(o.material).currentProgram;
    if (p) wait.push(p);
  }
  if (noWait) return;
  const t0 = now();
  for (const p of wait) {
    while (p.program && !p.isReady() && now() - t0 < 30000) {
      await beat(v);
      if (v.gone || renderer.getContext().isContextLost()) return;
    }
  }
}

// The shadow proxies go through the sun's own shadow pass, which has one depth
// program per side; that pass knows no fog.
async function compileCaster(v) {
  const o = v.caster = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)),
    new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }));
  await step(v);
  if (v.gone) return;
  const { fog } = v.scene;
  v.scene.fog = null;
  try {
    await compileSoon(v, [o], v.scene, v.camera, smallTarget(v), true);
  } finally {
    v.scene.fog = fog;
  }
}

async function tryOut(v, root, list) {
  const use = list.filter((o) => o.isMesh && drawn(o.material) && o.name !== 'shadowProxy');
  await compileSoon(v, use, v.scene, v.camera, v.toScreen ? null : smallTarget(v));
  for (const o of use) {
    await beat(v);
    if (v.gone) return;
    checkPrograms(v.renderer, o);
    drawOnce(v, root, o);
  }
}

function checkPrograms(renderer, mesh) {
  const gl = renderer.getContext();
  if (gl.isContextLost()) return;
  const p = renderer.properties.get(mesh.material).currentProgram;
  if (p && p.program && !gl.getProgramParameter(p.program, gl.LINK_STATUS)) {
    throw new Error(`the program of ${mesh.material.name || mesh.name} does not link: ${gl.getProgramInfoLog(p.program) || ''}`.slice(0, 400));
  }
}

const _dir = new THREE.Vector3();
let eye = null;
function drawOnce(v, root, mesh) {
  const { renderer, scene, camera } = v;
  if (!eye) eye = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
  camera.updateWorldMatrix(true, false);
  camera.getWorldPosition(eye.position);
  camera.getWorldDirection(_dir);
  eye.lookAt(_dir.add(eye.position));
  eye.layers.set(REHEARSAL);
  root.position.copy(eye.position).addScaledVector(camera.getWorldDirection(_dir), 12);
  root.position.y -= 1.2;

  const lights = [];
  scene.traverseVisible((o) => { if (o.isLight) lights.push(o); });
  const masks = lights.map((o) => o.layers.mask);
  const hook = scene.onBeforeRender;
  const after = scene.onAfterRender;
  const sm = renderer.shadowMap;
  const { autoUpdate, needsUpdate } = sm;
  const prev = renderer.getRenderTarget();
  const mask = mesh.layers.mask;
  const culled = mesh.frustumCulled;
  const tone = renderer.toneMapping;
  const { checkShaderErrors } = renderer.debug;
  try {
    // (checkPrograms has asked the one question that matters)
    renderer.debug.checkShaderErrors = false;
    for (const o of lights) o.layers.enable(REHEARSAL);
    mesh.layers.enable(REHEARSAL);
    mesh.frustumCulled = false;
    scene.onBeforeRender = () => {};
    scene.onAfterRender = () => {};
    sm.autoUpdate = false;
    sm.needsUpdate = false;
    scene.add(root);
    renderer.setRenderTarget(v.rt);
    renderer.render(scene, eye);
  } finally {
    scene.remove(root);
    renderer.setRenderTarget(prev);
    renderer.toneMapping = tone;
    renderer.debug.checkShaderErrors = checkShaderErrors;
    sm.autoUpdate = autoUpdate;
    sm.needsUpdate = needsUpdate;
    scene.onBeforeRender = hook;
    scene.onAfterRender = after;
    mesh.frustumCulled = culled;
    mesh.layers.mask = mask;
    lights.forEach((o, i) => { o.layers.mask = masks[i]; });
  }
}

// ---------------------------------------------------------------------------
// the tank's own shadow map
// ---------------------------------------------------------------------------
// Drawn right before the scene that uses it, when every pose of this frame is
// final: three calls scene.onBeforeRender first thing in render(). The scenery
// has hooked the same place, so the hook before ours runs first (it moves the
// sun). A battle is drawn in several passes a frame: once per update is enough.
function hookScene(v) {
  const sc = v.scene;
  const prev = sc.onBeforeRender;
  v.prevHook = prev;
  v.hook = function tigerDriver(renderer, scene, camera, target) {
    if (typeof prev === 'function') prev.call(this, renderer, scene, camera, target);
    if (v.gone || renderer !== v.renderer) return;
    if (v.state !== 'ready') {
      // no preparation told us where this scene is drawn to: here it is
      if (!v.told) v.toScreen = !target;
      return;
    }
    if (!v.live) return;
    const stamp = v.kind === 'stage' ? v.owner.clockS : v.stamp;
    if (stamp === v.shadowStamp) return;
    v.shadowStamp = stamp;
    try {
      drawShadows(v);
    } catch (e) {
      failTiger(e);
    }
  };
  sc.onBeforeRender = v.hook;
}
function unhookScene(v) {
  if (v.scene.onBeforeRender === v.hook) v.scene.onBeforeRender = v.prevHook;
}

const _sun = new THREE.Vector3();
const _tgt = new THREE.Vector3();
// unit vector from the ground to the sun
function sunDirection(v) {
  if (v.kind === 'battle' && sunCaster(_sun)) return _sun;
  const sun = v.kind === 'stage' ? v.owner.key : v.owner.sun;
  if (!sun || !sun.position) return _sun.set(0.4, 0.8, 0.45).normalize();
  sun.getWorldPosition(_sun);
  if (sun.target) _sun.sub(sun.target.getWorldPosition(_tgt));
  return _sun.lengthSq() > 1e-9 ? _sun.normalize() : _sun.set(0, 1, 0);
}

// How much of the light on level ground comes from the sky and not from the sun,
// by the preset's own numbers (the sums of scenery.js hemiFallbackOf).
const _sky = new THREE.Color();
const lum = (r, g, b) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
function skyShare(v) {
  const p = v.kind === 'stage' ? v.owner.stagePreset : v.owner.preset;
  const L = p && p.light;
  if (!L || !L.skyUpLin) return 0.4;
  _sky.set(p.hemiSky ?? 0xcfe4ff);
  const sky = L.hemiIntensity * lum(_sky.r, _sky.g, _sky.b) + Math.PI * L.envIntensity * lum(...L.skyUpLin);
  _sky.set(p.sunColor ?? 0xfff2dd);
  const sun = (p.sunIntensity ?? 2.6) * lum(_sky.r, _sky.g, _sky.b) * Math.max(0.05, sunDirection(v).y);
  return sky / Math.max(1e-6, sky + sun);
}

// The hangar rolls its mood, and half of them leave the shown side of a tank in
// flat or dim light. By the preset's numbers: what a white card on the shade side
// reads on the screen, filled up to a photographer's level; where the sky alone
// is brighter than that, some of it is taken away instead, to get contrast back.
function stageLight(v) {
  const p = v.owner.stagePreset;
  const L = p && p.light;
  if (!L || !L.ambVLin || !(L.exposure > 0)) return [0, 0];
  const shade = lum(...L.ambVLin) * L.exposure;
  const flat = Math.min(1, Math.max(0, (shade - 0.35) / 0.4));
  // (a low sun leaves three sides out of four dark)
  const want = L.lowSun ? 0.85 : 0.5;
  return [(Math.max(0.16, want - shade) + 0.35 * flat) / L.exposure, 0.5 * flat];
}

function drawShadow(v, slot, rig) {
  const s = v.shadows[slot] || (v.shadows[slot] = new TankShadow(v.renderer));
  const prev = v.renderer.getRenderTarget();
  try {
    s.update(rig, sunDirection(v));
  } finally {
    v.renderer.setRenderTarget(prev);
  }
}

function drawShadows(v) {
  for (let i = 0; i < SHADOWS; i++) {
    const rig = v.shadowOf[i];
    // through its own gunner's sight nothing of a tank is drawn: no shade either
    if (rig && !(rig.tank && rig.tank._sightHidden)) drawShadow(v, i, rig);
  }
}

// The slots: the player's tank, then the nearest one that is not small. A tank keeps its
// slot while it stays among them, so no map changes hands without need.
function assignShadows(v, rigs) {
  const want = rigs.slice(0, SHADOWS);
  for (let i = 0; i < SHADOWS; i++) {
    const had = v.shadowOf[i];
    if (had && !want.includes(had)) {
      v.shadowOf[i] = null;
      if (v.shadows[i]) v.shadows[i].update(null);
    }
  }
  for (const r of want) {
    if (v.shadowOf.includes(r)) continue;
    let i = 0;
    while (i < SHADOWS && v.shadowOf[i]) i++;
    v.shadowOf[i] = r;
  }
  v.shadowStamp = NaN;
}

// ---------------------------------------------------------------------------
// putting it on a tank, and taking it off
// ---------------------------------------------------------------------------
// What the tank looked like before, for the one case a rig cannot undo itself.
function snapshot(group) {
  const list = [];
  group.traverse((o) => {
    list.push({ o, visible: o.visible, cast: o.castShadow });
  });
  return list;
}
function restore(group, list) {
  const had = new Set(list.map((s) => s.o));
  const extra = [];
  group.traverse((o) => { if (!had.has(o) && had.has(o.parent)) extra.push(o); });
  // only what hangs on marked nodes or is a stray proxy: a decal the battle
  // added meanwhile is not ours
  for (const o of extra) if (o.userData.tigerNode || o.userData.tigerProxy || o.name === 'shadowProxy') o.removeFromParent();
  for (const s of list) {
    s.o.visible = s.visible;
    s.o.castShadow = s.cast;
  }
  delete group.userData.shadowGate;
}
// the camera code hides parts of the player's tank by flag: give them back
// first, it hides whatever is there again on its next frame
function unhide(tank) {
  sightHidesOwnTank(tank, false);
  stationHidesOwnTurret(tank, false);
}

function dress(v, e) {
  const t = e.tank;
  unhide(t);
  const st = t.group.userData.shadowGate;
  if (st && !st.on) for (const o of st.list) o.castShadow = true;
  delete t.group.userData.shadowGate;
  e.before = snapshot(t.group);
  e.half = true;
  const rig = new TigerRig(t, v.pack, v.mats);
  e.rig = rig;
  // for inside.js: which sets are on the card, and the compartment itself
  rig.view = v;
  if (v.kind === 'battle') rig.createInside = insideOf(t);
  t.detail = rig;
  e.half = false;
}

function showLevel(e, level) {
  e.half = true; // until it returns, the rig's own word is worth nothing
  e.level = e.rig.show(level);
  e.half = false;
}

function undress(e) {
  const t = e.tank;
  const rig = e.rig;
  let broken = e.half;
  e.rig = null;
  e.level = 'old';
  e.half = false;
  // a tank that has been disposed took its rig with it
  if (!broken && (!rig || t.detail !== rig)) return;
  safe(() => unhide(t));
  try {
    if (rig) rig.dispose();
  } catch (err) {
    broken = true;
  }
  if (broken) safe(() => restore(t.group, e.before));
  t.detail = null;
}

// ---------------------------------------------------------------------------
// the battle
// ---------------------------------------------------------------------------
// expected: a Tiger waits in the player's lineup, he may drive it later
export function prepareBattle(battle, renderer, size, target, stillWanted, expected = false) {
  // the hangar is behind us: one full set on the card at a time
  dropView(views.stage);
  if (views.battle && views.battle.owner !== battle) dropView(views.battle);
  const own = isTiger(battle.player && battle.player.spec);
  // his own tank is looked at from the first frame and sat in soon after: all of
  // its files at once, not one compartment after the other
  let absent = false; // the host has no such files, or cannot be reached: not waited for
  if (own) loadPack(size).then((pack) => Promise.allSettled(insideNames(pack).map((n) => fetchInside(pack, n)))).catch(() => { absent = true; });
  let v = views.battle;
  if (!v) {
    if (lost(renderer)) return false;
    v = views.battle = openView('battle', battle, renderer, battle.scene, battle.camera, size);
  }
  v.toScreen = !target;
  v.told = true;
  // the smooth edges come with the model: their buffers are made before the first
  // frame, not in the one the model turns up in (isLive)
  v.expect = tigersOf(battle).length > 0;
  // the bench gives no callback: it waits for this promise before it draws
  let waiting = true;
  v.hold = stillWanted || (() => waiting);
  const job = v.job.then(async (ok) => {
    if (!ok || v.gone) return false;
    if (own || expected) {
      buildInside(v);
      for (const [n, set] of v.insideJobs) {
        if (v.gone || !drawingNobody(v) || !(own || insideDone.has(`${v.base.size}/${n}`))) break;
        await set.catch(() => false);
      }
    }
    return !v.gone;
  });
  // Put on the card during the battle, every picture is a stutter: a new 4K
  // texture alone costs the card 25-60 ms, however small the pieces are. So the
  // loading screen stays up for the player's own Tiger, inside and all; for the
  // network no longer than FILES_WAIT. Anybody else's is waited for only when it
  // is in memory already.
  const until = own ? now() + FILES_WAIT : 0;
  const here = () => {
    const pack = packInHand(size);
    return !!pack && (!own || insideNames(pack).every((n) => insideDone.has(`${pack.size}/${n}`)));
  };
  const late = new Promise((r) => {
    const look = () => {
      if (!waiting || v.gone || absent) r(false);
      else if (here() || now() < until) setTimeout(look, 200);
      else r(false);
    };
    look();
  });
  const end = () => { waiting = false; };
  job.then(end, end);
  const first = Promise.race([job, late]);
  first.then(end, end);
  return first;
}

function entryOf(v, tank) {
  let e = v.entries.get(tank);
  if (!e) {
    // `fresh`: met while the model was ready, so it is on from the first frame
    e = { tank, rig: null, level: 'old', want: 'old', px: 0, fresh: v.state === 'ready', seat: null, told: false, before: null, half: false };
    v.entries.set(tank, e);
  }
  return e;
}

const _tigers = [];
function tigersOf(battle) {
  _tigers.length = 0;
  const a = battle.tanks;
  if (a) for (let i = 0; i < a.length; i++) if (isTiger(a[i].spec)) _tigers.push(a[i]);
  const w = battle.wrecks;
  if (w) for (let i = 0; i < w.length; i++) if (isTiger(w[i].spec)) _tigers.push(w[i]);
  return _tigers;
}

export function tickBattle(battle, dt, tier) {
  let v = views.battle;
  if (v && v.owner !== battle) {
    dropView(v);
    v = null;
  }
  if (!tier) {
    if (v) dropView(v);
    return;
  }
  const list = tigersOf(battle);
  if (!v) {
    // the first Tiger came later (a respawn), or the context was lost and is
    // back: prepare behind the running battle
    if (!list.length || lost(battle.renderer)) return;
    // a respawn hangar may be showing one: its small atlases stay beside the
    // battle's, a large set gives way to a small one
    const s = views.stage;
    if (s && s.asked !== '2k') {
      dropView(s);
      if (s.owner.running !== false) attachStage(s.owner, '2k');
    }
    v = views.battle = openView('battle', battle, battle.renderer, battle.scene, battle.camera, tier);
    return;
  }
  v.stamp++;
  v.expect = list.length > 0;
  if (v.state !== 'ready') return;

  // tanks that are gone, and their rigs with them
  let left = false;
  for (const [t, e] of v.entries) {
    if (e.rig && t.detail !== e.rig) {
      e.rig = null;
      e.level = 'old';
      left = true;
    }
    if (!e.rig && !list.includes(t)) v.entries.delete(t);
  }
  let news = false;
  for (const t of list) {
    if (v.entries.has(t)) continue;
    entryOf(v, t);
    news = true;
  }
  v.levelT -= dt;
  // a sight at the eye or a hatch shut overhead is another picture altogether
  const look = `${Math.round(v.camera.fov * 4)}|${shutIn(battle)}|${v.stamp < 4}`;
  const cut = look !== v.lookKey;
  if (cut) v.lookKey = look;
  if (news || left || cut || v.levelT <= 0) {
    v.levelT = LEVEL_EVERY;
    pickLevels(v, battle, list);
  }
  if (swap(v, battle, cut) || left) settle(v);
  tellStations(v, battle);
  for (const e of v.entries.values()) if (e.rig) e.rig.tick(dt, e.tank);
}

// The player looks out of a closed seat of his own tank: of its outside he sees
// what a slit shows, and the middle mesh is good enough for that.
function shutIn(battle) {
  const cs = battle._crewStations;
  return !!cs && cs.tank === battle.player && !!cs.viewing && !cs.hatch && !cs.commanderOut;
}

function pickLevels(v, battle, list) {
  const h = v.renderer.domElement.height || 1080;
  const k = (TANK_H * h) / (2 * Math.tan((Math.min(120, v.camera.fov || 60) * Math.PI) / 360));
  // (before its first frame the camera has not been put anywhere yet)
  const cam = v.stamp < 4 && battle.player ? battle.player.group.position : v.camera.position;
  const inside = shutIn(battle);
  const rank = [];
  for (const t of list) {
    const e = v.entries.get(t);
    // the player's own, his wreck too until he drives something else
    e.own = t === battle.player;
    e.px = e.own ? Infinity : k / Math.max(1, cam.distanceTo(t.group.position));
    const at = (limit, held) => e.px >= (held ? limit / HOLD : limit);
    const mid = at(MID_H, e.level === 'full' || e.level === 'mid');
    // (a pack without the family: the old Tiger is cheaper than the next finer mesh)
    e.want = mid ? (v.pack.mid.size ? 'mid' : 'old') : v.pack.low.size && at(OLD_H, e.level !== 'old') ? 'low' : 'old';
    if (e.own ? !inside : at(FULL_H, e.level === 'full')) rank.push(e);
  }
  const weight = (e) => (e.level === 'full' ? e.px * HOLD : e.px);
  rank.sort((a, b) => weight(b) - weight(a));
  for (let i = 0; i < rank.length && i < v.maxFull; i++) rank[i].want = 'full';
}

const _to = new THREE.Vector3();
const _fwd = new THREE.Vector3();
// is the middle of the picture on this tank (or a hand's breadth beside it)?
function underCrosshair(camera, tank) {
  _to.copy(tank.group.position);
  _to.y += 1.4;
  _to.sub(camera.position);
  const d = _to.length();
  if (d < 1) return true;
  camera.getWorldDirection(_fwd);
  const r = (tank.radius || 4) + 1;
  const along = _fwd.dot(_to);
  return along > 0 && _to.addScaledVector(_fwd, -along).length() < r;
}

// The player sits in a closed seat of this tank: the new model's eye points
// lie 10-30 cm off, so the change waits for him to change seats or look out.
function seated(battle, e) {
  const cs = battle._crewStations;
  if (!cs || cs.tank !== e.tank || !cs.viewing) {
    e.seat = null;
    return false;
  }
  const key = `${cs.station}|${!!cs.gunnerLook}|${!!cs.hatch}`;
  if (e.seat === null) e.seat = key;
  return e.seat === key;
}

// is this level so far off the mark that it shows even while it is looked at?
const FINE = { full: FULL_H, mid: MID_H, low: 0, old: 0 };
const crude = (e) => e.px > FINE[e.want] * 1.5 && FINE[e.want] > FINE[e.level];

function swap(v, battle, cut) {
  let changed = false;
  let built = false;
  for (const e of v.entries.values()) {
    if (e.want === e.level) continue;
    // Between two of the new meshes his own tank changes at once, with the cut to
    // or from a seat; the others while nobody looks closely.
    const old = e.level === 'old';
    if (!e.fresh && (e.own ? old && seated(battle, e) : !cut && !crude(e) && underCrosshair(v.camera, e.tank))) continue;
    if (!e.rig || !e.rig.has(e.want)) {
      // a piece of a rig is some milliseconds of work: one a frame. His own comes
      // whole, at the spawn, or he would see the old one for a moment.
      if (!(e.own && e.fresh)) continue;
      if (!e.rig) dress(v, e);
      built = true;
    }
    showLevel(e, e.want);
    e.want = e.level;
    e.seat = null;
    e.fresh = false;
    changed = true;
  }
  if (!built) {
    for (const e of [...v.entries.values()].sort((a, b) => b.px - a.px)) if (readyRig(v, e)) break;
  }
  if (changed) v.quiet = now() + SETTLE_MS;
  return changed;
}

function settle(v) {
  const near = [];
  v.live = false;
  for (const e of v.entries.values()) {
    if (e.level !== 'old') v.live = true;
    if ((e.level === 'full' || e.level === 'mid') && e.rig) near.push(e);
  }
  near.sort((a, b) => b.px - a.px);
  assignShadows(v, near.map((e) => e.rig));
}

// The seats read their numbers from the model that is on the tank: tell them
// when it changes. The compartment itself (inside.js) hangs up every set as it
// arrives on the card (view.insideUp), so it needs no word from here.
function tellStations(v, battle) {
  const cs = battle._crewStations;
  const p = battle.player;
  const e = p && v.entries.get(p);
  if (!e || !e.rig) return;
  if (p.alive !== false && !v.insideJobs) buildInside(v);
  const say = e.level !== 'old';
  if (e.told === say) return;
  e.told = say;
  // (attach() reads the present state by itself when it comes to this tank)
  if (cs && cs.tank === p && typeof cs.modelChanged === 'function') cs.modelChanged(p);
}

export function endBattle(battle) {
  const v = views.battle;
  if (v && (!battle || v.owner === battle)) dropView(v);
}

// ---------------------------------------------------------------------------
// the hangar
// ---------------------------------------------------------------------------
const showsTiger = (stage) => !!stage && !stage.dead && isTiger(stage.spec) && !!stage.built && !!stage.renderer;

export function attachStage(stage, size) {
  let v = views.stage;
  if (v && (v.owner !== stage || v.asked !== size)) {
    dropView(v);
    v = null;
  }
  if (!size || !showsTiger(stage)) {
    if (v) undressStage(v);
    return null;
  }
  if (!v) {
    // a stage that stands still has nothing to show; its start() asks again
    if (stage.running === false || lost(stage.renderer)) return null;
    v = views.stage = openView('stage', stage, stage.renderer, stage.scene, stage.camera, size);
    v.told = true;
    v.toScreen = !(stage.postfx && stage.postfx.compileTarget && stage.postfx.compileTarget());
    v.job.then((ok) => {
      // between two frames; the player may have moved on to another vehicle
      if (ok && views.stage === v && !v.gone && showsTiger(stage)) {
        try {
          dressStage(v);
        } catch (e) {
          failTiger(e);
        }
      }
    });
  }
  if (v.state === 'ready') return dressStage(v);
  nudge(v); // still waiting for a file: a good moment to ask again
  return null;
}

// The rig stands on y 0, the old belt hung 4.5 cm below it: the stage has set
// its root by the old mesh, so the root comes down (and goes back up after).
function dressStage(v) {
  const stage = v.owner;
  const b = stage.built;
  if (v.stageRig) {
    if (v.stageRig.built === b) return v.stageRig.rig;
    undressStage(v);
  }
  const tank = {
    spec: stage.spec, group: b.group, turretGroup: b.turretGroup, gunGroup: b.gunGroup,
    recoilGroup: b.gunGroup.userData.recoilGroup, runningGear: b.runningGear, alive: true, recoilZ: 0, detail: null,
  };
  const e = { tank, rig: null, level: 'old', before: null, half: false };
  const root = stage.modelRoot;
  v.stageRig = { rig: null, e, built: b, root, drop: 0 };
  dress(v, e);
  showLevel(e, 'full');
  const drop = stage.padTop - root.position.y;
  root.position.y += drop;
  if (Number.isFinite(stage.modelCenterY)) stage.modelCenterY += drop;
  stage.focusCentre?.setY(stage.focusCentre.y + drop);
  stage.shadowDirty = true;
  // the stage's own dark disc is a stand-in for the shade the rig brings
  if (stage.contact) stage.contact.mesh.visible = false;
  v.stageRig.rig = e.rig;
  v.stageRig.drop = drop;
  v.live = e.level !== 'old';
  v.quiet = now() + SETTLE_MS;
  assignShadows(v, v.live ? [e.rig] : []);
  stage.detail = e.rig;
  return e.rig;
}

function undressStage(v) {
  const s = v.stageRig;
  if (!s) return;
  const stage = v.owner;
  v.stageRig = null;
  v.live = false;
  safe(() => assignShadows(v, []));
  undress(s.e);
  if (stage.modelRoot === s.root) {
    if (stage.contact) stage.contact.mesh.visible = true;
    s.root.position.y -= s.drop;
    if (Number.isFinite(stage.modelCenterY)) stage.modelCenterY -= s.drop;
    stage.focusCentre?.setY(stage.focusCentre.y - s.drop);
  }
  stage.shadowDirty = true;
  stage.detail = null;
}

export function detachStage(stage) {
  const v = views.stage;
  if (v && v.owner === stage) undressStage(v);
}
export function releaseStage(stage) {
  const v = views.stage;
  if (v && v.owner === stage) dropView(v);
}

// ---------------------------------------------------------------------------
// giving it all back
// ---------------------------------------------------------------------------
// The old model first, then the card. Every step on its own: this also runs
// after something has gone wrong half way.
function dropView(v) {
  if (!v || v.gone) return;
  v.gone = true;
  if (views[v.kind] === v) views[v.kind] = null;
  v.live = false;
  safe(() => unhookScene(v));
  nudge(v);
  if (v.kind === 'stage') safe(() => undressStage(v));
  for (const e of v.entries.values()) {
    const had = e.level !== 'old';
    undress(e);
    if (had) {
      safe(() => {
        const cs = v.owner._crewStations;
        if (cs && cs.tank === e.tank && typeof cs.modelChanged === 'function') cs.modelChanged(e.tank);
      });
    }
  }
  v.entries.clear();
  if (v.probe) safe(() => v.probe.dispose());
  for (const s of v.shadows) if (s) safe(() => s.dispose());
  v.shadows.length = 0;
  v.shadowOf.length = 0;
  if (v.mats) safe(() => v.mats.dispose());
  for (const p of v.probes) safe(() => p.target.dispose());
  v.probes.length = 0;
  if (v.tex) for (const t of v.tex.values()) safe(() => disposeTextures(t));
  if (v.grain) safe(() => disposeTextures(v.grain));
  if (v.pack) {
    safe(() => disposeRigPack(v.pack));
    safe(() => v.pack.dispose());
  }
  if (v.rt) safe(() => v.rt.dispose());
  if (v.feed) safe(() => v.feed.mat.dispose());
  if (v.caster) safe(() => { v.caster.geometry.dispose(); v.caster.material.dispose(); });
  v.mats = null;
  v.tex = null;
  v.grain = null;
  v.pack = null;
  v.rt = null;
  v.feed = null;
}

export function rollback(reason) {
  lastFailure = reason || 'failed';
  dropView(views.battle);
  dropView(views.stage);
}

// ---------------------------------------------------------------------------
// a lost WebGL context
// ---------------------------------------------------------------------------
// Everything on that card is gone and the pictures were let go after the
// upload. The view is dropped at once (old Tigers); in a battle the next tick
// after the context is back starts a new one, the hangar is told here.
const watched = new WeakSet();
function lost(renderer) {
  try {
    return !renderer || renderer.getContext().isContextLost();
  } catch (e) {
    return true;
  }
}
function watchContext(renderer) {
  const el = renderer.domElement;
  if (!el || watched.has(el) || typeof el.addEventListener !== 'function') return;
  watched.add(el);
  let again = null;
  el.addEventListener('webglcontextlost', () => {
    for (const v of [views.battle, views.stage]) {
      if (!v || v.renderer !== renderer) continue;
      if (v.kind === 'stage') again = { stage: v.owner, size: v.asked };
      dropView(v);
    }
  });
  el.addEventListener('webglcontextrestored', () => {
    const a = again;
    again = null;
    // after three has rebuilt its own state, which its handler does first
    if (a && !tigerFailure()) {
      setTimeout(() => {
        try {
          if (!views.stage && a.stage.running !== false) attachStage(a.stage, a.size);
        } catch (e) {
          failTiger(e);
        }
      }, 0);
    }
  });
}

// ---------------------------------------------------------------------------
// questions from outside
// ---------------------------------------------------------------------------
// (a battle that is getting its Tigers ready counts: see prepareBattle)
export function isLive(renderer = null) {
  for (const k of ['battle', 'stage']) {
    const v = views[k];
    if (v && (v.live || v.expect) && (!renderer || v.renderer === renderer)) return true;
  }
  return false;
}

export function isBusy() {
  const v = views.battle;
  return !!v && (v.busy > 0 || now() < v.quiet);
}

// slow frames: first one whole Tiger instead of two, then the old one
export function ease() {
  const v = views.battle;
  if (!v || !v.live) return null;
  let full = 0;
  for (const e of v.entries.values()) if (e.level === 'full') full++;
  if (full > 1 && v.maxFull > 1) {
    v.maxFull = 1;
    v.levelT = 0;
    return 'fewer';
  }
  return 'off'; // gate.js clears the tier; the next tick goes back
}

export function contextChanged() {
  const v = views.battle;
  if (v && v.mats && typeof v.mats.setGtao === 'function') v.mats.setGtao(tigerGtao());
}

function textureBytes(v) {
  let n = 0;
  const add = (t) => {
    const im = t && t.image;
    if (im && t.version > 0) n += (im.width * im.height * 16) / 3;
  };
  if (v.tex) for (const s of v.tex.values()) for (const k of Object.keys(s)) add(s[k]);
  add(v.grain);
  return Math.round(n);
}

// what is where, for the console and the checks
export function report() {
  const one = (v) => v && {
    state: v.state, size: v.pack ? v.pack.size : v.asked, live: v.live, busy: v.busy, mid: v.pack ? v.pack.mid.size : 0, low: v.pack ? v.pack.low.size : 0,
    inside: [...v.insideUp], textureMB: +(textureBytes(v) / 1048576).toFixed(1),
    tanks: [...v.entries.values()].map((e) => ({
      id: e.tank.id, own: !!e.own, level: e.level, px: Number.isFinite(e.px) ? +e.px.toFixed(1) : 'own', alive: e.tank.alive !== false,
    })),
    shadows: v.shadowOf.filter(Boolean).length,
  };
  const p = [...packs.entries()].map(([k, q]) => `${k}:${q.pack ? 'decoded' : 'fetching'}`);
  return {
    pack: tigerFailure() ? 'failed' : p.join(' ') || 'idle', why: lastFailure, lacking, decoder: decoderKind(),
    battle: one(views.battle), stage: one(views.stage),
  };
}

globalThis.__STEEL_SKIES_TIGER__ = {
  report, fail: (why = 'asked for') => failTiger(why), views,
};
