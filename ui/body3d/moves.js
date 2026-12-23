// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor (Trial, issue 32): how each of the game's 35 body sliders shapes the real Lucia and Jason (rig.js puts it on the skin).
//
// The 12 "Weight" and the 14 "Muscle" sliders use the game's own ready body shapes, each only for the bones of its part. Weight: the thin
// shape is -1, the heavy one +1. Muscle: what lies between the regular and the muscle shape, put on the character's own body, plus the lines
// between the muscles, which bones cannot show. The other nine have no ready shape: they are made by hand here. 0 is always the
// character's own body. How far the game itself goes at -1 and +1 is not known here: that is for a test in the game.
//
//   SLIDERS[name]   {part: its own part of the body (rig.js, REGIONS), near: the parts beside it and how much of the move they keep, bones, up, down}; up: above 0, down: below 0
//     up / down     {to, from, k: a ready shape and how much of it, pose: bones moved by hand, spots, ball, dome, shift: moves of the skin itself, gain: how
//                   much of all of it}; k, gain and spots can be {lucia, jason} where the two need another amount
//   field(side, S, who)   what the hand-made moves of one side do to the skin: 3 numbers a point (decimetres), or null
export const own = (v, who) => (v && typeof v === 'object' && !Array.isArray(v) ? v[who] : v);
const RAD = Math.PI / 180, clamp = (x, a, b) => x < a ? a : x > b ? b : x, sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------------------------------------ which bones of the game's rig hold which part
export const BONES = {
  neck: /^BM_(Neck|Throat)\d$|^BM_[LR]_(NeckBack|Mastoid)\d$/,
  shoulder: /^BM_[LR]_(Clavicle|Deltoid(Mid|Front|Back)|Arm[Pp]it|Trapezius)$|^MH_[LR]_(ArmPit|HumerusHead|Collarbone)$/,
  upperarm: /^BM_[LR]_(UpperArm(Lo)?|Bicep|Tricep)$|^MH_[LR]_(Bicep|TricepLower|ElbowCrease|ElbowUpper)$/,
  biceps: /^BM_[LR]_Bicep$|^MH_[LR]_(Bicep|ElbowCrease)$/, triceps: /^BM_[LR]_Tricep$|^MH_[LR]_(TricepLower|ElbowUpper)$/, armRound: /^BM_[LR]_UpperArm(Lo)?$/,
  forearm: /^BM_[LR]_(Forearm|Brachioradialis)$|^MH_[LR]_(ElbowLower|InnerElbow|WristVolume(In|Out))$|^RB_[LR]_Wrist0[123]$/,
  chest: /^BM_[LR]_(Pectoralis(Lo)?|Breast|(Bot|Top)_Breast)$|^SEC_[LR]_(Full|Mid)_Breast$|^BM_Cleavage$/,
  back: /^BM_[LR]_(Scapula|Spine4|Spine3)$|^BM_RearSpine[345]$|^MH_[LR]_(Teres|Latissimus)$/,
  obliques: /^BM_[LR]_(Spine[012]|RearSpine0|Spine3Pinch)$|^BM_RearSpine[12]$/,
  belly: /^BM_Stomach(Upper|_low|_[LR]_low)?$/,
  hip: /^BM_[LR]_Pelvis$|^MH_[LR]_Hip(Side|Front)?$|^BM_pelvisFront$/,
  butt: /^(BM|MH)_[LR]_Butt$|^BM_pelvisRear(Lo)?$/,
  thigh: /^BM_[LR]_(Thigh(Inner)?|Quadriceps|Hamstrings)$|^MH_[LR]_(Thigh|KneeRear)$|^RB_[LR]_Thigh0[123]$/,
  calf: /^BM_[LR]_(Calf|AnkleCounter)$|^MH_[LR]_(Calf|Knee|KneeCrease)$/,
};
const BUST = /^BM_[LR]_Breast$/, SEAT = /^BM_[LR]_Butt$/;                             // (the finer bones of a part hang on these and go along)

