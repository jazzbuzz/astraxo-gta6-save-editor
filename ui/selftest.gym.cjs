'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-24 THE GAME'S OWN OUTFITS (Trial; ui/npc-wardrobe.js game, engine/game_outfits.py) and Copy to... on a saved outfit. The page's own files run in a
// small sandbox here (no browser, no network: every request is answered by this file): the words in ten languages; Save slots shows Gym, Sleepwear,
// Home wear and Beach of both characters with the Trial mark and the story line; Apply to slot asks the engine's check and keeps its answer (what goes
// in, what stays out, by name); Take back, the Review line and its drop, the count and the body Prepare gets; a worn place can't be picked; a refusal
// keeps nothing and says why in words; another save takes the picks away; Copy to... lists only free places, checks, and puts the same outfit with
// its name; a full list says so; the "Use as..." menu beside Save as an outfit; the hooks in ui/look-builder.js.
// ui/selftest.cjs calls it: const gymChecks = () => require('./selftest.gym.cjs')({check}); alone: node ui/selftest.gym.cjs
const fs = require('fs'), path = require('path'), vm = require('vm');
const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');

module.exports = async function gymChecks({check}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (k = 12) => { for (let i = 0; i < k; i++) await flush(); };
  const marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
  // ---- the words
  const W = {UI_COPY:Object.fromEntries(LANGS.map(l=>[l, {errors:{}}]))}; W.window = W;
  vm.runInNewContext(read('npc-wardrobe.locales.js'), W, {filename:'npc-wardrobe.locales.js'});
  const C = W.NPC_WARDROBE_COPY, keys = Object.keys(C.en).filter(k=>k.startsWith('nlg'));
  const bad = [];
  for (const l of LANGS) for (const k of keys) { const v = C[l]?.[k]; if (typeof v !== 'string' || !v.trim() || marks(v) !== marks(C.en[k])) bad.push(l + ':' + k); }
  for (const l of LANGS.slice(1)) for (const k of keys) if (C[l][k] === C.en[k] && !/^nlg(Gym|Beach)$/.test(k)) bad.push(l + ':' + k + ' is English');
  check(keys.length >= 40 && !bad.length, `Game outfits: its ${keys.length} words are in all ten languages, translated, with the same {marks}`, bad.slice(0, 10));
  check(LANGS.every(l=>typeof W.UI_COPY[l].errors.gameoutfits_refused === 'string' && W.UI_COPY[l].errors.gameoutfits_refused.split(/[.。!！]\s*/).filter(Boolean).length >= 3),
    'Game outfits: the Prepare\'s refusal (gameoutfits_refused) has words with a next step in all ten languages');
  check(LANGS.every(l=>!/xeno|nothgm|save ?garage/i.test(JSON.stringify(C[l]))) && !/xeno|nothgm|save ?garage/i.test(read('npc-wardrobe.js')), 'Game outfits: no maker\'s name in its words or its file');
  const ENG = read('../engine/game_outfits.py'), codes = [...ENG.matchAll(/GameOutfitError\('([a-z_]+)'/g)].map(m=>m[1]);
  check(codes.length >= 10 && [...new Set(codes)].every(c=>keys.includes('nlgWhy_' + c)), 'Game outfits: every refusal of the engine has its own words on the page', [...new Set(codes)].filter(c=>!keys.includes('nlgWhy_' + c)));

  // ---- the page in a sandbox
  const asked = [], put = [], PLACES = ['41e5e6b6', '1116fccb', 'fad4d047', '44a72b72'];
  let lang = 'en', sel = 'sdimg_SAVEDATASARC0001', answer = null, figure = [['0a1b2c3d', '44e21c90'], ['11223344', '44e21c90'], ['55667788', '44e21c90']];
  const place = (slot, worn = false) => ({place:'x', slot, pieces:2, worn, can:!worn, why:worn ? 'place_worn' : null, kits:[{id:'063f7dd9', state:'44e21c90', name:'Leggings'}, {id:'94d10f9b', state:'1e2f0834', name:'Runners'}]});
  const game = () => ({characters:[{who:'lucia', ok:true, places:PLACES.map((s, i)=>place(s, i === 1))}, {who:'jason', ok:true, places:PLACES.map(s=>place(s))}], most:24, trial:true});
  const slotsOf = full => Array.from({length:11}, (_, i)=>({slot:['563e915a', '6d89bedc', '880274e1', '9c0b9d3b', '9dc7a0b3', 'a1205245', 'b8a05664', 'ca6379ea', 'e251a9c6', 'fd375f91', 'fefd631d'][i],
    listed:i !== 5, label:i < (full ? 11 : 3) ? '473dc3de' : '00000000', labelName:i < (full ? 11 : 3) ? 'Football' : '', kits:i < (full ? 11 : 3) ? [{id:'c392add1', state:'44e21c90'}, {id:'844e9513', state:'44e21c90'}] : []}));
  let full = false;
  const oe = () => ({loading:false, for:sel, data:{characters:[{who:'lucia', current:{slot:'880274e1'}, slots:slotsOf(full)}, {who:'jason', current:{slot:'9d26590d'}, slots:slotsOf(full)}]}});
  const oedit = [new Map(), new Map()];
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k)=>v && k in v ? String(v[k]) : m);
  const h = {MOCK:false, lang:()=>lang, t:k=>W.UI_COPY[lang][k] ?? (k === 'generate' ? 'Prepare changes' : k === 'reviewTrial' || k === 'trialTag' ? 'Trial' : k), tv:(k, v)=>fill(h.t(k), v),
    esc:s=>String(s ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]), icon:n=>`<i class="ico" data-i="${n}"></i>`,
    selected:()=>sel, blocked:()=>false, oeState:oe, oeLoad:async ()=>{}, oedit, face:()=>'', bar:()=>{}, render:()=>{}, synced:()=>{},
    putOutfit:(n, s, next)=>{ put.push([n, s.slot, next]); oedit[n].set(s.slot, next); return ''; },
    request:async (route, body)=>{ asked.push([route, JSON.parse(JSON.stringify(body))]); if (route === 'game_outfits') return game();
      if (route === 'game_outfits_check') { if (answer) return answer; const [who, places] = Object.entries(body.edit)[0], [slot, kits] = Object.entries(places)[0];
        return {ok:true, places:[{who, slot, in:kits.slice(0, 2).map(k=>[k[0], k[1]]), out:kits.slice(2).map(k=>({id:k[0], why:'not_clothes', name:'Pirate Hat'})), add:[]}], refused:null}; }
      if (route === 'outfit_editor_check') return {problems:{lucia:{[Object.keys(body.edit.lucia.slots)[0]]:[]}}};
      throw Object.assign(new Error('no route'), {code:'no_route'}); }};
  const doc = {getElementById:()=>null, activeElement:null};
  const sb = {console, setTimeout, clearTimeout, setInterval, clearInterval, Promise, JSON, Map, Set, Object, Array, String, Number, Math, Date, RegExp, Error, document:doc, localStorage:{getItem:()=>null, setItem:()=>{}, removeItem:()=>{}}};
  sb.window = sb; sb.UI_COPY = W.UI_COPY;
  sb.LookBuilder = {api:{S:{}, mine:()=>[], redraw:()=>{}}, pieceName:()=>'', at:{outfitNow:async ()=>({kits:figure.map(k=>[...k]), left:[], off:[]})}, take:async ()=>({ok:true}), side:()=>{}};
  vm.runInNewContext(read('npc-wardrobe.js'), sb, {filename:'npc-wardrobe.js'});
  const NW = sb.NpcWardrobe, G = NW.game, A = sb.LookBuilder.api;
  const page = () => NW.page(A, h, 0, 'slots');
  page(); await settle();
  let html = page();
  const ids = PLACES.flatMap(s=>[0, 1].map(n=>`nlr-game-${n}-${s}`));
  check(asked.some(a=>a[0] === 'game_outfits' && a[1].slot === sel) && ids.every(id=>html.includes(`id="${id}"`)), 'Game outfits: Save slots reads the save\'s places once and shows Gym, Sleepwear, Home wear and Beach of both characters', asked.map(a=>a[0]));
  check(['Gym', 'Sleepwear', 'Home wear', 'Beach', C.en.nlgTitle, C.en.nlgStory].every(w=>html.includes(h.esc(w))) && (html.match(/class="trial"/g) || []).length >= 8, 'Game outfits: each card has its name and the Trial mark; the story line stands there');
  check(/id="nlr-gapply-0-1116fccb"[^>]*disabled/.test(html) && html.includes(h.esc(C.en.nlgWorn)), 'Game outfits: a place the game wears now (Lucia\'s sleepwear here) can\'t be picked, and says why');
  check(!/id="nlr-gapply-0-41e5e6b6"[^>]*disabled/.test(html), 'Game outfits: the gym place can be picked');
  // Apply to slot
  NW.action('nlrGApply', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle();
  const ck = asked.filter(a=>a[0] === 'game_outfits_check').pop();
  check(ck && JSON.stringify(ck[1].edit) === JSON.stringify({lucia:{'41e5e6b6':figure}}), 'Game outfits: Apply to slot asks the engine\'s check with what the figure wears (nothing written)', ck);
  check(G.count(0) === 1 && G.count() === 1 && JSON.stringify(G.body()) === JSON.stringify({lucia:{'41e5e6b6':figure.slice(0, 2)}}), 'Game outfits: the pick is kept as the engine said: Prepare gets only what goes in', G.body());
  html = page();
  check(html.includes('nlr-slot nlr-game edited') && html.includes('id="nlr-gback-0-41e5e6b6"') && html.includes('Pirate Hat') && html.includes(h.esc(C.en.nlrChanged)), 'Game outfits: the card is marked changed, names what stays out, and has Take back');
  check(String(NW._state.msg?.text || '').includes('Gym') && String(NW._state.msg.text).includes('Prepare changes'), 'Game outfits: the line says what was put and which button writes it', NW._state.msg);
  const rv = G.review(h, 0);
  check(rv.includes('Gym') && rv.includes('Trial') && rv.includes('<b>1</b>') && G.review(h, 1) === '', 'Game outfits: the Review has a line for Lucia with the place, the Trial mark and the count, none for Jason', rv);
  NW.action('nlrGBack', {dataset:{who:'0', slot:'41e5e6b6'}}, h);
  check(G.count() === 0 && G.body() === null && !page().includes('nlr-gback-0-41e5e6b6'), 'Game outfits: Take back takes the pick back; Prepare gets nothing of it');
  NW.action('nlrGApply', {dataset:{who:'1', slot:'1116fccb'}}, h); await settle();
  check(G.count(1) === 1, 'Game outfits: Jason\'s sleepwear picked');
  G.drop(1);
  check(G.count() === 0, 'Game outfits: the Review\'s drop takes the pick away');
  // a worn place, a refusal, no clothes on the figure
  const before = asked.length;
  NW.action('nlrGApply', {dataset:{who:'0', slot:'1116fccb'}}, h); await settle();
  check(asked.length === before && G.count() === 0 && NW._state.msg?.kind === 'bad', 'Game outfits: a worn place is refused on the page, the engine is not even asked');
  answer = {ok:false, places:[], refused:{code:'needs_top', who:'lucia', slot:'41e5e6b6', piece:null, text:'put on a top first'}};
  NW.action('nlrGApply', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle();
  check(G.count() === 0 && NW._state.msg?.text === C.en.nlgWhy_needs_top, 'Game outfits: a refusal keeps nothing and says why in words', NW._state.msg);
  lang = 'de'; answer = {ok:false, refused:{code:'slot_clash'}};
  NW.action('nlrGApply', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle();
  check(NW._state.msg?.text === C.de.nlgWhy_slot_clash, 'Game outfits: ... in the user\'s language');
  lang = 'en'; answer = null; const fig = figure; figure = [];
  NW.action('nlrGApply', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle();
  check(G.count() === 0 && NW._state.msg?.text === C.en.nlgNone, 'Game outfits: nothing on the figure: nothing kept, it says so');
  figure = fig;
  NW.action('nlrGApply', {dataset:{who:'0', slot:'44a72b72'}}, h); await settle();
  check(G.count() === 1, 'Game outfits: the beach place picked');
  sel = 'sdimg_SAVEDATASARC0002'; page(); await settle();
  check(G.count() === 0, 'Game outfits: another save takes the picks away');
  NW.action('nlrGApply', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle();
  G.reset();
  check(G.count() === 0, 'Game outfits: reset (the Look builder\'s, a new download) takes the picks away');
  // Edit slot: the place's clothes go on the figure
  let took = null; sb.LookBuilder.take = async (hh, n, use, item)=>{ took = {n, use, item}; return {ok:true}; };
  page(); await settle();
  NW.action('nlrGEdit', {dataset:{who:'1', slot:'fad4d047'}}, h); await settle();
  check(took && took.n === 1 && took.use === 'clothes' && took.item.rows.length === 2 && took.item.name === 'Home wear', 'Game outfits: Edit slot puts the place\'s clothes on the figure', took);
  // the "Use as..." menu beside Save as an outfit
  let foot = G.foot(h, 0, false);
  check(foot.includes('id="nlr-usebtn"') && foot.includes('Trial') && !foot.includes('id="nlr-usemenu"'), 'Game outfits: "Use as... stands beside Save as an outfit, closed, with the Trial mark');
  NW.action('nlrGMenu', {dataset:{}}, h); foot = G.foot(h, 0, false);
  check(['gym', 'sleep', 'home', 'beach'].every(p=>foot.includes(`id="nlr-use-${p}"`)) && foot.includes(h.esc(C.en.nlgUse_gym)) && foot.includes(h.esc(C.en.nlgStory)), 'Game outfits: its menu: Use as gym outfit, sleepwear, home wear, beach outfit, and the story line');
  NW.action('nlrGUse', {dataset:{who:'0', slot:'41e5e6b6'}}, h); await settle(30);
  check(G.count(0) === 1 && !G.foot(h, 0, false).includes('id="nlr-usemenu"') && A.S.msg?.kind === 'ok', 'Game outfits: Use as gym outfit picks it at once (the same check), the menu closes, the line stands at the figure', A.S.msg);
  check(G.foot(h, 0, true).includes('disabled'), 'Game outfits: while the page waits, the menu button can\'t be pressed');
  G.reset();
  // Copy to...
  page(); await settle();
  NW.action('nlrCopy', {dataset:{who:'0', slot:'563e915a'}}, h); html = page();
  const targets = [...html.matchAll(/id="nlr-copyto-0-([0-9a-f]{8})"/g)].map(m=>m[1]);
  check(targets.length === 7 && !targets.includes('a1205245') && !targets.includes('880274e1') && !targets.includes('563e915a') && !targets.includes('6d89bedc'), 'Copy to...: only the free places the game lists (not the hidden one, not the worn one, not a full one)', targets);
  NW.action('nlrCopyTo', {dataset:{who:'0', slot:'563e915a', to:'b8a05664'}}, h); await settle();
  const oc = asked.filter(a=>a[0] === 'outfit_editor_check').pop();
  check(oc && oc[1].soft === true && JSON.stringify(oc[1].edit.lucia.slots.b8a05664) === JSON.stringify({kits:[['c392add1', '44e21c90'], ['844e9513', '44e21c90']], label:'473dc3de'}), 'Copy to...: the Outfit editor\'s own check first, with the same pieces and the same name', oc);
  check(put.length === 1 && put[0][1] === 'b8a05664' && put[0][2].label === '473dc3de' && put[0][2].kits.length === 2 && String(NW._state.msg?.text).includes('slot 6'), 'Copy to...: the copy waits for Prepare in that place, and the line names it', [put, NW._state.msg]);
  NW.action('nlrCopy', {dataset:{who:'0', slot:'563e915a'}}, h); html = page();
  check(!html.includes('id="nlr-copyto-0-b8a05664"'), 'Copy to...: a place that got a copy is no longer offered');
  full = true; oedit[0].clear(); html = page();
  check(html.includes(h.esc(C.en.nlgCopyNo)) && !/nlr-copyto-0-/.test(html), 'Copy to...: a full list (10 outfits) says so and offers nothing');
  full = false;
  html = page();
  check(html.includes('id="nlr-copy-0-6d89bedc"') && !html.includes('id="nlr-copy-0-fefd631d"'), 'Copy to...: a place with an outfit has the button, an empty place has none');

  // ---- the hooks in ui/look-builder.js (what Prepare, the count, the Review, its drop and a new save read)
  const LB = read('look-builder.js');
  check(/function aniMerge\(b\) \{[^]*?NpcWardrobe\?\.game\?\.body\?\.\(\)[^]*?out\.gameOutfits = GO/.test(LB), 'Game outfits: Prepare\'s body gets them (LookBuilder.aniMerge: gameOutfits)');
  check(/extraCount:n=>cosCount\(n\) \+ aniCount\(n\) \+ \(window\.NpcWardrobe\?\.game\?\.count\?\.\(n\) \|\| 0\)/.test(LB) && /aniDrop:n=>\{[^}]*NpcWardrobe\?\.game\?\.drop/.test(LB),
    'Game outfits: they count for Prepare, and the Review\'s drop takes them away');
  check(/function aniReview\(h, n\) \{[^]*?NpcWardrobe\?\.game\?\.review/.test(LB) && /function reset\(\) \{[^]*?NpcWardrobe\?\.game\?\.reset/.test(LB), 'Game outfits: their Review line, and another save takes them away');
  check(/lkb-outfit[^\n]*\n[^\n]*NpcWardrobe\?\.game\?\.foot/.test(LB) && /outfitNow:async \(h, n\)=>/.test(LB), 'Game outfits: "Use as..." beside Save as an outfit, and what the figure wears comes from the Look builder (outfitNow)');
};

if (require.main === module) {
  let n = 0, f = 0;
  const check = (ok, name, d) => { n++; if (!ok) { f++; console.log('FAIL', name, d === undefined ? '' : JSON.stringify(d).slice(0, 400)); } else if (process.argv.includes('-v')) console.log('PASS', name); };
  module.exports({check}).then(()=>{ console.log(`gym: ${n - f} of ${n} passed`); process.exitCode = f ? 1 : 0; }, e=>{ console.log('CRASH', e && e.stack); process.exitCode = 1; });
}
