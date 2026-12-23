// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection's page-side test (2026-12-22): node ui/detect/selftest.cjs. No browser and no pictures of others needed: the
// shipped files fit together, the steps answer in the contract's shape, and a picture that is not ours (noise, a flat colour,
// stripes) never comes back sure. Pictures we have are checked by engine/test_detect.py (it can decode them).
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const D = __dirname, P = require(path.join(D, 'pipeline.js')), KN = require(path.join(D, 'known.js'));
let bad = 0, n = 0;
const ok = (c, what) => { n++; if (!c) { bad++; console.log('FAIL', what); } };
const ab = b => b.buffer.slice(b.byteOffset, b.byteOffset + b.length);

// 1. the files
const files = {};
let total = 0;
for (const k of ['models', 'faces', 'clothes', 'known']) {
  const j = JSON.parse(fs.readFileSync(path.join(D, k + '.json'), 'utf8')), b = fs.readFileSync(path.join(D, k + '.bin'));
  total += b.length + fs.statSync(path.join(D, k + '.json')).size;
  files[k] = [j, ab(b)];
}
for (const f of ['core.js', 'worker.js', 'pipeline.js', 'nn.js', 'known.js']) total += fs.statSync(path.join(D, f)).size;
ok(total < 60e6, 'all files under 60 MB (' + (total / 1e6).toFixed(1) + ' MB)');
const mb = fs.readFileSync(path.join(D, 'models.bin'));
ok(crypto.createHash('sha256').update(mb).digest('hex') === files.models[0].sha256, 'models.bin sha256 = models.json');
ok(mb.slice(0, 4).toString() === 'AXNN' && fs.readFileSync(path.join(D, 'known.bin')).slice(0, 4).toString() === 'AXKP', 'file kinds');
for (const [name, m] of Object.entries(files.models[0].models)) {
  for (const op of m.ops) if (op.w) ok(8 + op.w[0] + op.w[1] <= mb.length && 8 + op.b + 4 * op.cout <= mb.length, name + ' weights inside the file');
}

// 2. the steps
const S = P.create(files), c = P.counts(S);
ok(c.faces >= 1250, 'faces: the index looks that have a card and the extra ones (' + c.faces + ')');     // (63 are left out by name: engine/test_detect.py)
ok(c.clothes > 4000 && c.hair > 100 && c.tattoos > 100 && c.weapons > 50 && c.cars > 500 && c.wheels > 100, 'sets counted ' + JSON.stringify(c));
const looks = new Set();
S.faces.meta.groups.forEach((g, i) => { if (S.faces.meta.kind[i] !== 'player') for (const [w, id] of g) { ok(w === 0 || w === 1, 'who 0|1'); looks.add(w + '/' + id); } });
ok(looks.size === c.faces, 'every look once');

function picture(w, h, fill) {
  const d = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4, v = fill(x, y); d[i] = v[0]; d[i + 1] = v[1]; d[i + 2] = v[2]; d[i + 3] = 255; }
  return {data: d, width: w, height: h};
}
let seed = 7;
const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
const pics = {noise: picture(320, 200, () => [rnd() * 255, rnd() * 255, rnd() * 255]), flat: picture(200, 200, () => [90, 30, 160]),
  stripes: picture(400, 240, x => (x >> 4) & 1 ? [250, 250, 250] : [10, 10, 10])};
for (const [name, img] of Object.entries(pics)) {
  const s = P.scan(S, img);
  ok(s.w === img.width && s.h === img.height && Array.isArray(s.faces) && Array.isArray(s.parts) && typeof s.ms === 'number', name + ': scan shape');
  for (const f of s.faces) ok(f.box.length === 4 && f.score >= 0 && f.score <= 1 && f.front >= 0 && f.front <= 1, name + ': face shape');
  for (const set of ['faces', 'clothes', 'hair', 'tattoos', 'weapons', 'cars', 'wheels']) {
    const m = P.match(S, img, {set, box: [10, 10, 100, 100], kind: set === 'clothes' ? 'top' : undefined, top: 8});
    ok(Array.isArray(m.list) && m.list.length <= 8, name + ' ' + set + ': list');
    ok(m.list.every(e => e.sure === 'low' && e.set === set && typeof e.id === 'string' && typeof e.score === 'number'), name + ' ' + set + ': never sure');
  }
}
// (2026-12-23) a box with no face in it (a flat colour, noise) says so: face false, so the page can say "No face in this box"
for (const name of ['flat', 'noise']) { const m = P.match(S, pics[name], {set: 'faces', box: [20, 20, 160, 160], top: 8}); ok(m.face === false && m.list.every(e => e.sure === 'low'), name + ': no face in the box: face false'); }
const mm = P.matchMany(S, [{img: pics.noise, box: [0, 0, 200, 200]}, {img: pics.flat, box: [10, 10, 150, 150]}], {top: 8});
ok(mm.pictures === 2 && mm.list.length === 8 && mm.face === false && mm.list.every(e => e.sure === 'low' && e.set === 'faces'), 'two pictures together: one answer, never sure without a face in each (2026-12-23)');
const mf = P.match(S, pics.noise, {set: 'faces', box: [0, 0, 200, 200], top: 8, who: 1});
ok(mf.list.length === 8 && mf.list.every(e => e.who === 1), 'faces: who filter, top');
const both = P.match(S, pics.noise, {set: 'clothes', box: [0, 0, 200, 200], kind: 'top', top: 8});
ok(new Set(both.list.map(e => e.who)).size === 2, 'clothes with no side given: pieces of both sides (2026-12-23)');
const mc = P.match(S, pics.noise, {set: 'clothes', box: [0, 0, 200, 200], kind: 'shoes', top: 5});
ok(mc.list.length === 5 && mc.list.every(e => /^[0-9a-f]{8}$/.test(e.id) && S.clothes.meta.place[S.clothes.meta.styles.indexOf(e.style)] === 'shoes'), 'clothes: 8 hex ids of that place');

// 3. the fingerprint is the picture's, not the box's size: the same picture made 2x bigger keeps its hash within a few bits
const soft = (x, y, k) => [128 + 100 * Math.sin(x / (40 * k)) * Math.cos(y / (55 * k)), 120 + 90 * Math.sin((x + y) / (70 * k)), 200 - y / (3 * k)];
const a = KN.fingerprint(picture(400, 240, (x, y) => soft(x, y, 1))), big = picture(800, 480, (x, y) => soft(x, y, 2));
const b = KN.fingerprint(big), pop = x => x.toString(2).split('1').length - 1;
ok(pop((a.hash[0] ^ b.hash[0]) >>> 0) + pop((a.hash[1] ^ b.hash[1]) >>> 0) <= 4, 'fingerprint stays when the picture is resized');

console.log(bad ? `detect selftest: ${bad} of ${n} FAILED` : `detect selftest: all ${n} checks passed`);
process.exit(bad ? 1 : 0);
