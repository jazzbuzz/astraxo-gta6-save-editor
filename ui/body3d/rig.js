// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor (Trial, issue 32): the real Lucia and Jason, turned into the page's own kind of body.
// Their models come live through this editor's /api/stage3d/, the same files the Look builder shows (where they come from: NOTICE.md). Nothing
// is saved: this file only works on what is in memory. Out comes the data core.js and stage.js know (points, bones, one shape for
// each slider, marks), so the free view, the dots, the tape, before/after and the movement work on this figure as they are.
// No drawing and no three.js in here: a test can run it on a small made-up body, and live.js runs it as a worker, so the page never waits.
// What each slider does to which bones and to the skin is in moves.js.
//
// Units: the models are in metres, the page's figure in decimetres (y up, z to the front, x to the figure's left).
import {field, own, places, sides} from './moves.js';
export const DM = 10;
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------------------------------------ 4x4 matrices (column major, as glTF has them)
export function compose(t, r, s) {
  const [x, y, z, w] = r, x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2;
  return [(1 - yy - zz) * s[0], (xy + wz) * s[0], (xz - wy) * s[0], 0, (xy - wz) * s[1], (1 - xx - zz) * s[1], (yz + wx) * s[1], 0, (xz + wy) * s[2], (yz - wx) * s[2], (1 - xx - yy) * s[2], 0, t[0], t[1], t[2], 1];
}
export function mul(a, b) {
  const o = new Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  return o;
}
function qslerp(a, b, t) {
  let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], g = 1; if (d < 0) { d = -d; g = -1; }
  let p = 1 - t, q = t * g; if (d < 0.9995) { const th = Math.acos(d), s = Math.sin(th); p = Math.sin((1 - t) * th) / s; q = Math.sin(t * th) / s * g; }
  const o = [0, 1, 2, 3].map(i => a[i] * p + b[i] * q), l = Math.hypot(...o) || 1; return o.map(v => v / l);
}
// the inverse transpose of a matrix' 3x3 part (for normals), up to a factor
const normalPart = m => [m[5] * m[10] - m[6] * m[9], m[6] * m[8] - m[4] * m[10], m[4] * m[9] - m[5] * m[8], m[2] * m[9] - m[1] * m[10], m[0] * m[10] - m[2] * m[8], m[1] * m[8] - m[0] * m[9], m[1] * m[6] - m[2] * m[5], m[2] * m[4] - m[0] * m[6], m[0] * m[5] - m[1] * m[4]];

// ------------------------------------------------------------------------------------------------ the rig
// A rig: Map name -> {name, up (its parent's name or null), t, r, s} at rest. world(rig, over): each bone's matrix, with some bones set anew
// (hand: a matrix that moves the bone, and what hangs on it, about in the room)
export function world(rig, over = null) {
  const out = new Map(), get = n => {
    let m = out.get(n); if (m) return m;
    const b = rig.get(n), o = over?.get(n), l = compose(o?.t || b.t, o?.r || b.r, o?.s || b.s);
    m = b.up && rig.has(b.up) ? mul(get(b.up), l) : b.top ? mul(b.top, l) : l; if (o?.hand) m = mul(o.hand, m);
    out.set(n, m); return m;
  };
  for (const n of rig.keys()) get(n);
  return out;
}
// a garment's rig on the body's: a bone of the same name and the same rest is the body's own; another rest is kept, under the body's parent
export function onto(rig, body) {
  const out = new Map(body), same = (a, b) => Math.hypot(a.t[0] - b.t[0], a.t[1] - b.t[1], a.t[2] - b.t[2]) < 1e-3 && Math.hypot(a.s[0] - b.s[0], a.s[1] - b.s[1], a.s[2] - b.s[2]) < 1e-3
    && Math.abs(a.r[0] * b.r[0] + a.r[1] * b.r[1] + a.r[2] * b.r[2] + a.r[3] * b.r[3]) > 0.99999, to = new Map();
  const pick = n => {
    if (to.has(n)) return to.get(n);
    const b = rig.get(n), have = body.get(n);
    if (n === 'SKEL_ROOT' && have) { to.set(n, n); return n; }
    const up = b.up && rig.has(b.up) ? pick(b.up) : null;
    if (have && (!up || (same(have, b) && have.up === up))) { to.set(n, n); return n; }
    const own = n + '#'; out.set(own, {...b, name: own, up}); to.set(n, own); return own;   // (a garment's own bones with no parent, a strap's, stay where they are)
  };
  for (const n of rig.keys()) pick(n);
  return {rig: out, to};
}
// the points (and normals) of a mesh as its bones hold them: mesh = {n, P, N, bone (4 a point), w (4), joints: names, inv: matrices}
export function skinned(mesh, W, to = null, scale = DM) {
  const {n, P, N, bone, w, joints, inv} = mesh, M = joints.map((j, k) => mul(W.get(to ? to.get(j) : j), inv[k])), K = N ? M.map(normalPart) : null;
  const p = new Float32Array(n * 3), q = N ? new Float32Array(n * 3) : null;
  for (let i = 0; i < n; i++) {
    const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; let a = 0, b = 0, c = 0, d = 0, e = 0, f = 0;
    for (let k = 0; k < 4; k++) {
      const v = w[i * 4 + k]; if (!v) continue; const m = M[bone[i * 4 + k]];
      a += v * (m[0] * x + m[4] * y + m[8] * z + m[12]); b += v * (m[1] * x + m[5] * y + m[9] * z + m[13]); c += v * (m[2] * x + m[6] * y + m[10] * z + m[14]);
      if (K) { const g = K[bone[i * 4 + k]], s = v / (Math.hypot(g[0], g[1], g[2]) || 1), X = N[i * 3], Y = N[i * 3 + 1], Z = N[i * 3 + 2]; d += s * (g[0] * X + g[3] * Y + g[6] * Z); e += s * (g[1] * X + g[4] * Y + g[7] * Z); f += s * (g[2] * X + g[5] * Y + g[8] * Z); }
    }
    p[i * 3] = a * scale; p[i * 3 + 1] = b * scale; p[i * 3 + 2] = c * scale;
    if (q) { const l = 1 / (Math.hypot(d, e, f) || 1); q[i * 3] = d * l; q[i * 3 + 1] = e * l; q[i * 3 + 2] = f * l; }
  }
  return {p, n: q};
}
// some bones on their way (k: 0..1) from the figure's own shape to another one: {name: {t, r, s}}
export function towards(rig, shape, test, k = 1) {
  const over = new Map(), mix = (a, b) => a.map((v, i) => v + (b[i] - v) * k);
  for (const [n, x] of Object.entries(shape)) {
    const b = rig.get(n); if (!b || !test(n)) continue;
    over.set(n, {t: x.t ? mix(b.t, x.t) : b.t, r: x.r ? qslerp(b.r, x.r, k) : b.r, s: x.s ? b.s.map((v, i) => v * Math.pow(Math.max(1e-3, x.s[i] / v), k)) : b.s});
  }
  return over;
}

// a bone moved on by what lies between two shapes (k: how much of it): what "regular" to "muscle" adds, put on the character's own body
const qmul = (a, b) => [a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export function onward(own, from, to, k = 1) {
  const f = {t: from?.t || own.t, r: from?.r || own.r, s: from?.s || own.s}, g = {t: to?.t || own.t, r: to?.r || own.r, s: to?.s || own.s};
  return {t: own.t.map((v, i) => v + (g.t[i] - f.t[i]) * k), r: qslerp(own.r, qmul(own.r, qmul([-f.r[0], -f.r[1], -f.r[2], f.r[3]], g.r)), k), s: own.s.map((v, i) => v * Math.pow(Math.max(1e-3, g.s[i] / f.s[i]), k))};
}

// the bones as one side of a slider (moves.js) wants them: on their way to a ready shape, and moved by hand
export function posed(rig, side, shapes, W0, who) {
  const get = n => shapes[n]?.bones || shapes[n] || {}, amount = own(side.k, who) ?? 1, over = side.to ? side.from ? new Map() : towards(rig, get(side.to), n => side.bones.test(n), amount) : new Map();
  if (side.from) for (const [n, x] of Object.entries(get(side.to))) if (rig.has(n) && side.bones.test(n)) over.set(n, onward(rig.get(n), get(side.from)[n], x, amount));
  for (const [test, {move = [0, 0, 0], tip = 0, apart = 0, size = 1}] of side.pose || []) for (const n of rig.keys()) {
    if (!test.test(n)) continue; const W = W0.get(n), g = W[12] < 0 ? -1 : 1, a = -tip * Math.PI / 180, b = apart * g * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
    const R = [cb, 0, -sb, 0, sb * sa, ca, cb * sa, 0, sb * ca, -sa, cb * ca, 0, 0, 0, 0, 1].map((v, i) => i < 12 ? v * size : v), p = [W[12], W[13], W[14]];   // first tipped up, then turned to the side
    for (let c = 0; c < 3; c++) R[12 + c] = p[c] + move[c] * (c ? 1 : g) / DM - (R[c] * p[0] + R[4 + c] * p[1] + R[8 + c] * p[2]); over.set(n, {...over.get(n), hand: R});
  }
  return over;
}

// ------------------------------------------------------------------------------------------------ a mesh's own neighbourhood
// points at the same place (a seam of the pictures, or the edge between two body parts) count as one: the number of the first of them
export function weld(P, n, eps = 0.004) {
  const rep = new Int32Array(n), cell = new Map(), s = 1 / (eps * 2), key = (x, y, z) => (x + 4096) * 67108864 + (y + 4096) * 8192 + (z + 4096), e2 = eps * eps;
  for (let i = 0; i < n; i++) {
    const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], a = Math.floor(x * s), b = Math.floor(y * s), c = Math.floor(z * s); let r = -1;
    for (let u = -1; u < 2 && r < 0; u++) for (let v = -1; v < 2 && r < 0; v++) for (let w = -1; w < 2 && r < 0; w++) {
      const l = cell.get(key(a + u, b + v, c + w)); if (l) for (const j of l) if ((P[j * 3] - x) ** 2 + (P[j * 3 + 1] - y) ** 2 + (P[j * 3 + 2] - z) ** 2 < e2) { r = j; break; }
    }
    if (r < 0) { r = i; const k = key(a, b, c), l = cell.get(k); if (l) l.push(i); else cell.set(k, [i]); }
    rep[i] = r;
  }
  return rep;
}
// which points are joined by an edge (over welded points): at[i]..at[i + 1] in nb. With P also how much each counts (w): a near one more than a far one, so
// smoothing does not lean to the side where the mesh is finer
export function neighbours(tri, rep, n, P = null) {
  const cnt = new Uint32Array(n + 1), each = f => { for (let t = 0; t < tri.length; t += 3) { const a = rep[tri[t]], b = rep[tri[t + 1]], c = rep[tri[t + 2]]; if (a !== b) f(a, b); if (b !== c) f(b, c); if (c !== a) f(c, a); } };
  each((a, b) => { cnt[a + 1]++; cnt[b + 1]++; }); for (let i = 0; i < n; i++) cnt[i + 1] += cnt[i];
  const nb = new Uint32Array(cnt[n]), at = cnt.slice(); each((a, b) => { nb[at[a]++] = b; nb[at[b]++] = a; });
  if (!P) return {at: cnt, nb, w: null}; const w = new Float32Array(nb.length);
  for (let i = 0; i < n; i++) { let s = 0; for (let k = cnt[i]; k < cnt[i + 1]; k++) s += w[k] = 1 / Math.max(0.004, Math.hypot(P[i * 3] - P[nb[k] * 3], P[i * 3 + 1] - P[nb[k] * 3 + 1], P[i * 3 + 2] - P[nb[k] * 3 + 2])); for (let k = cnt[i]; k < cnt[i + 1]; k++) w[k] /= s; }
  return {at: cnt, nb, w};
}
// a field (size numbers a point) made even over the mesh, so no crease is left where one bone's area ends
export function smooth(F, size, rep, nbh, rounds, lambda = 0.5, only = null) {
  const n = rep.length, {at, nb, w} = nbh, list = [], on = new Uint8Array(n); let A = F, B = F.slice(), from = 0;
  // only where the field is, and as many rings around it as there are rounds: everywhere else it is 0 and stays 0
  for (let i = 0; i < n; i++) { if (rep[i] !== i) continue; for (let c = i * size, e = c + size; c < e; c++) if (F[c]) { on[i] = 1; list.push(i); break; } }
  for (let it = 0; it < rounds; it++) { const to = list.length; for (; from < to; from++) { const i = list[from]; for (let k = at[i]; k < at[i + 1]; k++) if (!on[nb[k]]) { on[nb[k]] = 1; list.push(nb[k]); } } }
  for (let it = 0; it < rounds; it++) {
    for (let q = 0; q < list.length; q++) {
      const i = list[q], a = at[i], b = at[i + 1]; if (a === b || (only && !only[i])) continue;
      for (let c = 0; c < size; c++) { let s = 0; if (w) for (let k = a; k < b; k++) s += A[nb[k] * size + c] * w[k]; else { for (let k = a; k < b; k++) s += A[nb[k] * size + c]; s /= b - a; } B[i * size + c] = A[i * size + c] * (1 - lambda) + s * lambda; }
    }
    const t = A === F ? B.slice() : A; A = B; B = t;
  }
  for (let i = 0; i < n; i++) if (rep[i] !== i) for (let c = 0; c < size; c++) A[i * size + c] = A[rep[i] * size + c];
  return A;
}
// normals from the triangles (over welded points)
export function normalsOf(P, tri, rep, n) {
  const N = new Float32Array(n * 3);
  for (let t = 0; t < tri.length; t += 3) {
    const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
    const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
    for (const i of [a, b, c]) { const r = rep[i / 3] * 3; N[r] += x; N[r + 1] += y; N[r + 2] += z; }
  }
  for (let i = 0; i < n; i++) if (rep[i] === i) { const l = 1 / (Math.hypot(N[i * 3], N[i * 3 + 1], N[i * 3 + 2]) || 1); N[i * 3] *= l; N[i * 3 + 1] *= l; N[i * 3 + 2] *= l; }
  for (let i = 0; i < n; i++) if (rep[i] !== i) { const r = rep[i] * 3; N[i * 3] = N[r]; N[i * 3 + 1] = N[r + 1]; N[i * 3 + 2] = N[r + 2]; }
  return N;
}

