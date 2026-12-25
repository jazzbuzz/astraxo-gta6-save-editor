'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the tattoos on the 3D figure (ui/stage3d-inkmap.js, 2026-12-24): node ui/stage3d-inkmap.test.cjs
// The real files with the real three.js of ui/vendor and the real lists of engine/others, on made-up skin meshes. No browser, WebGL or network: a picture and a
// canvas are stand-ins that write down what is asked of them.
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const here = __dirname, read = f => fs.readFileSync(path.join(here, f), 'utf8'), others = f => fs.readFileSync(path.join(here, '..', 'engine', 'others', f));
let ok = 0, bad = 0;
const check = (x, what, more) => { if (x) ok++; else { bad++; console.log('  FAIL', what, more === undefined ? '' : JSON.stringify(more)); } };

(async () => {
  const THREE = await import(pathToFileURL(path.join(here, 'vendor', 'three', 'build', 'three.module.min.js')).href);
  const {InkMap} = await import('data:text/javascript,' + encodeURIComponent(read('stage3d-inkmap.js')));
  const raw = others('inkmap.bin'), map = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length), places = JSON.parse(others('inkplaces.json'));

  // ---- the stand-ins: a canvas that remembers, a picture that comes or does not
  const log = [], missing = new Set(); let waits = [], hold = false;
  const ctx = c => { let M = [1, 0, 0, 1, 0, 0], A = 1, box = null, kept = []; return {
    set globalAlpha(x) { A = x; }, get globalAlpha() { return A; }, setTransform(...m) { M = m; }, transform(...m) { M = m; }, clearRect() { log.push(['clear', c.width]); }, save() { kept.push([M, A, box]); }, restore() { [M, A, box] = kept.pop(); },
    beginPath() {}, rect(...r) { box = r; }, clip() {}, drawImage(im, ...at) { if (c.made) log.push(['draw', im.hash || im.src || '', M.map(x => +x.toFixed(3)), A, box && box.map(x => +x.toFixed(3)), c.width]); else c.hash = im.src; },
    getImageData: () => ({data: new Uint8ClampedArray([0, 128, 0, 255, 255, 128, 0, 255, 0, 0, 0, 0])}), putImageData(d) { c.dyed = [...d.data]; }}; };
  globalThis.document = {createElement: () => { const c = {width: 1, height: 1, getContext: () => c.g ||= ctx(c)}; return c; }};
  globalThis.Image = class { constructor() { this.naturalWidth = 2; this.naturalHeight = 1; } decode() { const h = this.src; if (missing.has(h)) return Promise.reject(new Error('no picture')); return hold ? new Promise(r => waits.push(r)) : Promise.resolve(); } };
  const made = m => { const w = m.zones.map(z => z.size); const was = m.draw.bind(m); m.draw = (z, rows) => { if (!z.canvas) { z.canvas = document.createElement('canvas'); z.canvas.width = z.canvas.height = z.size; } z.canvas.made = true; was(z, rows); }; return w; };
  const ink = (o = {}) => { const m = new InkMap(THREE, {places, map, url: h => h, small: false, ...o}); made(m); return m; };

  // ---- the lists
  const M = ink(); check(!M.known('08683747'), 'before the lists are read no tattoo is known'); check(await M.ready() === true, 'the lists are read');
  check(M.bodies.length >= 4 && ['lucia', 'jason'].every(w => ['b4d9d470', 'e0622b84'].every(l => M.bodies.some(b => b.who === w && b.layer === l))), 'the map of both bodies, arms and legs', M.bodies.map(b => [b.who, b.layer, b.count]));
  check(M.bodies.every(b => b.map.length === b.count * 4 && b.map.some(x => x > 60000)), 'a place for every point');
  check(M.bodies.every(b => { let n = 0; for (let i = 0; i < b.count; i++) if (b.map[i * 4] === 65535 && b.map[i * 4 + 1] === 65535) n++; return ['lucia', 'jason'].includes(b.who) ? n === 0 : n > 20 && n < 400; }), 'only the hem tucked in at the waist of a whole body has no place');
  check(M.bodies.every(b => (b.two || []).every(([i, x, y]) => i < b.count && b.map[i * 4 + 2] === x && b.map[i * 4 + 3] === y && (b.map[i * 4] !== x || b.map[i * 4 + 1] !== y))) && M.bodies.some(b => b.two.length > 100), 'a point on a cut of the map has both its places');
  check(Object.keys(places.items).length > 4000 && M.known('08683747') && !M.known('constructor') && !M.known('ffffffff'), 'the list knows the tattoos it places, and nothing else');
  const none = new InkMap(THREE, {places: null, map: null}); globalThis.fetch = async () => ({ok: false, status: 404}); check(await none.ready() === false && !none.known('08683747'), 'the lists are not there: nothing is known, no crash');
  let asked = 0; globalThis.fetch = async u => { asked++; return {ok: true, json: async () => places, arrayBuffer: async () => map}; };
  const net = new InkMap(THREE); await Promise.all([net.ready(), net.ready()]); await net.ready(); check(asked === 2, 'the two lists are asked for once', asked);

  // ---- made-up skins: the marked points of a body where the map has them, everything else at the middle
  const skin = (layer, body, off = 0) => {
    const g = new THREE.BufferGeometry(), P = new Float32Array(body.count * 3); for (const [i, x, y, z] of body.probe) P.set([x + off, y, z], i * 3);
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(body.count * 2), 2));
    const m = new THREE.MeshPhysicalMaterial(), o = new THREE.SkinnedMesh(g, m); m.name = 'x/shader00_210fbc6a'; o.userData.sgLayer = layer; o.bindMatrix = new THREE.Matrix4(); return o;
  };
  const head = name => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(6), 2)); const m = new THREE.MeshPhysicalMaterial(); m.name = name; const o = new THREE.Mesh(g, m); o.userData.sgLayer = 'c31870ed'; return o; };
  const up = M.bodies.find(b => b.who === 'lucia' && b.layer === 'b4d9d470'), low = M.bodies.find(b => b.who === 'lucia' && b.layer === 'e0622b84');
  const figure = (off = 0) => { const root = new THREE.Group(), A = skin('b4d9d470', up, off), B = skin('e0622b84', low, off), F = head('h/shader00_379efcef'), E = head('h/shader00_89a1cf72'); root.add(A, B, F, E); return {root, A, B, F, E}; };
  const f = figure();
  let before = 0; f.A.material.onBeforeCompile = () => { before++; };
  check(M.wear(f.root, new Map(), false).join() === 'true,true,true' && !f.A.geometry.getAttribute('tatMap'), 'only looking: all three skins are known, nothing is changed');
  check(M.wear(f.root, new Map()).join() === 'true,true,true' && f.A.geometry.getAttribute('tatMap').count === up.count && f.A.geometry.getAttribute('tatMap').normalized, 'the arms\' skin gets its map');
  check(!f.E.material.userData.s3dTattoos && !!f.F.material.userData.s3dTattoos, 'the head\'s skin takes ink, the eyes do not');
  check(M.wear(figure(.002).root, new Map()).join() === 'false,false,true', 'another body of the same number of points: no map, only its head');
  const U = new Map([['x', {root: f.A, more: null}]]); check(M.wear(f.root, U, false).join() === 'false,true,true', 'a piece of clothing is no skin');
  f.F.userData.sgHidden = true; const face = new THREE.Group(), own = head('list'); face.add(own); const slots = new Map([['f', {root: face, more: {slot: 'face'}}]]);
  check(M.wear(f.root, slots).join() === 'true,true,true' && own.material.userData.s3dTattoos === M, 'another face of the list takes the ink of the head');
  check(M.wear(f.root, new Map([['f', {root: face, more: {slot: 'face', headSwap: true}}]]), false).join() === 'true,true,false', 'an animal\'s head has another map: no ink');
  f.A.userData.sgHidden = f.B.userData.sgHidden = true; check(M.wear(f.root, new Map(), false).join() === 'false,false,false', 'a monster\'s body instead of the own one: no ink'); delete f.A.userData.sgHidden; delete f.B.userData.sgHidden; delete f.F.userData.sgHidden;

  // ---- the shader: into the real one of three.js, beside what is there already
  const lib = THREE.ShaderLib.physical, sh = () => ({uniforms: {}, vertexShader: lib.vertexShader, fragmentShader: lib.fragmentShader}), a = sh(), h = sh();
  f.A.material.onBeforeCompile(a); f.F.material.onBeforeCompile(h);
  check(before === 1, 'what another layer does to the skin still happens');
  check(a.vertexShader.includes('attribute vec4 tatMap;') && a.vertexShader.includes('vTatMap = tatMap;') && h.vertexShader.includes('vTatMap = uv.xyxy;') && !h.vertexShader.includes('tatMap;\n#include'), 'the body reads its second map, the head its first');
  check([a, h].every(s => (s.fragmentShader.match(/tattooed\(/g) || []).length === 2 && s.fragmentShader.indexOf('varying vec3 vViewPosition') < s.fragmentShader.indexOf('vec3 tattooed') && s.fragmentShader.indexOf('#include <map_fragment>') < s.fragmentShader.indexOf('tatAt = ')), 'the ink goes on after the skin\'s own picture');
  check(h.fragmentShader.includes('vMapUv') && a.uniforms.tatOn === M.zones[0].uniforms.tatOn && h.uniforms.tatOn === M.zones[2].uniforms.tatOn, 'each skin reads the picture of its own map');
  check(f.A.material.customProgramCacheKey() !== f.F.material.customProgramCacheKey(), 'two programs, not one for both');
  M.wear(f.root, new Map()); f.A.material.onBeforeCompile(sh()); check(before === 2, 'worn again: the lines are added once');

  // ---- the inks of a picture: the first everywhere, red the second, blue the third, green the shade
  const px = new Uint8ClampedArray([0, 127.5, 0, 255, 255, 127.5, 0, 255, 0, 127.5, 255, 255, 0, 255, 0, 255, 9, 9, 9, 0]); InkMap.dye(px, ['102030', '405060', '708090']);
  check([...px.subarray(0, 12)].map(x => Math.round(x / 4)).join() === [16, 32, 48, 255, 64, 80, 96, 255, 112, 128, 144, 255].map(x => Math.round(x / 4)).join() && px[12] > 16 && px[12] <= 21 && px[16] === 9, 'the three inks and their shade; an empty point stays', [...px]);

  // ---- put on: order, place, strength, the arm's own part of the map
  const id0 = Object.keys(places.items).find(k => places.items[k].length === 2 && places.items[k].every(r => r[0] === 0 && r[9])), id1 = Object.keys(places.items).find(k => k !== id0 && places.items[k].length === 1 && places.items[k][0][0] === 0);
  const leg = Object.keys(places.items).find(k => places.items[k].length === 1 && places.items[k][0][0] === 1), top = Object.keys(places.items).find(k => places.items[k].length === 1 && places.items[k][0][0] === 2);
  log.length = 0; let r = await M.set([id0, id1]); let D = log.filter(x => x[0] === 'draw');
  check(r.drawn.join() === [id0, id1].join() && !r.more.length && D.length === 3 && M.zones[0].uniforms.tatOn.value === 1 && M.zones[1].uniforms.tatOn.value === 0, 'two tattoos on the arms: their pictures in order, the legs\' map stays empty', [r, D.length]);
  { const [, , A, B, C, Dd, E, Ff, s, box] = places.items[id0][0], n = 2048, w = D[0]; check(w[2].join() === [A, B, C, Dd, E, Ff].map(x => +(x * n).toFixed(3)).join() && w[3] === s && w[4].join() === [box[0] * n, box[1] * n, (box[2] - box[0]) * n, (box[3] - box[1]) * n].map(x => +x.toFixed(3)).join() && w[5] === n, 'its place, turn and size, its strength, its part of the map', w); }
  const pic = M.zones[0].uniforms.tatPic.value; check(pic.isTexture && pic.flipY === false && pic.premultiplyAlpha === true, 'one picture for the whole map');
  log.length = 0; r = await M.set([id0, id1]); check(!log.length && r.drawn.length === 2 && M.zones[0].uniforms.tatPic.value === pic, 'the same again: nothing is painted');
  log.length = 0; r = await M.set([id1, id0]); D = log.filter(x => x[0] === 'draw'); check(D.length === 3 && D[0][1] === places.pictures[places.items[id1][0][1]], 'another order: painted again, the later one on top', D.map(x => x[1]));
  r = await M.set([leg, top]); check(r.drawn.length === 2 && M.zones.map(z => z.uniforms.tatOn.value).join() === '0,1,1' && M.zones[0].uniforms.tatPic.value === null, 'arms off, a leg and the neck on: the arms\' picture is given back', M.zones.map(z => z.uniforms.tatOn.value));
  const gone = places.pictures[places.items[id1][0][1]]; M.pics.clear(); missing.add(gone); r = await M.set([id1, leg]); check(r.drawn.join() === leg && r.more.join() === id1, 'a picture that does not come: said so, the other one is on', r); missing.clear();
  r = await M.set([id1]); check(r.drawn.join() === id1, 'asked for again the next time'); r = await M.set(['ffffffff', leg]); check(r.more.join() === 'ffffffff' && r.drawn.join() === leg, 'an unknown one is said, not drawn');
  hold = true; M.pics.clear(); const slow = M.set([id0]); hold = false; const fast = await M.set([leg]); waits.forEach(x => x()); check(await slow === null && fast.drawn.join() === leg && M.zones[0].uniforms.tatOn.value === 0, 'a newer call came: the older one stops and paints nothing');
  { const L = Object.keys(places.items).filter(k => places.items[k][0][0] === 0).slice(0, 30); let now = 0, most = 0; const pic = M.picture; M.picture = async row => { now++; most = Math.max(most, now); const x = await pic.call(M, row); now--; return x; };
    r = await M.set(L); M.picture = pic; check(r.drawn.length === 30 && most === 4 && M.pics.size <= 32, 'thirty at once: all are on, four pictures at a time, not all of them kept', [r.drawn.length, most, M.pics.size]); }
  r = await M.set([]); check(!r.drawn.length && M.zones.every(z => !z.uniforms.tatOn.value && !z.uniforms.tatPic.value && !z.canvas), 'all off: every picture is given back');
  M.wear(figure(.002).root, new Map()); r = await M.set([leg, top]); check(r.drawn.join() === top && r.more.join() === leg, 'on a body without a map only the head\'s tattoo is drawn', r);
  check(new InkMap(THREE, {small: true}).zones.map(z => z.size).join() === '1024,1024,512' && M.zones.map(z => z.size).join() === '2048,2048,1024', 'a phone paints smaller pictures');
  M.wear(f.root, new Map()); { const s = M.spot(id1), b = up; check(s && s.zone === 0 && s.off < .05 && s.point < b.count, 'where a tattoo is on the body, for the camera', s); }
  M.dispose(); check(await M.set([leg]) === null && M.zones.every(z => !z.uniforms.tatPic.value), 'put away: nothing is left');

  // ---- the stage: exact first, the rest as before, and nothing at all while no tattoo is worn
  const st = read('stage3d.js'), now = st.slice(st.indexOf('async inkNow() {'), st.indexOf('// a picture of what is shown'));
  check(now.indexOf('!want.list.length)) return;') > 0 && now.indexOf('!want.list.length)) return;') < now.indexOf('this.inkOpt.load()') && read('stage3d-ink.js').includes("export {InkMap} from './stage3d-inkmap.js';"), 'no tattoo worn: the layer is not even loaded');
  check(/left = want\.list\.filter\(x => !exact\.includes\(x\)/.test(now), 'one drawn at its place is never drawn a second time by its body part');
  check(/m\.onBeforeCompile = \(s, r\) => \{ before\?\.call\(m, s, r\); this\.paint\(s\); \}/.test(read('stage3d-ink.js')), 'the older layer leaves this one on the skin');
  console.log(`stage3d-inkmap: ${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('  FAIL', e && e.stack); process.exit(1); });
