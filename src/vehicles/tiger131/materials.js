// Tiger 131: how the detailed model is lit.
//
// Two families of MeshStandardMaterial, one per atlas set:
//   outside  the game's own sun, sky and fog; on top of them the baked table of
//            how much sky each point sees, a shadow map of the tank's own (the
//            world's has a 15 cm texel), a fine paint grain for close range and
//            the weather of the map
//   inside   no scene light at all: baked light in three grey layers (lamps,
//            daylight with the lids shut, daylight through the open hatches),
//            each times a colour the game sets, plus the reflection probes
//
// Everything that differs from tank to tank travels in uniforms, written just
// before a mesh is drawn from the rig it belongs to (mesh.userData.rig): one
// set of materials serves every Tiger on the field.
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { attachVehicleEnv, markShared, syncVehicleEnv } from '../../core/materials.js';
import { LAMPS } from '../interior/common.js';
import { failTigerSoon } from './gate.js';
import { groundMaterial } from './ground.js';

// mean luminance of the painted atlases over the surface they cover (linear):
// tankEntity's wreckMaterial brings the burnt coat down from here
const COAT_Y = { hull: 0.175, fit: 0.17, rear: 0.149, turret: 0.19 };
const COAT_Y_ANY = 0.17;
// the outside set that is bare steel, rubber and tracks
// outside sets with parts that are seen from within, and the probe of the room
const INNER = { turret: 'turret', fit: 'front' };
const RUNNING = 'run';

// baked occlusion: alone, and while the screen-space pass adds its own
const AO_ALONE = 0.9;
const AO_WITH_GTAO = 0.5;
const AO_INSIDE = 0.45;

// the tank's own shadow map
const SHADOW_SIZE = 2048;
const SHADOW_HALF = 5.1;    // m, half the side of the square it covers
const SHADOW_DEPTH = 7;     // m, before and behind its middle along the sun
const SHADOW_BIAS = 0.008;  // m, along the sun
const SHADOW_LIFT = 0.008;  // m, along the surface normal
// The tank's stand-in bodies in the WORLD's shadow map must not shade the tank
// itself while it has a map of its own: its points look that map up from where
// the way to the sun leaves this box (hull frame).
const OWN_MIN = new THREE.Vector3(-1.95, -0.1, -3.6);
const OWN_MAX = new THREE.Vector3(1.95, 3.15, 3.55);

const IDENT = new THREE.Matrix4();

// ---------------------------------------------------------------------------
// shader text
// ---------------------------------------------------------------------------

// rest position and normal (the tables are baked for the tank at rest), and
// the place in the paint grain: that one stays on the part, so a rolling link
// keeps its scratches, and starts elsewhere on every copy of it
const VERT_PARS = /* glsl */ `
varying vec3 vTp;
varying vec3 vTn;
varying vec3 vTg;
varying vec3 vTgn;
varying float vTl;
`;
const VERT_REST = /* glsl */ `
#ifdef USE_INSTANCING
  vTp = (instanceMatrix * vec4(transformed, 1.0)).xyz;
  vTn = mat3(instanceMatrix) * normal;
  vTg = transformed + fract(vec3(0.3719, 0.6187, 0.8303) * float(gl_InstanceID)) * 2.0;
  vTl = fract(float(gl_InstanceID) * 0.754877 + fract(float(gl_InstanceID) * 0.2360679) * 0.37);
  vTgn = normal;
#else
  vTp = transformed;
  vTn = normal;
  vTg = transformed;
  vTl = 0.5;
  vTgn = normal;
#endif
`;

const GRAIN_PARS = /* glsl */ `
varying vec3 vTp;
varying vec3 vTn;
varying vec3 vTg;
varying vec3 vTgn;
varying float vTl;
uniform sampler2D tGrain;
uniform float tGrainK;
vec4 tigerGrain(vec3 o, vec3 dx, vec3 dy) {
  vec3 a = abs(vTgn), p = (vTg + o) * 4.0;
  return a.x > a.y && a.x > a.z ? textureGrad(tGrain, p.zy, dx.zy, dy.zy)
    : a.y > a.z ? textureGrad(tGrain, p.xz, dx.xz, dy.xz) : textureGrad(tGrain, p.xy, dx.xy, dy.xy);
}
`;
// close up the atlas runs out of pixels: the grain takes over within 5 m. tPad:
// rubber and leather, which are dark, neutral and no metal; the grain is a
// painted plate's, so they get next to none of it, and they are never glossy.
// tGlass: the blocks behind visor and slits, dark as well but polished.
const GRAIN_MAP = /* glsl */ `
vec3 tGx = dFdx(vTg), tGy = dFdy(vTg);
float tGa = tGrainK * (1.0 - smoothstep(1.2, 5.0, length(vViewPosition)));
vec4 tGs = tigerGrain(vec3(0.0), tGx * 4.0, tGy * 4.0);
diffuseColor.rgb *= 1.0 + (tGs.g - 0.5) * 0.34 * tGa;
`;
// occlusion, roughness and metal are one picture: read once
const ORM = /* glsl */ `
vec4 tOrm = texture2D(roughnessMap, vRoughnessMapUv);
float tLum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
float tGlass = (1.0 - smoothstep(0.12, 0.24, tOrm.g)) * (1.0 - smoothstep(0.1, 0.4, tOrm.b));
float tCool = smoothstep(0.72, 0.98, diffuseColor.b / (diffuseColor.r + 1e-4)) * (1.0 - smoothstep(0.15, 0.26, tLum)) * TIGER_COOL;
float tSoft = (1.0 - tGlass) * (1.0 - smoothstep(0.2, 0.5, tOrm.b));
float tPad = tSoft * max(1.0 - smoothstep(0.03, 0.07, tLum), tCool);
float roughnessFactor = clamp(roughness * tOrm.g * (1.0 + (tGs.b - 0.5) * 0.45 * tGa * (1.0 - tPad)), 0.04, 1.0);
roughnessFactor = mix(roughnessFactor, max(roughnessFactor, 0.72), tPad);
`;
const METAL = /* glsl */ `
float metalnessFactor = metalness * tOrm.b;
`;
const GRAIN_NORMAL = /* glsl */ `
if (tGa > 0.01) {
  vec3 sx = dFdx(vViewPosition), sy = dFdy(vViewPosition);
  float tGh = TIGER_RELIEF * tGa * (1.0 - 0.85 * tPad);
  float hx = (tigerGrain(tGx, tGx * 4.0, tGy * 4.0).r - tGs.r) * tGh;
  float hy = (tigerGrain(tGy, tGx * 4.0, tGy * 4.0).r - tGs.r) * tGh;
  vec3 r1 = cross(-sy, normal), r2 = cross(normal, -sx);
  float det = dot(-sx, r1);
  if (abs(det) > 1e-14) normal = normalize(abs(det) * normal - sign(det) * (hx * r1 + hy * r2));
}
`;
// dusty matt paint has no sheen at a glancing angle
const NO_SHEEN = /* glsl */ `
material.specularF90 = mix(1.0, 0.04, smoothstep(0.42, 0.66, roughnessFactor));
`;
const AO = /* glsl */ `
float ambientOcclusion = (tOrm.r - 1.0) * tAo + 1.0;
reflectedLight.indirectDiffuse *= ambientOcclusion;
reflectedLight.indirectSpecular *= computeSpecularOcclusion(saturate(dot(geometryNormal, geometryViewDir)), ambientOcclusion, material.roughness);
`;

// ---- outside
const OUT_VERT_PARS = /* glsl */ `
uniform mat4 tShM;
uniform mat4 tObjH;
uniform vec3 tSunH;
uniform vec3 tSunW;
uniform float tShOn;
varying vec3 vTs;
`;
const OUT_VERT = /* glsl */ `
vTs = (tShM * vec4(vTp + vTn * ${SHADOW_LIFT.toFixed(4)}, 1.0)).xyz;
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
if (tShOn > 0.5) {
  vec3 tH = (tObjH * vec4(vTp, 1.0)).xyz;
  vec3 tD = vec3(abs(tSunH.x) < 1e-4 ? 1e-4 : tSunH.x, max(tSunH.y, 1e-4), abs(tSunH.z) < 1e-4 ? 1e-4 : tSunH.z);
  vec3 tE = (mix(vec3(${OWN_MIN.toArray().map((v) => v.toFixed(2)).join(', ')}), vec3(${OWN_MAX.toArray().map((v) => v.toFixed(2)).join(', ')}), step(0.0, tD)) - tH) / tD;
  float tOut = clamp(min(tE.x, min(tE.y, tE.z)), 0.0, 12.0) + 0.35;
  vDirectionalShadowCoord[0] += directionalShadowMatrix[0] * vec4(tSunW * tOut, 0.0);
}
#endif
`;

