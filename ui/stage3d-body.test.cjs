// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0
// Page test of the body sliders on the dressed 3D figure (ui/stage3d-body*.js, 2026-12-22; the owner: "whatever he put on the guy, it will show in the
// body slider, so they can also adjust their body"). No browser, no live file: a made-up body (tubes on a few bones, as ui/body3d/rig.test.cjs makes
// it) goes through the real rig.js and moves.js; made-up clothes through the real stage3d-body-core.js, and the mesh move through the real
// stage3d-fit.js body(). The real figure's numbers (Lucia and Jason, many outfits, 8 bodies) need WebGL and the live files: they are measured in a
// browser (the report says where).
//   node ui/stage3d-body.test.cjs
const fs = require('fs'), path = require('path'), vm = require('vm'), {pathToFileURL} = require('url'), here = __dirname, read = f => fs.readFileSync(path.join(here, f), 'utf8');
let ok = 0, bad = 0;
const check = (x, what, more) => { if (x) ok++; else { bad++; console.log('  FAIL', what, more === undefined ? '' : JSON.stringify(more)); } };
// a module with the ones it asks for (relative names), as data: URLs
const made = new Map(), url = s => 'data:text/javascript;base64,' + Buffer.from(s).toString('base64');
const link = f => { if (!made.has(f)) made.set(f, url(read(f).replace(/from '\.\/([\w\/-]+\.js)'/g, (_, g) => 'from ' + JSON.stringify(link(path.posix.join(path.posix.dirname(f), g)))))); return made.get(f); };

// ---- the made-up body (metres): rings around a line, each point held by the bones beside it (ui/body3d/rig.test.cjs)
const HALF = [['Butt', 0.08, 0.92, -0.1], ['Pelvis', 0.15, 0.95, 0], ['Breast', 0.07, 1.32, 0.1]].flatMap(([n, x, y, z]) => [['L', 1], ['R', -1]].map(([s, g]) => [`BM_${s}_${n}`, n === 'Breast' ? 'SKEL_Spine4' : 'SKEL_Pelvis', g * x, y, z]));
const LIMB = [['Thigh', 'SKEL_Pelvis', 0.09, 0.9, 0], ['Calf', 'Thigh', 0.09, 0.5, 0], ['Foot', 'Calf', 0.09, 0.08, 0], ['Clavicle', 'SKEL_Spine4', 0.05, 1.42, 0], ['UpperArm', 'Clavicle', 0.17, 1.42, 0], ['Forearm', 'UpperArm', 0.4, 1.3, 0], ['Hand', 'Forearm', 0.6, 1.2, 0]]
  .flatMap(([n, up, x, y, z]) => [['L', 1], ['R', -1]].map(([s, g]) => [`SKEL_${s}_${n}`, up.startsWith('SKEL') ? up : `SKEL_${s}_${up}`, g * x, y, z]));
