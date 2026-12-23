'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Tattoos on the figure (2026-12-23): a tattoo keeps its place when another one is taken off, and a brown photo of black ink is drawn in black.
//   node ui/body3d/ink.test.cjs          or, from ui/selftest.cjs:  await require(path.join(here, 'body3d', 'ink.test.cjs'))({check});
// No packages, browser or network: the real ink.js and stage3d-ink.js with a small stand-in for three.js; the places and pictures are made up.
const path = require('path'), {pathToFileURL} = require('url'), here = __dirname, ui = path.dirname(here);

module.exports = async function inkChecks({check}) {
  const {Ink, sepia} = await import(pathToFileURL(path.join(here, 'ink.js')).href), {GameInk} = await import(pathToFileURL(path.join(ui, 'stage3d-ink.js')).href);
  class V4 { set(...a) { this.a = a; return this; } }
  class Tex { constructor(data) { this.image = {data}; } dispose() {} }
  const THREE = {DataArrayTexture: Tex, Vector4: V4, RGBAFormat: 1, LinearMipmapLinearFilter: 2, LinearFilter: 3};
  const place = point => ({c: [0, 0, 0], up: [0, 1, 0], right: [1, 0, 0], n: [0, 0, 1], R: 1, w: 1, h: 1, point, side: 1});
  const fake = K => class extends K { constructor() { super(THREE, null, () => ''); } async pic() { return {bytes: new Uint8Array(4), w: 1, h: 1}; } };
  const where = ink => Object.fromEntries(ink.list.map(x => [x.id, x.at.point]));
  // the arm: places 10, 11, 12, 13 (upper arm first)
  { const I = fake(Ink), ink = new I(); ink.slots = (who, zone) => zone === 'larm' ? [10, 11, 12, 13].map(place) : [];
    await ink.set('lucia', [{id: 'tomas', zone: 'larm'}, {id: 'floral', zone: 'larm'}, {id: 'rose', zone: 'larm'}]);
    const a = where(ink); await ink.set('lucia', [{id: 'floral', zone: 'larm'}, {id: 'rose', zone: 'larm'}]); const b = where(ink);
    check(a.floral === 11 && b.floral === 11 && b.rose === 12, 'Ink: a tattoo keeps its place when one before it is taken off', JSON.stringify([a, b]));
    await ink.set('lucia', [{id: 'floral', zone: 'larm'}, {id: 'rose', zone: 'larm'}, {id: 'new', zone: 'larm'}]);
    check(where(ink).new === 10 && where(ink).floral === 11, 'Ink: a new tattoo takes the first free place', JSON.stringify(where(ink)));
    const r = await ink.set('lucia', ['a', 'b', 'c', 'd', 'e'].map(id => ({id, zone: 'larm'})));
    check(r.more.length === 1 && ink.list.length === 4 && new Set(ink.list.map(x => x.at.point)).size === 4, 'Ink: no two tattoos on one place, the one too many is named', JSON.stringify(r)); }
  // both legs take a pair of places (left, right)
  { const I = fake(Ink), ink = new I(); ink.slots = (who, zone) => zone === 'legs' ? [20, 21, 22, 23, 24, 25].map(place) : [];
    await ink.set('lucia', [{id: 'a', zone: 'legs'}, {id: 'b', zone: 'legs'}]); await ink.set('lucia', [{id: 'b', zone: 'legs'}]);
    check(JSON.stringify(ink.list.map(x => x.at.point)) === '[22,23]', 'Ink: a tattoo on both legs keeps its pair of places', JSON.stringify(ink.list.map(x => x.at.point))); }
  // the stage's legs (one place a leg, stage3d-ink.js)
  { const G = fake(GameInk), ink = new G(); const L = [30, 31, 32].map(place), R = [40, 41, 42].map(place);
    ink.slots = function (who, zone) { return zone.startsWith('@') ? [this.one[zone]] : zone === 'lleg' ? L : zone === 'rleg' ? R : []; };
    const base = Ink.prototype.slots; Ink.prototype.slots = function (who, zone) { return zone === 'lleg' ? L : zone === 'rleg' ? R : base.call(this, who, zone); };
    try {
      await ink.set('lucia', [{id: 'a', zone: 'lleg'}, {id: 'b', zone: 'lleg'}, {id: 'c', zone: 'legs'}]); const before = ink.list.map(x => x.id + x.at.point).join();
      await ink.set('lucia', [{id: 'b', zone: 'lleg'}, {id: 'c', zone: 'legs'}]); const after = ink.list.map(x => x.id + x.at.point).sort().join();
      check(/b31/.test(before) && after === 'b31,c32,c40', 'Ink: on the stage a leg tattoo keeps its place too', before + ' / ' + after);
    } finally { Ink.prototype.slots = base; } }
  // what colour the ink is
  { const n = 64, T = (fn) => { const t = new Float32Array(n * n * 3).fill(1); for (let y = 20; y < 44; y++) for (let x = 20; x < 44; x++) t.set(fn(x, y), (y * n + x) * 3); return t; };
    check(sepia(T((x, y) => x < 30 ? [.3, .24, .05] : [.95, .93, .72]), n), 'Ink: a brown photo of a drawing counts as black ink');
    check(!sepia(T((x, y) => x < 30 ? [.2, .6, .2] : [.9, .2, .2]), n), 'Ink: a picture in green and red keeps its colours');
    check(!sepia(T(() => [.95, .2, .2]), n), 'Ink: one strong red keeps its colour');
    check(!sepia(new Float32Array(n * n * 3).fill(1), n), 'Ink: an empty picture is no sepia'); }
};
if (require.main === module) { let bad = 0, n = 0; module.exports({check: (ok, name, more) => { n++; if (!ok) bad++; console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok || !more ? '' : '  ' + more)); }}).then(() => { console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0); }); }