const OUT_PARS = /* glsl */ `
uniform highp sampler3D tHull;
uniform highp sampler3D tTurret;
uniform vec3 tHullLo;
uniform vec3 tHullSize;
uniform vec3 tTurretLo;
uniform vec3 tTurretSize;
uniform mat4 tToHull;
uniform mat4 tToTurret;
uniform float tIsTurret;
uniform float tAo;
uniform highp sampler2DShadow tShMap;
uniform float tShOn;
uniform float tBurn;
uniform float tSoot;
uniform float tRolls;
uniform float tSmooth;
uniform float tLinks;
uniform vec3 tStage;
uniform float tStageDim;
uniform vec3 uZMud;
uniform float uZSnow;
uniform float uZWet;
varying vec3 vTs;

// how much sky this point sees along n, 0..1; outside the table all of it. A
// tank does not end its shade at the table's edge, so the value runs out before
// it: over 45 cm on the other part's surface, only ahead of the nose on its own
// (which reaches the sides of its table)
float tigerSky1(highp sampler3D t, vec3 lo, vec3 size, vec3 p, vec3 n, float own) {
  vec3 q = vec3(p.x, -p.z, p.y) - lo, w = q / size, r = size - q;
  if (any(lessThan(w, vec3(0.0))) || any(greaterThan(w, vec3(1.0)))) return 1.0;
  float e = own > 0.5 ? q.y / 0.3 : min(min(min(q.x, r.x), min(q.y, r.y)), min(q.z, r.z)) / 0.45;
  vec4 s = textureLod(t, w, 0.0);
  return mix(1.0, clamp(s.x + dot(s.yzw * 2.0 - 1.004, vec3(n.x, -n.z, n.y)), 0.0, 1.0), smoothstep(0.0, 1.0, e));
}
// x the hull's table, y the turret's: each in its own frame, so the shade
// under the turret turns with it
vec2 tigerSky() {
  vec3 n = normalize(vTn), p = vTp + n * 0.05;
  return vec2(tigerSky1(tHull, tHullLo, tHullSize, (tToHull * vec4(p, 1.0)).xyz, mat3(tToHull) * n, 1.0 - tIsTurret),
    tigerSky1(tTurret, tTurretLo, tTurretSize, (tToTurret * vec4(p, 1.0)).xyz, mat3(tToTurret) * n, tIsTurret));
}

float tigerHash(vec3 p) {
  p = fract(p * 0.3183099 + vec3(0.11, 0.17, 0.13));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float tigerNoise(vec3 x) {
  vec3 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(tigerHash(i), tigerHash(i + vec3(1, 0, 0)), f.x),
    mix(tigerHash(i + vec3(0, 1, 0)), tigerHash(i + vec3(1, 1, 0)), f.x), f.y),
    mix(mix(tigerHash(i + vec3(0, 0, 1)), tigerHash(i + vec3(1, 0, 1)), f.x),
    mix(tigerHash(i + vec3(0, 1, 1)), tigerHash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// The tank's own shadow. The kernel grows with the pixel, so the edge neither
// crawls far away nor shows a texel close by; the depth is followed along the
// surface from tap to tap.
float tigerShade() {
  vec3 dx = dFdx(vTs), dy = dFdy(vTs);
  if (tShOn < 0.5) return 1.0;
  if (any(lessThan(vTs, vec3(0.01, 0.01, 0.0))) || any(greaterThan(vTs, vec3(0.99, 0.99, 1.0)))) return 1.0;
  float det = dx.x * dy.y - dx.y * dy.x;
  vec2 slope = abs(det) > 1e-14 ? vec2(dy.y * dx.z - dx.y * dy.z, dx.x * dy.z - dy.x * dx.z) / det : vec2(0.0);
  slope = clamp(slope, vec2(-3.0), vec2(3.0));
  float px = max(length(dx.xy), length(dy.xy)) * ${SHADOW_SIZE.toFixed(1)};
  float gap = clamp(px * 0.5, 0.9, 3.5) / ${SHADOW_SIZE.toFixed(1)};
  float z = vTs.z - ${(SHADOW_BIAS / (2 * SHADOW_DEPTH)).toFixed(7)};
  float sum = 0.0;
  for (int i = 0; i < 4; i++) {
    for (int j = 0; j < 4; j++) {
      vec2 o = (vec2(float(i), float(j)) - 1.5) * gap;
      sum += textureLod(tShMap, vec3(vTs.xy + o, z + dot(o, slope)), 0.0);
    }
  }
  return sum / 16.0;
}
float tWorldLit = 1.0;
`;

// One cast link is not the next: some are worn brighter, some hold more dirt,
// which is browner than steel. The number belongs to the link and runs with it.
const OUT_LINKS = /* glsl */ `
float tDirt = tLinks * (vTl - 0.5);
diffuseColor.rgb *= 1.0 + tDirt * vec3(-0.34, -0.42, -0.52);
`;

// the burnt-out twin: soot over the camouflage, rust where the paint is gone
const OUT_BURN = /* glsl */ `
if (tBurn > 0.0) {
  float l = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
  float n = tigerNoise(vTp * 1.7) * 0.65 + tigerNoise(vTp * 6.3) * 0.35;
  diffuseColor.rgb = mix(diffuseColor.rgb, l * vec3(1.12, 0.98, 0.88), 0.55 * tBurn) * mix(0.55, 1.4, n) * tSoot;
  float r = smoothstep(0.52, 0.74, tigerNoise(vTp * 3.1 + 7.0) * 0.7 + tGs.g * 0.3);
  diffuseColor.rgb = mix(diffuseColor.rgb, l * vec3(2.1, 0.9, 0.42), 0.5 * r * tBurn);
}
`;

