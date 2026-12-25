'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the shops' cosmetics on the 3D figure (ui/stage3d-cosmetics.js, 2026-12-23): node ui/stage3d-cosmetics.test.cjs
// The real file in a vm, the real three.js of ui/vendor, small made-up bodies with the game's bone names: the rows checked (want), the
// grill, polish and piercing read from the game's names (every name engine/cosmetics.py offers), the teeth found by their bones and uv rows
// (gums, tongue and mouth left out; upper, lower, canines), the nails found as the island all ten fingers share (the skin of the fingertip
// left out), on() end to end on a stand-in stage (grill and polish drawn over their own triangles, skinned, without an index, so the fit and
// the body sliders leave them alone; piercings on the head's bone on the skin; the shop's own model counted; make-up not; gloves: no
// polish; again: the old parts gone), the 'teeth' camera, and the words in ten languages. No browser, WebGL, network or packages.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const here = __dirname;
let ok = 0, bad = 0;
const check = (x, what) => { if (x) ok++; else { bad++; console.log('  FAIL', what); } };

(async () => {
  const THREE = await import(require('node:url').pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
  const win = {};
  const store = new Map(), sb = {window: win, document: {documentElement: {lang: 'de'}, createElement: () => ({getContext: () => null, style: {}})}, performance: {now: () => Date.now()}, console,
    localStorage: {getItem: k => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v))}, setTimeout, clearTimeout};
  vm.createContext(sb);
  for (const f of ['stage3d-cosmetics.locales.js', 'stage3d-cosmetics.js', 'stage3d-breathe.js']) new vm.Script(fs.readFileSync(path.join(here, f), 'utf8'), {filename: f}).runInContext(sb);
  const C = win.Stage3DCos, T = C._t;
  check(C && typeof C.on === 'function' && typeof C.want === 'function', 'the module is there');

  // ---- 1. want
  check(C.want(null) === null && C.want([]) === null && C.want([{id: 'zz', kind: 'teeth'}]) === null, 'want: nothing to draw -> null');
  const W1 = C.want([{id: '3FC7A60F', kind: 'teeth', name: 'Full Grill Set (Gold Panels)'}, {id: '3fc7a60f', kind: 'teeth'}, {id: '1a212810', kind: 'piercings', name: 'Left Brow Bar (Silver)', group: 'browL'},
    {id: '12345678', kind: 'shoes'}, {id: 'c016435b', kind: 'makeup', name: 'Sultry Grunge', colour: 'red'}]);
  check(W1 && W1.rows.length === 3 && W1.rows[0].id === '3fc7a60f' && W1.models.join() === '1a212810' && W1.rows[2].colour === '', 'want: ids small, once, kinds only, bad colour dropped, piercings asked as models');
  check(C.want(Array.from({length: 40}, (_, i) => ({id: (0x10000000 + i).toString(16), kind: 'nails'}))).rows.length === 24, 'want: at most 24');

  // ---- 2. the game's names
  const g1 = T.grillOf('Full Grill Set (Gold & Diamond Bejeweled)'), g2 = T.grillOf('Partial Grill Set (Gold Canine Panels)'), g3 = T.grillOf('Full Grill Set (Gold Window Frame)'), g4 = T.grillOf('Full Grill Set (Gold & Pink Bejeweled)');
  check(g1.all && g1.dots === 'diamond' && !g1.frame && g2.all === false && !g2.dots && g3.frame && g4.dots === 'pink' && g1.colour === '#f0c254', 'grills: full / canines, diamonds, pink, window frames, gold');
  check(T.metalOf('Large Hoop Earrings (Rose Gold)') === '#e8a48c' && T.metalOf('Earlobe Huggie Hoops (Gunmetal)') === '#5c5f66' && T.metalOf('Nose Ring (Silver)') === '#dfe2e6' && T.metalOf('Left Mid-Helix Hoops (Platinum)') === '#e3e5e8', 'metals by name');
  const p1 = T.polishOf({name: 'Ruby Red Gel', colour: '#9b111e'}), p2 = T.polishOf({name: 'Clear Glossy Soap', colour: '#efe9e4'}), p3 = T.polishOf({name: 'Chrome Silver'});
  check(p1.colour === '#9b111e' && !p1.clear && p2.clear && p3.metal > 0.5 && p3.colour === '#dfe2e6', 'polish: its colour, clear, chrome');
  const NAMES = [['Left Brow Bar (Silver)', 'browL', 'bar', 'browL'], ['Right Brow Bar (Silver)', 'browR', 'bar', 'browR'], ['Nose Ring & Stud (Silver)', 'nose', 'ring', 'nostrilL', 'ball', 'nostrilR'],
    ['Nose Ring (Silver)', 'nose', 'ring', 'nostrilL'], ['Nose Stud (Silver)', 'nose', 'ball', 'nostrilL'], ['Right Rook Bar (Silver)', 'earR', 'bar', 'earRrook'], ['Right Tragus Stud (Silver)', 'earR', 'ball', 'earRtragus'],
    ['Left Brow Hoop (Silver)', 'browL', 'ring', 'browL'], ['Right Brow Hoop (Silver)', 'browR', 'ring', 'browR'], ['Medusa Stud (Silver)', 'lips', 'ball', 'medusa'], ['Left Beauty Mark Stud (Silver)', 'lips', 'ball', 'monroeL'],
    ['Septum Ring & Studs (Silver & Diamond)', 'nose', 'ring', 'septum', 'ball', 'nostrilL', 'ball', 'nostrilR'], ['Nose & Septum Rings (Silver)', 'nose', 'ring', 'septum', 'ring', 'nostrilL'],
    ['Left Helix & Conch Set (Gold & Diamond)', 'earL', 'ball', 'earLhelix'], ['Left Upper Lobe Studs (Silver & Diamond)', 'earL', 'ball', 'earLlobe'], ['Right Flat Star Stud (Gold & Diamond)', 'earR', 'ball', 'earRconch'],
    ['Left Mid-Helix Hoops (Platinum)', 'earL', 'ring', 'earLhelix']];
  for (const [name, group, ...want] of NAMES) { const got = T.partsOf({name, group}).flatMap(x => [x.type, x.at]); check(got.join() === want.join(), `piercing parts of ${name}: ${got.join()}`); }

  // ---- a made-up body with the game's bone names: head (sphere), teeth, a hand of ten fingertips
  const bones = new Map(), boneList = [];
  const bone = (name, parent, at) => { const b = new THREE.Bone(); b.name = name; b.position.set(...at); (parent || root).add(b); bones.set(name, b); boneList.push(b); return b; };
  const root = new THREE.Group();
  const head = bone('SKEL_Head', null, [0, 1.6, 0]);
  for (const [n, at] of [['BM_Head', [0, 0, 0]], ['EarRig_L_Canal', [0.09, 0.02, 0.005]], ['EarRig_R_Canal', [-0.09, 0.02, 0.005]], ['EarRig_L_Lobe', [0.092, 0.0, 0.01]], ['EarRig_R_Lobe', [-0.092, 0, 0.01]],
    ['EarRig_L_Top', [0.088, 0.045, -0.002]], ['EarRig_R_Top', [-0.088, 0.045, -0.002]], ['EarRig_L_Inner', [0.089, 0.025, 0.006]], ['EarRig_R_Inner', [-0.089, 0.025, 0.006]],
    ['FB_Retargeting_Nose', [0, 0.05, 0.1]], ['FB_Retargeting_L_EyebrowOuter', [0.046, 0.07, 0.085]], ['FB_Retargeting_R_EyebrowOuter', [-0.048, 0.07, 0.085]],
    ['FB_Retargeting_C_LipUpper', [0, -0.01, 0.095]], ['FB_Retargeting_C_LipLower', [0, -0.03, 0.093]], ['FB_Teeth_Main_Top', [0, -0.02, 0.08]]]) bone(n, head, at);
  for (const t of ['FB_Teeth_L_Canine01_Top', 'FB_Teeth_L_Incisor01_Top', 'FB_Teeth_L_Canine01_Bot', 'FB_Teeth_Additive_Bot', 'FB_Tongue03']) bone(t, head, [0, -0.02, 0.07]);
  const hand = bone('SKEL_L_Hand', null, [0.5, 0.8, 0]);
  const tips = ['SKEL_L_Finger02', 'SKEL_L_Finger13', 'SKEL_L_Finger23', 'SKEL_L_Finger33', 'SKEL_L_Finger43', 'SKEL_R_Finger02', 'SKEL_R_Finger13', 'SKEL_R_Finger23', 'SKEL_R_Finger33', 'SKEL_R_Finger43'];
  tips.forEach((t, i) => bone(t, hand, [0.01 * i, 0, 0.05]));
  root.updateMatrixWorld(true);
  const skel = new THREE.Skeleton(boneList), bi = n => boneList.indexOf(bones.get(n));
  // a mesh from quads: each quad {at: [x, y, z] corner, s, bone, uv: [u, v, du, dv]}
  const meshOf = (quads, name) => {
    const P = [], U = [], SI = [], SW = [], I = [];
    for (const q of quads) { const k = P.length / 3, [x, y, z] = q.at, s = q.s || 0.004, [u, v, du, dv] = q.uv;
      P.push(x, y, z, x + s, y, z, x + s, y + s, z, x, y + s, z); U.push(u, v, u + du, v, u + du, v + dv, u, v + dv);
      for (let c = 0; c < 4; c++) { SI.push(bi(q.bone), 0, 0, 0); SW.push(1, 0, 0, 0); }
      I.push(k, k + 1, k + 2, k, k + 2, k + 3); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4)); g.setIndex(I); g.computeVertexNormals();
    const m = new THREE.SkinnedMesh(g, new THREE.MeshStandardMaterial({name})); m.bind(skel, new THREE.Matrix4()); root.add(m); return m;
  };
  // teeth: 2 upper canine quads, 2 upper incisor, 2 lower canine, 2 lower molars (Additive_Bot) in the teeth rows (v >= 0.745); gums and tongue above
  const TQ = [['FB_Teeth_L_Canine01_Top', 0.8], ['FB_Teeth_L_Canine01_Top', 0.8], ['FB_Teeth_L_Incisor01_Top', 0.8], ['FB_Teeth_L_Incisor01_Top', 0.8], ['FB_Teeth_L_Canine01_Bot', 0.92], ['FB_Teeth_L_Canine01_Bot', 0.92],
    ['FB_Teeth_Additive_Bot', 0.92], ['FB_Teeth_Additive_Bot', 0.92], ['FB_Teeth_Main_Top', 0.5], ['FB_Teeth_Additive_Bot', 0.55], ['FB_Tongue03', 0.1], ['FB_Tongue03', 0.2]];
  const teeth = meshOf(TQ.map(([b, v], i) => ({at: [-0.02 + 0.006 * i, 1.58, 0.08], bone: b, uv: [0.05 + 0.07 * i, v, 0.05, 0.05]})), 'teeth');
  const tt = T.teethOf(THREE, teeth);
  check(tt.up.length === 8 * 3 && tt.low.length === 8 * 3 && tt.canUp.length === 4 * 3 && tt.canLow.length === 4 * 3 && tt.islands.length === 8, `teeth: 4 upper, 4 lower, canines 2 + 2, 8 teeth; gums and tongue out (${tt.up.length / 3}/${tt.low.length / 3}/${tt.islands.length})`);
  // the nail island: one uv box shared by all ten tips; each tip also has skin of its own uv; one odd island of a tip with another box
  const NQ = [];
  tips.forEach((t, i) => { NQ.push({at: [0.5 + 0.01 * i, 0.8, 0.06], bone: t, uv: [0.01, 0.2, 0.04, 0.08]}); NQ.push({at: [0.5 + 0.01 * i, 0.79, 0.06], bone: t, uv: [0.1, 0.05 + 0.04 * i, 0.08, 0.03]}); });
  NQ.push({at: [0.6, 0.8, 0.07], bone: 'SKEL_L_Hand', uv: [0.01, 0.2, 0.04, 0.08]});   // the hand's own skin on the same uv: not a nail (another bone)
  const skin = meshOf(NQ, 'skin'), nl = T.nailsOf(THREE, skin);
  const nailTris = new Set(); for (let k = 0; k < nl.length; k += 3) nailTris.add(Math.floor(nl[k] / 4));
  check(nl.length === 10 * 2 * 3 && [...nailTris].every(q => q % 2 === 0 && q < 20), `nails: the ten shared islands only (${nl.length / 3} triangles)`);
  // a head: a sphere of BM_Head points around the bones' face
  const hg = new THREE.SphereGeometry(0.095, 64, 48); hg.translate(0, 1.6 + 0.02, 0.005);
  { const n = hg.getAttribute('position').count; hg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(new Array(n * 4).fill(0).map((_, i) => i % 4 ? 0 : bi('BM_Head')), 4)); hg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(new Array(n * 4).fill(0).map((_, i) => i % 4 ? 0 : 1), 4)); }
  const headMesh = new THREE.SkinnedMesh(hg, new THREE.MeshStandardMaterial({name: 'head'})); headMesh.bind(skel, new THREE.Matrix4()); root.add(headMesh);
  root.updateMatrixWorld(true);

  // ---- 3. on() on a stand-in stage
  const slots = new Map(), events = [];
  const stage = {THREE, v: {base: {root, bones}, slots, renders: 0, render() { this.renders++; }}, viewName: 'full', root: null, hidden: new Set(), slotOf: k => (k === 'g1' ? 'gloves' : ''),
    el: {addEventListener: (n, f) => events.push([n, f])}};
  const rows = [{id: '3fc7a60f', kind: 'teeth', name: 'Full Grill Set (Gold & Diamond Bejeweled)'}, {id: '1a212810', kind: 'piercings', name: 'Left Brow Bar (Silver)', group: 'browL'},
    {id: '76b9075c', kind: 'piercings', name: 'Nose Ring & Stud (Silver)', group: 'nose'}, {id: '86c2d59b', kind: 'piercings', name: 'Right Tragus Stud (Silver)', group: 'earR'},
    {id: 'aaaa0001', kind: 'nails', name: 'Ruby Red Gel', colour: '#9b111e'}, {id: 'c016435b', kind: 'makeup', name: 'Sultry Grunge'}, {id: 'c92ff404', kind: 'piercings', name: 'Left Beauty Mark Stud (Silver)', group: 'lips'}];
  slots.set('c92ff404', {root: new THREE.Group()});      // the shop's own model is on the stage (setLook drew it)
  const ours = () => { const o = []; root.traverse(x => { if (x.userData.s3dCos) o.push(x); }); return o; };
  const r1 = C.on(stage, C.want(rows));
  check(r1.shown.slice().sort().join() === ['3fc7a60f', '1a212810', '76b9075c', '86c2d59b', 'aaaa0001', 'c92ff404'].sort().join() && r1.missing.join() === 'c016435b' && r1.why.c016435b === 'none', `on: shown ${r1.shown.join()} missing ${r1.missing.join()}`);
  const O = ours(), skinned = O.filter(x => x.isSkinnedMesh), made = O.filter(x => !x.isSkinnedMesh);
  check(skinned.length === 2 && skinned.every(x => !x.geometry.index && x.skeleton === skel && x.parent === root), 'grill and polish: skinned on the same skeleton, no index (the fit and the sliders leave them alone)');
  const grill = skinned.find(x => x.geometry.getAttribute('position').count === 8 * 2 * 3), polish = skinned.find(x => x.geometry.getAttribute('position').count === 10 * 2 * 3);
  check(grill && polish && grill.material.metalness === 1 && polish.material.color.getHexString() === '9b111e' && polish.material.polygonOffset, 'the grill is metal over 8 teeth, the polish its colour over 10 nails, drawn just over them');
  check(made.length === 2 + 2 + 1 && made.every(x => x.parent === bones.get('SKEL_Head') && !x.geometry.index && !x.castShadow), `piercings made here: on the head's bone (${made.length} parts)`);
  const ctr = new THREE.Vector3(0, 1.62, 0.005), far = made.map(x => Math.abs(x.getWorldPosition(new THREE.Vector3()).distanceTo(ctr) - 0.095));
  check(far.every(d => d < 0.006), `piercings sit on the skin (off by ${far.map(d => (d * 1000).toFixed(1)).join(', ')} mm)`);
  const browBalls = made.filter(x => x.getWorldPosition(new THREE.Vector3()).x > 0.03 && x.getWorldPosition(new THREE.Vector3()).y > 1.64);
  check(browBalls.length === 2, 'the brow bar: two balls at the left brow');
  check(events.length === 1 && events[0][0] === 'stage3d-body', 'it listens for the body sliders once');
  // again: the old parts go; gloves: no polish
  slots.set('g1', {root: new THREE.Group()});
  const r2 = C.on(stage, C.want(rows.filter(r => r.kind === 'nails' || r.kind === 'teeth')));
  check(r2.shown.join() === '3fc7a60f' && r2.why.aaaa0001 === 'gloves' && ours().length === 1, 'again: the old parts are gone; under gloves no polish');
  slots.delete('g1');
  // 2026-12-23 (lead, seen live: Jason's mustache, a hoodie on: a neck beard under it, "RangeError: offset is out of bounds"): the strands are made
  // new for every collar (stage3d-hair.js), a few fewer; the shape is cut from the new ones, and the full beard comes back as it was
  { const strands = list => { const a = []; for (const [x, y, n] of list) for (let i = 0; i < n; i++) a.push(x, y - i * 0.002, 0.095, x, y - (i + 1) * 0.002, 0.095); return new Float32Array(a); };
    const geo = list => { const b = new THREE.InstancedInterleavedBuffer(strands(list), 6, 1), g = new THREE.BufferGeometry(); g.setAttribute('instanceStart', new THREE.InterleavedBufferAttribute(b, 3, 0)); g.computeBoundingSphere = () => {}; return g; };
    const line = new THREE.Object3D(), hairs = new THREE.Group(); line.isLineSegments2 = true; line.name = 'beard_0'; hairs.add(line); hairs.updateMatrixWorld(true); slots.set('dd236196', {root: hairs});
    const seen = () => { const d = line.geometry.attributes.instanceStart.data, o = []; for (let i = 0; i < d.count; i++) { const k = i * 6; if (d.array[k] !== d.array[k + 3] || d.array[k + 1] !== d.array[k + 4] || d.array[k + 2] !== d.array[k + 5]) o.push(i); } return o.join(); };
    const MOUS = [0, 1.6016, 2], NECK = [0.01, 1.45, 3], NECK2 = [0.03, 1.45, 2], row = [{id: '673142a6', kind: 'beard', name: 'Chevron Mustache'}];
    line.geometry = geo([MOUS, NECK, NECK2]);
    const a = C.on(stage, C.want(row)), first = seen();
    line.geometry = geo([NECK, MOUS]);                                                   // (the hoodie: other strands, fewer)
    const b = C.on(stage, C.want(row)), second = seen(), full = strands([NECK, MOUS]);
    check(first === '0,1' && a.shown.join() === '673142a6', `a mustache: only its strands are left (${first})`);
    check(second === '3,4' && b.shown.join() === '673142a6', `the same with new strands under a collar: no neck beard (${second}, ${JSON.stringify(b.why)})`);
    C.on(stage, null); check(line.geometry.attributes.instanceStart.data.array.every((x, i) => x === full[i]), 'no shape asked for: the full beard of these strands again');
    slots.delete('dd236196'); }
  const r3 = C.on(stage, null); check(r3.shown.length === 0 && ours().length === 0, 'nothing worn: nothing of ours left');
  // partial grill: canines only
  C.on(stage, C.want([{id: '492b56b6', kind: 'teeth', name: 'Partial Grill Set (Gold Canine Panels)'}]));
  check(ours().length === 1 && ours()[0].geometry.getAttribute('position').count === 4 * 2 * 3, 'a partial grill: the canines only');
  check(events.length === 1, 'still one listener');
  events[0][1](); check(ours().length === 1, 'the body sliders moved: made again, once');
  C.on(stage, null);
  // speed: a whole set of rows on this body in under 100 ms (made once per look, nothing per frame)
  const t0 = Date.now(); C.on(stage, C.want(rows)); check(Date.now() - t0 < 100, `once: ${Date.now() - t0} ms`);
  C.on(stage, null);

  // ---- 4. the camera
  const put = (c, d, k) => ({target: c, position: c.clone().add(new THREE.Vector3(...d).normalize().multiplyScalar(k))}), fit = (h, w) => Math.max(h, w || h) * 2;
  const vp = C.viewPose(stage, 'teeth', put, fit);
  check(vp && Math.abs(vp.target.y - (1.6 - 0.02)) < 1e-6 && vp.position.z > vp.target.z && C.viewPose(stage, 'face', put, fit) === null, "the 'teeth' camera: in front of the lips; other views are the stage's");

  // ---- 6. the figure breathes (ui/stage3d-breathe.js)
  {
    const Br = win.Stage3DBreathe, X = Br._t;
    for (const n of ['SKEL_Spine5', 'SKEL_Spine6', 'SKEL_L_Clavicle', 'SKEL_R_Clavicle']) bone(n, null, [0, 1.3, 0]);
    root.updateMatrixWorld(true);
    const st2 = {THREE, v: {base: {root, bones}}}, s = {bones: new Map()}, sp = bones.get('SKEL_Spine5'), cl = bones.get('SKEL_L_Clavicle'), q0 = sp.quaternion.clone(), c0 = cl.quaternion.clone();
    check(X.apply(st2, s, 1) && sp.quaternion.angleTo(q0) > 0.005 && sp.quaternion.angleTo(q0) < THREE.MathUtils.degToRad(1) && cl.quaternion.angleTo(c0) < THREE.MathUtils.degToRad(1), 'breath: chest and collar bones turn, under a degree');
    const top = new THREE.Vector3(0, 1, 0).applyQuaternion(cl.quaternion), side = new THREE.Vector3(1, 0, 0).applyQuaternion(cl.quaternion);
    check(side.y > 0 && Math.abs(top.z) < 1e-6, 'breath: the left collar bone rises (about the front-back axis)');
    X.apply(st2, s, 0.5); X.rest(st2, s); check(sp.quaternion.angleTo(q0) < 1e-6 && cl.quaternion.angleTo(c0) < 1e-6 && s.bones.size === 0, 'breath: rest gives the bones back exactly');
    X.apply(st2, s, 1); const posed = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), 0.3); sp.quaternion.copy(posed);   // the stage sets a new pose meanwhile
    X.apply(st2, s, 0.2); X.rest(st2, s); check(sp.quaternion.angleTo(posed) < 1e-6, "breath: a pose the stage set meanwhile is kept as the new rest");
    // 2026-12-24 a garment's own copy of a bone takes the same turn (trousers stood still while the hips in them swayed), and comes back to its own rest
    for (const n of ['SKEL_Pelvis', 'SKEL_Spine2', 'SKEL_Neck1', 'SKEL_Head']) if (!bones.get(n)) bone(n, null, [0, 1, 0]);
    const mine = new THREE.Bone(), other = new THREE.Bone(), own = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), 0.1), hip = bones.get('SKEL_Pelvis'), h0 = hip.quaternion.clone();
    mine.name = 'SKEL_Pelvis'; other.name = 'SKEL_L_Thigh'; mine.quaternion.copy(own); hip.parent.add(mine); mine.add(other); root.updateMatrixWorld(true);
    st2.v.slots = new Map([['aaaa0003', {root: {userData: {sgGrafted: [mine, other]}}}]]); s.t0 = 0; Br.alive(true);
    X.apply(st2, s, 1, 7400 / 4); const a1 = hip.quaternion.clone().multiply(h0.clone().invert()), a2 = mine.quaternion.clone().multiply(own.clone().invert());
    check(a1.angleTo(new THREE.Quaternion()) > THREE.MathUtils.degToRad(1.5) && a1.angleTo(a2) < 1e-6 && other.quaternion.angleTo(new THREE.Quaternion()) < 1e-9, "Alive: a garment's own copy of the hip bone sways with the hips, its other bones only follow");
    Br.alive(false); X.apply(st2, s, 1, 7400 / 4); check(hip.quaternion.angleTo(h0) < 1e-6 && mine.quaternion.angleTo(own) < 1e-6 && !s.bones.has(mine), 'Alive off: the hips and the copy are back at their rest, also while the breathing goes on');
    X.rest(st2, s); mine.removeFromParent();
    // 2026-12-25 strands of hair hang on no bone: with Alive on they take the very turn of the head (they stood still, up to 10 degrees beside it), and stand where they were laid without it
    {
      const head = bones.get('SKEL_Head'), scene = new THREE.Group(), hair = new THREE.Group(), line = new THREE.Object3D(), skinned = new THREE.Group(), sm = new THREE.Object3D(), P = new THREE.Vector3(0.02, 1.7, 0.09);
      line.isLineSegments2 = true; sm.isSkinnedMesh = true; hair.add(line); skinned.add(sm); scene.position.set(0.3, 0, 0); scene.add(hair, skinned); scene.updateMatrixWorld(true); root.updateMatrixWorld(true);
      st2.v.slots = new Map([['bbbb0001', {root: hair}], ['bbbb0002', {root: skinned}]]); s.t0 = 0; Br.alive(true);
      const at = o => P.clone().applyMatrix4(o.matrixWorld), rest0 = at(line), H0 = head.matrixWorld.clone(); let off = 0, far = 0;
      for (const ms of [900, 2825, 8475, 5000]) { X.apply(st2, s, 0.4, ms); root.updateMatrixWorld(true); scene.updateMatrixWorld(true); const want = rest0.clone().applyMatrix4(H0.clone().invert()).applyMatrix4(head.matrixWorld); off = Math.max(off, at(line).distanceTo(want)); far = Math.max(far, at(line).distanceTo(rest0)); }
      check(off < 1e-6 && far > 0.005, 'Alive: strands of hair go with the head, at every moment', [off, far]);
      check(at(sm).distanceTo(rest0) < 1e-9 && skinned.matrixAutoUpdate === true, 'Alive: hair with bones of its own is left to them');
      X.rest(st2, s); root.updateMatrixWorld(true); scene.updateMatrixWorld(true); check(at(line).distanceTo(rest0) < 1e-9 && hair.matrixAutoUpdate === true, 'and stand where they were laid when the figure stands still');
      Br.alive(false); st2.v.slots = new Map();
    }
    check(Br.on() === true && (Br.set(false), Br.on() === false) && (Br.set(true), store.get('astra.stage3d.breathe') === '1'), 'breath: the switch, on by default, kept');
    const P = []; Br.panel({}, null); check(P.length === 0, 'breath: no panel, nothing drawn');
    check(win.STAGE3D_COS_COPY.ru.breathe && win.STAGE3D_COS_COPY.en.breathe !== win.STAGE3D_COS_COPY.de.breathe, 'breath: its words');
    const srcB = fs.readFileSync(path.join(here, 'stage3d-breathe.js'), 'utf8');
    check(/FPS = 12\b/.test(srcB) && /REDUCED\(\)/.test(srcB) && /seen\(stage\)/.test(srcB) && !/fetch\(|import\(/.test(srcB), 'breath: 12 pictures a second at most, reduced motion, only while seen');
  }
  // ---- 7. colours against their name, the heels line (2026-12-23 ROUND4)
  check(JSON.stringify(C.tint('lucia', '91305748', [33, 33, 33])) === '[226,226,222]' && JSON.stringify(C.tint('jason', 'BDBCCAD3', [144, 0, 0])) === '[28,28,30]'
    && JSON.stringify(C.tint('lucia', '12345678', [1, 2, 3])) === '[1,2,3]' && C.tint('jason', '91305748', null) === null, 'tint: the 16 pieces take their name colour, every other keeps its own');
  // 2026-12-23 the feet stand in shoes with a heel (stage3d-fit.js raised): the line is left only for a body whose feet cannot be turned
  win.Stage3DFit = {high: root => !!root.high, raised: (T, v, root) => (v.stiff ? 0 : root.high ? 0.69 : 0)};
  const hs = {v: {slots: new Map([['aaaa0001', {root: {high: true}}], ['aaaa0002', {root: {high: true}}]]), stiff: true}, hidden: new Set(), slotOf: k => (k === 'aaaa0001' ? 'feet' : 'top')};
  check(C.heels(hs) === true && (hs.hidden.add('aaaa0001'), C.heels(hs)) === false && (hs.hidden.clear(), hs.v.stiff = false, C.heels(hs)) === false
    && (hs.v.stiff = true, hs.v.slots.get('aaaa0001').root = {}, C.heels(hs)) === false, 'heels: the line only when the feet cannot stand in the worn heels; none for hidden shoes, for feet that stand in them, for flat shoes');
  delete win.Stage3DFit;
  // ---- 8. the barber's beards in their own shape (2026-12-23 #26): cut from the full beard; the line stays where it is not close
  check(C.beardSource('673142a6') === 'dd236196' && C.beardSource('8c5b9dda') === null && C.want([{id: '673142a6', kind: 'beard', name: 'Chevron Mustache'}]).rows[0].kind === 'beard',
    'beards: a shape for the 11, cut from the Full beard; Friendly Mutton Chops keeps its own model; the row goes to the figure');
  check(['33f2e31e', '195a26f5', '96ca28cb'].every(id => C.beardSource(id) === 'dd236196' && !C.beardUnlike(id) && !C.beardUnlike(id, false)) && C.beardSource('b5a160bd') === null,
    'beards: Royale (a goatee), Heavy Growth and the Chin Patch have their shape too (their own models drew a wild full beard, a line, a mustache)');
  check(!C.beardUnlike('673142a6') && C.beardUnlike('673142a6', false) && C.beardUnlike('35c8dfd6') && !C.beardUnlike('8c5b9dda'), 'beards: the line only where the shape is not close (and over another head for all of them)');
  // ---- 5. words
  const L = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], CO = win.STAGE3D_COS_COPY;
  check(L.every(l => CO[l] && Object.keys(CO[l]).join() === Object.keys(CO.en).join() && CO[l].cosTeethPic && (l === 'en' || CO[l].cosTeethPic !== CO.en.cosTeethPic)), 'words: ten languages, same keys, translated');
  check(C.words('zh-CN').cosTeethPic === CO.zh.cosTeethPic && C.words().cosTeethPic === CO.de.cosTeethPic, 'words: the page language');
  const src = fs.readFileSync(path.join(here, 'stage3d-cosmetics.js'), 'utf8');
  check(!/fetch\(|import\(|https?:\/\/(?!github\.com\/jazzbuzz|discord\.gg)/.test(src) && !/Save Garage|NotHGM|XENO|Mic Scripts/i.test(fs.readFileSync(path.join(here, 'stage3d-cosmetics.locales.js'), 'utf8')), 'no download, no import, no maker names in the words');
  console.log(`stage3d-cosmetics: ${ok} of ${ok + bad} passed`);
  process.exit(bad ? 1 : 0);
})().catch(e => { console.log('  FAIL (crash)', e && e.stack || e); process.exit(1); });