const CORE = [['SKEL_Pelvis', null, 0, 1, 0], ['SKEL_Spine0', 'SKEL_Pelvis', 0, 1.05, 0], ['SKEL_Spine2', 'SKEL_Spine0', 0, 1.2, 0], ['SKEL_Spine4', 'SKEL_Spine2', 0, 1.35, 0], ['SKEL_Neck0', 'SKEL_Spine4', 0, 1.5, 0], ['SKEL_Head', 'SKEL_Neck0', 0, 1.58, 0]];
const BONES = [...CORE, ['BM_Stomach', 'SKEL_Spine0', 0, 1.1, 0.1], ...HALF, ...LIMB], AT = Object.fromEntries(BONES.map(([n, , ...p]) => [n, p])), NAMES = BONES.map(b => b[0]);
const rigOf = () => new Map(BONES.map(([name, up, ...p]) => [name, {name, up, top: null, t: up ? p.map((v, i) => v - AT[up][i]) : p, r: [0, 0, 0, 1], s: [1, 1, 1]}]));
const restOf = names => names.map(k => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -AT[k][0], -AT[k][1], -AT[k][2], 1]);
const wide = [[0, 0.1], [0.5, 0.1], [0.8, 0.15], [0.95, 0.17], [1.15, 0.125], [1.35, 0.15], [1.46, 0.12], [1.52, 0.06], [1.56, 0.07], [1.65, 0.09], [1.74, 0.05]];
const at = (K, y) => { let i = 0; while (i < K.length - 2 && y > K[i + 1][0]) i++; const [a, b] = [K[i], K[i + 1]], t = Math.min(1, Math.max(0, (y - a[0]) / (b[0] - a[0]))), s = t * t * (3 - 2 * t); return a[1] + (b[1] - a[1]) * s; };
const bump = (d, r) => Math.max(0, 1 - (d / r) ** 2) ** 2;
function tube(y0, y1, {off = 0, kind, seg = 40, mat = 0} = {}) {
  const rows = Math.round((y1 - y0) / 0.025), P = [], N = [], uv = [], bone = [], w = [], tri = [];
  for (let r = 0; r <= rows; r++) for (let s = 0; s <= seg; s++) {                    // (the last point of a ring lies on its first one: a seam)
    const y = y0 + (y1 - y0) * r / rows, a = s / seg * 2 * Math.PI, R = at(wide, y) + off, x = Math.sin(a) * R, z = Math.cos(a) * R * 0.85, l = Math.hypot(Math.sin(a) * 0.85, Math.cos(a)); P.push(x, y, z); N.push(Math.sin(a) * 0.85 / l, 0, Math.cos(a) / l); uv.push(s / seg, y);
    const side = x > 0 ? 'L' : 'R', hold = [], near = (n, r2) => { const [bx, by, bz] = AT[n]; return bump(Math.hypot(x - bx, y - by, z - bz), r2); };
    if (y < 1.2) hold.push([`BM_${side}_Butt`, 0.8 * near(`BM_${side}_Butt`, 0.16)], [`BM_${side}_Pelvis`, 0.7 * near(`BM_${side}_Pelvis`, 0.13)], ['BM_Stomach', 0.8 * near('BM_Stomach', 0.14)]);
    else if (y < 1.45) hold.push([`BM_${side}_Breast`, 0.5 * near(`BM_${side}_Breast`, 0.12)]);
    hold.sort((p, q) => q[1] - p[1]); if (hold.length > 2) hold.length = 2; const rest = 1 - hold.reduce((q, h) => q + h[1], 0), base = y < 0.3 ? `SKEL_${side}_Foot` : y < 0.7 ? `SKEL_${side}_Calf` : y < 0.88 ? `SKEL_${side}_Thigh` : y < 1.03 ? 'SKEL_Pelvis' : y < 1.13 ? 'SKEL_Spine0' : y < 1.28 ? 'SKEL_Spine2' : y < 1.5 ? 'SKEL_Spine4' : y < 1.56 ? 'SKEL_Neck0' : 'SKEL_Head';
    hold.push([base, rest]); while (hold.length < 4) hold.push([base, 0]); for (const [n, v] of hold) { bone.push(NAMES.indexOf(n)); w.push(v); }
  }
  for (let r = 0; r < rows; r++) for (let s = 0; s < seg; s++) { const a = r * (seg + 1) + s, b = a + 1, c = a + seg + 1, d = c + 1; if (s < seg / 2) tri.push(a, b, c, b, d, c); else tri.push(a, b, d, a, d, c); }
  return {name: '', kind, n: P.length / 3, P: Float32Array.from(P), N: Float32Array.from(N), uv: Float32Array.from(uv), bone: Uint16Array.from(bone), w: Float32Array.from(w), joints: NAMES, inv: restOf(NAMES), tri, mat, area: null};
}
function shape(k) {                                                                  // the ready shapes: bones moved out (heavy) or in (thin)
  const rig = rigOf(), out = {}, set = (n, d, s = 1 + 0.12 * k) => { const b = rig.get(n); out[n] = {t: b.t.map((v, i) => v + d[i] * k), r: b.r, s: [s, s, s]}; };
  for (const [s, g] of [['L', 1], ['R', -1]]) { set(`BM_${s}_Butt`, [0.005 * g, 0, -0.045]); set(`BM_${s}_Pelvis`, [0.035 * g, 0, 0]); }
  set('BM_Stomach', [0, 0, 0.04]); return {bones: out};
}
// a garment as the stage has it (decimetres): a tube `off` dm over the skin, from y0 to y1 (dm), in `cut` meshes side by side
function garment(y0, y1, off, seg = 48, cut = 1) {
  const meshes = []; for (let c = 0; c < cut; c++) {
    const rows = Math.round((y1 - y0) / 0.25), P = [], N = [], tri = [], s0 = Math.round(seg * c / cut), s1 = Math.round(seg * (c + 1) / cut), m = s1 - s0 + 1;
    for (let r = 0; r <= rows; r++) for (let s = s0; s <= s1; s++) { const y = y0 + (y1 - y0) * r / rows, a = s / seg * 2 * Math.PI, R = at(wide, y / 10) * 10 + off, l = Math.hypot(Math.sin(a) * 0.85, Math.cos(a)); P.push(Math.sin(a) * R, y, Math.cos(a) * R * 0.85); N.push(Math.sin(a) * 0.85 / l, 0, Math.cos(a) / l); }
    for (let r = 0; r < rows; r++) for (let s = 0; s < m - 1; s++) { const a = r * m + s, b = a + 1, cc = a + m, d = cc + 1; tri.push(a, b, d, a, d, cc); }
    meshes.push({P, N, tri});
  }
  const P = [], N = [], tri = []; for (const x of meshes) { const o = P.length / 3; P.push(...x.P); N.push(...x.N); tri.push(...x.tri.map(i => i + o)); }
  return {P: Float32Array.from(P), N: Float32Array.from(N), tri, kind: 'cloth', parts: meshes.length};
}
// a small ring (a bracelet, a watch): its box keeps its size
function ring(y, r, off) { const P = [], N = [], tri = [], seg = 16; for (let k = 0; k < 2; k++) for (let s = 0; s < seg; s++) { const a = s / seg * 2 * Math.PI; P.push(Math.sin(a) * r + off[0], y + k * 0.1, Math.cos(a) * r + off[2]); N.push(Math.sin(a), 0, Math.cos(a)); } for (let s = 0; s < seg; s++) { const a = s, b = (s + 1) % seg; tri.push(a, b, b + seg, a, b + seg, a + seg); } return {P: Float32Array.from(P), N: Float32Array.from(N), tri}; }