// ------------------------------------------------------------------------------------------------ clothes on the body
// for each garment point the body points it lies on, with how much each counts: {i, w: k a point, d: how far the nearest is}. leg: which leg a point of
// the skin is on (1 left, -1 right, 0 none): the inside of one trouser leg looks the same way as the skin of the other leg, and must not follow that one
export function lieOn(P, N, n, BP, BN, use, k = 8, soft = 0.14, leg = null) {
  const C = 0.25, cell = new Map(), key = (x, y, z) => (x + 4096) * 67108864 + (y + 4096) * 8192 + (z + 4096), f = v => Math.floor(v / C);
  for (const i of use) { const q = key(f(BP[i * 3]), f(BP[i * 3 + 1]), f(BP[i * 3 + 2])), l = cell.get(q); if (l) l.push(i); else cell.set(q, [i]); }
  const I = new Int32Array(n * k).fill(-1), W = new Float32Array(n * k), D = new Float32Array(n).fill(9), found = [];
  for (let v = 0; v < n; v++) {
    const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], a = f(x), b = f(y), c = f(z); let near = 1e9; found.length = 0;
    for (let R = 1; R <= 5; R++) {
      found.length = 0; near = 1e9;
      for (let u = -R; u <= R; u++) for (let s = -R; s <= R; s++) for (let t = -R; t <= R; t++) {
        const l = cell.get(key(a + u, b + s, c + t)); if (!l) continue;
        for (const i of l) {
          const dx = BP[i * 3] - x, dy = BP[i * 3 + 1] - y, dz = BP[i * 3 + 2] - z, g = N[v * 3] * BN[i * 3] + N[v * 3 + 1] * BN[i * 3 + 1] + N[v * 3 + 2] * BN[i * 3 + 2];
          const d = Math.sqrt(dx * dx + dy * dy + dz * dz) * (g > 0.2 ? 1 : 1.6 - 2 * Math.min(0, g)) * (leg && leg[i] * x < 0 ? 4 : 1); found.push(d, i); if (d < near) near = d;   // skin that faces the same way comes first
        }
      }
      if (found.length >= k * 2 && near < R * C) break;
    }
    if (!found.length) continue;
    const list = []; for (let j = 0; j < found.length; j += 2) list.push([found[j], found[j + 1]]); list.sort((p, q) => p[0] - q[0]);
    let sum = 0; const m = Math.min(k, list.length);
    for (let j = 0; j < m; j++) { const e = list[j][0] - near, g = Math.exp(-(e * e) / (2 * soft * soft)); I[v * k + j] = list[j][1]; W[v * k + j] = g; sum += g; }
    for (let j = 0; j < m; j++) W[v * k + j] /= sum; D[v] = near;
  }
  return {i: I, w: W, d: D, k};
}
// a garment is made of sheets: its outside (0), its inside (1: looks at the skin under it) and the narrow edge of a hem (2: looks sideways). One flag a
// point, the same for a whole sheet; look: which way each point counts as looking when the skin it lies on is searched, always out
export function sheets(c, BP, BN, use, leg = null) {
  const {P, N, n, tri} = c, C = 0.3, cell = new Map(), key = (x, y, z) => (x + 4096) * 67108864 + (y + 4096) * 8192 + (z + 4096), f = v => Math.floor(v / C), flag = new Uint8Array(n), look = N.slice(), up = Int32Array.from({length: n}, (_, i) => i);
  let s = new Float32Array(n); const at = new Int32Array(n).fill(-1), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; };
  for (const i of use) { const q = key(f(BP[i * 3]), f(BP[i * 3 + 1]), f(BP[i * 3 + 2])), l = cell.get(q); if (l) l.push(i); else cell.set(q, [i]); }
  for (let v = 0; v < n; v++) {
    const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], a = f(x), b = f(y), e = f(z); let near = 1e9;
    for (let R = 1; R <= 4 && at[v] < 0; R++) for (let u = -R; u <= R; u++) for (let w = -R; w <= R; w++) for (let t = -R; t <= R; t++) { const l = cell.get(key(a + u, b + w, e + t)); if (l) for (const i of l) { if (leg && leg[i] * x < 0) continue; const d = (BP[i * 3] - x) ** 2 + (BP[i * 3 + 1] - y) ** 2 + (BP[i * 3 + 2] - z) ** 2; if (d < near) { near = d; at[v] = i; } } }
    if (at[v] >= 0) s[v] = N[v * 3] * BN[at[v] * 3] + N[v * 3 + 1] * BN[at[v] * 3 + 1] + N[v * 3 + 2] * BN[at[v] * 3 + 2];
  }
  for (let t = 0; t < tri.length; t += 3) { up[root(tri[t + 1])] = root(tri[t]); up[root(tri[t + 2])] = root(tri[t]); }
  const all = new Float32Array(n), inn = new Float32Array(n), side = new Float32Array(n); for (let v = 0; v < n; v++) { const r = root(v); all[r]++; if (s[v] < -0.25) inn[r]++; if (Math.abs(s[v]) < 0.35) side[r]++; }
  if (all.some((k, r) => k && inn[r] > 0.2 * k && inn[r] < 0.6 * k)) { const own = Int32Array.from(up.keys()); s = smooth(s, 1, own, neighbours(tri, own, n), 8); }   // (a sheet that goes round the hem: decided from place to place)
  for (let v = 0; v < n; v++) {
    const r = root(v), k = all[r]; flag[v] = inn[r] >= 0.6 * k ? 1 : side[r] > 0.6 * k ? 2 : inn[r] <= 0.2 * k ? 0 : s[v] < -0.1 ? 1 : 0;
    for (let e = 0; e < 3; e++) if (flag[v] === 1) look[v * 3 + e] = -N[v * 3 + e]; else if (flag[v] === 2 && at[v] >= 0) look[v * 3 + e] = BN[at[v] * 3 + e];
  }
  return {flag, look};
}
// the inside and the edges have the moves of the outside next to them, and the inside lies at least gap under it: so it never comes through
export function lined(c, {flag, look}, nb, rep, gap = 0.03) {
  const use = [], alone = new Uint8Array(c.n).fill(1); for (let i = 0; i < c.n; i++) { if (!flag[i]) use.push(i); if (flag[i] !== 1) alone[rep[i]] = 0; } if (!use.length || use.length === c.n) return;
  const on = lieOn(c.P, look, c.n, c.P, c.N, use, 4, 0.05), to = (F, size) => { const g = carry(on, F, size, c.n); for (let i = 0; i < c.n; i++) if (flag[i] && on.d[i] < 0.3) for (let k = 0; k < size; k++) F[i * size + k] = g[i * size + k]; return even(F, size, rep); };
  for (const F of c.F) if (F) to(F, 3); to(c.all, nb);
  for (let i = 0; i < c.n; i++) {
    if (flag[i] !== 1 || !alone[rep[i]] || on.d[i] > 0.3) continue; let s = 0, x = 0, y = 0, z = 0;
    for (let j = 0; j < 4; j++) { const b = on.i[i * 4 + j], w = on.w[i * 4 + j]; if (b < 0 || !w) continue; const n = [c.N[b * 3], c.N[b * 3 + 1], c.N[b * 3 + 2]]; s += w * ((c.P[b * 3] - c.P[i * 3]) * n[0] + (c.P[b * 3 + 1] - c.P[i * 3 + 1]) * n[1] + (c.P[b * 3 + 2] - c.P[i * 3 + 2]) * n[2]); x += w * n[0]; y += w * n[1]; z += w * n[2]; }
    if (s < gap) { const l = (gap - s) / (Math.hypot(x, y, z) || 1); c.P[i * 3] -= x * l; c.P[i * 3 + 1] -= y * l; c.P[i * 3 + 2] -= z * l; }
  }
  even(c.P, 3, rep);
}
// from some points outwards over the mesh, as far as reach: {list: the points met, near ones first, far: how far each is, at, from, w: which points nearer
// by hand on their value to it (list[k]: from at[k] to at[k + 1]) and how much each counts}
export function onwards(P, from, nbh, reach) {
  const {at, nb} = nbh, far = new Map(), len = (a, b) => Math.hypot(P[a * 3] - P[b * 3], P[a * 3 + 1] - P[b * 3 + 1], P[a * 3 + 2] - P[b * 3 + 2]); for (const i of from) far.set(i, 0);
  for (let wave = [...from]; wave.length;) { const next = new Set(); for (const i of wave) { const d = far.get(i); for (let k = at[i]; k < at[i + 1]; k++) { const e = d + len(i, nb[k]); if (e < reach && e < (far.get(nb[k]) ?? 1e9) - 1e-6) { far.set(nb[k], e); next.add(nb[k]); } } } wave = [...next]; }
  const list = [...far.keys()].filter(i => far.get(i) > 0).sort((a, b) => far.get(a) - far.get(b)), o = {list, far: Float32Array.from(list, i => far.get(i)), at: new Uint32Array(list.length + 1), from: [], w: []};
  list.forEach((i, q) => { let s = 0; const first = o.w.length; for (let k = at[i]; k < at[i + 1]; k++) { const j = nb[k], d = far.get(i) - (far.get(j) ?? 1e9); if (d > 0) { const g = d / len(i, j) ** 2; o.from.push(j); o.w.push(g); s += g; } } for (let k = first; k < o.w.length; k++) o.w[k] /= s; o.at[q + 1] = o.w.length; });
  return o;
}
// under a garment no slider pushes the skin further out than the garment goes there; beside its hems this fades out softly over reach (dm), so there is no
// ledge above a waistband. at: the points of the skin under it, use: the garment's outside
export function under(S, F, g, at, use, rep, nbh, reach = 0.6) {
  const m = at.length, P = new Float32Array(m * 3), N = new Float32Array(m * 3); at.forEach((i, k) => { for (let c = 0; c < 3; c++) { P[k * 3 + c] = S.P[i * 3 + c]; N[k * 3 + c] = S.N[i * 3 + c]; } });
  const on = lieOn(P, N, m, g.P, g.N, use, 4, 0.08), none = new Float32Array(m * 3), way = onwards(S.P, at, nbh, reach), less = way.far.map(d => 1 - sstep(0, reach, d));
  F.forEach((f, s) => {
    const G = g.F[s] ? carry(on, g.F[s], 3, m) : none; let D = new Float32Array(S.n), some = false;
    for (let k = 0; k < m; k++) { if (on.d[k] > 0.6) continue; const i = at[k], d = (f[i * 3] - G[k * 3]) * N[k * 3] + (f[i * 3 + 1] - G[k * 3 + 1]) * N[k * 3 + 1] + (f[i * 3 + 2] - G[k * 3 + 2]) * N[k * 3 + 2]; if (d > 0.004) { D[i] = d; some = true; } }
    if (!some) return; const need = D.slice(), {list, from, w} = way; for (let k = 0; k < list.length; k++) { let v = 0; for (let q = way.at[k]; q < way.at[k + 1]; q++) v += D[from[q]] * w[q]; D[list[k]] = v; }
    for (let k = 0; k < list.length; k++) D[list[k]] *= less[k]; for (let r = 0; r < 4; r++) { D = smooth(D, 1, rep, nbh, 1); for (let i = 0; i < S.n; i++) D[i] = Math.max(D[i], need[rep[i]]); }
    for (let i = 0; i < S.n; i++) if (D[i]) for (let c = 0; c < 3; c++) f[i * 3 + c] -= S.N[i * 3 + c] * D[i];
  });
}
// a field of the body carried over to the garment
export function carry(on, F, size, n) {
  const out = new Float32Array(n * size), {i, w, k} = on;
  for (let v = 0; v < n; v++) for (let j = 0; j < k; j++) { const b = i[v * k + j], g = w[v * k + j]; if (b < 0 || !g) continue; for (let c = 0; c < size; c++) out[v * size + c] += F[b * size + c] * g; }
  return out;
}
// a garment without its lids: the triangles that close a neck, a sleeve or a leg on the inside. All of a lid has the colour of one point of the picture
export function open(P, uv, tri) {
  const out = []; if (!uv) return tri;
  for (let t = 0; t < tri.length; t += 3) {
    const a = tri[t], b = tri[t + 1], c = tri[t + 2], u = k => P[b * 3 + k] - P[a * 3 + k], v = k => P[c * 3 + k] - P[a * 3 + k];
    const real = Math.hypot(u(1) * v(2) - u(2) * v(1), u(2) * v(0) - u(0) * v(2), u(0) * v(1) - u(1) * v(0));
    const flat = Math.abs((uv[b * 2] - uv[a * 2]) * (uv[c * 2 + 1] - uv[a * 2 + 1]) - (uv[c * 2] - uv[a * 2]) * (uv[b * 2 + 1] - uv[a * 2 + 1]));
    if (flat > real * 1e-6) out.push(a, b, c);
  }
  return out;
}

