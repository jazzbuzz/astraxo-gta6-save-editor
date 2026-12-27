'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-27 GTA 6 FITS' PHOTOS (engine/rims/gtafits, tools/gtafits_pictures.py): which picture a piece gets (ui/npc-data.js photo(), fitsPhoto()). The
// card of the big list keeps its own picture; another colour of it shows the photo of exactly that colour, worn the plain way; a piece on no card
// shows GTATor's photo first, then GTA 6 Fits', then only the picture of its model; a code nobody has a photo of never gets another one's.
// ui/selftest.cjs calls it: const fitsPhotoChecks = () => require('./selftest.fits.cjs')({check}); alone: node ui/selftest.fits.cjs
const fs = require('fs'), path = require('path'), vm = require('vm');
const BASE = '44e21c90', BACK = 'b8ccc339', n = h => parseInt(h, 16);
const PARTS = {places:[['x:hats', 'head', 'Hats', [['596dbab8', '', '']]]], states:[BASE, BACK], maps:[''], tones:['', 'ff0000', '0000ff'], names:['', 'Cap'], drawn:[], closed:[[], []],
  // one card, the red cap: red, blue, the blue one the other way round, and a colour only GTATor has a photo of
  cards:[[0, 0, 0, 'Cap', 'hatcap_mr1_000', 'b', 0, '', 0, [n('aaaaaaa1'),0,0,1,1,0, n('aaaaaaa2'),0,0,2,1,0, n('aaaaaaa2'),1,0,2,1,0, n('aaaaaaa3'),0,0,0,1,0]]]};
