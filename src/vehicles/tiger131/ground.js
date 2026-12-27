// Tiger 131: the shade it lays on the ground around itself.
//
// Fifty-seven tons of plate half a metre over the soil take most of the sky
// away under them and a good part of it for two metres around. No shadow map
// shows that (it knows the sun only) and the screen-space pass looks no further
// than a few centimetres, so on snow, under cloud and in the hangar the tank
// hovered. Here every point of a patch of ground knows how much sky the tank
// leaves it; what that is worth depends on how much of the light is sky:
//
//   light(with the tank) / light(without) = (sun * s + sky * v) / (sun * s + sky)
//
// s: does the sun reach the point past the tank (the tank's own shadow map),
// v: the open share of the sky (a table worked out once from plain boxes).
import * as THREE from 'three';
import { terrainHeight } from '../../world/terrain.js';

// the patch, model frame, and the table over it
const LO = [-4.4, -5.6];
const HI = [4.4, 6.0];
const CELL = 0.1;
// the tank as the ground sees it: [x0, y0, z0, x1, y1, z1]
const BOXES = [
  [0.92, 0, -2.25, 1.8, 0.98, 3.2], [-1.8, 0, -2.25, -0.92, 0.98, 3.2], // tracks
  [-0.92, 0.47, -2.5, 0.92, 1.2, 3.1],                                    // tub
  [-1.85, 0.98, -2.5, 1.85, 1.8, 2.5], [-1.85, 0.98, 2.5, 1.85, 1.15, 3.35], // sponsons, nose
  [-1.08, 1.85, -1.4, 1.08, 2.65, 1.3],                                   // turret
];
const SEGS = [10, 14];
const LIFT = 0.035; // m over the ground: the drawn mesh is a few centimetres off
const FADE = [140, 260]; // m from the eye

let table = null;
// open share of the sky, one byte a cell; the tank is as good as symmetric
function skyLeft() {
  if (table) return table;
  const w = Math.round((HI[0] - LO[0]) / CELL);
  const h = Math.round((HI[1] - LO[1]) / CELL);
  // directions spread evenly by what they bring to level ground
  const dirs = [];
  const n = 72;
  for (let i = 0; i < n; i++) {
    const r = Math.sqrt((i + 0.5) / n);
    const a = i * 2.399963;
    dirs.push([r * Math.cos(a), Math.sqrt(1 - r * r), r * Math.sin(a)]);
  }
  const meets = (x, z, d) => {
    for (const b of BOXES) {
      let t0 = 0;
      let t1 = Infinity;
      const p = [x, 0.01, z];
      for (let k = 0; k < 3; k++) {
        const q = Math.abs(d[k]) < 1e-6 ? 1e-6 : d[k];
        const u = (b[k] - p[k]) / q;
        const v = (b[k + 3] - p[k]) / q;
        t0 = Math.max(t0, Math.min(u, v));
        t1 = Math.min(t1, Math.max(u, v));
      }
      if (t0 < t1) return true;
    }
    return false;
  };
  const raw = new Float32Array(w * h);
  for (let j = 0; j < h; j++) {
    for (let i = 0; i * 2 < w; i++) {
      const x = LO[0] + (i + 0.5) * CELL;
      const z = LO[1] + (j + 0.5) * CELL;
      let open = 0;
      for (const d of dirs) if (!meets(x, z, d)) open++;
      raw[j * w + i] = raw[j * w + w - 1 - i] = open / n;
    }
  }
  // the few directions leave steps: smooth them over 30 cm, and let the whole
  // run out before the edge of the patch
  const data = new Uint8Array(w * h);
  for (let j = 0; j < h; j++) {
    for (let i = 0; i < w; i++) {
      let s = 0;
      let k = 0;
      for (let b = -1; b <= 1; b++) {
        for (let a = -1; a <= 1; a++) {
          const y = j + b;
          const x = i + a;
          if (x < 0 || y < 0 || x >= w || y >= h) continue;
          const g = (2 - Math.abs(a)) * (2 - Math.abs(b));
          s += raw[y * w + x] * g;
          k += g;
        }
      }
      const e = Math.min(1, (Math.min(i, j, w - 1 - i, h - 1 - j) * CELL) / 1.1);
      data[j * w + i] = Math.round(255 * (1 - (1 - s / k) * e * e * (3 - 2 * e)));
    }
  }
  table = { w, h, data };
  return table;
}

