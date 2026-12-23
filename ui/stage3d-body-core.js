// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// The 35 body sliders on the dressed figure of ui/stage3d.js (2026-12-22, the owner: "whatever he put on the guy, it will show in the body slider,
// so they can also adjust their body"). No drawing and no three.js in here: ui/stage3d-body.js uses it on the page, ui/stage3d-body-worker.js in a
// worker, ui/stage3d-body.test.cjs in node.
// The Body Editor already knows how each slider moves the real skin (ui/body3d: live.js loadBody, rig.js, moves.js): one move field a slider and
// side, on its skin points (decimetres, rest pose). Here that skin's total move is carried to every mesh on the stage, the way rig.js carries it to
// its sports clothes: each point of a mesh lies on the skin points nearest to it (lieOn, worked out once a mesh, in the worker) and takes their
// move (carry). A garment's inside takes the move of the skin its outside lies on (sheets), so it never comes out through it; small hard parts
// (a buckle, a watch, a ring) move as a whole and keep their size. Only positions at rest change: poses, heels and the skeleton stay on top.
//
//   skinOf(B)                         the skin of a loadBody() answer, with each slider's move on it only
//   total(S, values, T)               the skin's move for {slider name: -1..1}: the sum of value x field, softly limited where many add up
//   tie(S, mesh)                      mesh {P, N, tri, kind: 'skin' | 'cloth' | 'rigid', comps}: how its points lie on the skin (once a mesh)
//   carryTo(t, T, D)                  the move of each point of that mesh (D, 3 a point, decimetres)
//   normalsTo(t, D, N0, out)          its normals, turned as far as the surface turned
//   under(S, P, N, Q)                 measuring: share of the points Q that lie under the skin (P, N)
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
import {sheets, weld, neighbours, smooth, normalsOf} from './body3d/rig.js';

export const DM = 10;                                                                // the game's metres in the Body Editor's decimetres
const SOFT = 1 / 1.4;                                                                // live.js LiveShape: many sliders on one place bend off softly (dm)
let NEAR = 0.3; export const near = d => { NEAR = d; };
export const RIGID = 1.0;                                                            // a piece of a garment smaller than this (dm, its box's diagonal) is hard: it moves as a whole

// the skin of a body (live.js loadBody): its points and normals, which leg each point is on, and the sliders' fields on the skin only
export function skinOf(B) {
  const n = B.skin, P = B.base.slice(0, n * 3), N = B.nor.slice(0, n * 3), leg = new Int8Array(n), L = new Set(), R = new Set();
  B.bones.forEach((x, i) => { if (/^(thigh|calf|foot|ball)_l$/.test(x)) L.add(i); else if (/^(thigh|calf|foot|ball)_r$/.test(x)) R.add(i); });
  for (let i = 0; i < n; i++) { let l = 0, r = 0; for (let k = 0; k < 4; k++) { const b = B.bone[i * 4 + k], w = B.bonew[i * 4 + k]; if (L.has(b)) l += w; else if (R.has(b)) r += w; } leg[i] = l > 0.3 ? 1 : r > 0.3 ? -1 : 0; }
  const F = {}, shape = B.bodies[B.who].shape;
  for (const [name, sides] of Object.entries(shape)) F[name] = sides.map(s => {
    if (!s) return null; const i = [], d = [];
    for (let a = 0; a < s.i.length; a++) if (s.i[a] < n) { i.push(s.i[a]); d.push(s.d[a * 3], s.d[a * 3 + 1], s.d[a * 3 + 2]); }
    return i.length ? {i: Uint32Array.from(i), d: Float32Array.from(d)} : null;
  });
  return {who: B.who, n, P, N, leg, F};
}
// values: {name: -1..1}; a name the body does not know is left out. Answers T (3 a skin point) and how many sliders are not 0
export function total(S, values, T = new Float32Array(S.n * 3)) {
  T.fill(0); let on = 0;
  for (const [name, sides] of Object.entries(S.F)) {
    const v = Math.max(-1, Math.min(1, Number(values?.[name]) || 0)), s = v > 0 ? sides[0] : v < 0 ? sides[1] : null; if (!s) continue; on++;
    const k = Math.abs(v), {i, d} = s; for (let a = 0, p = 0; a < i.length; a++, p += 3) { const q = i[a] * 3; T[q] += d[p] * k; T[q + 1] += d[p + 1] * k; T[q + 2] += d[p + 2] * k; }
  }
  for (let p = 0; p < T.length; p += 3) { const x = T[p], y = T[p + 1], z = T[p + 2], q = (x * x + y * y + z * z) * SOFT * SOFT; if (q > 1e-6) { const k = 1 / Math.sqrt(Math.sqrt(1 + q * q)); T[p] = x * k; T[p + 1] = y * k; T[p + 2] = z * k; } }
  return {T, on};
}

