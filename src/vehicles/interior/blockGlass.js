// The thick glass a crewman looks through with the lids shut: a laminated block
// in its steel box, and behind it the slit in the armour.
//
// WHAT MAKES IT READ AS GLASS (looked up on photographs taken through such
// blocks, not on photographs of them):
//   - the eye is used to the inside, so the world is about a stop too bright,
//     the sky nearly white, the ground pale;
//   - it is a TUNNEL. The world stands small at its far end, and the walls of
//     the slit catch the daylight, brightest right at the opening; its lower lip
//     is a thin, nearly white line;
//   - glass is only seen by what it does: haze, a stain that creeps in from the
//     rim, the bright cabin mirrored in its face, the polished sides that show
//     the slit once more, dark and squeezed.
//
// Everything is solved per pixel in the window's own frame, in millimetres: x, y
// in the pane, z out of the vehicle, z = 0 the face towards the crewman. A ray
// goes from the eye through the pane, bends into the glass, may be thrown back
// by a side of the block, and leaves through the mouth of the slit (z = mouth)
// and its outer edge (z = out). So the frame, the mouth and the outer edge slide
// against each other and against the landscape when the head moves, each at its
// own depth: that is where the thickness comes from.
//
// Two draws a pane, straight over the finished world (and a third for the blurred
// edge of its frame):
//   dim   world x 2 x colour: what the glass lets through (and the bright eye)
//   add   world + colour: walls, haze, mirror images
// Both hold to the layer's depth (common.js), so modelled parts of the
// compartment in front of the pane cover it.
//
// The light on the walls and the mirror images come from a small copy of the
// world that is already drawn (WorldCopy). Where there is none (the plain
// renderer of the low tier) two colours stand for the sky and the ground.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';
import { ORDER_HOLE, ORDER_GLASS, ORDER_FX } from './common.js';

// One table for the look. [M] measured, [A] chosen by eye against photographs.
export const GLASS = {
  index: 1.52,          // [M] ordinary plate glass
  clear: [0.99, 1.0, 0.95], // [A] colour of what is let through
  bright: 2.8,          // [A] the eye used to the cabin sees the world this much brighter
  haze: 0.06,           // [A] milk over the whole pane, share of the mean light
  stain: 0.62,          // [A] the olive rim of a block some months old
  edge: 0.55,           // [A] mm, softness of the slit's outer edge
  mouth: 1.5,           // [A] mm, ...of its mouth, which is nearer
  frame: 2.6,           // [A] mm, ...of the rim of the pane, a hand's breadth from the eye
  mirror: 0.42,         // [A] what the sides of the block throw back
};

const VERT = /* glsl */ `
uniform float uK;
uniform float uIA;
uniform float uIB;
uniform sampler2D tWorld;
uniform float uHasWorld;
uniform vec3 uSkyCol;
uniform vec3 uGroundCol;
varying vec3 vP;
varying vec3 vSky;
varying vec3 vGround;
varying vec3 vMean;
void main() {
  // (a hair before the hole, which has the same place and stamps its depth)
  vec3 p = position - vec3(0.0, 0.0, 0.0004);
  vP = p * 1000.0;
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float zi = uIA * mv.z + uIB;
  gl_Position.z = -gl_Position.w + (zi + gl_Position.w) * uK;
  vSky = uSkyCol;
  vGround = uGroundCol;
  if (uHasWorld > 0.5) {
    vec3 a = textureLod(tWorld, vec2(0.3, 0.86), 5.0).rgb;
    vec3 b = textureLod(tWorld, vec2(0.7, 0.86), 5.0).rgb;
    vSky = mix(max(a, b), uSkyCol, 0.35);
    vGround = 0.5 * (textureLod(tWorld, vec2(0.35, 0.2), 5.0).rgb + textureLod(tWorld, vec2(0.65, 0.2), 5.0).rgb);
  }
  vMean = 0.5 * (vSky + vGround);
}
`;