// What the map's weather puts on the paint. Nothing on a dry map and in the
// hangar (all three are 0 there); the relief of the plates stays as it is.
const OUT_WEATHER = /* glsl */ `
vec2 tSky = tigerSky();
// tyres and spare links come out of the atlas pale and blue: black rubber
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.50, 0.47, 0.44) * tLum, tSoft * tCool * (1.0 - tBurn));
float tFilm = 0.0;
if (uZWet + uZSnow > 0.001) {
  float up = dot(nonPerturbedNormal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz));
  float open = mix(tSky.x, tSky.y, tIsTurret);
  // (nothing falls into a bore or a pipe: only the baked occlusion knows those)
  float in1 = smoothstep(0.3, 0.6, tOrm.r);
  float low = tIsTurret > 0.5 ? 0.0 : 1.0 - smoothstep(0.12, 1.05, vTp.y);
  float n1 = tigerNoise(vTp * vec3(9.0, 3.5, 9.0));
  if (uZWet > 0.001) {
    // Paint and rust drink the water: darker and deeper in colour; steel only
    // shines. On the flats it stands in patches and mirrors the sky, down the
    // sides it runs in streaks.
    float drinks = smoothstep(0.3, 0.7, roughnessFactor) * (1.0 - metalnessFactor);
    float w = uZWet * mix(0.8, 1.0, n1) * mix(0.55, 1.0, smoothstep(0.1, 0.5, open)) * mix(0.4, 1.0, in1);
    float lies = smoothstep(-0.2, 0.9, up);
    float runs = smoothstep(0.42, 0.66, tigerNoise(vTp * vec3(17.0, 1.1, 17.0)) * 0.75 + tGs.r * 0.25) * smoothstep(-0.3, 0.1, up) * (1.0 - smoothstep(0.6, 0.9, up));
    vec3 deep = pow(max(diffuseColor.rgb, vec3(1e-4)), vec3(1.22, 1.32, 1.5));
    diffuseColor.rgb = mix(diffuseColor.rgb, deep, w * drinks * mix(0.78, 1.0, max(lies, runs)));
    float pool = tigerNoise(vTp * vec3(2.3, 1.0, 2.3)) * 0.55 + tigerNoise(vTp * vec3(8.0, 1.0, 8.0)) * 0.25 + tGs.r * 0.2;
    // (round and smooth, a barrel holds neither patches nor streaks)
    tFilm = w * smoothstep(0.7, 0.96, up) * mix(smoothstep(0.42, 0.56, pool), 0.35, tSmooth);
    tFilm = max(tFilm, 0.4 * w * runs * (1.0 - tSmooth));
    // mud on the running gear, never more than a third of the colour
    float m = 0.3 * low * smoothstep(0.1, 0.8, uZWet) * smoothstep(0.25, 0.7, n1 * 0.6 + tigerNoise(vTp * 21.0) * 0.4);
    diffuseColor.rgb = mix(diffuseColor.rgb, uZMud, m);
    metalnessFactor *= 1.0 - m;
    roughnessFactor = mix(roughnessFactor, max(roughnessFactor * 0.6, 0.3), w * (1.0 - 0.5 * m));
    roughnessFactor = mix(roughnessFactor, 0.07, tFilm * (1.0 - 0.5 * m));
  }
  if (uZSnow > 0.001) {
    float n2 = n1 * 0.4 + tigerNoise(vTp * 14.0) * 0.35 + tigerNoise(vTp * 41.0) * 0.25;
    float lie = smoothstep(0.55, 0.93, up) * smoothstep(0.25, 0.7, open) * uZSnow * (1.0 - tRolls) * in1;
    float s = smoothstep(0.0, 0.2, lie * 1.12 - n2) * 0.94;
    // slush thrown up from the tracks
    s = max(s, 0.3 * low * uZSnow * smoothstep(0.45, 0.75, n2));
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.80, 0.85, 0.89), s);
    roughnessFactor = mix(roughnessFactor, 0.86, s);
    metalnessFactor *= 1.0 - s;
  }
}
`;
// The hangar only (0 in a battle): a large soft lamp over the viewer's left
// shoulder and a weaker one behind the tank, for the moods with a low sun or
// none. It fills what the sun leaves; the sky table shades it as it would a lamp
// of that size.
const OUT_STAGE = /* glsl */ `
if (tStage.r > 0.0) {
  float have = dot(reflectedLight.directDiffuse, vec3(0.3333)) / (dot(material.diffuseColor, vec3(0.3333)) + 1e-3);
  float room = max(0.0, 1.0 - 0.6 * have / tStage.r) * smoothstep(0.1, 0.8, tSky.x * tSky.y) * mix(0.35, 1.0, tOrm.r);
  IncidentLight lamp;
  lamp.visible = true;
  lamp.direction = vec3(-0.490, 0.686, 0.539);
  lamp.color = tStage * (PI * room);
  RE_Direct(lamp, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
  lamp.direction = vec3(0.640, 0.492, -0.590);
  lamp.color = tStage.bgr * (PI * 0.8 * smoothstep(0.1, 0.8, tSky.x * tSky.y));
  RE_Direct(lamp, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
}
`;
// a film of water mirrors like water, more so at a flat angle; paint that is only
// damp keeps its colour instead of a grey haze over all of it
const OUT_FILM = /* glsl */ `
if (uZWet > 0.001) {
  material.specularF90 = mix(material.specularF90, mix(0.3, 1.0, tFilm), uZWet * (1.0 - metalnessFactor));
  material.specularColor = mix(material.specularColor, vec3(0.07), tFilm * (1.0 - metalnessFactor));
}
`;
const OUT_AO = /* glsl */ `
${AO}
float tSeen = tSky.x * tSky.y * (1.0 - tStageDim);
reflectedLight.indirectDiffuse *= tSeen;
// (glass sits deep in its slit: most of what it could mirror is armour, and a
// bright meadow in it looks like a hole through the tank)
reflectedLight.indirectSpecular *= min(1.0, tSeen * 1.25) * (1.0 - 0.8 * tGlass);
#if NUM_HEMI_LIGHTS > 0
if (tFilm > 0.0) {
  // under a rain sky two thirds of the light come from the hemisphere light, and
  // that has no mirror image: water shows this part of the sky as well
  vec3 r = reflect(-geometryViewDir, geometryNormal);
  float f = 0.04 + 0.96 * pow(1.0 - saturate(dot(geometryNormal, geometryViewDir)), 4.0);
  reflectedLight.indirectSpecular += getHemisphereLightIrradiance(hemisphereLights[0], r) * (RECIPROCAL_PI * 1.4 * f * tFilm * tSeen);
}
#endif
`;