// ------------------------------------------------------------------------------------------------ muscles: soft pads and the lines between them
// one spot: [where, a, b, wide, long, high, turned, flat]. On a limb a goes around it (degrees: 0 the front, 90 the outer side, 180 the back, -90
// the inner side) and b along it (0: its upper joint, 1: its lower one). On the trunk ("front", "back", "side") a is the way from the middle
// line ("side": to the front) and b the height (0: the hip joints, 1: the shoulder joints). wide and long: half its size (decimetres); high: millimetres
// at the slider's end, below 0 a groove; turned: degrees; flat: 1 a round top, 2 a flat one. Both sides of the body get it
const ABS = (h, x = 1) => [
  ...[0.342, 0.462].map(b => ['front', 0.31 * x, b, 0.27 * x, 0.25, h, 0, 2]), ['front', 0.33 * x, 0.572, 0.28 * x, 0.23, h * 0.9, 8, 2], ['front', 0.27 * x, 0.165, 0.27 * x, 0.52, h * 0.45, -6, 2],
  ['front', 0, 0.45, 0.06, 0.92, -h * 0.75, 0, 2], ['front', 0.69 * x, 0.4, 0.09, 0.85, -h * 0.7, 3, 2]];
const MUSCLE = {
  belly: {lucia: ABS(3.4), jason: ABS(4.6, 1.14)},
  obliques: {
    lucia: [['side', 0.42, 0.4, 0.42, 0.42, 6.5, -25, 1.4], ['side', 0.5, 0.63, 0.3, 0.1, 4.5, -28, 1.4], ['side', 0.34, 0.7, 0.3, 0.1, 4.5, -28, 1.4], ['front', 1.02, 0.13, 0.08, 0.5, -4.5, -42, 1.5], ['front', 0.86, 0.36, 0.07, 0.6, -2.6, 4, 1.5]],
    jason: [['side', 0.22, 0.46, 0.7, 0.62, 23, -18, 1.4], ['side', 0.6, 0.62, 0.36, 0.13, 8, -28, 1.4], ['side', 0.4, 0.7, 0.36, 0.13, 8, -28, 1.4], ['front', 1.1, 0.15, 0.08, 0.5, -4.5, -42, 1.5], ['front', 0.98, 0.36, 0.07, 0.6, -2.6, 4, 1.5]],
  },
  chest: {
    lucia: [['front', 0.72, 0.93, 0.52, 0.34, 9, 14, 1.4], ['front', 0, 0.88, 0.09, 0.55, -3, 0, 1.6], ['front', 1.25, 0.86, 0.28, 0.4, 5.5, 30, 1.2]],
    jason: [['front', 0.86, 0.84, 0.66, 0.44, 7, 8, 1.8], ['front', 0.8, 0.965, 0.6, 0.26, 4, 12, 1.4], ['front', 0, 0.86, 0.09, 0.62, -3.4, 0, 1.8], ['front', 0.8, 0.705, 0.62, 0.07, -2.2, 6, 1.4]],
  },
  back: [['back', 0, 0.55, 0.08, 1.45, -4, 0, 2], ['back', 0.3, 0.36, 0.17, 0.75, 4.5, 0, 1.6], ['back', 1.15, 0.66, 0.4, 0.62, 6, -14, 1.4], ['side', -0.45, 0.68, 0.4, 0.5, 5, 0, 1.3], ['back', 0.98, 0.87, 0.36, 0.2, 4.5, -20, 1.4], ['back', 0.36, 0.86, 0.2, 0.55, 3.5, -10, 1.4], ['back', 0.68, 0.72, 0.07, 0.42, -2.4, -24, 1.4]],
  shoulder: [['upper arm', 85, 0.08, 0.42, 0.46, 6.5, 0, 1.4], ['upper arm', 12, 0.08, 0.3, 0.42, 5, 0, 1.4], ['upper arm', 158, 0.08, 0.3, 0.42, 5, 0, 1.4], ['upper arm', 80, 0.42, 0.45, 0.09, -2.4, 0, 1.5], ['upper arm', 47, 0.14, 0.06, 0.34, -1.6, 0, 1.5]],
  biceps: [['upper arm', 4, 0.62, 0.36, 0.6, 7, 0, 1.4], ['upper arm', 62, 0.62, 0.07, 0.5, -2.4, 0, 1.5]],
  triceps: [['upper arm', 140, 0.42, 0.25, 0.52, 6.5, 0, 1.4], ['upper arm', -148, 0.5, 0.25, 0.58, 6.5, 0, 1.4], ['upper arm', 178, 0.76, 0.13, 0.34, -3, 0, 1.6]],
  armRound: [['upper arm', 96, 0.64, 0.2, 0.55, 4.5, 0, 1.4], ['upper arm', -86, 0.5, 0.25, 0.6, 3.5, 0, 1.3]],
  forearm: [['forearm', 48, 0.18, 0.26, 0.48, 5.5, 0, 1.4], ['forearm', -72, 0.26, 0.28, 0.55, 5.5, 0, 1.4], ['forearm', 140, 0.25, 0.24, 0.5, 4.5, 0, 1.4], ['forearm', 92, 0.32, 0.05, 0.5, -1.8, 0, 1.5], ['forearm', -5, 0.34, 0.06, 0.5, -1.8, 0, 1.5]],
  butt: [['back', 0.74, 0.0, 0.5, 0.5, 7, 0, 1.4], ['back', 0.82, 0.13, 0.46, 0.3, 5, -18, 1.3], ['side', -0.3, 0.04, 0.22, 0.3, -4, 0, 1.2]],
  hip: {
    lucia: [['side', -0.08, 0.2, 0.42, 0.32, 17, 0, 1.3], ['side', 0.46, 0.08, 0.26, 0.45, 10, 0, 1.3], ['side', 0.16, 0.02, 0.1, 0.34, -3, 0, 1.4]],
    jason: [['side', -0.22, 0.2, 0.42, 0.32, 13, 0, 1.3], ['side', 0.42, 0.08, 0.26, 0.45, 8, 0, 1.3], ['side', 0.08, 0.02, 0.1, 0.34, -3, 0, 1.4]],
  },
  thigh: [['thigh', 4, 0.5, 0.36, 1.05, 5, 0, 1.5], ['thigh', 60, 0.58, 0.4, 0.95, 7, 0, 1.5], ['thigh', -42, 0.85, 0.27, 0.34, 8.5, 12, 1.4], ['thigh', 40, 0.82, 0.2, 0.4, 4, 0, 1.4], ['thigh', -98, 0.22, 0.4, 0.62, 5, 0, 1.2],
    ['thigh', -158, 0.55, 0.27, 0.9, 5.5, 0, 1.4], ['thigh', 150, 0.54, 0.27, 0.9, 5.5, 0, 1.4], ['thigh', 178, 0.62, 0.08, 0.7, -2.4, 0, 1.5], ['thigh', 106, 0.6, 0.09, 0.95, -3.2, 0, 1.6], ['thigh', 28, 0.66, 0.06, 0.6, -2, 0, 1.5], ['thigh', 0, 0.925, 0.2, 0.09, -2.2, 0, 1.5]],
  calf: [['calf', -148, 0.26, 0.34, 0.6, 9, 0, 1.5], ['calf', 146, 0.23, 0.3, 0.54, 8, 0, 1.5], ['calf', 180, 0.27, 0.07, 0.48, -3.4, 0, 1.6], ['calf', -112, 0.52, 0.18, 0.5, 3.4, 0, 1.4], ['calf', 112, 0.5, 0.18, 0.5, 3.4, 0, 1.4], ['calf', 28, 0.32, 0.14, 0.8, 3, 0, 1.4]],
  neck: [['neck', 42, 0.42, 0.14, 0.62, 7, 20, 1.4], ['neck', 146, 0.12, 0.36, 0.5, 11, 0, 1.3], ['neck', 0, 0.12, 0.14, 0.3, -3.5, 0, 1.4]],
};

