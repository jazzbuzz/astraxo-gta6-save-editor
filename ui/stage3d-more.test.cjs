'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the figure's other shapes (ui/stage3d-more.js, 2026-12-24): node ui/stage3d-more.test.cjs
// The real file in a vm with the real list (engine/others/moreshapes.json, served by a stand-in fetch) and the real three.js: a piece of the
// page's list becomes a piece of the index's form (its file, slot, layer, hides, colour); the state chosen is kept per item; another colour is
// another file key; a face brings its own head and eyes; the basis picture coloured; a plain colour, metal and nail gloss; the region colour
// left out; a shape without joints takes the body's (each point the joints of the body's nearest point, and it then follows a turned arm);
// the figure's head hidden under a face of its own and back again; the crosses on Dook's jeans. No browser, WebGL, network or packages.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const here = __dirname;
let ok = 0, bad = 0;
const check = (x, what) => { if (x) ok++; else { bad++; console.log('  FAIL', what); } };

(async () => {
  const THREE = await import(require('node:url').pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
  const raw = fs.readFileSync(path.join(here, '..', 'engine', 'others', 'moreshapes.json'), 'utf8'), DOC = JSON.parse(raw);
  const asked = [];
  const win = {};
  const SHAPES = new Map();                                  // the page list's stand-in: id -> state -> answer
  win.NpcData = {shape: (id, st) => { const x = SHAPES.get(id); return x ? x[st || '44e21c90'] || x['44e21c90'] || null : null; }};
  const sb = {window: win, document: {baseURI: 'http://127.0.0.1:1/', createElement: () => ({getContext: () => null, style: {}})}, console, setTimeout, clearTimeout,
    URL, TextDecoder, fetch: async (u, o) => { asked.push([u, o]); return {ok: /more\/(?:index|rig)$/.test(u), json: async () => JSON.parse(raw), arrayBuffer: async () => { const b = fs.readFileSync(path.join(here, '..', 'engine', 'others', 'rig.bin')); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }}; }, createImageBitmap: async () => null};
  vm.createContext(sb);
  new vm.Script(fs.readFileSync(path.join(here, 'stage3d-more.js'), 'utf8'), {filename: 'stage3d-more.js'}).runInContext(sb);
  const M = win.Stage3DMore;
  check(M && typeof M.item === 'function' && typeof M.dress === 'function' && typeof M.skin === 'function', 'the module is there');
  check(M.item('lucia', '00f9e728') === null, 'nothing before the list is here');
  const d = await M.ready();
  check(d && d.format === 'astra-more/1' && asked.length === 2 && asked.every(a => a[1].headers['X-Stage3D'] === '1') && asked.map(a => a[0]).sort().join() === 'http://127.0.0.1:1/api/stage3d/more/index,http://127.0.0.1:1/api/stage3d/more/rig', 'the list and how clothes hang: each asked once, with the header');
  await M.ready();
  check(asked.length === 2, 'the list is asked only once');

  // ---- 1. a piece of the list
  const name = Object.keys(DOC.shapes).find(n => /^fingernails/.test(n) && !DOC.shapes[n][2]);
  const map = Object.keys(DOC.tex).find(a => DOC.tex[a] & 2);
  SHAPES.set('00f9e728', {'44e21c90': {model: name, a: map, cs: '000000,000000,000000', col: '', slot: '908ce235', place: 'x:nails', label: 'Nails', deco: '', look: '', hm: '', eyes: null}});   // (as ui/npc-data.js answers)
  const g = M.item('lucia', '00f9e728');
  check(g && g.src.web.file.startsWith('more:' + name + '#') && g.slot === DOC.shapes[name][3] && Array.isArray(g.hides) && g.more.nails === 'nails' && g.more.a === map, 'a piece of the list: its file, slot, hides, colour picture; nails known');
  check(M.item('lucia', 'zz') === null && M.item('lucia', '12345678') === null, 'an id the list has no shape for: null');
  SHAPES.set('11111111', {'44e21c90': {model: 'no_such_shape_here', a: map}});
  check(M.item('lucia', '11111111') === null, 'a model the list of shapes does not name: null');
  SHAPES.set('22222222', {'44e21c90': {model: name, a: '0123456789abcdef'}});
  check(M.item('lucia', '22222222').more.a === '', 'a picture not on the list is not asked for');
  // ---- 2. the state, the colour key
  const other = Object.keys(DOC.shapes).find(n => n !== name && !DOC.shapes[n][2] && DOC.shapes[n][3] === 'hat');
  SHAPES.set('33333333', {'44e21c90': {model: name, col: '112233'}, 'aaaaaaaa': {model: other, col: '445566'}});
  check(M.item('lucia', '33333333').more.n === name, 'the default state: its model');
  M.state('33333333', 'aaaaaaaa');
  const g2 = M.item('lucia', '33333333');
  check(g2.more.n === other && g2.slot === 'hat' && g2.more.col === '445566', 'another state: the model and colour of that state (kept per item)');
  check(M.item('lucia', '33333333', '44e21c90').more.n === name, 'a state asked for directly wins');
  SHAPES.set('44444444', {'44e21c90': {model: name, a: map, cs: 'ff0000,ff0000,ff0000'}});
  check(M.item('lucia', '44444444').src.web.file !== g.src.web.file, 'another colour of one shape: another file key (drawn again)');
  // ---- 3. a face of its own
  const head = Object.keys(DOC.shapes).find(n => DOC.shapes[n][3] === 'face'), eyes = Object.keys(DOC.shapes).find(n => DOC.shapes[n][3] === 'face eyes');
  if (head && eyes) {
    SHAPES.set('55555555', {'44e21c90': {model: 'head_fr1_base_000_m_full', a: map, look: '', hm: head, eyes: {model: eyes, a: map, ef: -2.3}}});
    const f = M.item('lucia', '55555555');
    check(f && f.src.web.file.startsWith('more:' + head + '#') && f.slot === 'head' && f.more.eyes && f.more.eyes.src.web.file.startsWith('more:' + eyes + '#') && f.more.eyes.more.ef === -2.3, 'a face: its own head with its eyes');
    SHAPES.set('66666666', {'44e21c90': {model: 'head_fr1_base_000_m_full', look: 'some_person', hm: head}});
    check(M.item('lucia', '66666666') === null, 'a face of a person of ours: not here (the person is drawn)');
  } else check(false, 'the list has face shapes');

  // ---- 4. the colours: basis picture
  const px = new Uint8ClampedArray([128, 0, 0, 255, 0, 128, 0, 200, 64, 64, 0, 255]);
  M._t.paint(px, 'ff0000,00ff00,0000ff');
  check(px[0] === 255 && px[1] === 0 && px[5] === 255 && px[7] === 200 && px[8] === 128 && px[9] === 128, 'the basis picture: each colour by its share, see-through kept');
  const one = new Uint8ClampedArray([128, 0, 0, 255]);
  M._t.paint(one, 'ddaf57');
  check(one[0] === 0xdd && one[1] === 0xaf && one[2] === 0x57, 'one colour for all three');

  // ---- 5. dress: plain colour, metal, nails, the region colour left out
  const mk = () => { const geo = new THREE.BoxGeometry(0.01, 0.01, 0.01); geo.setAttribute('_color0', new THREE.BufferAttribute(new Uint8Array(geo.attributes.position.count * 4), 4, true));
    const m = new THREE.MeshStandardMaterial(); m.userData.shader_name = 'ped_standard'; const o = new THREE.Group(); o.add(new THREE.Mesh(geo, m)); return o; };
  const o1 = mk();
  await M.dress(THREE, o1, {n: 'x', a: '', cs: '', col: '336699', label: 'Shirts', metal: false, nails: ''});
  const m1 = o1.children[0].material;
  check(m1.isMeshPhysicalMaterial && m1.color.getHexString() === new THREE.Color('#336699').getHexString() && !o1.children[0].geometry.getAttribute('_color0'), 'a plain colour; the region colour of his files left out');
  const o2 = mk();
  await M.dress(THREE, o2, {n: 'necklace', a: '', cs: '', col: '', label: 'Necklaces', metal: true, nails: ''});
  check(o2.children[0].material.metalness > 0.3, 'jewellery without a picture: metal');
  const o3 = mk();
  await M.dress(THREE, o3, {n: 'nails', a: '', cs: '', col: 'aa0000', label: 'Nails', metal: false, nails: 'nails'});
  check(o3.children[0].material.clearcoat === 1, 'nails: a polished shine');

  // ---- 6. skin: the body's joints for a shape without any
  const bones = [new THREE.Bone(), new THREE.Bone()];
  bones[0].name = 'SKEL_ROOT'; bones[1].name = 'SKEL_L_Hand'; bones[1].position.set(0.5, 0, 0); bones[0].add(bones[1]);
  const bg = new THREE.BufferGeometry(), N = 40, P = [], SI = [], SW = [];
  for (let i = 0; i < N; i++) { const x = i / N; P.push(x, 0, 0); SI.push(x > 0.45 ? 1 : 0, 0, 0, 0); SW.push(1, 0, 0, 0); }
  bg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); bg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4)); bg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4));
  const body = new THREE.SkinnedMesh(bg, new THREE.MeshStandardMaterial()), root = new THREE.Group();
  root.add(bones[0]); root.add(body); root.updateMatrixWorld(true); body.bind(new THREE.Skeleton(bones));
  const v = {base: {root}, slots: new Map()};
  root.userData.s3dStandIn = {chest: [], hips: []};          // (stage3d-fit.js keeps the stand-in's list on the body's root: the body is still the body)
  const nail = new THREE.Group(), ng = new THREE.BufferGeometry();
  ng.setAttribute('position', new THREE.Float32BufferAttribute([0.9, 0.001, 0, 0.92, 0.001, 0, 0.1, 0.001, 0], 3));
  nail.add(new THREE.Mesh(ng, new THREE.MeshStandardMaterial())); root.add(nail);
  check(M.skin(THREE, v, nail) === 1, 'a shape without joints: given the body\'s');
  const sm = nail.children[0];
  check(sm.isSkinnedMesh && sm.skeleton.bones.includes(bones[1]) && sm.geometry.getAttribute('skinIndex').getX(0) === sm.skeleton.bones.indexOf(bones[1]) && sm.skeleton.bones[sm.geometry.getAttribute('skinIndex').getX(2)] === bones[0],
    'each point: the joints of the body\'s nearest point (the fingertip on the hand, the other on the root)');
  bones[1].position.y += 0.2; root.updateMatrixWorld(true); sm.skeleton.update();
  const at = new THREE.Vector3(); sm.getVertexPosition(0, at);
  check(Math.abs(at.y - 0.201) < 1e-3, 'it follows the hand when the hand moves');

  // ---- 6b. 2026-12-24 how clothes hang (engine/others/rig.bin; seen: a shirt's sleeves stayed out in the air while the arms hung down): a garment without
  // joints takes those of the cloth next to each point: a sleeve the arm's, the chest none of an arm, the inside of a sleeve beside the ribs still the arm's;
  // a pair of gloves the hand's own skin; what reaches onto the arms is not 'in the middle'
  { const bin = fs.readFileSync(path.join(here, '..', 'engine', 'others', 'rig.bin')), hl = bin.readUInt32LE(6), H = JSON.parse(bin.subarray(10, 10 + hl).toString('utf8'));
    const names = [...new Set(['SKEL_ROOT', ...H.bodies.m.bones, ...H.bodies.m.up])].filter(Boolean), B = new Map(), rootB = new THREE.Bone(); rootB.name = 'SKEL_ROOT'; B.set('SKEL_ROOT', rootB);
    const AT = {SKEL_L_UpperArm: [0.186, 0.451, -0.038], SKEL_L_Forearm: [0.41, 0.255, -0.007], SKEL_L_Hand: [0.563, 0.106, 0.139], SKEL_R_UpperArm: [-0.186, 0.451, -0.038], SKEL_R_Forearm: [-0.41, 0.255, -0.007], SKEL_R_Hand: [-0.563, 0.106, 0.139], SKEL_Spine4: [0, 0.3, 0], SKEL_Neck1: [0, 0.564, -0.012], SKEL_Head: [0, 0.649, 0.015]};
    for (const n of new Set([...names, ...Object.keys(AT)])) if (!B.has(n)) { const b = new THREE.Bone(); b.name = n; if (AT[n]) b.position.set(...AT[n]); rootB.add(b); B.set(n, b); }
    const hb = new THREE.BufferGeometry(), hp = [], hi = [], hw = []; for (let i = 0; i < 60; i++) for (const s of [1, -1]) { hp.push(s * (0.56 + (i % 10) * 0.012), 0.12 - Math.floor(i / 10) * 0.02, 0.15); hi.push(s > 0 ? 0 : 1, 0, 0, 0); hw.push(1, 0, 0, 0); }
    hb.setAttribute('position', new THREE.Float32BufferAttribute(hp, 3)); hb.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(hi, 4)); hb.setAttribute('skinWeight', new THREE.Float32BufferAttribute(hw, 4));
    const fig = new THREE.Group(), hands = new THREE.SkinnedMesh(hb, new THREE.MeshStandardMaterial()); fig.add(rootB, hands); fig.updateMatrixWorld(true); hands.bind(new THREE.Skeleton([B.get('SKEL_L_Hand'), B.get('SKEL_R_Hand')]));
    const vm_ = {base: {root: fig, bones: B}, slots: new Map(), s3dWho: 'jason'}, restOf = b => { b.updateWorldMatrix(true, false); return b.matrixWorld.clone(); };
    const cloth = (pts, more) => { const o = new THREE.Group(), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flatMap(x => x.slice(0, 3)), 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pts.flatMap(x => x.slice(3)), 3)); o.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial())); fig.add(o); const n = M.skin(THREE, vm_, o, more, restOf), m = o.children[0]; fig.remove(o); return {n, m}; };
    const share = (m, i, re) => { let s = 0; for (let c = 0; c < 4; c++) if (re.test(m.skeleton.bones[m.geometry.getAttribute('skinIndex').getComponent(i, c)].name)) s += m.geometry.getAttribute('skinWeight').getComponent(i, c); return s; }, ARM = s => new RegExp('_' + s + '_(?:UpperArm|Shoulder0[123]|Bicep|Tricep|Forearm|Elbow|InnerElbow|Wrist|Brachioradialis)');
    const s1 = cloth([[0.32, 0.4, -0.03, 0.6, 0.7, 0], [-0.32, 0.4, -0.03, -0.6, 0.7, 0], [0.06, 0.32, 0.13, 0, 0, 1], [0.3, 0.27, -0.01, -0.6, -0.8, 0], [0.47, 0.24, 0.03, 0.6, 0.7, 0]], {n: 'shirttest_mr1_000_regular_c_oc_un_long_full', slot: 'top', label: 'Shirts'});
    check(s1.n === 1 && share(s1.m, 0, ARM('L')) > 0.6 && share(s1.m, 1, ARM('R')) > 0.6 && share(s1.m, 3, ARM('L')) > 0.6 && share(s1.m, 4, ARM('L')) > 0.8, 'a shirt without joints: its sleeves hang on the arms, left and right, also their inside', [0, 1, 3, 4].map(i => share(s1.m, i, /_[LR]_/)));
    check(share(s1.m, 2, ARM('L')) + share(s1.m, 2, ARM('R')) < 0.05, 'and its chest on no arm');
    const sums = [0, 1, 2, 3, 4].map(i => [0, 1, 2, 3].reduce((a, c) => a + s1.m.geometry.getAttribute('skinWeight').getComponent(i, c), 0)); check(sums.every(x => Math.abs(x - 1) < 1e-4), 'every point held whole', sums);
    const w1 = cloth([[0.25, 0.36, -0.02, 0.6, 0.7, 0], [-0.25, 0.36, -0.02, -0.6, 0.7, 0]], {n: 'shirttest_fr1_000_regular_c_oc_un_long_full', slot: 'top', label: 'Shirts'}); check(share(w1.m, 0, ARM('L')) > 0.5 && share(w1.m, 1, ARM('R')) > 0.5, 'a woman\'s shirt by the woman\'s map');
    const g1 = cloth([[0.6, 0.08, 0.152, 0, 0, 1], [-0.6, 0.08, 0.152, 0, 0, 1]], {n: 'glovestest_mr1_000_short_full', slot: 'gloves', label: 'Gloves'}); check(share(g1.m, 0, /SKEL_L_Hand/) > 0.99 && share(g1.m, 1, /SKEL_R_Hand/) > 0.99, 'a pair of gloves: each on its own hand (they stayed in the air beside it)');
    const p1 = cloth([[0.35, 0.33, -0.02, 0, 1, 0], [-0.35, 0.33, -0.02, 0, 1, 0]], {n: 'armorarmtest_mr1_000_regular_ws00_full', slot: 'accessory', label: 'Arm armour'}); check(share(p1.m, 0, /_L_(?:UpperArm|Forearm)/) > 0.9 && share(p1.m, 1, /_R_(?:UpperArm|Forearm)/) > 0.9, 'arm plates, a pair in one shape: on the arms');
    const b1 = cloth([[0.1, 0.35, 0.13, 0, 0, 1], [0.2, 0.4, 0.1, 0, 0, 1]], {n: 'badgetest_mr1_000_shirt_ws00_full', slot: 'accessory', label: 'Badges'}); check(share(b1.m, 0, /_[LR]_(?:UpperArm|Forearm|Hand)/) === 0 && share(b1.m, 1, /_[LR]_(?:UpperArm|Forearm|Hand)/) === 0, 'a badge on the chest: no arm, as before');
    // a hood that is up is held by the head (seen: one corner hung on an arm and stuck out like a horn), its body by the chest; a collar stays as it was
    const h1 = cloth([[0.1, 0.8, -0.05, 0.5, 0.8, 0], [-0.09, 0.72, -0.08, -0.6, 0, -0.8], [0.06, 0.32, 0.13, 0, 0, 1]], {n: 'hoodietest_mr1_000_regular_c_hu_long_full', slot: 'top', label: 'Hoodies'});
    check(share(h1.m, 0, /^SKEL_Head$/) > 0.99 && share(h1.m, 1, /^SKEL_Head$/) > 0.99 && share(h1.m, 2, /Head|Neck/) < 0.01, 'a raised hood: on the head, its body not', [0, 1, 2].map(i => share(h1.m, i, /^SKEL_Head$/)));
    const c1 = cloth([[0.06, 0.6, -0.06, 0.5, 0, -0.8], [0.06, 0.32, 0.13, 0, 0, 1]], {n: 'shirttest_mr1_001_regular_c_oc_un_long_full', slot: 'top', label: 'Shirts'}); check(share(c1.m, 0, /^SKEL_Head$/) < 0.01, 'a shirt\'s collar: none of the head');
    // 2026-12-25 a piece made for the other body (seen: a man's fur suit on Lucia, its sleeves 10 cm beside her arms, the cat's head too high): its points move from the
    // bones it was made on onto the wearer's own, both measured (rests); a piece of the own body stays where it is
    { const RF = DOC.rests.f, RM = DOC.rests.m, pos = m => m.slice(9, 12), far = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
      check(RF && RM && Object.keys(RF).length > 200 && Object.keys(RF).length === Object.keys(RM).length && far(pos(RF.SKEL_L_Hand), pos(RM.SKEL_L_Hand)) > 0.05, 'both skeletons at rest are there, and they differ (the hands by more than 5 cm)');
      const figure = (R, who) => { const B2 = new Map(), root2 = new THREE.Bone(); root2.name = 'SKEL_ROOT'; B2.set('SKEL_ROOT', root2);
        for (const [n, a] of Object.entries(R)) if (n !== 'SKEL_ROOT') { const b = new THREE.Bone(); b.name = n; new THREE.Matrix4().set(a[0], a[3], a[6], a[9], a[1], a[4], a[7], a[10], a[2], a[5], a[8], a[11], 0, 0, 0, 1).decompose(b.position, b.quaternion, b.scale); root2.add(b); B2.set(n, b); }
        const g = new THREE.BufferGeometry(), h = pos(R.SKEL_L_Hand); g.setAttribute('position', new THREE.Float32BufferAttribute([...h, h[0] + 0.01, h[1], h[2]], 3)); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(new Array(8).fill(0), 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute([1, 0, 0, 0, 1, 0, 0, 0], 4));
        const f = new THREE.Group(), m = new THREE.SkinnedMesh(g, new THREE.MeshStandardMaterial()); f.add(root2, m); f.updateMatrixWorld(true); m.bind(new THREE.Skeleton([B2.get('SKEL_L_Hand')])); return {f, v: {base: {root: f, bones: B2}, slots: new Map(), s3dWho: who}}; };
      const put = (F2, pts, more) => { const o = new THREE.Group(), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts.flat(), 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pts.flatMap(() => [0, 0, 1]), 3)); o.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial())); F2.f.add(o); M.skin(THREE, F2.v, o, more, restOf); const a = o.children[0].geometry.getAttribute('position'); return pts.map((x, i) => [a.getX(i), a.getY(i), a.getZ(i)]); };
      const her = figure(RF, 'lucia'), him = figure(RM, 'jason'), JOINTS = ['SKEL_L_Forearm', 'SKEL_R_Forearm', 'SKEL_L_Calf', 'SKEL_Spine3'], suit = {n: 'suittest_mr1_004_regular_ws00_full', slot: 'full', label: 'Costumes'};
      const on = put(her, JOINTS.map(n => pos(RM[n])), suit), was = JOINTS.map(n => far(pos(RM[n]), pos(RF[n]))), now = JOINTS.map((n, i) => far(on[i], pos(RF[n])));
      check(now.every((x, i) => x < 0.035 && x < was[i]), 'a man\'s suit on her: its elbows, knee and back come to hers', {was, now});
      const same = put(him, JOINTS.map(n => pos(RM[n])), suit); check(same.every((x, i) => far(x, pos(RM[JOINTS[i]])) < 1e-6), 'the same suit on him: where it was made', same);
      const dress = put(him, JOINTS.map(n => pos(RF[n])), {...suit, n: 'dresstest_fr1_000_slim_mid_full'}); check(dress.every((x, i) => far(x, pos(RM[JOINTS[i]])) < 0.035), 'and a woman\'s dress on him the other way round', dress);
      const hat = put(her, [pos(RM.SKEL_Head)], {n: 'maskstest_mr1_059_hc_un_full', slot: 'hat', label: 'Masks'}); check(far(hat[0], pos(RF.SKEL_Head)) < 0.02, 'a man\'s mask sits on her head, not above it', hat); }
    // the body's own shape (seen: Lucia's thighs, up to 20 mm wider than the model by small helper bones, came through trousers): cloth right on the skin is moved
    // as the skin is, a wide leg far from it is not; the piece's own places stay in home()
    const F0 = win.Stage3DFit; if (!F0) new vm.Script(fs.readFileSync(path.join(here, 'stage3d-fit.js'), 'utf8'), {filename: 'stage3d-fit.js'}).runInContext(sb); const F = win.Stage3DFit;
    const wideB = new THREE.Bone(); wideB.name = 'BM_L_Thigh'; wideB.position.set(0.1, -0.25, 0); wideB.updateMatrixWorld(true); const flatInv = new THREE.Matrix4().makeTranslation(-0.1, 0.25, 0); wideB.scale.set(1, 1, 1.2); rootB.add(wideB); B.set('BM_L_Thigh', wideB); rootB.updateMatrixWorld(true);
    const tp = [], tn = [], ti = [], tw = []; for (let i = 0; i < 40; i++) for (let j = 0; j < 12; j++) { const a = j / 12 * Math.PI * 2; tp.push(0.1 + 0.08 * Math.cos(a), -0.45 + i * 0.01, 0.08 * Math.sin(a)); tn.push(Math.cos(a), 0, Math.sin(a)); ti.push(0, 0, 0, 0); tw.push(1, 0, 0, 0); }
    const tg = new THREE.BufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute(tp, 3)); tg.setAttribute('normal', new THREE.Float32BufferAttribute(tn, 3)); tg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(ti, 4)); tg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(tw, 4));
    const thigh = new THREE.SkinnedMesh(tg, new THREE.MeshStandardMaterial()); thigh.userData.sgLayer = 'e0622b84'; fig.add(thigh); fig.updateMatrixWorld(true); thigh.bind(new THREE.Skeleton([wideB], [flatInv]), new THREE.Matrix4());
    const t1 = cloth([[0.1, -0.3, 0.085, 0, 0, 1], [0.1, -0.3, -0.085, 0, 0, -1], [0.1, -0.3, 0.19, 0, 0, 1]], {n: 'pantstest_mr1_000_slim_mw_long_full', slot: 'bottom', label: 'Pants'}), tpos = t1.m.geometry.getAttribute('position');
    check(Math.abs(tpos.getZ(0) - 0.101) < 2e-3 && Math.abs(tpos.getZ(1) + 0.101) < 2e-3 && Math.abs(tpos.getZ(2) - 0.19) < 1e-4, 'trousers on a thigh the body makes wider: as wide as the skin under them; a wide leg stays', [0, 1, 2].map(i => tpos.getZ(i)));
    check(Math.abs(F.home(tpos).getZ(0) - 0.085) < 1e-6 && Math.abs(F.home(tpos).getZ(1) + 0.085) < 1e-6, 'and the piece\'s own places are kept for the covers and masks');
    F.body(tpos, new Float32Array(9).fill(0.01), null, null); const up_ = tpos.getZ(0); F.body(tpos, null, null, null); check(Math.abs(up_ - 0.111) < 2e-3 && Math.abs(tpos.getZ(0) - 0.101) < 2e-3, 'the body sliders\' move comes on top, and goes again', [up_, tpos.getZ(0)]);
    F.tuckOn(t1.m.geometry, {at: Uint32Array.of(0), by: Float32Array.of(0, 0, -0.004)}); const in_ = tpos.getZ(0); F.tuckOn(t1.m.geometry, null); check(Math.abs(in_ - 0.097) < 2e-3 && Math.abs(tpos.getZ(0) - 0.101) < 2e-3, 'and so does a tuck under another piece', [in_, tpos.getZ(0)]);
    if (!F0) delete win.Stage3DFit;
  }
  // ---- 6c. what lies over the clothes (over): never a shirt itself, and the parts of a piece that touch stay together (seen: a shirt in seven parts, skin in the gaps)
  { const flat = (pts, idx) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pts.map((_, i) => i % 3 === 2 ? 1 : 0), 3)); g.setIndex(idx); return new THREE.Mesh(g, new THREE.MeshStandardMaterial()); };
    const row = (x0, z, k = 6) => { const p = [], t = []; for (let i = 0; i < k; i++) p.push(x0, i * 0.02, z, x0 + 0.02, i * 0.02, z); for (let i = 0; i + 1 < k; i++) { const a = i * 2; t.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } return [p, t]; };
    const put = (list, extra) => { const r = new THREE.Group(); for (const [p, t] of list) r.add(flat(p, t)); return {root: r, bound: true, hidden: false, ...extra}; };
    const v2 = {base: {root: new THREE.Group()}, slots: new Map()}, xs = m => [...m.geometry.getAttribute('position').array];
    const under = put([row(0, 0.02), row(0.02, 0.03)], {kind: 'top', more: null}), plate = put([row(0, 0), row(0.02, 0), row(0.3, 0)], {kind: 'accessory', more: {slot: 'accessory', n: 'platetest'}}), shirt = put([row(0, 0), row(0.02, 0)], {kind: 'top', more: {slot: 'top', n: 'shirttest'}});
    v2.slots.set('a', under); v2.slots.set('b', plate); M.over(THREE, v2); const [p0, p1, p2] = plate.root.children;
    const z = m => m.geometry.getAttribute('position').getZ(0); check(z(p0) > 0.02 && Math.abs(z(p0) - z(p1)) < 1e-6 && z(p2) === 0, 'a plate in two touching parts is laid over the cloth in one step; a part of it far from any cloth stays', [z(p0), z(p1), z(p2)]);
    v2.slots.delete('b'); v2.slots.set('c', shirt); const was = shirt.root.children.map(xs); M.over(THREE, v2); check(shirt.root.children.every((m, i) => JSON.stringify(xs(m)) === JSON.stringify(was[i])), 'a shirt is never moved out over another one'); }

  // ---- 7. the figure's head under a face of its own
  const hg = new THREE.BoxGeometry(0.2, 0.2, 0.2); hg.setIndex([0, 1, 2]);
  const headMesh = new THREE.Mesh(hg, Object.assign(new THREE.MeshStandardMaterial(), {name: 'cabdb7bff241a3ec/shader00_379efcef'}));
  const eyeMesh = new THREE.Mesh(hg.clone(), Object.assign(new THREE.MeshStandardMaterial(), {name: '8b77064d77daeedc/shader00_89a1cf72'}));
  headMesh.userData.sgLayer = eyeMesh.userData.sgLayer = 'c31870ed'; root.add(headMesh); root.add(eyeMesh);
  v.slots.set('55555555', {root: new THREE.Group(), more: {slot: 'face'}});
  let on = M.faces(v);
  check(on.head && !on.eyes && headMesh.userData.sgHidden === true && !eyeMesh.userData.sgHidden, 'a face of its own: the figure\'s own head hidden, its eyes stay until the face\'s eyes come');
  v.slots.set('55555555~eyes', {root: new THREE.Group(), more: {slot: 'face eyes'}});
  on = M.faces(v);
  check(on.eyes && eyeMesh.userData.sgHidden === true, 'the face\'s eyes: the figure\'s own eyes hidden');
  const hairRoot = new THREE.Group(); v.slots.set('base-hair', {root: hairRoot});
  check(M.faces(v).hair === true && hairRoot.visible === false, 'a face of its own: the figure\'s own hair file away too');
  v.slots.clear(); v.slots.set('base-hair', {root: hairRoot}); M.faces(v);
  check(!headMesh.userData.sgHidden && !eyeMesh.userData.sgHidden && hairRoot.visible === true, 'the face taken off: the figure\'s own head, eyes and hair again');
  v.slots.set('aaaa0001', {root: new THREE.Group(), more: {slot: 'hat', headSwap: true, place: 'head'}});
  on = M.faces(v);
  check(on.head && on.eyes && headMesh.userData.sgHidden === true && hairRoot.visible === false, 'an animal\'s head on a person: the own head, eyes and hair away');
  v.slots.clear(); M.faces(v);

  // ---- 7a. a whole body: every mesh of the figure's own hidden, and back
  v.slots.set('88888888', {root: new THREE.Group(), more: {slot: 'full', whole: true}});
  on = M.faces(v);
  check(on.whole && headMesh.userData.sgHidden === true && body.userData.sgHidden === true && eyeMesh.userData.sgHidden === true, 'a whole body: the figure\'s own body, head and eyes hidden');
  v.slots.clear(); M.faces(v);
  check(!headMesh.userData.sgHidden && !body.userData.sgHidden && !eyeMesh.userData.sgHidden, 'taken off: the figure\'s own body again');
  SHAPES.set('99999999', {'44e21c90': {model: name, cat: '8821ab7c'}});
  const beast = Object.keys(DOC.shapes).find(n => /^cr[a-z]_/.test(n) && !DOC.shapes[n][2]);
  SHAPES.set('9999999a', {'44e21c90': {model: beast, cat: 'ac82ad6b'}}); SHAPES.set('9999999b', {'44e21c90': {model: name, cat: 'ac82ad6b'}});
  check(M.item('jason', '99999999').more.whole === true && M.item('jason', '9999999a').more.whole === true && M.item('jason', '9999999b').more.whole === false && M.item('lucia', '00f9e728').more.whole === false,
    'whole bodies (8821ab7c) and full animals (an animal at ac82ad6b) replace the figure; people\'s full outfits at ac82ad6b do not');

  // ---- 7b. an eye piece of the list: its picture on the figure's own eyes, its own balls not drawn; off: the eyes' own picture
  const own = eyeMesh.material.map = new THREE.Texture(), pic = new THREE.Texture(), ball = new THREE.Mesh(hg.clone(), Object.assign(new THREE.MeshStandardMaterial(), {map: pic})), er = new THREE.Group();
  er.add(ball); v.slots.set('77777777', {root: er, more: {slot: 'eyes'}});
  check(M.eyes(v) === true && eyeMesh.material.map !== own && eyeMesh.material.map.userData.s3dEyeMix === true && ball.visible === false, 'an eye piece: its picture on the figure\'s eyes, its own balls hidden');
  v.slots.clear();
  check(M.eyes(v) === false && eyeMesh.material.map === own, 'taken off: the eyes\' own picture again');

  // ---- 8. the crosses
  check(M._t.decoOf('c3eec7e4', null) === 'crosses', 'Dook\'s jeans C3EEC7E4: the crosses');
  SHAPES.set('052e6d72', {'44e21c90': {model: name, deco: 'crosses'}});
  check(M._t.decoOf('052e6d72', null) === 'crosses' && M._t.decoOf('00f9e728', null) === '', 'a list entry with deco: its pattern; others: none');
  check(M.item('jason', '052e6d72').more.deco === 'crosses', 'the list\'s deco (a word) goes with the piece');
  const jeans = mk();
  check(M.deco(jeans, 'c3eec7e4', null) === 'crosses', 'the pattern is put on');
  const jm = jeans.children[0].material, sh = {vertexShader: THREE.ShaderLib.standard.vertexShader, fragmentShader: THREE.ShaderLib.standard.fragmentShader, uniforms: {}};
  jm.onBeforeCompile(sh);
  check(/vS3dDecoP = position/.test(sh.vertexShader) && /s3dCrossAt\(/.test(sh.fragmentShader) && (sh.fragmentShader.match(/s3dCrossAt\(vS3dDecoP/g) || []).length === 10 && /\|s3d-deco-crosses-/.test(jm.customProgramCacheKey()),
    'ten crosses in the garment\'s own space, its own shader program');
  check(!/\bhalf\b/.test(sh.fragmentShader.split('s3dCross')[1] || ''), 'no word GLSL keeps for itself');
  // 2026-12-25 trousers of several parts: every cross at one place for all of them (at a seam it was drawn twice, cut)
  { const part = (x0, x1) => { const g = new THREE.BufferGeometry(), P = [], N = []; for (let i = 0; i <= 40; i++) for (const x of [x0, x1]) { P.push(x, -0.15 - i * 0.0155, 0.1); N.push(0, 0, 1); } g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(Float32Array.from(N), 3)); return new THREE.Mesh(g, new THREE.MeshStandardMaterial()); };
    const legs = new THREE.Group(), a = part(-0.21, -0.12), b = part(-0.13, -0.02), c = part(0.02, 0.21); legs.add(a, b, c); M.deco(legs, 'c3eec7e4', null);
    const key = o => o.material.customProgramCacheKey().split('s3d-deco-')[1];
    check(key(a) && key(a) === key(b) && key(b) === key(c), 'jeans of several parts: the crosses at the same places in each'); }

  // ---- 8b. 2026-12-25 a see-through piece whose picture is only the cut (Fishnet Tights (Black) e8a4acd014ab43a0: white thread on black, its fourth
  // channel 255 everywhere): how much is seen is its lightness, in the piece's own colour (else a near black): dark threads, the skin in the holes
  { const pic = (f, a = () => 255) => { const w = 16, d = new Uint8Array(w * w * 4); for (let i = 0; i < w * w; i++) { const c = f(i % w, (i / w) | 0); d.set([...c, a(i)], i * 4); } return {data: d, width: w, height: w, raw: true}; };
    const net = pic((x, y) => (x % 4 === 0 || y % 4 === 0 ? [255, 255, 255] : [0, 0, 0])), m = M._t.maskOf(net, '');
    check(m && m.data[3] === 255 && m.data[17 * 4 + 3] === 0 && m.data[0] < 40 && m.data[17 * 4] < 40, 'a fishnet mask: the threads seen and dark, the holes clear');
    const red = M._t.maskOf(net, 'c02020');
    check(red && red.data[0] === 0xc0 && red.data[2] === 0x20 && red.data[3] === 255, '... in the piece\'s own colour when it has one');
    check(M._t.maskOf(pic(() => [200, 40, 60]), '') === null && M._t.maskOf(pic((x, y) => (x % 4 ? [0, 0, 0] : [255, 255, 255]), i => (i % 2 ? 0 : 255)), '') === null && M._t.maskOf(pic(() => [10, 10, 12]), '') === null,
      'a coloured picture, one with its own see-through channel, a plain dark cloth: as before'); }

  // ---- 8c. 2026-12-25 (the owner's torn grey suit): a damage piece on and off again. The drawn list of a mesh is its own copy, never the whole list
  // itself: the next cut under a tight dress was written into the whole list, and the body had holes for good
  { const bone = (n, p) => { const b = new THREE.Bone(); b.name = n; if (p) p.add(b); return b; }, hip = bone('SKEL_Pelvis'), arm = bone('SKEL_R_Forearm', hip);
    const g = new THREE.BufferGeometry(), n = 12; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('skinIndex', new THREE.BufferAttribute(Uint16Array.from({length: n * 4}, (_, i) => (i % 4 === 0 && i / 4 >= 6 ? 1 : 0)), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(Float32Array.from({length: n * 4}, (_, i) => (i % 4 === 0 ? 1 : 0)), 4));
    g.setIndex(Array.from({length: n}, (_, i) => i)); const whole = [...g.index.array].join();
    const o = new THREE.SkinnedMesh(g, new THREE.MeshStandardMaterial()), root = new THREE.Group(); root.add(hip, o); root.updateMatrixWorld(true); o.bind(new THREE.Skeleton([hip, arm]));
    const vv = {base: {root, bones: new Map([[hip.name, hip], [arm.name, arm]])}, slots: new Map([['d', {root: new THREE.Group(), more: {n: 'gore_r_forearm_01', cat: ''}}]])};
    M.wounds(THREE, vv);
    check(g.index.array.length === 6 && o.userData.sgIndex.length === 6 && g.index.array !== o.userData.sgIndex, 'a damage piece: the arm beyond it away, the drawn list its own copy');
    vv.slots.clear(); M.wounds(THREE, vv);
    check([...o.userData.sgIndex].join() === whole && [...g.index.array].join() === whole && g.index.array !== o.userData.sgIndex, 'taken off: the whole arm again, the drawn list its own copy');
    g.index.array.fill(0);
    check([...o.userData.sgIndex].join() === whole, 'a cut in the drawn list leaves the whole list alone (the torn grey suit)'); }

  // ---- 9. no maker's name for the user
  const src = fs.readFileSync(path.join(here, 'stage3d-more.js'), 'utf8');
  check(!/xeno/i.test(src) && !/xeno/i.test(fs.readFileSync(path.join(here, 'stage3d.locales.js'), 'utf8')), 'no maker\'s name in the page files');

  console.log(`stage3d-more: ${ok} passed, ${bad} failed`);
  process.exitCode = bad ? 1 : 0;
})().catch(e => { console.log('  FAIL (exception)', e && e.stack || e); process.exitCode = 1; });