// a triangle that looks against the normals of its own points is the wrong way round (the files have a few, in a seam or where skin touches skin): turned
export function faced(P, N, tri) {
  const out = Uint32Array.from(tri);
  for (let t = 0; t < out.length; t += 3) {
    const a = out[t] * 3, b = out[t + 1] * 3, c = out[t + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
    if (x * (N[a] + N[b] + N[c]) + y * (N[a + 1] + N[b + 1] + N[c + 1]) + z * (N[a + 2] + N[b + 2] + N[c + 2]) < -0.6 * Math.hypot(x, y, z)) { out[t + 1] = c / 3; out[t + 2] = b / 3; }
  }
  return out;
}

// a tight waistband: near its upper edge the garment comes down to the skin (0.07 dm over it at most), so it does not stand off at the sides
export function snug(c, on, S, rep, nbh, most = 0.07) {
  const {n, P} = c, K = 64, top = new Float32Array(K).fill(-1e9), sector = i => Math.floor((Math.atan2(P[i * 3], P[i * 3 + 2] - mz) / (2 * Math.PI) + 0.5) * K) % K; let lo = 1e9, hi = -1e9; for (let i = 0; i < n; i++) { lo = Math.min(lo, P[i * 3 + 2]); hi = Math.max(hi, P[i * 3 + 2]); } const mz = (lo + hi) / 2;
  for (let i = 0; i < n; i++) { const k = sector(i); top[k] = Math.max(top[k], P[i * 3 + 1]); }
  let D = new Float32Array(n * 3); const {i: I, w: W, k: q} = on;
  for (let v = 0; v < n; v++) {
    const k = sector(v), t = Math.max(top[k], top[(k + 1) % K], top[(k + K - 1) % K]), near = sstep(0.75, 0.2, t - P[v * 3 + 1]); if (!near) continue; let s = 0, x = 0, y = 0, z = 0;
    for (let j = 0; j < q; j++) { const b = I[v * q + j], g = W[v * q + j]; if (b < 0 || !g) continue; const a = S.N[b * 3], e = S.N[b * 3 + 1], f = S.N[b * 3 + 2]; s += g * ((P[v * 3] - S.P[b * 3]) * a + (P[v * 3 + 1] - S.P[b * 3 + 1]) * e + (P[v * 3 + 2] - S.P[b * 3 + 2]) * f); x += g * a; y += g * e; z += g * f; }
    if (s < 0.01) continue; const back = (s - most * (1 - Math.exp(-s / most))) * near / (Math.hypot(x, y, z) || 1); D[v * 3] = -x * back; D[v * 3 + 1] = -y * back; D[v * 3 + 2] = -z * back;   // (what lies further out stays further out)
  }
  D = smooth(even(D, 3, rep), 3, rep, nbh, 4); for (let i = 0; i < n * 3; i++) P[i] += D[i];
}

// a hem has a narrow edge that looks sideways: in the light it is a sharp dark line. Its normals lean the way the skin under it looks, as on a round hem
export function hems(c, on, S) {
  const {i: I, w: W, k} = on, {N} = c;
  for (let v = 0; v < c.n; v++) {
    let x = 0, y = 0, z = 0; for (let j = 0; j < k; j++) { const b = I[v * k + j], g = W[v * k + j]; if (b < 0) continue; x += g * S.N[b * 3]; y += g * S.N[b * 3 + 1]; z += g * S.N[b * 3 + 2]; }
    const l = Math.hypot(x, y, z) || 1, d = (N[v * 3] * x + N[v * 3 + 1] * y + N[v * 3 + 2] * z) / l, t = 1.3 * sstep(-0.8, -0.25, d) * sstep(0.75, 0.3, d) / l; if (!t) continue;
    const a = N[v * 3] + x * t, b = N[v * 3 + 1] + y * t, e = N[v * 3 + 2] + z * t, q = 1 / (Math.hypot(a, b, e) || 1); N[v * 3] = a * q; N[v * 3 + 1] = b * q; N[v * 3 + 2] = e * q;
  }
}

// how far along its own normal a point meets the cloth (dm; below 0: the cloth lies inside the skin), or null. The outermost layer that faces the
// same way as the skin counts: a lining or a turned hem lies inside the skin and is never seen
export function clothAt(cloth) {
  const cell = 0.3, pad = 0.051, G = new Map(), T = [], key = (a, b, c) => (a + 512) * 1048576 + (b + 512) * 1024 + c + 512, f = v => Math.floor(v / cell);   // (pad: the way is looked at every 0.1, so nothing between two looks is missed)
  for (const {P, N, tri} of cloth) for (let t = 0; t < tri.length; t += 3) {
    const q = [0, 1, 2].map(k => tri[t + k] * 3), lo = [0, 1, 2].map(c => f(Math.min(P[q[0] + c], P[q[1] + c], P[q[2] + c]) - pad)), hi = [0, 1, 2].map(c => f(Math.max(P[q[0] + c], P[q[1] + c], P[q[2] + c]) + pad)), i = T.push([P, ...q, ...[0, 1, 2].map(c => (N ? (N[q[0] + c] + N[q[1] + c] + N[q[2] + c]) / 3 : 0)), N ? 0.5 : 0]) - 1;
    for (let a = lo[0]; a <= hi[0]; a++) for (let b = lo[1]; b <= hi[1]; b++) for (let c = lo[2]; c <= hi[2]; c++) { const k = key(a, b, c), l = G.get(k); if (l) l.push(i); else G.set(k, [i]); }
  }
  return (px, py, pz, nx, ny, nz, from, to) => {
    let best = null; const seen = new Set();
    for (let s = from; s <= to + 0.05; s += 0.1) for (const k of G.get(key(f(px + nx * s), f(py + ny * s), f(pz + nz * s))) || []) {
      if (seen.has(k)) continue; seen.add(k); const [P, a, b, c, fx, fy, fz, same] = T[k]; if (fx * nx + fy * ny + fz * nz < same) continue; const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2];
      const hx = ny * vz - nz * vy, hy = nz * vx - nx * vz, hz = nx * vy - ny * vx, det = ux * hx + uy * hy + uz * hz; if (Math.abs(det) < 1e-9) continue; const sx = px - P[a], sy = py - P[a + 1], sz = pz - P[a + 2], u = (sx * hx + sy * hy + sz * hz) / det; if (u < -0.02 || u > 1.02) continue;
      const qx = sy * uz - sz * uy, qy = sz * ux - sx * uz, qz = sx * uy - sy * ux, v = (nx * qx + ny * qy + nz * qz) / det; if (v < -0.02 || u + v > 1.02) continue; const g = (vx * qx + vy * qy + vz * qz) / det; if (g >= from && g <= to && (best === null || g > best)) best = g;
    }
    return best;
  };
}
// the areas of the skin a garment hides in the game: [layer, mask in hex]; bit n - 1 is area n
export function masks(hides, layer) {
  const on = new Uint8Array(256); for (const [l, hex] of hides || []) { if (l !== layer || typeof hex !== 'string') continue; const h = hex.split('').reverse(); for (let n = 1; n < 256; n++) if (parseInt(h[(n - 1) >> 2] || '0', 16) >> ((n - 1) & 3) & 1) on[n] = 1; }
  return on;
}
// a mark on points drawn in by some rings (away from its edge)
export function shrink(on, rep, nbh, rings) {
  const n = rep.length, {at, nb} = nbh; let A = on.slice(); for (let i = 0; i < n; i++) A[i] = on[rep[i]];
  for (let it = 0; it < rings; it++) { const B = A.slice(); for (let i = 0; i < n; i++) { if (rep[i] !== i || !A[i]) continue; for (let k = at[i]; k < at[i + 1]; k++) if (!A[nb[k]]) { B[i] = 0; break; } } for (let i = 0; i < n; i++) if (rep[i] !== i) B[i] = B[rep[i]]; A = B; }
  return A;
}
// how much soft light from all around reaches each point (0 dark .. 1 open): short looks in many directions through a coarse grid of the body
export function openness(P, N, n, tri, rep, {cell = 0.1, reach = 2.4, rays = 30} = {}) {
  const C = cell, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (let i = 0; i < n * 3; i++) { const c = i % 3; if (P[i] < lo[c]) lo[c] = P[i]; if (P[i] > hi[c]) hi[c] = P[i]; }
  const S = [0, 1, 2].map(c => Math.ceil((hi[c] - lo[c]) / C) + 3), G = new Uint8Array(S[0] * S[1] * S[2]), at = (x, y, z) => ((Math.floor((y - lo[1]) / C) + 1) * S[2] + Math.floor((z - lo[2]) / C) + 1) * S[0] + Math.floor((x - lo[0]) / C) + 1;
  for (let t = 0; t < tri.length; t += 3) {
    const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3, l = Math.max(Math.hypot(P[a] - P[b], P[a + 1] - P[b + 1], P[a + 2] - P[b + 2]), Math.hypot(P[c] - P[b], P[c + 1] - P[b + 1], P[c + 2] - P[b + 2]), Math.hypot(P[a] - P[c], P[a + 1] - P[c + 1], P[a + 2] - P[c + 2])), k = Math.max(1, Math.ceil(l / (C * 0.7)));
    for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) { const u = i / k, v = j / k, w = 1 - u - v; G[at(P[a] * w + P[b] * u + P[c] * v, P[a + 1] * w + P[b + 1] * u + P[c + 1] * v, P[a + 2] * w + P[b + 2] * u + P[c + 2] * v)] = 1; }
  }
  const dirs = []; for (let k = 0; k < rays; k++) { const u = (k + 0.5) / rays, r = Math.sqrt(u), p = k * 2.399963; dirs.push(r * Math.cos(p), r * Math.sin(p), Math.sqrt(1 - u)); }   // more of them straight out
  const out = new Float32Array(n), step = C * 1.15;
  for (let i = 0; i < n; i++) {
    if (rep[i] !== i) continue;
    const nx = N[i * 3], ny = N[i * 3 + 1], nz = N[i * 3 + 2], ax = Math.abs(ny) < 0.9 ? 0 : 1, ay = 1 - ax; let ux = ny * 0 - nz * ay, uy = nz * ax - nx * 0, uz = nx * ay - ny * ax; const ul = 1 / (Math.hypot(ux, uy, uz) || 1); ux *= ul; uy *= ul; uz *= ul;
    const vx = ny * uz - nz * uy, vy = nz * ux - nx * uz, vz = nx * uy - ny * ux; let open = 0;
    for (let d = 0; d < dirs.length; d += 3) {
      const a = dirs[d], b = dirs[d + 1], c = dirs[d + 2], dx = ux * a + vx * b + nx * c, dy = uy * a + vy * b + ny * c, dz = uz * a + vz * b + nz * c; let free = 1;
      for (let t = C * 1.9; t < reach; t += step) {
        const x = P[i * 3] + nx * C * 0.6 + dx * t, y = P[i * 3 + 1] + ny * C * 0.6 + dy * t, z = P[i * 3 + 2] + nz * C * 0.6 + dz * t;
        if (x < lo[0] || y < lo[1] || z < lo[2] || x > hi[0] || y > hi[1] || z > hi[2]) break;
        if (G[at(x, y, z)]) { free = sstep(0, reach, t) * 0.7; break; }
      }
      open += free;
    }
    out[i] = open / rays;
  }
  for (let i = 0; i < n; i++) if (rep[i] !== i) out[i] = out[rep[i]];
  return out;
}

// ------------------------------------------------------------------------------------------------ the page's bones
// name, parent, the game rig's bone (? is L or R). The names are the ones stage.js moves; butt, breast and belly are soft parts that sway a little
const ONE = [['pelvis', '', 'SKEL_Pelvis'], ['spine_01', 'pelvis', 'SKEL_Spine0'], ['spine_02', 'spine_01', 'SKEL_Spine2'], ['spine_03', 'spine_02', 'SKEL_Spine4'], ['neck_01', 'spine_03', 'SKEL_Neck0'], ['head', 'neck_01', 'SKEL_Head'], ['belly', 'spine_01', 'BM_Stomach'],
  ['tail_01', 'head', 'Ponytail_Root'], ['tail_02', 'tail_01', 'Ponytail_Root'], ['tail_03', 'tail_02', 'Ponytail_Root']];   // the tail's places come from the hair itself (hairOf)
const TWO = [['eye', 'head', 'FB_?_Eyeball'], ['lid', 'head', 'FB_?_Eyeball'], ['clavicle', 'spine_03', 'SKEL_?_Clavicle'], ['upperarm', '*clavicle', 'SKEL_?_UpperArm'], ['lowerarm', '*upperarm', 'SKEL_?_Forearm'], ['hand', '*lowerarm', 'SKEL_?_Hand'],
  ...[['thumb', 0, 0], ['index', 1, 1], ['middle', 2, 1], ['ring', 3, 1], ['pinky', 4, 1]].flatMap(([f, k, o]) => [1, 2, 3].map(j => [`${f}_0${j}`, j === 1 ? '*hand' : `*${f}_0${j - 1}`, `SKEL_?_Finger${k}${j - 1 + o}`])),
  ['thigh', 'pelvis', 'SKEL_?_Thigh'], ['calf', '*thigh', 'SKEL_?_Calf'], ['foot', '*calf', 'SKEL_?_Foot'], ['ball', '*foot', 'SKEL_?_Toe0'], ['butt', 'pelvis', 'BM_?_Butt'], ['breast', 'spine_03', 'BM_?_Breast']];
export const JOINTS = [...ONE.map(([n, p, r]) => ({name: n, up: p, rig: r})), ...['l', 'r'].flatMap(s => TWO.map(([n, p, r]) => ({name: `${n}_${s}`, up: p[0] === '*' ? `${p.slice(1)}_${s}` : p, rig: r.replace('?', s.toUpperCase())})))];
// the page's bone (or bones) a bone of the rig hangs on: [[name, share]]
const HELP = /(Delt|Arm[Pp]it|Teres|HumerusHead|MH_[LR]_Tricep$)/;
export function holds(name, rig, byRig) {
  const s = (/_([LR])_/.exec(name) || [])[1], x = s ? s.toLowerCase() : '';
  if (/^(BM|MH)_[LR]_Butt$/.test(name)) return [['butt_' + x, 1]];
  if (/^BM_pelvisRear/.test(name)) return [['butt_l', 0.35], ['butt_r', 0.35], ['pelvis', 0.3]];
  if (/^(BM|SEC)_[LR]_((Full|Mid|Bot|Top)_)?Breast$/.test(name)) return [['breast_' + x, 1]];
  if (name === 'BM_Cleavage') return [['breast_l', 0.3], ['breast_r', 0.3], ['spine_03', 0.4]];
  if (/^BM_Stomach(_low|_[LR]_low)?$/.test(name)) return [['belly', 0.75], ['pelvis', 0.25]];
  if (name === 'BM_StomachUpper') return [['belly', 0.4], ['spine_02', 0.6]];
  if (x && HELP.test(name)) return [['clavicle_' + x, 0.5], ['upperarm_' + x, 0.5]];         // the shoulder turns half with the arm, so it stays round
  for (let n = name; n; n = rig.get(n)?.up) if (byRig.has(n)) { const j = byRig.get(n); return /^(butt|breast|belly)/.test(j) ? holds(rig.get(n).up, rig, byRig) : [[j, 1]]; }
  return [['pelvis', 1]];
}
// each point's weights on the page's bones: the four biggest, adding up to 1
export function collapse(mesh, rig, names) {
  const at = new Map(names.map((n, i) => [n, i])), byRig = new Map(JOINTS.filter(j => !/^(tail|lid)/.test(j.name)).map(j => [j.rig, j.name])), to = mesh.joints.map(j => holds(j, rig, byRig).map(([n, k]) => [at.get(n), k]));
  const {n, bone, w} = mesh, all = new Float32Array(n * names.length);
  for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) { const v = w[i * 4 + k]; if (v) for (const [j, s] of to[bone[i * 4 + k]]) all[i * names.length + j] += v * s; }
  return all;
}
export function topFour(all, n, nb) {
  const bone = new Uint8Array(n * 4), w = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) {
    let sum = 0;
    for (let k = 0; k < 4; k++) { let b = -1, bv = 0; for (let j = 0; j < nb; j++) { const v = all[i * nb + j]; if (v <= bv) continue; let had = false; for (let q = 0; q < k; q++) if (bone[i * 4 + q] === j && w[i * 4 + q]) had = true; if (!had) { b = j; bv = v; } } if (b < 0) break; bone[i * 4 + k] = b; w[i * 4 + k] = bv; sum += bv; }
    if (sum) for (let k = 0; k < 4; k++) w[i * 4 + k] /= sum; else w[i * 4] = 1;
  }
  return {bone, w};
}

