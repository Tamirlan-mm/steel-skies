// The eyepiece: one full-screen pass that turns the finished picture into what
// a man sees through a German telescope of 1943 (the Tiger's TZF 9b, the bow
// gunner's KZF 2, the commander's 6x30).
//
// It takes the finish pass's place in the chain (core/postfx.js) while such a
// glass is up, so it also carries the battle's grade, the upscale and the
// sharpening. Everything sits on ONE path of light, in the order it is met:
//
//   objective   dirt on the outer glass is far out of focus: broad shade only
//   tube        stray light: the veil, and the sun's glare
//   focal plane the graticule plates and the field stop, as sharp as anything
//               can be, and in the way of the stray light behind them
//   eyepiece    bends scene, marks and stop together (so the aim is never bent
//               away from the marks), softens and splits colour at the rim
//   eye         must stand in a 6 mm beam: beside it, that part goes dark
//
// Lengths in the graticule are Strich (core/opticRing.js), on the screen units
// of the picture's height from its middle, x right and y up.
import * as THREE from 'three';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { STRICH, RING, ringSDF } from './opticRing.js';

// [M] manual or measured on Tiger 131, [C] computed, [A] art choice
export const OPTIC = Object.freeze({
  pupil: 1.5,          // the eye's own pupil by day, radius in mm [A]
  pincushion: 0.02,    // at the edge of the field [A]
  veil: 0.05,          // stray light as a share of the mean picture [A]
  veilSun: 0.10,       // more of it with the sun close to the axis: 0.15 [A]
  sunGlare: 0.7,       // strength of the light round the sun itself [A]
  sunIn: 4,            // deg off the axis: the sun's veil is full inside...
  sunOut: 24,          // ...and gone outside [A]
  // the eye adapts to the round picture in its black tube and reads past a thin
  // even veil; a screen does not. This contrast round the picture's own mean
  // stands for that: darks go down, the sky up, the middle stays [A]
  contrast: 0.20,
  haze: 0.35,          // dirt on the outer window, 0..1 [A]
  ink: 0.97,           // opacity of an engraved line [A]
  behind: 0.8,         // share of the veil that starts in front of the plates [A]
  falloff: 0.24,       // light lost at the edge of the field [A]
  stopEdge: 0.0035,    // half width of the stop's edge, field radii, >= 1 px [A]
  stopFringe: 0.0016,  // red outside, blue inside of green, field radii [A]
  edgeBlur: 2.2,       // extra tap distance at the rim, px at 1440 lines [A]
  edgeColour: 0.55,    // share of the red / blue shift at the rim [A]
  tint: [0.99, 1.0, 0.965],   // cemented lenses take a little blue [A]
  // width of a line: Strich, then the least and the most px at 1440 lines [A];
  // the true widths are not known, on the tracing the ring is the bolder one
  markLine: [0.45, 1.9, 2.6],
  ringLine: [0.58, 2.1, 2.9],
  // ...and never less than this on any screen: a thinner line falls between the
  // pixels and turns grey, which is what a line never is
  linePx: 1.7,
  // the lamp at the plates: off by day, warm lines when the picture is dark.
  // The colour of the real lamp is not known [A]
  lamp: [0.105, 0.058, 0.020],
  lampFrom: 0.150,     // mean picture, linear light: off above (noon)...
  lampTo: 0.012,       // ...full below (night); faint at dusk
  // a groove cut in glass is black to look through and its two shoulders catch
  // the light in the tube, the day's a little, the lamp's more: a thin pale edge
  // that nobody sees against the sky and that carries the line over a dark wood.
  // Share of the mean picture; seen below this brightness behind it [A]
  shoulder: 0.11,
  shoulderUnder: [0.022, 0.085],
  // his own muzzle flash fills the glass; the eye shuts against it. What is
  // white becomes the colour of fire instead of paper [A]
  dazzle: [0.80, 0.66, 0.47],
  tube: 0.022,         // the arc of light on the blackened tube, share of the
                       // light beside it [A]
  // per glass: tangent of the apparent half field, radius of the exit pupil (mm)
  kinds: Object.freeze({
    1: Object.freeze({ tanA: 0.554, exit: 3.0 }),  // TZF 9b, 2.5x 25 deg [M/C]
    2: Object.freeze({ tanA: 0.285, exit: 2.5 }),  // KZF 2, 1.8x 18 deg [M/C]
    3: Object.freeze({ tanA: 0.446, exit: 2.5 }),  // 6x30, 8.5 deg [C]
  }),
});