// ---- inside
const IN_VERT_PARS = /* glsl */ `
uniform float uK;
uniform float uIA;
uniform float uIB;
varying vec3 vTw;
`;
const IN_VERT = /* glsl */ `
vTw = (modelMatrix * vec4(vTp, 1.0)).xyz;
if (uK < 1.0) {
  // drawn around the camera: into the front of the depth range (common.js)
  float zi = uIA * mvPosition.z + uIB;
  gl_Position.z = -gl_Position.w + (zi + gl_Position.w) * uK;
}
`;
// openings that let daylight in at a time (uSlitPos, uSlitNor, uSlitCol)
const SLITS = 4;
const IN_PARS = /* glsl */ `
uniform mat4 modelMatrix;
#ifdef TIGER_LAMPS
uniform mat4 modelViewMatrix;
uniform vec4 tLampAt[TIGER_LAMPS];
uniform float tLampI[TIGER_LAMPS];
uniform float tShine;
#endif
uniform vec3 uSlitPos[${SLITS}];
uniform vec3 uSlitNor[${SLITS}];
uniform vec3 uSlitCol[${SLITS}];
uniform sampler2D tLight;
uniform vec3 tLightK;
uniform float tBare;
uniform vec3 uCabin;
uniform vec3 uDay;
uniform vec3 uHatch;
uniform float tProbeLayers;
uniform float tProbeK;
uniform float tAoIn;
uniform vec3 uLampPos[${LAMPS}];
uniform vec3 uLampCol[${LAMPS}];
uniform float uLampR[${LAMPS}];
uniform float uSmoke;
uniform vec3 uSmokeCol;
uniform float uExpo;
varying vec3 vTw;
`;
// In place of the scene's lights. The map stores the root of the light, three
// layers side by side; lamp 0 of the layer is the dome light, which is baked.
const IN_LIGHT = /* glsl */ `
vec3 geometryPosition = -vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = normalize(vViewPosition);
vec3 geometryClearcoatNormal = vec3(0.0);
vec3 tLayers = texture2D(tLight, vMapUv).rgb;
tLayers *= tLayers;
tLayers *= tLightK;
vec3 tLit = uCabin * tLayers.r + uDay * tLayers.g + uHatch * tLayers.b;
// (a set that came without its map: the dome light as a plain lamp, or every
// part would be lit alike from all sides)
tLit *= 1.0 - 0.45 * tBare;
IncidentLight directLight;
directLight.visible = true;
for (int i = 0; i < ${LAMPS}; i++) {
  if (i == 0 && tBare < 0.5) continue;
  vec3 d = uLampPos[i] - vTw;
  float d2 = max(dot(d, d), 1e-6);
  vec3 c = uLampCol[i] / (1.0 + d2 / (uLampR[i] * uLampR[i]));
  if (i == 0) c *= 0.4;
  if (c.r + c.g + c.b < 1e-5) continue;
  directLight.direction = normalize((viewMatrix * vec4(d, 0.0)).xyz);
  directLight.color = c * 0.8 * PI;
  RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
  tLit += c * 0.2;
}
// Daylight out of a vision slit: a small bright opening that shines one way. It
// lights the frame round the glass and what lies before it, strongest at the lip
// (where 1 / d2 would run away it stops at the size of the opening).
for (int i = 0; i < ${SLITS}; i++) {
  if (uSlitCol[i].r + uSlitCol[i].g + uSlitCol[i].b < 1e-5) continue;
  vec3 d = uSlitPos[i] - vTw;
  float d2 = dot(d, d);
  if (d2 > 1.5) continue;
  vec3 l = d / sqrt(max(d2, 1e-8));
  // (a little of it reaches round the corner of the frame)
  float lies = clamp(dot(uSlitNor[i], -l) * 0.9 + 0.1, 0.0, 1.0);
  vec3 c = uSlitCol[i] * (lies * 0.0634 / (d2 + 0.0009));
  directLight.direction = normalize((viewMatrix * vec4(l, 0.0)).xyz);
  directLight.color = c * PI;
  RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
}
#ifdef TIGER_LAMPS
// The bulbs of the compartment have no place in the picture of their light: here
// is their glint on paint, steel and leather, and only that. A bulb is seen from
// this point if the baked light is at least what it alone would bring.
if (tShine > 0.5) {
  float have = tLayers.r;
  for (int i = 0; i < TIGER_LAMPS; i++) {
    vec3 q = tLampAt[i].xyz - vTp;
    float d2 = dot(q, q);
    if (d2 > 5.0) continue;
    vec3 l = normalize((modelViewMatrix * vec4(q, 0.0)).xyz);
    float nl = dot(geometryNormal, l);
    if (nl <= 0.0) continue;
    float e = tLampI[i] * nl / max(d2, 0.01);
    float seen = smoothstep(0.5, 1.05, have / (e + 1e-4));
    if (seen <= 0.0) continue;
    // a bulb of some size: the glint is as wide, not a needle's point
    PhysicalMaterial wide = material;
    wide.roughness = sqrt(min(1.0, material.roughness * material.roughness + tLampAt[i].w / (2.0 * sqrt(d2))));
    reflectedLight.directSpecular += uCabin * (e * seen * PI) * BRDF_GGX(l, geometryViewDir, geometryNormal, wide);
  }
}
#endif
vec3 irradiance = tLit * PI;
vec3 iblIrradiance = vec3(0.0);
vec3 clearcoatRadiance = vec3(0.0);
vec3 radiance;
#if defined( TIGER_PROBE ) && defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_CUBE_UV )
{
  vec3 rv = reflect(-geometryViewDir, geometryNormal);
  rv = normalize(mix(rv, geometryNormal, material.roughness * material.roughness));
  // the probe was taken in the tank: look it up in the tank's own axes
  rv = inverseTransformDirection(rv, viewMatrix) * mat3(modelMatrix);
  vec3 e = textureCubeUV(envMap, rv, material.roughness).rgb;
  radiance = tProbeLayers > 0.5 ? uCabin * e.r + uDay * e.g + uHatch * e.b : e * (uCabin + 0.5 * (uDay + uHatch));
  radiance *= tProbeK;
}
#else
radiance = (uCabin * 0.3 + uDay * 0.1 + uHatch * 0.12) * mix(vec3(1.0), tLit / (dot(uCabin + uDay + uHatch, vec3(0.3333)) + 1e-4), 0.7);
#endif
`;
const IN_AO = AO.replace('tAo ', 'mix(tAoIn, 0.9, tBare) ');
// the crew sits a hand's breadth away: with the outside's relief every pad and
// handle looks hammered, so in here it is a third of that
const IN_GRAIN = GRAIN_NORMAL.replace('TIGER_RELIEF', '0.0003');
const IN_ORM = ORM.replace('TIGER_COOL', '0.0');
// outside it is the full 0.8 mm at three metres and more. From a hatch the same
// would be hammered brass, and a barrel is turned on a lathe. Water fills it.
const OUT_GRAIN = GRAIN_NORMAL.replace('TIGER_RELIEF', '(mix(0.0003, 0.0008, smoothstep(0.8, 3.2, length(vViewPosition))) * (1.0 - 0.8 * tSmooth) * (1.0 - 0.6 * uZWet))');
const OUT_ORM = ORM.replace('TIGER_COOL', '1.0');
// smoke hangs between the eye and the walls; then the crew's own exposure
const IN_END = /* glsl */ `
float tSmoke = clamp(uSmoke * (1.0 - exp(-length(vViewPosition) * 1.1)), 0.0, 0.94);
outgoingLight = mix(outgoingLight, uSmokeCol * (tLit * 0.6 + 0.01), tSmoke) * uExpo;
`;

// ---------------------------------------------------------------------------
// patching three's shader
// ---------------------------------------------------------------------------
let told = false;
// put `text` in place of (or after) `what`; a chunk that is no longer there
// must not stop the frame, only cost its part of the look
function swap(src, what, text) {
  if (!src.includes(what)) {
    if (!told) console.warn('[tiger131] shader text not found:', what);
    told = true;
    return src;
  }
  return src.replace(what, () => text);
}
const after = (src, what, text) => swap(src, what, `${what}\n${text}`);