const FRAG = /* glsl */ `
precision highp float;
uniform vec3 uEye;      // the eye, mm, z < 0
uniform vec4 uPane;     // half width, half height of the clear opening; radius; gap of this quad before the face
uniform vec4 uStack;    // thickness of the glass, z of the slit's mouth, z of its outer edge, index
uniform vec3 uSlit;     // half width, half height, radius of the ends
uniform vec2 uAxis;     // height of its centre, at the mouth and at the outer edge
uniform vec4 uSoft;     // edge, mouth, frame (mm), mm per pixel at 1 mm from the eye
uniform vec4 uAge;      // haze, stain, mirror, scratches
uniform vec3 uClear;
uniform float uBright;
uniform vec4 uCabin;    // light of the compartment, and how much of it the pane mirrors
uniform vec4 uVane;     // x, half thickness, z, strength
uniform vec3 uPaint;    // the armour inside the slit
uniform float uSeed;
uniform float uGain;
uniform mat4 uDir;      // a direction in the pane's frame to the clip space of the world's camera
uniform sampler2D tWorld;
uniform float uHasWorld;
varying vec3 vP;
varying vec3 vSky;
varying vec3 vGround;
varying vec3 vMean;

float h21(vec2 p) { vec3 a = fract(vec3(p.xyx) * 0.1031); a += dot(a, a.yzx + 33.33); return fract((a.x + a.y) * a.z); }
float vn(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}
float rbox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
vec2 rgrad(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  vec2 g = q.x > 0.0 && q.y > 0.0 ? normalize(q) : (q.x > q.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0));
  return g * vec2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0);
}

void main() {
  vec3 d = vP - uEye;
  vec2 s = d.xy / d.z;
  vec2 p0 = vP.xy + s * uPane.w;
  float px = uSoft.w * -uEye.z;                       // mm a pixel covers on the pane
  float dIn = rbox(p0, uPane.xy, uPane.z);

  // into the glass, and off its polished sides
  float n = uStack.w;
  vec2 sg = s / sqrt(n * n * (1.0 + dot(s, s)) - dot(s, s));
  vec2 p1 = p0 + sg * uStack.x;
  vec2 B = uPane.xy + vec2(2.0, 2.5);
  vec2 over = abs(p1) - B;
  vec2 hit = step(0.0, over);
  float side = max(hit.x, hit.y);
  // where on the side it struck: 0 at the crewman's face, 1 at the far one
  vec2 zh = clamp((B - abs(p0)) / max(abs(sg * uStack.x), vec2(1e-3)), 0.0, 1.0);
  float deep = min(hit.x > 0.5 ? zh.x : 1.0, hit.y > 0.5 ? zh.y : 1.0);
  vec2 sgn = vec2(p1.x < 0.0 ? -1.0 : 1.0, p1.y < 0.0 ? -1.0 : 1.0);
  p1 = mix(p1, sgn * (B - over), hit);
  vec2 so = mix(s, -s, hit);

  // on through the air: the mouth of the slit, its outer edge
  vec2 pa = p1 + so * (uStack.y - uStack.x) - vec2(0.0, uAxis.x);
  vec2 pb = p1 + so * (uStack.z - uStack.x) - vec2(0.0, uAxis.y);
  float blur = 1.0 + side * 3.0;
  float da = rbox(pa, uSlit.xy + 0.8, uSlit.z + 0.8);
  float db = rbox(pb, uSlit.xy, uSlit.z);
  float far = px * (uStack.z - uEye.z) / -uEye.z;
  float eb = max(uSoft.x * blur, far);
  float ea = max(uSoft.y * blur, far);
  float mouth = 1.0 - smoothstep(-ea, ea, da);
  float open = mouth * (1.0 - smoothstep(-eb, eb, db));

  // the walls of the slit: how far out the ray met them, and which way they face
  float t = da < 0.0 ? clamp(-da / max(db - da, 1e-3), 0.0, 1.0) : 0.0;
  float len = uStack.z - uStack.y;
  float back = (1.0 - t) * len;                       // mm in from the outer edge
  vec2 g = -rgrad(mix(pa, pb, t), uSlit.xy, uSlit.z);  // into the opening
  // brushed paint: long soft marks, a few chips at the outer edge
  float grit = vn(vec2(pb.x * 0.10, back * 0.30) + uSeed) * 0.55 + vn(vec2(pb.x * 0.45, back * 0.12) + uSeed) * 0.3 + vn(pb * 1.1 + back) * 0.15;
  float chip = smoothstep(0.62, 0.74, vn(vec2(pb.x * 0.22 + pb.y * 0.4, back * 0.5) + uSeed * 2.0)) * exp(-back / 5.0);
  // (the eye takes the light of the day for white: hardly any blue on the steel)
  vec3 sky = mix(vSky, vec3(dot(vSky, vec3(0.3, 0.5, 0.2))) * vec3(1.04, 1.0, 0.94), 0.72);
  vec3 sees = mix(vGround * 0.55, sky, 0.5 + 0.5 * g.y);
  // a wall lit through its own open end: it sees less and less of the outside
  // (the floor of the slit has the sky straight above its edge, the roof only the
  // pale ground)
  float lit = (0.42 + 0.95 * smoothstep(-0.2, 0.9, g.y)) * exp(-back / 30.0) + 1.1 * smoothstep(-0.3, 0.9, g.y) * exp(-back / 9.0);
  lit *= 1.0 - 0.55 * smoothstep(0.55, 1.0, -g.y) * exp(-back / 6.0);
  vec3 wall = uPaint * sees * lit * (0.72 + 0.52 * grit) * (1.0 - 0.45 * chip);
  // its outer edge is broken and looks at the sky: the lip
  float lip = exp(-back / 1.6) * smoothstep(0.15, 0.95, g.y);
  float rimB = exp(-back / 1.3) * (1.0 - smoothstep(0.2, 0.9, abs(g.y)));
  wall += sky * (lip * 2.4 + rimB * 0.35) * (0.7 + 0.6 * grit);
  // the ends are ground bright by the cutter and stand in the sky's light
  wall += sky * vec3(1.05, 1.0, 0.86) * 0.32 * smoothstep(0.3, 0.9, abs(g.x)) * smoothstep(-0.9, 0.7, g.y) * exp(-back / 40.0) * (0.7 + 0.6 * grit);

  // the armour round the mouth, seen through the whole block
  float up = da > 0.0 ? smoothstep(-6.0, 6.0, pa.y) : 1.0;
  float streak = vn(vec2(pa.x * 0.02, pa.y * 0.4) + uSeed * 3.0) * 0.6 + vn(vec2(pa.x * 0.05 + pa.y * 0.1, pa.y * 0.8) + uSeed) * 0.4;
  float dd = max(da, 0.0);
  vec3 face = vMean * (0.15 * up * (0.22 + 0.78 * smoothstep(0.0, 6.0, dd)) * exp(-dd / 34.0) * (0.6 + 0.8 * streak) + 0.006);
  face += vMean * 0.05 * exp(-dd / 1.8) * (1.0 - up);

  vec3 seen = mix(face, wall, mouth) * (1.0 - open);
  vec3 T = vec3(open);

  // thrown back by a side: dark, squeezed, and the world in it is a blur
  float back1 = uAge.z * (0.35 + 0.65 * deep);
  if (side > 0.5) {
    vec4 q = uDir * vec4(so, 1.0, 0.0);
    vec2 uv = clamp(0.5 + 0.5 * q.xy / max(q.w, 1e-3), vec2(0.02), vec2(0.98));
    vec3 w = uHasWorld > 0.5 ? textureLod(tWorld, uv, 2.6).rgb : mix(vGround, vSky, smoothstep(-0.02, 0.03, so.y));
    seen = (seen + w * open) * back1 * vec3(0.86, 1.0, 0.80);
    // the sheets of the laminate: a breath of light where they are glued
    float ln = abs(fract(deep * 5.0) - 0.5) * 2.0;
    seen += vMean * vec3(0.030, 0.034, 0.024) * (0.35 + 0.65 * deep) * (1.0 + 0.35 * smoothstep(0.86, 1.0, ln));
    T = vec3(0.0);
  }
  // the ground edge between a side and the far face: a dull line, out of focus
  float arris = max(over.x, over.y);
  seen *= 1.0 - 0.75 * exp(-abs(arris) / ((side > 0.5 ? 3.4 : 1.6) * (0.6 + 0.8 * vn(p1 * 0.12 + uSeed))));
  T *= 1.0 - 0.6 * exp(-abs(arris) / 1.1);

  // ---- the pane itself
  float e = max(-dIn, 0.0);
  float nz = vn(p0 * 0.22 + uSeed) * 0.65 + vn(p0 * 0.8 + uSeed) * 0.35;
  vec2 cr = smoothstep(vec2(20.0), vec2(0.0), uPane.xy - abs(p0));
  float corner = cr.x * cr.y;
  float st = uAge.y * clamp(exp(-e / (0.7 + 3.6 * nz * nz)) + corner * (0.25 + 0.6 * nz) * 0.8, 0.0, 1.0);
  T *= mix(vec3(1.0), vec3(0.55, 0.50, 0.16), st);
  seen *= mix(vec3(1.0), vec3(0.75, 0.68, 0.30), st);
  seen += vMean * vec3(0.085, 0.075, 0.018) * st;
  // milk: thicker to one side, in slow clouds
  float cloud = vn(p0 * 0.03 + uSeed * 1.7);
  float haze = uAge.x * (0.55 + 0.9 * smoothstep(-0.9, 1.0, p0.x / uPane.x * (fract(uSeed) > 0.5 ? 1.0 : -1.0) + (cloud - 0.5) * 1.4));
  T *= 1.0 - 0.5 * haze;
  vec3 A = seen + vMean * vec3(0.97, 1.0, 0.95) * haze * (0.30 + 0.70 * open + 0.25 * mouth);
  // bubbles sit in a few clusters under the long edges, out of focus so near
  vec2 bc = floor(p0 / 1.7);
  float br = h21(bc + uSeed);
  float bs = h21(bc + 5.3);
  vec2 bo = (vec2(h21(bc + 3.1), h21(bc + 7.7)) - 0.5) * 0.9;
  float el = uPane.y - abs(p0.y);
  float row = smoothstep(7.5, 1.5, el + 3.0 * vn(vec2(p0.x * 0.3, uSeed))) * smoothstep(0.60, 0.85, vn(vec2(p0.x * 0.07 + uSeed, sign(p0.y) * 4.0 + uSeed))) * step(8.0, uPane.x - abs(p0.x));
  float bub = step(1.0 - 0.6 * row, br) * (0.15 + 0.85 * bs * bs) * exp(-dot(p0 - (bc + 0.5) * 1.7 - bo, p0 - (bc + 0.5) * 1.7 - bo) / (0.05 + 0.22 * bs));
  A += vMean * bub * 0.16 * uAge.w;
  // two or three fine scratches that catch the light
  for (int i = 0; i < 3; i++) {
    float k = float(i) + uSeed * 7.0;
    float an = (h21(vec2(k, 2.0)) - 0.5) * 1.3;
    vec2 o = (vec2(h21(vec2(k, 5.0)), h21(vec2(k, 9.0))) - 0.5) * uPane.xy * 1.5;
    vec2 u = vec2(cos(an), sin(an));
    vec2 q = p0 - o;
    float along = dot(q, u);
    float across = abs(dot(q, vec2(-u.y, u.x)) + 0.006 * along * along * 0.2);
    float L = 5.0 + 10.0 * h21(vec2(k, 11.0));
    A += vMean * 0.045 * uAge.w * (1.0 - smoothstep(0.0, 0.35 + px, across)) * (1.0 - smoothstep(0.4 * L, L, abs(along)));
  }
  // the lit compartment in the face of the pane, his own head dark before it,
  // and once more, weaker, in the block behind its gap
  float c1 = 1.0 / sqrt(1.0 + dot(s, s));
  float fr = 0.043 + 0.957 * pow(1.0 - c1, 5.0);
  vec2 r1 = p0 + s * 260.0;
  float room = smoothstep(0.25, 0.8, vn(r1 * 0.011 + uSeed)) + 0.6 * smoothstep(0.1, 0.9, r1.y / 260.0);
  float head = smoothstep(16.0, 34.0, length((p0 - uEye.xy) * vec2(1.0, 0.8)));
  A += uCabin.rgb * uCabin.w * fr * room * mix(0.35, 1.0, head);

  // the vane ahead of the front slit: a wire, far too near to be sharp
  if (uVane.w > 0.0 && side < 0.5) {
    vec2 pv = p1 + so * (uVane.z - uStack.x);
    float bar = uVane.w * (1.0 - smoothstep(uVane.y * 0.2, uVane.y + 1.1, abs(pv.x - uVane.x)));
    T *= 1.0 - bar;
    A += vMean * 0.05 * bar * open;
  }

  // the rim of the pane lies a hand's breadth from the eye: it is a blur
  float rim = smoothstep(uSoft.z * 0.15, -uSoft.z, dIn);
  T *= rim;
  A *= rim;
#ifdef DIM
  // blended as 2 x colour x world, so that a clamped target can still brighten
  gl_FragColor = vec4(linearToOutputTexel(vec4(T * uClear * uBright, 1.0)).rgb * 0.5, 1.0);
#else
  gl_FragColor = vec4(A * uGain + (h21(gl_FragCoord.xy) - 0.5) * 0.0016 * vMean, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
#endif
}
`;

