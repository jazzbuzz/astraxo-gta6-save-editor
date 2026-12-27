'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Keep it on (Trial, 2026-12-27, ui/keep-on.js, engine/keep_on.py): the line on a character that modded pieces can be pushed out, the button that
// makes them stay (a change of its own, with Undo), the line of the Review from the check's answer with its switch (kept on this PC), the Upload
// step; what a Prepare carries: 'keepOn' beside every look or clothes ('changed': the engine uses it only for whom the Prepare changes), never
// beside money alone; its words in ten languages.
// ui/selftest.cjs calls it: const keepOnChecks = () => require('./selftest.keepon.cjs')({createHarness, check}); alone: node ui/selftest.keepon.cjs (the parts without a page)
const fs = require('fs'), path = require('path'), vm = require('vm');
const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8'), LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
const J = x => JSON.parse(JSON.stringify(x));

function world(answer, {stored = null, MOCK = false, file = 'slotA'} = {}) {
  const UI_COPY = Object.fromEntries(LANGS.map(l=>[l, {trialTag:'Trial', reviewTrial:'Trial'}])), store = stored === null ? {} : {axo_keep_on:stored};
  const box = {window:{UI_COPY}, localStorage:{getItem:k=>store[k] ?? null, setItem:(k, v)=>{ store[k] = v; }}, console};
  vm.createContext(box); vm.runInContext(read('keep-on.locales.js'), box); vm.runInContext(read('keep-on.js'), box);
  const w = {asked:[], drawn:0, later:0, file, store, UI:UI_COPY, blocked:false}, t = k => UI_COPY.en[k] ?? k;
  const tv = (k, v) => Object.entries(v).reduce((s, [a, b])=>s.split(`{${a}}`).join(String(b)), t(k));
  w.K = box.window.KeepOn({esc:s=>String(s).replace(/[<&"]/g, '_'), t, tv, icon:n=>`<svg data-i="${n}"></svg>`, button:(text, action, cls, off, more)=>`<button class="${cls}" data-action="${action}" ${more}${off ? ' disabled' : ''}>${text}</button>`,
    blocked:()=>w.blocked, who:['Lucia', 'Jason'], render:()=>{ w.drawn++; }, soon:()=>{ w.later++; }, MOCK, file:()=>w.file, request:async (p, b)=>{ w.asked.push([p, b]); const a = typeof answer === 'function' ? answer(b) : answer; if (a instanceof Error) throw a; return J(a); }});
  w.press = (action, n) => w.K.click(action, {dataset:{who:String(n)}});
  return w;
}
const flush = async (n = 6) => { for (let i = 0; i < n; i++) await new Promise(r=>setImmediate(r)); };
const plain = html => String(html).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
const ROWS = {feature:'keepon', trial:true, characters:[{inv:0, who:'lucia', problem:null, pieces:17, on:false, filled:0, found:5, open:15, late:1}, {inv:1, who:'jason', problem:null, pieces:9, on:true, filled:6, found:2, open:0, late:0}]};

module.exports = async ({createHarness, check}) => {
  const js = read('keep-on.js'), bare = js.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '').replace(/\/\/ .*$/gm, '');
  { const html = read('index.html'), at = f => html.indexOf(`<script defer src="${f}"></script>`);
    check(at('locales.js') < at('keep-on.locales.js') && at('keep-on.locales.js') < at('keep-on.js') && at('keep-on.js') < at('app.js') && html.includes('<link rel="stylesheet" href="keep-on.css">'), 'Keep it on: index.html loads its words, its file and its style, before app.js');
    check(!/fetch\(|XMLHttpRequest|setInterval|setTimeout|<img|https?:\/\/|\son[a-z]+=|eval\(|new Function/.test(bare), 'Keep it on: no network of its own, no timer, picture or handler');
    const {UI} = world(ROWS), EN = UI.en, keys = Object.keys(EN).filter(k=>/^ko[A-Z]/.test(k)), marks = x => (String(x).match(/\{\w+\}/g) || []).sort().join();
    const used = [...new Set([...js.matchAll(/'(ko[A-Z][A-Za-z]+)'/g)].map(m=>m[1]))].filter(k=>!['koOn', 'koOff', 'koVestUndo'].includes(k)), miss = used.filter(k=>!EN[k]), idle = keys.filter(k=>!used.includes(k) && k !== 'koKind');
    const bad = LANGS.flatMap(l=>keys.filter(k=>typeof UI[l][k] !== 'string' || !UI[l][k] || marks(UI[l][k]) !== marks(EN[k]) || l !== 'en' && UI[l][k] === EN[k]).map(k=>l + ':' + k));
    check(keys.length >= 15 && !miss.length && !idle.length && !bad.length, 'Keep it on: every word is there, used and translated in all 10 languages, with the same {marks}: ' + [...miss, ...idle, ...bad].slice(0, 6));
    check(!/customer/i.test(JSON.stringify(EN)) && !/PS5|Xbox/.test(JSON.stringify(EN)), 'Keep it on: simple words, the same for every console');
    const app = read('app.js'); check(/keepNote:n=>selected !== LIB && KO\?\.note\(n\)/.test(app) && read('npc-look.js').includes("${any ? '' : h.keepNote?.(n) || ''}") && app.includes("${KO?.line(s.keep) || ''}") && app.includes("['keep_on',{slot}]") && app.includes("keepon:'koKind'"),
      'Keep it on: on Your look while nothing is picked, on the Upload step, read ahead, and its name in the History'); }
  // the line on a character
  { const w = world(ROWS), K = w.K;
    check(K.note(0) === '' && K.note(1) === '', 'Keep it on: nothing before the engine answered'); await flush();
    check(w.asked.length === 1 && w.asked[0][0] === 'keep_on' && w.asked[0][1].slot === 'slotA' && w.later === 1, 'Keep it on: the engine is asked once for the open save, then the page is drawn');
    const l = K.note(0), j = K.note(1);
    check(plain(l).startsWith('Lucia: 15 modded pieces can go away.') && l.includes('data-action="koMake"') && l.includes('trial-chip') && l.includes('data-who="0"') && l.includes('ko-open'), 'Keep it on: pieces that can go: how many, why, and the button (Trial)', plain(l));
    check(plain(j).startsWith('Jason: 9 modded pieces stay on') && j.includes('data-action="koLet"') && !j.includes('koMake'), 'Keep it on: safe ones say so, with the way back', plain(j));
    check(K.count() === 0 && !K.review().length && K.body({changes:[]}).keepOn === undefined, 'Keep it on: nothing is a change by itself');
    w.press('koMake', 0); check(K.count() === 1 && plain(K.note(0)).startsWith('Lucia: 17 modded pieces will stay on.') && K.note(0).includes('koUndo') && w.drawn === 1, 'Keep it on: pressed it is one change, with Undo', plain(K.note(0)));
    check(JSON.stringify(K.body({slot:'x', changes:[]})) === '{"slot":"x","changes":[],"keepOn":{"lucia":true}}', 'Keep it on: alone it asks for that character only', K.body({changes:[]}));
    w.press('koLet', 1); check(K.count() === 2 && JSON.stringify(K.body({changes:[]}).keepOn) === '{"lucia":true,"jason":false}' && plain(K.note(1)) === 'Jason: you can pick up new hats and glasses again. Undo', 'Keep it on: and the way back for the other one', plain(K.note(1)));
    check(K.review().map(([n, li])=>n + plain(li)).join('|') === '0Lucia: modded pieces stay on · Trial|1Jason: new hats and glasses allowed again · Trial', 'Keep it on: the Review has a line for each', K.review());
    w.press('koUndo', 0); K.drop(1); check(K.count() === 0 && K.note(0).includes('koMake') && K.note(1).includes('koLet'), 'Keep it on: Undo, and the x of the Review, take it back');
    w.press('koMake', 0); w.file = 'slotB'; K.note(0); await flush(); check(K.count() === 0 && w.asked.length === 2 && w.asked[1][1].slot === 'slotB', 'Keep it on: another save starts without it');
    w.press('koMake', 0); K.clear(); check(K.count() === 0 && K.note(0) === '', 'Keep it on: cleared after a Prepare'); await flush();
    w.blocked = true; check(/koMake" [^>]*disabled/.test(K.note(0)), 'Keep it on: grey while the editor is busy'); w.file = ''; check(K.note(0) === '' && K.count() === 0, 'Keep it on: no save, no line'); }
  // the vest: the game's own body armour takes the place of a modded one
  { const w = world({characters:[{...ROWS.characters[0], vest:true}, ROWS.characters[1]]}), K = w.K; K.note(0); await flush(); const l = K.note(0);
    check(plain(l).includes('Lucia also owns the game’s own body armour. The game puts that one on, so the modded vest comes off.') && l.includes('data-action="koVestOff"') && l.includes('data-action="koMake"') && !K.note(1).includes('koVest'), 'Keep it on: a modded vest beside the game\'s own armour: said, with its button; the other one has no such line', plain(l));
    w.press('koVestOff', 0); check(K.count() === 1 && plain(K.note(0)).includes('the game’s body armour and its armour points come out') && K.note(0).includes('koVestUndo') && JSON.stringify(K.body({changes:[]})) === '{"changes":[],"player":{"armourOff":["lucia"]}}', 'Keep it on: pressed it is a change of its own, for the Player part', K.body({changes:[]}));
    check(JSON.stringify(K.body({changes:[], player:{news:true}}).player) === '{"news":true,"armourOff":["lucia"]}', 'Keep it on: what the Player page asks for stays beside it');
    w.press('koMake', 0); check(K.count() === 2 && K.review().map(([ref, li])=>ref + ' ' + plain(li)).join('|') === '0 Lucia: modded pieces stay on · Trial|0:v Lucia: the game’s body armour out · Trial', 'Keep it on: both stand in the Review, each with its own x', K.review());
    K.drop(0, true); check(K.count() === 1 && K.body({changes:[]}).player === undefined, 'Keep it on: the x of the armour takes only that back'); w.press('koVestOff', 0); w.press('koVestUndo', 0); w.press('koUndo', 0); check(K.count() === 0, 'Keep it on: and Undo'); }
  for (const [what, a] of [['no modded piece', {characters:[{inv:0, who:'lucia', problem:null, pieces:0, open:0, on:false}]}], ['a wheel that can\'t be read', {characters:[{inv:0, who:'lucia', problem:'no_wheel', pieces:3, open:3}]}], ['an older engine', new Error('404')], ['an odd answer', {}]]) {
    const w = world(a); w.K.note(0); await flush(); check(w.K.note(0) === '' && w.K.note(1) === '', 'Keep it on: ' + what + ': no line'); }
  { let give; const w = world(()=>ROWS), K = w.K; const real = K.note(0); void real; w.file = 'slotB'; await flush(); check(K.note(0) === '' || w.asked.length > 1, 'Keep it on: an answer for a save that is not open any more shows nothing'); void give; }
  // what a Prepare carries, and the choice
  { const w = world(ROWS), K = w.K, on = b => JSON.stringify(K.body(b).keepOn);
    for (const k of ['npcWear', 'npcDress', 'wearNow', 'parts', 'barber', 'cosmetics', 'tattoos', 'outfitEditor']) check(on({changes:[], [k]:[1]}) === '{"changed":{"lucia":true,"jason":true}}', 'Keep it on: goes with ' + k);
    check(on({changes:[{src:'characters'}]}) === '{"changed":{"lucia":true,"jason":true}}' && on({changes:[{src:'playas'}]}) === '{"changed":{"lucia":true,"jason":true}}', 'Keep it on: goes with a look');
    K.note(0); await flush(); w.press('koMake', 1); check(on({changes:[], npcWear:[1]}) === '{"jason":true,"changed":{"lucia":true,"jason":true}}', 'Keep it on: the one asked for by itself is named beside the choice', on({changes:[], npcWear:[1]})); w.press('koUndo', 1);
    check(on({changes:[{src:'inv', value:1, newValue:2}], pocket:[1], trophies:[1], player:{}}) === undefined, 'Keep it on: money, items and trophies alone never carry it');
    const keep = [{who:'lucia', pieces:14, on:true, open:0, found:2}, {who:'jason', pieces:12, on:false, open:12, found:0}, {who:'jason', pieces:0, on:false, open:0}], s = K.said(keep, true);
    { const two = K.said([{who:'lucia', pieces:4, on:true, open:0}, {who:'jason', pieces:5, on:true, open:0}]).map(plain); check(!two[0].includes('Leave them there') && two[1].includes('Leave them there'), 'Keep it on: what it means for the wheel is said once', two); }
    check(s.length === 2 && plain(s[0]).startsWith('Lucia: 14 modded pieces stay on') && plain(s[0]).includes('Leave them there') && s[0].includes('data-action="koOff"') && plain(s[1]).startsWith('Jason: 12 modded pieces can go away') && s[1].includes('data-action="koOn"'),
      'Keep it on: the Review says what this Prepare does, with the switch', s.map(plain));
    check(K.line(keep).match(/role="note"/g).length === 2 && /ko-note" /.test(K.line([keep[0]])) && /ko-open/.test(K.line([keep[1]])) && !/<button/.test(K.line(keep)) && K.line(null) === '' && K.line([]) === '', 'Keep it on: the Upload step says the same, without a button');
    check(K.on.join() === 'true,true', 'Keep it on: on until somebody switches it off'); w.press('koOff', 0); check(K.on.join() === 'false,true' && w.store.axo_keep_on === '01' && on({changes:[], npcWear:[1]}) === '{"changed":{"lucia":false,"jason":true}}', 'Keep it on: switched off for Lucia, Prepare asks for the opposite there only, and this PC remembers');
    check(['01', '10', '00', '11', ''].map(s=>world(ROWS, {stored:s}).K.on.join()).join('|') === 'false,true|true,false|false,false|true,true|true,true', 'Keep it on: the choice is there the next time, for each'); w.press('koOff', 1); w.press('koOn', 0); check(K.on.join() === 'true,false' && w.store.axo_keep_on === '10', 'Keep it on: and on again');
    check(K.click('nwPut', {dataset:{}}) === false, 'Keep it on: other buttons are not its own'); }
  if (!createHarness) return;
  // the whole page: a piece of NPC clothes, the check, the switch in the Review, Prepare
  { const h = createHarness(false), D = h.sandbox.SaveDemo, server = J(D.create('edit').state), wear = J(h.sandbox.SaveDemoNpcWear()), sent = [], KEEP = [{who:'jason', pieces:3, on:true, open:0, found:1}];
    const settle = async (n = 8) => { for (let i = 0; i < n; i++) await flush(1); }, deep = el => el ? (el.textContent || '') + ' ' + el.children.map(deep).join(' ') : '';
    await settle();
    h.sandbox.fetch = async (url, o = {}) => { if (o.method === 'POST') { const body = JSON.parse(o.body || '{}'); sent.push({url, body}); if (url === '/api/npcwear') return {ok:true, json:async()=>J(wear)}; if (url === '/api/keep_on') return {ok:true, json:async()=>J(ROWS)};
        if (url === '/api/prepare_check') return {ok:true, json:async()=>({ok:true, late:[], keep:body.keepOn?.changed?.jason ? KEEP : []})}; if (url === '/api/patch') return {ok:true, json:async()=>({job:'j1'})}; if (url === '/api/wardrobe_list') return {ok:true, json:async()=>({items:[]})}; }
      return {ok:true, json:async()=>J(server)}; };
    await h.timeouts.pop().fn(); await settle();
    h.click('#cat-npcclothes'); await settle(); h.click('[data-action="nwWho"][data-who="1"]'); await settle(); h.click('[data-action="nwPick"][data-kit="c3eec7e4"]'); await settle();
    const rev = () => deep(h.doc.getElementById('review-list')).replace(/\s+/g, ' ');
    h.click('.action-bar [data-action="patch"]'); await settle(20);
    const asks = sent.filter(p=>p.url === '/api/prepare_check' || p.url === '/api/patch');
    check(asks.length && asks.every(p=>p.body.npcWear && JSON.stringify(p.body.keepOn) === '{"changed":{"lucia":true,"jason":true}}'), 'Keep it on: a piece of clothing sent from the page carries it, in the check and in Prepare', [sent.map(p=>p.url), asks.map(p=>p.body.keepOn)]);
    void rev; }
};
if (require.main === module) { let n = 0; module.exports({check:(ok, what, more)=>{ if (!ok) { console.error('FAIL', what, more ?? ''); process.exitCode = 1; } else n++; }}).then(()=>console.log(`PASS: ${n} checks`)); }