// Light 0 is the sun. Its shadow from the world's map and the tank's own are
// one shadow, so the darker of the two counts and not their product.
function sunLoop() {
  let t = THREE.ShaderChunk.lights_fragment_begin;
  const at = t.indexOf('NUM_DIR_LIGHTS > 0');
  if (at < 0) return t;
  const head = t.slice(0, at);
  t = t.slice(at);
  t = t.replace(/directLight\.color \*= (\( directLight\.visible && receiveShadow \) \? getShadow\([^;]*);/, (m, lit) => `tWorldLit = ${lit};`);
  t = t.replace('RE_Direct( directLight', () => `
		#if UNROLLED_LOOP_INDEX == 0
		tWorldLit = min( tWorldLit, tOwnLit );
		#endif
		directLight.color *= tWorldLit;
		tWorldLit = 1.0;
		RE_Direct( directLight`);
  // the derivatives in there want a place outside every branch
  return `float tOwnLit = tigerShade();\n${head}${t}`;
}

function patchOutside(shader) {
  let v = shader.vertexShader;
  v = after(v, '#include <common>', VERT_PARS + OUT_VERT_PARS);
  v = after(v, '#include <begin_vertex>', VERT_REST);
  v = after(v, '#include <shadowmap_vertex>', OUT_VERT);
  shader.vertexShader = v;
  let f = shader.fragmentShader;
  f = after(f, '#include <common>', GRAIN_PARS + OUT_PARS);
  f = after(f, '#include <map_fragment>', GRAIN_MAP + OUT_LINKS + OUT_BURN);
  f = swap(f, '#include <roughnessmap_fragment>', OUT_ORM);
  f = swap(f, '#include <metalnessmap_fragment>', `${METAL}roughnessFactor = clamp(roughnessFactor * (1.0 + 0.3 * tDirt), 0.04, 1.0);\n`);
  f = after(f, '#include <normal_fragment_maps>', OUT_GRAIN);
  f = swap(f, '#include <lights_physical_fragment>', `${OUT_WEATHER}\n#include <lights_physical_fragment>\n${NO_SHEEN}${OUT_FILM}`);
  f = swap(f, '#include <lights_fragment_begin>', sunLoop() + OUT_STAGE);
  f = swap(f, '#include <aomap_fragment>', OUT_AO);
  shader.fragmentShader = f;
}

function patchInside(shader) {
  let v = shader.vertexShader;
  v = after(v, '#include <common>', VERT_PARS + IN_VERT_PARS);
  v = after(v, '#include <begin_vertex>', VERT_REST);
  v = after(v, '#include <fog_vertex>', IN_VERT);
  shader.vertexShader = v;
  let f = shader.fragmentShader;
  f = after(f, '#include <common>', GRAIN_PARS + IN_PARS);
  f = after(f, '#include <map_fragment>', GRAIN_MAP);
  f = swap(f, '#include <roughnessmap_fragment>', IN_ORM);
  f = swap(f, '#include <metalnessmap_fragment>', METAL);
  f = after(f, '#include <normal_fragment_maps>', IN_GRAIN);
  f = after(f, '#include <lights_physical_fragment>', NO_SHEEN);
  f = swap(f, '#include <lights_fragment_begin>', IN_LIGHT);
  f = swap(f, '#include <lights_fragment_maps>', '');
  f = swap(f, '#include <aomap_fragment>', IN_AO);
  f = swap(f, '#include <opaque_fragment>', `${IN_END}\n#include <opaque_fragment>`);
  shader.fragmentShader = f;
}

// ---------------------------------------------------------------------------
// the material
// ---------------------------------------------------------------------------
// Three uploads a material's uniforms once per material change, not per mesh.
// The meshes of one tank differ (each has its place in the tank's own shadow
// map) and so do two tanks: isShaderMaterial and uniformsNeedUpdate are three's
// own way to ask for another upload. The hooks live on the class, so the burnt
// twin that tankEntity makes (new constructor, copy) has them as well.
//
// Where the material changes as well, three has just uploaded everything, these
// numbers among them. A second upload in the same draw would put every texture on
// a unit of its own again: 10 and 10 is more than the 16 there are, a warning per
// draw. Whether it has been is not told, but it leaves a trace: three writes the
// opacity afresh each time. So a number that is no opacity goes in there before
// the draw, and if it is gone when three asks, there is nothing left to do.
const UNSENT = -7;
export class TigerMaterial extends THREE.MeshStandardMaterial {
  constructor() {
    super();
    this.isShaderMaterial = true;
    this.uniformsGroups = [];
    this.look = null;     // { inside, state, own: uniforms of this set, turret, layer }
    this._stamp = -1;
    this._ask = false;
    this._sent = null;    // the uniforms three uploads for this material
    this._mark = null;    // ...while its opacity holds UNSENT
  }

  get uniformsNeedUpdate() {
    if (!this._ask) return false;
    const m = this._mark;
    this._mark = null;
    // (compiled within this draw: another set of uniforms, and fresh)
    if (!m || m !== this._sent || m.opacity.value !== UNSENT) {
      this._ask = false;
      return false;
    }
    m.opacity.value = this.opacity;
    return true;
  }

  set uniformsNeedUpdate(on) {
    this._ask = !!on;
    const u = this._sent;
    if (on && u && u.opacity) {
      u.opacity.value = UNSENT;
      this._mark = u;
    }
  }

  copy(source) {
    super.copy(source);
    this.look = source.look || null;
    this.defines = { ...source.defines };
    this._stamp = -1;
    return this;
  }

  customProgramCacheKey() {
    return this.look && this.look.inside ? 'tiger131-in-2' : 'tiger131-out-2';
  }

  onBeforeCompile(shader) {
    const look = this.look;
    if (!look) return;
    const { vertexShader, fragmentShader } = shader;
    this._sent = shader.uniforms;
    try {
      Object.assign(shader.uniforms, look.state.uniforms, look.own);
      if (look.inside) {
        patchInside(shader);
      } else {
        shader.uniforms.tBurn = { value: this.userData.wreckOf ? 1 : 0 };
        attachVehicleEnv(this, shader);
        patchOutside(shader);
      }
    } catch (e) {
      // three's own text for the frame that is being drawn, then the old Tiger
      Object.assign(shader, { vertexShader, fragmentShader });
      failTigerSoon(e);
    }
  }

  onBeforeRender(renderer, scene, camera, geometry, object) {
    const look = this.look;
    if (!look || look.state.broken) return;
    try {
      if (look.inside) look.state.placeInside(camera, object, look.layer);
      else {
        syncVehicleEnv(renderer);
        look.state.placeOutside(renderer, object, look.turret);
      }
    } catch (e) {
      // nothing may leave a draw call: it would leave the renderer half way
      look.state.broken = true;
      failTigerSoon(e);
      return;
    }
    if (this._stamp !== look.state.stamp) {
      this._stamp = look.state.stamp;
      this.uniformsNeedUpdate = true;
    }
  }

  dispose() {
    // three keeps a list of the texts of real shader materials and looks this
    // one up in it when it goes
    this.isShaderMaterial = false;
    super.dispose();
    this.isShaderMaterial = true;
  }
}

// ---------------------------------------------------------------------------
// what is drawn where
// ---------------------------------------------------------------------------
// Which of the two sky tables is a mesh's own: the turret's for everything that
// hangs under the rig's turret node, gun included.
function onTurret(object, rig, fallback) {
  const ud = object.userData;
  if (ud.tigerTurret !== undefined) return ud.tigerTurret;
  let t = fallback;
  if (rig && rig.nodes) {
    for (let o = object.parent; o; o = o.parent) {
      if (o === rig.nodes.hull) t = 0;
      else if (o === rig.nodes.turret || o === rig.nodes.gun || o === rig.nodes.recoil) t = 1;
      else continue;
      break;
    }
  }
  ud.tigerTurret = t;
  return t;
}

function underNode(object, node) {
  const ud = object.userData;
  if (ud.tigerRecoil === undefined) {
    let o = object.parent;
    while (o && o !== node) o = o.parent;
    ud.tigerRecoil = !!o;
  }
  return ud.tigerRecoil;
}

// Hull and turret of one rig, seen from each other in rest coordinates.
const stands = new WeakMap();
let stampAll = 0;
function standOf(rig) {
  let s = stands.get(rig);
  if (!s) {
    s = {
      hull: new THREE.Matrix4(), turret: new THREE.Matrix4(), stamp: -1,
      inv: new THREE.Matrix4(), t2h: new THREE.Matrix4(), h2t: new THREE.Matrix4(),
    };
    stands.set(rig, s);
  }
  const h = rig.nodes.hull.matrixWorld;
  const t = rig.nodes.turret.matrixWorld;
  if (s.stamp < 0 || !s.hull.equals(h) || !s.turret.equals(t)) {
    s.hull.copy(h);
    s.turret.copy(t);
    s.inv.copy(h).invert();
    s.t2h.multiplyMatrices(s.inv, t);
    s.h2t.copy(s.t2h).invert();
    s.stamp = ++stampAll;
  }
  return s;
}

class LookState {
  constructor() {
    const v3 = (x = 0, y = 0, z = 0) => ({ value: new THREE.Vector3(x, y, z) });
    this.stamp = 0;
    this.broken = false; // a hook threw: nothing more is asked of it
    this.layer = null;   // the interior layer's uniform block while it is up
    this.key = null;
    this.keyStamp = -1;
    this.noShadow = null;
    const lampPos = [];
    const lampCol = [];
    const lampR = [];
    const zeros = () => ({ value: Array.from({ length: SLITS }, () => new THREE.Vector3()) });
    for (let i = 0; i < LAMPS; i++) {
      lampPos.push(new THREE.Vector3(0, -1000, 0));
      lampCol.push(new THREE.Vector3());
      lampR.push(1);
    }
    this.uniforms = {
      // outside
      tHull: { value: null }, tHullLo: v3(), tHullSize: v3(1, 1, 1),
      tTurret: { value: null }, tTurretLo: v3(), tTurretSize: v3(1, 1, 1),
      tToHull: { value: new THREE.Matrix4() }, tToTurret: { value: new THREE.Matrix4() },
      tIsTurret: { value: 0 }, tSmooth: { value: 0 }, tLinks: { value: 0 },
      tStage: v3(), tStageDim: { value: 0 },
      tAo: { value: AO_ALONE },
      tShMap: { value: null }, tShOn: { value: 0 }, tShM: { value: new THREE.Matrix4() },
      tObjH: { value: new THREE.Matrix4() }, tSunH: v3(0, 1, 0), tSunW: v3(0, 1, 0),
      // both
      tGrain: { value: null }, tGrainK: { value: 1 },
      // inside: the colours of the three baked layers...
      uCabin: v3(1, 0.93, 0.82), uDay: v3(), uHatch: v3(),
      tAoIn: { value: AO_INSIDE },
      // ...and the names of the interior layer's own block (interior/common.js)
      uK: { value: 1 }, uIA: { value: -1 }, uIB: { value: 0 },
      uLampPos: { value: lampPos }, uLampCol: { value: lampCol }, uLampR: { value: lampR },
      uSmoke: { value: 0 }, uSmokeCol: v3(0.32, 0.31, 0.3), uExpo: { value: 1 },
      // daylight out of the vision slits: the middle of the opening and the way it
      // shines (into the tank, unit length), both in the world; the light it
      // throws on a surface 25 cm straight before it. Black: no such opening.
      uSlitPos: zeros(), uSlitNor: zeros(), uSlitCol: zeros(),
    };
    this.dark = this.uniforms.uSlitCol.value;
  }

  placeOutside(renderer, object, turretSet) {
    const u = this.uniforms;
    const rig = object.userData.rig;
    const tur = onTurret(object, rig, turretSet ? 1 : 0);
    const s = rig && rig.nodes ? standOf(rig) : null;
    const sh = rig && rig.tankShadow;
    const on = !!(s && sh && sh.ready && sh.renderer === renderer);
    // the barrel and its brake: all that hangs on the recoiling node
    const smooth = tur && rig && rig.nodes && object.parent && underNode(object, rig.nodes.recoil) ? 1 : 0;
    const links = object.name === 'link' ? 1 : 0;
    if (!on && u.tSmooth.value === smooth && u.tLinks.value === links && this.key === (s || this) && this.keyStamp === (s ? s.stamp : 0) && u.tIsTurret.value === tur && u.tShOn.value === 0) return;
    this.key = s || this;
    this.keyStamp = s ? s.stamp : 0;
    u.tIsTurret.value = tur;
    u.tSmooth.value = smooth;
    u.tLinks.value = links;
    u.tToHull.value.copy(tur && s ? s.t2h : IDENT);
    u.tToTurret.value.copy(!tur && s ? s.h2t : IDENT);
    u.tShOn.value = on ? 1 : 0;
    // never a map that is gone, or one of another tank being redrawn
    u.tShMap.value = on ? sh.map : this.noShadow;
    if (on) {
      u.tObjH.value.multiplyMatrices(s.inv, object.matrixWorld);
      u.tShM.value.multiplyMatrices(sh.matrix, u.tObjH.value);
      u.tSunH.value.copy(sh.sunHull);
      u.tSunW.value.copy(sh.sun);
    }
    this.stamp++;
  }

  placeInside(camera, object, layerSet) {
    const u = this.uniforms;
    const L = layerSet && object.userData.world !== true ? this.layer : null;
    if (L) {
      for (const k of LAYER_NUMBERS) if (L[k]) u[k].value = L[k].value;
      if (L.uSmokeCol) u.uSmokeCol.value.copy(L.uSmokeCol.value);
      if (L.uLampPos) u.uLampPos.value = L.uLampPos.value;
      if (L.uLampCol) u.uLampCol.value = L.uLampCol.value;
      if (L.uLampR) u.uLampR.value = L.uLampR.value;
      const slits = [L.uSlitPos, L.uSlitNor, L.uSlitCol].every((k) => k && k.value && k.value.length >= SLITS);
      if (slits) {
        u.uSlitPos.value = L.uSlitPos.value;
        u.uSlitNor.value = L.uSlitNor.value;
      }
      u.uSlitCol.value = slits ? L.uSlitCol.value : this.dark;
      this.stamp++;
    } else if (layerSet && this.layer && u.uK.value !== 1) {
      u.uK.value = 1;
      u.uExpo.value = 1;
      u.uSlitCol.value = this.dark;
      this.stamp++;
    }
  }
}
const LAYER_NUMBERS = ['uK', 'uIA', 'uIB', 'uSmoke', 'uExpo'];

// ---------------------------------------------------------------------------
// building them
// ---------------------------------------------------------------------------
function flat(r, g, b, a = 255) {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1, THREE.RGBAFormat);
  t.needsUpdate = true;
  return t;
}