// The edge of the steel frame, a hand's breadth from an eye that looks at the
// horizon: dst x colour, dark on the edge and gone a few millimetres either side.
const RIM_VERT = /* glsl */ `
uniform float uK;
uniform float uIA;
uniform float uIB;
varying vec2 vP;
void main() {
  vP = position.xy * 1000.0;
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * mv;
  float zi = uIA * mv.z + uIB;
  gl_Position.z = -gl_Position.w + (zi + gl_Position.w) * uK;
}
`;
const RIM_FRAG = /* glsl */ `
precision highp float;
uniform vec4 uPane;
uniform float uWide;
varying vec2 vP;
void main() {
  vec2 q = abs(vP) - uPane.xy + uPane.z;
  float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - uPane.z;
  float k = smoothstep(0.0, uWide, abs(d));
  gl_FragColor = vec4(vec3(mix(0.22, 1.0, k)), 1.0);
}
`;
const RIM = 4; // [A] mm

// ---------------------------------------------------------------------------
// a small copy of the world
// ---------------------------------------------------------------------------
// The layer is drawn last, so at its first draw the buffer it goes into holds the
// finished world (after the opaque half when that buffer is multisampled: three
// resolved it there). A quarter of its size with every smaller step, once a frame
// and only while a pane is up. Nothing is read back.
const COPY_VS = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const COPY_FS = /* glsl */ `
uniform sampler2D tSrc;
uniform vec2 uStep;
varying vec2 vUv;
void main() {
  vec3 a = min(texture2D(tSrc, vUv + uStep * vec2(-1.0, -1.0)).rgb, 6.0) + min(texture2D(tSrc, vUv + uStep * vec2(1.0, -1.0)).rgb, 6.0)
    + min(texture2D(tSrc, vUv + uStep * vec2(-1.0, 1.0)).rgb, 6.0) + min(texture2D(tSrc, vUv + uStep * vec2(1.0, 1.0)).rgb, 6.0);
  gl_FragColor = vec4(a * 0.25, 1.0);
}`;