const allOf = S => S.all ||= Uint32Array.from({length: S.n}, (_, i) => i);
// rig.js lieOn, the same rule (the nearest skin first, skin that looks the other way and the other leg count as farther, weights by how much
// farther than the nearest), made quick for the many points of a dressed figure: a grid of the skin kept per body, the k best kept as they come
// (no list sorted a point). Answers {i, w, d, k} as lieOn
const CELL = 0.2, KEY = (a, b, c) => (a + 4096) * 67108864 + (b + 4096) * 8192 + (c + 4096);
function cells(S) {
  if (S.cells) return S.cells; const G = new Map(), f = v => Math.floor(v / CELL);
  for (let i = 0; i < S.n; i++) { const q = KEY(f(S.P[i * 3]), f(S.P[i * 3 + 1]), f(S.P[i * 3 + 2])), l = G.get(q); if (l) l.push(i); else G.set(q, [i]); }
  for (const [q, l] of G) G.set(q, Uint32Array.from(l));
  return (S.cells = G);
}
export function lie(P, N, n, S, k = 8, soft = 0.14) {
  const G = cells(S), BP = S.P, BN = S.N, leg = S.leg, I = new Int32Array(n * k).fill(-1), W = new Float32Array(n * k), D = new Float32Array(n).fill(9), bd = new Float64Array(k), bi = new Int32Array(k), f = v => Math.floor(v / CELL);
  for (let v = 0; v < n; v++) {
    const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], nx = N[v * 3], ny = N[v * 3 + 1], nz = N[v * 3 + 2], a = f(x), b = f(y), c = f(z); let m = 0, near = 1e9, done = 0;
    for (let R = 1; R <= 6 && !done; R++) {
      m = 0; near = 1e9;
      for (let u = -R; u <= R; u++) for (let s = -R; s <= R; s++) for (let t = -R; t <= R; t++) {
        const l = G.get(KEY(a + u, b + s, c + t)); if (!l) continue;
        for (let q = 0; q < l.length; q++) {
          const i = l[q], dx = BP[i * 3] - x, dy = BP[i * 3 + 1] - y, dz = BP[i * 3 + 2] - z, g = nx * BN[i * 3] + ny * BN[i * 3 + 1] + nz * BN[i * 3 + 2];
          const d = Math.sqrt(dx * dx + dy * dy + dz * dz) * (g > 0.2 ? 1 : 1.6 - 2 * Math.min(0, g)) * (leg[i] * x < 0 ? 4 : 1);
          if (m < k) { let j = m++; while (j > 0 && bd[j - 1] > d) { bd[j] = bd[j - 1]; bi[j] = bi[j - 1]; j--; } bd[j] = d; bi[j] = i; }
          else if (d < bd[k - 1]) { let j = k - 1; while (j > 0 && bd[j - 1] > d) { bd[j] = bd[j - 1]; bi[j] = bi[j - 1]; j--; } bd[j] = d; bi[j] = i; }
        }
      }
      if (m) near = bd[0];
      done = m >= k && near < R * CELL;
    }
    if (!m) continue;
    let sum = 0; for (let j = 0; j < m; j++) { const e = bd[j] - near, g = Math.exp(-(e * e) / (2 * soft * soft)); I[v * k + j] = bi[j]; W[v * k + j] = g; sum += g; }
    for (let j = 0; j < m; j++) W[v * k + j] /= sum; D[v] = near;
  }
  return {i: I, w: W, d: D, k};
}
// mesh: {P, N (rest, decimetres, the stage's root), tri, kind}. Points at one place (a seam, two meshes of one garment) count as one
// (weld), so no crack opens between them. kind 'skin': the stage's own body (each point takes the skin point it lies on); 'cloth':
// its sheets as rig.js sees them; 'rigid': every piece of it hard (a watch, a bracelet)
export function tie(S, mesh) {
  const {P, N, kind} = mesh, n = P.length / 3, tri = Uint32Array.from(mesh.tri), rep = weld(P, n), nbh = neighbours(tri, rep, n, P), use = allOf(S);
  let on, flag = null;
  if (kind === 'skin') on = lie(P, N, n, S, 3, 0.03);
  else { const layer = sheets({P, N, n, tri}, S.P, S.N, use, S.leg); flag = layer.flag; on = lie(P, layer.look, n, S, 8, 0.14); }
  // its pieces (what hangs together over its triangles): a small one is hard
  const up = Int32Array.from({length: n}, (_, i) => rep[i]), root = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, join = (x, y) => { x = root(x); y = root(y); if (x !== y) up[y] = x; };
  for (let t = 0; t < tri.length; t += 3) { join(tri[t], tri[t + 1]); join(tri[t], tri[t + 2]); }
  const comp = new Int32Array(n), ids = new Map(), lo = [], hi = [];
  for (let i = 0; i < n; i++) {
    const r = root(rep[i]); let c = ids.get(r); if (c === undefined) { c = ids.size; ids.set(r, c); lo.push([1e9, 1e9, 1e9]); hi.push([-1e9, -1e9, -1e9]); } comp[i] = c;
    for (let k = 0; k < 3; k++) { const v = P[i * 3 + k]; if (v < lo[c][k]) lo[c][k] = v; if (v > hi[c][k]) hi[c][k] = v; }
  }
  const hard = Uint8Array.from(lo, (l, c) => kind === 'rigid' || (kind === 'cloth' && Math.hypot(hi[c][0] - l[0], hi[c][1] - l[1], hi[c][2] - l[2]) < RIGID) ? 1 : 0);
  return {n, kind, i: on.i, w: on.w, k: on.k, d: on.d, rep, at: nbh.at, nb: nbh.nb, nw: nbh.w, tri, comp, hard, parts: ids.size, flag, P0: P, N0: N, G0: normalsOf(P, tri, rep, n)};
}
// the move of each point of a tied mesh (decimetres). A garment is smoothed a little over itself: two points side by side that lie on
// different skin (a sleeve at the armpit, a skirt between the legs) do not tear apart
// S (the skin): a garment point never goes out less than the skin it lies on goes out there (smoothed, a tight top fell under a growing belly)
export function carryTo(t, T, D = new Float32Array(t.n * 3), rounds = 3, S = null) {
  const {n, i: I, w: W, k} = t; D.fill(0); let most = 0;
  for (let v = 0; v < n; v++) for (let j = 0; j < k; j++) { const b = I[v * k + j], g = W[v * k + j]; if (b < 0 || !g) continue; D[v * 3] += T[b * 3] * g; D[v * 3 + 1] += T[b * 3 + 1] * g; D[v * 3 + 2] += T[b * 3 + 2] * g; }
  let out = t.kind === 'skin' ? D : smooth(D, 3, t.rep, {at: t.at, nb: t.nb, w: t.nw}, rounds);
  if (out === D) for (let v = 0; v < n; v++) { const r = t.rep[v]; if (r !== v) { D[v * 3] = D[r * 3]; D[v * 3 + 1] = D[r * 3 + 1]; D[v * 3 + 2] = D[r * 3 + 2]; } }
  else D.set(out);
  if (S && t.kind !== 'skin') {
    // (the skin's way out there: its normals weighted as the point lies on them. Where they disagree, as between an arm and the chest, it is short and
    // the push is small: two points side by side that lie on the arm and on the chest are not pushed across each other)
    for (let v = 0; v < n; v++) {
      const near = Math.min(1, (NEAR - t.d[v]) / 0.2); if (I[v * k] < 0 || near <= 0) continue; let nx = 0, ny = 0, nz = 0;   // (only cloth close on the skin: 3 cm off it can't fall under it)
      for (let j = 0; j < k; j++) { const b = I[v * k + j], g = W[v * k + j]; if (b < 0 || !g) continue; nx += S.N[b * 3] * g; ny += S.N[b * 3 + 1] * g; nz += S.N[b * 3 + 2] * g; }
      const l = Math.hypot(nx, ny, nz); if (l < 0.5) continue; const ux = nx / l, uy = ny / l, uz = nz / l; let s = 0;
      for (let j = 0; j < k; j++) { const b = I[v * k + j], g = W[v * k + j]; if (b < 0 || !g) continue; s += g * (T[b * 3] * ux + T[b * 3 + 1] * uy + T[b * 3 + 2] * uz); }
      const c = D[v * 3] * ux + D[v * 3 + 1] * uy + D[v * 3 + 2] * uz, e = (s - c) * Math.min(1, (l - 0.5) * 4) * near;
      if (e > 0) { D[v * 3] += e * ux; D[v * 3 + 1] += e * uy; D[v * 3 + 2] += e * uz; }
    }
    for (let v = 0; v < n; v++) { const r = t.rep[v]; if (r !== v) { D[v * 3] = D[r * 3]; D[v * 3 + 1] = D[r * 3 + 1]; D[v * 3 + 2] = D[r * 3 + 2]; } }
  }
  if (t.hard.some(Boolean)) {                                                        // a hard piece: the middle of its moves, for all of it
    const m = new Float64Array(t.parts * 4); for (let v = 0; v < n; v++) { const c = t.comp[v]; if (!t.hard[c]) continue; m[c * 4] += D[v * 3]; m[c * 4 + 1] += D[v * 3 + 1]; m[c * 4 + 2] += D[v * 3 + 2]; m[c * 4 + 3]++; }
    // a watch or a bracelet (kind 'rigid') goes round a wrist: when the wrist grows it grows with it, the same shape (never smaller), or it sank into the skin
    // (measured 2026-12-22: 35 % of a bracelet under the skin with all sliders up). Small hard parts of a garment keep their size
    const g = t.kind === 'rigid' ? new Float64Array(t.parts * 5) : null;
    if (g) { for (let v = 0; v < n; v++) { const c = t.comp[v]; g[c * 5] += t.P0[v * 3]; g[c * 5 + 1] += t.P0[v * 3 + 1]; g[c * 5 + 2] += t.P0[v * 3 + 2]; g[c * 5 + 4]++; }
      for (let c = 0; c < t.parts; c++) for (let k = 0; k < 3; k++) g[c * 5 + k] /= g[c * 5 + 4] || 1;
      const a = new Float64Array(t.parts), b = new Float64Array(t.parts);
      for (let v = 0; v < n; v++) { const c = t.comp[v], q = m[c * 4 + 3]; for (let k = 0; k < 3; k++) { const r = t.P0[v * 3 + k] - g[c * 5 + k]; a[c] += (D[v * 3 + k] - m[c * 4 + k] / q) * r; b[c] += r * r; } }
      for (let c = 0; c < t.parts; c++) g[c * 5 + 3] = b[c] ? Math.max(0, Math.min(0.5, a[c] / b[c])) : 0; }
    for (let v = 0; v < n; v++) { const c = t.comp[v]; if (!t.hard[c]) continue; const q = m[c * 4 + 3], s = g ? g[c * 5 + 3] : 0; for (let k = 0; k < 3; k++) D[v * 3 + k] = m[c * 4 + k] / q + (s ? s * (t.P0[v * 3 + k] - g[c * 5 + k]) : 0); }
  }
  for (let p = 0; p < D.length; p++) { const a = Math.abs(D[p]); if (a > most) most = a; }
  return {D, most};
}
// the file's normals (N0, the same space as P0), each turned as far as the surface turned there (from its rest facing to the moved one)
export function normalsTo(t, D, N0, out = new Float32Array(t.n * 3)) {
  const P = new Float32Array(t.n * 3); for (let p = 0; p < P.length; p++) P[p] = t.P0[p] + D[p];
  const G = t.G0, T = normalsOf(P, t.tri, t.rep, t.n);
  for (let i = 0; i < t.n; i++) {
    const p = i * 3, gx = G[p], gy = G[p + 1], gz = G[p + 2], tx = T[p], ty = T[p + 1], tz = T[p + 2], cx = N0[p], cy = N0[p + 1], cz = N0[p + 2];
    const sx = gx + tx, sy = gy + ty, sz = gz + tz, w = 1 + gx * tx + gy * ty + gz * tz;
    if (w < 0.05 || !(gx || gy || gz) || !(tx || ty || tz)) { out[p] = cx; out[p + 1] = cy; out[p + 2] = cz; continue; }
    const u = (sx * cx + sy * cy + sz * cz) / w, v = 2 * (gx * cx + gy * cy + gz * cz); out[p] = cx - sx * u + tx * v; out[p + 1] = cy - sy * u + ty * v; out[p + 2] = cz - sz * u + tz * v;
  }
  return out;
}