(async () => {
  const [R, M, C] = await Promise.all(['body3d/rig.js', 'body3d/moves.js', 'stage3d-body-core.js'].map(f => import(link(f))));
  // ---- the body: three sliders on a made-up Lucia (as rig.test.cjs), no clothes of its own
  const WANT = {'Weight: butt': 1, 'Weight: hip': 1, 'Weight: belly': 1}, three = M.sides.filter(s => WANT[s.name]);
  const raw = {rig: rigOf(), body: [tube(1.0, 1.5, {kind: 'upper'}), tube(0, 1.0, {kind: 'lower', mat: 1}), tube(1.5, 1.74, {kind: 'head', mat: 2})], wear: [], shapes: {thin: shape(-1), heavy: shape(1)}, sides: three};
  const B = R.bodyOf('lucia', raw), S = C.skinOf(B);
  check(S.n === B.skin && S.P.length === S.n * 3 && Object.keys(S.F).sort().join() === Object.keys(WANT).sort().join(), 'Skin: the body\'s skin points and each slider\'s move on them', {n: S.n, F: Object.keys(S.F)});
  check(Object.values(S.F).every(s => s.every(x => !x || x.i.every(i => i < S.n))), 'Skin: the moves name skin points only');
  check(S.leg.some(v => v === 1) && S.leg.some(v => v === -1) && [...S.leg].every((v, i) => !v || v * S.P[i * 3] > -0.3), 'Skin: each leg knows its own side');
  { const {T, on} = C.total(S, {}); check(on === 0 && T.every(v => v === 0), 'Sum: no slider, no move'); }
  { const {T, on} = C.total(S, {'Weight: belly': 5, 'not a slider': 1, 'Weight: hip': 'x'}), {T: T1} = C.total(S, {'Weight: belly': 1}); check(on === 1 && T.every((v, i) => v === T1[i]), 'Sum: a value goes to -1..1, a name or value the body does not know is left out'); }
  { const one = C.total(S, {'Weight: belly': 1}).T, both = C.total(S, {'Weight: belly': 1, 'Weight: hip': 1, 'Weight: butt': 1}).T, h = C.total(S, {'Weight: hip': 1}).T, b = C.total(S, {'Weight: butt': 1}).T; let over = 0;
    for (let i = 0; i < S.n; i++) { const a = Math.hypot(both[i * 3], both[i * 3 + 1], both[i * 3 + 2]), s = Math.hypot(one[i * 3] + h[i * 3] + b[i * 3], one[i * 3 + 1] + h[i * 3 + 1] + b[i * 3 + 1], one[i * 3 + 2] + h[i * 3 + 2] + b[i * 3 + 2]); over = Math.max(over, a - s); }
    check(over < 1e-6, 'Sum: where many sliders add up, the move bends off softly (never more than the plain sum)', over); }

  // ---- the stage's own skin: it takes the skin's move as it is
  const vals = {'Weight: belly': 1, 'Weight: hip': 1, 'Weight: butt': 1}, thin = {'Weight: belly': -1, 'Weight: hip': -1, 'Weight: butt': -1}, {T} = C.total(S, vals);
  { const own = {P: S.P.slice(), N: S.N.slice(), tri: Array.from(B.tri.filter((_, i) => B.tri[i - i % 3] < S.n && B.tri[i - i % 3 + 1] < S.n && B.tri[i - i % 3 + 2] < S.n)), kind: 'skin'}, t0 = Date.now(), t = C.tie(S, own), ms = Date.now() - t0, {D, most} = C.carryTo(t, T, undefined, 3, S); let off = 0;
    for (let i = 0; i < S.n; i++) off = Math.max(off, Math.hypot(D[i * 3] - T[i * 3], D[i * 3 + 1] - T[i * 3 + 1], D[i * 3 + 2] - T[i * 3 + 2]));
    check(most > 0.1 && off < 0.02, 'Skin on the stage: each point moves as the Body Editor\'s skin moves there (within 2 mm)', {most, off});
    check(ms < 3000, 'Skin on the stage: worked out quickly', ms); }

  // ---- clothes: a tight top and trousers, a loose coat, one cut in three meshes
  const pieces = {tight: garment(10.6, 13.4, 0.01), trousers: garment(5, 10.4, 0.05), loose: garment(9.6, 14.2, 0.5), cut: garment(9.8, 12.8, 0.06, 48, 3)};
  for (const [name, g] of Object.entries(pieces)) {
    const t0 = Date.now(), t = C.tie(S, g), ms = Date.now() - t0;
    for (const [body, v] of [['big', vals], ['thin', thin]]) {
      const {T: Tb} = C.total(S, v), {D, most} = C.carryTo(t, Tb, undefined, 3, S), Q0 = g.P, Q = Q0.map((x, i) => x + D[i]), Pb = S.P.map((x, i) => x + Tb[i]), Nb = R.normalsOf(Pb, B.tri.filter((_, i) => B.tri[i - i % 3] < S.n && B.tri[i - i % 3 + 1] < S.n && B.tri[i - i % 3 + 2] < S.n), B.rep.slice(0, S.n), S.n);
      const u0 = C.under(S.P, S.N, Q0), u1 = C.under(Pb, Nb, Q), {gap, stretch} = C.cracks(t, D);
      check(D.every(Number.isFinite) && most > 0.02, `${name}, ${body}: every point has a move (no NaN), and it moves`, most);
      check(u1 <= u0 + 0.005, `${name}, ${body}: no more of it under the skin than at rest`, {u0, u1});
      check(gap < 1e-6, `${name}, ${body}: points at one place (a seam, two meshes side by side) stay together: no crack`, gap);
      check(stretch < 2.5, `${name}, ${body}: no edge pulled long`, stretch);
    }
    check(ms < 2000, `${name}: worked out quickly`, ms);
    if (name === 'cut') check(t.parts === 1, 'cut: three meshes of one garment are one piece');
  }
  // its inside (a lining) never comes out through its outside
  { const a = garment(10.6, 13, 0.08), b = garment(10.6, 13, 0.04), g = {P: Float32Array.from([...a.P, ...b.P]), N: Float32Array.from([...a.N, ...[...b.N].map(v => -v)]), tri: [...a.tri, ...b.tri.map(i => i + a.P.length / 3).reverse()], kind: 'cloth'};
    const t = C.tie(S, g), {D} = C.carryTo(t, T, undefined, 3, S), m = a.P.length / 3; let cross = 0;
    for (let i = 0; i < m; i++) { const o = i * 3, q = (i + m) * 3, n = [a.N[o], a.N[o + 1], a.N[o + 2]], d0 = (a.P[o] - b.P[o]) * n[0] + (a.P[o + 1] - b.P[o + 1]) * n[1] + (a.P[o + 2] - b.P[o + 2]) * n[2], d1 = (a.P[o] + D[o] - b.P[o] - D[q]) * n[0] + (a.P[o + 1] + D[o + 1] - b.P[o + 1] - D[q + 1]) * n[1] + (a.P[o + 2] + D[o + 2] - b.P[o + 2] - D[q + 2]) * n[2]; if (d0 > 0 && d1 < 0) cross++; }
    check(cross === 0, 'Lining: the inside of a garment stays inside its outside', cross); }
  // hard parts: a ring at the belly and a bracelet (kind rigid) keep their size, and go along
  { const r = ring(11, 0.15, [0, 0, 1.4]), t = C.tie(S, {...r, kind: 'cloth'}), {D} = C.carryTo(t, T, undefined, 3, S), Q = r.P.map((x, i) => x + D[i]), size = P => { let a = 0; for (let i = 0; i < P.length / 3; i++) for (let j = 0; j < P.length / 3; j++) a = Math.max(a, Math.hypot(P[i * 3] - P[j * 3], P[i * 3 + 1] - P[j * 3 + 1], P[i * 3 + 2] - P[j * 3 + 2])); return a; };
    check(t.hard[0] === 1 && Math.abs(size(Q) - size(r.P)) < 1e-5 && Math.hypot(D[0], D[1], D[2]) > 0.05, 'Hard part: a buckle on the belly moves as a whole, as far as the belly, and keeps its size', {moved: Math.hypot(D[0], D[1], D[2])});
    const b = ring(9.5, 1.6, [0, 0, 0]), tb = C.tie(S, {...b, kind: 'rigid'}), Db = C.carryTo(tb, T, undefined, 3, S).D, Qb = b.P.map((x, i) => x + Db[i]);
    const k = size(Qb) / size(b.P), d = (i, j, P) => Math.hypot(P[i * 3] - P[j * 3], P[i * 3 + 1] - P[j * 3 + 1], P[i * 3 + 2] - P[j * 3 + 2]); let same = 0; for (let i = 1; i < b.P.length / 3; i++) same = Math.max(same, Math.abs(d(0, i, Qb) - k * d(0, i, b.P)));
    const thin = C.carryTo(tb, C.total(S, {'Weight: belly': -1, 'Weight: hip': -1, 'Weight: butt': -1}).T, undefined, 3, S).D, Qt = b.P.map((x, i) => x + thin[i]);
    check(tb.hard.every(Boolean) && k >= 1 && k <= 1.5 && same < 1e-4 && Math.abs(size(Qt) - size(b.P)) < 1e-5, 'Hard part: a watch or a bracelet (kind rigid) keeps its shape; round a growing body it grows with it, never smaller', {k, same}); }
  // normals: no move, the file's own; a move, still unit length and turned with the surface
  { const g = pieces.tight, t = C.tie(S, g), z = new Float32Array(g.P.length), N0 = C.normalsTo(t, z, g.N), {D} = C.carryTo(t, T, undefined, 3, S), N1 = C.normalsTo(t, D, g.N); let same = 0, unit = 0;
    for (let i = 0; i < g.N.length; i++) same = Math.max(same, Math.abs(N0[i] - g.N[i])); for (let i = 0; i < N1.length / 3; i++) unit = Math.max(unit, Math.abs(Math.hypot(N1[i * 3], N1[i * 3 + 1], N1[i * 3 + 2]) - 1));
    check(same < 1e-5 && unit < 0.05 && N1.every(Number.isFinite), 'Normals: the file\'s own without a move; turned and still unit length with one', {same, unit}); }

  // ---- the mesh itself (stage3d-fit.js body): the file's own positions are kept, the move goes on them, a tuck on top, and back
  const THREE = await import(pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
  const box = {console, Math, Map, Set, Float32Array, Float64Array, Int32Array, Uint8Array, Uint16Array, Uint32Array, Infinity}; box.window = box; vm.createContext(box);
  new vm.Script(read('stage3d-fit.js'), {filename: 'stage3d-fit.js'}).runInContext(box);
  const F = box.Stage3DFit;
  // 2026-12-23 Match body to face (stage3d-fit.js skin): the body's skin in the colour the page names, upper and lower apart; the face, the clothes and
  // the never-bare cover stay as they are; null: every part as it was
  { const mesh = (layer, name, hex, data = {}) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setIndex([0, 1, 2]);
      const m = new THREE.MeshStandardMaterial({color: hex}); m.name = name; const o = new THREE.SkinnedMesh(g, m); Object.assign(o.userData, {sgLayer: layer}, data); return o; };
    const root = new THREE.Group(), up = mesh('b4d9d470', 'skin/210fbc6a', '#ffffff'), low = mesh('e0622b84', 'skin/210fbc6a', '#ccbbaa'), face = mesh('c31870ed', 'skin/379efcef', '#ffffff'), top = mesh('b4d9d470', 'cloth/11111111', '#335577'), cover = mesh('b4d9d470', 'skin/210fbc6a', '#222222', {s3dStandIn: true});
    root.add(up, low, face, top, cover); const v = {base: {root}, slots: new Map()}, hex = o => '#' + o.material.color.getHexString(), all = () => [up, low, face, top, cover].map(hex).join(' '), was = all();
    const one = F.skin(THREE, v, '#5f4238'), a1 = all(), two = F.skin(THREE, v, {upper: '#ad826e', lower: '#9b7361'}), a2 = all(), none = F.skin(THREE, v, null), a3 = all();
    check(one === 2 && a1 === '#5f4238 #5f4238 #ffffff #335577 #222222', 'Match body to face: arms, body and legs in the face\'s colour, nothing else', {one, a1});
    check(two === 2 && a2 === '#ad826e #9b7361 #ffffff #335577 #222222', '... upper and lower body each in their own colour (the character\'s own skin)', {two, a2});
    check(none === 0 && a3 === was && F.skin(THREE, null, '#5f4238') === 0 && F.skin(THREE, v, {upper: 'red'}) === 0 && all() === was, '... and back as it was with null, no body or a colour that is none', {none, a3, was}); }
  { const g = new THREE.BufferGeometry(), P0 = Float32Array.from([0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0]); g.setAttribute('position', new THREE.BufferAttribute(P0.slice(), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]), 3));
    const pos = g.getAttribute('position'), nor = g.getAttribute('normal'), B1 = Float32Array.from([0.1, 0, 0, 0.1, 0, 0, 0, 0.2, 0, 0, 0, 0]), N1 = Float32Array.from([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]);
    F.body(pos, B1, nor, N1);
    check(pos.array.every((v, i) => Math.abs(v - (P0[i] + B1[i])) < 1e-7) && F.home(pos).array.every((v, i) => v === P0[i]) && nor.getY(2) === 1 && F.home(nor).getZ(0) === 1, 'Mesh: moved by the body, its own positions and normals kept (home)');
    F.tuckOn(g, {at: Uint32Array.from([3]), by: Float32Array.from([0, 0, -0.5])});
    check(Math.abs(pos.getZ(3) + 0.5) < 1e-7 && Math.abs(pos.getX(0) - 0.1) < 1e-7, 'Mesh: a tuck goes on top of the body\'s move');
    F.tuckOn(g, null);
    check(Math.abs(pos.getZ(3)) < 1e-7 && Math.abs(pos.getX(1) - 1.1) < 1e-7, 'Mesh: the tuck goes, the body\'s move stays');
    F.tuckOn(g, {at: Uint32Array.from([1]), by: Float32Array.from([0, 0, -0.5])}); F.body(pos, B1.map(v => v * 2), nor, N1);
    check(Math.abs(pos.getX(1) - 1.2) < 1e-7 && Math.abs(pos.getZ(1) + 0.5) < 1e-7, 'Mesh: a new move keeps the tuck that is on');
    F.tuckOn(g, null); F.body(pos, null, nor, null);
    check(pos.array.every((v, i) => v === P0[i]) && nor.getZ(1) === 1, 'Mesh: back to the game\'s own body: the file\'s own positions and normals again'); }

  // ---- 2026-12-25 the grey stand-in on the skin that is drawn (stage3d-fit.js standIn): each skin mesh its own suit from its own points; a
  // torso of another body (a skin slot) gets its own and the hidden own body none; the skin under a suit shown is cut away (skinCut)
  { const bone = (name, x, y, z, parent) => { const b = new THREE.Bone(); b.name = name; b.position.set(x, y, z); if (parent) parent.add(b); return b; };
    const rig = () => { const pelvis = bone('SKEL_Pelvis', 0, 1, 0), spine = bone('SKEL_Spine3', 0, 0.3, 0, pelvis), arm = bone('SKEL_L_UpperArm', 0.2, 0.15, 0, spine); return [pelvis, spine, arm]; };
    const trunk = (r, layer) => { const P = [], N = [], I = [], W = [], T = [], R = 24, H = 20;
      for (let j = 0; j <= H; j++) for (let k = 0; k < R; k++) { const a = k / R * Math.PI * 2; P.push(Math.sin(a) * r, 0.7 + 0.8 * j / H, Math.cos(a) * r); N.push(Math.sin(a), 0, Math.cos(a)); I.push(1, 0, 0, 0); W.push(1, 0, 0, 0); }
      for (let j = 0; j < H; j++) for (let k = 0; k < R; k++) { const a = j * R + k, b = j * R + (k + 1) % R; T.push(a, b, a + R, b, b + R, a + R); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(N), 3));
      g.setAttribute('skinIndex', new THREE.BufferAttribute(Uint16Array.from(I), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(Float32Array.from(W), 4)); g.setIndex(T);
      const o = new THREE.SkinnedMesh(g, new THREE.MeshStandardMaterial()); if (layer) o.userData.sgLayer = layer; return o; };
    const root = new THREE.Group(), bones = rig(), own = trunk(0.15, 'b4d9d470'); root.add(bones[0], own); root.updateMatrixWorld(true); own.bind(new THREE.Skeleton(bones));
    const slot = new THREE.Group(), other = trunk(0.19, ''); slot.add(other); root.add(slot); root.updateMatrixWorld(true); other.bind(new THREE.Skeleton(bones));   // (a bigger torso of another body, on the same bones)
    const v = {base: {root, bones: new Map(bones.map(b => [b.name, b])), rest: new Map(bones.map(b => [b.name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]]))}, slots: new Map([['x', {root: slot, kind: 'body upper', hidden: false}]]), s3dWho: 'lucia'};
    const suits = m => { const out = []; m.parent.traverse(o => { if (o.userData.s3dStandIn && o.isMesh && o.geometry.getAttribute('skinIndex') === m.geometry.getAttribute('skinIndex')) out.push(o); }); return out; };
    const on = F.standIn(THREE, v, {chest: true, hips: true}), mine = suits(own), theirs = suits(other);
    check(on && mine.length === 2 && theirs.length === 2 && theirs.every(m => m.visible && m.geometry.getAttribute('position') === other.geometry.getAttribute('position')), 'Stand-in: each skin drawn has its own top and shorts, made of its own points (a torso of another body too)', {mine: mine.length, theirs: theirs.length});
    own.userData.sgHidden = true; F.standIn(THREE, v, {chest: true, hips: true});
    check(mine.every(m => !m.visible) && theirs.every(m => m.visible), 'Stand-in: the own body hidden under another torso: its suit goes too, the other torso keeps its own (the torn grey suit)');
    const pos = other.geometry.getAttribute('position'), B = new Float32Array(pos.count * 3).fill(0.01); F.body(pos, B, null, null);
    check(theirs.every(m => m.geometry.getAttribute('position') === pos) && Math.abs(pos.getX(0) - F.home(pos).getX(0) - 0.01) < 1e-6, 'Stand-in: a body shape on that skin moves its suit with it (the same points)');
    const sh = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}}; other.material.onBeforeCompile(sh);
    check(/\|s3d-skincut/.test(other.material.customProgramCacheKey()) && /attribute float s3dKeep/.test(sh.vertexShader) && /s3dCutIn\(s3dCutA, vS3dCutAt\) > 0\.0015/.test(sh.fragmentShader) && sh.uniforms.s3dCutOn.value.x === 1 && sh.uniforms.s3dCutOn.value.y === 1 && other.geometry.getAttribute('s3dAt') && other.geometry.getAttribute('s3dKeep'),
      'Stand-in: the skin under a suit shown is not drawn (the skin\'s own shader cuts it, 1.5 mm inside the suit\'s cut)');
    F.standIn(THREE, v, {chest: false, hips: false}); const cs = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}}; other.material.onBeforeCompile(cs);
    check(theirs.every(m => !m.visible) && cs.uniforms.s3dCutOn.value.x === 0 && cs.uniforms.s3dCutOn.value.y === 0, 'Stand-in: covered again: no suit and the whole skin drawn');
    const s2 = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}}; mine[0].material.onBeforeCompile(s2);
    check(/float s3dCutIn\(vec4 s3dBand, vec2 s3dP\)/.test(s2.fragmentShader) && /if \(s3dIn < 0\.0\) discard;/.test(s2.fragmentShader), 'Stand-in: the suit and the skin under it share one cut'); }

  // ---- 2026-12-25 tights and socks on the foot as it stands in a shoe with a heel (stage3d-fit.js feet): their foot hangs on the bones of the skin under
  // it, lies 0.6 mm over it, takes its region numbers; the foot turned, it goes with it
  { const bone = (name, x, y, z, parent) => { const b = new THREE.Bone(); b.name = name; b.position.set(x, y, z); if (parent) parent.add(b); return b; };
    const calf = bone('SKEL_L_Calf', 0.1, 0.5, 0), foot = bone('BM_L_Foot', 0, -0.42, 0, calf), bones = [calf, foot];
    const pts = (dy, w) => { const P = [], N = [], I = [], W = [], C = [], T = []; for (let j = 0; j < 6; j++) for (let k = 0; k < 6; k++) { P.push(0.07 + k * 0.01, 0.08, -0.02 + j * 0.03 + dy * 0); N.push(0, 1, 0); I.push(w, 0, 0, 0); W.push(1, 0, 0, 0); C.push(37 / 255, 0, 0, 0); }
      for (let j = 0; j < 5; j++) for (let k = 0; k < 5; k++) { const a = j * 6 + k; T.push(a, a + 6, a + 1, a + 1, a + 6, a + 7); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P.map((x, i) => i % 3 === 1 ? x + dy : x)), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(N), 3));
      g.setAttribute('skinIndex', new THREE.BufferAttribute(Uint16Array.from(I), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(Float32Array.from(W), 4)); g.setAttribute('color_1', new THREE.BufferAttribute(Float32Array.from(C), 4)); g.setIndex(T); return g; };
    const root = new THREE.Group(); root.add(calf);
    const skin = new THREE.SkinnedMesh(pts(0, 1), new THREE.MeshStandardMaterial()); skin.userData.sgLayer = 'e0622b84'; root.add(skin);
    const tg = pts(0.005, 0); tg.deleteAttribute('color_1'); const tights = new THREE.SkinnedMesh(tg, new THREE.MeshStandardMaterial()), slot = new THREE.Group(); slot.add(tights); root.add(slot);
    root.updateMatrixWorld(true); skin.bind(new THREE.Skeleton(bones)); tights.bind(new THREE.Skeleton([calf]));   // (the tights' foot on the leg's bone: it stood flat in a raised shoe)
    const v = {base: {root, bones: new Map(bones.map(b => [b.name, b])), rest: new Map(bones.map(b => [b.name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]]))}, slots: new Map([['t', {root: slot, layer: '9583343f', hidden: false}]])};
    const kept = tg, n = F.feet(THREE, v), g2 = tights.geometry;
    check(n === 36 && tights.skeleton.bones.includes(foot) && g2 !== kept && kept.getAttribute('skinIndex').getX(0) === 0 && Math.abs(g2.getAttribute('position').getY(0) - 0.0806) < 1e-5 && Math.round(g2.getAttribute('color_1').getX(0) * 255) === 37,
      'Tights\' foot: on the foot\'s own bone, 0.6 mm over the skin, the skin\'s region numbers; the file\'s geometry as it was', {n, y: g2.getAttribute('position').getY(0)});
    check(F.feet(THREE, v) === 0, 'Tights\' foot: once per mesh and body');
    foot.rotation.x = 0.7; root.updateMatrixWorld(true); const a = new THREE.Vector3(), b = new THREE.Vector3(); let most = 0;
    for (let i = 0; i < 36; i++) { skin.getVertexPosition(i, a); tights.getVertexPosition(i, b); most = Math.max(most, a.distanceTo(b)); }
    check(most < 0.001, 'Tights\' foot: the foot turned down (a heel), the tights go with it and stay on it', {most}); }

  // ---- 2026-12-25 the foot is drawn only as deep as in a shoe alone (stage3d-fit.js footDepth): under leggings, tights and a shoe the sole of an open shoe
  // stood before the toes. A sock keeps its own thickness on the foot, tights come close to the skin
  { const bone = (name, y, parent) => { const b = new THREE.Bone(); b.name = name; b.position.set(0, y, 0); if (parent) parent.add(b); return b; }, calf = bone('SKEL_L_Calf', 0.5), foot = bone('BM_L_Foot', -0.42, calf);
    const quad = (y, w) => { const g = new THREE.BufferGeometry(), P = [], I = [], W = [], N = []; for (let k = 0; k < 4; k++) { P.push(k % 2 * 0.02, y, (k >> 1) * 0.02); N.push(0, 1, 0); I.push(0, 1, 0, 0); W.push(1 - w, w, 0, 0); }
      g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(N), 3)); g.setAttribute('skinIndex', new THREE.BufferAttribute(Uint16Array.from(I), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(Float32Array.from(W), 4)); g.setIndex([0, 2, 1, 1, 2, 3]); return g; };
    const root = new THREE.Group(); root.add(calf); const skin = new THREE.SkinnedMesh(quad(0.08, 0.75), new THREE.MeshStandardMaterial()), leg = new THREE.SkinnedMesh(quad(0.3, 0), new THREE.MeshStandardMaterial()); skin.userData.sgLayer = leg.userData.sgLayer = 'e0622b84'; root.add(skin, leg);
    const worn = (layer, y) => { const s = new THREE.Group(), o = new THREE.SkinnedMesh(quad(y, 0.75), new THREE.MeshStandardMaterial()); s.add(o); root.add(s); return {o, s: {root: s, layer, hidden: false}}; }, sock = worn('fe838e0e', 0.083), net = worn('9583343f', 0.084);
    root.updateMatrixWorld(true); for (const o of [skin, leg, sock.o, net.o]) o.bind(new THREE.Skeleton([calf, foot]));
    const v = {base: {root, bones: new Map([[calf.name, calf], [foot.name, foot]]), rest: new Map([calf, foot].map(b => [b.name, [b.position.clone(), b.quaternion.clone(), b.scale.clone()]]))}, slots: new Map([['s', sock.s], ['n', net.s]])};
    F.feet(THREE, v); const y = o => o.geometry.getAttribute('position').getY(0);
    check(Math.abs(y(sock.o) - 0.083) < 1e-6 && Math.abs(y(net.o) - 0.0806) < 1e-5, 'Foot: a sock keeps its own thickness (its rim frayed), tights lie close to the skin', {sock: y(sock.o), net: y(net.o)});
    const n = F.footDepth(THREE, v, {skin: 0.02, over: 0.017}), sh = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}}; skin.material.onBeforeCompile(sh);
    check(n === 3 && skin.geometry.getAttribute('s3dFoot').getX(0) === 0.75 && !F.footUp(leg.material) && F.footUp(skin.material).most === 0.02 && F.footUp(sock.o.material).most === 0.017 && F.footUp(net.o.material).most === 0.017, 'Foot: the skin of the foot, socks and tights are marked by the foot bones\' share, the leg is not', {n});
    check(/gl_Position\.z -= s3dFoot \* s3dFootUp \* gl_Position\.w;/.test(sh.vertexShader) && sh.uniforms.s3dFootUp === F.footUp(skin.material).u && /\|s3d-foot$/.test(skin.material.customProgramCacheKey()), 'Foot: its own shader program, the stage sets how much'); }

  // ---- 2026-12-25 long trousers and shoes (stage3d-fit.js layers): under a top the trousers are drawn deeper, and a shoe of which neither names the other goes with them, or
  // the sock it brings along comes out through slim jeans; a boot of 20 cm and more lies over them; where the game's masks name one, they decide; a short skirt stays apart
  { const TOP = '15793985', SLIM = 'a9e764eb', SHOE = '6593dc29', BOOT = 'bf1f8f5f', full = 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff', D = {inset: 0.02, most: 0.06};
    const piece = (kind, layer, lo, hi, names = [], rank = 0) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from([0, lo, 0, 0, hi, 0, 0.1, lo, 0]), 3)); const m = new THREE.MeshStandardMaterial(), root = new THREE.Group(); root.add(new THREE.Mesh(g, m)); return {m, s: {root, layer, kind, rank, hidden: false, hides: names.map(x => [x, full])}}; };
    const deep = (...ps) => { const v = {base: null, slots: new Map(ps.map((p, i) => ['p' + i, p.s]))}, L = F.layers(v, D); return ps.map(p => Math.round((L.get(p.m) || 0) * 100)).join(); };
    const top = () => piece('top', TOP, -0.1, 0.5, [SLIM], 2), slim = (names = []) => piece('bottom', SLIM, -0.913, 0.07, names, 1), shoe = () => piece('feet', SHOE, -1.019, -0.782), high = (names = []) => piece('feet', BOOT, -1.02, -0.598, names);
    const got = {shoe: deep(top(), slim(), shoe()), alone: deep(slim(), shoe()), named: deep(top(), slim([SHOE]), shoe()), boot: deep(top(), slim(), high()), bootAlone: deep(slim(), high()), bootNames: deep(slim(), high([SLIM])), skirt: deep(top(), piece('bottom', SLIM, -0.4, 0.07, [], 1), shoe())};
    check(got.shoe === '0,2,4' && got.alone === '0,2' && got.named === '0,2,4' && got.boot === '0,2,0' && got.bootAlone === '2,0' && got.bootNames === '2,0' && got.skirt === '0,2,0', 'Layers: a shoe goes under long trousers, a high boot over slim ones, by the shapes where the masks say nothing', got); }

  // ---- 2026-12-25 the foot is always the same step under the shoe worn (stage3d.js fitNow): asked for after layers(), with the depth of the shoe (4 cm under trousers under a
  // top: a foot 2 cm deep came through closed shoes)
  { const src = fs.readFileSync(path.join(__dirname, 'stage3d.js'), 'utf8'), a = src.indexOf('this.layerDepth = F.layers('), b = src.indexOf('F.footDepth(THREE, v, {skin: shoe + DEPTH.inset, over: shoe + DEPTH.inset - 0.003})'), c = src.indexOf('this.depthAgain();', a);
    check(a > 0 && b > a && c > b && src.split('F.footDepth(').length === 2, 'Foot: its depth comes from the shoe worn, after the layers and before the materials', [a, b, c]); }

  // ---- 2026-12-25 the cut (stage3d-fit.js cull) when the drawn list is the whole list itself (a damage piece taken off, viewer3d's own cull): a cover
  // cuts the drawn list only; the cover gone, every triangle is back
  { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12 * 3), 3)); g.setIndex(Array.from({length: 12}, (_, i) => i));
    const o = new THREE.Mesh(g, new THREE.MeshStandardMaterial()), root = new THREE.Group(); root.add(o); const v = {base: {root}, slots: new Map()}, whole = [...g.index.array].join();
    o.userData.sgLayer = 'b4d9d470'; o.userData.sgIndex = g.index.array; o.userData.s3dCover = Uint8Array.from({length: 12}, (_, i) => (i < 6 ? 1 : 0));
    F.cull(THREE, v); check([...o.userData.sgIndex].join() === whole && g.drawRange.count === 6, 'Cut: the whole list stays whole while a cover is on, half of it is drawn', {n: g.drawRange.count});
    o.userData.s3dCover = null; F.cull(THREE, v);
    check([...g.index.array].join() === whole && g.drawRange.count === Infinity, 'Cut: the cover gone, every triangle is drawn again (the torn grey suit)'); }

  // ---- the page's rules for these files
  const bare = s => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '').replace(/\s\/\/ .*$/gm, '');
  const st = read('stage3d.js');
  check((st.match(/fetch\(/g) || []).length === 1 && (st.match(/import\(/g) || []).length === 2, 'stage3d.js: still one fetch( and two import(');
  check(/setBody\(who, values\)/.test(st) && /Stage3DBody\.again\(this\)/.test(st) && /Stage3DBody\?\.drop\(this\)/.test(st) && /'ink', 'body'\]/.test(st), 'stage3d.js: setBody on the stage and on create(), the new meshes of every look, the figure let go, the event');
  for (const f of ['stage3d-body.js', 'stage3d-body-core.js', 'stage3d-body-worker.js']) {
    const s = bare(read(f));
    check(!/\bfetch\(|XMLHttpRequest|https?:\/\/|localStorage|innerHTML|<img/.test(s), `${f}: asks no address, keeps nothing, writes no page markup`);
    check(/Astra XO by JazzBuzz[^\n]*discord\.gg\/vmpcVMerAN\r?\n[^\n]*GPL-3\.0/.test(read(f).split('\n').slice(0, 4).join('\n')), `${f}: our name and licence at its top`);   // (2.2.0: the two lines of tools/our_name.py)
  }
  check(!/document|window|THREE/.test(bare(read('stage3d-body-core.js'))), 'stage3d-body-core.js: no page and no drawing in it (a worker and node run it)');
  const html = read('index.html');
  check(html.indexOf('stage3d-body.js') > html.indexOf('stage3d-fit.js') && html.indexOf('stage3d-fit.js') > 0, 'index.html: stage3d-body.js after stage3d-fit.js');

  console.log(`${ok} of ${ok + bad} passed`);
  process.exitCode = bad ? 1 : 0;
})().catch(e => { console.log('  FAIL', e && e.stack || e); process.exitCode = 1; });