export class WorldCopy {
  constructor() {
    this.target = null;
    this.quad = new FullScreenQuad(new THREE.ShaderMaterial({
      name: 'blockGlassCopy',
      uniforms: { tSrc: { value: null }, uStep: { value: new THREE.Vector2() } },
      vertexShader: COPY_VS, fragmentShader: COPY_FS, depthTest: false, depthWrite: false, toneMapped: false,
    }));
    this.ok = true;    // false after a failure: the two colours stand in
    this.live = false; // this frame's picture is in it
  }

  // what the compiler needs to know of it ahead of the first look
  get mesh() {
    return this.quad ? this.quad._mesh : null;
  }

  get texture() {
    return this.live && this.target ? this.target.texture : null;
  }

  // From inside a render, before the first draw of the layer.
  take(renderer) {
    this.live = false;
    const rt = renderer.getRenderTarget();
    if (!this.ok || !rt || !rt.texture || rt.texture.type !== THREE.HalfFloatType || renderer.xr.isPresenting) return;
    const w = Math.max(64, rt.width >> 2);
    const h = Math.max(36, rt.height >> 2);
    try {
      if (!this.target) {
        this.target = new THREE.WebGLRenderTarget(w, h, {
          type: THREE.HalfFloatType, depthBuffer: false, stencilBuffer: false, generateMipmaps: true,
          minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
        });
      } else if (this.target.width !== w || this.target.height !== h) this.target.setSize(w, h);
      const u = this.quad.material.uniforms;
      u.tSrc.value = rt.texture;
      u.uStep.value.set(1 / rt.width, 1 / rt.height);
      const auto = renderer.autoClear;
      const shadows = renderer.shadowMap.autoUpdate;
      renderer.autoClear = false;
      renderer.shadowMap.autoUpdate = false;
      try {
        renderer.setRenderTarget(this.target);
        this.quad.render(renderer);
      } finally {
        u.tSrc.value = null;
        renderer.setRenderTarget(rt);
        renderer.autoClear = auto;
        renderer.shadowMap.autoUpdate = shadows;
      }
      this.live = true;
    } catch (e) {
      this.ok = false;
    }
  }

