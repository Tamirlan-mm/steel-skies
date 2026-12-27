// The player's own gun going off, seen through glass from a few metres behind.
//
// Outside, a shot is a handful of sprites and that is plenty. Magnified in a
// telescope the same sprites stand edge to edge as clean round discs, so for the
// man at the glass the shot is drawn as what it is: burning gas thrown out to
// both sides by the brake, torn at the edges and gone in some hundredths of a
// second; the grey propellant smoke it turns into, which thins from its rim
// inwards; and the dust the blast lifts off the ground ahead.
//
// Two quads that face the camera, one program, one small noise picture; nothing
// is drawn between two shots. effects.js decides whose shots come here.
import * as THREE from 'three';

export const GUN_FIRE = {
  flame: 0.07,     // s until the last of the flame is out
  gas: 1.5,        // s the smoke lives
  dust: 2.4,       // ...and the dust
  thin: 0.2,       // s, the smoke falls to a third in this time
  thinDust: 0.7,
  throw: 3.2,      // m the cloud is thrown on along the bore
};

// ---- the noise: four soft tileable fields, 128 x 128
const SIDE = 128;
let noiseTex = null;
function noise() {
  if (noiseTex) return noiseTex;
  const out = new Uint8Array(SIDE * SIDE * 4);
  let seed = 7;
  const next = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) >>> 0;
    return (seed >>> 8) / 16777216;
  };
  const sum = new Float32Array(SIDE * SIDE);
  for (let c = 0; c < 4; c++) {
    sum.fill(0);
    let amp = 0.5;
    let total = 0;
    for (let n = 4; n <= 32; n *= 2) {
      const grid = Float32Array.from({ length: n * n }, next);
      const step = n / SIDE;
      for (let y = 0; y < SIDE; y++) {
        const v = y * step;
        const j = Math.floor(v);
        const fy = v - j;
        const wy = fy * fy * (3 - 2 * fy);
        const r0 = j * n;
        const r1 = ((j + 1) % n) * n;
        for (let x = 0; x < SIDE; x++) {
          const u = x * step;
          const i = Math.floor(u);
          const fx = u - i;
          const wx = fx * fx * (3 - 2 * fx);
          const k = (i + 1) % n;
          const a = grid[r0 + i] + (grid[r0 + k] - grid[r0 + i]) * wx;
          const b = grid[r1 + i] + (grid[r1 + k] - grid[r1 + i]) * wx;
          sum[y * SIDE + x] += (a + (b - a) * wy) * amp;
        }
      }
      total += amp;
      amp *= 0.55;
    }
    for (let i = 0; i < sum.length; i++) out[i * 4 + c] = Math.round((sum[i] / total) * 255);
  }
  noiseTex = new THREE.DataTexture(out, SIDE, SIDE, THREE.RGBAFormat);
  noiseTex.wrapS = noiseTex.wrapT = THREE.RepeatWrapping;
  noiseTex.magFilter = THREE.LinearFilter;
  noiseTex.minFilter = THREE.LinearMipmapLinearFilter;
  noiseTex.generateMipmaps = true;
  noiseTex.needsUpdate = true;
  return noiseTex;
}

const VERT = /* glsl */ `
uniform vec3 uAt;
uniform vec3 uBrake;
uniform vec3 uFxSun;
uniform vec2 uSize;
varying vec2 vP;
varying float vY;
varying vec2 vBrake;
varying vec2 vSun;
void main() {
  vP = position.xy * uSize;
  vec4 c = viewMatrix * vec4(uAt, 1.0);
  c.xy += vP;
  vY = uAt.y + viewMatrix[1][0] * vP.x + viewMatrix[1][1] * vP.y;
  vBrake = (viewMatrix * vec4(uBrake, 0.0)).xy;
  vSun = (viewMatrix * vec4(uFxSun, 0.0)).xy;
  gl_Position = projectionMatrix * c;
}
`;

