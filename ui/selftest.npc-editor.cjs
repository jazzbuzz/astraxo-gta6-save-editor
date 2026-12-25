// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// 2026-12-24 Custom Build, the NPC Editor (Trial): the page tests of its new files (ui/npc-data.js, npc-windows.js, npc-editor.js, npc-places.js,
// npc-people.js, npc-look.js, npc-tools.js, npc-wardrobe.js and their words). ui/selftest.cjs calls them:
//   const npcEditorChecks = () => require('./selftest.npc-editor.cjs')({createHarness, check, Element, STUDIO_JS, ozServer});
// The page runs with the real transport (ozServer: every route answered here, never a network) and a small list of its own in the format of
// engine/allparts.py (FIX below: his places, one card a part with its versions inside, one 18+ card, the man's cards; a few NPCs, an outfit, faces,
// ideas). 2026-12-24 (L, the owner: "our list = his list"): what is checked: the files and their words (ten languages, the same {marks}), no
// maker's name; the rail is his list (his places in his order, a place with no card for her is not there, ours once each, an old key opens its
// new place); a press lights exactly the pressed card, a second press takes it off, another card of its game slot takes its place, Brows (two game
// slots) can light two; a card's name, "N IDs", its title; the one search (every word; a code lists its exact version); his six chips (Not on any
// NPC, Other body types with its line, Stack on top); none of the old shelf; the 18+ switch (off at the start, asks, off again hides everything of
// it); every window opens and closes; an NPC press and an outfit press and their take() calls; no copy button hands out a code of another tool
// (the owner, 2026-12-24: "Only they can copy XO codes").
const fs = require('fs'), path = require('path');
module.exports = async function npcEditorChecks({createHarness, check, Element, STUDIO_JS, ozServer}) {
  const here = __dirname, flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim(), read = f => fs.readFileSync(path.join(here, f), 'utf8');
  const J = x => JSON.stringify(x), LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  const NPC = ['npc-data.js', 'part-wear.js', 'npc-editor.locales.js', 'npc-windows.js', 'npc-places.locales.js', 'npc-places.js', 'npc-look.locales.js', 'npc-look.js', 'npc-people.locales.js', 'npc-people.js',
    'npc-tools.locales.js', 'npc-tools.js', 'npc-wardrobe.locales.js', 'npc-wardrobe.js', 'npc-editor.js'];
  const LOCALES = {'npc-editor.locales.js':'NPC_EDITOR_COPY', 'npc-places.locales.js':'NpcPlacesWords', 'npc-look.locales.js':'NPC_LOOK_COPY', 'npc-people.locales.js':'NPC_PEOPLE_COPY',
    'npc-tools.locales.js':'NPC_TOOLS_COPY', 'npc-wardrobe.locales.js':'NPC_WARDROBE_COPY', 'npc-parts.locales.js':'NPC_PARTS_COPY'};
  const MAKERS = /xeno|nothgm|whiteshark|loomirr|save ?garage|lottews/i, THEIRS = /(?<![A-Za-z0-9_])(?:SG[A-Z]{0,4}\d{1,3}-|AX(?:NPC|BODY)\d+-)/i, OURS = /^XO(?:\d|CAR\d|PARTS\d|FIT\d|BODY\d|NPC\d)+-[0-9A-Z]/;

  // ---- 1. the files: in index.html in their order, before app.js; our two lines on top; no network, no <img>, no web address; css loads nothing
  { const html = read('index.html'), at = f => html.indexOf(`<script defer src="${f}"></script>`), js = NPC.filter(f=>!f.includes('.locales.'));
    check(NPC.every(f=>at(f) > 0 && at(f) < at('app.js')) && NPC.every((f, i)=>!i || at(NPC[i - 1]) < at(f)) && at('look-builder.js') < at('npc-data.js') && at('studio.js') < at('npc-data.js'),
      'NPC Editor: index.html loads its 15 files in their order, after the Look builder and the studio, before app.js', NPC.filter(f=>at(f) < 0));
    const head = [...NPC, ...Object.keys(LOCALES)].filter(f=>!/Astra XO by JazzBuzz/.test(read(f).split(/\r?\n/).slice(0, 3).join('\n')) || !/GPL-3\.0/.test(read(f).split(/\r?\n/).slice(0, 3).join('\n')));
    check(!head.length, 'NPC Editor: every file of it starts with our name and the licence', head);
    const bad = js.filter(f=>{ const s = read(f).replace(/^\s*\/\/.*$/gm, ''); return /\bfetch\(|XMLHttpRequest|WebSocket|<img\b|https?:\/\//i.test(s); });
    const css = fs.readdirSync(here).filter(f=>/^npc-.*\.css$/.test(f)), badCss = css.filter(f=>/@import|url\(|https?:/i.test(read(f).replace(/\/\*[\s\S]*?\*\//g, '')));
    check(!bad.length && css.length >= 4 && !badCss.length, 'NPC Editor: its page files ask no host of their own (no fetch, no web address, no <img>); its styles load nothing', [...bad, ...badCss]); }

  // ---- 2. the words of its seven word files: all ten languages, the same {marks}, never empty
  { const bad = [], seen = [];
    for (const [f, name] of Object.entries(LOCALES)) {
      const w = {UI_COPY:Object.fromEntries(LANGS.map(l=>[l, {}]))}; w.window = w; require('vm').runInNewContext(read(f), w, {filename:f});
      const C = w[name]; if (!C || !C.en) { bad.push(f + ': no ' + name); continue; }
      const keys = Object.keys(C.en); seen.push(f + ' ' + keys.length);
      for (const l of LANGS) for (const k of keys) { const v = C[l]?.[k]; if (typeof v !== 'string' || !v.trim() || marks(v) !== marks(C.en[k])) bad.push(`${f}:${l}:${k}`); }
      for (const l of LANGS) if (Object.keys(C[l] || {}).some(k=>!(k in C.en))) bad.push(`${f}:${l}: a word English does not have`);
      for (const l of LANGS) for (const k of keys) if (typeof C[l]?.[k] === 'string' && C[l][k] !== w.UI_COPY[l][k] && name !== 'NpcPlacesWords' && name !== 'NPC_PARTS_COPY') bad.push(`${f}:${l}:${k} not in UI_COPY`);
    }
    check(!bad.length, 'NPC Editor: every word of its seven word files is there in all ten languages, with the same {marks} (' + seen.join(', ') + ')', bad.slice(0, 12)); }

  // ---- 3. no maker's name in its files (comments included)
  { const all = [...NPC, ...fs.readdirSync(here).filter(f=>/^npc-.*\.css$/.test(f))], bad = all.filter(f=>MAKERS.test(read(f)));
    check(!bad.length, 'NPC Editor: no maker’s name in any of its files, comments included', bad); }

  // ---- the page, with the real transport and the list of this test (FIX)
  const D0 = createHarness().sandbox, tiles = n => D0.SaveDemoOutfitStudio(n, true).tiles, BASE = '44e21c90';
  const byCat = (n, cat, sub) => tiles(n).filter(t=>t.cat === cat && (sub === undefined || t.sub === sub));
  const wearable = t => t.v.find(v=>/^[0-9a-f]{8}$/.test(v.id) && !v.why && v.o !== 'no' && !v.allow && !v.npcw);
  const SHOE = byCat(0, 'shoes').map(t=>[t, wearable(t)]).find(x=>x[1]), SHOE2 = byCat(0, 'shoes').map(t=>[t, wearable(t)]).filter(x=>x[1])[1];
  // 2026-12-24 (L): the list of this test in the new format of engine/allparts.py (his places, one card a part, every version inside): a place
  // [key, section, label, [[game slot, wardrobe slot, what]]]; a card [i, place, its game slot (number in the place), label, model, body, flags, picture, start, versions (six numbers each)]
  const STATES = [BASE, 'a1b2c3d4'], NAMES = ['', 'Blue Crew Tee', 'Red Crew Tee', 'Night Lace'];
  const v6 = (id, st = 0, nm = 0, marks = 0) => [parseInt(id, 16), st, 0, 0, nm, marks];
  const PLACES = [['x:faces-heads', 'head', 'Faces & heads', [['378ad10c', '', 'head']]], ['x:hair', 'head', 'Hair', [['864b03ae', '', 'hair']]], ['x:beards', 'head', 'Beards', [['be000001', '', '']]],
    ['x:brows', 'head', 'Brows', [['b0000001', '', 'brows'], ['b0000002', '', 'brows']]], ['x:t-shirts', 'tops', 'T-shirts', [['025dd593', '025dd593', 'piece']]], ['x:bras', 'tops', 'Bras', [['3edc3c10', '3edc3c10', 'piece']]],
    ['x:lingerie', 'tops', 'Lingerie', [['75eb6957', '75eb6957', 'piece']]], ['x:pants', 'bottoms', 'Pants', [['7b3af719', '7b3af719', 'piece']]], ['x:shoes', 'bottoms', 'Shoes', [['85fc2386', '85fc2386', 'piece']]],
    ['x:necklaces', 'hands', 'Necklaces', [['a94cdcc3', 'a94cdcc3', 'piece']]], ['x:gloves', 'hands', 'Gloves', [['f5da1b9e', 'f5da1b9e', 'piece']]]];
  const card = (i, place, label, body, flags, vs, start = 0, cat = 0, model = label.replace(/\W+/g, '') + '_fr1_000_full') => [i, place, cat, label, model, body, flags, '', start, vs.flat()];
  const FIX = {cards:()=>[], closed:null, opens:null, more:[]};
  const ANY = {}, answer = {
    outfit_studio:b=>{ const d = D0.SaveDemoOutfitStudio(b.who, true); if (FIX.opens) d.wear = {...(d.wear || {}), opens:FIX.opens[b.who] || []}; return d; },   // (2026-12-24 what this save opens again)
    // (the tattoos and the hair of the save, and two NPCs' tattoos: engine/look_parts.py's rows)
    tattoos:()=>D0.SaveDemo.tattoos(), barber:()=>D0.SaveDemo.barber(),
    look_parts:()=>({characters:['lucia', 'jason'].map(who=>({who, look:'own', on:[], also:[]})), kinds:{lucia:['tattoos'], jason:[]}, offer:{jason:[], lucia:[
      {id:'l-tattoos-1a2b3c01', kind:'tattoos', what:'tattoo', names:['Mandy'], looks:['mandy'], kits:['1a2b3c01', '1a2b3c02'], models:{}, zones:['back'], seen:''}, {id:'l-tattoos-1a2b3c03', kind:'tattoos', what:'tattoo', names:['Roxy'], looks:[], kits:['1a2b3c03'], models:{}, zones:['larm'], seen:''}]}}),
    all_parts:b=>({trial:true, places:PLACES, states:STATES, maps:[''], tones:[''], names:NAMES, cards:FIX.cards(!!b.adult), adult:b.adult ? 0 : 1, ...(FIX.closed ? {closed:FIX.closed} : {})}),   // (no closed: a list made before CLOSED)
    all_pics:()=>({gt:[], x:[]}), all_show:b=>({show:Object.fromEntries((b.ids || []).map(id=>[id, []]))}), all_find:()=>({npc:[], face:[], idea:[]}),
    all_people:b=>({trial:true, groups:['Named Characters', 'Ambient Crowd'], people:[[10001, 'Test Vicki', 'cs_test_vicki', 0, 0, 'vicki', 0, 6], [10005, 'Face Andrea', 'cs_face_andrea', 0, 0, 'andrea', 4, 5], [10002, 'Street Ann', 'a_f_y_street', 1, 0, '', 0, 4], [10003, 'Test Jay', 'cs_test_jay', 0, 1, '', 0, 5],
      ...(b.adult ? [[10004, 'Night Dancer', 'a_f_y_dancer', 1, 0, '', 1, 3]] : [])],
      faces:[[0, 'Test Vicki', 0, 'vicki', 0], [1, 'Street Ann', 0, '', 0]], ideas:[[0, 'Beach idea', 0, '', 0], [1, 'Vicki idea', 0, 'vicki', 0]], looks:1, adult:b.adult ? 1 : 0}),
    all_outfits:b=>Array.isArray(b.ids) && !(b.who === 0 && b.ids.includes(7)) ? {trial:true, total:0, groups:[], rows:[], start:0} : ({trial:true, total:b.who === 0 ? 1 : 0, groups:[['Named Characters', b.who === 0 ? 1 : 0]], rows:b.who === 0 ? [{id:7, name:'Beach set', group:'Named Characters', who:0, flags:0, n:2, go:2, near:0, show:[]}] : [], start:0}),
    all_pick:b=>({trial:true, kind:b.kind, id:b.id, name:b.kind === 'outfit' ? 'Beach set' : b.id === 10005 ? 'Face Andrea' : 'Test Vicki', who:0, look:b.kind === 'outfit' ? '' : b.id === 10005 ? 'andrea' : 'vicki', only:b.id === 10005, group:'Named Characters',
      pieces:[[SHOE[1].id, SHOE[1].state, 'Shoes', 'g'], [SHOE2[1].id, SHOE2[1].state, 'Shoes', 'g']], clothes:[[SHOE[1].id, SHOE[1].state], [SHOE2[1].id, SHOE2[1].state]]}),
    npc_card:b=>({wears:(b.kits || []).map(([id, st])=>({id, state:st, name:'Shoe ' + id, slot:SHOE[0].slot}))}),
    any_piece:b=>JSON.parse(J(ANY[b.text] || {items:[]})),
    share_ours:b=>({text:String(b.text || '').replace(/(?<![A-Za-z0-9_])SG[A-Z]{0,4}\d{1,3}-[0-9A-Za-z_-]+/g, ''), left_out:1})};
  const CH1 = createHarness(true, new Map(), false, '&ch=1').sandbox.SaveDemo.create('edit').state;   // (the save as the demo with ?ch=1 has it: the Characters page and its looks)
  const t = await ozServer('edit', {more:[...STUDIO_JS, ...CS, ...NPC], answer, state:x=>{ for (const k of Object.keys(x)) delete x[k]; Object.assign(x, JSON.parse(J(CH1))); }}), {r, sent, clips} = t, Q = s=>r.root.querySelector(s), QA = s=>r.root.querySelectorAll(s);
  const asks = []; r.sandbox.confirm = text => { asks.push(text); return true; };
  const EN = r.sandbox.UI_COPY.en, LB = r.sandbox.LookBuilder, A = LB.api, S = A.S;
  // the slots as they were before the big list (the Look builder's own), and its tiles that the cards of FIX are
  r.click('#cat-lookbuilder'); await settle();
  const H = () => S.h, old = A.slots0(H(), 0), tilesOf = k => old.find(s=>s.key === k)?.tiles || [];
  const T1 = tilesOf('w:tops:')[0], T2 = tilesOf('w:under:bras')[0], id1 = T1?.v[0].id, id2 = T2?.v[0].id;
  FIX.cards = adult => [card(0, 0, 'face 1', 'l', 0, [v6('f0000001')]), card(1, 0, 'face 2', 'l', 2, [v6('f0000002')]), card(2, 1, 'lob 1', 'l', 0, [v6('a0000001')]), card(3, 2, 'full 1', 'j', 0, [v6('a0000101')]),
    card(4, 3, 'flat 1', 'l', 0, [v6('b1000001')], 0, 0), card(5, 3, 'arch 1', 'l', 0, [v6('b1000002')], 0, 1), card(6, 3, 'flat 2', 'l', 0, [v6('b1000003')], 0, 0),
    card(7, 4, 'crewneck 1', 'l', 0, [v6(id1), v6('c0000002', 0, 1, 2048), v6('c0000003', 1, 2, 2048)], 1), card(8, 4, 'crewneck 2', 'l', 2, [v6('c0000004')]), card(9, 4, 'crewneck 9', 'j', 0, [v6('c0000101')]),
    card(10, 4, 'polo 1 (under-layer)', 'l', 4, [v6('c0000005')]), card(11, 5, 'balcony 1', 'l', 0, [v6(id2)]), ...(adult ? [card(12, 6, 'lace 1', 'l', 1, [v6('d0000001', 0, 3)])] : []),
    card(13, 7, 'jeans 1', 'l', 0, [v6('e0000001')]), card(14, 8, 'sneakers 1', 'l', 0, [v6(SHOE[1].id)]), card(15, 9, 'chain 1', 'L', 0, [v6('e1000001')]), card(16, 10, 'fingerless 1', 'b', 0, [v6('e2000001')]), ...FIX.more];
  Object.assign(ANY, {'XO1-L-ZZZZ-ZZZZ-ZZZ':{items:[], unknown:['XO1-L-ZZZZ-ZZZZ-ZZZ']}});   // (the engine: a code it does not know)
  r.sandbox.NpcData.reset(); r.click('#cs-who-1'); await settle(); r.click('#cs-who-0'); await settle(); await settle();   // (the list asked again, with FIX's cards)
  const D = r.sandbox.NpcData, P = () => D.parts(H()), rail = () => A.slots(H(), 0).filter(s=>!s.hide).map(s=>s.key), NP = r.sandbox.NpcPlaces, NW = r.sandbox.NpcPlacesWords.en;   // (the places of the rail: its groups fold, only the open one shows its rows)
  check(T1 && T2 && SHOE && SHOE2 && P()?.cards.length === 16 && Q('#nlf-row2') && Q('#nlf-tabs') && rail().includes('x:t-shirts'), 'NPC Editor (FIX): the page reads the big list of this test and draws its frame, rows and places', [P()?.cards.length, rail().slice(0, 8)]);

  // ---- 4. the 18+ switch is off at the start: asked without it, its place and card are not there
  { const b = Q('#nlf-18'), a = sent.filter(x=>x.route === 'all_parts');
    check(D.adult() === false && b && b.attrs['aria-checked'] === 'false' && a.length >= 1 && a.every(x=>x.body.adult === false) && !rail().includes('x:lingerie') && !P().cards.some(c=>c.flags & 1),
      'NPC Editor (18+): off at the start: the switch says so, the lists are asked without it, its place and its cards are not on the page', a.map(x=>J(x.body))); }

  // ---- 5. 2026-12-24 (the owner: "our list = his list"): the rail is his places in his order, each with a card for this character; ours that his list has not, once each;
  // none of the Look builder's old places; an old key opens its new place
  { const x = rail().filter(k=>k.startsWith('x:')), mine = rail().filter(k=>!k.startsWith('x:')), OLD = /^(?:hair|beard|brows|lashes|eyes|faces?|nails|lpmakeup|cos:(?:teeth|nails|toenails|piercings)|[wn]:.*)$/;
    const s = A.slots(H(), 0), tee = s.find(y=>y.key === 'x:t-shirts');
    check(J(x) === J(['x:faces-heads', 'x:hair', 'x:brows', 'x:t-shirts', 'x:bras', 'x:pants', 'x:shoes', 'x:necklaces', 'x:gloves']) && !mine.some(k=>OLD.test(k)) && new Set(mine).size === mine.length
      && mine.every(k=>['haircolour', 'cos:makeup', 'tattoos', 'monster', 'animals'].includes(k) || k.startsWith('tt:')),
      'NPC Editor (rail): his places in his order, only those with a card for her (no Beards, no 18+ place); ours once each; no old place (hair, faces, w:..., cos:...)', [x, mine]);
    const ord = s.filter(y=>!y.hide).map(y=>y.sec), secs = ord.filter((y, i)=>y !== ord[i - 1]);
    check(new Set(secs).size === secs.length && secs.join() === NP.SECS.filter(y=>secs.includes(y)).join() && (!mine.includes('haircolour') || rail().indexOf('haircolour') === rail().indexOf('x:hair') + 1),
      'NPC Editor (rail): every section once, in his order (ours, Skin & tattoos, after Hands & jewellery); Hair colour right after Hair', secs);
    check(tee && NP.count(A, H(), 0, tee, ()=>[]) === 2 && A.cards(H(), 0, tee).map(c=>c.x.i).join() === '7,8',
      'NPC Editor (rail): a place counts its cards for her: not the man’s, not an under-layer (flag 4)', tee && A.cards(H(), 0, tee).map(c=>c.x.i));
    const went = []; for (const [k, to] of [['w:tops:', 'x:t-shirts'], ['w:under:bras', 'x:bras'], ['hair', 'x:hair'], ['faces', 'x:faces-heads'], ['brows', 'x:brows']]) { S.slot = k; A.redraw(); await settle(); went.push([k, S.slot, to]); }
    check(went.every(([, a, b])=>a === b) && Q('.nlp-row[data-slot="x:brows"]')?.attrs['aria-current'] === 'true', 'NPC Editor (rail): an old key (w:tops:, w:under:bras, hair, faces, brows) opens its new place', went);
    // 2026-12-25: a slow start: first no list at all, then only the monsters (the big list is on its way); Hair is what opens
    { const W0 = r.sandbox, real = W0.NpcPlaces, data = W0.NpcData, seen = [], say = ()=>seen.push(S.n + ' ' + S.slot), step = async some => { W0.NpcPlaces = {...real, merge:(A1, h, n, L)=>real.merge(A1, h, n, some(L))}; A.redraw(); await settle(); say(); };
      S.slot = 'hair'; W0.NpcData = {...data, parts:()=>null};
      await step(()=>[]); await step(L=>[L.find(x=>x.key === 'monster') || {key:'monster', sec:'monsters', label:'Aliens & monsters', kind:'look'}]);
      W0.NpcData = data; W0.NpcPlaces = real; A.redraw(); await settle(); say();
      check(seen.join() === '0 hair,0 monster,0 x:hair', 'NPC Editor (rail): a slow start opens Hair too, not Aliens & monsters (first no list at all, then only ours, then the big one)', seen); } }

  // ---- 5b. the column of places: one group open at a time, a press on a group's heading opens it and closes the other; the one search: nothing found says so
  { const groups = () => QA('.nlp-group'), open = () => groups().filter(g=>!/\bshut\b/.test(g.attrs.class || '')).map(g=>g.attrs.id);
    const o0 = open(), heads = QA('.nlp-ghb'), other = heads.find(b=>!o0.includes('nlp-g-' + b.attrs['data-g']));
    if (other) { r.dispatch('click', other); await settle(); }
    const o1 = open();
    check(groups().length >= 4 && o0.length <= 1 && other && o1.length === 1 && o1[0] === 'nlp-g-' + other.attrs['data-g'],
      'NPC Editor (places): one group of places is open at a time; a press on a closed group’s heading opens it and closes the other', [o0, o1]);
    S.slot = 'x:t-shirts'; S.q = ''; A.redraw(); await settle();
    const box = Q('#lkb-q'); if (box) { box.value = 'zzqqxxnothing'; r.dispatch('input', box); await settle(); }
    check(box && Q('#lkb-q').attrs.placeholder === NW.search && /\(0\)/.test(txt(Q('#nlp-title'))) && txt(Q('#nlp-note')) === NW.noteNone && Q('#lkb-inx') && !('hidden' in Q('#lkb-inx').attrs) && !Q('#lkb-in'),
      'NPC Editor (search): one field above the shelf (no field of a place); nothing found says so ("Try another word, or turn on Other body types"), with its clear button', [txt(Q('#nlp-title')), txt(Q('#nlp-note'))]);
    r.click('#lkb-inx'); await settle(); }

  // ---- 5c. 2026-12-24 (the lead): a code pasted on a box by the figure: a wrong one says apCheck in red in the box's field, and nothing changes
  { const g = QA('[data-action="lkbGear"]')[0]?.attrs['data-g'] || 'top'; const was = J(S.look[0]);
    r.dispatch('click', new Element('button', {'data-action':'lkbGear', 'data-g':g}, r.doc)); await settle();
    const fld = Q('#xt-in'); if (fld) { fld.value = 'XO1-L-ZZZZ-ZZZZ-ZZZ'; r.dispatch('input', fld); await settle(); r.click('#xt-paste'); await settle(); await settle(); await settle(); }
    const red = Q('#xt-bad');
    check(fld && red && txt(red).includes(r.sandbox.UI_COPY.en.apCheck ?? (r.sandbox.AP_COPY?.en?.apCheck || 'Please check the code')) && J(S.look[0]) === was,
      'NPC Editor (box): a wrong code pasted in a box’s field says so in red (apCheck) and nothing changes', [g, !!fld, txt(red)]);
    if (S.gear) { r.dispatch('click', new Element('button', {'data-action':'lkbGear', 'data-g':g}, r.doc)); await settle(); } }

  // every take() of the new files is seen here (LookBuilder.api is frozen: the new files reach it through window.LookBuilder.api, which this wraps)
  const calls = [], real = r.sandbox.LookBuilder;
  r.sandbox.LookBuilder = {...real, api:{...real.api, take:(hh, n, kind, o)=>{ calls.push([n, kind, JSON.parse(J(o))]); return real.api.take(hh, n, kind, o); }}};
  const W = r.sandbox.NpcWindows, isWin = name => !!Q(`.nlw[data-win="${name}"]`) && !!Q('#nlw');
  // ---- 6. an NPC press and an outfit press: their take() calls
  { const n0 = calls.length; r.click('#nlf-npcs'); await settle(); await settle();
    const put = QA('[data-action="nlwNPut"]').find(b=>b.attrs['data-key'] === 'n10001'); if (put) { r.dispatch('click', put); await settle(); await settle(); }
    const rows = [[SHOE[1].id, SHOE[1].state], [SHOE2[1].id, SHOE2[1].state]].map(([id, state])=>({id, state, name:'Shoe ' + id, slot:SHOE[0].slot}));
    check(put && J(calls.slice(n0)) === J([[0, 'person', {look:'vicki', name:'Test Vicki', fav:'npc:n10001', rows}]]) && !W.isOpen() && sent.some(x=>x.route === 'all_pick' && x.body.kind === 'npc' && x.body.id === 10001),
      'NPC Editor (NPCs): pressing an NPC asks for its pieces (all_pick), then puts the whole person on: take(person, {look, name, fav, rows}) (fav: the star of their card); the window closes', calls.slice(n0));
    const n1 = calls.length; r.click('#nlf-npcs'); await settle(); await settle();
    const face = QA('[data-action="nlwNFace"]').find(b=>b.attrs['data-key'] === 'n10005');
    if (face) { r.dispatch('click', face); await settle(); await settle(); }   // (an NPC of whom only the face goes on: flags 4)
    check(face && J(calls.slice(n1)) === J([[0, 'person', {look:'andrea', name:'Face Andrea', fav:'npc:n10005', take:['face']}]]) && !W.isOpen(), 'NPC Editor (NPCs): Face only (an NPC of whom only the face goes on): take(person, {look, name, take: [face]})', calls.slice(n1));
    const n2 = calls.length; r.click('#nlf-outfits'); await settle(); await settle();
    const op = QA('[data-action="nlwNOPut"]').find(b=>b.attrs['data-id'] === '7'); if (op) { r.dispatch('click', op); await settle(); await settle(); }
    check(op && J(calls.slice(n2)) === J([[0, 'clothes', {rows, name:'Beach set'}]]) && sent.some(x=>x.route === 'npc_card' && J(x.body.kits) === J(rows.map(x=>[x.id, x.state]))),
      'NPC Editor (Outfits): pressing an outfit puts its clothes on, face and hair stay: take(clothes, {rows, name})', calls.slice(n2));
    if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }

  // ---- 7. 2026-12-24 (the owner: "I press square 9 and square 6 ... they all got clicked", "why it doesn't deselect the other one?"): a press lights exactly the
  // pressed card; a second press takes it off; another card of the same game slot takes its place; a place of two game slots (Brows) can light two
  const open = async slot => { S.q = ''; S.filt = 'all'; S.slot = slot; A.redraw(); await settle(); };
  const lit = () => QA('#lkb-grid .lkb-tile').filter(x=>/\bchosen\b/.test(x.attrs.class || '')).map(x=>x.attrs.id);
  const wears = id => S.look[0].wear.some(x=>x[0] === id) || A.worn(H(), 0).all.some(x=>x.id === id);
  const pressI = async (i, k) => { const b = QA('[data-action="nlpPress"]').find(x=>x.attrs['data-i'] === String(i) && (k === undefined || x.attrs['data-k'] === String(k))); if (b) { r.dispatch('click', b); await settle(); await settle(); } return !!b; };
  const type = async v => { const q = Q('#lkb-q'); if (!q) return false; q.value = v; r.dispatch('input', q); await settle(); return true; };
  { await open('x:t-shirts');
    const a = await pressI(7), l1 = lit(), w1 = wears('c0000002');
    const b = await pressI(7), l2 = lit(), w2 = wears('c0000002');
    await pressI(7); const c = await pressI(8), l3 = lit(), w3 = [wears('c0000002'), wears('c0000004')];
    check(a && J(l1) === J(['nlp-t-7']) && w1, 'NPC Editor (press): a press puts the card’s start version on (crewneck 1: its 2nd version) and lights exactly that card', [l1, w1]);
    check(b && !l2.length && !w2, 'NPC Editor (press): a second press of a lit card takes it off; no card is lit', [l2, w2]);
    check(c && J(l3) === J(['nlp-t-8']) && J(w3) === J([false, true]), 'NPC Editor (press): another card of the same game slot takes its place: only the new one is lit, the old piece is off', [l3, w3]);
    await pressI(8);
    await open('x:brows'); await pressI(4); await pressI(5); const b1 = lit(); await pressI(6); const b2 = lit();
    check(J(b1) === J(['nlp-t-4', 'nlp-t-5']) && J(b2) === J(['nlp-t-5', 'nlp-t-6']), 'NPC Editor (press): Brows hold two game slots: two cards can be lit; a third of the first slot takes only that one’s place', [b1, b2]);
    await pressI(5); await pressI(6); }

  // ---- 7b. a card: his name, the badge "N IDs" (not on a face), "18+", the title: "<place>: <the game's name of the shown version>" and its code; the code search
  // lists the exact version as its own card, and its press puts that very version on
  { await open('x:t-shirts');
    const t7 = Q('#nlp-t-7'), b7 = Q('#lkb-c-x-7');
    check(t7 && txt(t7).includes('crewneck 1') && txt(t7).includes(NW.ids.replace('{n}', '3')) && !txt(Q('#nlp-t-8')).includes('IDs') && String(b7?.attrs.title || '').startsWith('T-shirts: Blue Crew Tee') && String(b7?.attrs.title || '').includes('0xC0000002'),
      'NPC Editor (card): his name, "3 IDs" on a card of three versions, none on a card of one, the title "T-shirts: Blue Crew Tee" and the code of the version it puts on', [txt(t7), b7?.attrs.title]);
    await open('x:faces-heads'); check(QA('#lkb-grid .lkb-tile').length === 2 && !QA('#lkb-grid .nlp-ids').length, 'NPC Editor (card): a face card has no "N IDs"', QA('#lkb-grid .lkb-tile').length);
    await open('x:t-shirts');
    const found = []; for (const q of ['c0000003', '0xC0000003', 'c0000003a1b2c3d4', 'C0000003' + BASE]) { await type(q); found.push([q, QA('#lkb-grid .lkb-tile').map(x=>x.attrs.id)]); }
    check(J(found.map(x=>x[1])) === J([['nlp-t-7-2'], ['nlp-t-7-2'], ['nlp-t-7-2'], []]), 'NPC Editor (search): an 8 or 16 digit code (with or without 0x) lists the exact version as its own card; a code with another state finds none', found);
    await type('c0000003'); const p = await pressI(7, 2), l = lit(), w = wears('c0000003');
    check(p && J(l) === J(['nlp-t-7-2']) && w && !wears('c0000002'), 'NPC Editor (search): pressing the card of a code puts that very version on, and lights it', [l, w]);
    await pressI(7, 2); check(!wears('c0000003') && !lit().length, 'NPC Editor (search): its second press takes it off', lit());
    const words = []; for (const q of ['blue', 'crewneck', 'crewneck zzz', 'red tee', 'T-SHIRTS blue', 'bras crewneck']) { await type(q); words.push([q, QA('#lkb-grid .lkb-tile').map(x=>x.attrs.id).join()]); }
    check(J(words) === J([['blue', 'nlp-t-7'], ['crewneck', 'nlp-t-7,nlp-t-8'], ['crewneck zzz', ''], ['red tee', 'nlp-t-7'], ['T-SHIRTS blue', 'nlp-t-7'], ['bras crewneck', '']]),
      'NPC Editor (search): every word must match: in the name, the game’s names of the versions, the place; never the man’s card or an under-layer', words);
    const own = A.slots(H(), 0).find(s=>s.kind !== 'x' && A.cards(H(), 0, s).some(c=>c.name && c.name.length > 3)), oc = own && A.cards(H(), 0, own).find(c=>c.name && c.name.length > 3);
    if (oc) { await type(oc.name); }
    check(!oc || QA('#lkb-grid .lkb-tile').length >= 1 && txt(Q('#lkb-grid')).includes(oc.name), 'NPC Editor (search): the cards of our own places are found too (' + (own?.key || 'none in this save') + ')', oc?.name);
    await type(''); }

  // ---- 7c. the chips: All | Favourites | Not on any NPC (one of the three) | Other body types | Stack on top | Tattoos; no chip of the old shelf
  { await open('x:t-shirts');
    const ids = () => QA('#lkb-grid .lkb-tile').map(x=>x.attrs.id), chips = QA('.nlp-chips button').map(b=>b.attrs.id);
    check(J(chips) === J(['nlp-f-all', 'nlp-f-fav', 'nlp-f-nonpc', 'nlp-f-other', 'nlp-f-stack', 'nlp-f-tattoos']) && !Q('#lkb-f-cos') && !Q('#lkb-f-own') && !Q('#lkb-f-fig'),
      'NPC Editor (chips): his six chips, in his order; no Costume pieces, Owned or 3D figure chip', chips);
    r.click('#nlp-f-nonpc'); await settle(); const n1 = ids(), f1 = Q('#lkb-s-x-faces-heads') ? txt(Q('#lkb-s-x-faces-heads .lkb-n')) : '?';
    r.click('#nlp-f-all'); await settle(); const n2 = ids();
    check(J(n1) === J(['nlp-t-8']) && Q('#nlp-f-all')?.attrs['aria-pressed'] === 'true' && J(n2) === J(['nlp-t-7', 'nlp-t-8']) && Q('#nlp-f-nonpc')?.attrs['aria-pressed'] === 'false',
      'NPC Editor (chips): Not on any NPC shows only what no NPC wears; All shows all again', [n1, n2, f1]);
    r.click('#nlp-f-other'); await settle(); const o1 = ids(), beard = rail().includes('x:beards');
    const p9 = await pressI(9), said = txt(Q('#nlp-said')), l9 = lit();
    await pressI(9);   // (off again before the chip goes off)
    r.click('#nlp-f-other'); await settle(); const o2 = ids();
    check(J(o1) === J(['nlp-t-7', 'nlp-t-8', 'nlp-t-9']) && beard && p9 && said === NW.otherCard && J(l9) === J(['nlp-t-9']) && J(o2) === J(['nlp-t-7', 'nlp-t-8']) && !rail().includes('x:beards'),
      'NPC Editor (chips): Other body types shows every body’s cards (the man’s tee, his Beards); its press puts it on with one line that it may not fit; off again they are gone', [o1, said, o2]);
    await open('x:t-shirts'); r.click('#nlp-f-stack'); await settle(); const st = S.stack === true && !!Q('#nlp-stack-note');
    await pressI(7); await pressI(8); const s2 = lit(); await pressI(8); await pressI(7);
    r.click('#nlp-f-stack'); await settle();
    check(st && J(s2) === J(['nlp-t-7', 'nlp-t-8']) && S.stack === false && !Q('#nlp-stack-note'), 'NPC Editor (chips): Stack on top: a piece goes on beside the one worn at its place (both lit), with its note; off again', s2);
    const html = J(Q('#lkb-shelf')?.toString?.() || txt(Q('#lkb-shelf'))) + txt(Q('#lkb-app'));
    const gone = ['noNpcTag', 'nearTag', 'cantNow', 'rawOff', 'rawFull', 'nearShort', 'uShort', 'boxGo', 'g_npc'].filter(k=>k in NW);
    check(!QA('.nlp-ufold, .nlp-u, .nlp-near, #lkb-others, #lkb-nofig, #lkb-unseen, #lkb-unseenq, #nlp-ufold, .lkb-subs, .lkb-jumps').length && !/Not checked yet|Show the others/.test(html) && !gone.length,
      'NPC Editor (shelf): none of the old shelf: no "Not checked yet", "Show the others", hairstyles the figure can’t show, kinds or jumps; their words are gone', gone); }

  // ---- 8. 2026-12-24 NO DEAD ENDS (the owner: "Why do I need show others if they're not working?", "I want all the pieces to work"): a card with no version that
  // goes on in this save is in no place, count or search; a closed version is not offered (start, menu, arrows, dots); a code that is closed says so in one line;
  // what the save opens again (/api/outfit_studio wear.opens) and what it wears stay there, off and on again; another save: the list follows; no CLOSED: as before
  { const reload = async () => { D.reset(); S.wear = [null, null]; r.click('#cs-who-1'); await settle(); r.click('#cs-who-0'); await settle(); await settle(); await settle(); };
    const ids = () => QA('#lkb-grid .lkb-tile').map(x=>x.attrs.id), base = (A.worn(H(), 0).base || []).find(y=>/^[0-9a-f]{8}$/.test(y.id) && !P().byCode.has(y.id));
    FIX.more = base ? [card(17, 4, 'worn tee', 'l', 0, [v6(base.id, STATES.indexOf(base.state || BASE) >= 0 ? STATES.indexOf(base.state || BASE) : 0)])] : [];
    FIX.closed = [[[7, 1], [13], [9], ...(base ? [[17]] : [])], [[3]]]; await reload();
    await open('x:t-shirts'); const shirts = ids(), places = rail(), tip = Q('#lkb-c-x-7')?.attrs.title || '';
    check(P()?.cards.length === 16 + FIX.more.length && !places.includes('x:pants') && places.includes('x:t-shirts') && J(shirts) === J(['nlp-t-7', 'nlp-t-8', ...(base ? ['nlp-t-17'] : [])]) && String(tip).includes('0x' + id1.toUpperCase()),
      'NPC Editor (no dead ends): a card closed for her is in no place (Pants had only one: the place is gone); a card shows the first version that goes on (crewneck 1: not its closed start)', [places, shirts, tip]);
    const p7 = await pressI(7), w7 = [wears(id1), wears('c0000002')], l7 = lit(), sel = QA('#lkb-picks select').find(x=>x.attrs['data-id'] === id1), opts = sel ? sel.children.map(o=>o.attrs.value) : null, sw = QA('#lkb-picks .nll-sw [data-k]').map(b=>b.attrs['data-k']);
    check(p7 && J(w7) === J([true, false]) && J(l7) === J(['nlp-t-7']) && J(opts) === J(['0', '2']) && !sw.includes('1'),
      'NPC Editor (no dead ends): a press puts on the first open version; its menu of versions offers no closed one, its dots none either', [w7, l7, opts, sw]);
    const steps = []; for (let i = 0; i < 3; i++) { const b = QA('#lkb-picks [data-action="nllStep"][data-dir="1"]')[0]; if (b) { r.dispatch('click', b); await settle(); await settle(); } steps.push(A.worn(H(), 0).all.concat(S.look[0].wear.map(x=>({id:x[0]})))?.find(y=>['c0000002', 'c0000003', id1].includes(y.id))?.id || ''); }
    check(steps.length === 3 && !steps.includes('c0000002') && steps.includes('c0000003'), 'NPC Editor (no dead ends): the arrows of the worn card pass by the closed version', steps);
    await pressI(7); await open('x:t-shirts');
    const said = []; for (const q of ['c0000002', '0xC0000002', 'e0000001', 'e0000001' + BASE, 'zzqqxx']) { await type(q); said.push([q, ids().length, txt(Q('#nlp-note'))]); }
    check(J(said.map(x=>x.slice(1))) === J([[0, NW.noteShut], [0, NW.noteShut], [0, NW.noteShut], [0, NW.noteShut], [0, NW.noteNone]]), 'NPC Editor (no dead ends): a code this save can’t take says so in one line (not just nothing found); a word that finds nothing says as before', said);
    await type('c0000003'); const c3 = ids(); await type('');
    r.click('#nlp-f-other'); await settle(); const o1 = ids(), beard = rail().includes('x:beards'); r.click('#nlp-f-other'); await settle();
    check(J(c3) === J(['nlp-t-7-2']) && !o1.includes('nlp-t-9') && o1.includes('nlp-t-7') && beard, 'NPC Editor (no dead ends): the open version of a card is found by its code; Other body types leaves out the man’s card closed for her (his Beards, open, stay)', [c3, o1]);
    if (base) { await open('x:t-shirts'); const l0 = lit().includes('nlp-t-17'), off = await pressI(17), g1 = ids().includes('nlp-t-17') && !lit().includes('nlp-t-17'), on = await pressI(17), g2 = lit().includes('nlp-t-17');
      check(l0 && off && g1 && on && g2, 'NPC Editor (no dead ends): a closed piece the save wears is there and lit; off: still there; on again: lit', [l0, g1, g2, base.id]); }
    FIX.opens = [['e0000001' + BASE], []]; S.wear = [null, null]; A.redraw(); await settle(); await settle(); await settle();
    const pl = rail().includes('x:pants'); await open('x:pants'); const pj = ids(), pp = await pressI(13), wj = wears('e0000001'); await pressI(13); const still = ids();
    check(pl && J(pj) === J(['nlp-t-13']) && pp && wj && J(still) === J(['nlp-t-13']), 'NPC Editor (no dead ends): a closed piece this save opens (it has it: wear.opens) is there: on, off, still there', [pl, pj, wj, still]);
    FIX.opens = null; S.wear = [null, null]; A.redraw(); await settle(); await settle(); await settle();
    check(!rail().includes('x:pants'), 'NPC Editor (no dead ends): another save (it does not have the piece): the list follows, Pants are gone again', rail());
    FIX.closed = null; FIX.more = []; await reload(); await open('x:t-shirts');
    const back = ids(), p7b = await pressI(7), w7b = wears('c0000002'); await pressI(7);
    check(J(back) === J(['nlp-t-7', 'nlp-t-8']) && rail().includes('x:pants') && p7b && w7b, 'NPC Editor (no dead ends): a list without closed rows (made before CLOSED) is as before: every card, the start version on', [back, w7b]); }

  // ---- 9. the 18+ switch: asks first; on, its place and card are there; off again, everything of it is gone
  { const n0 = asks.length; r.click('#nlf-18'); await settle(); await settle();
    const on = D.adult() === true, a = sent.filter(x=>x.route === 'all_parts').at(-1)?.body;
    check(asks.length === n0 + 1 && asks.at(-1) === EN.nl18Ask && on && a?.adult === true && Q('#nlf-18')?.attrs['aria-checked'] === 'true' && rail().includes('x:lingerie') && P().cards.some(c=>c.i === 12),
      'NPC Editor (18+): the switch asks first (Are you 18 or older?); yes turns it on: the lists are asked with it, its place is there', [asks.slice(n0), a]);
    await open('x:lingerie'); const m18 = txt(Q('#nlp-t-12')).includes('18+'), pr = await pressI(12), l18 = lit();
    r.click('#nlf-18'); await settle(); await settle();
    const lookText = txt(Q('#lkb-app')) + txt(Q('#sto-app')), col = txt(Q('#lkb-picks')) + txt(Q('.lkb-build'));
    check(m18 && pr && J(l18) === J(['nlp-t-12']) && D.adult() === false && asks.length === n0 + 1 && Q('#nlf-18')?.attrs['aria-checked'] === 'false' && !rail().includes('x:lingerie') && !P()?.cards?.some(c=>c.flags & 1),
      'NPC Editor (18+): an 18+ card has its "18+" mark; off again (no question): its place and its cards are gone', [m18, pr, l18, rail().includes('x:lingerie')]);
    check(!col.includes('lace 1') && !lookText.includes('Night Lace'), 'NPC Editor (18+): off again: “Your look” and no line of the page name the 18+ piece any more', col.slice(0, 300)); }

  // ---- 10. every window opens and closes
  { const bad = [], keyLike = /^(?:nl[a-z]{0,2}[A-Z]\w*|undefined|null|)$/;
    const BTN = {npcs:'#nlf-npcs', outfits:'#nlf-outfits', ideas:'#nlf-ideas', tattoos:'#nlf-tattoos', code:'#nlf-code', xml:'#nlf-xml', mylooks:'#nlf-mine', help:'#nlf-help', report:'#nlf-report'};
    for (const name of ['npcs', 'outfits', 'ideas', 'tattoos', 'colours', 'compare', 'checks', 'code', 'xml', 'mylooks', 'help', 'report']) {
      if (BTN[name] && Q(BTN[name])) r.click(BTN[name]); else W.open(W._state.h || H(), name, name === 'compare' ? {id:SHOE[1].id, state:SHOE[1].state, card:null} : null);
      await settle();
      const title = txt(Q('#nlw-h'));
      if (!isWin(name) || keyLike.test(title) || /undefined|NaN|\{\w+\}/.test(txt(Q('#nlw')))) { bad.push(name + ' open: ' + title); continue; }
      r.click('#nlw-x'); await settle();
      if (Q('#nlw') || W.isOpen()) bad.push(name + ' close');
    }
    check(!bad.length, 'NPC Editor: every window (npcs, outfits, ideas, tattoos, colours, compare, checks, code, xml, mylooks, help, report) opens with its title in words and closes with its ×', bad); }

  // ---- 10a. 2026-12-25 the boxes beside the figure and the button Chrome Hearts (the owner: "It doesn't take me to the thing", "it has to show the real jeans")
  { const wrong = [], went = [];
    for (const b of QA('.lkg-box')) { const g = b.attrs.id.slice(4); r.click('#lkg-b-' + g); await settle(); if (!r.sandbox.NpcPlaces.boxHas(H(), 0, g, A.slots(H(), 0))) { if (Q('#lkg-close')) { r.click('#lkg-close'); await settle(); } continue; } went.push(g + ' ' + A.S.slot); if (Q('#lkg-card') || A.S.box !== g) { wrong.push([g, A.S.slot, !!Q('#lkg-card')]); if (Q('#lkg-close')) { r.click('#lkg-close'); await settle(); } } }
    check(went.length >= 6 && !wrong.length, 'NPC Editor: a press on a box beside the figure opens its own list on the left, never the small window (that one comes with the three dots)', [wrong, went]);
    const dots = QA('.lkg-m')[0]; if (dots) { r.dispatch('click', dots); await settle(); } check(!dots || !!Q('#lkg-card'), 'NPC Editor: the three dots of a box still open its small window'); if (Q('#lkg-close')) { r.click('#lkg-close'); await settle(); }
    check(Q('#nlf-chrome')?.attrs['data-action'] === 'nlfChrome' && typeof r.sandbox.NpcPlaces.chrome === 'function', 'NPC Editor: the button Chrome Hearts puts the jeans on itself, no window between', Q('#nlf-chrome')?.attrs);
    // (the owner: "It's not registering my clicks at all": a fault while this page was drawn stopped the drawing of the whole page)
    const L = r.sandbox.LookBuilder, h0 = H(), ce = r.sandbox.console?.error; if (r.sandbox.console) r.sandbox.console.error = () => {};
    const html = L.pane({...h0, icon:()=>{ throw Error('a fault'); }}); if (r.sandbox.console) r.sandbox.console.error = ce;
    check(/id="lkb-broken"/.test(html) && /data-action="lkbWho" data-who="1"/.test(html) && !/lkb-broken/.test(L.pane(h0)), 'NPC Editor: a fault while the page is drawn stays in the page (one line, the other character, once more) and is gone with its cause', html.slice(0, 300)); }

  // ---- 10b. 2026-12-24 (the owner: "Why I can't favorite anything? ... Everything have to be favored"): a star on every card of every place and of every window; a press keeps
  // it (one list on this PC), Favourites shows it, there and in the windows; a second press takes it out; what 2.3.1 kept is there as the same piece's card
  { const F = () => A.favs(), kept0 = [...F()], bare = [], places = [];
    for (const k of kept0) F().delete(k);
    for (const s of A.slots(H(), 0).filter(y=>!y.hide)) { await open(s.key);
      const C = A.cards(H(), 0, s).slice(0, 90), want = C.filter(c=>c.fav).length, got = QA('#lkb-grid .lkb-heart, #lkb-dots .lkb-heart').length; places.push(s.key + ' ' + got); if (got !== want || !C.length) bare.push([s.key, want, got]); }
    check(places.length >= 9 && !bare.length, 'NPC Editor (star): every card and every colour of every place has its star', [bare, places]);
    await open('x:t-shirts'); const star7 = () => Q('#nlp-t-7 .lkb-heart'); r.dispatch('click', star7()); await settle();
    const k7 = [...F()], on7 = star7()?.attrs['aria-pressed']; r.click('#nlp-f-fav'); await settle(); const only7 = QA('#lkb-grid .lkb-tile').map(x=>x.attrs.id); r.click('#nlp-f-all'); await settle();
    check(k7.length === 1 && k7[0].startsWith('lucia:x:crewneck1_fr1_000_full:') && on7 === 'true' && J(only7) === J(['nlp-t-7']) && Q('#lkb-s-favs'), 'NPC Editor (star): a press keeps the card; the chip Favourites and the row Favourites show it', [k7, on7, only7]);
    // the windows: [its button or name, its argument, its cards, their stars, the chip Favourites, All, keys begin with]
    const WINS = [['npcs', null, '.nln-card', '.nln-fav', 'nlwNGroup', 'npc:'], ['outfits', null, '.nln-card', '.nln-fav', 'nlwNOGroup', 'out:'], ['outfits', 'faces', '.nln-card', '.nln-fav', 'nlwNFGroup', 'face:'],
      ['ideas', null, '.nln-card', '.nln-fav', 'nlwNIGroup', 'idea:'], ['tattoos', null, '.nlt-card', '.nlt-fav', 'nlwTZone', 'tt:'], ['tattoos', 'npc', '.nlt-npc', '.nlt-fav', 'nlwTNFav', 'tset:'], ['colours', null, '.nlt-cell', '.nlt-fav', 'nlwTColG', 'tone:']];
    const badW = [], seen = [], KEPT = {};
    for (const [win, arg, cards, hearts, chip, kind] of WINS) {
      const id = win + (arg ? ':' + arg : ''), go = async a => { W.open(W._state.h || H(), win, a); await settle(); await settle(); await settle(); }, chipOf = () => QA(`[data-action="${chip}"]`).find(b=>/^(?:\*fav|fav)$/.test(b.attrs['data-id'])), allOf = () => QA(`[data-action="${chip}"]`).find(b=>/^(?:|all)$/.test(b.attrs['data-id']));
      await go(arg); const n = QA('#nlw ' + cards).length, s = QA('#nlw ' + hearts);
      if (!n || s.length !== n) { badW.push([id, 'cards', n, 'stars', s.length]); if (W.isOpen()) { r.click('#nlw-x'); await settle(); } if (!n) continue; }
      const was = F().size, first = s[0]; if (!first) continue; const sid = first.attrs.id, key = first.attrs['data-key'];
      r.dispatch('click', first); await settle(); await settle();
      if (F().size !== was + 1 || !F().has(key) || !key.startsWith('lucia:' + kind) || QA('#nlw ' + hearts).find(x=>x.attrs.id === sid)?.attrs['aria-pressed'] !== 'true') badW.push([id, 'press', key, F().size - was]);
      if (!chipOf()) { badW.push([id, 'no chip']); } else { r.dispatch('click', chipOf()); await settle(); await settle(); await settle();
        const L = QA('#nlw ' + hearts).map(x=>x.attrs['data-key']); if (L.length !== 1 || L[0] !== key) badW.push([id, 'Favourites shows', L]); r.dispatch('click', allOf()); await settle(); await settle(); if (QA('#nlw ' + cards).length !== n) badW.push([id, 'All again', n, QA('#nlw ' + cards).length]); }
      KEPT[id] = key; seen.push(id + ' ' + n); if (W.isOpen()) { r.click('#nlw-x'); await settle(); }
    }
    if (process.env.PW_ALL && badW.length) console.log('BAD', JSON.stringify(badW), JSON.stringify(seen));
    check(!badW.length && seen.length === WINS.length, 'NPC Editor (star): every card of the windows (NPCs, Outfits, NPC faces, Wild ideas, Tattoos, the NPCs’ tattoos, Hair colours) has its star; a press keeps it, the chip Favourites shows only it', [badW, seen]);
    // Favourites on the page: a button for each window with favourites, which opens it with only these; the row counts them too
    S.filt = 'fav'; S.q = ''; A.redraw(); await settle(); const ways = QA('#nlp-favwins button'), total = Number(txt(Q('#lkb-s-favs .lkb-n'))), opened = [];
    for (let i = 0; i < ways.length; i++) { S.filt = 'fav'; A.redraw(); await settle(); const b = QA('#nlp-favwins button')[i]; r.dispatch('click', b); await settle(); await settle(); await settle(); const L = QA('#nlw .nln-fav, #nlw .nlt-fav').map(x=>x.attrs['data-key']); opened.push(L.length === 1 && Object.values(KEPT).includes(L[0]) ? L[0] : L); if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }
    check(ways.length === 5 && opened.every(x=>typeof x === 'string') && new Set(opened).size === 5 && total === F().size, 'NPC Editor (star): Favourites on the page has a button for NPCs, Outfits, faces, ideas and the NPCs’ tattoos: each opens its window with only the favourites; its number counts them all', [ways.map(txt), opened, total, F().size]);
    // a second press takes each out again
    for (const [win, arg, , hearts] of WINS) { const key = KEPT[win + (arg ? ':' + arg : '')]; W.open(W._state.h || H(), win, arg); await settle(); await settle(); await settle(); const all = QA('[data-action="nlwNGroup"], [data-action="nlwNOGroup"], [data-action="nlwNFGroup"], [data-action="nlwNIGroup"], [data-action="nlwTZone"], [data-action="nlwTNFav"], [data-action="nlwTColG"]').find(b=>/^(?:|all)$/.test(b.attrs['data-id'])); if (all) { r.dispatch('click', all); await settle(); await settle(); } const b = QA('#nlw ' + hearts).find(x=>x.attrs['data-key'] === key); if (b) { r.dispatch('click', b); await settle(); } if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }
    await open('x:t-shirts'); r.dispatch('click', star7()); await settle();
    check(!F().size && !Q('#lkb-s-favs'), 'NPC Editor (star): a second press takes each of them out again; none left: the row Favourites goes', [...F()]);
    // what 2.3.1 kept (a tile of the wardrobe 'w:', a hairstyle 'bb:'): the same piece's card in the list, once
    const T0 = A.C(H(), 0).map.get(id1)?.t; F().add('lucia:w:' + (T0.k || T0.name)); F().add('lucia:bb:hair:a0000001'); F().add('lucia:bb:hair:0badc0de'); NP.reset(); A.redraw(); await settle();
    const moved = [...F()].sort();
    check(moved.length === 3 && moved.some(k=>k.startsWith('lucia:x:crewneck1_')) && moved.some(k=>k.startsWith('lucia:x:lob1_')) && moved.includes('lucia:bb:hair:0badc0de'), 'NPC Editor (star): favourites kept before the big list (a tile of clothes, a hairstyle) are the cards of the same pieces now; one it does not know stays kept', moved);
    for (const k of moved) F().delete(k); for (const k of kept0) F().add(k); A.keepFavs(); A.redraw(); await settle(); }

  // ---- 11. no copy button anywhere hands out a code of another tool: every copy action of the page and of its windows is pressed
  { const COPY = /^(?:lkbCopy\w*|lkbMineCode|lkbNpcCode|nlrCode|nllCopy\w*|nlwN[A-Z]?Code|nlwT\w*(?:Code|Copy)|shx(?:Copy\w*|Piece|Pieces|OcCopy))$/, pressed = [], c0 = clips.length;
    const pressAll = async where => { for (const b of QA('[data-action]').filter(x=>COPY.test(x.attrs['data-action'] || '') && !x.disabled)) { pressed.push(where + ':' + b.attrs['data-action']); r.dispatch('click', b); await settle(); } };
    for (const slot of ['x:t-shirts', 'x:gloves', 'x:shoes', 'x:necklaces']) { await open(slot); await pressAll(slot); }
    for (const name of ['npcs', 'outfits', 'ideas', 'tattoos', 'mylooks', 'checks', 'report']) /* (the tattoo window: nlwTCode) */ { W.open(W._state.h || H(), name, null); await settle(); await settle(); await pressAll(name); if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }
    const got = clips.slice(c0), theirs = got.filter(c=>THEIRS.test(c)), codes = got.filter(c=>!/\s/.test(c.trim()));
    check(pressed.length >= 5 && got.length >= 3 && !theirs.length && codes.every(c=>OURS.test(c.trim())), 'NPC Editor (rule 14): every copy button of the page and its windows hands out our own codes only, never a code of another tool',
      {pressed:pressed.length, copied:got.length, theirs, notOurs:codes.filter(c=>!OURS.test(c.trim())).slice(0, 4), actions:[...new Set(pressed.map(p=>p.split(':')[1]))]}); }
  console.log('PASS: NPC Editor (Trial): its files and words, no maker’s name, the rail is his list (his places and order, ours once, old keys open their place), a press lights exactly one card (off again, another of the slot takes its place, Brows two), versions and the code search, every word of the search, his six chips, no old shelf, the 18+ switch, every window, an NPC and an outfit put on, only our codes copied.');
};
