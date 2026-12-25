// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Tattoos on the game's own figure (the Look builder, Trial, 2026-12-17). Astra XO, GPL-3.0.
// The Body Editor's tattoo layer (body3d/ink.js: what is ink in a picture, the places on each body part, the shader) on
// the body ui/stage3d.js shows. ink.js takes the figure's points, joints and marks from its own body file; here they are read from
// the model on the stage, in the pose it was made in, so the ink moves with the skin. As there: the body part is known, the spot is not.
//
//   const ink = new GameInk(THREE, id => url)   .wear(root, who, clothes)   the body now on the stage (again only for
//                                             another one); clothes: the roots of what is worn, which hang in the body and are no skin
//   await ink.set(who, [{id, zone}])            as in ink.js       .step(1)   at once, without the fade
import {Ink} from './body3d/ink.js';
export {InkMap} from './stage3d-inkmap.js';                                    // (2026-12-24: where the game has them; this file: the few its list does not place)

const JOINTS = {neck_01: 'SKEL_Neck1', head: 'SKEL_Head'};
for (const [s, S] of [['l', 'L'], ['r', 'R']]) for (const [k, g] of [['upperarm', 'UpperArm'], ['lowerarm', 'Forearm'], ['hand', 'Hand'], ['thigh', 'Thigh'], ['calf', 'Calf'], ['foot', 'Foot']]) JOINTS[`${k}_${s}`] = `SKEL_${S}_${g}`;
const MARKS = {lucia: {waist: .27, tip: .63}, jason: {waist: .27, tip: .6}};   // between hip and neck, as on the Body Editor's two bodies
// Lucia's chest and back as ink.js's TRUNK: first where the stage's grey stand-in vest and shorts leave skin (the midriff, above the vest)
const LUCIA = {torso: [[0, 0, 'waist', .67, 1.5, .72], [0, 0, 'neck', -.6, 1.5, .6], [65, 0, 'waist', .67, .9, .72], [-65, 0, 'waist', .67, .9, .72], [0, 0, 'waist', -.45, 1.1, .8]],
  back: [[180, 0, 'waist', .67, 2, .74], [180, 0, 'neck', -.5, 1.7, .75], [125, 0, 'waist', .67, .9, .72], [-125, 0, 'waist', .67, .9, .72], [180, 0, 'waist', -.5, 1.6, .8]]};
const DM = 10;                                                                  // the game's metres in ink.js's decimetres