const PICS = {gt:['aaaaaaa3', 'bbbbbbb1'], gf:['aaaaaaa1', 'aaaaaaa2', 'ccccccc1'], x:['shades_mr1_000'], n:[], nz:{near:[], whole:[]}, z:{}};
module.exports = async ({check}) => {
  const page = async pics => {
    const box = vm.createContext({console, setTimeout, clearTimeout}); box.window = box;
    new vm.Script(fs.readFileSync(path.join(__dirname, 'npc-data.js'), 'utf8'), {filename:'npc-data.js'}).runInContext(box);
    const asked = [], h = {MOCK:false, request:async name=>{ asked.push(name); return JSON.parse(JSON.stringify({all_parts:PARTS, all_pics:pics}[name])); }, render() {}};
    const early = box.NpcData.fitsPhoto(h, 'ccccccc1'); box.NpcData.parts(h); for (let i = 0; i < 5; i++) await new Promise(r=>setTimeout(r, 0));
    return {D:box.NpcData, h, asked, early};
  };
  const {D, h, asked, early} = await page(PICS), href = (id, model = '', state) => D.photo(id, model, state)?.href || '';
  check(early === '' && href('aaaaaaa1', '', BASE) === `pic/p/aaaaaaa1${BASE}.webp`, 'GTA 6 Fits: nothing before the list is here, and a card keeps its own picture for its own colour', href('aaaaaaa1', '', BASE));
  check(href('aaaaaaa2', '', BASE) === 'pic/gf/aaaaaaa2.webp' && D.photo('aaaaaaa2', '', BASE).exact === true && D.photo('aaaaaaa2', '', BASE).by === '', 'GTA 6 Fits: another colour of a card shows the photo of exactly that colour, no name on it (credited on GitHub)', href('aaaaaaa2', '', BASE));
  check(href('aaaaaaa2', '', BACK) === `pic/p/aaaaaaa1${BASE}.webp` && href('aaaaaaa3', '', BASE) === `pic/p/aaaaaaa1${BASE}.webp`, 'GTA 6 Fits: worn another way, or a colour it has no photo of: the card’s picture, as before', [href('aaaaaaa2', '', BACK), href('aaaaaaa3', '', BASE)]);
  check(href('bbbbbbb1', 'shades_mr1_000') === 'pic/gt/bbbbbbb1.webp' && D.photo('bbbbbbb1').by === 'GTATor', 'GTATor’s photo stays first, with its name');
  check(href('ccccccc1', 'shades_mr1_000') === 'pic/gf/ccccccc1.webp' && href('ddddddd1', 'shades_mr1_000') === 'pic/x/shades_mr1_000.webp' && href('ddddddd1') === '', 'GTA 6 Fits: a piece on no card shows its own photo before its model’s picture, and a code without one never gets another’s');
  check(D.fitsPhoto(h, 'ccccccc1') === 'pic/gf/ccccccc1.webp' && ['bbbbbbb1', 'ddddddd1', '', 'lucia/ccccccc1', 'CCCCCCC1', '../ccccccc1'].every(c=>D.fitsPhoto(h, c) === ''), 'GTA 6 Fits: only an exact code finds a photo');
  for (let i = 0; i < 50; i++) D.fitsPhoto(h, 'ccccccc1');
  check(asked.filter(x=>x === 'all_pics').length === 1, 'GTA 6 Fits: the list is asked for once', asked);
  const old = await page({gt:PICS.gt, x:PICS.x});
  check(old.D.photo('aaaaaaa2', '', BASE).href === `pic/p/aaaaaaa1${BASE}.webp` && old.D.fitsPhoto(old.h, 'ccccccc1') === '', 'without the photos (the public source before its pictures) the page is as before');
  const app = fs.readFileSync(path.join(__dirname, 'app.js'), 'utf8'), rule = app.match(/gtp\?\.href && (\/\^pic\\\/.*?\$\/)\.test/)?.[1];
  check(rule && new Function('x', `return ${rule}.test(x)`)('pic/gf/ccccccc1.webp') && !new Function('x', `return ${rule}.test(x)`)('pic/gf/../x.webp'), 'the picture boxes take the address of such a photo, and nothing like it', rule);
  // 2.6.2 (the owner: "You have to put a tab like story outfits"): their button stood past the edge of a row that moved sideways. Every group of the
  // Outfits page is in view beside the figure; only a phone keeps one row to swipe
  const css = fs.readFileSync(path.join(__dirname, 'studio.css'), 'utf8'), block = w => css.split(`@container stopage (max-width:${w}px){`)[1]?.split('\n}')[0] || '';
  check(/\.sto-page \.bx-side\{[^}]*flex-wrap:wrap/.test(block(820)) && !/\.oz \.bx-side\{[^}]*(nowrap|overflow-x)/.test(block(820)) && /\.oz \.bx-side\{flex-wrap:nowrap;overflow-x:auto/.test(block(340)),
    'Outfits: every group is in view, also the story outfits; one row to swipe only on a phone');
  // 2026-12-27: the page's redraw takes every attribute off that its new text does not have (ui/app.js), a mark like dataset.on = '1' too: whoever trusts one listens
  // once more after each drawing (a file of 5 looks went into My looks 12 times, an arrow key went 10 looks further). A WeakSet or WeakMap stays
  const marked = fs.readdirSync(__dirname).filter(f=>/\.js$/.test(f)).filter(f=>/\.dataset\.(\w+)\) return;\s*\w+\.dataset\.\1 ?= ?'1';\s*\w+\.addEventListener|!\w+\.dataset\.(\w+)\) \{\s*\w+\.dataset\.\2 ?= ?'1';\s*\w+\.addEventListener/.test(fs.readFileSync(path.join(__dirname, f), 'utf8')));
  check(!marked.length, 'no page file trusts a mark on an element to listen only once (the redraw takes it off)', marked);
};
if (require.main === module) {
  let ok = 0, bad = 0;
  module.exports({check:(good, what, got)=>{ if (good) ok++; else { bad++; console.log('FAIL', what, got === undefined ? '' : JSON.stringify(got)); } }}).then(()=>{ console.log(`${bad ? 'FAIL' : 'PASS'}: selftest.fits, ${ok} checks, ${bad} failed`); process.exit(bad ? 1 : 0); });
}