// Bound while a tank has no shadow map of its own: the shader's sampler
// compares, and a card refuses to draw with a texture that does not.
function noShadow() {
  const t = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
  t.compareFunction = THREE.LessEqualCompare;
  t.needsUpdate = true;
  return t;
}

function skyTable(t) {
  const tex = new THREE.Data3DTexture(t.data, t.size[0], t.size[1], t.size[2]);
  tex.format = THREE.RGBAFormat;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.unpackAlignment = 1;
  tex.needsUpdate = true;
  return tex;
}

// A Radiance picture (bytes of an .hdr file) as a reflection probe of this
// renderer. dispose() the target when the inside goes. `beat` is awaited between
// its pieces: the generator would otherwise build its two programs and use them in
// the same breath, which stops everything until they are compiled. Null when
// wanted() turned false on the way.
export async function probeFromHDR(renderer, bytes, beat = () => Promise.resolve(), wanted = () => true) {
  const buf = bytes.byteOffset || bytes.byteLength !== bytes.buffer.byteLength ? bytes.slice().buffer : bytes.buffer;
  const d = new RGBELoader().parse(buf);
  const t = new THREE.DataTexture(d.data, d.width, d.height, THREE.RGBAFormat, d.type);
  t.colorSpace = THREE.LinearSRGBColorSpace;
  t.minFilter = THREE.LinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.flipY = true;
  t.mapping = THREE.EquirectangularReflectionMapping;
  t.needsUpdate = true;
  const gen = new THREE.PMREMGenerator(renderer);
  const { checkShaderErrors } = renderer.debug;
  let target = null;
  try {
    await beat();
    // (three keeps these to itself: without them it goes the plain way)
    if (gen._setSize && gen._allocateTargets && gen._compileMaterial && gen.compileEquirectangularShader) {
      gen._setSize(d.width / 4);
      target = gen._allocateTargets();
      const prev = renderer.getRenderTarget();
      try {
        renderer.setRenderTarget(target);
        gen.compileEquirectangularShader();
        gen._compileMaterial(gen._blurMaterial);
      } finally {
        renderer.setRenderTarget(prev);
      }
      const t0 = performance.now();
      for (const m of [gen._equirectMaterial, gen._blurMaterial]) {
        const p = renderer.properties.get(m).currentProgram;
        while (p && !p.isReady() && performance.now() - t0 < 30000 && wanted()) await beat();
      }
    }
    await beat();
    if (!wanted()) {
      if (target) target.dispose();
      return null;
    }
    renderer.debug.checkShaderErrors = false;
    return gen.fromEquirectangular(t, target);
  } finally {
    renderer.debug.checkShaderErrors = checkShaderErrors;
    gen.dispose();
    t.dispose();
  }
}

const each = (m, fn) => {
  if (!m) return;
  if (m instanceof Map) for (const [k, v] of m) fn(k, v);
  else for (const k of Object.keys(m)) fn(k, m[k]);
};

/**
 * The materials of one renderer.
 *   pack      pack.js: sets (names, light, probe), shade, meta
 *   textures  set name -> { c, n, o, l } (uploadSet); a set that is not in here
 *             yet is added later with addSet()
 *   opts      kind 'battle' | 'stage'; gtao: the screen-space occlusion runs;
 *             grain: uploadGrain's texture; probes: name -> PMREM texture
 * Returned: out     name -> { mesh, inst }, for Mesh and InstancedMesh
 *           inside  name -> material. On a battle's renderer it is drawn as part
 *                   of the interior layer once bindLayer() has given it the
 *                   layer's uniforms, in the world's depth before that
 *           world   name -> the same set as an ordinary opaque, fogged part of
 *                   the scene: an open hatch seen from outside, the hangar
 *           U       the shared uniforms: uCabin, uDay, uHatch (THREE.Vector3)
 *                   are the colours of the three baked light layers
 */