// ------------------------------------------------------------------------------------------------ one mesh out of several, finer where it is coarse
// parts: [{P, N, uv, all, F: [fields, 3 numbers a point], hid (0..1 a point), tri}] -> one mesh of the same kind; of: the part each triangle comes from
export function join(parts) {
  const n = parts.reduce((s, p) => s + p.P.length / 3, 0), nt = parts.reduce((s, p) => s + p.tri.length, 0), nb = parts[0].all.length / (parts[0].P.length / 3), nf = parts[0].F.length;
  const o = {n, nb, P: new Float32Array(n * 3), N: new Float32Array(n * 3), uv: new Float32Array(n * 2), all: new Float32Array(n * nb), F: Array.from({length: nf}, () => new Float32Array(n * 3)), hid: new Float32Array(n), tri: new Uint32Array(nt), of: new Uint8Array(nt / 3)};
  let a = 0, t = 0;
  parts.forEach((p, k) => {
    o.P.set(p.P, a * 3); o.N.set(p.N, a * 3); o.uv.set(p.uv, a * 2); o.all.set(p.all, a * nb); p.F.forEach((f, i) => o.F[i].set(f, a * 3)); if (p.hid) o.hid.set(p.hid, a);
    for (let i = 0; i < p.tri.length; i++) o.tri[t + i] = p.tri[i] + a; o.of.fill(k, t / 3, (t + p.tri.length) / 3);
    t += p.tri.length; a += p.P.length / 3;
  });
  return o;
}
// every edge longer than `most` (or most(x, y, z), where some places need it finer) gets a point in its middle, lifted onto the round surface its
// two ends describe (Phong tessellation): the outline of a hip is a curve then, not a row of corners. Both sides of a seam are cut alike, so no gap opens
export function refine(m, most) {
  const {n, nb, P, N, uv, all, F, tri, of} = m, rep = weld(P, n), G = normalsOf(P, tri, rep, n), lim = typeof most === 'function' ? most : () => most, mid = new Map(), pair = [], T = [], O = [];
  const d2 = (a, b) => (P[a * 3] - P[b * 3]) ** 2 + (P[a * 3 + 1] - P[b * 3 + 1]) ** 2 + (P[a * 3 + 2] - P[b * 3 + 2]) ** 2;
  const cut = (a, b) => { if (d2(a, b) <= lim((P[a * 3] + P[b * 3]) / 2, (P[a * 3 + 1] + P[b * 3 + 1]) / 2, (P[a * 3 + 2] + P[b * 3 + 2]) / 2) ** 2) return -1; const k = a < b ? a * n + b : b * n + a; let i = mid.get(k); if (i === undefined) { i = n + pair.length / 2; pair.push(a, b); mid.set(k, i); } return i; };
  for (let t = 0; t < tri.length; t += 3) {
    let a = tri[t], b = tri[t + 1], c = tri[t + 2], x = cut(a, b), y = cut(b, c), z = cut(c, a); const k = (x >= 0) + (y >= 0) + (z >= 0), was = T.length;
    if (!k) T.push(a, b, c);
    else if (k === 3) T.push(a, x, z, x, b, y, z, y, c, x, y, z);
    else {                                                                            // turned so that the first edge is cut (and the second too, when two are)
      while (!(x >= 0 && (k === 1 || y >= 0))) { [a, b, c] = [b, c, a]; [x, y, z] = [y, z, x]; }
      if (k === 1) T.push(a, x, c, x, b, c); else T.push(x, b, y, a, x, y, a, y, c);
    }
    for (let i = was; i < T.length; i += 3) O.push(of[t / 3]);
  }
  const add = pair.length / 2, q = n + add, grow = (A, s) => { const B = new Float32Array(q * s); B.set(A); for (let i = 0; i < add; i++) for (let c = 0, a = pair[i * 2] * s, b = pair[i * 2 + 1] * s, o = (n + i) * s; c < s; c++) B[o + c] = (A[a + c] + A[b + c]) / 2; return B; };
  const o = {n: q, nb, P: grow(P, 3), N: grow(N, 3), uv: grow(uv, 2), all: grow(all, nb), F: F.map(f => grow(f, 3)), hid: grow(m.hid || new Float32Array(n), 1), tri: Uint32Array.from(T), of: Uint8Array.from(O)};
  for (let i = 0; i < add; i++) {
    const a = pair[i * 2] * 3, b = pair[i * 2 + 1] * 3, p = (n + i) * 3, x = o.P[p], y = o.P[p + 1], z = o.P[p + 2];
    const u = (x - P[a]) * G[a] + (y - P[a + 1]) * G[a + 1] + (z - P[a + 2]) * G[a + 2], v = (x - P[b]) * G[b] + (y - P[b + 1]) * G[b + 1] + (z - P[b + 2]) * G[b + 2], g = G[a] * G[b] + G[a + 1] * G[b + 1] + G[a + 2] * G[b + 2];
    const k = 0.25 * sstep(0.2, 0.7, g);                                              // (half of the way, over both ends) a sharp fold stays a fold
    for (let c = 0; c < 3; c++) o.P[p + c] -= (u * G[a + c] + v * G[b + c]) * k;
    const l = 1 / (Math.hypot(o.N[p], o.N[p + 1], o.N[p + 2]) || 1); o.N[p] *= l; o.N[p + 1] *= l; o.N[p + 2] *= l;
  }
  return o;
}
// points at the same place get the same value
function even(F, size, rep) {
  const n = rep.length, c = new Uint16Array(n), S = new Float32Array(n * size);
  for (let i = 0; i < n; i++) { const r = rep[i]; c[r]++; for (let k = 0; k < size; k++) S[r * size + k] += F[i * size + k]; }
  for (let i = 0; i < n; i++) { const r = rep[i]; for (let k = 0; k < size; k++) F[i * size + k] = S[r * size + k] / c[r]; }
  return F;
}

// ------------------------------------------------------------------------------------------------ lips and eyelids
// the file's lips lie on each other, and where they do, some triangles are the wrong way round and many points have the normal of the other lip: the line
// of the mouth is ragged. The triangles there are turned the way their neighbours look, the points get the normals of their own lip, and the lips part by
// a hair's breadth, as lips at rest do. -> the triangles
export function partLips(P, N, tri, n, [, ey, ez], by = 0.0026) {
  const wide = 0.42, K = 24, col = x => Math.min(K - 1, Math.floor(Math.abs(x) / wide * K)), up = [], low = [], near = [], Y = new Float32Array(K), Z = new Float32Array(K), c = new Uint16Array(K);
  for (let i = 0; i < n; i++) { const y = P[i * 3 + 1] - ey; if (Math.abs(P[i * 3]) > wide || y > -0.4 || y < -1.2 || P[i * 3 + 2] < ez - 0.3) continue; near.push(i); if (N[i * 3 + 1] < -0.25) up.push(i); else if (N[i * 3 + 1] > 0.25) low.push(i); }
  for (const a of up) for (const b of low) { if ((P[a * 3] - P[b * 3]) ** 2 + (P[a * 3 + 1] - P[b * 3 + 1]) ** 2 + (P[a * 3 + 2] - P[b * 3 + 2]) ** 2 > 1.44e-4) continue; const k = col(P[a * 3]); Y[k] += P[a * 3 + 1]; Z[k] += P[a * 3 + 2]; c[k]++; }
  let end = -1; for (let k = 0; k < K; k++) if (c[k]) { Y[k] /= c[k]; Z[k] /= c[k]; end = k; } if (end < 3) return tri; for (let k = 0; k < K; k++) if (!c[k]) { let q = Math.min(k, end); while (!c[q]) q--; if (q < 0) q = end; Y[k] = Y[q]; Z[k] = Z[q]; }
  const corner = (end + 1) / K * wide, off = i => P[i * 3 + 1] - Y[col(P[i * 3])], back = i => Math.abs(P[i * 3 + 2] - Z[col(P[i * 3])]), at = new Uint8Array(n), out = Uint32Array.from(tri), edge = new Map(), done = new Uint8Array(tri.length / 3), list = [];
  for (const i of near) if (Math.abs(off(i)) < 0.022 && back(i) < 0.2 && Math.abs(P[i * 3]) < corner + 0.03) at[i] = 1;
  const key = (a, b) => (a < b ? a * n + b : b * n + a), ends = (t, k) => [out[t * 3 + k], out[t * 3 + (k + 1) % 3]];
  for (let t = 0; t < done.length; t++) { const k = at[tri[t * 3]] + at[tri[t * 3 + 1]] + at[tri[t * 3 + 2]]; if (!k) continue; if (k < 3) { done[t] = 1; list.push(t); } for (let e = 0; e < 3; e++) { const q = key(...ends(t, e)), l = edge.get(q); if (l) l.push(t); else edge.set(q, [t]); } }
  for (let q = 0; q < list.length; q++) for (let e = 0; e < 3; e++) {                 // from the good ones round the mouth inwards: two neighbours run along their common edge in opposite ways
    const [a, b] = ends(list[q], e); for (const t of edge.get(key(a, b))) { if (done[t]) continue; done[t] = 1; list.push(t); for (let k = 0; k < 3; k++) { const [x, y] = ends(t, k); if (x === a && y === b) { out[t * 3 + k] = b; out[t * 3 + (k + 1) % 3] = a; break; } } }
  }
  const G = new Float32Array(n * 3); for (const t of list) { const [a, b, d] = [0, 1, 2].map(k => out[t * 3 + k] * 3), u = [0, 1, 2].map(k => P[b + k] - P[a + k]), w = [0, 1, 2].map(k => P[d + k] - P[a + k]); for (const i of [a, b, d]) { G[i] += u[1] * w[2] - u[2] * w[1]; G[i + 1] += u[2] * w[0] - u[0] * w[2]; G[i + 2] += u[0] * w[1] - u[1] * w[0]; } }
  const go = near.map(i => sstep(0.1, 0, Math.abs(off(i))) * sstep(0.2, 0.08, back(i)) * sstep(corner + 0.01, corner - 0.05, Math.abs(P[i * 3])) * by * (at[i] && G[i * 3 + 1] ? -Math.sign(G[i * 3 + 1]) : Math.sign(off(i))));   // (there the upper lip looks down, the lower one up)
  near.forEach((i, k) => { P[i * 3 + 1] += go[k]; const g = [G[i * 3], G[i * 3 + 1], G[i * 3 + 2]], l = Math.hypot(...g); if (at[i] && l && g[0] * N[i * 3] + g[1] * N[i * 3 + 1] + g[2] * N[i * 3 + 2] < 0.6 * l) for (let k = 0; k < 3; k++) N[i * 3 + k] = g[k] / l; });
  return out;
}
// The head's file has no bones in its lids. Where they lie is measured instead: column by column across each eye, how far up and down around the
// eyeball the opening goes (radians from straight ahead). An eye closes by turning its lids around the ball, from ear to ear
const LID = {cols: 40, wide: 1.35, row: Math.PI / 90, rows: 45};
export function lidsOf(P, tri, eyes) {
  const {cols: K, wide, row, rows: H} = LID;
  return eyes.map(([cx, cy, cz, r]) => {
    const on = new Uint8Array(K * (2 * H + 1)), at = (c, a) => c * (2 * H + 1) + a + H, up = new Float32Array(K), low = new Float32Array(K), open = [];
    for (let t = 0; t < tri.length; t += 3) {
      const q = [0, 1, 2].map(k => { const i = tri[t + k] * 3; return [P[i] - cx, P[i + 1] - cy, P[i + 2] - cz]; }); if (q.some(([x, y, z]) => z < 0 || Math.abs(x) > 1.6 * r || Math.hypot(x, y, z) > 2.2 * r)) continue;
      const far = (a, b) => Math.hypot(q[a][0] - q[b][0], q[a][1] - q[b][1], q[a][2] - q[b][2]), k = Math.max(1, Math.ceil(Math.max(far(0, 1), far(1, 2), far(2, 0)) / (0.025 * r)));
      for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) {
        const u = i / k, v = j / k, w = 1 - u - v, p = c => q[0][c] * w + q[1][c] * u + q[2][c] * v, x = p(0), y = p(1), z = p(2); if (Math.hypot(x, y, z) < 0.96 * r) continue;   // (behind the ball's surface: never seen)
        const c = Math.round((x / (wide * r) + 1) / 2 * (K - 1)), a = Math.round(Math.atan2(y, z) / row); if (c >= 0 && c < K && Math.abs(a) <= H) on[at(c, a)] = 1;
      }
    }
    for (let c = 0; c < K; c++) {
      let s = 0; while (s < 12 && on[at(c, s)] && on[at(c, -s)]) s++; if (on[at(c, s)]) s = -s; if (on[at(c, s)]) continue;   // (closed: beside the eye)
      let a = s, b = s; while (a < H && !on[at(c, a)]) a++; while (b > -H && !on[at(c, b)]) b--; if (a === H || b === -H) continue; up[c] = (a - 0.5) * row; low[c] = (b + 0.5) * row; open.push(c);
    }
    if (open.length < 6) return null;
    for (let c = 0; c < K; c++) if (!open.includes(c)) { const n = open.reduce((a, b) => (Math.abs(b - c) < Math.abs(a - c) ? b : a)); up[c] = low[c] = (up[n] + low[n]) / 2; }
    { const U = up.slice(), D = low.slice(); for (let c = 1; c < K - 1; c++) { up[c] = Math.max(U[c - 1], U[c], U[c + 1]); low[c] = Math.min(D[c - 1], D[c], D[c + 1]); } }   // (a little wider than it is: shut, the lids meet in the corners too)
    for (let k = 0; k < 2; k++) for (const A of [up, low]) { const B = A.slice(); for (let c = 1; c < K - 1; c++) A[c] = (B[c - 1] + 2 * B[c] + B[c + 1]) / 4; }
    return {up, low};
  });
}
// how far a point near an eye turns down around the ball (radians; below 0: up) when the eye is shut
export function lidTurn(L, [cx, cy, cz, r], x, y, z) {
  const K = LID.cols, u = ((x - cx) / (LID.wide * r) + 1) / 2 * (K - 1), d = Math.hypot(x - cx, y - cy, z - cz) / r; if (!L || u < 0 || u > K - 1 || z < cz || d > 2.3) return 0;
  const c = Math.min(K - 2, Math.floor(u)), f = u - c, up = L.up[c] * (1 - f) + L.up[c + 1] * f, low = L.low[c] * (1 - f) + L.low[c + 1] * f, a = Math.atan2(y - cy, z - cz), gap = (up - low) * sstep(1.9, 1.45, d);
  return a > (up + low) / 2 ? 0.97 * gap * sstep(0.26, 0, a - up) : -0.05 * gap * sstep(0.6, 0, low - a);   // (nearly all of the way is the upper lid's; it comes out from under its fold, and the fold stays where it is)
}

