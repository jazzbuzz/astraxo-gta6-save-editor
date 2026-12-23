// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor (Trial, issue 32): the real Lucia and Jason in the Body Editor.
// Their models (body, hair, two pieces of sports clothing, the game's own body shapes) load live through this editor's /api/stage3d/, as in the
// Look builder (where they come from: NOTICE.md). They stay in the page's memory: nothing of them is saved. When anything of it cannot be had,
// stage.js keeps showing our own figure.
//   const body = await loadBody('lucia', Stage3D.tools)     the files turned into points, bones and one shape for each slider (rig.js)
//   const Live = liveFigure({THREE, Figure, ...})           stage.js's own figure with that body: its pictures, hair and soft movement
import {Shape} from './core.js';
import {SLIDERS} from './moves.js';
import {build, laidOut, partOf, ribbons} from './rig.js';
import {clamp, spring} from './view.js';

// what they wear here: a close fitting sports set, so every size can be seen and the body is always dressed. tint: the colour on this page only
export const OUTFIT = {
  lucia: {top: {id: '4d6818a9', tint: [80, 78, 90]}, bottom: {id: '00897030', tint: [80, 78, 90], close: true}},
  jason: {top: {id: '64dd5a9b', tint: null}, bottom: {id: '711ebc42', tint: null}},
};
let THREE = null, parser = null;
const kept = new Map();                                                               // who -> the promise of a body, for this page only