// ---- clothes over clothes (2026-12-22, the lead saw the knot of a top come out through a denim jacket with all sliders up): where a piece lies
// close under another one at rest, it takes that one's move there, so the gap between them stays as it was and the inner one never changes sides.
// links(a, b): for each point of tied piece a, the point of piece b right over it (b's outside, facing the same way, at most REACH away) and how
// much a follows it (1 close under it, fading to 0 at REACH); null when nothing of a lies under b
export const REACH = 0.4;
export function links(a, b) {
  const G = grid(b.P0, 0.25), I = new Int32Array(a.n).fill(-1), W = new Float32Array(a.n); let some = 0;
  for (let i = 0; i < a.n; i++) {
    if (a.hard[a.comp[i]] && a.kind === 'rigid') continue;
    const x = a.P0[i * 3], y = a.P0[i * 3 + 1], z = a.P0[i * 3 + 2], nx = a.N0[i * 3], ny = a.N0[i * 3 + 1], nz = a.N0[i * 3 + 2]; let best = -1, bd = REACH;
    G.each(x, y, z, j => {
      if (b.hard[b.comp[j]] || (b.flag && b.flag[j] === 1)) return;                       // (not under a hard part, nor a lining)
      const mx = b.N0[j * 3], my = b.N0[j * 3 + 1], mz = b.N0[j * 3 + 2]; if (nx * mx + ny * my + nz * mz < 0.2) return;
      const dx = x - b.P0[j * 3], dy = y - b.P0[j * 3 + 1], dz = z - b.P0[j * 3 + 2], d = Math.sqrt(dx * dx + dy * dy + dz * dz); if (d >= bd || dx * mx + dy * my + dz * mz > 0.02) return;   // (under it, or on it)
      bd = d; best = j;
    });
    if (best < 0) continue; I[i] = best; W[i] = Math.min(1, (REACH - bd) / 0.15); some++;
  }
  return some ? {i: I, w: W, n: some} : null;
}
// two pieces each partly under the other (a jacket's collar over a top that is over the jacket's lining): only the way most of them lie counts
export function order(ab, ba) { return !ab ? null : !ba || ab.n > ba.n ? ab : null; }
// piece a under piece b: a point of a that would come out through b goes back in, to where it lay under b at rest (b's normal there), and
// never further out than that; b stays where it is. What b covers is hidden in the figure, so a small dent there is never seen, where a
// point of a coming out through b was (the lead saw it: the knot of a top through a denim jacket). Hard parts of a as a whole, by their farthest point
export function keep(a, Da, L, b, Db) {
  const back = new Float64Array(a.parts * 4); let some = false;
  for (let i = 0; i < a.n; i++) {
    const j = L.i[i]; if (j < 0) continue; const nx = b.N0[j * 3], ny = b.N0[j * 3 + 1], nz = b.N0[j * 3 + 2];
    const g0 = (a.P0[i * 3] - b.P0[j * 3]) * nx + (a.P0[i * 3 + 1] - b.P0[j * 3 + 1]) * ny + (a.P0[i * 3 + 2] - b.P0[j * 3 + 2]) * nz, e = g0 + (Da[i * 3] - Db[j * 3]) * nx + (Da[i * 3 + 1] - Db[j * 3 + 1]) * ny + (Da[i * 3 + 2] - Db[j * 3 + 2]) * nz - Math.min(g0, -0.002);
    if (e <= 0) continue; some = true; const c = a.comp[i];
    if (a.hard[c]) { if (e > back[c * 4 + 3]) { back[c * 4] = nx * e; back[c * 4 + 1] = ny * e; back[c * 4 + 2] = nz * e; back[c * 4 + 3] = e; } continue; }
    Da[i * 3] -= nx * e; Da[i * 3 + 1] -= ny * e; Da[i * 3 + 2] -= nz * e;
  }
  if (!some) return false;
  for (let v = 0; v < a.n; v++) { const c = a.comp[v]; if (a.hard[c]) { if (back[c * 4 + 3]) { Da[v * 3] -= back[c * 4]; Da[v * 3 + 1] -= back[c * 4 + 1]; Da[v * 3 + 2] -= back[c * 4 + 2]; } } else { const r = a.rep[v]; if (r !== v) { Da[v * 3] = Da[r * 3]; Da[v * 3 + 1] = Da[r * 3 + 1]; Da[v * 3 + 2] = Da[r * 3 + 2]; } } }
  return true;
}