// ------------------------------------------------------------------------------------------------ hair: the model's own strands
// the file holds lines (pairs of points); a strand is a chain of them. -> lists of point numbers, root first
export function strandsOf(idx, n) {
  const next = new Int32Array(n).fill(-1), has = new Uint8Array(n), out = [];
  for (let k = 0; k + 1 < idx.length; k += 2) { next[idx[k]] = idx[k + 1]; has[idx[k + 1]] = 1; }
  for (let i = 0; i < n; i++) { if (has[i] || next[i] < 0) continue; const l = [i]; for (let j = next[i]; j >= 0 && l.length < 99; j = next[j]) l.push(j); out.push(l); }
  return out;
}
const hooked = P => { let l = 0; const m = P.length - 3; for (let i = 3; i <= m; i += 3) l += Math.hypot(P[i] - P[i - 3], P[i + 1] - P[i - 2], P[i + 2] - P[i - 1]); return l > 0.1 && Math.hypot(P[m] - P[0], P[m + 1] - P[1], P[m + 2] - P[2]) < 0.5 * l; };
const rnd = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
// list: [{P: points in dm, col: a colour a point or none, w: width, tw: tip width, more: extra hairs beside it, spread, at: its bones along it}] -> the arrays strandMesh (hair.js) draws
export function ribbons(list, {C, head, axis, seed = 7, aoK = 0.05, most = 22} = {}) {
  const r = rnd(seed); let S = [];
  for (const s of list) {
    const m = s.P.length / 3, at = (i, c) => s.P[clamp(i, 0, m - 1) * 3 + c]; let bend = 0;
    for (let round = s.soft || 0; round > 0; round--) { const Q = s.P.slice(); for (let i = 1; i < m - 1; i++) for (let c = 0; c < 3; c++) s.P[i * 3 + c] = (Q[i * 3 - 3 + c] + 2 * Q[i * 3 + c] + Q[i * 3 + 3 + c]) / 4; }   // the file's strands have corners: a hair has none
    for (let i = 1; i < m - 1; i++) { let d = 0, a = 0, b = 0; for (let c = 0; c < 3; c++) { const u = at(i, c) - at(i - 1, c), v = at(i + 1, c) - at(i, c); d += u * v; a += u * u; b += v * v; } bend += Math.acos(clamp(d / (Math.sqrt(a * b) || 1), -1, 1)); }
    const k = s.few || Math.round(clamp(5 + bend * 4.2, 6, s.most || most)), P = new Float32Array(k * 3), K = s.col ? new Float32Array(k * 3) : null;                       // the more it bends, the more points: a wave is a curve then, a straight hair costs little
    const to = s.uneven ? 1 - s.uneven * Math.pow(r(), 1.4) : 1;                       // not all hairs end in one line
    for (let i = 0; i < k; i++) { const u = i / (k - 1) * (m - 1) * to, a = Math.min(m - 2, Math.floor(u)), f = u - a, f2 = f * f, f3 = f2 * f; for (let c = 0; c < 3; c++) { if (K) K[i * 3 + c] = s.col[a * 3 + c] * (1 - f) + s.col[a * 3 + 3 + c] * f; const p0 = at(a - 1, c), p1 = at(a, c), p2 = at(a + 1, c), p3 = at(a + 2, c); P[i * 3 + c] = 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (3 * p1 - p0 - 3 * p2 + p3) * f3); } }
    if (s.wave) {                                                                       // a loose strand bends softly to the side, more towards its end: it never hangs like a wire
      const x = P[0] - C[0], z = P[2] - C[2], l = Math.hypot(x, z) || 1, ph = r() * 6.3, turn = 3 + 2.5 * r(), e = (k - 1) * 3, big = s.wave * Math.min(1, (Math.hypot(P[e] - P[0], P[e + 1] - P[1], P[e + 2] - P[2]) / 1.4) ** 2), a = big * (0.5 + r()), lean = big * 1.6 * (r() - 0.35);
      for (let i = 1; i < k; i++) { const u = i / (k - 1), g = u * u * (3 - 2 * u), b = g * (a * (Math.sin(u * turn + ph) - Math.sin(ph)) + lean), out = g * a * 0.5 * (1 + Math.sin(u * turn * 0.8 + ph * 1.7)); P[i * 3] += -z / l * b + x / l * out; P[i * 3 + 2] += x / l * b + z / l * out; }
    }
    S.push({...s, P, K, k, seed: r()});
    for (let j = 0; j < (s.more || 0); j++) {                                         // more hairs beside it: they start a little apart and run together
      const ox = (r() - 0.5) * 2, oy = (r() - 0.5) * 2, oz = (r() - 0.5) * 2, l = (s.spread || 0.02) * (0.4 + 0.8 * r()) / (Math.hypot(ox, oy, oz) || 1), Q = P.slice(0, k * 3), ph = r() * 6.3, wob = 0.25 + 0.5 * r(), end = s.apart ? 0.55 + 0.4 * r() : 1;
      if (s.apart) for (let i = 1; i < k; i++) { const x = i * end, a = Math.min(k - 2, Math.floor(x)), f = x - a; for (let c = 0; c < 3; c++) Q[i * 3 + c] = P[a * 3 + c] * (1 - f) + P[a * 3 + 3 + c] * f; }   // (two loose hairs never run side by side: one is shorter, and they part)
      for (let i = 0; i < k; i++) { const u = i / (k - 1), g = l * (s.apart ? 0.2 + 2.4 * u * u : 0.55 + 0.45 * Math.cos(u * 2.4 + ph * 0.2) + wob * 0.35 * Math.sin(u * 7 + ph)); Q[i * 3] += ox * g; Q[i * 3 + 1] += oy * g; Q[i * 3 + 2] += oz * g; }
      S.push({...s, P: Q, K, k, seed: r()});
    }
  }
  for (let i = S.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)), x = S[i]; S[i] = S[j]; S[j] = x; }                                 // in any order: the first half of them is a thinner head of hair
  // how deep a hair lies under the others: a coarse count of hair along the way out
  const cell = 0.1, G = new Map(), key = (x, y, z) => (Math.floor(x / cell) + 4096) * 67108864 + (Math.floor(y / cell) + 4096) * 8192 + Math.floor(z / cell) + 4096;
  for (const s of S) for (let i = 0; i < s.k; i++) { const q = key(s.P[i * 3], s.P[i * 3 + 1], s.P[i * 3 + 2]); G.set(q, (G.get(q) || 0) + s.w * 100); }
  S = S.filter(s => {                                                                   // the light that reaches each point of it. A hair that lies under others all the way is never seen: it is left out
    const P = s.P, L = s.ao = new Float32Array(s.k); let top = 0;
    for (let i = 0; i < s.k; i++) {
      const u = i / (s.k - 1); if (s.fine || s.few) { L[i] = s.fine ? 0.85 : 0.5 + 0.5 * u; top = 1; continue; }
      const c = s.tail ? axis(u) : C, x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], ox = x - c[0], oy = y - c[1], oz = z - c[2], l = cell / (Math.hypot(ox, oy, oz) || 1); let d = 0; for (let j = 1; j < 5; j++) d += G.get(key(x + ox * l * j, y + oy * l * j, z + oz * l * j)) || 0;
      L[i] = 0.28 + 0.72 * Math.exp(-d * aoK); top = Math.max(top, L[i]);
    }
    return top > 0.42;
  });
  let nv = 0, ni = 0; for (const s of S) { nv += s.k * 2; ni += (s.k - 1) * 6; }
  const pos = new Float32Array(nv * 3), nor = new Int8Array(nv * 4), aOut = new Int8Array(nv * 4), aH = new Float32Array(nv * 4), aS = new Float32Array(nv * 3), aG = new Float32Array(nv), sI = new Uint8Array(nv * 4), sW = new Uint8Array(nv * 4), idx = new Uint32Array(ni), aCol = list.some(s => s.col) ? new Uint8Array(nv * 4) : null, cuts = new Uint32Array(33); let v = 0, t = 0, no = 0;
  for (const s of S) {
    no++; const P = s.P, k = s.k; let len = 0, arc = 0; for (let i = 1; i < k; i++) len += Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 1] - P[i * 3 - 2], P[i * 3 + 2] - P[i * 3 - 1]); const sl = Math.min(9000, Math.max(1, Math.floor(len * 1000)));
    for (let i = 0; i < k; i++) {
      const a = Math.max(0, i - 1), b = Math.min(k - 1, i + 1), u = i / (k - 1), x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; if (i) arc += Math.hypot(x - P[i * 3 - 3], y - P[i * 3 - 2], z - P[i * 3 - 1]);
      let tx = P[b * 3] - P[a * 3], ty = P[b * 3 + 1] - P[a * 3 + 1], tz = P[b * 3 + 2] - P[a * 3 + 2]; const tl = 127 / (Math.hypot(tx, ty, tz) || 1);
      const c = s.tail ? axis(u) : C, ox = x - c[0], oy = y - c[1], oz = z - c[2], ol = 1 / (Math.hypot(ox, oy, oz) || 1);
      const ao = s.ao[i], root = s.root || 0.06, taper = u < root ? (s.root ? 0.25 : 0.55) + (s.root ? 0.75 : 0.45) * u / root : u > 0.65 ? 1 + ((s.tw ?? s.w * 0.3) / s.w - 1) * Math.pow((u - 0.65) / 0.35, 1.3) : 1, W = s.at ? s.at(u) : head, inside = s.few ? 0 : 0.25 * (1 - sstep(0.55, 0.88, ao)) * (1 - sstep(0.72, 1, u));   // (0.25: it lies all inside the other hair)
      for (let side = -1; side <= 1; side += 2) {
        pos[v * 3] = x; pos[v * 3 + 1] = y; pos[v * 3 + 2] = z; nor[v * 4] = tx * tl; nor[v * 4 + 1] = ty * tl; nor[v * 4 + 2] = tz * tl; aOut[v * 4] = ox * ol * 127; aOut[v * 4 + 1] = oy * ol * 127; aOut[v * 4 + 2] = oz * ol * 127;
        aH[v * 4] = s.w * taper; aH[v * 4 + 1] = ao; aH[v * 4 + 2] = sl + Math.min(0.999, s.seed); aH[v * 4 + 3] = inside; aS[v * 3] = side; aS[v * 3 + 1] = u; aS[v * 3 + 2] = arc;
        for (let q = 0; q < 4; q++) { sI[v * 4 + q] = W[q * 2] || 0; sW[v * 4 + q] = Math.round((W[q * 2 + 1] || 0) * 255); } if (s.K) for (let q = 0; q < 3; q++) aCol[v * 4 + q] = Math.round(Math.sqrt(clamp(s.K[i * 3 + q], 0, 1)) * 255); v++;
      }
      if (i < k - 1) { const e = v - 2; idx[t++] = e; idx[t++] = e + 1; idx[t++] = e + 2; idx[t++] = e + 1; idx[t++] = e + 3; idx[t++] = e + 2; }
    }
    cuts.fill(t, Math.floor(no * 32 / S.length));
  }
  return {cuts, pos, nor, aOut, aH, aS, aG, sI, sW, aCol, idx, ng: 1, tris: ni / 3, strands: S.length};
}
// one head, one colour of hair: the strands keep their own light and dark, but much closer together, and share one hue, a little warmer than in the file
function evenHair(list) {
  const lum = (c, i) => 0.2126 * c[i] + 0.7152 * c[i + 1] + 0.0722 * c[i + 2], sum = [0, 0, 0], ends = [0, 0]; let n = 0;
  for (const {col} of list) { if (!col) continue; n++; ends[0] += lum(col, 0); ends[1] += lum(col, col.length - 3); for (let i = 0; i < col.length; i++) sum[i % 3] += col[i]; }
  if (!n) return; const L = lum(sum, 0) || 1, hue = sum.map(v => Math.max(0.05, 1 + 1.7 * (v / L - 1))); hue[2] = Math.max(hue[2], 0.36 * hue[0]); hue[1] = Math.min(hue[1], 0.36 * hue[0] + 0.47 * hue[2]);   // (a dark hair with hardly any blue is brown, not olive)
  for (const {col} of list) { if (!col) continue; const m = col.length / 3; for (let i = 0; i < m; i++) { const u = i / (m - 1), l = Math.max(1e-4, lum(col, i * 3)), mid = Math.max(1e-3, (ends[0] * (1 - u) + ends[1] * u) / n), k = 0.6 * mid * Math.pow(clamp(l / mid, 0.2, 4), 0.4); for (let c = 0; c < 3; c++) col[i * 3 + c] = k * (hue[c] * 0.8 + col[i * 3 + c] / l * 0.2); } }
}
// is a point on the skin of the head (nearer than 8 mm to one of its points)?
export function onHead(B, far = 0.08) {
  const c = 0.1, G = new Map(), key = (x, y, z) => (Math.floor(x / c) + 512) * 1048576 + (Math.floor(y / c) + 512) * 1024 + Math.floor(z / c) + 512, P = B.base;
  for (let i = 0; i < B.skin; i++) { if (B.part[i] !== 2) continue; const k = key(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]), g = G.get(k); if (g) g.push(i); else G.set(k, [i]); }
  return ([x, y, z]) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let d = -1; d < 2; d++) for (const i of G.get(key(x + a * c, y + b * c, z + d * c)) || []) if ((P[i * 3] - x) ** 2 + (P[i * 3 + 1] - y) ** 2 + (P[i * 3 + 2] - z) ** 2 < far * far) return true; return false; };
}
// does a strand hang across an ear? The ears are where the head is widest
export function overEar(B, H) {
  const P = B.base, ears = [1, -1].map(g => { let x = 0, k = 0; for (let i = 0; i < B.skin; i++) if (B.part[i] === 2 && P[i * 3] * g > x && P[i * 3 + 1] > H[1] - 0.2 && P[i * 3 + 1] < H[1] + 1.2) { x = P[i * 3] * g; k = i; } return [x * g, P[k * 3 + 1] - 0.08, P[k * 3 + 2]]; });
  return S => { for (let i = 0; i < S.length; i += 3) { const e = ears[S[i] > 0 ? 0 : 1]; if (Math.abs(S[i]) > 0.6 * Math.abs(e[0]) && Math.abs(S[i + 1] - e[1]) < 0.45 && Math.abs(S[i + 2] - e[2]) < 0.36) return true; } return false; };
}
// long hair does not begin in a line: along its front edge (no other root before it) short, fine hairs grow a little further into the skin
export function edgeHairs(list, C, each = 6, seed = 21) {
  const r = rnd(seed), cell = 0.08, G = new Map(), key = q => (Math.floor(q[0] / cell) + 512) * 1048576 + (Math.floor(q[1] / cell) + 512) * 1024 + Math.floor(q[2] / cell) + 512, out = [], unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, own = list.filter(s => !s.tail && !s.loose && !s.band && !s.little);
  for (const s of own) { const k = key(s.P), g = G.get(k); if (g) g.push(s.P); else G.set(k, [s.P]); }
  for (const s of own) {
    const P = s.P, m = P.length / 3, L = [0]; for (let i = 1; i < m; i++) L.push(L[i - 1] + Math.hypot(P[i * 3] - P[i * 3 - 3], P[i * 3 + 1] - P[i * 3 - 2], P[i * 3 + 2] - P[i * 3 - 1])); if (L[m - 1] < 0.5) continue;
    const at = x => { let i = 0; while (i < m - 2 && L[i + 1] < x) i++; const f = clamp((x - L[i]) / (L[i + 1] - L[i] || 1), 0, 1); return [i, f, [0, 1, 2].map(c => P[i * 3 + c] * (1 - f) + P[i * 3 + 3 + c] * f)]; };
    const p = [P[0], P[1], P[2]], n = unit(p.map((v, c) => v - C[c])), e = at(0.25)[2].map((v, c) => v - p[c]), en = e[0] * n[0] + e[1] * n[1] + e[2] * n[2], d = unit(e.map((v, c) => v - n[c] * en)), side = [n[1] * d[2] - n[2] * d[1], n[2] * d[0] - n[0] * d[2], n[0] * d[1] - n[1] * d[0]];
    const q = p.map((v, c) => v - d[c] * 0.1); let near = 0; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) for (const o of G.get(key([q[0] + a * cell, q[1] + b * cell, q[2] + c * cell])) || []) if ((o[0] - q[0]) ** 2 + (o[1] - q[1]) ** 2 + (o[2] - q[2]) ** 2 < 0.0049) near++;
    if (near > 1) continue;
    for (let j = 0; j < each; j++) {
      const back = 0.1 * r() ** 2.2, off = (r() - 0.5) * 0.2, len = 0.12 + 0.36 * r(), lift = 0.004 + 0.018 * r(), light = 1.1 + 0.6 * r(), Q = new Float32Array(18), K = s.col ? new Float32Array(18) : null;
      for (let i = 0; i < 6; i++) {
        const u = i / 5, x = len * u - back, [a, f, o] = x > 0 ? at(x) : [0, 0, p.map((v, c) => v + d[c] * x - n[c] * x * x * 0.6)];
        for (let c = 0; c < 3; c++) { Q[i * 3 + c] = o[c] + side[c] * off * (1 - 0.5 * u) + n[c] * lift * Math.sin(u * 2.4); if (K) K[i * 3 + c] = (s.col[a * 3 + c] * (1 - f) + s.col[a * 3 + 3 + c] * f) * light * (1.9 - 0.9 * u); }
      }
      out.push({P: Q, col: K, fine: true});
    }
  }
  return out;
}
// raw: [{name, P (metres), C (colours 0..1) or null, idx}] -> {hair, brows, lashes} (ribbons); it also puts the tail's three bones in their places.
// Hair cut short, a beard and stubble stand so close that from afar only their shade is seen: shade (0..1 a point of the skin), in the colour dark
export function hairOf(raw, B) {
  const ix = Object.fromEntries(B.bones.map((n, i) => [n, i])), J = B.bodies[B.who].joint, H = J[ix.head], C = [0, H[1] + 0.75, H[2] + 0.1], kinds = {hair: [], brows: [], lashes: [], beard: []}, tailS = [], lies = onHead(B), over = overEar(B, H);
  const long = s => { let l = 0; const P = s.P; for (let i = 3; i < P.length; i += 3) l += Math.hypot(P[i] - P[i - 3], P[i + 1] - P[i - 2], P[i + 2] - P[i - 1]); return l; };
  for (const m of raw) {
    const S = strandsOf(m.idx, m.P.length / 3), fuzz = /brow/i.test(m.name) && S.length > 4000;   // (stubble all over the head goes by the name of "brows" too)
    for (let l of S) {
      const p = i => [m.P[i * 3] * DM, m.P[i * 3 + 1] * DM, m.P[i * 3 + 2] * DM], a = p(l[0]), b = p(l[l.length - 1]), short = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) < 0.6;
      const kind = short && /lash/i.test(m.name) ? 'lashes' : short && (fuzz || /beard/i.test(m.name)) ? 'beard' : short && /brow/i.test(m.name) ? 'brows' : 'hair';           // (a file can call a long loose strand "brows")
      // hair that is combed up lies on the head with its lower end too: there it grows. A strand that hangs grows at its upper end
      const flat = kind === 'hair' && !short && Math.max(a[1], b[1]) > H[1] + 1.2 && lies(a[1] < b[1] ? a : b); if (kind === 'hair' && (flat ? b[1] < a[1] : b[1] > a[1] + 0.8)) l = l.slice().reverse();
      const q = p(l[0]), e = p(l[l.length - 1]), s = {fuzz, P: Float32Array.from(l.flatMap(p)), col: m.C ? Float32Array.from(l.flatMap(i => [m.C[i * 3], m.C[i * 3 + 1], m.C[i * 3 + 2]])) : null};
      if (kind === 'hair') { const down = q[1] - e[1]; s.tail = !flat && down > 1.6 && q[2] < H[2] - 0.35 && e[2] < H[2] - 0.55; s.loose = !flat && !s.tail && down > 0.15 && e[1] < H[1] + 0.7; if (s.tail) tailS.push(s); }
      if (kind === 'hair' && s.loose && (q[1] < J[ix.eye_l][1] - 0.4 || over(s.P))) continue;                                // (most of the file's loose strands hang right across the ears, like dark lines: only the ones before the ears stay)
      if (kind === 'hair' && !flat && !short && /brow/i.test(m.name) && e[2] < H[2] - 0.25) continue;                         // (behind the ears such a strand is only a dark line over the tied hair)
      if (kind === 'hair' && !s.tail && !s.loose && hooked(s.P)) { if (q[2] < H[2] - 0.35 && long(s) > 1) s.band = true; else continue; }   // (a few strands of the file turn back on themselves: they stand out as loops. Behind the head it is the lock that is wound round the tail)
      s.little = kind === 'hair' && short;
      kinds[kind].push(s);
    }
  }
  evenHair(kinds.hair);
  // the tail: its middle line from all its strands, three bones along it
  const mid = u => { const o = [0, 0, 0]; for (const s of tailS) { const m = s.P.length / 3, x = u * (m - 1), a = Math.min(m - 2, Math.floor(x)), f = x - a; for (let c = 0; c < 3; c++) o[c] += s.P[a * 3 + c] * (1 - f) + s.P[a * 3 + 3 + c] * f; } return o.map(v => v / (tailS.length || 1)); };
  const line = Array.from({length: 11}, (_, i) => mid(i / 10)), axis = u => { const x = clamp(u, 0, 1) * 10, a = Math.min(9, Math.floor(x)), f = x - a; return line[a].map((v, c) => v + (line[a + 1][c] - v) * f); };
  if (tailS.length > 20) [0.12, 0.42, 0.7].forEach((u, i) => { J[ix['tail_0' + (i + 1)]] = axis(u); }); else for (const i of [1, 2, 3]) J[ix['tail_0' + i]] = H.slice();
  const h = ix.head, T = [1, 2, 3].map(i => ix['tail_0' + i]), tail = u => { const a = sstep(0.05, 0.25, u), b = sstep(0.3, 0.55, u), c = sstep(0.6, 0.85, u); return [h, 1 - a, T[0], a * (1 - b), T[1], b * (1 - c), T[2], c]; };
  const o = {C, head: [h, 1], axis}, loose = u => { const a = 0.4 * sstep(0.15, 1, u); return [h, 1 - a, T[0], a]; };                   // a loose strand moves a little with the tail
  const cut = kinds.hair.length > 0 && kinds.hair.reduce((s, x) => s + long(x), 0) / kinds.hair.length < 0.35;
  let shade = null, dark = null;
  if (!cut && kinds.hair.length) {                                                    // long hair: the skin between the roots is in its shade, so the hairline is soft and no bare skin shows between strands
    const own = kinds.hair.filter(s => s.col); dark = [0, 1, 2].map(c => own.reduce((a, s) => a + s.col[c], 0) / (own.length || 1) * 0.55 || 0.01); kinds.hair.push(...edgeHairs(kinds.hair, C)); shade = shadeOf(kinds.hair.map(s => ({at: s.P, len: s.fine ? 0 : 0.24})), B);
  }
  if (cut || kinds.beard.length) {
    const own = kinds.hair.filter(s => s.col), end = k => [0, 1, 2].map(c => own.reduce((a, s) => a + s.col[(k ? s.col.length - 3 : 0) + c], 0) / (own.length || 1) || 0.01), a = end(0), b = end(1); dark = a.map((v, c) => (v + b[c]) / 2);
    shade = shadeOf([...(cut ? kinds.hair : []), ...kinds.beard].map(s => ({at: s.P, len: Math.min(0.2, long(s))})), B);
    for (const s of kinds.beard) { s.col ||= Float32Array.from([...a, ...b]); if (s.col.length !== s.P.length) { const m = s.P.length / 3; s.col = Float32Array.from({length: m * 3}, (_, i) => a[i % 3] + (b[i % 3] - a[i % 3]) * Math.floor(i / 3) / (m - 1)); } Object.assign(s, s.fuzz ? {w: 0.0022, tw: 0.0009, few: 3} : {w: 0.0026, tw: 0.001, few: 3}); }
    let k = 0; kinds.beard = kinds.beard.filter(s => !s.fuzz || k++ % 2 === 0);       // half of the stubble: the shade does the rest
  }
  for (const s of kinds.hair) Object.assign(s, cut ? {w: 0.0055, tw: 0.002, few: 4} : s.tail ? {w: 0.0076, tw: 0.0023, more: 2, spread: 0.075, uneven: 0.3, at: tail, soft: 1, root: 0.05} : s.fine ? {w: 0.002, tw: 0.0006, few: 6} : s.loose ? {w: 0.003, tw: 0.0008, more: 1, spread: 0.05, apart: true, uneven: 0.6, wave: 0.075, at: loose, soft: 3, root: 0.1} : s.little ? {w: 0.0028, tw: 0.0007, soft: 2, root: 0.14} : s.band ? {w: 0.0076, tw: 0.0034, more: 5, spread: 0.07, soft: 1, most: 34} : {w: 0.0064, tw: 0.0038, more: 2, spread: 0.05, soft: 3, root: 0.14});
  for (const s of kinds.brows) Object.assign(s, {w: 0.0042, tw: 0.0012, more: 2, spread: 0.012}); for (const s of kinds.lashes) Object.assign(s, {w: 0.0034, tw: 0.0008});
  if (B.lidMost) for (const s of kinds.lashes) {                                      // the upper lashes go with their lid
    const e = s.P[0] > 0 ? 0 : 1, E = B.bodies[B.who].eye[e], m = s.P.length - 3, far = o => Math.hypot(s.P[o] - E[0], s.P[o + 1] - E[1], s.P[o + 2] - E[2]), o = far(m) < far(0) ? m : 0, k = clamp(lidTurn(B.lids[e], E, s.P[o], s.P[o + 1], s.P[o + 2]) / B.lidMost, 0, 1);
    if (k > 0.02) { let low = 1e9; for (let i = 1; i < s.P.length; i += 3) low = Math.min(low, s.P[i]); const up = s.P[o + 1] - low; for (let i = 1; i < s.P.length; i += 3) s.P[i] += up; s.at = () => [ix['lid_' + 'lr'[e]], k, h, 1 - k]; }   // (in the file they first bend down before the eye: here that bend is in the lid)
    else Object.assign(s, {w: 0.0021, tw: 0.0006});   // (the lower ones are finer)
  }
  return {shade, dark, hair: ribbons([...kinds.hair, ...kinds.beard], o), brows: kinds.brows.length ? ribbons(kinds.brows, {...o, seed: 3, aoK: 0}) : null, lashes: kinds.lashes.length ? ribbons(kinds.lashes, {...o, seed: 5, aoK: 0}) : null, C,
    count: {hair: kinds.hair.length, beard: kinds.beard.length, tail: tailS.length, brows: kinds.brows.length, lashes: kinds.lashes.length}};
}

