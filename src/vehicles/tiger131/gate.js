// Tiger 131: the only file of the museum model the game imports directly. It
// decides whether this machine gets the model, loads the rest (index.js) when
// it is first needed, and makes sure nothing in there can stop a battle: the
// first error puts the old Tiger back everywhere, for the rest of the session.
//
// Importing it does nothing: no three, no fetch, and in node tigerTier() is
// null, so tools and tests see the game as it always was.
//
// One battle, from outside:
//   prepareTigerBattle(battle, renderer, target, stillWanted)  while loading
//   tickTigers(battle, dt)     once per battle.update, after the tank loop and
//                              before the camera (swaps the models, runs them)
//   endTigerBattle(battle)     when it is left (before or after its dispose)
// The hangar: attachTigerStage(stage) after every setVehicle() and on start(),
// detachTigerStage(stage) before a vehicle is taken down, releaseTigerStage on
// stop() and dispose().

const TIGER = 'tiger';

const ctx = { quality: null, gpuClass: 'unknown', touch: false, gtao: null };
let failed = '';         // why the model is off for this session
let latched;             // undefined: no battle; else the tier of this battle
let field = null;        // the battle being prepared or fought
let onStage = null;      // the hangar stage that is drawing
let impl = null;         // index.js, once it is in
let loading = null;
let loadTries = 0;
let loadAfter = 0;       // a dropped connection: not asked again before this
let forced;              // ?tiger=off|2k|4k, read once

function headless() {
  try {
    if (typeof process !== 'undefined' && process.versions && process.versions.node) return true;
  } catch (e) {
    /* not node */
  }
  return typeof document === 'undefined' || typeof fetch !== 'function'
    || typeof createImageBitmap !== 'function' || typeof DecompressionStream !== 'function';
}
const HEADLESS = headless();

function override() {
  if (forced === undefined) {
    forced = null;
    try {
      const v = new URLSearchParams(location.search).get('tiger');
      if (v === 'off' || v === '2k' || v === '4k') forced = v;
    } catch (e) {
      /* no address to read */
    }
  }
  return forced;
}

// What this machine should have right now, whatever a running battle holds.
function wanted() {
  if (HEADLESS || failed) return null;
  const o = override();
  if (o) return o === 'off' ? null : o;
  if (ctx.touch || ctx.gpuClass === 'software') return null;
  if (ctx.quality === 'high') return ctx.gpuClass === 'strong' ? '4k' : '2k';
  if (ctx.quality === 'medium' && ['discrete', 'apple', 'strong'].includes(ctx.gpuClass)) return '2k';
  return null;
}

/**
 * What the shell knows about the machine; call it whenever one of them changes.
 *   quality   'low' | 'medium' | 'high' in force
 *   gpuClass  gpuClassOf(gpuNameOf(renderer)) of core/postfx.js
 *   touch     true on a phone or tablet
 *   gtao      optional: true while the ambient occlusion pass runs (default:
 *             it does on high); the baked occlusion steps back for it
 */
export function setTigerContext(o = {}) {
  for (const k of Object.keys(ctx)) if (o[k] !== undefined) ctx[k] = o[k];
  if (impl) guard(impl.contextChanged);
  // a tier picked in the hangar shows there at once
  if (onStage) attachTigerStage(onStage);
}
export function tigerGtao() {
  return ctx.gtao == null ? ctx.quality === 'high' : !!ctx.gtao;
}

// The atlas size in force: latched while a battle runs. null: the old Tiger.
export function tigerTier() {
  if (failed) return null;
  return latched !== undefined ? latched : wanted();
}

// Run a hook of the new model. The first exception anywhere switches the model
// off (failTiger) and is not thrown on; the hook returns undefined then.
export function guard(fn, ...args) {
  if (failed || typeof fn !== 'function') return undefined;
  try {
    return fn(...args);
  } catch (e) {
    failTiger(e);
    return undefined;
  }
}

// Back to the old Tiger everywhere, once and for good.
export function failTiger(reason) {
  if (failed) return;
  failed = String((reason && reason.message) || reason || 'unknown');
  if (latched !== undefined) latched = null;
  try {
    console.warn('[tiger131] the detailed Tiger is off for this session:', reason);
  } catch (e) {
    /* no console */
  }
  try {
    impl?.rollback(failed);
  } catch (e) {
    /* rollback has its own guards; nothing left to do */
  }
}
// The same from inside a draw call: three is half way through the scene, so the
// model comes off right after this frame.
let soon = false;
export function failTigerSoon(reason) {
  if (failed || soon) return;
  soon = true;
  Promise.resolve().then(() => failTiger(reason));
}
export function tigerFailure() {
  return failed;
}

// Draw a frame. An error with a detailed Tiger in the picture is taken for its
// own: the old one comes back and the frame is drawn again.
export function drawWithTiger(renderer, draw) {
  try {
    return draw();
  } catch (e) {
    if (!tigerLive(renderer)) throw e;
    failTiger(e);
    return draw();
  }
}

// The code itself comes over the network too: a few tries, further and further
// apart. Resolves to null when it is not here (now, or for good).
const LOAD_TRIES = 5;
const CODE_WAIT = 14000; // ms: the files' own wait (index.js) and a little for the code
function load() {
  if (!loading) {
    if (Date.now() < loadAfter) return Promise.resolve(null);
    loading = import('./index.js').then(
      (m) => {
        if (failed) return null;
        impl = m;
        return m;
      },
      (e) => {
        loading = null;
        loadAfter = Date.now() + 4000 * 2 ** loadTries;
        if (++loadTries >= LOAD_TRIES) failTiger(e);
        return null;
      },
    );
  }
  return loading;
}

