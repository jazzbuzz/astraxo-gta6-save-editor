// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-22 The smart Review (ui/prep-check.js, its hooks in ui/app.js): its own checks. ui/selftest.cjs calls them with its
// harness: const prepCheckChecks = () => require('./selftest.prep-check.cjs')({createHarness, check});
// What is checked: every kind of block (each with its words and buttons), 44 changes with 1, 2 and 5 broken (the title, the broken
// rows first, the groups, the x of a row, Leave these out and prepare the rest), the engine's check before Prepare (a refusal with
// and without the new fields, a missing route, an old answer, one question at a time, the wait of 1.5 s), a refused Prepare job (its
// error page names the item; back in the editor the row is red), both characters, the ten languages, every engine code that
// Prepare can answer has words, and the demo (?mock=1&review=1) asks nothing
const fs = require('fs'), path = require('path');
module.exports = async function prepCheckChecks({createHarness, check}) {
  const here = __dirname, flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 12) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const J = x => JSON.parse(JSON.stringify(x)), fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k)=>v[k] ?? m);
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];

  // ---- 1. the words: every pc* key in ten languages, with the same {marks}, translated; the file loads before prep-check.js and app.js
  { const h = createHarness(true), U = h.sandbox.UI_COPY, keys = Object.keys(U.en).filter(k=>/^pc[A-Z_]/.test(k)), marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
    const bad = LANGS.flatMap(l=>keys.filter(k=>typeof U[l][k] !== 'string' || !U[l][k].trim() || marks(U[l][k]) !== marks(U.en[k]) || (l !== 'en' && U[l][k] === U.en[k] && !/^\{?\w*\}?$/.test(U.en[k]))).map(k=>l + ':' + k));
    const html = fs.readFileSync(path.join(here, 'index.html'), 'utf8'), at = f => html.indexOf(`src="${f}"`);
    check(keys.length >= 30 && !bad.length && at('prep-check.locales.js') > at('locales.js') && at('prep-check.js') > at('prep-check.locales.js') && at('app.js') > at('prep-check.js'),
      'Smart Review: its ' + keys.length + ' words in all ten languages, the same {marks}, translated; loaded before app.js: ' + bad.join(' '));
    const css = fs.readFileSync(path.join(here, 'prep-check.css'), 'utf8'), js = fs.readFileSync(path.join(here, 'prep-check.js'), 'utf8');
    check(html.includes('href="prep-check.css"') && !/http|@import|url\(/i.test(css) && !/<img\b/i.test(js) && !/\bsetTimeout\b/.test(fs.readFileSync(path.join(here, 'app.js'), 'utf8').replace(/setTimeout/, '')),
      'Smart Review: its styles are linked and fetch nothing; no <img>; its timer is its own (app.js keeps its one setTimeout)'); }

  // ---- 2. every refusal the engine can give for Prepare has words in all ten languages, never the bare "internal error"
  // (the codes: Fail('...') in app.py's Prepare path, 'save_' + each SaveError of engine/*.py, 'save_playas_' + PlayAsError, 'trophy_' + TrophyError)
  { const eng = path.join(here, '..', 'engine'), app = fs.readFileSync(path.join(eng, 'app.py'), 'utf8'), codes = new Set();
    const PATH = /^(job_patch|_patch_one|check_changes|need_new_download|_list_then_editor|_list_and_editor|_oe_\w+|_\w+_apply|_look_hold|_look_keep|_legs_\w+|_list_tattoos_\w+|_check_size|_npc\w*|_prepare_\w+|prepare_check\w*)$/;
    for (const d of app.split(/\n(?=def )/)) { const m = /^def (\w+)/.exec(d); if (m && PATH.test(m[1])) for (const x of d.matchAll(/\bFail\(\s*['"]([a-z0-9_]+)['"]\s*[,)]/g)) codes.add(x[1]); }
    for (const f of fs.readdirSync(eng).filter(f=>f.endsWith('.py') && !f.startsWith('test_'))) for (const x of fs.readFileSync(path.join(eng, f), 'utf8').matchAll(/\b(SaveError|PlayAsError|TrophyError)\(\s*['"]([a-z0-9_]+)['"]/g))
      if (!/^xbox_/.test(x[2])) codes.add(x[1] === 'PlayAsError' ? 'save_playas_' + x[2] : x[1] === 'TrophyError' ? 'trophy_' + x[2] : 'save_' + x[2]);
    // every word file the page loads (index.html), as the page has them: some refusals have their words in a feature's own file
    const words = [...fs.readFileSync(path.join(here, 'index.html'), 'utf8').matchAll(/src="([\w.-]+\.locales\.js)"/g)].map(m=>m[1]);
    const h = createHarness(true, new Map(), false, '', false, [], words); await settle(4); const P = h.sandbox.PrepCheck.it, gaps = [];
    for (const l of LANGS) { h.language(l); const E = h.sandbox.UI_COPY[l].errors;
      for (const c of codes) { const s = P.whyOf({code:c, detail:'', raw:{code:c, detail:''}}); if (!s || /undefined/.test(s) || (c !== 'internal' && s === E.internal)) gaps.push(l + ':' + c); } }
    check(codes.size > 60 && codes.has('npcwear_refused') && codes.has('npcdress_refused') && codes.has('save_playas_unknown') && !gaps.length, `Smart Review: all ${codes.size} codes the engine can answer for Prepare have words in ten languages: ${gaps.slice(0, 20).join(' ')}`); }

  // ---- 3. each block, its words and its buttons (the factory with a host of its own: every kind can be made exactly)
  { const h = createHarness(true); await settle(4);
    const T = h.sandbox.UI_COPY.en, esc = v => String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const did = [], base = {t:k=>T[k], tv:(k, v)=>fill(T[k], v || {}), esc, icon:n=>`<svg class="ico" data-i="${n}"></svg>`, who:['Lucia', 'Jason'], MOCK:false,
      button:(label, action, style = '', off = false, extra = '')=>`<button type="button" class="btn ${style}" data-action="${action}" ${off ? 'disabled' : ''} ${extra}>${esc(label)}</button>`,
      blocked:()=>false, lib:()=>false, slot:()=>'s1', offline:()=>false, upOld:()=>false, studio:()=>null, twins:()=>[], wrong:()=>[], nothing:()=>false, phone:()=>'', plate:()=>null, job:()=>null,
      body:()=>({slot:'s1'}), sig:()=>'{"slot":"s1"}', ask:async()=>({ok:true}), errorText:e=>'ERR ' + e.code, item:()=>null, refOf:()=>'', pic:(k, n, id)=>`<svg class="pic" data-id="${id}"></svg>`,
      drop:r=>did.push(['drop', r]), pieceOff:(...a)=>did.push(['off', ...a]), keepOnly:(...a)=>did.push(['keep', ...a]), show:x=>did.push(['show', x.kind]), after:()=>did.push(['after']), refresh:()=>{}, patch:()=>did.push(['patch']), toEdit:()=>{}};
    const make = over => h.sandbox.PrepCheck({...base, ...over}), parse = html => { h.root.innerHTML = `<details id="review" open><ul id="review-list">${html}</ul></details>`; return h.root; };
    const fake = (dataset) => ({dataset});
    // upOld: the bar's line and its download button, as before
    { const P = make({upOld:()=>true}); check(P.stops().length === 1 && P.bar().includes(T.upWhy) && /data-action="cmDownload"[^>]*data-to="edit"/.test(P.bar()) && P.cover().includes('prep-cover'), 'Smart Review: after an Upload the bar says why, with Get your newest saves; Prepare stays pressable as "not ready"'); }
    // the Outfit editor: each piece by name, picture, place, reason; Fix it, Take this piece off
    { const P = make({studio:()=>({blocked:()=>[{who:1, slot:'a1205245', name:'Place 2', bad:[{id:'11111111', code:'story_garment', name:'Black cap'}, {id:null, code:'', text:'Nope'}]}], busy:()=>false})});
      const root = parse(P.list('')), rows = root.querySelectorAll('.rev-bad'), say = deep(rows[0]);
      check(rows.length === 2 && say.includes('Black cap') && say.includes('Jason · Place 2') && say.includes(fill(T.ostWhy_story_garment, {who:'Jason'})) && rows[0].querySelector('[data-action="oeFix"][data-who="1"][data-slot="a1205245"]') && rows[0].querySelector('.pic[data-id="11111111"]')
        && deep(rows[1]).includes('Nope') && P.bar() === `<svg class="ico" data-i="alert"></svg><span>${esc(fill(T.ozFixWhy, {who:'Jason', place:'Place 2'}))}</span>` + base.button(T.ozFix, 'oeFix', 'row-btn', false, 'data-who="1" data-slot="a1205245"'),
        'Smart Review: an outfit that can\'t be saved names each piece (picture, name, Jason · Place 2, the reason) with Fix it; the bar line stays as before', deep(root));
      did.length = 0; const off = rows[0].querySelector('[data-action="revFix"][data-i="1"]'); P.click('revFix', off);
      check(JSON.stringify(did) === JSON.stringify([['off', 1, 'a1205245', '11111111'], ['after']]), 'Smart Review: "Take this piece off" takes only that piece out of that outfit', JSON.stringify(did)); }
    // a check still runs: "Checking your clothes…", the press over Prepare says so too
    { const P = make({studio:()=>({blocked:()=>[], busy:()=>true})});
      check(P.stops().length === 1 && P.bar().includes(T.pcChecking) && /class="prep-cover wait"/.test(P.cover()) && P.cover().includes(`aria-label="${esc(T.pcChecking)}"`) && deep(parse(P.list(''))).includes(T.pcChecking), 'Smart Review: while a check runs, the bar, the Review and the press over Prepare say "Checking your clothes…"'); }
    // 2026-12-28 the box "Modded pieces" (ui/npc-look.js): the count of this very edit, while the engine still looks, a refused edit, another save, no edit at all
    { let k = 'a', slot = 's1', none = false, ans = {ok:true, places:[{inv:0, max:20, used:3}, {inv:1, max:18, used:5}]};
      const body = () => ({slot, k}), P = make({body, sig:()=>JSON.stringify(body()), slot:()=>slot, nothing:()=>none, ask:async()=>ans, placeName:k=>k === 'x:hats' ? 'Hats' : ''}), at = n => { const x = P.placesNow(n); return x && [x.row?.used ?? null, x.now]; }, say = [];
      say.push(at(1)); await P.press(); say.push(at(0), at(1)); k = 'b'; say.push(at(1)); ans = {ok:false, code:'npcwear_refused', who:'lucia', detail:''}; await P.press(); say.push(at(1));
      ans = {ok:true}; k = 'c'; await P.press(); say.push(at(1)); ans = {ok:true, places:[{inv:1, max:18, used:9}]}; k = 'd'; await P.press(); say.push(at(1)); slot = 's2'; say.push(at(1)); none = true; say.push(at(1));
      check(JSON.stringify(say) === JSON.stringify([[null, false], [3, true], [5, true], [5, false], [5, null], [null, true], [9, true], [null, false], null]), 'Smart Review: the room for modded pieces is the one of this edit; it says when the engine still looks, a refused edit keeps the last one, another save or no edit has none: ' + JSON.stringify(say));
      check(P.nameOf({role:'teeth'}) === T.pcLateTeeth && P.nameOf({place:'x:hats', name:'cap 3'}) === 'Hats' && P.nameOf({}) === T.pcLateClothes, 'Smart Review: a piece in plain words'); }
    // doubles: the same piece twice, two pieces for one place; Keep one / Keep this one
    { const P = make({twins:()=>[{who:0, slot:'bbbbbbbb', place:'Place 1', twice:true, a:{id:'22222222', name:'Gas mask'}}, {who:0, slot:'bbbbbbbb', place:'Place 1', a:{id:'33333333', name:'Black cap'}, b:{id:'44444444', name:'Gas mask'}}]});
      const root = parse(P.list('')), say = deep(root);
      check(P.stops().length === 2 && say.includes(fill(T.pcWhyTwice, {name:'Gas mask'})) && say.includes(fill(T.pcWhySame, {a:'Black cap', b:'Gas mask'})) && say.includes(fill(T.pcKeep, {name:'Black cap'})) && say.includes(fill(T.pcKeep, {name:'Gas mask'})),
        'Smart Review: the same piece twice and "Two pieces want the same place: Black cap and Gas mask. Keep one." with a Keep button for each', say);
      did.length = 0; P.click('revFix', fake({k:'same:0:bbbbbbbb:33333333:44444444', i:'1'})); P.click('revFix', fake({k:'twice:0:bbbbbbbb:22222222', i:'0'}));
      check(JSON.stringify(did) === JSON.stringify([['keep', 0, 'bbbbbbbb', '44444444', '33333333'], ['after'], ['keep', 0, 'bbbbbbbb', '22222222', '22222222'], ['after']]), 'Smart Review: Keep Gas mask takes the Black cap out; Keep one leaves one Gas mask', JSON.stringify(did)); }
    // the phone list and a plate: their own words, Show me
    { const P = make({phone:()=>'Your picks go past the room by 1.'}), Q = make({plate:()=>({key:'k1', car:'Pegassi Toros', plate:'HRP RB9', other:'Banshee'})});
      check(P.stops()[0].text === 'Your picks go past the room by 1.' && Q.stops()[0].text === fill(T.stPlateClash, {key:'k1', car:'Pegassi Toros', plate:'HRP RB9', other:'Banshee'}) && deep(parse(Q.list(''))).includes('Pegassi Toros'), 'Smart Review: a full phone list and a taken plate are rows with their words and Show me'); }
    // a wrong number: the row stays, with its name, where it is, the most it can be; Show me, Undo this number
    { const P = make({wrong:()=>[{key:'skill:0:3', name:'Stamina', who:0, max:'100', where:'Skills'}]}), root = parse(P.list('')), say = deep(root);
      check(say.includes('Stamina') && say.includes('Lucia · Skills') && say.includes(fill(T.pcWhyValue, {max:'100'})) && say.includes(T.pcShow) && say.includes(T.pcUndo), 'Smart Review: a wrong number stays in the Review, red, with its name, place and what to type', say); }
    // nothing changed: Prepare is off (nothing to fix: no red row, no press over it)
    { const P = make({nothing:()=>true}); check(P.stops().length === 1 && /class="prep-cover idle"/.test(P.cover()) && P.cover().includes(esc(T.pcNothing)) && !P.list('') && !P.sum(0), 'Smart Review: with nothing changed Prepare is off and says why in words (2026-12-23 round 4, the owner), but no red row, no "not ready" count'); }
    // 2026-12-23 round 4 (the owner: a grey button says what is wrong): busy or no connection: Prepare's line and a line in the Review say which
    { const B = make({blocked:()=>true, offline:()=>false, running:()=>true}), O = make({blocked:()=>true, offline:()=>true}), li = '<li data-grp="lucia">x</li>';
      check(/prep-cover idle/.test(B.cover()) && B.cover().includes(esc(T.pcBusy)) && O.cover().includes(esc(T.pcOffline)) && B.list(B.tag('row:a', 'lucia', li)).includes(esc(T.pcBusy))
        && O.list(O.tag('row:a', 'lucia', li)).includes(esc(T.pcOffline)) && !make({}).list(li).includes('rev-off') && !make({blocked:()=>true, offline:()=>false, running:()=>false}).cover(),
        'Smart Review: Prepare off while the editor is busy (a job) or can\'t be reached says so under it and in the Review, in plain words; a short request of the page draws no line'); }
    // what counts as a refusal, and how one is read from the detail when the fields are missing
    { const P = make({});
      const n1 = P.norm({code:'outfit_refused', detail:'Outfit editor (outfit lucia:a1205245, hidden_place): Piece 0DE52704 is not shown.'});
      const n2 = P.norm({code:'npcdress_refused', detail:'Wear now over a look (hides_outfit): Jason: the outfit disappears (piece 1a2b3c4d).'});
      const n3 = P.norm({code:'save_playas_unknown', detail:'', who:'jason'}), n4 = P.norm({code:'npcwear_refused', detail:'NPC clothes: no free place (c3eec7e4).', who:'lucia', kind:'npcwear', piece:'C3EEC7E4', why:'no_cache_room'});
      check(['not_found', 'request_failed', 'busy', 'internal', 'key_rejected'].every(c=>!P.refusal({code:c, detail:''})) && ['outfit_refused', 'npcwear_refused', 'npcdress_refused', 'save_playas_unknown', 'save_plate_taken'].every(c=>P.refusal({code:c})) && P.refusal({code:'x', who:'lucia'})
        && n1.kind === 'outfit' && n1.who === 0 && n1.slot === 'a1205245' && n1.piece === '0de52704' && n1.why === 'hidden_place' && n2.kind === 'dress' && n2.who === 1 && n2.piece === '1a2b3c4d' && n2.why === 'hides_outfit'
        && n3.kind === 'look' && n3.who === 1 && n4.piece === 'c3eec7e4' && n4.why === 'no_cache_room' && P.whyOf({...n4, raw:{}}) === T.nwWhyRoom && P.whyOf({...n1, raw:{}}) === T.ostWhy_hidden_place,
        'Smart Review: a refusal names its character, part, place, piece and reason from the fields, else from the detail; a lost connection or a busy engine is no refusal', JSON.stringify([n1, n2, n3])); }
    // the engine's check: a refusal with the new fields is the row (its item, Remove, Try again); nothing is sent; Try again clears it
    { let ans = {ok:false, code:'npcwear_refused', who:'jason', kind:'npcwear', piece:'c3eec7e4', why:'no_cache_room', detail:''}; const asked = [];
      const P = make({ask:async b=>{ asked.push(b); return ans; }, item:x=>({name:'Chrome Hearts jeans', pic:'<svg class="pic"></svg>', place:''}), refOf:x=>`nwk:${x.who}:${x.piece}`});
      h.root.innerHTML = '<details id="review"><ul id="review-list"></ul></details>';
      const go = await P.press(), root = parse(P.list('')), row = root.querySelector('.rev-bad'), say = deep(row);
      check(!go && asked.length === 1 && P.stops().length === 1 && say.includes('Chrome Hearts jeans') && say.includes('Jason') && say.includes(T.nwWhyRoom) && row.querySelector('[data-i="1"]') && deep(row).includes(T.pcRemove) && deep(row).includes(T.pcRetry),
        'Smart Review: the engine\'s check refuses: Prepare does not go on, the row names the piece, Jason and why, with Show me, Remove, Try again', say);
      did.length = 0; P.click('revFix', row.querySelector('[data-i="1"]')); check(JSON.stringify(did) === JSON.stringify([['drop', 'nwk:1:c3eec7e4'], ['after']]) && !P.stops().length, 'Smart Review: its Remove takes out only that piece of NPC clothes, and the row goes');
      ans = {ok:true}; check(await P.press() && asked.length === 2 && await P.press() && asked.length === 2, 'Smart Review: a yes of the engine lets Prepare go on; the same edit is not asked twice'); }
    // without the new fields, from the error's words; a missing route (404) or a lost engine never stops a good Prepare
    { let thrown = {code:'outfit_refused', detail:'Outfit editor (outfit lucia:a1205245, hidden_place): Piece 0de52704 is not shown.'};
      const P = make({ask:async()=>{ throw thrown; }, item:x=>({name:'Zip hoodie', pic:'', place:'Place 3'}), refOf:x=>`oe:${x.who}:${x.slot}`});
      const go = await P.press(), say = deep(parse(P.list('')));
      check(!go && say.includes('Zip hoodie') && say.includes('Lucia · Place 3') && say.includes(T.ostWhy_hidden_place), 'Smart Review: an old engine\'s refusal (no fields): the place and the piece come from its words', say);
      const ok = []; for (const e of [{code:'not_found', detail:''}, {code:'request_failed', detail:'timeout'}, {code:'busy', detail:''}]) { thrown = e; const Q = make({ask:async()=>{ throw thrown; }}); ok.push(await Q.press() && !Q.stops().length); }
      const R = make({ask:async()=>({})}); ok.push(await R.press());
      check(ok.every(Boolean), 'Smart Review: no such route, no engine, a busy engine or an answer it does not know: Prepare goes on'); }
    // an old answer is dropped; one question at a time
    { let sig = 'A', go = null, n = 0; const P = make({sig:()=>sig, body:()=>({s:sig}), ask:()=>{ n++; return new Promise(r=>{ go = r; }); }});
      const p = P.press(); await flush(); check(P.bar().includes(T.pcCheckAll) && /class="prep-cover wait"/.test(P.cover()), 'Smart Review: while the engine looks after Prepare was pressed, the bar and the button say "Checking your changes…"'); sig = 'B'; const q = P.press(); go({ok:false, code:'npcwear_refused', who:'lucia', detail:''}); const [a, b] = [await p, await q];
      check(n === 1 && !a && !b && !P.stops().length, 'Smart Review: while the engine looks, a second press asks nothing more; its answer about an edit that changed is dropped (no red row, nothing sent)'); }
    // Leave these out, prepare the rest: each broken item out its own way, then Prepare
    { const gone = new Set(), P = make({wrong:()=>['a', 'b'].filter(k=>!gone.has('row:' + k)).map(k=>({key:k, name:'Row ' + k, who:null, max:'9'})), drop:r=>{ gone.add(r); did.push(['drop', r]); }});
      const html = P.list(P.tag('row:x', 'lucia', '<li><span>Ok row</span></li>')), root = parse(html), leave = root.querySelector('[data-action="revLeave"]');
      did.length = 0; P.click('revLeave', leave);
      check(leave && root.querySelectorAll('.rev-bad').length === 2 && JSON.stringify(did) === JSON.stringify([['drop', 'row:a'], ['drop', 'row:b'], ['after'], ['patch']]), 'Smart Review: Leave these out takes out both broken rows, then presses Prepare for the rest', JSON.stringify(did)); }
    // the groups and the x: Lucia, Jason, Cars, Money, Other; the notes (Trial, items) have no x
    { const P = make({}), rows = [['row:1', 'other', 'Other one'], ['row:2', 'jason', 'J one'], ['row:3', 'cars', 'Car one'], ['row:4', 'lucia', 'L one'], ['row:5', 'money', 'Cash'], ['row:6', 'lucia', 'L two']];
      const html = rows.map(([r, g, n])=>P.tag(r, g, `<li><span>${n}</span><span class="mono"><b>1</b></span></li>`)).join('') + '<li class="basket-trial"><span>Trial picks: 2.</span></li>', root = parse(P.list(html));
      const order = root.querySelectorAll('li').map(li=>li.attrs.class === 'rev-group' ? '#' + li.textContent : deep(li).trim().split(/\s+/)[0]);
      check(order.join('|') === '#Lucia|L|L|#Jason|J|#Cars|Car|#Money|Cash|#Other|Other|Trial' && root.querySelectorAll('.rev-x').length === 6 && !root.querySelector('.basket-trial .rev-x') && root.querySelector('[data-rev="row:4"]')?.querySelector('.rev-x'),
        'Smart Review: long lists come in groups (Lucia, Jason, Cars, Money, Other), each change with its x; notes keep none', order.join('|')); }
  }

  // ---- 4. the real page: 44 changes, 1, 2 and 5 broken; remove one; leave out and prepare the rest; the engine's check before Prepare
  const ROWS = [...Array(22)].map((_, k)=>({src:'skill', inv:0, idx:k, kind:'skill', name:'Lucia skill ' + (k + 1), value:10, max:100}))
    .concat([...Array(22)].map((_, k)=>({src:'skill', inv:1, idx:100 + k, kind:'skill', name:'Jason skill ' + (k + 1), value:10, max:100})));
  const real = async (answers = {}, edit = null) => {
    const r = createHarness(false); await flush();
    const D = r.sandbox.SaveDemo, srv = D.create('edit').state, sent = [];
    srv.slots[0].items = [...srv.slots[0].items.filter(i=>!['skill'].includes(i.kind)), ...J(ROWS)]; edit?.(srv);
    r.sandbox.fetch = async (url, o = {}) => {
      if (o.method !== 'POST') return {ok:true, json:async()=>J(srv)};
      const route = url.replace('/api/', ''), body = JSON.parse(o.body || '{}'); sent.push({route, body});
      if (route === 'catalog') return {ok:true, json:async()=>J(D.catalog(body.kind, body.inv, 'edit', srv.policy))};
      if (answers[route]) { const x = await answers[route](body); return x?.status ? {ok:false, status:x.status, json:async()=>x.json} : {ok:true, json:async()=>x}; }
      return {ok:true, json:async()=>route === 'patch' ? {job:'j-1'} : {}};
    };
    await r.timeouts.pop().fn(); await settle();
    r.click('[data-action="edCat"][data-cat="character"]'); await settle(4);
    const Q = s => r.root.querySelector(s), QA = s => r.root.querySelectorAll(s);
    const type = (key, v) => { const el = Q(`[data-money="${key}"]`); el.value = v; r.dispatch('input', el); };
    const all = (n = 44, bad = 0) => { ROWS.slice(0, n).forEach((i, k)=>type(`skill:${i.inv}:${i.idx}`, k < bad ? '12x' : String(50 + (k % 40)))); };
    const prepare = async () => { const n = sent.filter(x=>x.route === 'patch').length; r.click('.action-bar [data-action="patch"]'); await settle(); return sent.filter(x=>x.route === 'patch').length > n ? sent.filter(x=>x.route === 'patch').at(-1).body : null; };
    return {r, srv, sent, Q, QA, type, all, prepare, P:r.sandbox.PrepCheck.it, sum:()=>deep(Q('#review-sum')).trim(), list:()=>Q('#review-list'), patch:()=>Q('.action-bar [data-action="patch"]'), T:r.sandbox.UI_COPY.en};
  };
  { const t = await real(), T = t.T;
    t.all(44); const ok44 = t.sum();
    check(ok44 === fill(T.barReviewN || 'Review: {count}', {count:fill(T.barMany, {n:44})}) || ok44.includes('44'), 'Smart Review: 44 changes, nothing broken: the title counts 44', ok44);
    check(!t.patch().disabled && !t.Q('.prep-cover') && t.QA('#review-list li[data-rev]').length === 44 && t.QA('#review-list .rev-x').length === 44 && deep(t.list()).includes(T.pcGrpOther) === false && t.QA('#review-list .rev-group').length === 2,
      'Smart Review: 44 good changes: Prepare is on, every row has its x, Lucia and Jason are groups ' + JSON.stringify([t.patch().disabled, !!t.Q('.prep-cover'), t.QA('#review-list li[data-rev]').length, t.QA('#review-list .rev-x').length, t.QA('#review-list .rev-group').length, (t.Q('.prep-cover')?.attrs?.class || '') + ':' + deep(t.Q('.prep-cover')), deep(t.list()).slice(0, 100)])); }
  for (const bad of [1, 2, 5]) {
    const t = await real(), T = t.T; t.all(44); for (let k = 0; k < bad; k++) t.type(`skill:${ROWS[k].inv}:${ROWS[k].idx}`, '12x');
    const lis = t.list().querySelectorAll('li'), first = lis.slice(1, 1 + bad);
    check(t.sum() === fill(T.pcSum, {ok:44 - bad, bad}) && lis[0].attrs.class === 'rev-fixhead' && first.every((li, k)=>li.attrs.class === 'rev-bad' && deep(li).includes(ROWS[k].name) && deep(li).includes(fill(T.pcWhyValue, {max:'100'})))
      && t.patch().disabled && t.Q('#prep-cover .prep-cover')?.attrs['data-n'] === String(bad) && t.QA('#review-list li[data-rev]').length === 44 - bad && t.Q('[data-action="revLeave"]'),
      `Smart Review: 44 changes with ${bad} broken: "${44 - bad} ready, ${bad} to fix", the broken rows first with their names, Prepare not ready (it says how many), Leave these out`, t.sum());
    if (bad === 2) {   // the press over Prepare opens the Review at the first broken row
      t.r.click('[data-action="prepWhy"]'); check('open' in t.Q('#review').attrs && t.r.doc.activeElement === t.Q('.rev-bad'), 'Smart Review: Prepare is never a dead button: pressed, it opens the Review at the first broken row');
      // remove one: its x takes out only that change
      const x = t.Q('#review-list [data-rev="row:skill:1:110"]')?.querySelector('.rev-x'); t.r.dispatch('click', x); await settle(2);
      check(x && t.sum() === fill(T.pcSum, {ok:41, bad:2}) && !t.Q('[data-rev="row:skill:1:110"]') && t.Q('[data-money="skill:1:110"]').value === '10', 'Smart Review: the x of a row takes out that one change (its box back to the save\'s number)', t.sum());
      // the broken row's Undo this number
      t.r.click('.rev-bad [data-action="revFix"][data-i="1"]'); await settle(2);
      check(t.sum() === fill(T.pcSum, {ok:41, bad:1}), 'Smart Review: Undo this number on a broken row puts the save\'s number back', t.sum());
    }
    if (bad === 5) {   // Leave these out, prepare the rest: the engine is asked first, then exactly the 39 good changes go
      t.r.click('[data-action="revLeave"]'); await settle();
      const pb = t.sent.filter(x=>x.route === 'patch').at(-1)?.body, routes = t.sent.map(x=>x.route).filter(r=>['prepare_check', 'patch'].includes(r));
      check(pb && pb.changes.length === 39 && pb.changes.every(c=>c.newValue !== null && c.newValue !== 10) && routes.join() === 'prepare_check,patch' && JSON.stringify(t.sent.find(x=>x.route === 'prepare_check').body) === JSON.stringify(pb),
        'Smart Review: Leave these out, prepare the rest: the 5 go, the engine checks the very same edit, then the 39 are sent', routes.join());
    }
  }
  // the engine's check refuses (new fields): nothing goes; the row is red with the reason; the picks stay; another change asks again
  { const asked = []; let ans = {ok:false, code:'npcwear_refused', who:'jason', kind:'npcwear', piece:'c3eec7e4', why:'no_cache_room', detail:'NPC clothes: no free place for its drawing data.'};
    const t = await real({prepare_check:b=>{ asked.push(b); return ans; }}), T = t.T; t.all(3);
    const b1 = await t.prepare(), row = t.Q('.rev-bad'), say = deep(row);
    check(!b1 && asked.length === 1 && say.includes('Jason') && say.includes(T.nwWhyRoom) && t.patch().disabled && t.Q('.prep-cover') && 'open' in t.Q('#review').attrs && t.QA('#review-list li[data-rev]').length === 3 && t.sum() === fill(T.pcSum, {ok:3, bad:1}),
      'Smart Review: the engine\'s check refuses: nothing is sent, the Review opens with a red row (Jason, the reason), the 3 picks stay', say);
    t.type('skill:0:5', '77'); check(!t.Q('.rev-bad') && !t.patch().disabled, 'Smart Review: another change: the refusal was about the edit before, so the row goes');
    ans = {ok:true}; const b2 = await t.prepare(); check(b2 && asked.length === 2 && b2.changes.length === 4, 'Smart Review: asked again, the engine says yes: Prepare sends the 4 changes'); }
  // the engine's check: an old engine (no route): Prepare goes on, once; an HTTP 409 with only code and detail names the place
  { const t = await real({prepare_check:()=>({status:404, json:{error:'not_found'}})}); t.all(2); const b = await t.prepare();
    check(b && b.changes.length === 2 && t.sent.filter(x=>x.route === 'prepare_check').length === 1, 'Smart Review: an engine without the check (404): Prepare goes on as before'); }
  { const t = await real({prepare_check:()=>({status:409, json:{error:'outfit_refused', detail:'Outfit editor (outfit lucia:a1205245, hidden_place): Piece 0de52704 is not shown.'}})}), T = t.T; t.all(1);
    const b = await t.prepare(), say = deep(t.Q('.rev-bad'));
    check(!b && say.includes('Lucia') && say.includes(T.ostWhy_hidden_place) && say.includes(T.pcRetry), 'Smart Review: a refusal without the new fields (HTTP 409, code and detail only): Lucia and the reason from its words', say);
    t.r.click('.rev-bad [data-action="revFix"][data-i="0"]'); await settle(2); t.r.click('[data-action="edCat"][data-cat="character"]'); await settle(2);   // Show me: its page (the outfits), then back
    t.r.dispatch('click', t.QA('.rev-bad [data-action="revFix"]').find(b=>b.textContent === T.pcRetry)); await settle(2);
    check(!t.Q('.rev-bad') && !t.patch().disabled, 'Smart Review: Try again takes the refusal off the list'); }
  // the engine names the one change of the list it is about ('row'): among 44 changes the red row says its name, Remove takes out just that one
  { let ans = null; const t = await real({prepare_check:()=>ans}), T = t.T; t.all(44); ans = {status:409, json:{error:'save_stale_item', detail:'', row:{src:'skill', inv:1, idx:107}}};
    const b = await t.prepare(), row = t.Q('.rev-bad'), say = deep(row);
    check(!b && say.includes('Jason skill 8') && t.QA('.rev-bad').length === 1 && t.sum() === fill(T.pcSum, {ok:43, bad:1}) && say.includes(T.errors.save_stale_item), 'Smart Review: 44 changes, the engine names one: the red row is "Jason skill 8" with the reason, 43 are ready: ' + say + ' | ' + t.sum());
    t.r.dispatch('click', t.QA('.rev-bad [data-action="revFix"]').find(x=>x.textContent === T.pcRemove)); await settle(2); ans = {ok:true, late:[]}; const c = await t.prepare();
    check(c && c.changes.length === 43 && !c.changes.some(x=>x.inv === 1 && x.idx === 107), 'Smart Review: its Remove takes out that one change; the other 43 go up', c?.changes.length); }
  // pieces that show now and may come off after the next save in the game: named in the Review once the engine said yes (Prepare goes on),
  // and on the Upload step, in ten languages; the look's own small parts in one word for each kind
  { const late = [{who:'jason', kits:[{kit:'9300b144', group:2, role:'', name:'Prospect vest'}, {kit:'11111111', group:3, role:'lashes', name:''}, {kit:'22222222', group:4, role:'overlay', name:''}, {kit:'33333333', group:4, role:'decal', name:''}, {kit:'44444444', group:2, role:'', name:''}]}];
    const t = await real({prepare_check:()=>({ok:true, late})}), T = t.T; t.all(3); const b = await t.prepare(), li = t.Q('.rev-late'), say = deep(li);
    check(b && b.changes.length === 3 && li && say.includes(fill(T.pcLate, {who:'Jason', pieces:['Prospect vest', T.pcLateLashes, T.pcLateSkin, T.pcLateClothes].join(', ')})) && say.includes(T.pcLateWhy) && !t.Q('.rev-bad'),
      'Smart Review: what may come off after the next save in the game is named (the piece, then the kinds of small parts, each once); Prepare goes on', say);
    t.type('skill:0:7', '71'); check(!t.Q('.rev-late'), 'Smart Review: that note is about the edit that was checked: another change takes it away');
    const lines = LANGS.map(l=>{ t.r.language(l); return [l, t.P.lateLine(late), t.r.sandbox.UI_COPY[l]]; });
    check(lines.every(([, x, U])=>x.includes(U.pcLateWhy.replace(/'/g, '&#39;')) && x.includes('Prospect vest') && !/undefined|\{/.test(x)) && t.P.lateLine(null) === '' && t.P.lateLine([{who:'lucia', kits:[]}]) === '', 'Smart Review: the Upload step says it too, in ten languages; nothing to name: no line',
      lines.filter(([, x])=>/undefined|\{/.test(x)).map(x=>x[0] + x[1]).join(' ')); }
  // the wait of 1.5 s while the Review is open: one question after the last change, never two at a time
  { let go = null; const asked = []; const t = await real({prepare_check:b=>{ asked.push(b); return new Promise(r=>{ go = r; }); }}); t.all(2);
    t.Q('#review').open = true; t.type('skill:0:3', '60'); const timer = t.r.timeouts.at(-1);
    check(timer && timer.ms === 1500 && !asked.length, 'Smart Review: with the Review open, a change waits 1.5 s before the engine is asked');
    await timer.fn(); await settle(2); t.type('skill:0:4', '61'); const t2 = t.r.timeouts.at(-1); await t2.fn(); await settle(2);
    check(asked.length === 1, 'Smart Review: while the engine still looks, no second question goes');
    go({ok:false, code:'npcwear_refused', who:'lucia', detail:''}); await settle(4);
    check(!t.Q('.rev-bad') && asked.length === 2, 'Smart Review: its late answer about the older edit is dropped; the newer edit is asked about next', asked.length); go({ok:true}); await settle(4); }
  // a Prepare job the engine refuses (both characters): its error page names the item; back in the editor the row is red, picks kept
  for (const who of ['lucia', 'jason']) {
    const t = await real(), T = t.T; t.all(2); const b = await t.prepare();
    t.srv.job = {id:'j-1', kind:'patch', status:'error', stage:'patching', error:{code:'outfit_refused', detail:`Outfit editor (outfit ${who}:a1205245, hidden_place): Piece 0de52704 is not shown.`}};
    await t.r.timeouts.pop().fn(); await settle();
    const box = t.Q('#rev-err'), W = who === 'lucia' ? 'Lucia' : 'Jason';
    check(b && box && deep(box).includes(W) && deep(box).includes(T.ostWhy_hidden_place) && box.querySelector('[data-action="prepWhy"]'), `Smart Review: a refused Prepare (${W}): the error page names the character and why, with "Show me in the Review"`, deep(box));
    t.r.click('#rev-err [data-action="prepWhy"]'); await settle(2);
    check(t.Q('.rev-bad') && deep(t.Q('.rev-bad')).includes(W) && t.QA('#review-list li[data-rev]').length === 2 && t.patch().disabled && 'open' in t.Q('#review').attrs, `Smart Review: back in the editor the refusal is a red row for ${W}, the 2 picks are kept, Prepare waits`);
  }
  // canPatch and the list never disagree: the button is on exactly when nothing stops it
  { const t = await real(), seen = []; const look = () => seen.push(!t.patch().disabled === !t.P.stops().length);
    look(); t.all(3); look(); t.type('skill:0:0', 'x'); look(); t.type('skill:0:0', '20'); look(); check(seen.every(Boolean) && seen.length === 4, 'Smart Review: Prepare is on exactly when the list of what stops it is empty', seen.join()); }

  // ---- 5. the demo (?mock=1&review=1), in ten languages: the Review open with two broken rows, nothing is asked
  { const h = createHarness(true, new Map(), false, '&review=1'); await settle(6); const Q = s => h.root.querySelector(s), U = h.sandbox.UI_COPY, bad = [];
    for (const l of LANGS) { h.language(l); await settle(2); const T = U[l], list = deep(Q('#review-list')), rows = h.root.querySelectorAll('.rev-bad');
      const sumRe = new RegExp('^' + T.pcSum.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace('{ok}', '\\d+').replace('{bad}', '2') + '$');
      const why = [!('open' in (Q('#review')?.attrs || {})), rows.length !== 2, !list.includes(T.pcFixHead), !list.includes(T.nwWhyRoom), !list.includes(fill(T.pcWhyValue, {max:'999,999,999'})), /undefined|NaN/.test(list + deep(Q('.action-bar'))), !sumRe.test(deep(Q('#review-sum')).trim()), !Q('#prep-cover .prep-cover')];
      const all = list + deep(Q('.action-bar')), u = all.search(/undefined|NaN/);
      if (why.some(Boolean)) bad.push(l + why.map(Number).join('') + ' ' + all.slice(Math.max(0, u - 120), u + 40)); }
    check(!bad.length && !h.fetches.length, 'Smart Review demo (?mock=1&review=1): the Review open with a wrong number and a refusal as the engine gives it, in ten languages, nothing asked: ' + bad.join(' '));
    h.language('en'); await settle(2); h.click('[data-action="revLeave"]'); await settle(4);
    check(!h.root.querySelector('.rev-bad') && !h.fetches.length, 'Smart Review demo: Leave these out, prepare the rest works in the demo too, and never asks the engine'); }
  console.log('PASS: the smart Review: every block, 44 changes with 1, 2 and 5 broken, the engine\'s check and refusals, both characters, ten languages, the demo.');
};