// The colour picture of Jason's upper body is not laid out like the model and its other pictures: each arm has its own half (his left shoulder has a
// tattoo), and the chest and back are one strip beside them. The model's file does not say where its points lie in it, so this was measured once, from
// the outlines, joints and creases that both layouts show. Lines through [place on the model, place in that picture]:
const LAID = {
  arm: [[0, 0], [0.061, 0.0075], [0.1025, 0.0205], [0.145, 0.031], [0.302, 0.1], [0.64, 0.284], [0.9, 0.441], [0.985, 0.4985]],   // fingertips, finger joints, wrist, elbow, shoulder
  thumb: [[0.057, 0.0187], [0.145, 0.034], [0.176, 0.0446]],
  round: [[0, 0], [0.1238, 0.1115], [0.2, 0.193], [0.3, 0.31], [0.5, 0.5]],           // from the middle of the chest round to the spine
  high: [[0.42, 0.4135], [0.5, 0.504], [0.607, 0.605], [0.6745, 0.6614], [0.8844, 0.8625], [0.992, 0.9665]],   // from the shoulders down to the belt
  // near the shoulders the strip is drawn a little askew: how far to the side there, by the place round the body, for his left and his right half
  left: [[0, 0.0041], [0.15, 0.0041], [0.4336, -0.0146], [0.5, -0.0066]], right: [[0, 0.0041], [0.15, 0.0041], [0.4336, 0.0014], [0.5, -0.0066]],
};
const through = (K, x) => { let i = 0; while (i < K.length - 2 && x > K[i + 1][0]) i++; const [a, b] = [K[i], K[i + 1]]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); };
export function laidOut(u, v, left) {
  if (v < 0.415) return [clamp(through(v > 0.173 && v < 0.265 && u < 0.176 ? LAID.thumb : LAID.arm, u), 0.002, 0.4975) + (left ? 0.5 : 0), 0.0154 + 0.955 * v];
  const d = u - 0.5, a = Math.abs(d); return [0.2815 + Math.sign(d) * through(LAID.round, a) + through(d > 0 ? LAID.left : LAID.right, a) * sstep(0.7, 0.45, v), through(LAID.high, v)];
}