  dispose() {
    if (this.target) this.target.dispose();
    if (this.quad) {
      this.quad.material.dispose();
      this.quad.dispose();
    }
    this.target = this.quad = null;
    this.live = false;
  }
}

// ---------------------------------------------------------------------------
// where the pane really is
// ---------------------------------------------------------------------------
const FACE = 0.0022;   // m: a hit this close to the face is the face
const REACH = 0.034;   // m: the face is looked for this far either side of the stated place

/**
 * The clear opening of a pane, read off the modelled parts round it: rays along
 * its axis, from the crewman's side. `parts`: [{ geometry, offset [x, y, z] }] in
 * the window's frame of the tank; `w`: the window as the definition states it.
 * Returns { x, y, z (m, from the stated centre, z out), w, h, proud } or null when there
 * is no glass there to be found. Some milliseconds of work, once per set: it
 * pauses every few tenths of one, the caller goes on with it when it has time.
 */
export function* measuring(parts, w) {
  const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(-(w.pitch || 0), w.yaw || 0, 0, 'YXZ'));
  const e = m.elements;
  const X = [e[0], e[1], e[2]];
  const Y = [e[4], e[5], e[6]];
  const Z = [e[8], e[9], e[10]];
  const hw = w.w * 0.5 + 0.03;
  const hh = w.h * 0.5 + 0.03;
  const tris = [];
  const a = [0, 0, 0];
  const b = [0, 0, 0];
  const c = [0, 0, 0];
  for (const part of parts) {
    const g = part.geometry;
    const P = g && g.attributes.position && g.attributes.position.array;
    if (!P || g.attributes.position.itemSize !== 3 || g.attributes.position.isInterleavedBufferAttribute) continue;
    const ix = g.index ? g.index.array : null;
    const count = ix ? ix.length : P.length / 3;
    const ox = part.offset[0] - w.pos[0];
    const oy = part.offset[1] - w.pos[1];
    const oz = part.offset[2] - w.pos[2];
    // far away by its first corner: nothing here is larger than a hand
    const far2 = (Math.hypot(hw, hh) + 0.35) ** 2;
    const put = (o, i) => {
      const k = (ix ? ix[i] : i) * 3;
      const x = P[k] + ox;
      const y = P[k + 1] + oy;
      const z = P[k + 2] + oz;
      o[0] = x * X[0] + y * X[1] + z * X[2];
      o[1] = x * Y[0] + y * Y[1] + z * Y[2];
      o[2] = x * Z[0] + y * Z[1] + z * Z[2];
    };
    for (let i = 0; i < count; i += 3) {
      if (i % 15000 === 14997) yield;
      const k = (ix ? ix[i] : i) * 3;
      const dx = P[k] + ox;
      const dy = P[k + 1] + oy;
      const dz = P[k + 2] + oz;
      if (dx * dx + dy * dy + dz * dz > far2) continue;
      put(a, i);
      put(b, i + 1);
      put(c, i + 2);
      if (Math.min(a[0], b[0], c[0]) > hw || Math.max(a[0], b[0], c[0]) < -hw) continue;
      if (Math.min(a[1], b[1], c[1]) > hh || Math.max(a[1], b[1], c[1]) < -hh) continue;
      if (Math.max(a[2], b[2], c[2]) < -0.09 || Math.min(a[2], b[2], c[2]) > REACH) continue;
      const area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
      if (Math.abs(area) < 1e-11) continue;
      tris.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 1 / area);
    }
  }
  if (!tris.length) return null;
  // first thing met along the axis, m from the stated centre
  const depth = (x, y) => {
    let best = Infinity;
    for (let i = 0; i < tris.length; i += 10) {
      const k = tris[i + 9];
      const u = ((tris[i + 3] - x) * (tris[i + 7] - y) - (tris[i + 4] - y) * (tris[i + 6] - x)) * k;
      if (u < 0) continue;
      const v = ((tris[i + 6] - x) * (tris[i + 1] - y) - (tris[i + 7] - y) * (tris[i] - x)) * k;
      if (v < 0 || u + v > 1) continue;
      const z = u * tris[i + 2] + v * tris[i + 5] + (1 - u - v) * tris[i + 8];
      if (z > -0.09 && z < best) best = z;
    }
    return best;
  };
  const mid = (list) => {
    const s = list.filter(Number.isFinite).sort((p, q) => p - q);
    return s.length ? s[s.length >> 1] : NaN;
  };
  // the face, by the middle of a few rays round the centre
  const face = mid([[0, 0], [0.012, 0.004], [-0.012, 0.004], [0.02, -0.006], [-0.02, -0.006]].map(([x, y]) => depth(x, y)));
  if (!(Math.abs(face) < REACH)) return null;
  yield;
  const run = function* run(dx, dy, x0, y0, end) {
    let last = 0;
    for (let s = 0.004; s <= end; s += 0.002) {
      yield;
      if (Math.abs(depth(x0 + dx * s, y0 + dy * s) - face) > FACE) break;
      last = s;
    }
    if (!last) return NaN;
    // the edge to a tenth of a step
    let lo = last;
    let hi = last + 0.002;
    for (let i = 0; i < 4; i++) {
      const s = (lo + hi) / 2;
      if (Math.abs(depth(x0 + dx * s, y0 + dy * s) - face) > FACE) hi = s;
      else lo = s;
    }
    return (lo + hi) / 2;
  };
  const edge = function* edge(dx, dy, at, end) {
    const all = [];
    for (const k of at) all.push(yield* run(dx, dy, dx ? 0 : k, dx ? k : 0, end));
    return mid(all);
  };
  const rows = [-0.006, 0, 0.006];
  const cols = [-0.3, -0.1, 0.1, 0.3].map((k) => k * w.w);
  const r = yield* edge(1, 0, rows, hw);
  const l = yield* edge(-1, 0, rows, hw);
  const t = yield* edge(0, 1, cols, hh);
  const o = yield* edge(0, -1, cols, hh);
  // how far what is round it stands proud of the glass towards the eye, side by
  // side: right, left, top, bottom (negative: the glass comes out of its frame)
  const proud = [];
  for (const [x, y, rim, along] of [[1, 0, r, 0], [-1, 0, l, 0], [0, 1, t, 0.03], [0, -1, o, 0.03]]) {
    yield;
    let most = -1;
    for (const s of [0.0012, 0.003, 0.006]) {
      const d = face - depth(x * (rim + s) + (x ? 0 : along), y * (rim + s));
      if (Number.isFinite(d)) most = Math.max(most, d);
    }
    proud.push(most);
  }
  const out = { x: (r - l) / 2, y: (t - o) / 2, z: face, w: r + l, h: t + o, proud };
  // a pane of another shape altogether is a wrong guess, not a measurement
  if (!(out.w > w.w * 0.5 && out.w < w.w * 1.4 && out.h > w.h * 0.45 && out.h < w.h * 1.6)) return null;
  return out;
}