// ------------------------------------------------------------------------------------------------ the 35 sliders
const weight = (part, bones, more = {}) => ({part, near: NEAR[part], bones: BONES[bones], up: {to: 'heavy', ...more.up}, down: {to: 'thin', ...more.down}});
const muscle = (part, key, k = 1, more = {}) => ({part, near: NEAR[part], bones: BONES[key], up: {from: 'regular', to: 'muscle', k, spots: MUSCLE[key], ...more}, down: null});
// how much of its move a slider keeps on the parts beside its own (on its own: all of it, on any other: next to nothing)
export const NEAR = {back: {shoulder: 0.5, obliques: 0.5, chest: 0.3}, belly: {obliques: 0.65, hip: 0.4}, butt: {thigh: 0.5, hip: 0.5}, calf: {thigh: 0.6}, chest: {shoulder: 0.5, belly: 0.4, back: 0.3}, forearm: {'upper arm': 0.7}, hip: {butt: 0.45, thigh: 0.55, belly: 0.25, obliques: 0.4},
  neck: {shoulder: 0.55, chest: 0.4}, obliques: {back: 0.4, hip: 0.4, belly: 0.4}, shoulder: {'upper arm': 0.7, neck: 0.5, chest: 0.4, back: 0.4}, thigh: {butt: 0.5, hip: 0.6}, 'upper arm': {shoulder: 0.45, forearm: 0.7}};
