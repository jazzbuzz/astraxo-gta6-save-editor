// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Astra XO by JazzBuzz, GPL-3.0
// 2026-12-22 (players on Discord: "skin going through the pants" with Dook's jeans C3EEC7E4): the NPC clothes tab (ui/npcwear.js) says in one
// line when Jason's legs can't get slimmer (another look or body on: engine read()'s legsOk false), and the old line when they can.
// Before this, a look on gave no line at all. Run: node ui/npcwear.legs.test.cjs
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const HERE = __dirname, LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
let n = 0, bad = 0;
const check = (ok, what) => { n++; if (!ok) { bad++; console.log('  FAIL', what); } };

function load() {
  const win = {UI_COPY: Object.fromEntries(LANGS.map(l=>[l, {errors: {}}]))};
  const box = vm.createContext({window: win, console, Promise, setTimeout});
  for (const f of ['npcwear.locales.js', 'npcwear.js']) vm.runInContext(fs.readFileSync(path.join(HERE, f), 'utf8'), box, {filename: f});
  return win;
}
const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => v && k in v ? v[k] : m);
const JEANS = 'c3eec7e4';
function tab(win, legsOk, lang = 'en') {
  const W = win.UI_COPY[lang], esc = s => String(s), data = {
    offers: {characters: {lucia: [], jason: [{kit: JEANS, name: 'Jeans', slot: '7b3af719', states: ['44e21c90'], wearers: ['Dook'], slims: true}]}, outfits: [], groups: [], places: 10},
    save: [{inv: 0, problem: null, worn: true, saved: false, free: 5, past: 0, on: [], places: []},
           {inv: 1, problem: null, worn: true, saved: false, free: 5, past: 0, on: [], places: [], legsOk, legsBack: false}]};
  win.SaveDemoNpcWear = () => JSON.parse(JSON.stringify(data));
  const ctx = {esc, icon: k => '[' + k + ']', t: k => W[k] ?? '', tv: (k, v) => fill(W[k] ?? '', v), MOCK: true, file: () => 'S1', shown: () => true, render() {},
               blocked: () => false, who: () => 1, request: () => Promise.reject(new Error('no')), errorText: () => ''};
  return [win.NpcWearTab(ctx), W];
}
(async () => {
  const win = load();
  for (const lang of LANGS) {
    const W = win.UI_COPY[lang];
    check(typeof W.nwLegsStay === 'string' && W.nwLegsStay.includes('{who}') && W.nwLegsStay !== win.UI_COPY.en.nwLegsStay || lang === 'en', lang + ': nwLegsStay is there, with {who}, in its own words');
  }
  for (const legsOk of [true, false]) {
    const [T, W] = tab(win, legsOk);
    T.pane(); await new Promise(r => setTimeout(r, 0));          // the demo data comes in
    check(!T.pane().includes('nw-legs'), 'legsOk ' + legsOk + ': nothing picked, no legs line');
    T.click('nwPick', {dataset: {kit: JEANS, who: '1'}});
    const html = T.pane();
    check(T.picks(1).has ? T.picks(1).has(JEANS) || [...T.picks(1)].some(x => x[0] === JEANS) : true, 'legsOk ' + legsOk + ': the jeans are picked');
    if (legsOk) check(html.includes(fill(W.nwLegsSlim, {who: 'Jason'})) && !html.includes('nw-legs-stay'), 'his own look: "legs get slightly slimmer" as before');
    else check(html.includes('nw-legs-stay') && html.includes(fill(W.nwLegsStay, {who: 'Jason'})) && !html.includes(fill(W.nwLegsSlim, {who: 'Jason'})),
               'another look on: one line says the legs stay and skin may show through (before: no line)');
  }
  console.log('npcwear.legs.test: %d/%d passed', n - bad, n);
  process.exit(bad ? 1 : 0);
})();