export function createMaterials(pack, textures, { kind = 'battle', gtao = false, grain = null, probes = null } = {}) {
  const state = new LookState();
  const U = state.uniforms;
  const mine = [];           // textures made here
  const out = new Map();
  const inside = new Map();
  const world = new Map();
  const inner = new Map();
  const probeTex = new Map();
  const shine = new Map();   // inside set -> its switch for the bulbs' glint
  each(probes, (k, v) => probeTex.set(k, v && v.isWebGLRenderTarget ? v.texture : v));

  const gray = flat(128, 128, 128);
  const lit = noShadow();
  mine.push(gray, lit);
  state.noShadow = lit;
  U.tShMap.value = lit;
  U.tGrain.value = grain || (textures && (textures.grain || (textures.get && textures.get('grain')))) || gray;
  for (const [key, t] of [['tHull', pack.shade && pack.shade.hull], ['tTurret', pack.shade && pack.shade.turret]]) {
    // without a table every point sees the whole sky (.502: no direction)
    const s = t || { size: [1, 1, 1], lo: [0, 0, 0], hi: [1, 1, 1], data: new Uint8Array([255, 128, 128, 128]) };
    const tex = skyTable(s);
    mine.push(tex);
    U[key].value = tex;
    U[`${key}Lo`].value.fromArray(s.lo);
    U[`${key}Size`].value.fromArray(s.hi).sub(U[`${key}Lo`].value);
  }
  U.tAo.value = gtao ? AO_WITH_GTAO : AO_ALONE;

  const info = (name) => ({ ...((pack.meta && pack.meta.sets && pack.meta.sets[name]) || {}), ...(pack.sets && pack.sets.get(name)) });

  function base(name, t, look) {
    const m = new TigerMaterial();
    m.look = look;
    m.map = t.c;
    m.normalMap = t.n;
    // one picture for occlusion, roughness and metal (see ORM); that it hangs
    // here is also what tells the burnt-out pass that this is a painted coat
    m.roughnessMap = t.o;
    m.roughness = 1;
    m.metalness = 1;
    return markShared(m);
  }

  function addOutside(name, t) {
    const meta = info(name);
    const metal = name === RUNNING || meta.metal === true;
    const make = (inst) => {
      const m = base(name, t, {
        inside: false, state, turret: name === 'turret', layer: false,
        own: { tRolls: { value: inst && metal ? 1 : 0 }, tSoot: { value: metal ? 0.65 : 1 } },
      });
      m.name = `tiger ${name}${inst ? ' x' : ''}`;
      m.userData.coatY = meta.coatY || COAT_Y[name] || COAT_Y_ANY;
      if (metal) m.userData.wreckKind = 'metal';
      return m;
    };
    out.set(name, { mesh: make(false), inst: make(true) });
    if (INNER[name] && kind !== 'stage') inner.set(name, innerSide(name, t));
  }

  // The crew's side of what hangs on an outside set (lids, the ball of the MG):
  // the same pictures in the light of the compartment. None was baked for these
  // parts, so the dome lamp lights them.
  function innerSide(name, t) {
    const light = flat(200, 90, 60);
    mine.push(light);
    const probe = probeTex.get(INNER[name]) || null;
    const m = base(name, t, {
      inside: true, state, turret: false, layer: true,
      own: {
        tLight: { value: light }, tLightK: { value: new THREE.Vector3(1, 1, 1) }, tBare: { value: 1 },
        tProbeLayers: { value: 0 }, tProbeK: { value: 1 },
      },
    });
    m.name = `tiger ${name} (inner side)`;
    if (probe) {
      m.envMap = probe;
      m.defines.TIGER_PROBE = '';
    }
    asLayer(m);
    return m;
  }

  // drawn with the interior layer, after the world, under its glass
  function asLayer(m) {
    m.transparent = true;
    m.fog = false;
    m.userData.layer = true;
    m.userData.msaa = true;
  }

  // The bulbs a set can see: the two work lamps over the engine shine for the
  // engine room alone.
  const bulbs = (pack.meta && Array.isArray(pack.meta.lamps) ? pack.meta.lamps : []).filter((l) => l && l.p && l.I);
  function lampsOf(name) {
    const list = bulbs.filter((l) => name === 'engine' || l.p[2] > -0.9).slice(0, 12);
    if (!list.length) return null;
    return {
      tLampAt: { value: list.map((l) => new THREE.Vector4(l.p[0], l.p[1], l.p[2], +l.r || 0.04)) },
      // (their colour is in uCabin, with the lamp's flicker)
      tLampI: { value: list.map((l) => 0.2126 * l.I[0] + 0.7152 * l.I[1] + 0.0722 * l.I[2]) },
      tShine: { value: 0 },
    };
  }

  // each of the three layers is stored with a scale of its own (the pack names
  // them when it brings `<set>_g.webp`); the older colour picture has one for all
  const lightScale = (meta, map) => (map && meta.layerScale
    ? new THREE.Vector3().fromArray(meta.layerScale)
    : new THREE.Vector3().setScalar(+meta.light || 1));

  function addInside(name, t) {
    const meta = info(name);
    const lamps = t.l ? lampsOf(name) : null;
    const probe = probeTex.get(meta.probe) || null;
    let light = t.l;
    if (!light) {
      light = flat(150, 60, 60); // an even, half-bright compartment
      mine.push(light);
    }
    const own = {
      tLight: { value: light }, tLightK: { value: lightScale(meta, t.l) }, tBare: { value: t.l ? 0 : 1 },
      tProbeLayers: { value: meta.probeLayers ? 1 : 0 }, tProbeK: { value: 1 },
      ...lamps,
    };
    if (lamps) shine.set(name, lamps.tShine);
    const make = (layer) => {
      // outside the layer the depth, the exposure and the air are the world's
      const plain = layer ? null : { uK: { value: 1 }, uExpo: { value: 1 }, uSmoke: { value: 0 } };
      const m = base(name, t, { inside: true, state, own: { ...own, ...plain }, turret: false, layer });
      m.name = `tiger ${name} ${layer ? '(layer)' : '(world)'}`;
      if (lamps) m.defines.TIGER_LAMPS = lamps.tLampI.value.length;
      if (probe) {
        m.envMap = probe;
        m.defines.TIGER_PROBE = '';
      }
      if (layer) asLayer(m);
      return m;
    };
    const w = make(false);
    world.set(name, w);
    inside.set(name, kind === 'stage' ? w : make(true));
  }

  const ground = groundMaterial(lit);
  const mats = {
    kind,
    ground,
    out,
    inside,
    world,
    inner,
    U,
    addSet(name, t) {
      if (!t || !t.c || out.has(name) || inside.has(name)) return;
      if (info(name).light) addInside(name, t);
      else addOutside(name, t);
    },
    setGrain(t) { U.tGrain.value = t || gray; state.stamp++; },
    // how much of the light on level ground is sky, 0..1 (ground.js)
    setSkyShare(k) { ground.uniforms.uShare.value = Math.min(0.98, Math.max(0.05, k)); },
    // the hangar's own lamp (white card radiance) and how much of the sky's
    // flat light goes for it
    setStageLight(k, dim) {
      U.tStage.value.set(1, 0.92, 0.8).multiplyScalar(k);
      U.tStageDim.value = dim;
      state.stamp++;
    },
    // occlusion on screen came or went
    setGtao(on) { U.tAo.value = on ? AO_WITH_GTAO : AO_ALONE; state.stamp++; },
    // a probe that arrives after its sets
    setProbe(name, tex) {
      const p = tex && tex.isWebGLRenderTarget ? tex.texture : tex;
      probeTex.set(name, p);
      for (const [set, m] of [...inside, ...world, ...inner]) {
        if ((INNER[set] || info(set).probe) !== name) continue;
        m.envMap = p;
        if (p) m.defines.TIGER_PROBE = '';
        else delete m.defines.TIGER_PROBE;
        m.needsUpdate = true;
      }
    },
    // the light map of an inside set is on the card (false: the host has none)
    setLight(name, there) {
      const on = shine.get(name);
      if (!on) return;
      on.value = there ? 1 : 0;
      state.stamp++;
    },
    // The interior layer's uniform block (createLayerUniforms of the layer that
    // is up), read again at every draw; null: back to the world's depth.
    bindLayer(block) {
      state.layer = block || null;
      if (!block) {
        U.uK.value = 1;
        U.uExpo.value = 1;
        U.uSmoke.value = 0;
      }
      state.stamp++;
    },
    // call after writing to U by hand between two draws of one render
    touch() { state.stamp++; },
    // the small ones made here (sky tables, stand-ins), to be sent one by one
    textures: () => mine.slice(),
    // every material there is, for warming up and for checks
    all() {
      const list = [];
      for (const m of out.values()) list.push(m.mesh, m.inst);
      for (const m of world.values()) list.push(m);
      if (kind !== 'stage') for (const m of inside.values()) list.push(m);
      list.push(...inner.values());
      return list;
    },
    // the pictures belong to the pack's owner, the rest goes
    dispose() {
      for (const m of mats.all()) m.dispose();
      ground.dispose();
      for (const t of mine) t.dispose();
      mine.length = 0;
      out.clear();
      inside.clear();
      world.clear();
    },
  };
  each(textures, (name, t) => { if (t && !t.isTexture) mats.addSet(name, t); });
  return mats;
}

// ---------------------------------------------------------------------------
// the tank's own shadow map
// ---------------------------------------------------------------------------
const CASTER_VERT = /* glsl */ `
void main() {
  vec4 p = vec4(position, 1.0);
#ifdef USE_INSTANCING
  p = instanceMatrix * p;
#endif
  gl_Position = projectionMatrix * viewMatrix * modelMatrix * p;
}
`;
const _x = new THREE.Vector3();
const _y = new THREE.Vector3();
const _z = new THREE.Vector3();
const _c = new THREE.Vector3();
const _g = new THREE.Vector3();
const UNIT = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
const sameNumbers = (a, b) => {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 1e-6) return false;
  return true;
};

