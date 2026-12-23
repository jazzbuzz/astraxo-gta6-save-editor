// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Body Editor (Trial, issue 32): our own figure (body3d.bin, shown when the real one cannot load) by the same rule as the real one (moves.js):
// each of the 35 sliders moves its own part of the body, far enough to be seen, and next to nothing else.
// The file itself stays as it is: its shapes are weighted here, once, when a figure is made. core.js takes data.sides[who] when it is there.
import {Shape} from './core.js';
import {field, NEAR, places, SLIDERS} from './moves.js';
import {neighbours, smooth, within} from './rig.js';

const LEAST = 0.1, MOST = 3.5;                                                        // a slider's end moves its part 10 mm at least; no shape is made more than 3.5 times as strong
const BESIDE = {...NEAR, hip: {butt: 0.4, thigh: 0.3, belly: 0.2, obliques: 0.35}};   // (this figure's hip shapes reach far down the thighs)
export function tune(data, who) {
  if (data.sides?.[who]) return data;
  const S = new Shape(data, who), n = data.nb, P = S.base, twin = data.twin, one = Int32Array.from({length: n}, (_, i) => i), nbh = neighbours(data.tri, one, n, P), all = {}, keep = new Map();
  const area = smooth(Float32Array.from(data.get(who + '.region')), 12, one, nbh, 12), hold = part => { let k = keep.get(part); if (!k) keep.set(part, k = within(new Float32Array(n * 3).fill(1), area, part, BESIDE[part])); return k; };   // how much of its move each point keeps
  for (const [name, {side}] of S.at) {
    const s = SLIDERS[name]; if (!s) continue;
    all[name] = side.map((x, end) => {
      const made = end ? s.down : s.up;
      if (made?.shift) return halves(byHand(data, who, S, made, one, nbh), P, twin);   // the hips' height: the file's own shape moved the belly and the thighs instead
      if (!x) return x; const K = s.near || /^(Butt|Thigh)/.test(name) ? hold(s.part) : null, d = Float32Array.from(x.d); let top = 0;
      for (let a = 0; a < x.i.length; a++) { const k = K ? K[x.i[a] * 3] : 1; for (let c = 0; c < 3; c++) d[a * 3 + c] *= k; top = Math.max(top, Math.hypot(d[a * 3], d[a * 3 + 1], d[a * 3 + 2]) * x.k); }
      return {i: x.i, d, k: x.k * Math.min(MOST, Math.max(1, LEAST / (top || 1)))};
    });
  }
  (data.sides ||= {})[who] = all; return data;
}
// a move made by hand (moves.js) on this figure: it needs each point's share of each bone
function byHand(data, who, S, side, one, nbh) {
  const n = data.nb, nb = data.bones.length, all = new Float32Array(n * nb), {bone, bonew} = data; for (let i = 0; i < n; i++) { let s = 0; for (let k = 0; k < 4; k++) s += bonew[i * 4 + k]; for (let k = 0; k < 4; k++) all[i * nb + bone[i * 4 + k]] += bonew[i * 4 + k] / (s || 1); }
  const F = field(side, places({n, nb, P: S.base, all, rep: one}, S.nor, data.bodies[who].joint, Object.fromEntries(data.bones.map((b, i) => [b, i]))), who); return smooth(F, 3, one, nbh, 20);
}
// as the file keeps a shape: the points of the left half and of the middle line, the right half is their mirror
function halves(F, P, twin) {
  const i = [], d = []; for (let k = 0; k < twin.length; k++) { if (twin[k] !== k && (P[k * 3] < 0 || (P[k * 3] === 0 && twin[k] < k))) continue; const [x, y, z] = F.subarray(k * 3, k * 3 + 3); if (x * x + y * y + z * z > 1e-6) { i.push(k); d.push(twin[k] === k ? 0 : x, y, z); } }
  return {i: Uint16Array.from(i), d: Float32Array.from(d), k: 0.75};   // (its waistband sits higher on the hips than the real one's: a little less)
}