const FLAT = {lucia: 1, jason: 1.8};
export const SLIDERS = {
  'Weight: belly': weight('belly', 'belly', {up: {k: {lucia: 1.75, jason: 2.1}}, down: {k: {lucia: 1.9, jason: 1.7}}}),
  'Weight: obliques': weight('obliques', 'obliques', {up: {k: 0.6}, down: {k: {lucia: 1.6, jason: 1.2}}}),
  'Weight: back': weight('back', 'back', {up: {k: {lucia: 0.62, jason: 1}}}),
  'Weight: chest': weight('chest', 'chest', {up: {k: {lucia: 0.65, jason: 0.55}}}),
  'Weight: hip': weight('hip', 'hip', {down: {spots: {lucia: null, jason: [['side', 0.1, 0.05, 0.75, 0.6, -19, 0, 1.2]]}}}),
  'Weight: butt': weight('butt', 'butt'),
  'Weight: thigh': weight('thigh', 'thigh'),
  'Weight: calf': weight('calf', 'calf'),
  'Weight: shoulder': weight('shoulder', 'shoulder'),
  'Weight: upper arm': weight('upper arm', 'upperarm'),
  'Weight: forearm': weight('forearm', 'forearm'),
  'Weight: neck': weight('neck', 'neck', {up: {k: 1.3}, down: {k: 1.3}}),
  'Muscle: back': muscle('back', 'back'),
  'Muscle: belly': muscle('belly', 'belly', 0.5),
  'Muscle: biceps': muscle('upper arm', 'biceps'),
  'Muscle: triceps': muscle('upper arm', 'triceps', 0.8),
  'Muscle: upper arm': muscle('upper arm', 'armRound'),
  'Muscle: butt': muscle('butt', 'butt'),
  'Muscle: calf': muscle('calf', 'calf'),
  'Muscle: chest': muscle('chest', 'chest', {lucia: 0.35, jason: 1}, {gain: {lucia: 1.2, jason: 1}}),
  'Muscle: forearm': muscle('forearm', 'forearm'),
  'Muscle: hip': muscle('hip', 'hip', {lucia: 0.2, jason: 1}),
  'Muscle: neck': muscle('neck', 'neck', 1, {gain: {lucia: 1.35, jason: 1}}),
  'Muscle: obliques': muscle('obliques', 'obliques', {lucia: 1, jason: 0.3}),
  'Muscle: shoulder': muscle('shoulder', 'shoulder'),
  'Muscle: thigh': muscle('thigh', 'thigh'),
  // by hand. pose: [bones, {move: [out, up, front] (decimetres), tip: degrees up, apart: degrees to the side, size}]. A flat chest hangs less on these bones: more of it
  'Chest: volume': {part: 'chest', up: {gain: FLAT, pose: [[BUST, {size: 1.36, move: [0.02, -0.03, 0.03]}]]}, down: {gain: FLAT, pose: [[BUST, {size: 0.62, move: [0, 0.02, -0.05]}]]}},
  'Chest: lift': {part: 'chest', up: {gain: FLAT, pose: [[BUST, {tip: 21, move: [0, 0.14, 0.03]}]]}, down: {gain: FLAT, pose: [[BUST, {tip: -20, move: [0, -0.19, 0]}]]}},
  'Chest: height': {part: 'chest', up: {gain: FLAT, pose: [[BUST, {move: [0, 0.33, -0.03]}]]}, down: {gain: FLAT, pose: [[BUST, {move: [0, -0.33, 0.05]}]]}},
  'Hip: height': {part: 'hip', up: {shift: {at: 0.09, half: 0.36, up: 0.42}}, down: {shift: {at: 0.09, half: 0.36, up: -0.42}}},
  'Butt: shape': {part: 'butt', up: {pose: [[SEAT, {move: [0, 0.1, -0.04]}]], ball: 'seat'}, down: null},
  'Thigh: upper width': {part: 'thigh', up: {spots: [['thigh', 88, 0.27, 0.95, 0.8, 27, 0, 1.2], ['thigh', -78, 0.24, 0.42, 0.55, 7, 0, 1.2], ['thigh', 172, 0.26, 0.5, 0.55, 8, 0, 1.1], ['thigh', 12, 0.24, 0.55, 0.6, 9, 0, 1.1]]}, down: null},
  // the three the engine named later: the figure's own names stay, so a body file and this one agree (body-page.js finds them by the slider's id)
  'Other: 2651eb30': {part: 'chest', up: {gain: FLAT, pose: [[BUST, {move: [0.21, 0, -0.03], apart: 8}]]}, down: {gain: FLAT, pose: [[BUST, {move: [-0.16, 0, 0.03], apart: -7}]]}},   // Breasts: spacing
  'Other: 7de8f05d': {part: 'belly', up: {dome: {lucia: {at: 0.3, long: 1.5, wide: 1.32, high: 0.62}, jason: {at: 0.33, long: 1.7, wide: 1.5, high: 0.66}}}, down: null},             // Belly: roundness
  'Other: b0eae798': {part: 'chest', up: {ball: 'chest', pose: [[BUST, {size: 1.08, move: [0, 0.07, 0.03]}]]}, down: null},   // Breasts: plastic
};
export const sides = Object.entries(SLIDERS).flatMap(([name, s]) => [s.up, s.down].flatMap((x, end) => x ? [{name, end, ...x, bones: s.bones, part: s.part, near: s.near}] : []));   // every side that moves something