// ---------------------------------------------------------------------------
// the panes
// ---------------------------------------------------------------------------
const GAP = 0.0015; // the glass is drawn this far in front of the modelled face
const _inv = new THREE.Matrix4();
const _v = new THREE.Vector3();

function material(u, dim) {
  const m = new THREE.ShaderMaterial({
    name: dim ? 'blockGlassDim' : 'blockGlassAdd',
    uniforms: u,
    defines: dim ? { DIM: '' } : {},
    vertexShader: VERT,
    fragmentShader: FRAG,
    transparent: true,
    depthTest: true,
    depthWrite: false,
    fog: false,
    toneMapped: !dim,
    blending: THREE.CustomBlending,
    blendEquation: THREE.AddEquation,
    blendSrc: dim ? THREE.DstColorFactor : THREE.OneFactor,
    blendDst: dim ? THREE.SrcColorFactor : THREE.OneFactor,
    blendSrcAlpha: THREE.ZeroFactor,
    blendDstAlpha: THREE.OneFactor,
  });
  m.userData.layer = true;
  return m;
}

/**
 * One pane: a hole to the world with the two draws over it, in its own group
 * (origin on the glass, +z out). `shared`: the uniforms every pane reads
 * (glassUniforms()), `holeMat`: the layer's hole material.
 */