// ------------------------------------------------------------------------------------------------ loading
export function loadBody(who, tools) {
  if (!kept.has(who)) { const p = read(who, tools); kept.set(who, p); p.catch(() => kept.delete(who)); }
  return kept.get(who);
}
// a model holds all it needs: its pictures are read out of its own bytes ("blob:"), and any other address is refused
export const inside = address => { if (/^blob:/.test(address)) return address; throw new Error('address'); };
// the pictures come as <img>: so the browser keeps them packed (three.js by itself keeps each one unpacked, 50 MB and more for one figure). When one of
// them cannot be read, the whole model counts as not loaded: a figure without its skin is never shown
export const pictures = (file, loader) => ({name: 'pictures', beforeRoot() { file.textureLoader = loader; }, async afterRoot() { const all = await Promise.all(Object.values(file.textureCache)); if (all.includes(null)) throw new Error('picture'); }});
async function reader(V) {
  if (parser) return parser;
  const [{GLTFLoader}, {MeshoptDecoder}] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('../sg3d/vendor/meshoptimizer/meshopt_decoder_reference.js')]);
  const own = new THREE.LoadingManager(), files = new GLTFLoader(own).setMeshoptDecoder(MeshoptDecoder), loader = new THREE.TextureLoader(own);
  own.setURLModifier(inside); files.register(file => pictures(file, loader));
  return (parser = async buf => { V.checkGlb(buf, {meshopt: true}); return (await files.parseAsync(buf, '')).scene; });
}
// the files of one character, read into plain arrays
export async function rawOf(who, tools) {
  const t0 = performance.now(), M = await tools.modules(), stats = {bytes: 0}; THREE = M.THREE;
  const index = await tools.api('index/' + who, null, 'json'), file = src => tools.bytesOf((src.hd || src.web).file, stats, null, true);
  const wear = Object.entries(OUTFIT[who]).map(([slot, x]) => ({slot, tint: x.tint, close: x.close, g: index.items[x.id]})); if (wear.some(x => !x.g)) throw new Error('clothes');
  const shape = name => tools.api(`shape/${who}/${name}`, null, 'json');
  const [base, hair, thin, heavy, regular, muscle, ...cloth] = await Promise.all([file(index.base), index.hair ? file(index.hair) : null, shape('thin'), shape('heavy'), shape('regular'), shape('muscle'), ...wear.map(x => file(x.g.src))]), t1 = performance.now();
  const parse = await reader(M.V), [body, hairs, ...pieces] = await Promise.all([base, hair, ...cloth].map(b => (b ? parse(b) : null))), t2 = performance.now(), mats = [];
  const mat = m => { let i = mats.indexOf(m); if (i < 0) i = mats.push(m) - 1; return i; }, all = o => { const l = []; o.updateMatrixWorld(true); o.traverse(x => { if (x.isSkinnedMesh) l.push(meshOf(x, mat)); }); return l; };
  const raw = {rig: rigOf(body), body: all(body).map(m => ({...m, kind: partOf(m)})), wear: pieces.map((o, i) => ({slot: wear[i].slot, close: wear[i].close, meshes: all(o), rig: rigOf(o)})), shapes: {thin, heavy, regular, muscle}, hides: wear.flatMap(x => x.g.hides || []), layers: index.layers};
  if (raw.wear.some(w => !w.meshes.length)) throw new Error('clothes');
  return Object.assign(raw, {mats, wearing: wear, hairs, load: {bytes: stats.bytes, net: Math.round(t1 - t0), parse: Math.round(t2 - t1)}});
}
// working the figure out takes some seconds: a worker does it (rig.js), so the page stays smooth. Where there is none, it is done here
function away(job) {
  return new Promise((done, fail) => {
    let w = null, over = false; const end = f => { if (over) return; over = true; clearTimeout(late); w?.terminate(); f(); }, here = () => end(() => { try { done(build(job)); } catch (e) { fail(e); } }), late = setTimeout(here, 45000);
    try { w = new Worker(new URL('./rig.js', import.meta.url), {type: 'module', name: 'figure'}); w.onmessage = ({data: m}) => (m.error ? end(() => fail(new Error(m.error))) : end(() => done(m.B))); w.onerror = e => { e.preventDefault?.(); here(); }; w.postMessage(job); } catch { here(); }
  });
}
async function read(who, tools) {
  const {mats, wearing: wear, hairs, load, ...raw} = await rawOf(who, tools), t2 = performance.now(), lines = []; if (hairs) { hairs.updateMatrixWorld(true); hairs.traverse(o => { if (o.isLine) lines.push(lineOf(o)); }); }
  const B = await away({who, raw, lines}), dressed = r => { let on = 0, n = 0; for (let i = 0; i < B.skin; i++) { if (B.region[i * 12 + r] < 200) continue; n++; if (!B.drawn[i]) on++; } return n ? on / n : 0; };
  B.dressed = [dressed(2), dressed(4)];
  if (B.dressed[0] < 0.4 || B.dressed[1] < 0.25) throw new Error('clothes ' + B.dressed.map(v => v.toFixed(2)));   // butt and chest: never without clothes
  B.mats = mats; B.tints = Object.fromEntries(wear.map(x => [x.slot, x.tint])); ownLayout(B); B.toneL = seamTone(B); if (B.hair && !B.hair.brows) B.hair.brows = browsOf(B);
  B.load = {...load, build: Math.round(performance.now() - t2)};
  return B;
}
const listOf = (a, k) => { const n = a.count, f = new Float32Array(n * k); for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) f[i * k + c] = a.getComponent(i, c); return f; };
function meshOf(o, mat) {
  const g = o.geometry, A = g.attributes, n = A.position.count, m = [].concat(o.material)[0];
  return {name: o.name, n, P: listOf(A.position, 3), N: listOf(A.normal, 3), uv: A.uv ? listOf(A.uv, 2) : new Float32Array(n * 2), bone: Uint16Array.from(listOf(A.skinIndex, 4)), w: listOf(A.skinWeight, 4),
    joints: o.skeleton.bones.map(b => b.name), inv: o.skeleton.boneInverses.map(x => x.toArray()), tri: g.index ? Array.from(g.index.array) : Array.from({length: n}, (_, i) => i), mat: mat(m), area: A.color_1 ? Uint8Array.from(listOf(A.color_1, 1), v => Math.round(v * 255)) : null};
}
function rigOf(scene) {
  const rig = new Map(); scene.updateMatrixWorld(true);
  scene.traverse(o => { if (!o.isBone || rig.has(o.name)) return; const p = o.parent; rig.set(o.name, {name: o.name, up: p?.isBone ? p.name : null, top: p && !p.isBone ? p.matrixWorld.toArray() : null, t: o.position.toArray(), r: o.quaternion.toArray(), s: o.scale.toArray()}); });
  return rig;
}
function lineOf(o) { const g = o.geometry, A = g.attributes, n = A.position.count, P = listOf(A.position, 3), v = new THREE.Vector3(); for (let i = 0; i < n; i++) { v.fromArray(P, i * 3).applyMatrix4(o.matrixWorld).toArray(P, i * 3); } return {name: o.name, P, C: A.color ? listOf(A.color, 3) : null, idx: g.index ? Array.from(g.index.array) : Array.from({length: n}, (_, i) => i)}; }
// the colour picture of Jason's upper body has a layout of its own (rig.js, laidOut): his points get a second place, for that picture only. The picture
// is asked first: the hair down the middle of his chest shows which of the two layouts it has
function ownLayout(B) {
  const tex = B.mats[B.groups.find(g => g.name === 'upper')?.mat]?.map; if (B.who !== 'jason' || !tex?.image) return;
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(tex.image, 0, 0, 128, 128);
  const light = (...box) => { const d = g.getImageData(...box).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += 0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]; return s / d.length; };
  if (light(33, 70, 6, 38) > 0.96 * light(61, 77, 6, 32)) return;
  tex.updateMatrix(); const v = new THREE.Vector2(); B.uv1 = new Float32Array(B.nb * 2);
  for (let i = 0; i < B.skin; i++) if (B.part[i] === 0) { v.set(B.uv[i * 2], B.uv[i * 2 + 1]).applyMatrix3(tex.matrix); B.uv1.set(laidOut(v.x, v.y, B.base[i * 3] > 0), i * 2); }
  tex.channel = 1; tex.wrapS = THREE.RepeatWrapping; tex.repeat.set(1, 1); tex.offset.set(0, 0); tex.updateMatrix(); tex.needsUpdate = true;
}
// the upper and the lower body have their own pictures, and one can be darker: how much the lower one must change so that both meet in one colour
function seamTone(B) {
  const px = new Map(), v = new THREE.Vector2(), at = (tex, i) => {
    if (!px.has(tex)) { const im = tex.image, c = document.createElement('canvas'); c.width = Math.min(512, im.width); c.height = Math.min(1024, im.height); const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(im, 0, 0, c.width, c.height); px.set(tex, g.getImageData(0, 0, c.width, c.height)); tex.updateMatrix(); }
    const d = px.get(tex), uv = tex.channel ? B.uv1 : B.uv; v.set(uv[i * 2], uv[i * 2 + 1]).applyMatrix3(tex.matrix); const x = Math.min(d.width - 1, Math.floor((((v.x % 1) + 1) % 1) * d.width)), y = Math.min(d.height - 1, Math.floor((((v.y % 1) + 1) % 1) * d.height)), p = (y * d.width + x) * 4;
    return [0, 1, 2].map(k => { const c = d.data[p + k] / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
  };
  const map = k => B.mats[B.groups.find(g => g.name === k)?.mat]?.map, U = map('upper'), L = map('lower'), a = [0, 0, 0], b = [0, 0, 0]; if (!U || !L) return [1, 1, 1];
  for (let i = 0; i < B.skin; i++) { const r = B.rep[i]; if (r === i || B.part[r] === B.part[i] || B.part[i] > 1 || B.part[r] > 1) continue; const u = B.part[i] === 0 ? i : r, l = B.part[i] === 0 ? r : i, x = at(U, u), y = at(L, l); for (let k = 0; k < 3; k++) { a[k] += x[k]; b[k] += y[k]; } }
  return a.map((x, k) => (b[k] > 1e-4 ? clamp(x / b[k], 0.75, 1.6) : 1));
}

// brows: a model without brow hairs has them only as dots in the picture of the face. Hairs grow where that picture is dark over the eyes: up at the
// nose, outwards along the brow, down at its end
function browsOf(B) {
  const g = B.groups.find(x => x.name === 'head'), tex = B.mats[g?.mat]?.map, im = tex?.image, E = B.bodies[B.who].eye[0], P = B.base, N = B.nor; if (!im) return null; tex.updateMatrix();
  const v = new THREE.Vector2(), px = i => { v.set(B.uv[i * 2], B.uv[i * 2 + 1]).applyMatrix3(tex.matrix); return [v.x * im.width, v.y * im.height]; }, T = []; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (let t = g.start; t < g.start + g.count; t += 3) {
    const q = [B.tri[t], B.tri[t + 1], B.tri[t + 2]]; if (q.some(i => { const x = Math.abs(P[i * 3]), y = P[i * 3 + 1] - E[1]; return x > E[0] + 0.27 || x < 0.03 || y < 0.03 || y > 0.46 || N[i * 3 + 2] < 0.1; })) continue;
    const u = q.map(px); T.push([q, u]); for (const [x, y] of u) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  }
  if (!T.length) return null; x0 = Math.max(0, Math.floor(x0)); y0 = Math.max(0, Math.floor(y0)); const w = Math.min(im.width - x0, Math.ceil(x1 - x0) + 1), h = Math.min(im.height - y0, Math.ceil(y1 - y0) + 1); if (w < 8 || h < 8 || w * h > 4e6) return null;
  const c = document.createElement('canvas'); c.width = w; c.height = h; const k = c.getContext('2d', {willReadFrequently: true}); k.drawImage(im, x0, y0, w, h, 0, 0, w, h); const d = k.getImageData(0, 0, w, h).data, R = Math.max(2, Math.round(im.width / 256)), S = new Float64Array((w + 1) * (h + 1)), S2 = S.slice();
  for (let y = 0; y < h; y++) for (let x = 0, s = 0, q = 0; x < w; x++) { const p = (y * w + x) * 4, l = 0.3 * d[p] + 0.59 * d[p + 1] + 0.11 * d[p + 2]; s += l; q += l * l; S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + s; S2[(y + 1) * (w + 1) + x + 1] = S2[y * (w + 1) + x + 1] + q; }
  const mean = (A, x, y) => { const a = Math.max(0, x - R), b = Math.min(w, x + R + 1), e = Math.max(0, y - R), f = Math.min(h, y + R + 1); return b > a && f > e ? (A[f * (w + 1) + b] - A[e * (w + 1) + b] - A[f * (w + 1) + a] + A[e * (w + 1) + a]) / ((b - a) * (f - e)) : 0; }, light = (x, y) => mean(S, x, y) || 255, rough = (x, y) => Math.sqrt(Math.max(0, mean(S2, x, y) - mean(S, x, y) ** 2));   // a lid is dark too, but even: a brow is dotted
  let seed = 11; const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647, all = []; for (let i = 0; i < 400; i++) all.push(light(Math.floor(rnd() * w), Math.floor(rnd() * h))); const skin = all.sort((a, b) => a - b)[300], roots = [];
  for (const [q, u] of T) {
    const e = (a, b) => [0, 1, 2].map(j => P[q[b] * 3 + j] - P[q[a] * 3 + j]), a = e(0, 1), b = e(0, 2), area = Math.hypot(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]) / 2;
    for (let n = area * 9500 + rnd(); n >= 1; n--) {
      let s = rnd(), t = rnd(); if (s + t > 1) { s = 1 - s; t = 1 - t; } const m = 1 - s - t, mix = f => f(0) * m + f(1) * s + f(2) * t, X = Math.round(mix(j => u[j][0]) - x0), Y = Math.round(mix(j => u[j][1]) - y0), dark = 1 - light(X, Y) / skin;
      if (dark > 0.08 + 0.16 * rnd() && rough(X, Y) > (8 + 7 * rnd()) * skin / 120) roots.push({p: [0, 1, 2].map(j => mix(i => P[q[i] * 3 + j])), n: [0, 1, 2].map(j => mix(i => N[q[i] * 3 + j]))});
    }
  }
  if (roots.length < 60 || roots.length > 6000) return null; const xs = roots.map(r => Math.abs(r.p[0])).sort((a, b) => a - b), lo = xs[Math.floor(xs.length * 0.02)], hi = xs[Math.floor(xs.length * 0.98)], own = B.hair.dark || [0.012, 0.008, 0.006], list = [];
  const mid = new Float32Array(12), cnt = new Uint16Array(12), at = x => Math.min(11, Math.max(0, Math.floor((x - lo) / (hi - lo) * 12))); for (const {p} of roots) { mid[at(Math.abs(p[0]))] += p[1]; cnt[at(Math.abs(p[0]))]++; }   // the middle line of the brow
  for (const {p, n} of roots) {
    const g = p[0] < 0 ? -1 : 1, i = at(Math.abs(p[0])), t = clamp((Math.abs(p[0]) - lo) / (hi - lo), 0, 1), off = clamp((p[1] - mid[i] / (cnt[i] || 1)) / 0.07, -1, 1), A = (44 * (1 - t) ** 3 + 15 * (1 - t) - 25 * t * t - off * 24 * Math.min(1, t * 3) + (rnd() - 0.5) * 15) * Math.PI / 180;
    const D = [Math.cos(A) * g, Math.sin(A), 0], dn = D[0] * n[0] + D[1] * n[1], l = (0.024 + 0.03 * Math.sin(Math.PI * Math.min(1, 0.1 + t * 0.75))) * (0.75 + 0.5 * rnd()) * (1 - 0.3 * Math.max(0, off)), F = D.map((v, j) => v - n[j] * dn), fl = l / (Math.hypot(...F) || 1), Q = new Float32Array(12);
    for (let s = 0; s < 4; s++) { const z = s / 3, lift = 0.003 + 0.2 * l * z * (1 - 0.62 * z), sag = -0.16 * l * z * z * Math.max(0, t - 0.1); for (let j = 0; j < 3; j++) Q[s * 3 + j] = p[j] + F[j] * fl * z + n[j] * lift + (j === 1 ? sag : 0); }
    const b = 2 + 1.5 * rnd(); list.push({P: Q, w: 0.0021, tw: 0.0007, few: 4, col: Float32Array.from({length: 12}, (_, j) => own[j % 3] * b)});
  }
  const ix = Object.fromEntries(B.bones.map((n, i) => [n, i])); return ribbons(list, {C: B.hair.C, head: [ix.head, 1], seed: 3, aoK: 0});
}

// ------------------------------------------------------------------------------------------------ the sliders' shape
// the same as core.js's Shape for stage.js, but only the skin around the sliders that move is worked on, and the file's own fine normals are kept
export class LiveShape extends Shape {
  constructor(data, who) {
    super(); const b = data.bodies[who], n = data.nb;
    this.data = data; this.who = who; this.info = b; this.n = n; this.base = data.base; this.sum = new Float32Array(n * 3); this.pos = data.base.slice(); this.nor = data.nor.slice(); this.now = new Float32Array(n * 3);
    this.names = Object.keys(b.shape); this.glows = new Map(); this.dirty = 0; this.moved = null; data.areas ||= new Map();
    this.at = new Map(this.names.map(k => [k, {x: 0, to: 0, v: 0, side: b.shape[k]}]));
  }
  add(side, k) { if (!side || !k) return; const {i, d} = side, S = this.sum; for (let a = 0, p = 0; a < i.length; a++, p += 3) { const v = i[a] * 3; S[v] += d[p] * k; S[v + 1] += d[p + 1] * k; S[v + 2] += d[p + 2] * k; } }
  // the skin one slider moves (or all of them, ''): worked out when it first moves, then kept
  area(name) { const A = this.data.areas; let a = A.get(name); if (!a) A.set(name, a = movable(this.data, name ? this.at.get(name).side : [...this.at.values()].flatMap(s => s.side))); return a; }
  set(values, now = false) { if (now) this.moved = null; super.set(values, now); }
  step(dt) { this.moved = []; for (const [name, s] of this.at) if (s.x !== s.to || s.v) this.moved.push(name); return super.step(dt); }
  finish() {
    const areas = this.moved && this.moved.length < 4 ? this.moved.map(n => this.area(n)) : [this.area('')], B = this.base, S = this.sum, P = this.pos, I = 1 / 1.4;
    for (const {pts} of areas) for (let a = 0; a < pts.length; a++) { const p = pts[a] * 3, x = S[p], y = S[p + 1], z = S[p + 2], q = (x * x + y * y + z * z) * I * I, k = q > 1e-6 ? 1 / Math.sqrt(Math.sqrt(1 + q * q)) : 1; P[p] = B[p] + x * k; P[p + 1] = B[p + 1] + y * k; P[p + 2] = B[p + 2] + z * k; }
    for (const a of areas) this.normals(a);
  }
  normals({tri, nv}) {
    const {rep, nor: N0} = this.data, G = this.data.facing, P = this.pos, T = this.now, N = this.nor;
    for (let a = 0; a < nv.length; a++) { const p = rep[nv[a]] * 3; T[p] = T[p + 1] = T[p + 2] = 0; }
    facing(P, tri, rep, T);
    for (let a = 0; a < nv.length; a++) {                                             // the file's normal, turned as far as the surface itself turned (from g to t)
      const i = nv[a] * 3, r = rep[nv[a]] * 3, l = 1 / (Math.sqrt(T[r] ** 2 + T[r + 1] ** 2 + T[r + 2] ** 2) || 1), tx = T[r] * l, ty = T[r + 1] * l, tz = T[r + 2] * l, gx = G[r], gy = G[r + 1], gz = G[r + 2], cx = N0[i], cy = N0[i + 1], cz = N0[i + 2];
      const sx = gx + tx, sy = gy + ty, sz = gz + tz, w = 1 + gx * tx + gy * ty + gz * tz; if (w < 0.05) continue; const u = (sx * cx + sy * cy + sz * cz) / w, v = 2 * (gx * cx + gy * cy + gz * cz); N[i] = cx - sx * u + tx * v; N[i + 1] = cy - sy * u + ty * v; N[i + 2] = cz - sz * u + tz * v;
    }
  }
  glow(name) {
    let g = this.glows.get(name); if (g) return g; g = new Float32Array(this.n); const s = this.at.get(name); let top = 0;
    if (s) for (const {i, d} of s.side.filter(Boolean)) for (let a = 0; a < i.length; a++) { const l = Math.hypot(d[a * 3], d[a * 3 + 1], d[a * 3 + 2]); if (l > g[i[a]]) g[i[a]] = l; if (l > top) top = l; }
    for (let k = 0; k < g.length; k++) { const x = g[k] / (top * 0.6 || 1); g[k] = x < 0.12 ? 0 : Math.min(1, (x - 0.12) / 0.88); } this.glows.set(name, g); return g;
  }
  dot() { return -1; }                                                                // the figure finds the place itself (findDot)
}
function facing(P, tri, rep, T) {
  for (let t = 0; t < tri.length; t += 3) {
    const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx;
    let r = rep[tri[t]] * 3; T[r] += x; T[r + 1] += y; T[r + 2] += z; r = rep[tri[t + 1]] * 3; T[r] += x; T[r + 1] += y; T[r + 2] += z; r = rep[tri[t + 2]] * 3; T[r] += x; T[r + 1] += y; T[r + 2] += z;
  }
}
// the points these shapes move, the points whose normals change with them, and the triangles around those
function movable(data, sides) {
  const n = data.nb, rep = data.rep, on = new Uint8Array(n), near = new Uint8Array(n), T = data.tri, tri = [], pts = [], nv = [];
  for (const s of sides) if (s) for (const k of s.i) on[k] = 1;
  for (let t = 0; t < T.length; t += 3) if (on[T[t]] || on[T[t + 1]] || on[T[t + 2]]) near[rep[T[t]]] = near[rep[T[t + 1]]] = near[rep[T[t + 2]]] = 1;
  for (let t = 0; t < T.length; t += 3) if (near[rep[T[t]]] || near[rep[T[t + 1]]] || near[rep[T[t + 2]]]) tri.push(T[t], T[t + 1], T[t + 2]);
  for (let i = 0; i < n; i++) { if (on[i]) pts.push(i); if (near[rep[i]] && data.seen[i]) nv.push(i); }
  if (!data.facing) {                                                                 // which way the surface itself looks at rest
    const G = data.facing = new Float32Array(n * 3); facing(data.base, T, rep, G); for (let i = 0; i < n * 3; i += 3) { const l = Math.hypot(G[i], G[i + 1], G[i + 2]); if (l) { G[i] /= l; G[i + 1] /= l; G[i + 2] /= l; } }
  }
  return {pts: Uint32Array.from(pts), nv: Uint32Array.from(nv), tri: Uint32Array.from(tri)};
}

// ------------------------------------------------------------------------------------------------ skin, cloth, eyes: the file's own pictures in this page's light
const LOOK = {
  // skin: the light goes a little way in (skinLight), pores that break the shine, creases are warm and dark, not grey
  skin: `
  float face = smoothstep(uEyeC.y - 2.3, uEyeC.y - 1.5, rp.y);
  gSkin = 1.0 - 0.15 * face; gRimM = mix(0.22, 0.1, face) * smoothstep(0.7, 1.0, vAo) * (1.0 - vShade);
  diffuseColor.rgb *= uTone * (0.965 + 0.05 * b3n(rp * 7.0) + 0.025 * b3n(rp * 26.0));
  diffuseColor.rgb *= mix(mix(vec3(0.46, 0.27, 0.24), vec3(0.78, 0.64, 0.6), face), vec3(1.0), smoothstep(0.05, 0.8, vAo));
  diffuseColor.rgb = mix(diffuseColor.rgb, dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722)) * vec3(1.42, 0.93, 0.68), smoothstep(0.0, 0.3, vShade) * 0.8);   // (the roots in the picture are grey)
  if (uLong > 0.5) {                                                                    // long hair combed back: its shade ends in fine streaks between the roots, warm where it is thin
    float ph = atan(rp.x, rp.y - uEyeC.y - 0.15), st = b3n(vec3(ph * 34.0, rp.z * 2.2, 3.0)) * 0.6 + b3n(vec3(ph * 85.0, rp.z * 3.0, 9.0)) * 0.4, sh = smoothstep(0.08 + 0.5 * st, 0.42 + 0.5 * st, vShade);
    diffuseColor.rgb = mix(diffuseColor.rgb * mix(vec3(1.0), vec3(0.6, 0.46, 0.38), sh), uDark, sh * sh * 0.92); gDull = sh;
  } else diffuseColor.rgb = mix(diffuseColor.rgb, uDark, vShade * 0.85);
  float pAA = 1.0 - smoothstep(0.2, 0.6, fwidth(rp.y * 90.0)), pore = b3n(rp * 90.0);
  gDH = vec2(dFdx(pore), dFdy(pore)) * 0.0012 * pAA;`,
  // cloth in one colour: only the light and dark of its picture stays, its colour is uTone. A fine knit: ribs down the body, loops across; from far away
  // only its soft, uneven colour is left
  wear: `
  gRimM = smoothstep(0.35, 0.9, vAo) * 0.32; gWrap = 0.4; vec3 wn = abs(normalize(vRestN)); float around = wn.x > wn.z ? rp.z : rp.x;
  float ux = around * 78.0, vv = rp.y * 96.0, near = 1.0 - smoothstep(0.14, 0.36, max(fwidth(ux), fwidth(vv))), rib = 0.5 + 0.5 * cos(ux * 6.2832), loops = 0.5 + 0.5 * cos(vv * 6.2832 + rib * 2.2), knit = mix(0.5, rib * 0.7 + loops * 0.3, near);
  float yarn = b3n(vec3(around * 34.0, rp.y * 7.0, 1.0)) * 0.5 + b3n(vec3(around * 12.0, rp.y * 46.0, 7.0)) * 0.5, soft = b3n(rp * 5.0);
  if (uTone.x < 1.0) { diffuseColor.rgb = uTone * (0.58 + 0.42 * dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722))) * (0.86 + 0.13 * knit + 0.07 * yarn + 0.07 * soft); gDH = vec2(dFdx(knit), dFdy(knit)) * 0.0009 * near; }
  diffuseColor.rgb *= mix(0.5, 1.0, smoothstep(0.02, 0.75, vAo));`,
  // eyes: their picture holds the iris only. The white is made here: a little warm, faint veins to the corners; the lids shade the eyeball
  eyes: `
  vec3 ed = (rp - vec3(sign(rp.x) * uEyeC.x, uEyeC.yz)) / uEyeC.w; gRimM = 0.0; float edge = smoothstep(0.35, 0.95, abs(ed.x));
  float vein = pow(1.0 - abs(2.0 * b3n(vec3(ed.x * 3.0, ed.y * 11.0 + 0.8 * b3n(rp * 60.0), sign(rp.x) * 4.0)) - 1.0), 14.0) * edge;
  vec3 white = mix(vec3(0.425, 0.39, 0.375), vec3(0.42, 0.28, 0.25), edge * 0.45) * (1.0 - 0.06 * b3n(rp * 14.0)); white = mix(white, vec3(0.42, 0.14, 0.12), vein * 0.35);
  float iris = smoothstep(0.02, 0.5, diffuseColor.a); diffuseColor = vec4(mix(white, diffuseColor.rgb * mix(0.55, 0.95, smoothstep(0.35, 1.0, diffuseColor.a)), iris), 1.0);
  diffuseColor.rgb *= mix(0.4, 1.0, smoothstep(0.7, 0.0, ed.y)) * mix(0.55, 1.0, smoothstep(1.0, 0.45, abs(ed.x))) * (1.0 - 0.75 * smoothstep(0.35, 1.0, uBlink));`,   // (between closing lids it is dark)
};
// the colour of the skin's own pictures comes out right in this page's warm light with a little more green and blue; amb: soft light from all around
const SKIN = {lucia: [0.98, 1.07, 1.18], jason: [0.81, 1.01, 1.08]}, AMB = {skin: 1.6, wear: 1.45, eyes: 1.1};
// where the dot of a part looks: [out, up, front]. What goes all the way round has a second one at the back: from every side there is one to see
const FACING = {thigh: [[0.3, 0, 0.95], [0.3, 0, -0.95]], 'upper arm': [[0.35, 0, 0.94], [0.35, 0, -0.94]], forearm: [[0.3, 0, 0.95], [0.3, 0, -0.95]], shoulder: [[0.5, 0.35, 0.79], [0.5, 0.35, -0.79]], neck: [[0.6, 0, 0.8], [0.6, 0, -0.8]],
  calf: [[0.45, 0, -0.89], [0.6, 0, 0.8]], obliques: [[0.85, 0, 0.53], [0.85, 0, -0.53]], hip: [[0.9, 0, 0.43], [0.9, 0, -0.43]], 'Thigh: upper width': [[0.9, 0, 0.43], [0.9, 0, -0.43]], 'Muscle: biceps': [[0.1, 0, 1]], 'Muscle: triceps': [[0.2, 0, -0.98]]};
const LIDS = 0.1;                                                                    // how far the lids are down at rest: in the file the eyes are wide open
// how far they are down now, 0 (as in the file) to 1 (shut). They lift when the eyes look up and sink when they look down (up: how far the eyes look up, whole: how far the lids can go, both as angles); shut: how far a blink is
export const lidAt = (up, whole, shut = 0) => { const rest = clamp(LIDS - 0.6 * up / (whole || 1), -0.3, 0.55); return rest + (1 - rest) * shut; };
const PICS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap'];                    // what the files bring along for skin, eyes and clothes

// env: {THREE, Figure, Kit, PARS (noise, bump, wipe), skinLight, skinDepthMaterial, strandMesh, solid (hair the page does not shine through), soft: the stage's soft shadow (soft.js)}
export function liveFigure(env) {
  THREE = env.THREE; const {Figure, Kit, PARS, skinLight, skinDepthMaterial, strandMesh, solid, soft} = env, V3 = THREE.Vector3, BA = THREE.BufferAttribute;

  function material(src, U, kind, tint, own, tone, head = false) {
    const skin = kind === 'skin', eyes = kind === 'eyes', m = new THREE.MeshPhysicalMaterial({color: 0xffffff, metalness: src.metalness ?? 0, roughness: src.roughness ?? 0.6, side: kind === 'wear' ? THREE.DoubleSide : THREE.FrontSide, ior: skin ? 1.4 : 1.5, specularIntensity: skin ? 0.75 : eyes ? 0.8 : 0.5});
    for (const k of PICS) if (src[k]) { m[k] = src[k]; m[k].anisotropy = 8; }
    if (src.normalScale) m.normalScale.copy(src.normalScale); if (head) { m.normalScale.multiplyScalar(0.6); m.side = THREE.DoubleSide; } m.shadowSide = kind === 'wear' ? THREE.DoubleSide : THREE.FrontSide;   // (between the lips the inside of the head is seen: dark)
    if (src.color) m.color.copy(src.color); const dye = tint && new THREE.Color().setRGB(tint[0] / 255, tint[1] / 255, tint[2] / 255, THREE.SRGBColorSpace); if (dye) tone = dye.toArray();
    if (skin) { m.sheen = 1; m.sheenRoughness = 0.35; m.sheenColor.setRGB(0.06, 0.032, 0.028); } if (kind === 'wear') { m.normalScale.multiplyScalar(0.6); m.sheen = 1; m.sheenRoughness = 0.6; m.sheenColor.copy(dye || m.color).multiplyScalar(0.35); m.metalness = 0; }
    if (eyes) { m.clearcoat = 1; m.clearcoatRoughness = 0.05; m.roughness = 0.35; m.roughnessMap = null; m.normalScale.multiplyScalar(0.2); }
    if (skin) tone = own.map((v, k) => v * (tone ? tone[k] : 1));
    const T = {uTone: {value: new THREE.Vector3(...(tone || [1, 1, 1]))}};
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, U, T, soft.uniforms); sh.fragmentShader = soft.into(sh.fragmentShader, {normal: 'gNs'});
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
attribute float ao, glowA, glowB, shade${head ? ', lid' : ''}; attribute vec3 breath; uniform float uGlowMix, uBreath, uBlink; uniform vec4 uEyeC; varying float vAo, vGlow, vShade; varying vec3 vRest, vRestN;`)
        .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>' + (head ? '\nfloat lidA = lid * uBlink; mat2 lidR = mat2(cos(lidA), sin(lidA), -sin(lidA), cos(lidA)); objectNormal.yz = lidR * objectNormal.yz;' : ''))   // the lids turn around the eyeball
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position; vRestN = normal; vAo = ao; vShade = shade; vGlow = mix(glowA, glowB, uGlowMix); transformed += uBreath * breath;' + (head ? ' if (lid != 0.0) transformed.yz = uEyeC.yz + lidR * (transformed.yz - uEyeC.yz);' : ''));
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
uniform float uTime, uFade, uFadeDir, uGlowAmt, uScanT, uDim, uLong, uBlink; uniform vec2 uScanY, uAmb; uniform vec3 uGlowCol, uTone, uDark; uniform vec4 uEyeC; varying float vAo, vGlow, vShade; varying vec3 vRest, vRestN; float gSkin = 0.0, gWrap = 0.0, gRimM = 1.0, gDull = 0.0; vec2 gDH = vec2(0.0); vec3 gNs = vec3(0.0);
${PARS}`)
        .replace('#include <lights_physical_pars_fragment>', skinLight(true))
        .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (uFade < 0.999 && b3Wipe(vRest) < 0.0) discard;')
        .replace('#include <color_fragment>', `#include <color_fragment>
{ vec3 rp = vRest;${LOOK[kind]}
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.08, 0.88, 1.06), vGlow * uGlowAmt * 0.4) * uDim; }`)
        .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>' + (skin ? '\nmaterial.specularColor *= 1.0 - 0.9 * gDull; material.sheenColor *= 1.0 - gDull;' : ''))   // (skin under hair does not shine)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{ ${kind === 'skin' ? 'float lit = 1.0 + 0.35 * smoothstep(uEyeC.y - 2.3, uEyeC.y - 1.5, vRest.y);' : 'float lit = 1.0;'} vec3 lw = vec3(0.2126, 0.7152, 0.0722); float il = dot(reflectedLight.indirectDiffuse, lw) / max(1e-4, dot(diffuseColor.rgb, lw));   // the room is violet: on ${kind === 'wear' ? 'cloth' : 'skin'} most of that colour goes, or it looks grey
  reflectedLight.indirectDiffuse = mix(reflectedLight.indirectDiffuse, diffuseColor.rgb * il * vec3(1.05, 1.0, 0.96), uAmb.y) * lit * uAmb.x * ${AMB[kind].toFixed(2)}; }`)
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\ngNs = nonPerturbedNormal; normal = b3Bump(-vViewPosition, normal, gDH, faceDirection);')
        .replace('#include <opaque_fragment>', (head ? 'if (!gl_FrontFacing) outgoingLight = vec3(0.012, 0.004, 0.004);\n' : '') + '#include <opaque_fragment>')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
${eyes ? `{ vec3 r = reflect(-normalize(vViewPosition), normal); totalEmissiveRadiance += vec3(0.8, 0.79, 0.77) * smoothstep(0.13, 0.08, abs(r.x + 0.34)) * smoothstep(0.17, 0.11, abs(r.y - 0.27)) * step(0.0, r.z); }   // a window in the eye
` : ''}{ float gl = vGlow * uGlowAmt; if (gl > 0.002) { float fr = pow(1.0 - abs(dot(normal, normalize(vViewPosition))), 2.2), sy = mix(uScanY.x, uScanY.y, uScanT), scan = exp(-pow((vRest.y - sy) / 0.085, 2.0)) + 0.35 * exp(-pow((vRest.y - sy) / 0.4, 2.0));
  totalEmissiveRadiance += uGlowCol * gl * ((0.08 + 0.6 * fr) * (0.86 + 0.14 * sin(uTime * 3.6)) + 0.5 * scan); } }`);
    };
    m.customProgramCacheKey = () => 'b3live-' + kind + head; m.userData.tone = T.uTone.value;
    return m;
  }

  // how the figure stands: the file's own stance with the arms down beside the body
  function stand(k) {
    const W = k.relW.map(q => q.clone()), ix = k.ix;
    for (const [s, g] of [['l', 1], ['r', -1]]) {
      k.arm(W, s, g, {clav: -1, up: [0.21, -0.975, -0.06], fore: [0.1, -0.965, 0.24], hand: [0.02, -0.965, 0.26], palm: [-0.95, 0, -0.3], curl: [0, 0, 0], spreadCurl: 0, close: 0, keepThumb: true});
      for (const n of ['thumb_01_', 'thumb_02_', 'thumb_03_']) W[ix[n + s]].copy(W[ix['hand_' + s]]);
    }
    return k.local(W).map(q => q.toArray());
  }
  // soft parts: hz how fast they swing back, z how soon they rest, most: the farthest they go (decimetres: 0.05 is 5 mm)
  const SOFT = [['butt_l', 2.5, 0.34, 0.045, 'Weight: butt'], ['butt_r', 2.5, 0.34, 0.045, 'Weight: butt'], ['breast_l', 2.3, 0.36, 0.04, ''], ['breast_r', 2.3, 0.36, 0.04, ''], ['belly', 3, 0.5, 0.025, 'Weight: belly']];

  return class LiveFigure extends Figure {
    constructor(data, who, U0) {
      super(data, who, U0); this.live = true;
      this.soft = SOFT.map(([name, hz, z, most, slider]) => ({i: this.kit.ix[name], w: hz * 2 * Math.PI, z, most, slider, x: new V3(), v: new V3(), was: null, vel: new V3(), sv: 0}));
      this.tail = [1, 2, 3].map(k => ({i: this.kit.ix['tail_0' + k], hz: [1.9, 1.6, 1.4][k - 1], a: {x: 0, v: 0}, b: {x: 0, v: 0}, was: null, vel: new V3()}));
      this.hairOn();
    }
    newShape() { return new LiveShape(this.data, this.who); }
    newKit() {
      const {data, who} = this, b = data.bodies[who];
      if (!b.pose) { b.pose = {relaxed: data.bones.map(() => [0, 0, 0, 1])}; const k = new Kit(data, who); k.palmSign = 1; b.pose.relaxed = stand(k); }
      return new Kit(data, who);
    }
    fixed(kit) {                                                                        // (a second figure of the same character, for pictures, shares all of this)
      if (this.data.still) return this.data.still; const D = this.data, n = D.nb, ix = kit.ix, P = D.base, bone = D.bone, w = D.bonew, J = kit.J, set = l => new Set(l.map(k => ix[k])), trunk = set(['pelvis', 'spine_01', 'spine_02', 'spine_03', 'belly', 'butt_l', 'butt_r', 'breast_l', 'breast_r', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r']);
      const shY = J[ix.upperarm_l].y - 0.35, body = [], arms = {l: [], r: []}, legs = [], arm = s => new Set(D.bones.filter(b => b.endsWith('_' + s) && /^(lowerarm|hand|index|middle|ring|pinky|thumb)/.test(b)).map(b => ix[b])), A = {l: arm('l'), r: arm('r')};
      const m = this.b.mark; let tipI = 0, tipD = 1e9;
      for (let i = 0; i < n; i++) {
        const b = bone[i * 4], y = P[i * 3 + 1], d = (P[i * 3] - m.tip[0]) ** 2 + (y - m.tip[1]) ** 2 + (P[i * 3 + 2] - m.tip[2]) ** 2; if (d < tipD && i < D.skin) { tipD = d; tipI = i; }
        if (!D.seen[i]) continue;
        if (trunk.has(b) && w[i * 4] > 0.4 && y < shY) body.push(i); if (b === ix.thigh_l && P[i * 3] > 0) legs.push(i);
        for (const s of ['l', 'r']) if (A[s].has(b) || (b === ix['upperarm_' + s] && Math.hypot(P[i * 3] - J[b].x, y - J[b].y, P[i * 3 + 2] - J[b].z) > 1.5)) arms[s].push(i);
      }
      const thin = (a, q) => { const k = Math.max(1, Math.ceil(a.length / q)); return Uint32Array.from(a.filter((_, i) => i % k === 0)); };
      return D.still = {attrs: ['skinIndex', 'skinWeight', 'uv', ...(D.uv1 ? ['uv1'] : []), 'ao', 'breath', 'shade', 'lid'], lid: new BA(D.lid, 1), uv1: D.uv1 && new BA(D.uv1, 2), shade: new BA(D.hair?.shade || new Float32Array(n), 1), index: new BA(D.tri, 1), skinIndex: new BA(bone, 4), skinWeight: new BA(w, 4), uv: new BA(D.uv, 2), ao: new BA(D.ao, 1), breath: new BA(D.breath, 3),
        w, hem: null, dress: null, dotC: new Map(), P0: P, N0: D.nor, body: thin(body, 1100), arms: {l: thin(arms.l, 260), r: thin(arms.r, 260)}, legs: thin(legs, 500), tipI, region: D.region};
    }
    paint(U0) {
      const {b, data, geo} = this, e = b.eye[0];
      this.U = Object.assign({}, U0, {uFade: {value: 1}, uFadeDir: {value: 1}, uFadeY: {value: new THREE.Vector2()}, uGlowMix: {value: 0}, uGlowAmt: {value: 0}, uScanY: {value: new THREE.Vector2(0, 1)}, uDim: {value: 1}, uAmb: {value: new THREE.Vector2(0.72, 0.8)}, uBreath: {value: 0}, uBlink: {value: LIDS}, uBrow: {value: 0}, uDark: {value: new THREE.Vector3(...(data.hair?.dark || [0, 0, 0]))}, uLong: {value: data.hair?.count.tail ? 1 : 0}, uEyeC: {value: new THREE.Vector4(...e)}});
      data.groups.forEach((g, i) => geo.addGroup(g.start, g.count, i)); this.mat = this.twin();
      this.mesh = new THREE.SkinnedMesh(geo, this.mat); this.mesh.bind(this.skeleton, new THREE.Matrix4()); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.customDepthMaterial = skinDepthMaterial(this.U);
    }
    twin() { const D = this.data; return D.groups.map(g => material(D.mats[g.mat], this.U, g.wear ? 'wear' : ['upper', 'lower', 'head'].includes(g.name) ? 'skin' : g.name, D.tints[g.name], SKIN[this.who], g.name === 'lower' ? D.toneL : null, g.name === 'head')); }
    makeEyes() { return ['eye_l', 'eye_r'].map(n => this.bones[this.kit.ix[n]]); }     // its own eyeballs: the stage turns these two bones to the camera
    dress() {}                                                                          // real clothes: they are part of the shape
    hairOn() {
      const H = this.data.hair, parts = []; if (!H) return;
      const add = (A, root, tip, extra, shade) => { if (!A) return; const p = strandMesh(THREE, A, {extra, C: H.C}); p.mesh.geometry = A.geo ||= p.mesh.geometry; solid(p.mesh); Object.assign(p.uniforms, soft.uniforms); p.mesh.material.fragmentShader = soft.into(p.mesh.material.fragmentShader, {hair: true}); p.uniforms.uRoot.value.setRGB(...root); p.uniforms.uTip.value.setRGB(...tip); p.mesh.bind(this.skeleton, new THREE.Matrix4()); p.mesh.castShadow = shade; this.group.add(p.mesh); parts.push(p); if (A.cuts) thin(p, A.cuts); };
      // far away a strand is thinner than a pixel: fewer and wider ones look the same there and cost much less; the shadow needs few
      const thin = (p, cuts) => {
        const was = p.mesh.onBeforeRender, g = p.mesh.geometry, W = p.uniforms.uWide, use = k => { g.setDrawRange(0, cuts[Math.max(1, Math.round(clamp(k, 0, 1) * 32))]); W.value = Math.pow(1 / clamp(k, 0.1, 1), 0.8); }, at = new V3();
        p.mesh.onBeforeRender = (r, s, cam) => { was(r); at.setFromMatrixPosition(this.bones[this.kit.ix.head].matrixWorld).applyMatrix4(cam.matrixWorldInverse); use(Math.max(0.3, 0.0115 * cam.projectionMatrix.elements[5] * 0.5 * p.uniforms.uPx.value / Math.max(1, -at.z) / 1.6)); };
        p.mesh.onBeforeShadow = () => use(0.22);
      };
      const dark = [0.012, 0.008, 0.006]; add(H.hair, dark, dark, {spec: 1}, true); add(H.brows, dark, dark, {spec: 0.3}, false); add(H.lashes, dark, dark, {spec: 0.2}, false);   // hair and brows have their own colours
      this.attach.hair = {_meshes: parts.map(p => p.mesh), follow() {}, update(dt, t) { for (const p of parts) p.uniforms.uTime.value = t; }, dispose() { for (const p of parts) { p.mesh.geometry.dispose(); p.mesh.material.dispose(); p.mesh.customDepthMaterial?.dispose(); p.tex.dispose(); } }};
    }
    // the dots of a slider: the points of its area that stand out most, on what is seen (cloth or skin): one on each side, and for some the same at the back
    findDot(name) {
      const sh = this.shape; if (!sh.at.has(name)) return [-1, -1];
      const g = sh.glow(name), P = this.st.P0, N = this.st.N0, seen = this.data.seen, n = this.n, c = [0, 0, 0], d = [0, 0, 0]; let sw = 0;
      for (let i = 0; i < n; i++) { const w = g[i] ** 2; if (w < 0.12 || P[i * 3] < -0.02 || !seen[i]) continue; for (let k = 0; k < 3; k++) { c[k] += P[i * 3 + k] * w; d[k] += N[i * 3 + k] * w; } sw += w; }
      if (!sw) return [-1, -1]; const l = Math.hypot(...d) || 1, known = FACING[name] || FACING[SLIDERS[name]?.part];
      if (known === FACING.thigh) { const {J, ix} = this.kit; ['x', 'y', 'z'].forEach((k, i) => { c[i] = (0.45 * J[ix.thigh_l][k] + 0.55 * J[ix.calf_l][k]) * sw; }); }   // (clothes have more points than skin: the middle of all points would be the hem of the shorts)
      return (known || [d.map(v => v / l)]).flatMap(to => {
        let best = -1, bs = -1e9;
        for (let i = 0; i < n; i++) {
          if (g[i] < (known ? 0.35 : 0.5) || P[i * 3] < -0.02 || !seen[i]) continue; let al = 0, fa = 0, r = 0; for (let k = 0; k < 3; k++) { const q = P[i * 3 + k] - c[k] / sw; al += q * to[k]; fa += N[i * 3 + k] * to[k]; r += q * q; }
          const s = al - (known ? 1.1 : 0.45) * Math.sqrt(Math.max(0, r - al * al)) + 0.3 * g[i] + (known ? 0.9 : 0.25) * fa; if (s > bs) { bs = s; best = i; }
        }
        if (best < 0) return [-1, -1]; let twin = best, bd = 1e9; for (let i = 0; i < n; i++) { if (!seen[i] || g[i] < 0.3) continue; const q = (P[i * 3] + P[best * 3]) ** 2 + (P[i * 3 + 1] - P[best * 3 + 1]) ** 2 + (P[i * 3 + 2] - P[best * 3 + 2]) ** 2; if (q < bd) { bd = q; twin = i; } }
        return [best, twin];
      });
    }
    animate(t, dt, m) {
      const moving = super.animate(t, dt, m), still = !m.idle || m.reduced;
      this.U.uBreath.value = still ? 0 : 0.02 * Math.sin(t * 2 * Math.PI / 4.6);
      const blink = this.eyesAlive(t, still); return this.softly(dt, m, still) || blink || moving;
    }
    // a blink every few seconds (now and then two), and small moves of the eyes: nobody looks at one point without them
    eyesAlive(t, still) {
      const b = this.lids ||= {at: -9, next: t + 1.5, turn: 0}, look = this.look ||= {x: 0, y: 0}; let u = 0;
      if (still) look.x = look.y = 0;
      else {
        if (t > b.next) { b.at = t; b.next = t + (Math.random() < 0.14 ? 0.42 : 2.4 + 4 * Math.random()); }
        if (t > b.turn) { b.turn = t + 0.6 + 2 * Math.random(); look.x = (Math.random() - 0.5) * 0.05; look.y = (Math.random() - 0.5) * 0.026; }
        const s = t - b.at; u = s < 0 || s > 0.3 ? 0 : s < 0.08 ? s / 0.08 : s < 0.11 ? 1 : (0.3 - s) / 0.19; u = u * u * (3 - 2 * u);
      }
      this.shut = u; this.lidsTo(this.up || 0); return u > 0;
    }
    lidsTo(up) {
      const k = lidAt(up, this.data.lidMost, this.shut), turn = k * (this.data.lidMost || 1) / 2; this.up = up; this.U.uBlink.value = k;
      for (const n of ['lid_l', 'lid_r']) this.bones[this.kit.ix[n]].quaternion.set(Math.sin(turn), 0, 0, Math.cos(turn));
    }
    // soft parts and the tail swing a little after the body: from its own movement, from turning the figure, and when a size changes. All of it stops with reduced motion
    softly(dt, m, still) {
      const {kit, bones, Wq, Wt} = this, J = kit.J, up = this.data.parent, v = this.tmp.v, a = this.sa ||= new V3(), q = this.tmp.q, W = this.turnW || 0; let busy = false;
      const spinA = still || !dt ? 0 : clamp((m.spin - W) / Math.max(dt, 0.008), -60, 60); this.turnW = still ? 0 : m.spin || 0;
      for (const s of this.soft) {
        const p = up[s.i], B = bones[s.i], rest = v.copy(J[s.i]).sub(J[p]);
        if (still || !dt) { s.x.set(0, 0, 0); s.v.set(0, 0, 0); s.was = null; s.sv = 0; B.position.copy(rest); continue; }
        const at = (s.at ||= new V3()).copy(rest).applyQuaternion(Wq[p]).add(Wt[p]); s.was ||= at.clone();
        a.copy(at).sub(s.was).divideScalar(Math.max(dt, 1 / 120)); s.was.copy(at); const k = 1 - Math.exp(-dt * 22), ax = (a.x - s.vel.x) * k, ay = (a.y - s.vel.y) * k, az = (a.z - s.vel.z) * k; s.vel.x += ax; s.vel.y += ay; s.vel.z += az;
        // the figure turns under the camera: what is soft lags behind (tangential) and is drawn out a little (centrifugal)
        const fx = -spinA * at.z * 0.45 + W * W * at.x * 0.3, fz = spinA * at.x * 0.45 + W * W * at.z * 0.3, h = dt / 4, w2 = s.w * s.w, c = 2 * s.z * s.w;
        s.v.x -= ax; s.v.y -= ay; s.v.z -= az;
        if (s.slider) { const sv = this.shape.at.get(s.slider)?.v || 0, dv = (sv - s.sv) * 0.05; s.sv = sv; s.v.y -= dv; s.v.z += (at.z < 0 ? dv : -dv); }
        for (let i = 0; i < 4; i++) { s.v.x += (fx - w2 * s.x.x - c * s.v.x) * h; s.v.y += (-w2 * s.x.y - c * s.v.y) * h; s.v.z += (fz - w2 * s.x.z - c * s.v.z) * h; s.x.addScaledVector(s.v, h); }
        const l = s.x.length(), lim = l > 1e-5 ? s.most * Math.tanh(l / s.most) / l : 1; if (l > 2.5e-3 || s.v.lengthSq() > 6e-4) busy = true;                              // (what breathing alone moves is no reason for more pictures a second)
        B.position.copy(a.copy(s.x).multiplyScalar(lim).applyQuaternion(q.copy(Wq[p]).invert())).add(rest.copy(J[s.i]).sub(J[p]));
      }
      // the tail hangs from the head: three short pendulums
      for (const s of this.tail) {
        const p = up[s.i], B = bones[s.i]; if (still || !dt) { s.a.x = s.a.v = s.b.x = s.b.v = 0; s.was = null; B.quaternion.identity(); continue; }
        const at = (s.at ||= new V3()).copy(J[s.i]).sub(J[p]).applyQuaternion(Wq[p]).add(Wt[p]); s.was ||= at.clone(); a.copy(at).sub(s.was).divideScalar(Math.max(dt, 1 / 120)); s.was.copy(at);
        const k = 1 - Math.exp(-dt * 18), ax = (a.x - s.vel.x) * k, az = (a.z - s.vel.z) * k; s.vel.x += ax; s.vel.z += az; const w = s.hz * 2 * Math.PI, c = 0.36 * w, h = dt / 4;
        const fx = -spinA * at.z * 0.5 + W * W * at.x * 0.4, fz = spinA * at.x * 0.5 + W * W * at.z * 0.4; s.a.v -= ax * 0.5; s.b.v -= az * 0.5;
        for (let i = 0; i < 4; i++) { s.a.v += (fx * 0.5 - w * w * s.a.x - c * s.a.v) * h; s.b.v += (fz * 0.5 - w * w * s.b.x - c * s.b.v) * h; s.a.x += s.a.v * h; s.b.x += s.b.v * h; }
        const x = 0.4 * Math.tanh(s.a.x / 0.4), z = 0.3 * Math.tanh(s.b.x / 0.3); if (Math.abs(x) + Math.abs(z) > 8e-3 || Math.abs(s.a.v) + Math.abs(s.b.v) > 0.04) busy = true;
        this.tmp.e.set(-z, 0, x); B.quaternion.setFromEuler(this.tmp.e);
      }
      return busy;
    }
  };
}