const DEG = Math.PI / 180;
const num = (v, d) => (Number.isFinite(v) ? v : d);
const smooth = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

// ---------------------------------------------------------------------------
// the range plate as a texture: 1 MB, one tap, made once per session
// ---------------------------------------------------------------------------
let ring;
export function ringTexture() {
  if (ring !== undefined) return ring;
  ring = null;
  try {
    const n = 1024;
    const t = new THREE.DataTexture(ringSDF(n), n, n, THREE.RedFormat, THREE.UnsignedByteType);
    t.name = 'optic.ring';
    t.colorSpace = THREE.NoColorSpace;
    t.minFilter = THREE.LinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false;
    t.unpackAlignment = 1;
    t.needsUpdate = true;
    ring = t;
  } catch {
    /* no plate: the finish pass keeps the picture, the HUD draws the marks */
  }
  return ring;
}

const f = (v) => {
  const s = String(v);
  return /[.e]/.test(s) ? s : `${s}.0`;
};
const v3 = (c) => `vec3(${c.map(f).join(', ')})`;

const OpticShader = {
  name: 'OpticShader',
  uniforms: {
    tDiffuse: { value: null },
    tRing: { value: null },
    uGrade: { value: new THREE.Matrix3() },
    uTexel: { value: new THREE.Vector2(1 / 1280, 1 / 720) }, // 1 / source size
    uUpscale: { value: 0 },
    uSharp: { value: 0 },
    uDither: { value: 1 },   // levels of 8 bit
    uSeed: { value: 0 },
    uAspect: { value: 16 / 9 },
    uHpx: { value: 720 },    // lines of the canvas
    uR: { value: 0.45 },     // radius of the field stop
    uStrich: { value: 0.002 },
    uKind: { value: 1 },     // 1 TZF 9b, 2 KZF 2, 3 field glasses, 0 bare glass
    uRing: { value: new THREE.Vector2(1, 0) },  // cos, sin of the ring angle
    uPlate: { value: 0 },    // Strich, down positive
    uLine: { value: new THREE.Vector2(1, 1) },  // half widths, px: marks, ring
    uEye: { value: new THREE.Vector3() },       // mm: x right, y up, z back
    uPupil: { value: new THREE.Vector2(3, 1.5) }, // mm: exit pupil, eye
    uTanA: { value: 0.554 },
    uVeil: { value: OPTIC.veil },
    uHaze: { value: OPTIC.haze },
    uFlash: { value: 0 },
    uDazzle: { value: 0 },
    uSun: { value: new THREE.Vector3(0, 9, 0) }, // xy field radii, z strength
    uBend: { value: OPTIC.pincushion },
  },
  // The light of the whole picture is needed for the veil, the lamp and the
  // tube. 48 taps spread over the field, at the three corners of the triangle
  // and never per pixel: no readback, no extra target, no frame of delay.
  vertexShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform float uAspect;
    uniform float uR;
    uniform vec3 uSun;
    varying vec2 vUv;
    varying vec3 vTop;
    varying vec3 vLow;
    varying float vSun;
    void main() {
      vUv = uv;
      vec3 top = vec3( 0.0 );
      vec3 low = vec3( 0.0 );
      float r = min( uR * 0.94, 0.48 );
      for ( int i = 0; i < 24; i ++ ) {
        float a = float( i ) * 2.399963;
        float d = sqrt( ( float( i ) + 0.5 ) / 24.0 );
        // the same spiral in both halves of the field
        vec2 p = vec2( cos( a ), abs( sin( a ) ) ) * d * r;
        p.x /= uAspect;
        vec3 u = clamp( textureLod( tDiffuse, vec2( 0.5 ) + p, 0.0 ).rgb, 0.0, 1.0 );
        vec3 l = clamp( textureLod( tDiffuse, vec2( 0.5 ) - p, 0.0 ).rgb, 0.0, 1.0 );
        top += pow( u, vec3( 2.2 ) );
        low += pow( l, vec3( 2.2 ) );
      }
      vTop = top / 24.0;
      vLow = low / 24.0;
      // a sun behind a tree or a hill does not glare: is the picture white
      // where it stands? Outside the screen the state's word has to do
      vec2 at = uSun.xy * uR / vec2( uAspect, 1.0 );
      vSun = uSun.z;
      if ( uSun.z > 0.0 && max( abs( at.x ), abs( at.y ) ) < 0.49 ) {
        float lit = 0.0;
        for ( int i = 0; i < 6; i ++ ) {
          float a = float( i ) * 1.0471976;
          vec2 p = i == 0 ? vec2( 0.0 ) : vec2( cos( a ) / uAspect, sin( a ) ) * 0.008;
          vec3 c = textureLod( tDiffuse, vec2( 0.5 ) + at + p, 0.0 ).rgb;
          lit += smoothstep( 0.80, 0.97, min( c.r, c.g ) );
        }
        vSun *= lit / 6.0;
      }
      gl_Position = vec4( position.xy, 0.0, 1.0 );
    }`,
  fragmentShader: /* glsl */`
    uniform sampler2D tDiffuse;
    uniform sampler2D tRing;
    uniform mat3 uGrade;
    uniform vec2 uTexel;
    uniform float uUpscale;
    uniform float uSharp;
    uniform float uDither;
    uniform float uSeed;
    uniform float uAspect;
    uniform float uHpx;
    uniform float uR;
    uniform float uStrich;
    uniform float uKind;
    uniform vec2 uRing;
    uniform float uPlate;
    uniform vec2 uLine;
    uniform vec3 uEye;
    uniform vec2 uPupil;
    uniform float uTanA;
    uniform float uVeil;
    uniform float uHaze;
    uniform float uFlash;
    uniform float uDazzle;
    uniform vec3 uSun;
    uniform float uBend;
    varying vec2 vUv;
    varying vec3 vTop;
    varying vec3 vLow;
    varying float vSun;

    const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
    vec3 ssToLinear( vec3 c ) {
      return mix( c / 12.92, pow( ( c + 0.055 ) / 1.055, vec3( 2.4 ) ), step( vec3( 0.04045 ), c ) );
    }
    vec3 ssToSRGB( vec3 c ) {
      return mix( c * 12.92, 1.055 * pow( c, vec3( 1.0 / 2.4 ) ) - 0.055, step( vec3( 0.0031308 ), c ) );
    }
    float ssHash( vec2 p ) {
      vec3 p3 = fract( vec3( p.xyx ) * 0.1031 );
      p3 += dot( p3, p3.yzx + 33.33 );
      return fract( ( p3.x + p3.y ) * p3.z );
    }
    float ssNoise( vec2 p ) {
      vec2 i = floor( p );
      vec2 g = fract( p );
      g = g * g * ( 3.0 - 2.0 * g );
      return mix(
        mix( ssHash( i ), ssHash( i + vec2( 1.0, 0.0 ) ), g.x ),
        mix( ssHash( i + vec2( 0.0, 1.0 ) ), ssHash( i + vec2( 1.0, 1.0 ) ), g.x ), g.y );
    }
    // the finish pass's Catmull-Rom in five bilinear taps
    vec3 ssCatmullRom( vec2 uv ) {
      vec2 size = 1.0 / uTexel;
      vec2 sp = uv * size;
      vec2 t1 = floor( sp - 0.5 ) + 0.5;
      vec2 g = sp - t1;
      vec2 w0 = g * ( -0.5 + g * ( 1.0 - 0.5 * g ) );
      vec2 w1 = 1.0 + g * g * ( -2.5 + 1.5 * g );
      vec2 w2 = g * ( 0.5 + g * ( 2.0 - 1.5 * g ) );
      vec2 w3 = g * g * ( -0.5 + 0.5 * g );
      vec2 w12 = w1 + w2;
      vec2 t0 = ( t1 - 1.0 ) * uTexel;
      vec2 t3 = ( t1 + 2.0 ) * uTexel;
      vec2 t12 = ( t1 + w2 / w12 ) * uTexel;
      vec3 r = texture2D( tDiffuse, vec2( t12.x, t0.y ) ).rgb * ( w12.x * w0.y );
      r += texture2D( tDiffuse, vec2( t0.x, t12.y ) ).rgb * ( w0.x * w12.y );
      r += texture2D( tDiffuse, t12 ).rgb * ( w12.x * w12.y );
      r += texture2D( tDiffuse, vec2( t3.x, t12.y ) ).rgb * ( w3.x * w12.y );
      r += texture2D( tDiffuse, vec2( t12.x, t3.y ) ).rgb * ( w12.x * w3.y );
      float ws = w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y;
      return clamp( r / ws, 0.0, 1.0 );
    }

    float ssSeg( vec2 p, vec2 a, vec2 b ) {
      vec2 q = p - a;
      vec2 d = b - a;
      return length( q - d * clamp( dot( q, d ) / dot( d, d ), 0.0, 1.0 ) );
    }
    // a line of half width w (px) at the distance d (px), its edge one px wide
    // y: the same with the shoulders of the groove, a pixel more either side
    vec2 ssInk( float d, float w, float soft ) {
      return 1.0 - smoothstep( vec2( w - soft, w + 1.0 - soft ), vec2( w + soft, w + 1.0 + soft ), vec2( d ) );
    }

    // everything engraved, 0..1 (x, with its shoulders y). p: Strich from the axis; ps: Strich per px
    vec2 ssMarks( vec2 p, float ps, float soft ) {
      vec2 m = vec2( p.x, p.y + uPlate );
      vec2 a = vec2( abs( m.x ), m.y );
      if ( uKind < 0.5 ) return vec2( 0.0 );
      if ( uKind < 1.5 ) {
        // the sliding plate: triangle 4 high, 4.6 wide, three open teeth a
        // side, tips 4 Strich apart, and the line under them
        float d = min( ssSeg( a, vec2( 0.0 ), vec2( 2.3, -4.0 ) ), ssSeg( a, vec2( 0.0, -4.0 ), vec2( 2.3, -4.0 ) ) );
        float tooth = clamp( floor( a.x / 4.0 + 0.5 ), 1.0, 3.0 ) * 4.0;
        d = min( d, ssSeg( vec2( abs( a.x - tooth ), a.y ), vec2( 0.0 ), vec2( 1.15, -2.0 ) ) );
        d = min( d, ssSeg( a, vec2( 0.0, -8.0 ), vec2( 0.0, -260.0 ) ) );
        vec2 ink = ssInk( d / ps, uLine.x, soft );
        // the fixed pointer, a solid tongue: 17.5 deg across, and blacker
        // than a line can be
        float w = ( abs( p.x ) - ( p.y - ${f(RING.wedge)} ) * 0.1539 ) * 0.988;
        ink = max( ink, step( ${f(RING.wedge)}, p.y ) * 1.06 * ssInk( w / ps, 0.0, soft ).x );
        // the ring, turned back under the pointer
        float r = length( p );
        if ( abs( r - ${f(RING.radius)} ) < 19.0 ) {
          vec2 t = vec2( p.x * uRing.x + p.y * uRing.y, p.y * uRing.x - p.x * uRing.y );
          float s = texture2D( tRing, t / ${f(RING.span)} + 0.5 ).r * ${f(RING.reach)};
          ink = max( ink, ssInk( s / ps, uLine.y, soft ) );
        }
        return ink;
      }
      if ( uKind < 2.5 ) {
        // KZF 2: an open triangle 16 x 13.3, two level lines, a post
        float d = min( ssSeg( a, vec2( 0.0 ), vec2( 8.0, -13.3 ) ), ssSeg( a, vec2( 8.9, 0.0 ), vec2( 300.0, 0.0 ) ) );
        d = min( d, ssSeg( a, vec2( 0.0, -13.3 ), vec2( 0.0, -300.0 ) ) );
        return ssInk( d / ps, uLine.x, soft );
      }
      // 6x30: a scale to 50 Strich either side, every 5, the tens taller
      float k = min( floor( a.x / 5.0 + 0.5 ), 10.0 );
      float h = k < 0.5 ? 7.0 : mod( k, 2.0 ) < 0.5 ? 5.0 : 2.5;
      float d = min( ssSeg( a, vec2( k * 5.0, 0.0 ), vec2( k * 5.0, h ) ), ssSeg( m, vec2( -50.0, 0.0 ), vec2( 50.0, 0.0 ) ) );
      return 0.8 * ssInk( d / ps, uLine.x, soft );
    }

    void main() {
      float px = 1.0 / uHpx;
      vec2 q = ( vUv - 0.5 ) * vec2( uAspect, 1.0 );
      vec2 at = q / uR;
      float rho2 = dot( at, at );
      // where in the straight picture this pixel looks. The scale is taken
      // back so that the edge of the field, or of the screen, stays in place
      vec2 s = q * ( 1.0 - uBend * min( rho2, 1.6 ) ) / ( 1.0 - uBend * min( 1.0, 0.25 / ( uR * uR ) ) );
      float rs = length( s ) / uR;
      vec3 mean = max( uGrade * 0.5 * ( vTop + vLow ), vec3( 0.0 ) );
      float meanY = dot( mean, LUMA );
      vec3 lin = vec3( 0.0 );

      if ( rs < 1.02 ) {
        // --- the picture: sharp to a third of the field, poor at the rim ---
        vec2 ur = s / max( length( s ), 1e-5 );
        vec2 as = vec2( 1.0 / uAspect, 1.0 );
        vec2 uv = s * as + 0.5;
        float e = smoothstep( 0.33, 1.0, rs );
        float e2 = e * e;
        // (three taps set as wide as five would show the picture twice)
        #ifdef LITE
          vec2 dr = ur * as * ( 0.7 * uTexel.y + ${f(+(OPTIC.edgeBlur * 0.45).toFixed(3))} / 1440.0 * e2 );
        #else
          vec2 dr = ur * as * ( uTexel.y + ${f(OPTIC.edgeBlur)} / 1440.0 * e2 );
        #endif
        vec3 a = texture2D( tDiffuse, uv + dr ).rgb;
        vec3 b = texture2D( tDiffuse, uv - dr ).rgb;
        float ca = ${f(OPTIC.edgeColour)} * e2;
        #ifdef LITE
          vec3 c0 = uUpscale > 0.5 ? ssCatmullRom( uv ) : texture2D( tDiffuse, uv ).rgb;
          vec3 soft = c0 * 0.40 + ( a + b ) * 0.30;
          vec3 pic = c0;
        #else
          // always the cubic filter: the eyepiece moves every pixel a little,
          // and a bilinear tap would pay for that with the target's outline
          vec3 c0 = ssCatmullRom( uv );
          vec2 dt = vec2( -ur.y, ur.x ) * as * ( uTexel.y + ${f(OPTIC.edgeBlur)} / 1440.0 * e2 );
          vec3 c = texture2D( tDiffuse, uv + dt ).rgb;
          vec3 d = texture2D( tDiffuse, uv - dt ).rgb;
          vec3 soft = c0 * 0.28 + ( a + b ) * 0.20 + ( c + d ) * 0.16;
          vec3 pic = c0;
          if ( uSharp > 0.0 ) {
            vec3 mn = min( c0, min( min( a, b ), min( c, d ) ) );
            vec3 mx = max( c0, max( max( a, b ), max( c, d ) ) );
            vec3 w = sqrt( clamp( min( mn, 1.0 - mx ) / max( mx, vec3( 1e-4 ) ), 0.0, 1.0 ) ) * ( -1.0 / mix( 8.0, 5.0, uSharp ) );
            pic = clamp( ( c0 + ( a + b + c + d ) * w ) / ( 1.0 + 4.0 * w ), 0.0, 1.0 );
          }
        #endif
        // red is drawn outward, blue inward
        soft.r = mix( soft.r, b.r, ca );
        soft.b = mix( soft.b, a.b, ca );
        lin = ssToLinear( clamp( mix( pic, soft, smoothstep( 0.0, 0.35, e ) ), 0.0, 1.0 ) );
        lin = max( uGrade * lin, vec3( 0.0 ) );

        // --- the outer glass: slow shade, never spots ------------------------
        vec2 fr = s / uR;
        float dirt = uHaze * ( 0.65 * ssNoise( fr * 1.3 + 3.7 ) + 0.35 * ssNoise( fr * 2.9 + 11.0 ) );
        lin *= 1.0 - 0.16 * dirt;
        lin *= pow( max( dot( lin, LUMA ), 1e-4 ) / clamp( meanY, 0.004, 0.3 ), ${f(OPTIC.contrast)} );

        // --- stray light in the tube -----------------------------------------
        float veil = uVeil + 0.04 * dirt + ${f(+(OPTIC.veilSun / OPTIC.sunGlare).toFixed(4))} * vSun;
        float ds = length( fr - uSun.xy );
        vec3 glare = mean * veil;
        glare += vec3( 1.0, 0.94, 0.83 ) * vSun * ( 0.10 * exp( -1.1 * ds ) + 0.42 * exp( -4.5 * ds ) );
        glare += vec3( 1.0, 0.80, 0.52 ) * uFlash * ( 1.0 - 0.45 * smoothstep( 0.0, 1.2, length( fr - vec2( 0.55, -0.12 ) ) ) );
        lin = ( lin + glare * ${f(OPTIC.behind)} ) / ( 1.0 + 0.6 * veil );
        lin = mix( lin, ${v3(OPTIC.dazzle)} * ( 1.0 - exp( -1.35 * lin ) ), uDazzle );

        // --- the plates --------------------------------------------------------
        vec2 ink = ssMarks( s / uStrich, px / uStrich, 0.55 + 0.8 * e2 );
        float dark = 1.0 - smoothstep( ${f(OPTIC.lampTo)}, ${f(OPTIC.lampFrom)}, meanY );
        float under = dot( ssToLinear( clamp( soft, 0.0, 1.0 ) ), LUMA );
        lin += ( mean * ${f(OPTIC.shoulder)} + ${v3(OPTIC.lamp)} * smoothstep( 0.0, 0.5, dark ) ) * max( ink.y - ink.x, 0.0 )
          * ( 1.0 - smoothstep( ${f(OPTIC.shoulderUnder[0])}, ${f(OPTIC.shoulderUnder[1])}, under ) );
        // (by night the whole groove is lit, and well over what is behind it)
        lin = mix( lin, mix( lin * ${f(+(1 - OPTIC.ink).toFixed(3))}, lin * 1.6 + ${v3(OPTIC.lamp)}, smoothstep( 0.55, 0.95, dark ) ), min( ink.x, 1.0 ) );
        lin += glare * ${f(+(1 - OPTIC.behind).toFixed(3))};

        // --- eyepiece, stop and eye --------------------------------------------
        lin *= ${v3(OPTIC.tint)} * ( 1.0 - ${f(OPTIC.falloff)} * rs * rs * rs * rs );
        float off = length( uEye.xy + uEye.z * uTanA * at );
        lin *= 1.0 - smoothstep( uPupil.x - uPupil.y, uPupil.x + uPupil.y, off );
        float w = max( ${f(OPTIC.stopEdge)}, px / uR );
        lin *= 1.0 - smoothstep( vec3( 1.0 - w ), vec3( 1.0 + w ), vec3( rs ) + vec3( -${f(OPTIC.stopFringe)}, 0.0, ${f(OPTIC.stopFringe)} ) );
      }

      // --- the blackened tube: one soft arc, lit by the far side of the field ---
      float x = rs - 1.0;
      if ( x > -0.01 && x < 0.10 ) {
        float dy = at.y / sqrt( max( rho2, 1e-6 ) );
        float dx = at.x / sqrt( max( rho2, 1e-6 ) );
        vec3 light = max( uGrade * mix( vTop, vLow, 0.5 + 0.5 * dy ), vec3( 0.0 ) );
        float side = pow( clamp( 0.5 + 0.5 * ( 0.28 * dx - 0.96 * dy ), 0.0, 1.0 ), 1.6 );
        float on = 1.0 - smoothstep( 4.0, 16.0, uEye.z );
        float arc = exp( -pow( ( x - 0.030 ) / 0.017, 2.0 ) ) + 0.35 * exp( -max( x, 0.0 ) / 0.03 );
        lin += light * ${f(OPTIC.tube)} * arc * ( 0.18 + 0.82 * side ) * on
          * smoothstep( -0.002, 0.012, x ) * ( 1.0 - smoothstep( 0.05, 0.10, x ) );
      }

      vec3 o = ssToSRGB( clamp( lin, 0.0, 1.0 ) );
      #ifndef LITE
        // a dither and no more: grain belongs to a film, not to a lens
        vec2 g = gl_FragCoord.xy + vec2( uSeed * 61.7, uSeed * 23.3 );
        o += ( ssHash( g ) + ssHash( g * 1.37 + 17.17 ) - 1.0 ) * uDither / 255.0;
      #endif
      gl_FragColor = vec4( o, 1.0 );
    }`,
};

const _v = new THREE.Vector3();

// lite: the medium tier's version, three taps and no dither
export function makeOpticPass({ lite = false } = {}) {
  const pass = new ShaderPass(OpticShader);
  pass.__kind = 'optic';
  pass.enabled = false;
  pass.lite = lite;
  if (lite) pass.material.defines.LITE = '';
  return pass;
}

// Is this something the pass can draw? (kind 1 needs the range plate)
export function opticUsable(pass, state, camera) {
  if (!pass || pass.__failed || !state || !camera) return false;
  if (!(state.halfField > 0 && state.halfField < 60)) return false;
  if (!OPTIC.kinds[state.kind]) return false;
  if (state.kind === 1 && !pass.uniforms.tRing.value) return false;
  const e5 = camera.projectionMatrix.elements[5];
  return Number.isFinite(e5) && e5 > 0;
}

// The state object and the camera of this frame into the uniforms. The scale
// comes from the projection that really draws the frame, not from the state: the
// bench and the free cameras set the camera themselves. frame: { canvasW,
// canvasH, sourceW, sourceH, sharp, upscale, seed, dither }.
export function syncOpticPass(pass, state, camera, frame) {
  const u = pass.uniforms;
  const kind = OPTIC.kinds[state.kind];
  const e5 = camera.projectionMatrix.elements[5]; // 1 / tan(fov / 2)
  const tanField = Math.tan(state.halfField * DEG);
  const h = Math.max(1, frame.canvasH);
  const uR = 0.5 * tanField * e5;
  const strich = 0.5 * Math.tan(STRICH) * e5;
  if (!Number.isFinite(uR) || !(uR > 0)) return false;
  u.uR.value = uR;
  u.uStrich.value = strich;
  u.uHpx.value = h;
  u.uAspect.value = Math.max(1, frame.canvasW) / h;
  u.uTexel.value.set(1 / Math.max(1, frame.sourceW), 1 / Math.max(1, frame.sourceH));
  u.uSharp.value = frame.sharp || 0;
  u.uUpscale.value = frame.upscale ? 1 : 0;
  u.uSeed.value = frame.seed || 0;
  u.uDither.value = num(frame.dither, 1);

  u.uKind.value = state.kind;
  const a = num(state.ringDeg, 0) * DEG;
  u.uRing.value.set(Math.cos(a), Math.sin(a));
  u.uPlate.value = num(state.plate, 0);
  const strichPx = strich * h;
  const width = ([w, lo, hi]) => 0.5 * Math.max(OPTIC.linePx, Math.min(Math.max(w * strichPx, (lo * h) / 1440), (hi * h) / 1440));
  // the ring's texels are 0.3 Strich: a line much thinner than that would bead
  u.uLine.value.set(width(OPTIC.markLine), Math.max(width(OPTIC.ringLine), 0.19 * strichPx));

  const eye = state.eye;
  u.uEye.value.set(num(eye && eye.x, 0), num(eye && eye.y, 0), num(eye && eye.z, 0));
  u.uPupil.value.set(kind.exit, OPTIC.pupil);
  u.uTanA.value = kind.tanA;
  u.uFlash.value = Math.max(0, num(state.flash, 0));
  u.uDazzle.value = Math.min(1, Math.max(0, num(state.dazzle, 0)));
  u.uHaze.value = Math.min(1, Math.max(0, num(state.haze, OPTIC.haze)));

  const veil = Math.min(0.5, Math.max(0, num(state.veil, OPTIC.veil)));
  let sun = 0;
  const dir = state.sun;
  if (dir && Number.isFinite(dir.x) && Number.isFinite(dir.y) && Number.isFinite(dir.z)) {
    _v.set(dir.x, dir.y, dir.z).transformDirection(camera.matrixWorldInverse);
    if (_v.z < -0.5) {
      const off = Math.acos(Math.min(1, -_v.z)) / DEG;
      sun = 1 - smooth(OPTIC.sunIn, OPTIC.sunOut, off);
      u.uSun.value.set(-_v.x / _v.z / tanField, -_v.y / _v.z / tanField, 0);
    }
  }
  u.uSun.value.z = sun * OPTIC.sunGlare;
  u.uVeil.value = veil;
  return true;
}
