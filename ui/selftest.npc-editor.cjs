// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// 2026-12-24 Custom Build, the NPC Editor (Trial): the page tests of its new files (ui/npc-data.js, npc-windows.js, npc-editor.js, npc-places.js,
// npc-people.js, npc-look.js, npc-tools.js, npc-wardrobe.js and their words). ui/selftest.cjs calls them:
//   const npcEditorChecks = () => require('./selftest.npc-editor.cjs')({createHarness, check, Element, STUDIO_JS, ozServer});
// The page runs with the real transport (ozServer: every route answered here, never a network) and a small list of its own (FIX below: a few
// cards for each way g f p s c u, one 18+ card, a few NPCs, an outfit, faces, ideas), made from the demo's own tiles where a card must be one
// of ours. What is checked: the files and their words (ten languages, the same {marks}), no maker's name; the merge rule (a card of one of our
// tiles is that tile, not a second card; old slot keys open the new place); a press of each way and the exact LookBuilder.api.take() call it
// makes; a 'u' card only on the figure's list (look.raw), never in what Prepare sends; the 18+ switch (off at the start, asks, off again hides
// everything of it); every window opens and closes; an NPC press and an outfit press and their take() calls; no copy button hands out a code
// of another tool (the owner, 2026-12-24: "Only they can copy XO codes").
const fs = require('fs'), path = require('path');
module.exports = async function npcEditorChecks({createHarness, check, Element, STUDIO_JS, ozServer}) {
  const here = __dirname, flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim(), read = f => fs.readFileSync(path.join(here, f), 'utf8');
  const J = x => JSON.stringify(x), LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  const NPC = ['npc-data.js', 'npc-editor.locales.js', 'npc-windows.js', 'npc-places.locales.js', 'npc-places.js', 'npc-look.locales.js', 'npc-look.js', 'npc-people.locales.js', 'npc-people.js',
    'npc-tools.locales.js', 'npc-tools.js', 'npc-wardrobe.locales.js', 'npc-wardrobe.js', 'npc-editor.js'];
  const LOCALES = {'npc-editor.locales.js':'NPC_EDITOR_COPY', 'npc-places.locales.js':'NpcPlacesWords', 'npc-look.locales.js':'NPC_LOOK_COPY', 'npc-people.locales.js':'NPC_PEOPLE_COPY',
    'npc-tools.locales.js':'NPC_TOOLS_COPY', 'npc-wardrobe.locales.js':'NPC_WARDROBE_COPY', 'npc-parts.locales.js':'NPC_PARTS_COPY'};
  const MAKERS = /xeno|nothgm|whiteshark|loomirr|save ?garage|lottews/i, THEIRS = /(?<![A-Za-z0-9_])(?:SG[A-Z]{0,4}\d{1,3}-|AX(?:NPC|BODY)\d+-)/i, OURS = /^XO(?:\d|CAR\d|PARTS\d|FIT\d|BODY\d|NPC\d)+-[0-9A-Z]/;

  // ---- 1. the files: in index.html in their order, before app.js; our two lines on top; no network, no <img>, no web address; css loads nothing
  { const html = read('index.html'), at = f => html.indexOf(`<script defer src="${f}"></script>`), js = NPC.filter(f=>!f.includes('.locales.'));
    check(NPC.every(f=>at(f) > 0 && at(f) < at('app.js')) && NPC.every((f, i)=>!i || at(NPC[i - 1]) < at(f)) && at('look-builder.js') < at('npc-data.js') && at('studio.js') < at('npc-data.js'),
      'NPC Editor: index.html loads its 14 files in their order, after the Look builder and the studio, before app.js', NPC.filter(f=>at(f) < 0));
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
  const PLACES = [['x:faces-heads', 'head', 'Faces & heads'], ['x:hair', 'head', 'Hair'], ['x:t-shirts', 'tops', 'T-shirts'], ['x:bras', 'tops', 'Bras'], ['x:lingerie', 'tops', 'Lingerie'],
    ['x:pants', 'bottoms', 'Pants'], ['x:shoes', 'bottoms', 'Shoes'], ['x:necklaces', 'hands', 'Necklaces'], ['x:socks', 'bottoms', 'Socks']];
  const card = (i, place, name, body, flags, codes, model = '') => [i, place, name, name.toLowerCase(), model, body, flags, codes];
  const FIX = {cards:()=>[]};
  const ANY = {}, answer = {
    outfit_studio:b=>D0.SaveDemoOutfitStudio(b.who, true),
    all_parts:b=>({trial:true, places:PLACES, cards:FIX.cards(!!b.adult), adult:b.adult ? 1 : 0}),
    all_pics:()=>({gt:[], x:[]}), all_show:b=>({show:Object.fromEntries((b.ids || []).map(id=>[id, []]))}), all_find:()=>({npc:[], face:[], idea:[]}),
    all_people:b=>({trial:true, groups:['Named Characters', 'Ambient Crowd'], people:[[10001, 'Test Vicki', 'cs_test_vicki', 0, 0, 'vicki', 0, 6], [10005, 'Face Andrea', 'cs_face_andrea', 0, 0, 'andrea', 4, 5], [10002, 'Street Ann', 'a_f_y_street', 1, 0, '', 0, 4], [10003, 'Test Jay', 'cs_test_jay', 0, 1, '', 0, 5],
      ...(b.adult ? [[10004, 'Night Dancer', 'a_f_y_dancer', 1, 0, '', 1, 3]] : [])],
      faces:[[0, 'Test Vicki', 0, 'vicki', 0], [1, 'Street Ann', 0, '', 0]], ideas:[[0, 'Beach idea', 0, '', 0]], looks:1, adult:b.adult ? 1 : 0}),
    all_outfits:b=>({trial:true, total:b.who === 0 ? 1 : 0, groups:[['Named Characters', b.who === 0 ? 1 : 0]], rows:b.who === 0 ? [{id:7, name:'Beach set', group:'Named Characters', who:0, flags:0, n:2, go:2, near:0, show:[]}] : [], start:0}),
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
  FIX.cards = adult => [card(0, 2, 'Our tee', 'l', 0, [[id1, '', '', 'g', '']]), card(1, 2, 'Our tee blue', 'l', 0, [['cc000001', '', '', 's', id1]]), card(2, 3, 'Our bra', 'l', 0, [[id2, '', '', 'g', '']]),
    card(3, 8, 'Test socks', 'l', 0, [['aa000001', '', '', 'g', '']]), card(4, 0, 'Mandy face', 'l', 0, [['ab000001', '', '', 'f', 'mandy']]), card(5, 1, 'Bob hair', 'l', 0, [['bb000001', '', '', 'p', '']]),
    card(6, 5, 'Near pants', 'l', 0, [['cd000001', '', '', 's', 'dd000001']]), card(7, 6, 'Close shoes', 'l', 0, [['ce000001', '', '', 'c', SHOE[1].id]]), card(8, 7, 'Odd chain', 'l', 0, [['ff000001', '', '', 'u', '']], 'necklacemulti_fr1_009'),
    card(9, 2, 'Jason tee', 'j', 0, [['aa000101', '', '', 'g', '']]), ...(adult ? [card(10, 4, 'Lace set', 'l', 1, [['ad000001', '', '', 'u', '']])] : [])];
  Object.assign(ANY, {'0xAA000001':{items:[{id:'aa000001', way:'shop', state:BASE, name:'Test socks'}]}, '0xBB000001':{parts:[{rows:[{kind:'hair', who:0, how:'bb', id:'b-hair-12345678', name:'Bob 1'}]}]},
    '0xDD000001':{items:[{id:'dd000001', way:'shop', state:BASE, name:'Near pants real'}]}, 'XO1-L-ZZZZ-ZZZZ-ZZZ':{items:[], unknown:['XO1-L-ZZZZ-ZZZZ-ZZZ']}});   // (the engine: a code it does not know)
  r.sandbox.NpcData.reset(); r.click('#cs-who-1'); await settle(); r.click('#cs-who-0'); await settle(); await settle();   // (the list asked again, with FIX's cards)
  const D = r.sandbox.NpcData, P = () => D.parts(H()), rail = () => A.slots(H(), 0).filter(s=>!s.hide).map(s=>s.key);   // (the places of the rail: its groups fold, only the open one shows its rows)
  check(T1 && T2 && SHOE && SHOE2 && P()?.cards.length === 10 && Q('#nlf-row2') && Q('#nlf-tabs') && rail().includes('x:t-shirts'), 'NPC Editor (FIX): the page reads the big list of this test and draws its frame, rows and places', [P()?.cards.length, rail().slice(0, 8)]);

  // ---- 4. the 18+ switch is off at the start: asked without it, its place and card are not there
  { const b = Q('#nlf-18'), a = sent.filter(x=>x.route === 'all_parts');
    check(D.adult() === false && b && b.attrs['aria-checked'] === 'false' && a.length >= 1 && a.every(x=>x.body.adult === false) && !rail().includes('x:lingerie') && !P().cards.some(c=>c.flags & 1),
      'NPC Editor (18+): off at the start: the switch says so, the lists are asked without it, its place and its cards are not on the page', a.map(x=>J(x.body))); }

  // ---- 5. the merge: a card of one of our tiles (by its code or its 's' ref) is that tile, no second card; the old slot keys open the new place
  { const s = A.slots(H(), 0), tee = s.find(x=>x.key === 'x:t-shirts'), list = tee ? A.cards(H(), 0, tee) : [], his = list.filter(c=>c.x), mine = list.filter(c=>c.v?.id === id1 || c.t === T1);
    const num = k => String(r.sandbox.NpcPlaces.count(A, H(), 0, A.slots(H(), 0).find(x=>x.key === k)));
    check(tee && !his.some(c=>[0, 1].includes(c.x.i)) && mine.length === 1 && list.length === tilesOf('w:tops:').length && num('x:t-shirts') === String(tilesOf('w:tops:').length) && !s.some(x=>x.key === 'w:tops:') && !s.some(x=>x.key === 'w:under:bras'),
      'NPC Editor (merge): a card that is one of our tiles (by its code, or the ref of an "s" card) is that very tile: it does not appear twice, and the place counts each once', [list.length, tilesOf('w:tops:').length, num('x:t-shirts'), his.map(c=>c.x.i)]);
    const went = []; for (const [k, to] of [['w:tops:', 'x:t-shirts'], ['w:under:bras', 'x:bras']]) { S.slot = k; A.redraw(); await settle(); went.push([k, S.slot, to]); }
    check(went.every(([, a, b])=>a === b) && Q('.nlp-row[data-slot="x:bras"]')?.attrs['aria-current'] === 'true', 'NPC Editor (merge): an old slot key (w:tops:, w:under:bras) opens its new place', went); }

  // ---- 5b. 2026-12-24 (the lead, 2:05 AM): the column of places: one group open at a time, a press on a group's heading opens it and closes the other;
  // the open section's own search: nothing found says so with "Search everywhere"; a whole code nobody knows gives apCheck's words in red
  { const groups = () => QA('.nlp-group'), open = () => groups().filter(g=>!/\bshut\b/.test(g.attrs.class || '')).map(g=>g.attrs.id);
    const o0 = open(), heads = QA('.nlp-ghb'), other = heads.find(b=>!o0.includes('nlp-g-' + b.attrs['data-g']));
    if (other) { r.dispatch('click', other); await settle(); }
    const o1 = open();
    check(groups().length >= 4 && o0.length <= 1 && other && o1.length === 1 && o1[0] === 'nlp-g-' + other.attrs['data-g'],
      'NPC Editor (places): one group of places is open at a time; a press on a closed group’s heading opens it and closes the other', [o0, o1]);
    S.slot = 'x:t-shirts'; S.q = ''; A.redraw(); await settle();
    const box = Q('#lkb-in'); if (box) { box.value = 'zzqqxxnothing'; r.dispatch('input', box); await settle(); }
    const none = Q('#lkb-innone');
    check(box && none && txt(none).includes(r.sandbox.UI_COPY.en.nlpInNone.replace('{place}', 'T-shirts').replace('{q}', 'zzqqxxnothing')) && Q('#lkb-inall')?.attrs['data-action'] === 'lkbInAll' && Q('#lkb-inx') && !('hidden' in Q('#lkb-inx').attrs),
      'NPC Editor (search in the open place): nothing found says so, with “Search everywhere” and the clear button', txt(none));
    if (box) { const b2 = Q('#lkb-in'); b2.value = 'XO1-L-ZZZZ-ZZZZ-ZZZ'; r.dispatch('input', b2); await settle(); await settle(); await settle(); }
    const bad = (Q('#lkb-innone')?.children || []).find(x=>x.tagName === 'P' && /\bbad\b/.test(x.attrs.class || ''));
    check(bad && txt(bad) === r.sandbox.UI_COPY.en.apCheck && !Q('#lkb-input'), 'NPC Editor (search in the open place): a whole code nobody knows says so in red (apCheck), and offers no Put it on', txt(Q('#lkb-innone')));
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
    check(put && J(calls.slice(n0)) === J([[0, 'person', {look:'vicki', name:'Test Vicki', rows}]]) && !W.isOpen() && sent.some(x=>x.route === 'all_pick' && x.body.kind === 'npc' && x.body.id === 10001),
      'NPC Editor (NPCs): pressing an NPC asks for its pieces (all_pick), then puts the whole person on: take(person, {look, name, rows}); the window closes', calls.slice(n0));
    const n1 = calls.length; r.click('#nlf-npcs'); await settle(); await settle();
    const face = QA('[data-action="nlwNFace"]').find(b=>b.attrs['data-key'] === 'n10005');
    if (face) { r.dispatch('click', face); await settle(); await settle(); }   // (an NPC of whom only the face goes on: flags 4)
    check(face && J(calls.slice(n1)) === J([[0, 'person', {look:'andrea', name:'Face Andrea', take:['face']}]]) && !W.isOpen(), 'NPC Editor (NPCs): Face only (an NPC of whom only the face goes on): take(person, {look, name, take: [face]})', calls.slice(n1));
    const n2 = calls.length; r.click('#nlf-outfits'); await settle(); await settle();
    const op = QA('[data-action="nlwNOPut"]').find(b=>b.attrs['data-id'] === '7'); if (op) { r.dispatch('click', op); await settle(); await settle(); }
    check(op && J(calls.slice(n2)) === J([[0, 'clothes', {rows, name:'Beach set'}]]) && sent.some(x=>x.route === 'npc_card' && J(x.body.kits) === J(rows.map(x=>[x.id, x.state]))),
      'NPC Editor (Outfits): pressing an outfit puts its clothes on, face and hair stay: take(clothes, {rows, name})', calls.slice(n2));
    if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }

  // ---- 7. a press of each way, and the exact take() call it makes (the one way of BUILD-DESIGN section 4)
  const open = async slot => { S.q = ''; S.filt = 'all'; S.slot = slot; A.redraw(); await settle(); };
  const pressCard = async (slot, i) => {
    await open(slot); let b = QA('[data-action="nlpPress"]').find(x=>x.attrs['data-i'] === String(i));
    if (!b && Q('#nlp-ufh') && Q('#nlp-ufh').attrs['aria-expanded'] === 'false') { r.click('#nlp-ufh'); await settle(); b = QA('[data-action="nlpPress"]').find(x=>x.attrs['data-i'] === String(i)); }
    const n0 = calls.length; if (b) { r.dispatch('click', b); await settle(); await settle(); } return {b:!!b, got:calls.slice(n0)}; };
  { const ways = {}, sentAny = () => sent.filter(x=>x.route === 'any_piece' && /^0x/.test(x.body.text)).map(x=>x.body.text);
    ways.g = await pressCard('x:socks', 3); ways.f = await pressCard('x:faces-heads', 4); ways.p = await pressCard('hair', 5); ways.s = await pressCard('x:pants', 6);
    const c0 = calls.length; ways.c = await pressCard('x:shoes', 7); const msgC = String(S.msg?.text || '');
    const raw0 = J(S.look[0].raw || []); ways.u = await pressCard('x:necklaces', 8);
    const want = {g:[[0, 'piece', {id:'aa000001', state:BASE, name:'Test socks'}]], f:[[0, 'person', {look:'mandy', take:['face'], name:'Mandy face'}]],
      p:[[0, 'parts', {rows:[{kind:'hair', who:0, how:'bb', id:'b-hair-12345678', name:'Bob 1', from:[], more:0, look:'', shape:null, n:0, whole:false, what:'', part:''}]}]],
      s:[[0, 'piece', {id:'dd000001', state:BASE, name:'Near pants real'}]], c:[[0, 'piece', {id:SHOE[1].id, state:SHOE[1].state || BASE, name:'Close shoes'}]], u:[]};
    for (const k of 'gfpsc') check(ways[k].b && J(ways[k].got) === J(want[k]), `NPC Editor (press, way ${k}): the card's press makes exactly this take() call: ${J(want[k]).slice(0, 160)}`, ways[k]);
    check(J(sentAny()) === J(['0xAA000001', '0xBB000001', '0xDD000001']) && sent.filter(x=>x.route === 'any_piece' && /^0x/.test(x.body.text)).every(x=>x.body.who === 0 && x.body.limit === 4),
      'NPC Editor (press): g, p and s ask the engine what the code is here (any_piece, the tested way of a pasted code); f and a c of our shelf ask nothing', sentAny());
    check(calls.length > c0 && msgC === r.sandbox.NpcPlacesWords.en.closest.replace('{name}', A.full?.(A.about(H(), 0, SHOE[1].id)) || A.about(H(), 0, SHOE[1].id)?.name),
      'NPC Editor (press, way c): the closest piece goes on, and one line says so ("This exact one can’t show in the game yet ...")', msgC);
    check(ways.u.b && !ways.u.got.length && J(S.look[0].raw) === J([...JSON.parse(raw0), ['ff000001', BASE, 'Odd chain', 'x:necklaces', 'necklacemulti_fr1_009']]),
      'NPC Editor (press, way u): "Not checked yet" makes no take() call: the piece goes into the draft as look.raw [id, state, name, place, model]', [ways.u.got, S.look[0].raw]); }

  // ---- 8. a 'u' piece is only on the figure's list (look.raw), never in what is worn or in what Prepare sends
  { const worn = A.worn(H(), 0).all.map(x=>x.id), raws = A.rawList(H(), 0).map(x=>x.id);
    await real.api.take(H(), 0, 'piece', {id:SHOE2[1].id, state:SHOE2[1].state || BASE}); await real.settle(); await settle(); await settle();   // (the pick goes into the changes a moment later: here by hand)
    const p = {body:await t.prepare()}, body = J(p.body || {});
    check(raws.includes('ff000001') && !worn.includes('ff000001') && p && body.includes(SHOE2[1].id) && !/ff000001/i.test(body) && !sent.some(x=>x.route !== 'any_piece' && /ff000001/i.test(J(x.body))),
      'NPC Editor (u): the piece "Not checked yet" stands in the look (rawList) but is not worn, and nothing sent holds it: Prepare sends the real pieces only', [raws, body.slice(0, 200)]);
    await settle(); r.click('#cat-lookbuilder'); await settle(); }

  // ---- 9. the 18+ switch: asks first; on, its place and card are there; off again, everything of it is gone (also from the draft's list)
  { const n0 = asks.length; r.click('#nlf-18'); await settle(); await settle();
    const on = D.adult() === true, a = sent.filter(x=>x.route === 'all_parts').at(-1)?.body;
    check(asks.length === n0 + 1 && asks.at(-1) === EN.nl18Ask && on && a?.adult === true && Q('#nlf-18')?.attrs['aria-checked'] === 'true' && rail().includes('x:lingerie') && P().cards.some(c=>c.i === 10),
      'NPC Editor (18+): the switch asks first (Are you 18 or older?); yes turns it on: the lists are asked with it, its place is there', [asks.slice(n0), a]);
    const pr = await pressCard('x:lingerie', 10), inRaw = (S.look[0].raw || []).some(x=>x[0] === 'ad000001') && A.rawList(H(), 0).some(x=>x.id === 'ad000001');
    r.click('#nlf-18'); await settle(); await settle();
    const lookText = txt(Q('#lkb-app')) + txt(Q('#sto-app'));
    const col = txt(Q('#lkb-picks')) + txt(Q('.lkb-build')), line = txt(Q('#lkb-msg'));
    check(pr.b && inRaw && D.adult() === false && asks.length === n0 + 1 && Q('#nlf-18')?.attrs['aria-checked'] === 'false' && !rail().includes('x:lingerie') && !P()?.cards?.some(c=>c.flags & 1) && !A.rawList(H(), 0).some(x=>x.id === 'ad000001'),
      'NPC Editor (18+): off again (no question): its place, its cards and its piece in the draft’s list (rawList) are gone', [pr.b, inRaw, rail().includes('x:lingerie')]);
    check(!col.includes('Lace set'), 'NPC Editor (18+): off again: “Your look” no longer shows the 18+ piece of the draft', col.slice(0, 300));
    check(!line.includes('Lace set') && !lookText.includes('Lace set'), 'NPC Editor (18+): off again: no line of the page names the 18+ piece any more', line); }

  // ---- 10. every window opens and closes
  { const bad = [], keyLike = /^(?:nl[a-z]{0,2}[A-Z]\w*|undefined|null|)$/;
    const BTN = {npcs:'#nlf-npcs', outfits:'#nlf-outfits', ideas:'#nlf-ideas', tattoos:'#nlf-tattoos', code:'#nlf-code', xml:'#nlf-xml', mylooks:'#nlf-mine', help:'#nlf-help', report:'#nlf-report'};
    for (const name of ['npcs', 'outfits', 'ideas', 'tattoos', 'colours', 'compare', 'checks', 'code', 'xml', 'mylooks', 'help', 'report', 'chrome']) {
      if (BTN[name] && Q(BTN[name])) r.click(BTN[name]); else W.open(W._state.h || H(), name, name === 'compare' ? {id:SHOE[1].id, state:SHOE[1].state, card:null} : null);
      await settle();
      const title = txt(Q('#nlw-h'));
      if (!isWin(name) || keyLike.test(title) || /undefined|NaN|\{\w+\}/.test(txt(Q('#nlw')))) { bad.push(name + ' open: ' + title); continue; }
      r.click('#nlw-x'); await settle();
      if (Q('#nlw') || W.isOpen()) bad.push(name + ' close');
    }
    check(!bad.length, 'NPC Editor: every window (npcs, outfits, ideas, tattoos, colours, compare, checks, code, xml, mylooks, help, report, chrome) opens with its title in words and closes with its ×', bad); }

  // ---- 11. no copy button anywhere hands out a code of another tool: every copy action of the page and of its windows is pressed
  { const COPY = /^(?:lkbCopy\w*|lkbMineCode|lkbNpcCode|nlrCode|nllCopy\w*|nlwN[A-Z]?Code|nlwT\w*(?:Code|Copy)|shx(?:Copy\w*|Piece|Pieces|OcCopy))$/, pressed = [], c0 = clips.length;
    const pressAll = async where => { for (const b of QA('[data-action]').filter(x=>COPY.test(x.attrs['data-action'] || '') && !x.disabled)) { pressed.push(where + ':' + b.attrs['data-action']); r.dispatch('click', b); await settle(); } };
    for (const slot of ['x:t-shirts', 'x:socks', 'x:shoes', 'x:necklaces']) { await open(slot); await pressAll(slot); }
    for (const name of ['npcs', 'outfits', 'ideas', 'tattoos', 'mylooks', 'checks', 'report']) /* (the tattoo window: nlwTCode) */ { W.open(W._state.h || H(), name, null); await settle(); await settle(); await pressAll(name); if (W.isOpen()) { r.click('#nlw-x'); await settle(); } }
    const got = clips.slice(c0), theirs = got.filter(c=>THEIRS.test(c)), codes = got.filter(c=>!/\s/.test(c.trim()));
    check(pressed.length >= 5 && got.length >= 3 && !theirs.length && codes.every(c=>OURS.test(c.trim())), 'NPC Editor (rule 14): every copy button of the page and its windows hands out our own codes only, never a code of another tool',
      {pressed:pressed.length, copied:got.length, theirs, notOurs:codes.filter(c=>!OURS.test(c.trim())).slice(0, 4), actions:[...new Set(pressed.map(p=>p.split(':')[1]))]}); }
  console.log('PASS: NPC Editor (Trial): its files and words, no maker’s name, the merge of the big list with our tiles, a press of each way (g f p s c u) and its take(), "Not checked yet" never sent, the 18+ switch, every window, an NPC and an outfit put on, only our codes copied.');
};