// how much of the skin at each point lies under short hair: roots: [{at: its points, first the root, len (dm)}]
function shadeOf(roots, B) {
  const C = 0.08, G = new Map(), key = (a, b, c) => (a + 512) * 1048576 + (b + 512) * 1024 + c + 512, out = new Float32Array(B.nb), P = B.base, R = 0.1, s2 = 2 * (R / 2) ** 2;
  for (const {at, len} of roots) { const k = key(Math.floor(at[0] / C), Math.floor(at[1] / C), Math.floor(at[2] / C)), g = G.get(k); if (g) g.push(at[0], at[1], at[2], len); else G.set(k, [at[0], at[1], at[2], len]); }
  for (let i = 0; i < B.skin; i++) {
    if (B.rep[i] !== i) continue; const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], a = Math.floor(x / C), b = Math.floor(y / C), c = Math.floor(z / C); let sum = 0;
    for (let u = -2; u < 3; u++) for (let v = -2; v < 3; v++) for (let w = -2; w < 3; w++) { const g = G.get(key(a + u, b + v, c + w)); if (g) for (let j = 0; j < g.length; j += 4) sum += g[j + 3] * Math.exp(-((g[j] - x) ** 2 + (g[j + 1] - y) ** 2 + (g[j + 2] - z) ** 2) / s2); }
    out[i] = 1 - Math.exp(-sum / (Math.PI * s2) * 0.0025);                             // len a square decimetre: about 750 for hair of 15 mm, 300 for a short beard
  }
  for (let i = 0; i < B.skin; i++) if (B.rep[i] !== i) out[i] = out[B.rep[i]];
  return out;
}