// ------------------------------------------------------------------------------------------------ the places on the skin
const LIMB = {thigh: ['thigh_', 'calf_', ['thigh_', 'calf_', 'butt_']], calf: ['calf_', 'foot_', ['calf_', 'foot_', 'thigh_']], 'upper arm': ['upperarm_', 'lowerarm_', ['upperarm_', 'lowerarm_', 'clavicle_']], forearm: ['lowerarm_', 'hand_', ['lowerarm_', 'upperarm_']], neck: ['neck_01', 'head', ['neck_01', 'clavicle_', 'spine_03']]};
const inTrunk = ix => TRUNK.map(k => ix[k]).filter(k => k >= 0);                       // (our own figure has no bones for the belly, the butt and the chest)
const TRUNK = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'belly', 'butt_l', 'butt_r', 'breast_l', 'breast_r', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r'];
// S: {n, nb, P, all (each point's share of the page's bones), rep}; N: smooth normals; J: joints; ix: the bones' numbers
export function places(S, N, J, ix) {
  const made = new Map(), low = (J[ix.thigh_l][1] + J[ix.thigh_r][1]) / 2, high = (J[ix.upperarm_l][1] + J[ix.upperarm_r][1]) / 2, P = S.P;
  const of = (where, s) => {
    const key = where + s; let m = made.get(key); if (m) return m; const g = s === 'l' ? 1 : -1, pts = [], a = [], b = [], r = [], w = [], L = LIMB[where];
    if (L) {
      const j = k => J[ix[k.endsWith('_') ? k + s : k]], A = j(L[0]), B = j(L[1]), d = [0, 1, 2].map(c => B[c] - A[c]), len = Math.hypot(...d); for (let c = 0; c < 3; c++) d[c] /= len;
      const f = [-d[2] * d[0], -d[2] * d[1], 1 - d[2] * d[2]], fl = Math.hypot(...f), F = f.map(v => v / fl), o = [d[1] * F[2] - d[2] * F[1], d[2] * F[0] - d[0] * F[2], d[0] * F[1] - d[1] * F[0]], side = Math.sign(o[0] || 1) * g, O = o.map(v => v * side);   // F: the front, O: away from the body
      const hold = L[2].flatMap(k => k.endsWith('_') ? (where === 'neck' ? [ix[k + 'l'], ix[k + 'r']] : [ix[k + s]]) : [ix[k]]);
      for (let i = 0; i < S.n; i++) {
        if (S.rep[i] !== i) continue; let q = 0; for (const h of hold) q += S.all[i * S.nb + h]; if (q < 0.04) continue;
        const x = P[i * 3] - A[0], y = P[i * 3 + 1] - A[1], z = P[i * 3 + 2] - A[2], u = x * d[0] + y * d[1] + z * d[2]; if (u < -1.4 || u > len + 1.4) continue;
        const px = x - d[0] * u, py = y - d[1] * u, pz = z - d[2] * u, front = px * F[0] + py * F[1] + pz * F[2], out = px * O[0] + py * O[1] + pz * O[2];
        if (where === 'neck' && out < -0.02) continue; pts.push(i); a.push(Math.atan2(out, front) / RAD); b.push(u / len); r.push(Math.hypot(px, py, pz)); w.push(sstep(0.04, 0.5, q));
      }
      m = {pts, a, b, r, w, len, limb: true};
    } else {
      const hold = inTrunk(ix), face = where === 'side' ? 0 : 2, sign = where === 'back' ? -1 : where === 'side' ? g : 1;
      for (let i = 0; i < S.n; i++) {
        if (S.rep[i] !== i || P[i * 3] * g < -0.6) continue; let q = 0; for (const h of hold) q += S.all[i * S.nb + h]; const turn = N[i * 3 + face] * sign; if (q < 0.04 || turn < 0.05) continue;
        pts.push(i); a.push(where === 'side' ? P[i * 3 + 2] : P[i * 3] * g); b.push((P[i * 3 + 1] - low) / (high - low)); r.push(1); w.push(sstep(0.04, 0.5, q) * sstep(0.05, 0.6, turn));
      }
      m = {pts, a, b, r, w, len: high - low, limb: false};
    }
    made.set(key, m); return m;
  };
  return {of, low, high, P, N, S, J, ix, marks: marks(S, J, ix, low, high)};
}
// where the round shapes sit: the farthest point of the seat and of the chest on one side, the front of the belly
function marks(S, J, ix, low, high) {
  const P = S.P, far = (hold, dir, ok) => { let best = null, top = -1e9; for (let i = 0; i < S.n; i++) { if (P[i * 3] < 0.25 || !ok(P[i * 3 + 1])) continue; let q = 0; for (const h of hold) q += S.all[i * S.nb + ix[h]]; if (q > 0.5 && P[i * 3 + 2] * dir > top) { top = P[i * 3 + 2] * dir; best = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]; } } return best; };
  const at = b => low + b * (high - low), mid = b => { let z = -1e9; for (let i = 0; i < S.n; i++) if (Math.abs(P[i * 3]) < 0.25 && Math.abs(P[i * 3 + 1] - at(b)) < 0.2) z = Math.max(z, P[i * 3 + 2]); return z; };
  return {seat: far(['butt_l', 'pelvis'], -1, y => y < at(0.2)) || [0.7, at(-0.03), -1.3], chest: far(['breast_l', 'spine_03'], 1, y => y < at(0.95) && y > at(0.6)) || [0.7, at(0.74), 1.2], belly: [0, at(0.3), mid(0.3) > -9 ? mid(0.3) : 1.2]};
}
const BALL = {                                                                         // the round shape each ball pushes the skin out to: middle and half axes, from the mark
  seat: ([x, y, z]) => ({c: [x, y + 0.16, z + 0.78], r: [0.8, 0.86, 1.0]}),
  chest: ([x, y, z], who) => who === 'jason' ? {c: [x + 0.12, y + 0.18, z - 0.62], r: [0.78, 0.72, 0.76]} : {c: [x + 0.04, y + 0.14, z - 0.56], r: [0.71, 0.73, 0.67]},
};

