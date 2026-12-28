// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// Page test of the customs (ui/npc-custom.js, ui/npc-data.js, ui/stage3d-prints.js, ui/stage3d-cloth.js, 2026-12-28): node ui/npc-custom.test.cjs
// The numbers are counted here and in engine/customs.py: both are held to 3,931 real codes (engine/test_customs.json).
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), here = __dirname, eng = path.join(here, '..', 'engine');
let ok = 0, bad = 0; const check = (c, name, more = '') => { if (c) ok++; else { bad++; console.log('FAIL', name, typeof more === 'string' ? more : JSON.stringify(more)?.slice(0, 400)); } };
const sb = {console, Math, JSON, Date, Promise, setTimeout, clearTimeout, atob:s=>Buffer.from(s, 'base64').toString('binary')}; sb.window = sb; vm.createContext(sb);
const run = f => new vm.Script(fs.readFileSync(path.join(here, f), 'utf8'), {filename:f}).runInContext(sb);
for (const f of ['npc-custom.locales.js', 'npc-custom.js', 'npc-data.js']) run(f);
const C = sb.NpcCustom, doc = JSON.parse(fs.readFileSync(path.join(eng, 'others', 'customs.json'), 'utf8')), codes = Object.keys(JSON.parse(fs.readFileSync(path.join(eng, 'test_customs.json'), 'utf8')).records);
const CH = JSON.parse(fs.readFileSync(path.join(eng, 'others', 'chains.json'), 'utf8')); doc.chains = {...CH, about:undefined, rows:CH.rows.map(r=>r.slice(0, 9))};      // (as engine/chains.py lists() gives them)
check(C.read('5b2c0479') === null && C.make({cut:0, picture:0}) === '' && C.prints('5b2c0479').length === 0 && C.weave('c1') === null && C.look('5b2c0479') === null, 'without the lists there are no customs');
check(C._t.use({format:'none'}) === false && C._t.use(doc) === true, 'the lists are taken');
// ---- the numbers
let wrong = codes.filter(k=>{ const x = C.read(k); return !x || C.make(x) !== k; });
check(codes.length > 3900 && !wrong.length, `${codes.length} real codes read and made again`, wrong.slice(0, 5));
let seed = 7; const rnd = n => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n; };
let made = 0, off = 0; for (let i = 0; i < 30000; i++) { const cut = rnd(doc.cuts.length), x = {cut, ...(rnd(2) ? {picture:rnd(doc.pictures.length)} : {cloth:rnd(doc.cloths.length)}), print:null}, k = C.make(x); if (!k) continue; made++; const y = C.read(k); if (JSON.stringify(y) !== JSON.stringify(x)) off++; }
check(made > 12000 && !off, 'a number is read as what it was made of', {made, off});
check(['', null, 'zz', '00000000', '12345678', '1234567'].every(k=>C.read(k) === null) && C.make(null) === '' && C.make({cut:0}) === '' && C.make({cut:-1, picture:1}) === '' && C.make({cut:0, picture:99999}) === '', 'no code, no custom');
const L = C.look('5b2c0479'), M = C.look('a1cc288e'), N = C.look('7236858c');
check(L.name === 'Beige and dark brown leopard pants, Pastel tie-dye and crosses' && L.cloth === 'c2' && !L.a && L.model === 'pantscargo_mr1_005_slim_mw_mid_full' && L.state === '44e21c90' && L.cat === '1d4c528a', 'a cloth', L);
check(M.a === '417ad3fda919fc40' && M.cs === 'dc0f90,000000,05bcca' && !M.cloth && M.name.startsWith('Miami tiger T-shirt'), 'a pattern in one of the paints', M);
check(N.a === '960549278880f54a' && N.state === '799c8483' && N.prints[0] === '2837bb8e', 'a picture, in the way its plain piece is worn', N);
const W = C.weave('c2'); check(W && W.parts.length === 8 && /^[0-9a-f]{6}$/.test(W.parts[0][0]) && W.pics.length === 787 && C.weave('c9999') === null && C.weave('x') === null, 'how a cloth looks, part by part');
check(doc.cross.rows.every(r=>doc.cloths[r[0]][4].length === 16) && C.look(C.make({cut:doc.cross.cuts.find(c=>C.make({cut:c, cloth:doc.cross.rows[0][0], print:null})), cloth:doc.cross.rows[0][0], print:null})).a === doc.cloths[doc.cross.rows[0][0]][4], 'a cloth of crosses is a picture of its own');
// ---- a card is made when a custom's code is asked for, and stands on no shelf
const parts = {places:[['x:t-shirts', 'tops', 'T-shirts', [['b7174333', '025dd593', 'piece']]]], states:['44e21c90'], maps:[''], tones:[''], names:['', 'A plain shirt'], drawn:[], closed:[[], []], cards:[[0, 0, 0, 'crewneck 7', 'tshirtcrewneck_mr1_006_regular_cc_un_short_full', 'j', 0, '', 0, [0x11223344, 0, 0, 0, 1, 0]]], inks:null, skins:null};
(async () => {
  const h = {MOCK:false, request:async()=>JSON.parse(JSON.stringify(parts)), render() {}}; sb.NpcData.parts(h); await new Promise(r=>setTimeout(r, 20));
  const P = sb.NpcData.parts(h), g = P.at('a1cc288e', '44e21c90'); check(P.cards.length === 2 && g.card.custom && g.card.flags === 4 && g.card.label.startsWith('Miami tiger T-shirt') && g.card.cat === 'b7174333' && g.card.slot === '025dd593' && g.card.body === 'j' && g.k === 0, 'its card has the place, the slot and the body of the plain piece', {n:P.cards.length, label:g?.card?.label});
  check(P.at('a1cc288e').card === g.card && P.byCode.has('a1cc288e') && P.byCode.get('a1cc288e') === g.card && P.cards.length === 2, 'one card, however often it is asked for');
  const again = {MOCK:false, request:async()=>doc}; check(await C.load(again) === true && C.ready(again) === true, 'the lists are asked for once');
  check(P.at('deadbeef') === null && !P.byCode.has('deadbeef') && P.byCode.get('tshirt') === undefined && P.at('11223344').card.i === 0, 'other codes as before');
  const s = sb.NpcData.shape('a1cc288e', '44e21c90'); check(s.a === '417ad3fda919fc40' && s.cs === 'dc0f90,000000,05bcca' && s.model === parts.cards[0][4] && s.cloth === '', 'what the figure draws', s);
  // ---- a set takes the place of the set before
  { const on = new Set(), log = [], what = cut=>({cut, picture:261, print:null}), tee = doc.models.map((m, i)=>[m, i]).filter(([m])=>m === parts.cards[0][4]).map(x=>x[1]), a = what(tee[0]), b = {...a, picture:218}, c = {...a, picture:223};
    sb.LookBuilder = {api:{offCard:async (hh, n, card)=>{ on.delete(card.i); log.push('-' + card.custom.id); return {ok:true}; }}}; sb.NpcPlaces = {lit:()=>new Map([...on].map(i=>[i, 0])), press:async (hh, n, card)=>{ on.add(card.i); log.push('+' + card.custom.id); return {ok:true}; }};
    await C._t.wearSet(h, 1, [a, b]); await C._t.wearSet(h, 1, [b, c]); const [A1, B1, C1] = [a, b, c].map(C.make);
    check(log.join() === [`+${A1}`, `+${B1}`, `-${A1}`, `+${B1}`, `+${C1}`].join() && on.size === 2, 'a new set takes off what only the last one had', log); }
  // ---- the Astra chains (engine/chains.py)
  { const H = C._state.H, crew = CH.rows[0], k = CH.rows.find(r=>r[0] === '2b4381cb'), l = C.look('2b4381cb');
    check(H.rows.length === 1207 && CH.rows.every(r=>C.read(r[0]) === null), 'no code is a chain and a custom at once');
    check(l.name === 'Cotton Candy Plate' && l.model === CH.models[k[1]] && l.cat === '284f1925' && l.state === '44e21c90' && l.a === CH.maps[k[6]] && l.cs === CH.threes[k[7]] && l.pic === '2b4381cb44e21c90' && !l.prints.length, 'what the figure and the card of a chain need', l);
    check(C.look(crew[0]).name === 'Astra crew: rainbow rope and medallion' && C.prints(crew[0]).length === 0, 'a chain of the crew');
    // a small game: Jason, with every necklace of the mixer and one of Lucia's
    const NECK = doc.kinds.findIndex(x=>x[0] === '284f1925'), models = [...new Set(doc.models.filter((m, i)=>doc.of[i] === NECK))], his = m => /_mr1_/.test(m), rows = models.map((m, i)=>[i, 0, 0, 'necklace ' + i, m, his(m) ? 'j' : 'l', 0, '', 0, [0x22000000 + i, 0, 0, 0, 1, 0]]);
    const big = {places:[['x:necklaces', 'hands', 'Necklaces', [['284f1925', 'a94cdcc3', 'piece']]]], states:['44e21c90'], maps:[''], tones:[''], names:['', 'plain'], drawn:[], closed:[[], []], cards:rows};
    const on = new Set(), log = [], hh = {MOCK:false, lang:()=>'en', esc:x=>String(x).replace(/[&<>"]/g, ''), icon:()=>'', t:x=>x, request:async()=>JSON.parse(JSON.stringify(big)), render() {}};
    sb.NpcData.reset?.(); sb.LookBuilder = {api:{S:{n:1, slot:'x:astra-chains'}, WHO_KEY:['l', 'j'], starBtn:(x, key)=>`<button data-action="lkbFav" data-key="${key}"></button>`, w:(w, o)=>w + (o?.n ?? ''), redraw() {}}}; sb.NpcPlaces = {reset() {}, lit:()=>new Map([...on].map(i=>[i, 0])), press:async (x, n, card, k)=>{ if (k === undefined) on.delete(card.i); else { on.clear(); on.add(card.i); } log.push((k === undefined ? '-' : '+') + card.custom.id); return {ok:true}; }};
    C.reset(); sb.NpcData.parts(hh); await new Promise(r=>setTimeout(r, 20)); const P2 = sb.NpcData.parts(hh); check(P2?.cards?.length >= rows.length, 'the small game is read', P2?.cards?.length);
    const L1 = C._t.chainsOf(hh, 1), L0 = C._t.chainsOf(hh, 0), ready = L1.filter(x=>!x.mix), mixes = L1.filter(x=>x.mix);
    check(ready.length === 604 && L0.filter(x=>!x.mix).length === 603 && new Set(L1.map(x=>x.id)).size === L1.length, 'the ready chains of Jason and of Lucia, each once', [ready.length, L0.length]);
    check(mixes.length > 400 && [8, 9, 10, 11, 12, 13, 14, 15].every(g=>mixes.filter(x=>x.grp === g).length >= 15) && mixes.every(x=>C.make(x.mix) === x.id && his(doc.models[x.mix.cut]) && /^[0-9a-f]{8}$/.test(x.like) && x.name && !/undefined/.test(x.name + x.words)), 'our own mixes: each theme has some, each is a custom his body takes', mixes.length);
    check(L1.every(x=>!/xeno|boost/i.test(x.name + x.words)), 'no maker is named');
    const html = C.shelf(sb.LookBuilder.api, hh, 1, {g:3}); check((html.match(/data-action="nlcChain"/g) || []).length === 96 && html.includes('data-action="nlcMore"') && (html.match(/data-action="nlcChCol"/g) || []).length === 12 && !/undefined|NaN|null/.test(html), 'the page of the chains', html.match(/undefined|NaN|null/));
    { const keys = [...html.matchAll(/data-key="j:(x:([^:"]+):([0-9a-f]{8})44e21c90)"/g)]; check(keys.length === 96 && keys.every(m=>P2.at(m[3], '44e21c90').card.model === m[2]) && mixes.every(x=>P2.at(x.id).card.model === x.model), 'each chain has its star, with the key of its card', keys.length); }
    const C3 = C.list(hh, 1); check(C3.length === 4 && C3[3].key === 'x:astra-chains' && C3[3].label === 'Astra chains' && C.count(hh, 1, C3[3]) === L1.length && C.pic(C3[3]).includes('.webp') && C.hint(hh, 1, {key:'x:necklaces'}).includes('nlcToChains') && C.hint(hh, 1, {key:'x:hats'}) === '', 'its place on the left, and the way from the necklaces');
    C.action('nlcChGrp', {dataset:{g:'4'}}, hh); C.action('nlcChCol', {dataset:{i:'3'}}, hh); const F = C._t.chainHits(hh, 1); check(F.length > 0 && F.length < 40 && F.every(x=>x.grp === 4 && x.cols.includes(3)), 'a group and a colour', F.length); C.action('nlcChCol', {dataset:{i:'3'}}, hh); C.action('nlcChGrp', {dataset:{g:'-1'}}, hh);
    C.input({id:'nl-c-q', value:'golden tiger'}, hh); const Q = C._t.chainHits(hh, 1); check(Q.length >= 1 && Q.every(x=>/golden/i.test(x.name + x.words) && /tiger/i.test(x.name + x.words)), 'the search', Q.length); C.input({id:'nl-c-q', value:''}, hh);
    C.action('nlcChain', {dataset:{id:ready[7].id}}, hh); await new Promise(r=>setTimeout(r, 5)); C.action('nlcChain', {dataset:{id:mixes[3].id}}, hh); await new Promise(r=>setTimeout(r, 5)); check(C.shelf(sb.LookBuilder.api, hh, 1, {g:3}).includes('id="nlc-hoff"'), 'a chain that is on has its button Take off');
    C.action('nlcChain', {dataset:{id:mixes[3].id}}, hh); await new Promise(r=>setTimeout(r, 5)); check(log.join() === [`+${ready[7].id}`, `+${mixes[3].id}`, `-${mixes[3].id}`].join() && !on.size, 'one press puts on, another takes off', log);
    C.action('nlcChDice', {dataset:{}}, hh); await new Promise(r=>setTimeout(r, 5)); check(on.size === 1, 'surprise me'); C.reset(); }
  // ---- words: every language has every word
  const w = sb.NpcCustomWords, en = Object.keys(w.en); check(Object.keys(w).length === 10 && Object.values(w).every(l=>en.every(k=>typeof l[k] === 'string' && l[k])), 'ten languages, every word');
  // ---- the matrix that lays a cloth's picture: a point of the canvas shows the right point of the picture
  sb.document = {createElement:()=>({getContext:()=>({})})}; run('stage3d-cloth.js'); const {matrix, partOf} = sb.Stage3DCloth._t, t = [20, 3, -4, 17, 0.25, 0.4], box = [0.1, 0.2, 0.5, 0.5], m = matrix(t, 64, box, 1024), at = (px, py) => [m[0] * px + m[2] * py + m[4], m[1] * px + m[3] * py + m[5]];
  let far = 0; for (const [u, v] of [[0.1, 0.2], [0.33, 0.41], [0.6, 0.7]]) { const p = (t[0] * u + t[2] * v + t[4]) * 64, q = (t[1] * u + t[3] * v + t[5]) * 64, [X, Y] = at(p, q); far = Math.max(far, Math.abs(X - (u - box[0]) / box[2] * 1024), Math.abs(Y - (v - box[1]) / box[3] * 1024)); }
  check(far < 1e-6, 'the picture lies where the map says', far); check([2, 6, 30, 0, 255].map(x=>partOf({getY:()=>x / 255}, 0, 255)).join() === '0,1,7,0,0', 'the part of a point');
  console.log(`npc-custom: ${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