/**
 * One 2048 map over 10 x 10 m, along the sun, of ONE tank's real meshes: every
 * bolt throws its shadow, which the world's map with its 15 cm texel and its
 * stand-in bodies cannot do. Everything is kept in the hull's frame, so a tank
 * that only drives needs no better numbers a kilometre from the origin than at
 * it, and a tank that stands still is not drawn again.
 *
 *   update(rig, sunDir)  before the frame is rendered; sunDir points AT the sun
 *                        (world). Another rig than last time: the map changes
 *                        hands. null: off.
 *   rig.casters          what casts: the outside meshes, one level lighter than
 *                        the ones in force where there is such a level
 *   rig.blockers         ...and what is never drawn but stops the sun
 */
export class TankShadow {
  constructor(renderer) {
    this.renderer = renderer;
    this.rig = null;
    this.ready = false;
    this.matrix = new THREE.Matrix4();  // hull rest frame -> 0..1
    this.sun = new THREE.Vector3(0, 1, 0);
    this.sunHull = new THREE.Vector3(0, 1, 0);
    const depth = new THREE.DepthTexture(SHADOW_SIZE, SHADOW_SIZE, THREE.UnsignedIntType);
    depth.minFilter = THREE.LinearFilter;
    depth.magFilter = THREE.LinearFilter;
    depth.compareFunction = THREE.LessEqualCompare;
    this.map = depth;
    this.target = new THREE.WebGLRenderTarget(SHADOW_SIZE, SHADOW_SIZE, {
      format: THREE.RedFormat, type: THREE.UnsignedByteType, depthTexture: depth, depthBuffer: true, stencilBuffer: false,
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false,
    });
    this.target.texture.name = 'tiger shadow';
    this.camera = new THREE.OrthographicCamera(-SHADOW_HALF, SHADOW_HALF, SHADOW_HALF, -SHADOW_HALF, -SHADOW_DEPTH, SHADOW_DEPTH);
    this.camera.matrixWorldAutoUpdate = false;
    this.camera.updateProjectionMatrix();
    this.scene = new THREE.Scene();
    this.scene.matrixWorldAutoUpdate = false;
    this.material = new THREE.ShaderMaterial({
      vertexShader: CASTER_VERT, fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }', side: THREE.DoubleSide,
    });
    this.material.colorWrite = false;
    this.twins = new Map();  // mesh -> its stand-in in this scene
    this.drawn = [];         // the numbers the map was last drawn with
    this.draws = 0;
  }

  // may this mesh throw a shadow now? A seat in the turret hides the turret from
  // the camera, never from the sun, so .visible says nothing here
  _casts(o, rig) {
    if (o.material && o.material.look && o.material.look.inside) return false;
    if (o.name === 'hoses' && rig.lids && rig.lids.deck_hatch && rig.lids.deck_hatch.k > 0) return false;
    return o.userData.noShadow !== true;
  }

  _twin(o) {
    let t = this.twins.get(o);
    if (t) return t;
    if (o.isInstancedMesh) {
      // the same buffer of instances: three uploads it once for both
      t = new THREE.InstancedMesh(o.geometry, this.material, 0);
      t.instanceMatrix = o.instanceMatrix;
      t.count = o.count;
    } else {
      t = new THREE.Mesh(o.geometry, this.material);
    }
    t.frustumCulled = false;
    t.matrixAutoUpdate = false;
    t.matrixWorldAutoUpdate = false;
    this.twins.set(o, t);
    this.scene.add(t);
    return t;
  }

  // stand-ins of some meshes, to have the programs of this scene compiled on
  trials(meshes) {
    return meshes.map((o) => (o.isInstancedMesh ? new THREE.InstancedMesh(o.geometry, this.material, 0) : new THREE.Mesh(o.geometry, this.material)));
  }

  _let(rig) {
    if (this.rig && this.rig !== rig && this.rig.tankShadow === this) this.rig.tankShadow = null;
    if (this.rig !== rig) {
      this.twins.clear();
      this.scene.clear();
      this.drawn.length = 0;
      this.ready = false;
    }
    this.rig = rig;
  }

  // -> true while the rig has its own shadow
  update(rig, sunDir) {
    if (rig && (rig.disposed || !rig.nodes || rig.level === 'old' || !(rig.meshes && rig.meshes.length))) rig = null;
    const cast = rig && (rig.casters || rig.meshes);
    this._let(rig);
    if (!rig) return false;
    if (rig.tankShadow && rig.tankShadow !== this) rig.tankShadow.update(null);
    rig.tankShadow = this;
    // four nodes on four groups of the tank: none of them lies under another
    for (const k of Object.keys(rig.nodes)) rig.nodes[k].updateWorldMatrix(true, true);
    const s = standOf(rig);

    this.sun.copy(sunDir).normalize();
    if (this.sun.y < 0) this.sun.negate();
    this.sunHull.copy(this.sun).transformDirection(s.inv);

    // the square follows the gun: a Tiger is longest over its muzzle
    _g.set(0, 0, 1).transformDirection(s.t2h);
    _c.set(_g.x, 1.3, 0.2 + _g.z);
    _z.copy(this.sunHull);
    _x.set(Math.abs(_z.z) > 0.95 ? 1 : 0, 0, Math.abs(_z.z) > 0.95 ? 0 : 1);
    _y.crossVectors(_z, _x).normalize();
    _x.crossVectors(_y, _z).normalize();
    // camera space from the hull's: x and y in whole texels
    const step = (2 * SHADOW_HALF) / SHADOW_SIZE;
    const cx = Math.round(_c.dot(_x) / step) * step;
    const cy = Math.round(_c.dot(_y) / step) * step;
    const cam = this.camera;
    cam.matrixWorldInverse.set(
      _x.x, _x.y, _x.z, -cx,
      _y.x, _y.y, _y.z, -cy,
      _z.x, _z.y, _z.z, -_c.dot(_z),
      0, 0, 0, 1,
    );
    cam.matrixWorld.copy(cam.matrixWorldInverse).invert();
    this.matrix.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).premultiply(UNIT);

    // who casts, and has anything moved since the last time?
    const now = this._now || (this._now = []);
    now.length = 0;
    for (const k of [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]) now.push(cam.matrixWorldInverse.elements[k]);
    for (const t of this.scene.children) t.visible = false;
    for (const o of rig.blockers ? [...cast, ...rig.blockers] : cast) {
      if (!this._casts(o, rig)) continue;
      const t = this._twin(o);
      t.visible = true;
      t.matrixWorld.multiplyMatrices(s.inv, o.matrixWorld);
      const e = t.matrixWorld.elements;
      now.push(o.id, e[0], e[1], e[2], e[4], e[5], e[6], e[12], e[13], e[14], o.isInstancedMesh ? o.instanceMatrix.version : 0);
    }
    if (this.ready && sameNumbers(now, this.drawn)) return true;
    this._now = this.drawn;
    this.drawn = now;
    this._draw();
    this.ready = true;
    return true;
  }

  _draw() {
    const r = this.renderer;
    const was = r.getRenderTarget();
    const face = r.getActiveCubeFace();
    const mip = r.getActiveMipmapLevel();
    const autoClear = r.autoClear;
    const sm = r.shadowMap;
    const { autoUpdate, needsUpdate } = sm;
    const { checkShaderErrors } = r.debug; // four questions to the card for a one-line shader
    r.debug.checkShaderErrors = false;
    sm.autoUpdate = false;
    sm.needsUpdate = false;
    r.autoClear = true;
    try {
      r.setRenderTarget(this.target);
      r.render(this.scene, this.camera);
      this.draws++;
    } finally {
      r.setRenderTarget(was, face, mip);
      r.autoClear = autoClear;
      r.debug.checkShaderErrors = checkShaderErrors;
      sm.autoUpdate = autoUpdate;
      sm.needsUpdate = needsUpdate;
    }
  }

  dispose() {
    this._let(null);
    this.material.dispose();
    this.target.dispose();
    this.map.dispose();
  }
}