// ---- measuring (the tests): how a garment sits on the skin
// a grid of points (decimetres) for nearest searches
export function grid(P, cell = 0.25) {
  const G = new Map(), f = v => Math.floor(v / cell), key = (a, b, c) => (a + 4096) * 67108864 + (b + 4096) * 8192 + (c + 4096);
  for (let i = 0; i < P.length / 3; i++) { const k = key(f(P[i * 3]), f(P[i * 3 + 1]), f(P[i * 3 + 2])); const l = G.get(k); if (l) l.push(i); else G.set(k, [i]); }
  return {each(x, y, z, fn, R = 1) { const a = f(x), b = f(y), c = f(z); for (let u = -R; u <= R; u++) for (let v = -R; v <= R; v++) for (let w = -R; w <= R; w++) for (const i of G.get(key(a + u, b + v, c + w)) || []) fn(i); },
    near(x, y, z, R = 1) { let best = -1, bd = 1e18; const a = f(x), b = f(y), c = f(z); for (let u = -R; u <= R; u++) for (let v = -R; v <= R; v++) for (let w = -R; w <= R; w++) for (const i of G.get(key(a + u, b + v, c + w)) || []) { const d = (P[i * 3] - x) ** 2 + (P[i * 3 + 1] - y) ** 2 + (P[i * 3 + 2] - z) ** 2; if (d < bd) { bd = d; best = i; } } return [best, Math.sqrt(bd)]; }};
}
// share of the points Q lying more than eps under the skin (P, N): the nearest skin point within reach, and the side of its normal
export function under(P, N, Q, eps = 0.02, reach = 0.6, G = grid(P)) {
  let n = 0, bad = 0;
  for (let i = 0; i < Q.length / 3; i++) { const x = Q[i * 3], y = Q[i * 3 + 1], z = Q[i * 3 + 2], [j, d] = G.near(x, y, z); if (j < 0 || d > reach) continue; n++; if ((x - P[j * 3]) * N[j * 3] + (y - P[j * 3 + 1]) * N[j * 3 + 1] + (z - P[j * 3 + 2]) * N[j * 3 + 2] < -eps) bad++; }
  return n ? bad / n : 0;
}
// how far apart points that stood at one place drift (a crack), and the longest edge against its rest length
export function cracks(t, D) {
  let gap = 0, stretch = 1;
  for (let v = 0; v < t.n; v++) { const r = t.rep[v]; if (r !== v) gap = Math.max(gap, Math.hypot(D[v * 3] - D[r * 3], D[v * 3 + 1] - D[r * 3 + 1], D[v * 3 + 2] - D[r * 3 + 2])); }
  const P = t.P0, len = (a, b, o) => Math.hypot(P[a * 3] + o * D[a * 3] - P[b * 3] - o * D[b * 3], P[a * 3 + 1] + o * D[a * 3 + 1] - P[b * 3 + 1] - o * D[b * 3 + 1], P[a * 3 + 2] + o * D[a * 3 + 2] - P[b * 3 + 2] - o * D[b * 3 + 2]);
  for (let q = 0; q < t.tri.length; q += 3) for (let e = 0; e < 3; e++) { const a = t.tri[q + e], b = t.tri[q + (e + 1) % 3], r = len(a, b, 0); if (r > 0.02) stretch = Math.max(stretch, len(a, b, 1) / r); }
  return {gap, stretch};
}