export class GameInk extends Ink {
  constructor(THREE, url) { super(THREE, null, url); this.root = null; this.trunk = {...this.trunk, lucia: LUCIA}; }
  wear(root, who, clothes = []) {
    if (this.root === root) return;
    const skin = [], at = {};
    const walk = o => {
      if (clothes.includes(o)) return;
      if (o.isSkinnedMesh && o.userData.sgLayer) {
        skin.push(o);
        o.skeleton.bones.forEach((b, i) => { at[b.name] ||= new this.T.Vector3().setFromMatrixPosition(o.skeleton.boneInverses[i].clone().invert()).multiplyScalar(DM).toArray(); });
      }
      o.children.forEach(walk);
    };
    walk(root);
    const bones = Object.keys(JOINTS), joint = bones.map(k => at[JOINTS[k]]);
    if (!skin.length || joint.some(j => !j)) throw new Error('stage3d-ink: not a body with the known joints');
    const hip = joint[bones.indexOf('thigh_l')][1], long = joint[bones.indexOf('neck_01')][1] - hip, y = k => hip + long * MARKS[who][k];
    const all = skin.map(o => {
      const H = globalThis.Stage3DFit?.home || (a => a), p = H(o.geometry.attributes.position), n = H(o.geometry.attributes.normal), P = new Float32Array(p.count * 3), N = new Float32Array(p.count * 3);   // (the rest points: the body sliders move the skin, ui/stage3d-body.js)
      for (let i = 0; i < p.count; i++) { P.set([p.getX(i) * DM, p.getY(i) * DM, p.getZ(i) * DM], i * 3); N.set([n.getX(i), n.getY(i), n.getZ(i)], i * 3); }
      o.geometry.setAttribute('inkAt', new this.T.BufferAttribute(P, 3));
      // (2026-12-24 beside ui/stage3d-inkmap.js on the same skin: each layer adds its own lines and leaves the other's)
      for (const m of [].concat(o.material)) {
        m.userData ||= {}; if (m.userData.s3dInk === this) continue;
        const before = m.onBeforeCompile, key = m.customProgramCacheKey; m.userData.s3dInk = this;
        m.onBeforeCompile = (s, r) => { before?.call(m, s, r); this.paint(s); }; m.customProgramCacheKey = () => (key ? key.call(m) : '') + '|stage3d-ink'; m.needsUpdate = true;
      }
      return {P, N};
    });
    const join = k => { const out = new Float32Array(all.reduce((a, x) => a + x[k].length, 0)); let i = 0; for (const x of all) { out.set(x[k], i); i += x[k].length; } return out; };
    this.data = {bones, bodies: {[who]: {joint, mark: {waist: y('waist'), tip: [0, y('tip'), 0]}}}};
    this.places.clear(); this.bases.set(who, {P: join('P'), N: join('N')}); this.root = root;
  }
  // 2026-12-22: 'legs' (both legs) and 'lleg'/'rleg' share the places of a leg. ink.js counts each body part on its own, so a tattoo on both
  // legs was drawn on the very spot of the first one on the left and on the right leg (seen: two drawings on one thigh). Here each leg
  // place is given once, in the order of the list; what finds no place is 'more' as before.
  slots(who, zone) { return zone.startsWith('@') ? [this.one[zone]] : super.slots(who, zone); }
  async set(who, list) {
    this.one = {}; const free = {l: [...super.slots(who, 'lleg')], r: [...super.slots(who, 'rleg')]}, out = [], more = [];
    // 2026-12-23 a leg tattoo keeps the place it had (as ink.js set): the ones that had a place take it again first, then the new ones
    const had = new Map(); if (this.who === who) for (const x of this.list) if (/^(legs|lleg|rleg)$/.test(x.zone)) had.set(x.id, [...(had.get(x.id) || []), x.at.point]);
    const take = (x, sides, old) => {
      const at = sides.map(k => old ? free[k].findIndex(a => old.includes(a.point)) : free[k].length ? 0 : -1);
      if (at.some(i => i < 0)) return false;
      sides.forEach((k, j) => { const z = '@' + k + out.length; this.one[z] = free[k].splice(at[j], 1)[0]; out.push({id: x.id, zone: z, was: x.zone}); });
      return true;
    };
    const sidesOf = x => x.zone === 'legs' ? ['l', 'r'] : x.zone === 'lleg' ? ['l'] : x.zone === 'rleg' ? ['r'] : null, again = new Set();
    for (const x of list) { const sides = sidesOf(x); if (sides && had.has(x.id) && take(x, sides, had.get(x.id))) again.add(x); }
    for (const x of list) { const sides = sidesOf(x); if (!sides) out.push(x); else if (!again.has(x) && !take(x, sides)) more.push(x.id); }
    const r = await super.set(who, out), back = new Map(out.filter(x => x.was).map(x => [x.zone, x.was]));
    for (const x of this.list) if (back.has(x.zone)) x.zone = back.get(x.zone);         // the body part again for whoever reads the list
    if (r) { for (const id of more) if (!r.more.includes(id)) r.more.push(id); r.drawn = list.map(x => x.id).filter((id, i, a) => r.drawn.includes(id) && a.indexOf(id) === i); }
    return r;
  }
  paint(s) { this.patch(s); s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = inkOn(diffuseColor.rgb);'); }
}