export class Pane {
  constructor(w, shared, holeMat, i = 0) {
    this.w = w;
    this.group = new THREE.Group();
    this.group.name = 'ivPane';
    this.group.rotation.set(-(w.pitch || 0), w.yaw || 0, 0, 'YXZ');
    const glass = w.glass || {};
    this.u = {
      ...shared,
      uEye: { value: new THREE.Vector3(0, 0, -150) },
      uPane: { value: new THREE.Vector4(1, 1, 3, GAP * 1000) },
      uStack: { value: new THREE.Vector4(glass.thick || 80, glass.mouth || 90, glass.out || 160, GLASS.index) },
      uSlit: { value: new THREE.Vector3((glass.slitW || 180) / 2, (glass.slitH || 15) / 2, glass.radius ?? 7) },
      uAxis: { value: new THREE.Vector2() },
      uVane: { value: new THREE.Vector4(0, 1.6, 135, 0) },
      uPaint: { value: new THREE.Vector3(0.62, 0.62, 0.57) },
      uSeed: { value: 0.37 + i * 1.618 },
      uDir: { value: new THREE.Matrix4() },
    };
    if (glass.vane) this.u.uVane.value.set(glass.vane.x || 0, glass.vane.r || 1.6, glass.vane.z || 135, 0.45);
    const flat = new THREE.PlaneGeometry(1, 1);
    flat.rotateY(Math.PI); // towards the crewman
    this.geometry = flat;
    const mesh = (mat, order) => {
      const m = new THREE.Mesh(flat, mat);
      m.frustumCulled = false;
      m.renderOrder = order;
      m.castShadow = m.receiveShadow = false;
      this.group.add(m);
      return m;
    };
    this.hole = mesh(holeMat, ORDER_HOLE);
    this.dim = mesh(material(this.u, true), ORDER_GLASS);
    this.add = mesh(material(this.u, false), ORDER_GLASS + 0.5);
    // (only where an eye comes near)
    if (w.seat) {
      this.rimGeometry = new THREE.PlaneGeometry(1, 1);
      this.rimGeometry.rotateY(Math.PI);
      this.rim = new THREE.Mesh(this.rimGeometry, new THREE.ShaderMaterial({
        name: 'blockGlassRim',
        uniforms: { uK: shared.uK, uIA: shared.uIA, uIB: shared.uIB, uPane: this.u.uPane, uWide: { value: RIM } },
        vertexShader: RIM_VERT, fragmentShader: RIM_FRAG, transparent: true, depthWrite: false, fog: false, toneMapped: false,
        blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor,
        blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      }));
      this.rim.material.userData.layer = true;
      this.rim.frustumCulled = false;
      this.rim.renderOrder = ORDER_FX;
      this.group.add(this.rim);
    }
    this.place(null);
  }

