'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the colours of a piece's parts and of its prints (ui/stage3d-parts.js, ui/stage3d-prints.js, 2026-12-25): node ui/stage3d-parts.test.cjs
// The real files in a vm with the real lists (engine/others/partcolours.json, prints.json) and the real three.js: a piece's own colours go before those of its
// shape; a piece of another make in another way of wearing is left alone; each point of a part gets the part's colour, whatever the cloth's is (black too);
// a piece with a picture, skin and hair are left alone; the crosses lie on the jeans and not on the belt. No browser, WebGL, network or packages.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), here = __dirname;
let ok = 0, bad = 0;
const check = (x, what, more) => { if (x) ok++; else { bad++; console.log('  FAIL', what, more === undefined ? '' : JSON.stringify(more).slice(0, 300)); } };
(async () => {
  const THREE = await import(require('node:url').pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
  const list = n => JSON.parse(fs.readFileSync(path.join(here, '..', 'engine', 'others', n), 'utf8')), DOC = list('partcolours.json'), PR = list('prints.json'), asked = [];
  const win = {}, sb = {window: win, document: {}, console, setTimeout, clearTimeout, WeakMap, Map, fetch: async u => { asked.push(u); return {ok: true, json: async () => (/prints$/.test(u) ? PR : DOC)}; }};
  vm.createContext(sb);
  for (const f of ['stage3d-parts.js', 'stage3d-prints.js']) new vm.Script(fs.readFileSync(path.join(here, f), 'utf8'), {filename: f}).runInContext(sb);
  const P = win.Stage3DParts, R = win.Stage3DPrints;
  check(P.of('183ffc97', 'pantsjeans_mr1_045_regular_lw_long_full') === '', 'nothing before the list is here');
  check(await P.ready() === true && await R.ready() === true && asked.join() === '/api/stage3d/more/parts,/api/stage3d/more/prints', 'the two lists, asked for once', asked);
  await P.ready(); check(asked.length === 2, 'and only once');

  // ---- 1. which colours a piece has
  const jeans = 'pantsjeans_mr1_045_regular_lw_long_full', cross = 'pantsjeans_mr1_011_loose_mw_long_full', has = (w, n) => new RegExp('(?:^|,)' + n + '!?:').test(w);
  check(has(P.of('183ffc97', jeans), 14) && P.of('183FFC97', jeans) === DOC.items['183ffc97'], 'a pair of jeans of the shops has its own belt', P.of('183ffc97', jeans));
  check([14, 6, 30, 22, 26].every(n => has(P.of('052e6d72', cross), n)) && /14!:/.test(P.of('052e6d72', cross)), 'the jeans with the crosses: belt, buckle, rivets and the band under them, and no print on the belt', P.of('052e6d72', cross));
  check(P.of('00000000', 'no_such_shape') === '' && P.of('', '') === '', 'a piece of one colour: nothing');
  const [id, kin] = Object.entries(DOC.odd)[0]; check(P.of(id, kin.split(',')[0] + '_regular_c_hl_long_full') !== DOC.items[id] && P.of(id, 'player_story000_01_' + kin.split(',')[0] + '_x') !== DOC.items[id], 'another make in another way of wearing is not coloured by the photo', id);
  const hx = /^\d{1,3}!?:[0-9a-f]{6}$/; check(Object.values(DOC.items).concat(Object.values(DOC.shapes)).every(w => w.split(',').every(x => hx.test(x))), 'every colour of the list can be read');

  // ---- 2. the colours on the points
  const piece = (col, marks, o = {}) => {
    const g = new THREE.BufferGeometry(), n = marks.length; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    g.setAttribute('_color0', new THREE.BufferAttribute(new Uint8Array(marks.flatMap(m => [9, m, 7, 255])), 4, !!o.normalized));
    const m = new THREE.MeshPhysicalMaterial(); m.color.set(col); m.userData = {shader_name: o.shader || 'ped_standard'}; if (o.map) m.map = new THREE.Texture(); const mesh = new THREE.Mesh(g, m), all = new THREE.Group(); all.add(mesh); return {all, mesh, g, m};
  };
  const drawn = (x, i) => { const c = x.g.getAttribute('color'); return '#' + new THREE.Color(x.m.color.r * c.getX(i), x.m.color.g * c.getY(i), x.m.color.b * c.getZ(i)).getHexString(); };
  for (const [col, o] of [['#7490b2', {}], ['#000000', {}], ['#ffffff', {normalized: true}]]) {
    const x = piece(col, [2, 14, 6, 22], o); check(P.paint(THREE, x.all, '14!:2a2828,6:807b77') === true && x.m.vertexColors === true, 'painted: ' + col);
    check(drawn(x, 1) === '#2a2828' && drawn(x, 2) === '#807b77', 'belt and buckle have their colour on cloth of ' + col, [drawn(x, 1), drawn(x, 2)]);
    check(drawn(x, 0) === (col === '#000000' ? '#' + x.m.color.getHexString() : col) && drawn(x, 0) === drawn(x, 3), 'the cloth keeps its own', [drawn(x, 0), drawn(x, 3)]);
    const b = x.g.getAttribute('s3dBare'); check(b && b.getX(1) === 1 && !b.getX(0) && !b.getX(2), 'only the belt is marked as one no print lies on');
    check(x.m.userData.sgBase.equals(x.m.color), 'the colour to go back to is the one drawn');
  }
  for (const [what, o] of [['a piece with a picture of its own', {map: true}], ['skin', {shader: 'ped_skin'}], ['hair', {shader: 'strand_hair'}]]) { const x = piece('#808080', [2, 14], o); check(P.paint(THREE, x.all, '14:2a2828') === false && !x.g.getAttribute('color') && !x.m.vertexColors, what + ' is left alone'); }
  { const x = piece('#808080', [2, 2]); check(P.paint(THREE, x.all, '14:2a2828') === false && !x.m.vertexColors, 'a shape without that part: as it was'); x.g.deleteAttribute('_color0'); check(P.paint(THREE, x.all, '2:2a2828') === false, 'a file without the marks: as it was'); }

  // ---- 3. the prints: on the cloth, not on the belt
  check(R.has('052e6d72') && R.has('4baae1ad') && !R.has('00000000') && R.key('052e6d72') !== R.key('f743d19b') && R.key('00000000') === '', 'the crosses are a print, the mixed colours another one');
  const items = Object.entries(PR.items); check(items.every(([k, L]) => /^[0-9a-f]{8}$/.test(k) && L.length && L.every(l => l.length === 10 && (l[0] === 0 || l[0] === 1) && PR.pictures[l[1]] && l.slice(2, 9).every(Number.isFinite) && (l[9] === -1 || PR.inks[l[9]]))), 'every layer of every print names a map, a picture, its place and its inks');
  const src = fs.readFileSync(path.join(here, 'stage3d-prints.js'), 'utf8'); check(/s3dBare/.test(src) && /1\.0 - step\(0\.5, vS3dBare\)/.test(src), 'a print leaves out the parts no print lies on');
  console.log(`stage3d-parts: ${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