const FRAG = /* glsl */ `
precision highp float;
uniform sampler2D tNoise;
uniform float uAge;
uniform float uSeed;
uniform float uGround;
uniform vec2 uThin;     // how thick the cloud still is; how far it has opened, m
uniform float uFlame;   // 1 while it burns at its hottest, 0 when it is out
uniform vec3 uColor;
uniform vec2 uSize;
uniform vec3 uFxAmb;
uniform vec3 uFxSunCol;
varying vec2 vP;
varying float vY;
varying vec2 vBrake;
varying vec2 vSun;

void main() {
  vec3 light = vec3(0.0);
  float R = uThin.y;
  float above = max(vY - uGround, 0.0);
#ifdef DUST
  // a low wall that rolls out along the ground
  vec2 q = vec2(vP.x, above * 2.6);
  float d = length(q) / R;
  vec2 at = vec2(vP.x, above * 1.7) * 0.075 / (0.5 + 0.1 * R) + uSeed;
#else
  vec2 q = vP;
  float d = length(q) / R;
  vec2 at = q * 0.30 / R + uSeed;
#endif
  // the cloud turns itself inside out: one field bends the other
  vec4 a = texture2D(tNoise, at + vec2(0.02, -0.03) * uAge);
  vec2 bent = at * 2.3 + (a.gb - 0.5) * 0.34 - vec2(0.0, 0.10) * uAge;
  vec4 b = texture2D(tNoise, bent);
  float body = 0.92 - d + (a.r - 0.5) * 1.7 + (b.g - 0.5) * 1.15;
  // it thins from the rim: what is left are shreds
  float worn = 1.0 - uThin.x;
  float dens = max(body - 0.42 * worn, 0.0);
  float alpha = 1.0 - exp(-dens * 2.6 * uThin.x);
  alpha *= smoothstep(1.0, 0.72, max(abs(vP.x) / (0.5 * uSize.x), abs(vP.y) / (0.5 * uSize.y)));
  alpha *= smoothstep(0.0, 0.45, above);
  // lit from the sun's side, in the shadow of its own folds
  vec2 sun = vSun * 0.035;
  float t0 = a.r * 0.6 + b.g * 0.4;
  float t1 = texture2D(tNoise, at + sun).r * 0.6 + texture2D(tNoise, bent + sun * 2.3).g * 0.4;
  float shade = clamp(0.48 + (t0 - t1) * 3.4 - dens * 0.12, 0.05, 1.0);
  vec3 cloud = uColor * (uFxAmb * (0.75 + 0.35 * shade) + uFxSunCol * shade);

#ifndef DUST
  if (uFlame > 0.0) {
    // the brake throws it out to both sides, the rest goes on along the bore,
    // straight away from the eye: a ball with two ragged fans
    float ab = length(vBrake);
    vec2 ax = vBrake / max(ab, 1e-3);
    float s = dot(vP, ax);
    float c = dot(vP, vec2(-ax.y, ax.x));
    // (flatter above than below: the line of sight runs over it)
    if (vP.y > 0.0) c *= 1.45;
    float k = 0.62 + 0.55 * smoothstep(0.0, 0.035, uAge);
    // (the gas runs outwards: the pattern is drawn apart from the middle)
    vec2 f0 = vec2(s * 0.24, c * 0.40) / (k * (0.8 + 9.0 * uAge)) + uSeed * vec2(1.0, 2.0);
    vec4 n0 = texture2D(tNoise, f0);
    vec4 n1 = texture2D(tNoise, f0 * 2.7 + (n0.rg - 0.5) * 0.5);
    float ball = length(vec2(s * 0.85, c)) / (0.72 * k);
    float fan = length(vec2(max(abs(s) - 0.15, 0.0) / (1.75 * k * ab + 0.1), c / ((0.20 + 0.34 * abs(s)) * k)));
    float f = 1.0 - min(ball, fan) + (n0.b - 0.5) * 1.9 + (n1.r - 0.5) * 1.5;
    // (it cools as it opens: white first, then orange, a dull red last)
    f = smoothstep(-0.05, 1.15, f) * (0.35 + 0.65 * uFlame) - 0.5 * (1.0 - uFlame);
    // dull red where it is torn, straw yellow within, white in the heart alone
    light = vec3(1.0, 0.27, 0.05) * 1.0 * smoothstep(0.02, 0.30, f)
      + vec3(1.0, 0.58, 0.20) * 1.15 * smoothstep(0.24, 0.66, f)
      + vec3(1.0, 0.84, 0.58) * 2.4 * smoothstep(0.68, 1.0, f);
    // the haze and the smoke around it take the glare
    float near = exp(-length(vP * vec2(0.8, 1.0)) / 1.1) * uFlame;
    light += vec3(1.0, 0.50, 0.20) * 0.30 * near;
    // (the eye is wider open at dusk, the picture is developed for that)
    light *= 0.35 + 0.65 * smoothstep(0.0, 0.8, dot(uFxAmb + uFxSunCol, vec3(0.2126, 0.7152, 0.0722)));
    cloud += vec3(1.0, 0.46, 0.18) * 0.7 * near * (0.4 + t0);
    alpha *= 1.0 - smoothstep(0.1, 0.5, f);
  }
#endif
  gl_FragColor = vec4(light + cloud * alpha, alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

export class GunFire {
  // shared: the light of the day as effects.js keeps it (uFxSun, uFxAmb, ...)
  constructor(scene, shared) {
    this.age = Infinity;
    this.fresh = false;
    this.at = new THREE.Vector3();
    this.dir = new THREE.Vector3(0, 0, 1);
    this.wind = new THREE.Vector3();
    this.geometry = new THREE.PlaneGeometry(1, 1);
    const part = (dust) => {
      const m = new THREE.Mesh(this.geometry, new THREE.ShaderMaterial({
        name: dust ? 'gunFireDust' : 'gunFire',
        defines: dust ? { DUST: '' } : {},
        uniforms: {
          tNoise: { value: noise() },
          uAt: { value: new THREE.Vector3() },
          uBrake: { value: new THREE.Vector3(1, 0, 0) },
          uSize: { value: new THREE.Vector2(1, 1) },
          uAge: { value: 0 },
          uSeed: { value: 0 },
          uGround: { value: -1e5 },
          uThin: { value: new THREE.Vector2(1, 1) },
          uFlame: { value: 0 },
          uColor: { value: new THREE.Vector3(0.5, 0.5, 0.48) },
          uFxSun: shared.uFxSun,
          uFxAmb: shared.uFxAmb,
          uFxSunCol: shared.uFxSunCol,
        },
        vertexShader: VERT,
        fragmentShader: FRAG,
        transparent: true,
        depthWrite: false,
        fog: false,
        // colour is added, the cloud covers what is behind it
        blending: THREE.CustomBlending,
        blendSrc: THREE.OneFactor,
        blendDst: THREE.OneMinusSrcAlphaFactor,
        blendSrcAlpha: THREE.ZeroFactor,
        blendDstAlpha: THREE.OneFactor,
      }));
      m.frustumCulled = false;
      m.castShadow = m.receiveShadow = false;
      m.raycast = () => {};
      m.renderOrder = 6;
      m.visible = false;
      m.name = m.material.name;
      scene.add(m);
      return m;
    };
    this.gas = part(false);
    this.dust = part(true);
  }

  // groundY: null when it is out of the blast's reach
  fire(pos, dir, side, groundY, smokeColor, dustColor, dusty, windX, windZ) {
    this.age = 0;
    this.fresh = true;
    this.at.copy(pos);
    this.dir.copy(dir);
    this.wind.set(windX, 0, windZ);
    const g = this.gas.material.uniforms;
    g.uBrake.value.copy(side);
    // (its own dice: the battle's must fall as they would without a glass)
    this.turn = ((this.turn || 0) + 0.381966) % 1;
    g.uSeed.value = this.turn;
    g.uGround.value = groundY ?? -1e5;
    g.uColor.value.copy(smokeColor);
    const d = this.dust.material.uniforms;
    this.dusty = groundY == null ? 0 : dusty;
    d.uGround.value = groundY ?? -1e5;
    d.uSeed.value = this.turn * 0.7 + 0.2;
    d.uColor.value.copy(dustColor);
    this._pose();
  }

  _pose() {
    const t = this.age;
    const C = GUN_FIRE;
    const gas = t < C.gas;
    this.gas.visible = gas;
    if (gas) {
      const u = this.gas.material.uniforms;
      const open = 1 - Math.exp(-t * 7);
      const R = 0.75 + 1.7 * open + 0.7 * t;
      u.uAge.value = t;
      u.uAt.value.copy(this.at).addScaledVector(this.dir, 0.3 + C.throw * open).addScaledVector(this.wind, t);
      u.uAt.value.y += 0.25 * t;
      const end = Math.min(1, (C.gas - t) / 0.5);
      u.uThin.value.set((0.12 + 0.88 * Math.exp(-t / C.thin)) * Math.min(1, 0.25 + t / 0.03) * end, R);
      const f = Math.max(0, 1 - t / C.flame);
      u.uFlame.value = f > 0 ? Math.pow(f, 0.7) : 0;
      const w = Math.max(5.2, R * 3.2);
      u.uSize.value.set(w, w);
    }
    const dust = this.dusty > 0.05 && t < C.dust;
    this.dust.visible = dust;
    if (dust) {
      const u = this.dust.material.uniforms;
      const open = 1 - Math.exp(-t * 4.5);
      const R = 1.2 + 4.2 * open + 0.4 * t;
      u.uAge.value = t;
      u.uAt.value.copy(this.at).addScaledVector(this.dir, 1.5 + 4.5 * open).addScaledVector(this.wind, t * 0.6);
      u.uAt.value.y = u.uGround.value + 1.1;
      const end = Math.min(1, (C.dust - t) / 0.8);
      u.uThin.value.set(this.dusty * (0.1 + 0.9 * Math.exp(-t / C.thinDust)) * Math.min(1, t / 0.05) * end, R);
      u.uSize.value.set(R * 3, 4.4);
    }
  }

  // The battles fire before they update: the first frame shows the shot at 0.
  update(dt) {
    if (this.age === Infinity) return;
    if (this.fresh) this.fresh = false;
    else this.age += dt;
    if (this.age > GUN_FIRE.dust) {
      this.clear();
      return;
    }
    this._pose();
  }

  clear() {
    this.age = Infinity;
    this.gas.visible = this.dust.visible = false;
  }

  dispose() {
    for (const m of [this.gas, this.dust]) {
      m.removeFromParent();
      m.material.dispose();
    }
    this.geometry.dispose();
  }
}