  // m: what measuring() found, or null for the stated size
  place(m) {
    const w = this.w;
    this.m = m;
    const width = m ? m.w : w.w;
    const height = m ? m.h : w.h;
    this.group.position.fromArray(w.pos);
    if (m) this.group.position.add(_v.set(m.x, m.y, m.z).applyEuler(this.group.rotation));
    // (geometry in metres of the pane: the shader reads millimetres off it)
    const p = this.geometry.attributes.position;
    const hx = width / 2;
    const hy = height / 2;
    // a little larger than the opening where the frame stands in front of it:
    // where that leaves a gap (the notch of the brow pad) it shows dark glass
    const more = (m ? m.proud : [0, 0, 0, 0]).map((v) => (v > 0.002 ? 0.008 : 0));
    const at = [[1, 1], [-1, 1], [1, -1], [-1, -1]];
    for (let i = 0; i < 4; i++) p.setXYZ(i, at[i][0] * (hx + more[at[i][0] > 0 ? 0 : 1]), at[i][1] * (hy + more[at[i][1] > 0 ? 2 : 3]), -GAP);
    p.needsUpdate = true;
    if (this.rim) {
      const q = this.rimGeometry.attributes.position;
      for (let i = 0; i < 4; i++) q.setXYZ(i, at[i][0] * (hx + 0.006), at[i][1] * (hy + 0.006), -Math.max(0, Math.min(0.02, m ? m.proud[3] : 0)) - 0.0022);
      q.needsUpdate = true;
    }
    this.geometry.computeBoundingSphere();
    this.u.uPane.value.set(hx * 1000, hy * 1000, 2.5, GAP * 1000 + 0.4);
    // the slit lies on the level line out through the middle of the glass
    const g = this.u.uStack.value;
    const k = Math.tan(w.pitch || 0);
    const y0 = (-k / GLASS.index) * g.x;
    this.u.uAxis.value.set(y0 - k * (g.y - g.x), y0 - k * (g.z - g.x));
    this.width = width;
    this.height = height;
    this.group.updateMatrix();
  }

  // apparent distance (m) from an eye `d` in front of the face to a depth z (m)
  // behind it: the glass brings what is behind it nearer
  reach(d, z = this.u.uStack.value.z / 1000) {
    const t = this.u.uStack.value.x / 1000;
    return d + Math.min(z, t) / GLASS.index + Math.max(0, z - t);
  }

  // The slit as tall as `deg` from an eye that far off; 0 = as it is cut.
  slitFor(deg, d) {
    const g = this.w.glass || {};
    const real = (g.slitH || 15) / 2;
    const h = deg > 0 ? Math.max(real, this.reach(d) * 1000 * Math.tan((deg * Math.PI) / 360)) : real;
    const s = this.u.uSlit.value;
    s.y = Math.min(h, ((this.u.uPane.value.y * 0.8) / (d * 1000)) * this.reach(d) * 1000);
    s.z = Math.min(s.y - 0.3, g.radius ? g.radius * (s.y / real) : 1.5);
  }

  // Before each draw: the eye where the camera really is, shaking and all.
  look(camera, height) {
    _inv.copy(this.group.matrixWorld).invert();
    const eye = _v.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(_inv);
    const z = Math.min(eye.z, -0.02);
    this.u.uEye.value.set(eye.x * 1000, eye.y * 1000, z * 1000);
    this.u.uDir.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).multiply(this.group.matrixWorld);
    this.u.uSoft.value.w = 2 / (camera.projectionMatrix.elements[5] * Math.max(1, height));
  }

  dispose() {
    this.group.removeFromParent();
    this.geometry.dispose();
    this.dim.material.dispose();
    this.add.material.dispose();
    if (this.rim) {
      this.rimGeometry.dispose();
      this.rim.material.dispose();
    }
  }
}

// What all panes of a compartment share. `layer`: createLayerUniforms().
export function glassUniforms(layer) {
  return {
    uK: layer.uK,
    uIA: layer.uIA,
    uIB: layer.uIB,
    tWorld: { value: null },
    uHasWorld: { value: 0 },
    uSkyCol: { value: new THREE.Vector3(0.5, 0.6, 0.75) },
    uGroundCol: { value: new THREE.Vector3(0.16, 0.16, 0.11) },
    uSoft: { value: new THREE.Vector4(GLASS.edge, GLASS.mouth, GLASS.frame, 0.001) },
    uAge: { value: new THREE.Vector4(GLASS.haze, GLASS.stain, GLASS.mirror, 1) },
    uClear: { value: new THREE.Vector3().fromArray(GLASS.clear) },
    uBright: { value: GLASS.bright },
    uCabin: { value: new THREE.Vector4(0, 0, 0, 1) },
    uGain: { value: 1 },
  };
}