// ------------------------------------------------------------------------------------------------ the moves of the skin itself
export function field(side, at, who) {
  const list = own(side.spots, who); if (!list && !side.ball && !side.dome && !side.shift) return null;
  const {S, P, N, marks: M, low, high} = at, F = new Float32Array(S.n * 3);
  for (const [where, a, b, wide, long, h, tilt = 0, flat = 1] of list || []) for (const s of ['l', 'r']) {
    const m = at.of(where, s), c = Math.cos(tilt * RAD), q = Math.sin(tilt * RAD), once = !m.limb && a === 0 ? 0.5 : 1;   // (a spot on the middle line is met by both sides)
    for (let k = 0; k < m.pts.length; k++) {
      const y = (m.b[k] - b) * m.len; if (Math.abs(y) > (long + wide) * 2.2) continue; let x = m.a[k] - a; if (m.limb) { x -= Math.round(x / 360) * 360; x *= RAD * m.r[k]; }
      const u = (x * c + y * q) / wide, v = (y * c - x * q) / long, d = u * u + v * v; if (d > 6) continue;
      const g = Math.exp(-Math.pow(d, flat)) * h * 0.01 * m.w[k] * once, i = m.pts[k] * 3; F[i] += N[i] * g; F[i + 1] += N[i + 1] * g; F[i + 2] += N[i + 2] * g;
    }
  }
  if (side.ball) {
    const {c, r} = BALL[side.ball](M[side.ball], who), hold = inTrunk(at.ix);
    for (const g of [1, -1]) for (let i = 0; i < S.n; i++) {
      const x = (P[i * 3] - c[0] * g) / r[0], y = (P[i * 3 + 1] - c[1]) / r[1], z = (P[i * 3 + 2] - c[2]) / r[2], l = Math.hypot(x, y, z); if (l > 1 || l < 0.2 || P[i * 3] * g < 0) continue;
      const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2], face = (x * nx + y * ny + z * nz) / l; if (face < 0) continue; let q = 0; for (const h of hold) q += S.all[i * S.nb + h];
      const k = (1 / l - 1) * sstep(0, 0.32, 1 - l) * sstep(0, 0.35, face) * sstep(0.3, 0.8, q); F[i * 3] += (P[i * 3] - c[0] * g) * k; F[i * 3 + 1] += (P[i * 3 + 1] - c[1]) * k; F[i * 3 + 2] += (P[i * 3 + 2] - c[2]) * k;
    }
  }
  if (side.dome) {                                                                    // a round belly: a soft dome on the front, highest near the navel, nothing left of it at the ribs, the sides and the legs
    const {at: b, long, wide, high: h} = own(side.dome, who), hold = inTrunk(at.ix);
    for (let i = 0; i < S.n; i++) {
      const x = P[i * 3] / wide, y = (P[i * 3 + 1] - low - b * (high - low)) / long, d = 1 - x * x - y * y; if (d <= 0) continue; const f = sstep(-0.15, 0.45, N[i * 3 + 2]); if (!f) continue; let q = 0; for (const j of hold) q += S.all[i * S.nb + j];
      const g = d ** 1.5 * h * f * sstep(0.2, 0.8, q) / Math.hypot(0.4 * x, 0.25 * y, 1); F[i * 3] += 0.4 * x * g; F[i * 3 + 1] += 0.25 * y * g; F[i * 3 + 2] += g;
    }
  }
  if (side.shift) {                                                                   // the widest place of the hips goes up or down, the waist and the legs stay
    const {at: b, half, up} = side.shift, hold = inTrunk(at.ix);
    for (let i = 0; i < S.n; i++) {
      const v = ((P[i * 3 + 1] - low) / (high - low) - b) / half; if (Math.abs(v) >= 1) continue; let q = 0; for (const h of hold) q += S.all[i * S.nb + h];
      F[i * 3 + 1] += up * Math.cos(v * Math.PI / 2) ** 2 * sstep(0.2, 0.8, q) * (0.15 + 0.85 * sstep(0.3, 0.75, Math.abs(N[i * 3])));
    }
  }
  return F;
}