export function isTiger(spec) {
  return !!spec && spec.id === TIGER;
}
function hasTiger(battle) {
  const t = battle.tanks;
  if (t) for (let i = 0; i < t.length; i++) if (isTiger(t[i].spec)) return true;
  const w = battle.wrecks;
  if (w) for (let i = 0; i < w.length; i++) if (isTiger(w[i].spec)) return true;
  return false;
}

// ---------------------------------------------------------------------------
// loading ahead
// ---------------------------------------------------------------------------
let ahead = null; // { size, job }
function idle() {
  return new Promise((r) => {
    if (typeof requestIdleCallback === 'function') requestIdleCallback(() => r(), { timeout: 4000 });
    else setTimeout(r, 1500);
  });
}
/**
 * Download and unpack the model quietly (nothing goes to the GPU). Cheap to call
 * again and again: the garage does whenever the Tiger is viewed or in the lineup.
 * Resolves to true once the outside is in memory. A failed download is not held
 * against the model here; a battle or the hangar tries once more.
 */
export function prefetchTiger() {
  const size = wanted();
  if (!size) return Promise.resolve(false);
  if (typeof navigator !== 'undefined' && navigator.connection && navigator.connection.saveData) return Promise.resolve(false);
  if (!ahead || ahead.size !== size) {
    const a = { size, job: null };
    a.job = idle().then(load).then((m) => (m && !failed ? m.fetchAhead(size) : false)).catch(() => {
      if (ahead === a) ahead = null;
      return false;
    });
    ahead = a;
  }
  return ahead.job;
}

// ---------------------------------------------------------------------------
// the battle
// ---------------------------------------------------------------------------
/**
 * Put the model on the battle's GPU while the loading screen is up. target: the
 * render target the scene will be drawn into (null: the canvas). stillWanted():
 * true while nobody is drawing; when it turns false the rest goes up in small
 * pieces between frames. expected: prepare even with no Tiger on the field yet
 * (one is in the player's lineup). With the pack not in memory the promise resolves
 * at once and the swap comes later; only for the Tiger the player himself drives
 * does it wait for the network, some seconds at most (index.js FILES_WAIT).
 */
export function prepareTigerBattle(battle, renderer, target = null, stillWanted = null, expected = false) {
  if (!battle || failed) return Promise.resolve(false);
  latched = wanted();
  field = battle;
  if (!latched || !(expected || hasTiger(battle))) return Promise.resolve(false);
  const go = (m) => (m && !failed && latched && field === battle ? m.prepareBattle(battle, renderer, latched, target, stillWanted, expected) : false);
  const failSoft = (e) => {
    failTiger(e);
    return false;
  };
  if (!impl) {
    const job = load().then(go).catch(failSoft);
    if (!isTiger(battle.player && battle.player.spec)) return Promise.resolve(false);
    return Promise.race([job, new Promise((r) => { setTimeout(r, CODE_WAIT, false); })]);
  }
  try {
    return Promise.resolve(go(impl)).catch(failSoft);
  } catch (e) {
    return Promise.resolve(failSoft(e));
  }
}

export function tickTigers(battle, dt) {
  if (failed || !battle) return;
  // latched at the first tick when nobody prepared (the bench, a test)
  if (latched === undefined) latched = wanted();
  // the player went down a tier in the pause menu: back to the old model, and
  // it stays there until the battle is over
  if (latched && !wanted()) latched = null;
  if (impl) guard(impl.tickBattle, battle, dt, latched);
  else if (latched && hasTiger(battle)) load();
}

export function endTigerBattle(battle) {
  latched = undefined;
  field = null;
  if (impl) guard(impl.endBattle, battle);
}

// ---------------------------------------------------------------------------
// the hangar
// ---------------------------------------------------------------------------
// While a battle runs behind the respawn hangar the stage stays at 2K: two 4K
// sets on one card is what loses a WebGL context.
const stageSize = () => {
  const t = wanted();
  return t && latched !== undefined ? '2k' : t;
};
/**
 * The stage shows a vehicle (any vehicle). For a Tiger with the model ready on
 * that renderer the swap happens inside this call; otherwise it is prepared
 * and swapped in between two frames later. Returns the rig, or null.
 */
export function attachTigerStage(stage) {
  if (!stage || failed) return null;
  onStage = stage.running === false ? null : stage;
  if (impl) return guard(impl.attachStage, stage, stageSize()) || null;
  if (stageSize() && isTiger(stage.spec)) {
    load().then((m) => {
      if (m && onStage === stage) guard(m.attachStage, stage, stageSize());
    });
  }
  return null;
}
// the vehicle is about to be taken down: the old model back, textures stay
export function detachTigerStage(stage) {
  if (impl && stage) guard(impl.detachStage, stage);
}
// the stage stops drawing: everything off its GPU
export function releaseTigerStage(stage) {
  if (onStage === stage) onStage = null;
  if (impl && stage) guard(impl.releaseStage, stage);
}

// ---------------------------------------------------------------------------
// for the post chain and the frame-rate watchdog
// ---------------------------------------------------------------------------
// Is a detailed Tiger drawn, by this renderer (or by any, without one)?
export function tigerLive(renderer = null) {
  return !!impl && !failed && impl.isLive(renderer);
}
// True while the battle's GPU is being filled or a swap has just happened: slow
// frames now say nothing about the machine.
export function tigerBusy() {
  return !!impl && !failed && impl.isBusy();
}
// The frames stay slow: give up some of the new model before the player's
// graphics tier is touched. True when there was something to give up.
export function easeTiger() {
  if (!impl || failed || !latched) return false;
  const r = guard(impl.ease);
  if (r === 'off') latched = null;
  return !!r;
}