// ------------------------------------------------------------------------------------------------ the body, as the page's figure needs it
export const PARTS = ['upper', 'lower', 'head', 'eyes', 'teeth'], REGIONS = ['back', 'belly', 'butt', 'calf', 'chest', 'forearm', 'hip', 'neck', 'obliques', 'shoulder', 'thigh', 'upper arm'];
// which part of the body a mesh of the base file is, by the bones that hold its points
export function partOf(m) {
  const on = new Map(); let sum = 0; for (let k = 0; k < m.w.length; k++) if (m.w[k]) { const n = m.joints[m.bone[k]]; on.set(n, (on.get(n) || 0) + m.w[k]); sum += m.w[k]; }
  const share = t => { let s = 0; for (const [n, w] of on) if (t.test(n)) s += w; return s / (sum || 1); };
  if (share(/Eyeball|Iris|Pupil/) > 0.5) return 'eyes'; if (share(/_(Thigh|Calf|Foot|Toe|Knee)/) > 0.2) return 'lower'; if (share(/_(Hand|Finger|Forearm)/) > 0.2) return 'upper';
  return share(/Teeth|Tongue/) > 0.5 ? 'teeth' : 'head';
}
// raw: {rig, body: [{kind, ...mesh}], wear: [{slot, rig, meshes}], shapes: {thin, heavy, regular, muscle}, sides (moves.js has them)}; out: the data for stage.js (arrays only)
export function bodyOf(who, raw, o = {}) {
  const names = JOINTS.map(j => j.name), nb = names.length, ix = Object.fromEntries(names.map((n, i) => [n, i])), rig = raw.rig, W0 = world(rig), now = () => globalThis.performance?.now() ?? 0, time = {}; let clock = now();
  const lap = k => { const t = now(); time[k] = Math.round((time[k] || 0) + t - clock); clock = t; };
  const J = []; JOINTS.forEach((j, i) => { const m = W0.get(j.rig); J[i] = m ? [m[12] * DM, m[13] * DM, m[14] * DM] : J[ix[j.up]].slice(); });
  const list = raw.sides || sides, bony = list.filter(s => s.to || s.pose), Ws = bony.map(s => world(rig, posed(rig, s, raw.shapes, W0, who)));   // the sides of the sliders that move bones
  const part = m => {
    const {p, n} = skinned(m, W0), bare = {...m, N: null}, layer = Object.entries(raw.layers || {}).find(([k]) => String(m.name).startsWith(k))?.[1], hide = masks(raw.hides, layer), hid = new Float32Array(m.n); if (m.area) for (let i = 0; i < m.n; i++) hid[i] = hide[m.area[i]];
    const F = Ws.map(W => { const q = skinned(bare, W).p; for (let i = 0; i < q.length; i++) q[i] -= p[i]; return q; }), tri = faced(p, n, m.kind === 'head' ? partLips(p, n, m.tri, m.n, J[ix.eye_l]) : m.tri);
    return {kind: m.kind, hid, mat: m.mat, P: p, N: n, uv: m.uv, tri, all: collapse(m, rig, names), F}; };
  const parts = raw.body.map(part), skins = ['upper', 'lower', 'head'].map(k => parts.find(p => p.kind === k)), rest = parts.filter(p => p.kind === 'eyes');       // (the mouth stays shut: no teeth needed)
  if (skins.some(p => !p)) throw new Error('body');
  lap('skinned');
  // the skin: one closed surface, finer where it was coarse, with soft edges between the areas the sliders move
  const long = o.long ?? 0.15, low = J[ix.thigh_l][1], high = J[ix.upperarm_l][1], front = (x, y, z) => Math.abs(x) < 0.95 && z > 0.3 && y > low && y < low + 0.68 * (high - low);   // (the lines of the belly's muscles are narrow)
  let S = refine(join(skins), long), rep, nbh; const knit = () => { rep = weld(S.P, S.n); nbh = neighbours(S.tri, rep, S.n, S.P); even(S.P, 3, rep); even(S.N, 3, rep); even(S.all, nb, rep); }; knit();
  S.F = S.F.map(f => smooth(even(f, 3, rep), 3, rep, nbh, o.rounds ?? 14)); S.all = smooth(S.all, nb, rep, nbh, 2);   // (before the front is made finer: there the same number of rounds would even out much less)
  const fine = o.fine ?? 2; for (let k = 0; k < fine; k++) S = refine(S, (x, y, z) => front(x, y, z) ? long * 0.5 : 1e9); if (fine) { knit(); S.F = S.F.map(f => smooth(even(f, 3, rep), 3, rep, nbh, 3)); }
  for (let i = 0; i < S.n; i++) { const l = 1 / (Math.hypot(S.N[i * 3], S.N[i * 3 + 1], S.N[i * 3 + 2]) || 1); S.N[i * 3] *= l; S.N[i * 3 + 1] *= l; S.N[i * 3 + 2] *= l; }
  const plain = unit(smooth(normalsOf(S.P, S.tri, rep, S.n), 3, rep, nbh, 6)), place = places({...S, rep}, plain, J, ix), area = smooth(even(Float32Array.from(regions({nb: S.n, nor: plain, base: S.P}, S.all, nb, ix, J)), 12, rep), 12, rep, nbh, o.blend ?? 16);
  list.forEach(s => { const b = bony.indexOf(s); if (b >= 0 && s.near) within(S.F[b], area, s.part, s.near); });
  S.F = list.map(s => { const b = bony.indexOf(s), h = field(s, place, who), g = h && smooth(even(h, 3, rep), 3, rep, nbh, s.spots ? 2 : 6), f = b < 0 ? g : S.F[b], much = own(s.gain, who) ?? 1; if (b >= 0 && g) for (let k = 0; k < f.length; k++) f[k] += g[k]; if (much !== 1) for (let k = 0; k < f.length; k++) f[k] *= much; return f; });
  S.F.push(ribs(S, ix, J));                                                          // breathing: moves the clothes as it moves the skin, so it is carried over like a slider
  lap('refined');
  // clothes: they take the skin's own moves and bones from where they lie, so they follow without holes
  const NB = new Set(['thigh_l', 'thigh_r', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'belly', 'butt_l', 'butt_r', 'breast_l', 'breast_r', 'calf_l', 'calf_r', 'clavicle_l', 'clavicle_r', 'neck_01'].map(n => ix[n]));
  const near = []; for (let i = 0; i < S.n; i++) { let b = 0; for (let j = 1; j < nb; j++) if (S.all[i * nb + j] > S.all[i * nb + b]) b = j; if (NB.has(b)) near.push(i); }
  const wear = [], covered = new Uint8Array(S.n), gone = new Uint8Array(S.n), leg = new Int8Array(S.n); for (const i of near) { const l = S.all[i * nb + ix.thigh_l] + S.all[i * nb + ix.calf_l], r = S.all[i * nb + ix.thigh_r] + S.all[i * nb + ix.calf_r]; leg[i] = l > 0.3 ? 1 : r > 0.3 ? -1 : 0; }
  for (const g of raw.wear || []) {
    const {rig: R, to} = onto(g.rig, rig), W = world(R);
    const c = refine(join(g.meshes.map(m => { const {p, n} = skinned(m, W, to); return {P: p, N: n, uv: m.uv, all: new Float32Array(m.n * nb), F: [], tri: faced(p, n, open(p, m.uv, m.tri))}; })), o.long ?? 0.15);   // (a garment can be cut into pieces: they are worked on as one, so no gap opens between them)
    const cr = weld(c.P, c.n), cn = neighbours(c.tri, cr, c.n, c.P), layer = sheets(c, S.P, S.N, near, leg), on = lieOn(c.P, layer.look, c.n, S.P, S.N, near, 8, 0.14, leg); if (g.close) snug(c, on, S, cr, cn); hems(c, on, S);
    c.all = smooth(even(carry(on, S.all, nb, c.n), nb, cr), nb, cr, cn, 4); c.F = S.F.map(f => { const g = carry(on, f, 3, c.n); return g.some(v => v) ? smooth(even(g, 3, cr), 3, cr, cn, 10) : null; });   // (null: this slider does not reach the garment)
    lined(c, layer, nb, cr);
    wear.push({...c, kind: 'wear', slot: g.slot, mats: g.meshes.map(m => m.mat), rep: cr, nbh: cn, use: Array.from({length: c.n}, (_, i) => i).filter(i => !layer.flag[i])});
  }
  // where the cloth lies tighter than the skin (a top holds the chest), the skin gives way: as far as it must under the cloth, and softly less beside it
  const gap = clothAt(wear); let far = new Float32Array(S.n); for (const i of near) { const g = gap(S.P[i * 3], S.P[i * 3 + 1], S.P[i * 3 + 2], S.N[i * 3], S.N[i * 3 + 1], S.N[i * 3 + 2], -0.45, 0.3); if (g !== null) { covered[i] = 1; far[i] = Math.max(0, (o.press ?? 0.035) - g); } }
  // skin the game itself hides under these clothes: only where cloth lies over it (at an open neck it is seen here, from closer and from above)
  for (let i = 0; i < S.n; i++) if (S.hid[i] > 0.99 && (covered[i] || gap(S.P[i * 3], S.P[i * 3 + 1], S.P[i * 3 + 2], S.N[i * 3], S.N[i * 3 + 1], S.N[i * 3 + 2], -0.45, 0.6) !== null)) covered[i] = gone[i] = 1;
  lap('clothes');
  for (let i = 0; i < S.n; i++) if (covered[i]) covered[rep[i]] = 1; for (let i = 0; i < S.n; i++) far[rep[i]] = Math.max(far[rep[i]], far[i]);
  const need = far.slice(); for (let k = 0; k < 12; k++) { far = smooth(far, 1, rep, nbh, 1); for (let i = 0; i < S.n; i++) far[i] = Math.max(far[i], need[rep[i]]); }
  for (let i = 0; i < S.n; i++) for (let c = 0; c < 3; c++) S.P[i * 3 + c] -= S.N[i * 3 + c] * far[i];
  const at = Array.from({length: S.n}, (_, i) => i).filter(i => rep[i] === i && covered[i]); for (const g of wear) under(S, S.F, g, at, g.use, rep, nbh);
  // skin deep under clothes is not drawn at all
  const deep = shrink(covered, rep, nbh, 3), away = shrink(gone, rep, nbh, 1); for (let i = 0; i < S.n; i++) if (away[i]) deep[i] = 1;
  // everything in one set of arrays; one group of triangles for each material
  const all = [S, ...rest.map(p => ({...p, n: p.P.length / 3, tri: Uint32Array.from(p.tri)})), ...wear], n = all.reduce((s, p) => s + p.n, 0), groups = [], tri = [], body = [];
  const base = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), mass = new Float32Array(n * nb), F = S.F.map(() => []), kind = new Uint8Array(n); let a = 0;
  const group = (name, from, x) => { if (tri.length > from) groups.push({start: from, count: tri.length - from, name, ...x}); };
  all.forEach((p, k) => {                                                             // (no slider and no breath moves the eyes)
    base.set(p.P, a * 3); nor.set(p.N, a * 3); uv.set(p.uv, a * 2); mass.set(p.all, a * nb); if (k === 0 || p.kind === 'wear') p.F.forEach((f, i) => { if (f) F[i].push([f, a]); }); kind.fill(k === 0 ? 0 : p.kind === 'wear' ? 2 : 1, a, a + p.n);
    if (k === 0) skins.forEach((s, q) => { const from = tri.length; for (let t = 0; t < S.tri.length; t += 3) { if (S.of[t / 3] !== q) continue; const x = S.tri[t], y = S.tri[t + 1], z = S.tri[t + 2]; body.push(x, y, z); if (!(deep[x] && deep[y] && deep[z])) tri.push(x, y, z); } group(s.kind, from, {mat: s.mat}); });
    else if (p.kind === 'wear') for (const mat of new Set(p.mats)) { const from = tri.length; for (let t = 0; t < p.tri.length; t++) if (p.mats[p.of[Math.floor(t / 3)]] === mat) tri.push(p.tri[t] + a); group(p.slot, from, {mat, wear: true}); }
    else { const from = tri.length; for (let t = 0; t < p.tri.length; t++) tri.push(p.tri[t] + a); group(p.kind, from, {mat: p.mat}); }
    a += p.n;
  });
  const {bone, w} = topFour(mass, n, nb), seen = new Uint8Array(n); for (const i of tri) seen[i] = 1;
  lap('joined');
  const drawn = new Uint8Array(S.n), piece = new Uint8Array(S.n).fill(255); for (let t = 0; t < S.tri.length; t++) piece[S.tri[t]] = S.of[Math.floor(t / 3)]; for (const i of tri) if (i < S.n) drawn[i] = 1;
  const T = Uint32Array.from(tri), full = weld(base, n), ao = openness(base, nor, n, T, full, o.open); let q = S.n + rest.reduce((s, p) => s + p.P.length / 3, 0);
  for (const p of wear) { const A = smooth(ao.slice(q, q + p.n), 1, p.rep, p.nbh, 4); for (let i = 0; i < p.n; i++) ao[q + i] = Math.max(0.3, A[i]); q += p.n; }   // (cloth is lit softly: no black folds)
  lap('light');
  const B = {live: true, who, nb: n, bones: names, parent: JOINTS.map(j => j.up ? ix[j.up] : -1), order: names.map((_, i) => i), base, nor, uv, tri: T, body: Uint32Array.from(body), groups, bone, bonew: w, rep: full, seen, drawn, part: piece, kind, ao, breath: new Float32Array(n * 3), skin: S.n, time}, shape = {};
  for (const [f, at] of F.pop()) B.breath.set(f, at * 3); list.forEach((s, i) => { (shape[s.name] ||= [null, null])[s.end] = sparse(F[i]); });   // a slider's first shape is for above 0, the second (or none) for below
  const eyes = parts.find(p => p.kind === 'eyes'), eye = ['l', 'r'].map((s, k) => { const c = J[ix['eye_' + s]]; let r = 0; if (eyes) for (let i = 0; i < eyes.P.length; i += 3) if ((eyes.P[i] > 0) === !k) r = Math.max(r, eyes.P[i + 2] - c[2]); return [...c, r || 0.12]; });
  B.bodies = {[who]: {joint: J, eye, region: REGIONS, dot: {}, mark: marks(B, J, ix), shape}};
  B.lids = lidsOf(base, S.tri.filter((_, i) => S.of[Math.floor(i / 3)] === 2), eye); B.lid = new Float32Array(n); B.lidMost = 0;
  for (let i = 0; i < S.n; i++) if (piece[i] === 2) { const k = base[i * 3] > 0 ? 0 : 1; B.lid[i] = lidTurn(B.lids[k], eye[k], base[i * 3], base[i * 3 + 1], base[i * 3 + 2]); B.lidMost = Math.max(B.lidMost, B.lid[i]); }
  B.region = regions(B, mass, nb, ix, J);
  B.quad = new Uint32Array(body.length / 3 * 4); for (let t = 0, q = 0; t < body.length; t += 3, q += 4) { B.quad[q] = body[t]; B.quad[q + 1] = body[t + 1]; B.quad[q + 2] = B.quad[q + 3] = body[t + 2]; }   // the whole skin, for the tape
  lap('marks');
  return B;
}
// a slider's move stays with its own part of the body: whole there, less on the parts beside it (near), next to nothing elsewhere; area: the 12 parts a point
export function within(F, area, part, near, rest = 0.1) {
  const keep = REGIONS.map(r => r === part ? 1 : near[r] ?? rest);
  for (let i = 0, n = F.length / 3; i < n; i++) { let a = 0, b = 0; for (let r = 0; r < 12; r++) { const v = area[i * 12 + r]; a += v * keep[r]; b += v; } const k = (a + rest * Math.max(0, 160 - b)) / Math.max(160, b); F[i * 3] *= k; F[i * 3 + 1] *= k; F[i * 3 + 2] *= k; }
  return F;
}
// a breath: the ribs go out from the middle of the body and up a little, the arms not (dm at a full breath = the length)
function ribs(S, ix, J) {
  const F = new Float32Array(S.n * 3), T = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'belly', 'breast_l', 'breast_r', 'clavicle_l', 'clavicle_r'].map(k => ix[k]), mid = J[ix.spine_03];
  for (let i = 0; i < S.n; i++) {
    const y = S.P[i * 3 + 1], h = clamp(1 - Math.abs(y - mid[1] - 0.2) / 2.3, 0, 1); if (!h) continue; let t = 0; for (const j of T) t += S.all[i * S.nb + j];
    const x = S.P[i * 3], z = S.P[i * 3 + 2] - mid[2] - 0.2, l = Math.hypot(x, z) || 1, k = t * Math.pow(h, 0.7); F[i * 3] = x / l * k; F[i * 3 + 1] = 0.25 * k; F[i * 3 + 2] = z / l * k;
  }
  return F;
}
// fields ([[3 numbers a point, the number of its first point]]) as the points they move and by how much
function sparse(list) {
  const i = [], d = []; for (const [F, at] of list) for (let k = 0; k < F.length; k += 3) if (F[k] ** 2 + F[k + 1] ** 2 + F[k + 2] ** 2 > 1.6e-5) { i.push(at + k / 3); d.push(F[k], F[k + 1], F[k + 2]); }
  return {i: Uint32Array.from(i), d: Float32Array.from(d)};
}
const unit = N => { for (let i = 0; i < N.length; i += 3) { const l = 1 / (Math.hypot(N[i], N[i + 1], N[i + 2]) || 1); N[i] *= l; N[i + 1] *= l; N[i + 2] *= l; } return N; };
// heights the page's views and the tape need: floor, top of the head, waist (the narrowest place), hips (the widest), chest
function marks(B, J, ix) {
  const P = B.base, n = B.skin, trunk = new Set(['pelvis', 'spine_01', 'spine_02', 'spine_03', 'belly', 'butt_l', 'butt_r', 'thigh_l', 'thigh_r'].map(k => ix[k])), chest = new Set([ix.breast_l, ix.spine_03]);
  let floor = 1e9, head = -1e9, tip = null; const half = new Map(), H = 0.1;
  for (let i = 0; i < n; i++) {
    const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], b = B.bone[i * 4]; if (y < floor) floor = y; if (y > head) head = y;
    if (trunk.has(b)) { const k = Math.round(y / H); half.set(k, Math.max(half.get(k) || 0, Math.abs(x))); }
    if (chest.has(b) && x > 0.3 && y < J[ix.upperarm_l][1] - 0.5 && (!tip || z > tip[2])) tip = [x, y, z];
  }
  const at = y => { const k = Math.round(y / H); return ((half.get(k - 1) || 9) + (half.get(k) || 9) + (half.get(k + 1) || 9)) / 3; }, lo = J[ix.spine_01][1] + 0.3, hi = J[ix.spine_03][1] + 0.2; let waist = lo, hipy = J[ix.thigh_l][1];
  for (let y = lo; y < hi; y += H) if (at(y) < at(waist)) waist = y;
  for (let y = J[ix.thigh_l][1] - 0.6; y < waist - 0.4; y += H) if (at(y) < 8 && at(y) > at(hipy)) hipy = y;
  return {floor, head, waist, hipy, tip: tip || [0.7, J[ix.spine_03][1], 1], under: (tip ? tip[1] : J[ix.spine_03][1]) - 0.7};
}
// how much each point belongs to the parts the page names (12 a point): from the bones, and which way the skin looks there
function regions(B, mass, nb, ix, J) {
  const R = new Uint8Array(B.nb * 12), at = Object.fromEntries(REGIONS.map((r, i) => [r, i])), N = B.nor, P = B.base, hips = J[ix.thigh_l][1], up = J[ix.upperarm_l], mid = y => J[ix.thigh_l][2] + (up[2] - J[ix.thigh_l][2]) * clamp((y - hips) / (up[1] - hips), 0, 1);
  const arm = ['l', 'r'].map(s => { const a = J[ix['upperarm_' + s]], b = J[ix['lowerarm_' + s]], d = b.map((v, c) => v - a[c]); return {a, d, l: d.reduce((q, v) => q + v * v, 0)}; });
  for (let i = 0; i < B.nb; i++) {
    // (what looks down or up, like the underside of the chest, and folds like the navel are front or back by where they lie)
    const out = P[i * 3 + 2] - mid(P[i * 3 + 1]), lean = clamp(out / 0.6, -1, 1) * Math.abs(N[i * 3 + 1]), m = k => mass[i * nb + ix[k]], two = k => m(k + '_l') + m(k + '_r'), front = clamp(sstep(-0.35, 0.45, N[i * 3 + 2] + lean), sstep(0.75, 0.95, out), 1 - sstep(0.75, 0.95, -out)), side = sstep(0.55, 0.85, Math.abs(N[i * 3])), flank = sstep(0.3, 0.65, Math.abs(N[i * 3])), y = P[i * 3 + 1], put = (r, v) => { R[i * 12 + at[r]] = Math.max(R[i * 12 + at[r]], Math.round(clamp(v, 0, 1) * 255)); };
    const A = arm[P[i * 3] > 0 ? 0 : 1], along = [0, 1, 2].reduce((q, c) => q + (P[i * 3 + c] - A.a[c]) * A.d[c], 0) / A.l, round = two('upperarm') * sstep(0.42, 0.2, along), under = sstep(A.a[1] - 0.35, A.a[1] - 1, y), clav = two('clavicle') * 1.1;   // (the round top of the arm is the shoulder; below the armpit come the chest and the back)
    const top = two('thigh') * sstep(hips - 1.1, hips - 0.3, y) * side, low = m('spine_01') + m('spine_02') + m('belly'), pel = m('pelvis'), up = m('spine_03') + two('breast'), hipSide = sstep(J[ix.spine_01][1] + 0.6, J[ix.spine_01][1] - 0.1, y);
    put('neck', m('neck_01')); put('shoulder', clav * (1 - under) + round); put('upper arm', two('upperarm') - round); put('forearm', two('lowerarm')); put('thigh', two('thigh') - top); put('calf', two('calf'));
    put('chest', (up + clav * under) * front); put('back', (up + clav * under + low * (1 - hipSide) * (1 - flank)) * (1 - front)); put('belly', (low + pel * 0.6) * front * (1 - flank) * 1.05); put('obliques', low * flank * (1 - hipSide));
    put('butt', two('butt') * (1 - front * 0.6) + pel * (1 - front) * 0.9); put('hip', (pel + low * hipSide) * side + top + pel * front * 0.3);
  }
  return R;
}

// ------------------------------------------------------------------------------------------------ all of it: the body, and its hair (lines: the hair file's strands)
export function build({who, raw, lines, o}) { const B = bodyOf(who, raw, o); if (lines?.length) B.hair = hairOf(lines, B); return B; }
// as a worker of its own (live.js): the big arrays are handed over, not copied
if (typeof WorkerGlobalScope !== 'undefined' && globalThis instanceof WorkerGlobalScope && globalThis.name === 'figure') globalThis.onmessage = ({data}) => {
  try { const B = build(data), bufs = new Set(), seen = new Set(), all = x => { if (!x || typeof x !== 'object' || seen.has(x)) return; seen.add(x); if (ArrayBuffer.isView(x)) bufs.add(x.buffer); else for (const v of Object.values(x)) all(v); }; all(B); globalThis.postMessage({B}, [...bufs]); } catch (e) { globalThis.postMessage({error: String(e?.message || e)}); }
};