const VERT = /* glsl */ `
uniform mat4 tShM;
varying vec3 vTs;
varying vec2 vAt;
varying float vFar;
void main() {
  vAt = uv;
  vTs = (tShM * vec4(position, 1.0)).xyz;
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  vFar = -mv.z;
  gl_Position = projectionMatrix * mv;
}
`;
const FRAG = /* glsl */ `
uniform sampler2D tSky;
uniform highp sampler2DShadow tShMap;
uniform float tShOn;
uniform float uShare;
uniform float uEnc;
varying vec3 vTs;
varying vec2 vAt;
varying float vFar;
float sun() {
  if (tShOn < 0.5 || any(lessThan(vTs, vec3(0.01, 0.01, 0.0))) || any(greaterThan(vTs, vec3(0.99, 0.99, 1.0)))) return 1.0;
  float k = 0.0;
  for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) {
    k += textureLod(tShMap, vec3(vTs.xy + (vec2(float(i), float(j)) - 1.0) * 0.004, vTs.z - 0.0015), 0.0);
  }
  return k / 9.0;
}
void main() {
  // (the lit ground around sends a little back in under the belly)
  float v = mix(0.2, 1.0, texture2D(tSky, vAt).r);
  float s = sun() * (1.0 - uShare);
  float a = 1.0 - (s + uShare * v) / (s + uShare);
  a *= 1.0 - smoothstep(${FADE[0].toFixed(1)}, ${FADE[1].toFixed(1)}, vFar);
  // laid straight on the canvas it blends in sRGB values, not in light
  gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0 - pow(1.0 - a, uEnc));
}
`;

const IDENT = new THREE.Matrix4();

/**
 * One material for every patch of a renderer. blank: a depth texture that
 * compares, bound while a tank has no shadow map of its own.
 */
export function groundMaterial(blank) {
  const t = skyLeft();
  const tex = new THREE.DataTexture(t.data, t.w, t.h, THREE.RedFormat);
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  const m = new THREE.ShaderMaterial({
    uniforms: {
      tSky: { value: tex }, tShMap: { value: blank }, tShOn: { value: 0 }, tShM: { value: new THREE.Matrix4() },
      uShare: { value: 0.35 }, uEnc: { value: 1 },
    },
    vertexShader: VERT,
    fragmentShader: FRAG,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -4,
  });
  m.name = 'tiger ground shade';
  m.toneMapped = false;
  m.onBeforeRender = (renderer, scene, camera, geometry, object) => {
    const u = m.uniforms;
    const rig = object.userData.rig;
    const sh = rig && rig.tankShadow;
    const on = !!(sh && sh.ready && sh.renderer === renderer);
    u.tShOn.value = on ? 1 : 0;
    u.tShMap.value = on ? sh.map : blank;
    u.tShM.value.copy(on ? sh.matrix : IDENT);
    const rt = renderer.getRenderTarget();
    const cs = rt ? rt.texture.colorSpace : renderer.outputColorSpace;
    u.uEnc.value = cs === THREE.SRGBColorSpace ? 1 / 2.2 : 1;
    m.uniformsNeedUpdate = true; // the next tank's numbers are others
  };
  m.addEventListener('dispose', () => tex.dispose());
  return m;
}

const _p = new THREE.Vector3();
// The patch of one tank, a child of the rig's hull node. In a battle it follows
// the ground, in the hangar the floor is flat.
export class GroundShade {
  constructor(rig, material, flat) {
    this.flat = flat;
    this.last = new Float32Array(16).fill(NaN);
    const [w, h] = [HI[0] - LO[0], HI[1] - LO[1]];
    const geo = new THREE.PlaneGeometry(w, h, flat ? 1 : SEGS[0], flat ? 1 : SEGS[1]);
    geo.rotateX(-Math.PI / 2);
    geo.translate((LO[0] + HI[0]) / 2, 0, (LO[1] + HI[1]) / 2);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      p.setY(i, 0.01 + (flat ? 0.012 : LIFT));
      geo.attributes.uv.setXY(i, (p.getX(i) - LO[0]) / w, (p.getZ(i) - LO[1]) / h);
    }
    geo.deleteAttribute('normal');
    if (!flat) p.setUsage(THREE.DynamicDrawUsage);
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0.2), 8.5);
    const o = new THREE.Mesh(geo, material);
    o.name = 'contactShadow';
    o.userData.rig = rig;
    o.renderOrder = -1;
    o.castShadow = o.receiveShadow = false;
    o.raycast = () => {};
    this.mesh = o;
  }

  // lay it on the ground under the tank, when that has moved
  update() {
    const o = this.mesh;
    if (this.flat || !o.parent) return;
    o.parent.updateWorldMatrix(true, false);
    const e = o.parent.matrixWorld.elements;
    let same = true;
    for (let i = 0; i < 16; i++) {
      if (!(Math.abs(e[i] - this.last[i]) < 0.002)) same = false;
    }
    if (same) return;
    this.last.set(e);
    const p = o.geometry.attributes.position;
    const up = Math.max(0.3, e[5]);
    for (let i = 0; i < p.count; i++) {
      _p.set(p.getX(i), 0, p.getZ(i)).applyMatrix4(o.parent.matrixWorld);
      p.setY(i, (terrainHeight(_p.x, _p.z) + LIFT - _p.y) / up);
    }
    p.needsUpdate = true;
  }

  dispose() {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
  }
}
