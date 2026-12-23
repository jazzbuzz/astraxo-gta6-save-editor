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
      const p = o.geometry.attributes.position, n = o.geometry.attributes.normal, P = new Float32Array(p.count * 3), N = new Float32Array(p.count * 3);
      for (let i = 0; i < p.count; i++) { P.set([p.getX(i) * DM, p.getY(i) * DM, p.getZ(i) * DM], i * 3); N.set([n.getX(i), n.getY(i), n.getZ(i)], i * 3); }
      o.geometry.setAttribute('inkAt', new this.T.BufferAttribute(P, 3));
      for (const m of [].concat(o.material)) { m.onBeforeCompile = s => this.paint(s); m.customProgramCacheKey = () => 'stage3d-ink'; m.needsUpdate = true; }
      return {P, N};
    });
    const join = k => { const out = new Float32Array(all.reduce((a, x) => a + x[k].length, 0)); let i = 0; for (const x of all) { out.set(x[k], i); i += x[k].length; } return out; };
    this.data = {bones, bodies: {[who]: {joint, mark: {waist: y('waist'), tip: [0, y('tip'), 0]}}}};
    this.places.clear(); this.bases.set(who, {P: join('P'), N: join('N')}); this.root = root;
  }
  paint(s) { this.patch(s); s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = inkOn(diffuseColor.rgb);'); }
}
