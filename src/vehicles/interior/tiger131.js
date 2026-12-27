import { defineTankInterior } from './registry.js';

// INTERIOR of the detailed Tiger (vehicles/tiger131): the museum vehicle 131, an
// early production Tiger Ausf. E. Numbers only; inside.js there draws it, and the
// simplified layer falls back on the same numbers (index.js _ensureLayer).
//
// Unlike the mid-production one in tiger.js: the tall drum cupola with five
// vision slits behind glass blocks, a slit with its glass in either turret wall,
// no roof periscope for the loader, a rectangular hatch over him.
//
// Every number is read off the model. Its rest frame (x left, z up, F ahead,
// ground at .010) becomes the game's frames like this:
//   hull   (x, z - 0.010, F - 0.082)
//   turret (x, z - 1.790, F - 0.282)
//   gun    (x, z - 2.215, F - 1.462)

export default defineTankInterior('tiger@131', () => {
  const cupola = [0.545, -0.422]; // x, z of its axis
  const dark = 0x2a2b28;
  const grey = 0x4a4d48;
  const side = { thick: 50, mouth: 60, out: 138, slitW: 170, slitH: 24, radius: 8 }; // the slit in a turret wall
  return {
    // what the seats look through (index.js _syncTag)
    tags: {
      commander: 'DRUM CUPOLA — five vision slits',
      gunner_look: 'SEAT VIEW — vision slit in the left wall',
      loader: 'INTERIOR — vision slit in the right wall',
      driver: 'DRIVER’S VISOR',
      radio: 'KZF 2 — bow machine gun',
    },
    stations: {
      commander: {
        frame: 'turret',
        eye: [cupola[0], 0.9395, cupola[1]],
        look: [0, 0],
        // the glass blocks stand round him, one dead ahead: he puts his eyes to
        // the one he faces. `gap`: eye to glass; `slit`: how tall its slit
        // stands before him, in degrees, and in simulator (the real one, 4
        // degrees, shows next to nothing on a screen)
        device: { type: 'blocks', count: 5, radius: 0.313, y: 0.9395, w: 0.149, h: 0.062, lean: 0.21, phase: 0 },
        glass: { gap: 0.105, slit: 9.9, slitSim: 6.5 },
        limits: { yaw: null, pitch: [-0.2, 0.2] },
        fov: 50,
        hatch: { eye: [cupola[0], 1.57, cupola[1]], fov: 70 },
        // the 6x30 field glasses, head out
        glasses: { kind: 3, halfField: 4.25, fov: 9.44 },
        seat: [0.49, 0.136, -0.48],
      },
      gunner: {
        frame: 'turret',
        eye: [0.4, 0.485, 0.42],
        device: { type: 'sight', w: 0.1, h: 0.045, dist: 0.06 },
        seat: [0.53, -0.198, 0.195],
        // head back off the TZF 9b: the breech beside him, the slit at his left
        vision: { frame: 'turret', eye: [0.52, 0.54, 0.218], look: [0.3, -0.08], device: { type: 'none' }, limits: { yaw: [-2.4, 2.2], pitch: [-1.0, 0.7] }, fov: 72 },
      },
      loader: {
        frame: 'turret',
        eye: [-0.62, 0.57, -0.382],
        look: [0.8, -0.22],
        device: { type: 'none' },
        hatch: { eye: [-0.653, 1.4, -0.098], fov: 70 },
        seat: [-0.58, -0.171, 0.09],
      },
      driver: {
        frame: 'hull',
        eye: [0.505, 1.577, 2.251],
        look: [0, 0],
        device: { type: 'slit', w: 0.2115, h: 0.0495, dist: 0.1, bezel: 0.01, depth: 0.01 },
        glass: { gap: 0.1, slit: 12, slitSim: 8 },
        limits: { yaw: [-0.42, 0.42], pitch: [-0.14, 0.12] },
        fov: 50,
        hatch: { eye: [0.9, 2.36, 1.916], fov: 70 },
        seat: [0.505, 0.85, 2.018],
      },
      radio: {
        frame: 'hull',
        eye: [-0.39, 1.577, 1.94],
        look: [0, 0],
        // the KZF 2 through the ball mount: 1.8x, an 18 degree field; its
        // objective is put ahead of the MG's muzzle
        device: { type: 'periscope', w: 0.05, h: 0.036, dist: 0.07, rise: 0, fwd: 0.95, bezel: 0.02, depth: 0.05 },
        limits: { yaw: [-0.26, 0.26], pitch: [-0.17, 0.34] },
        fov: 26,
        // ...drawn as the instrument it is where that is up (index.js optic)
        optic: { kind: 2, halfField: 9, fov: 19.96 },
        hatch: { eye: [-0.9, 2.36, 1.916], fov: 70 },
        seat: [-0.505, 0.85, 1.98],
      },
    },
    // where the world is seen from; nothing is cast at the model for it. The
    // driver's is just ahead of the open visor.
    apertures: { driver: { through: 0.34 } },
    // glass that shows the world from every seat: centre of its inner face, the
    // way out through it (yaw, pitch up), size. The inner face and the clear
    // opening are read off the model once it is there (blockGlass.js
    // measuring). `glass`, in mm from that face: thickness, the mouth of the
    // slit in the armour behind it and its outer edge, the slit's size
    windows: [
      ...[0, 1, 2, 3, 4].map((i) => {
        const a = (i / 5) * Math.PI * 2;
        return { frame: 'turret', pos: [cupola[0] + Math.sin(a) * 0.3145, 0.9395, cupola[1] + Math.cos(a) * 0.3145], yaw: a, w: 0.129, h: 0.05, seat: 'commander', glass: { thick: 53, mouth: 61, out: 136, slitW: 188, slitH: 15, radius: 7.2, ...(i ? {} : { vane: { x: 2, r: 1.6, z: 134 } }) } };
      }),
      { frame: 'turret', pos: [0.8979, 0.508, 0.502], yaw: Math.PI / 2 - 0.2531, w: 0.136, h: 0.064, glass: side },
      { frame: 'turret', pos: [-0.9095, 0.509, 0.4106], yaw: -(Math.PI / 2 - 0.3491), w: 0.136, h: 0.064, glass: side },
      { frame: 'hull', set: 'front', pos: [0.504, 1.571, 2.351], yaw: 0, pitch: 0.157, w: 0.2115, h: 0.0495, seat: 'driver', glass: { thick: 81, mouth: 92, out: 190, slitW: 220, slitH: 26, radius: 9 } },
    ],
    // openings in the roofs, closed from below while the lids are shut
    lids: [
      { role: 'commander', frame: 'turret', pos: [cupola[0], 1.066, cupola[1]], r: 0.237 },
      { role: 'loader', frame: 'turret', pos: [-0.653, 0.832, -0.098], size: [0.47, 0.36] },
      { role: 'driver', frame: 'hull', pos: [0.905, 1.79, 1.923], r: 0.262 },
      { role: 'radio', frame: 'hull', pos: [-0.905, 1.79, 1.923], r: 0.262 },
    ],
    breech: {
      type: 'vertical',
      pos: [0, 0, -0.871],
      size: [0.32, 0.32, 0.61],
      recoilLength: 0.58,
      guardLength: 0.95,
      openTravel: 0.15,
      caliber: 88,
      caseLength: 0.571,
      // the base of a round that is home; the canvas bag between the rails: its
      // back plate, front and floor, half width
      seatZ: -0.93,
      bag: { rear: -1.8, front: -1.2, floor: -0.61, half: 0.21, lip: 0.06 },
    },
    layout: {
      driverWheel: { pos: [0.529, 1.2955, 2.24], r: 0.149 },
      hull: {
        floorY: 0.507, crewFloorY: 1.032, roofY: 1.787, rearZ: -0.8, firewallZ: -0.8,
        glacisTopZ: 2.353, frontZ: 2.417, lowFrontY: 1.26, halfWidth: 1.49, lowerHalfWidth: 0.9, sponsonY: 1.25,
      },
      turret: { cz: 0.085, rx: 1.078, rz: 1.165, y0: 0, y1: 0.83, ringR: 0.93, basketY: -0.745 },
      // four racks of 16 on the sponsons, noses forward
      racks: [
        { frame: 'hull', center: [1.195, 1.51, 0.18], size: [0.56, 0.5, 2.05], face: 'nz', round: 0.095 },
        { frame: 'hull', center: [-1.195, 1.51, 0.18], size: [0.56, 0.5, 2.05], face: 'nz', round: 0.095 },
      ],
      transmission: { frame: 'hull', pos: [-0.04, 0.88, 1.72], size: [0.62, 0.66, 1.3] },
      shaft: { frame: 'hull', from: [0, 0.68, -0.8], to: [0, 0.68, 1.05], size: 0.24 },
      radio: { frame: 'hull', pos: [-0.06, 1.42, 1.86], size: [0.62, 0.22, 0.24] },
      traverse: { frame: 'turret', pos: [0.02, -0.55, 0.45], size: [0.36, 0.3, 0.36] },
      // the roof lamps, loader's side first
      domeLight: { frame: 'turret', pos: [-0.585, 0.745, 0.372] },
      lamps: [
        { frame: 'turret', pos: [-0.585, 0.745, 0.372] },
        { frame: 'turret', pos: [0.697, 0.75, 0.06] },
        { frame: 'hull', pos: [0, 1.725, 1.868] },
      ],
      hatches: [
        { frame: 'turret', pos: [cupola[0], 1.07, cupola[1]], r: 0.24, cupola: { r: 0.33, y0: 0.83, y1: 1.08 } },
        { frame: 'turret', pos: [-0.653, 0.83, -0.098], r: 0.2 },
        { frame: 'hull', pos: [0.905, 1.787, 1.923], r: 0.25 },
        { frame: 'hull', pos: [-0.905, 1.787, 1.923], r: 0.25 },
      ],
      extras: [
        // the TZF 9b, the two handwheels, the MG 34 beside the gun
        { frame: 'turret', pos: [0.44, 0.49, 0.85], cyl: true, r: 0.045, len: 0.8, axis: 'z', color: dark },
        { frame: 'turret', pos: [0.225, -0.133, 0.551], cyl: true, r: 0.12, len: 0.03, axis: 'x', color: dark },
        { frame: 'turret', pos: [0.49, 0.243, 0.689], cyl: true, r: 0.12, len: 0.03, axis: 'z', color: dark },
        { frame: 'turret', pos: [-0.453, 0.49, 0.85], size: [0.08, 0.11, 0.6], color: dark },
        // the steering wheel and its column, the MG in the front plate
        { frame: 'hull', pos: [0.529, 1.2955, 2.24], cyl: true, r: 0.149, len: 0.025, axis: 'z', color: dark },
        { frame: 'hull', pos: [0.529, 1.1, 2.31], size: [0.05, 0.4, 0.05], color: grey },
        { frame: 'hull', pos: [-0.534, 1.56, 2.2], size: [0.08, 0.1, 0.4], color: dark },
        { frame: 'hull', pos: [-0.39, 1.577, 2.13], cyl: true, r: 0.02, len: 0.24, axis: 'z', color: dark },
      ],
    },
  };
});
