'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-22 Fix it for me (ui/fixit.js, its repairs in ui/app.js, its rows in ui/prep-check.js): its own checks. ui/selftest.cjs calls them:
// const fixItChecks = () => require('./selftest.fixit.cjs')({createHarness, check});
// What is checked: the words (ten languages, same {marks}); every refusal of every part of Prepare has words (also the codes a part makes
// as 'prefix_' + its own error's code, so a new part can never end in "Something went wrong"); every repair the engine can name
// (engine/autofix.py 'do') has one on the page; the registry (can, plan, run, Undo, choices, a button of the page); on the real page
// with 44 changes: five different faults at once, Fix all, nothing of the 44 lost, Undo gives back exactly the picks from before; one
// piercing left out of the shop items over another face; the engine's repairs go to Prepare as 'autoFix'; a person's clothes said plainly
const fs = require('fs'), path = require('path');
module.exports = async function fixItChecks({createHarness, check}) {
  const ok = (v, m, x) => { if (!v && x !== undefined) console.log('DETAIL: ' + String(x).slice(0, 2000)); check(v, m); };   // what was seen, when it fails
  const here = __dirname, eng = path.join(here, '..', 'engine'), flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 12) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '';
  const J = x => JSON.parse(JSON.stringify(x)), fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k)=>v[k] ?? m);
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];

  // ---- 1. the words: every fx* key in ten languages, the same {marks}, translated; loaded after locales.js and before prep-check.js
  { const h = createHarness(true), U = h.sandbox.UI_COPY, keys = Object.keys(U.en).filter(k=>/^fx[A-Z]/.test(k)), marks = s => [...String(s).matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
    const bad = LANGS.flatMap(l=>keys.filter(k=>typeof U[l][k] !== 'string' || !U[l][k].trim() || marks(U[l][k]) !== marks(U.en[k]) || (l !== 'en' && U[l][k] === U.en[k] && !/^(Outfit)$/.test(U.en[k]))).map(k=>l + ':' + k));
    const html = fs.readFileSync(path.join(here, 'index.html'), 'utf8'), at = f => html.indexOf(`src="${f}"`);
    ok(keys.length >= 40 && !bad.length && at('fixit.locales.js') > at('locales.js') && at('fixit.js') > at('fixit.locales.js') && at('prep-check.js') > at('fixit.js') && typeof h.sandbox.FixIt?.add === 'function',
      'Fix it for me: its ' + keys.length + ' words in all ten languages, the same {marks}, translated; loaded before the Review', bad.join(' '));
    const js = fs.readFileSync(path.join(here, 'fixit.js'), 'utf8');
    ok(!/fetch\(|http:|https:\/\/(?!github\.com\/jazzbuzz|discord\.gg)|<img\b|setTimeout/.test(js) && /^'use strict';\n\/\/ Astra XO by JazzBuzz/.test(js), 'Fix it for me: fixit.js asks nothing, has no picture tag and no timer of its own, starts with our line'); }

  // ---- 2. every refusal any part of Prepare can give has words in ten languages: the codes a part builds as 'prefix_' + its error's code too
  // (Fail('cosmetics_' + e.code) after "except cosmetics.CosmeticsError as e": every CosmeticsError('...') of engine/cosmetics.py)
  { const app = fs.readFileSync(path.join(eng, 'app.py'), 'utf8'), codes = new Set(), made = [];
    for (const m of app.matchAll(/except \(?(\w+)\.(\w+Error)\b[^\n]*as e:\n((?:[^\n]*\n){0,3})/g)) {
      const pre = /Fail\(\s*'([a-z]+_)'\s*\+\s*e\.code/.exec(m[3])?.[1]; if (!pre) continue;
      const f = path.join(eng, m[1] + '.py'); if (!fs.existsSync(f)) continue;
      made.push(pre + '*');
      for (const x of fs.readFileSync(f, 'utf8').matchAll(new RegExp(`\\b${m[2]}\\(\\s*'([a-z0-9_]+)'`, 'g'))) codes.add(pre + x[1]);
    }
    for (const x of app.matchAll(/\bFail\(\s*'(autofix_[a-z_]+)'/g)) codes.add(x[1]);
    const words = [...fs.readFileSync(path.join(here, 'index.html'), 'utf8').matchAll(/src="([\w.-]+\.locales\.js)"/g)].map(m=>m[1]);
    const h = createHarness(true, new Map(), false, '', false, [], words); await settle(4); const P = h.sandbox.PrepCheck.it, gaps = [];
    for (const l of LANGS) { h.language(l); const E = h.sandbox.UI_COPY[l].errors;
      for (const c of codes) { const s = P.whyOf({code:c, detail:'', raw:{code:c, detail:''}}); if (!s || /undefined/.test(s) || s === E.internal) gaps.push(l + ':' + c); } }
    ok(codes.size >= 11 && codes.has('cosmetics_look_face') && codes.has('autofix_refused') && !gaps.length, `Fix it for me: the ${codes.size} refusals that parts make of their own codes (${made.join(' ')}) have words in ten languages: ${gaps.slice(0, 20).join(' ')}`); }

  // ---- 3. every repair the engine can name (engine/autofix.py: {'do': ...}) has its repair on the page
  { const af = fs.readFileSync(path.join(eng, 'autofix.py'), 'utf8'), dos = new Set([...af.matchAll(/'do':\s*'([a-z]+)'/g)].map(m=>m[1]));
    const h = createHarness(false); await flush(); const have = new Set(h.sandbox.FixIt.codes()), miss = [...dos].filter(d=>!have.has('fix:' + d));
    ok(dos.size >= 12 && !miss.length && ['value', 'phone', 'oe:off', 'oe:twice', 'oe:same', 'cos:out'].every(c=>have.has(c)), `Fix it for me: each of the engine's ${dos.size} repairs (${[...dos].join(' ')}) and the page's own problems have one: missing ${miss.join(' ')}`); }

  // ---- 4. the registry by itself: can, its line, run, Undo, a choice, a button of the page, a repair that fails changes nothing
  { const h = createHarness(true); await settle(2); const F = h.sandbox.FixIt, T = h.sandbox.UI_COPY.en, esc = v => String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    let v = 1, after = 0; const host = {t:k=>T[k], tv:(k, x)=>fill(T[k], x || {}), esc, after:()=>after++};
    F.add('t:one', {can:d=>d.ok, plan:()=>'plans', run:async d=>{ const was = v; v = d.to; return {ok:true, said:'did', undo:()=>{ v = was; }}; }});
    F.add('t:pick', {can:()=>true, plan:()=>'pick one', choices:()=>[{label:'A'}, {label:'B'}], run:async (d, x, c)=>{ const was = v; v = c === 1 ? 'B' : 'A'; return {ok:true, said:'picked', undo:()=>{ v = was; }}; }});
    F.add('t:page', {can:()=>true, plan:()=>'goes', action:()=>({name:'cmDownload', data:{to:'edit'}})});
    F.add('t:bad', {can:()=>true, run:async ()=>{ throw new Error('x'); }});
    const b1 = F.button('t:one', {ok:true, to:5}, host), none = F.button('t:one', {ok:false}, host);
    h.root.innerHTML = b1; const go = h.root.querySelector('[data-action="fixIt"]');
    ok(b1.includes(T.fxGo) && b1.includes('plans') && none === '' && F.can('t:one', {ok:true}, host)?.plan === 'plans' && F.can('t:none', {}, host) === null, 'Fix it for me: one main button with the line of what it will do; no repair: no button (the old message stays)');
    F.click('fixIt', go); await settle(4);
    const d1 = F.done(); ok(v === 5 && after === 1 && d1.length === 1 && d1[0].said === 'did' && F.doneHtml(host).includes('data-action="fixUndo"'), 'Fix it for me: the press does it, says what it did, keeps an Undo');
    h.root.innerHTML = F.doneHtml(host); F.click('fixUndo', h.root.querySelector('[data-action="fixUndo"]')); await settle(4);
    ok(v === 1 && !F.done().length, 'Fix it for me: Undo puts it back as it was');
    h.root.innerHTML = F.button('t:pick', {}, host); const cs = h.root.querySelectorAll('[data-action="fixPick"]'); F.click('fixPick', cs[1]); await settle(4);
    ok(cs.length === 2 && v === 'B' && !h.root.querySelector('[data-action="fixIt"]'), 'Fix it for me: where the user must pick (an outfit to replace), each choice is a button and the press does it');
    const pg = F.button('t:page', {}, host); ok(/data-action="cmDownload"[^>]*data-to="edit"/.test(pg) && pg.includes(T.fxGo), 'Fix it for me: where the page has the button already (Download again), it is that button');
    const r = await F.run('t:bad', {}, host); ok(!r.ok && v === 'B', 'Fix it for me: a repair that fails says so and changes nothing'); F.clear(); }

  // ---- 5. the real page: 44 changes, five different faults at once, Fix all, Undo
  const ROWS = [...Array(22)].map((_, k)=>({src:'skill', inv:0, idx:k, kind:'skill', name:'Lucia skill ' + (k + 1), value:10, max:100}))
    .concat([...Array(22)].map((_, k)=>({src:'skill', inv:1, idx:100 + k, kind:'skill', name:'Jason skill ' + (k + 1), value:10, max:100})));
  const real = async (answers = {}) => {
    const r = createHarness(false); await flush();
    const D = r.sandbox.SaveDemo, srv = D.create('edit').state, sent = [];
    srv.slots[0].items = [...srv.slots[0].items.filter(i=>!['skill'].includes(i.kind)), ...J(ROWS)];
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
    const P = r.sandbox.PrepCheck.it, H = P._host, X = H.test();
    const prepare = async () => { const n = sent.filter(x=>x.route === 'patch').length; r.click('.action-bar [data-action="patch"]'); await settle(); return sent.filter(x=>x.route === 'patch').length > n ? sent.filter(x=>x.route === 'patch').at(-1).body : null; };
    return {r, srv, sent, Q, QA, type, prepare, P, H, X, sig:()=>H.sig(), F:r.sandbox.FixIt, T:r.sandbox.UI_COPY.en, redraw:()=>H.after()};
  };
  const A = '1a1a1a1a', B = '2b2b2b2b', C = '3c3c3c3c', Dk = '4d4d4d4d', E = '5e5e5e5e', ST = '44e21c90';
  // five faults: a wrong number, the same piece twice, two pieces for one place, a piece the game refuses, the saved outfit worn must change (the engine's)
  async function five(t) {
    ROWS.forEach((i, k)=>t.type(`skill:${i.inv}:${i.idx}`, String(50 + (k % 40))));
    t.type('skill:1:103', '12x');
    const O = t.X.basket.oedit[0];
    O.set('880274e1', {kits:[[A, ST], [A, ST], [E, ST]], label:'cbe62f7c'}); O.set('9c0b9d3b', {kits:[[B, ST], [C, ST]], label:'cbe62f7c'}); O.set('6d89bedc', {kits:[[Dk, ST], [E, ST]], label:'cbe62f7c'});
    const nm = {[A]:'Red cap', [B]:'Brown jacket', [C]:'Red jacket', [Dk]:'Story boots', [E]:'Jeans'};
    t.H.twins = () => { const out = [], k1 = O.get('880274e1')?.kits || [], k2 = O.get('9c0b9d3b')?.kits || [];
      if (k1.filter(k=>k[0] === A).length > 1) out.push({who:0, slot:'880274e1', place:'Place 3', twice:true, a:{id:A, name:nm[A]}});
      if (k2.some(k=>k[0] === B) && k2.some(k=>k[0] === C)) out.push({who:0, slot:'9c0b9d3b', place:'Place 4', a:{id:C, name:nm[C]}, b:{id:B, name:nm[B]}});
      return out; };
    t.H.studio = () => ({blocked:()=>(O.get('6d89bedc')?.kits || []).some(k=>k[0] === Dk) ? [{who:0, slot:'6d89bedc', name:'Place 2', bad:[{id:Dk, code:'story_garment', name:nm[Dk]}]}] : [], busy:()=>false});
    t.redraw(); await settle(2);
    const e = {code:'save_outfit_worn', who:'lucia', kind:'outfit', detail:'', fix:{do:'unpin', who:'lucia', slot:'563e915a'}};
    t.P._state.eng = {x:t.P.norm(e), raw:e, sig:t.sig(), from:'check'};   // the engine's check said this about this very edit
    t.Q('#review').open = true; t.redraw(); await settle(2);
  }
  { const t = await real(), T = t.T; await five(t);
    const before = t.sig(), rows = t.QA('.rev-bad'), go = t.QA('.rev-bad [data-action="fixIt"]'), all = t.Q('[data-action="fixAll"]');
    const plans = t.QA('.rev-bad .fx-plan').map(deep).join(' | ');
    ok(rows.length === 5 && go.length === 5 && all && deep(all).includes(fill(T.fxAll, {n:5})) && plans.includes(fill(T.fxPlanKeep, {gone:'Brown jacket', keep:'Red jacket'})) && plans.includes(fill(T.fxPlanUnpin, {who:'Lucia'}))
      && plans.includes(fill(T.fxPlanValue, {name:'Skill: Jason skill 4 (max 100)', n:'12'})) && plans.includes(fill(T.fxPlanOff, {name:'Story boots'})) && plans.includes(fill(T.fxPlanTwice, {name:'Red cap'})),
      'Fix it for me: five different faults, each with ONE main button and its line ("Takes Brown jacket off, Red jacket stays."), and "Fix all (5)"', plans);
    t.r.dispatch('click', all); await settle(30);
    const b = JSON.parse(t.sig()), oe = t.X.basket.oedit[0], ch = b.changes || [];
    ok(!t.QA('.rev-bad').length && b.autoFix?.unpin?.join() === 'lucia' && ch.length === 44 && ch.find(c=>c.inv === 1 && c.idx === 103)?.newValue === 12
      && ch.every(c=>c.idx === 103 || c.newValue === 50 + (ROWS.findIndex(i=>i.inv === c.inv && i.idx === c.idx) % 40))
      && JSON.stringify(oe.get('880274e1').kits) === JSON.stringify([[A, ST], [E, ST]]) && JSON.stringify(oe.get('9c0b9d3b').kits) === JSON.stringify([[C, ST]]) && JSON.stringify(oe.get('6d89bedc').kits) === JSON.stringify([[E, ST]]),
      'Fix it for me: Fix all repairs the five, nothing of the 44 changes is lost (the wrong number "12x" becomes 12), only the broken pieces go, the engine\'s repair goes to Prepare as autoFix', JSON.stringify([t.QA('.rev-bad').map(deep), b.autoFix, ch.length]));
    const done = t.QA('.fx-done'); ok(done.length === 1 && deep(done[0]).includes(fill(T.fxDidAll, {n:5})), 'Fix it for me: one line says what was done, with one Undo for all', done.map(deep).join(' | '));
    t.r.dispatch('click', done[0].querySelector('[data-action="fixUndo"]')); await settle(6);
    ok(t.sig() === before, 'Fix it for me: Undo gives back exactly the picks from before (the whole Prepare body the same)', t.sig().slice(0, 200));
    // the engine's refusal went with the first repair (it was about the edit before); back to that very edit it is asked again: here it says the same
    { const e = {code:'save_outfit_worn', who:'lucia', kind:'outfit', detail:'', fix:{do:'unpin', who:'lucia', slot:'563e915a'}}; t.P._state.eng = {x:t.P.norm(e), raw:e, sig:t.sig(), from:'check'}; t.redraw(); await settle(2); }
    // one at a time: each said, each with its own Undo, in ten languages: no empty word, no {mark}, no "undefined"
    const bad = [];
    for (const l of LANGS) { t.r.language(l); t.redraw(); await settle(2); const s = t.QA('.rev-bad .fx').map(deep).join(' ') + deep(t.Q('.rev-fixhead'));
      if (t.QA('.rev-bad [data-action="fixIt"]').length !== 5 || /undefined|\{|NaN/.test(s) || !s.includes(t.r.sandbox.UI_COPY[l].fxGo)) bad.push(l + ' ' + s.slice(0, 160)); }
    ok(!bad.length, 'Fix it for me: the five buttons and their lines in ten languages', bad.join(' || '));
    t.r.language('en'); t.redraw(); await settle(2);
    const s0 = t.sig(); t.r.dispatch('click', t.QA('.rev-bad [data-action="fixIt"]').find(x=>deep(x.parentNode || {children:[]}).includes('Brown jacket') || /Brown/.test(deep(x.parentNode)))); await settle(6);
    const said = t.QA('.fx-done').map(deep).join(' ');
    ok(said.includes(fill(T.fxSaidKeep, {gone:'Brown jacket', keep:'Red jacket'})) && !t.QA('.rev-bad').some(x=>deep(x).includes('Brown jacket')), 'Fix it for me: one press: it says in one line what it did ("Took Brown jacket off, Red jacket stays.")', said);
    t.r.dispatch('click', t.Q('.fx-done [data-action="fixUndo"]')); await settle(6);
    ok(t.sig() === s0 && t.QA('.rev-bad').some(x=>deep(x).includes('Brown jacket')), 'Fix it for me: its Undo: the two jackets are back, as before'); }

  // ---- 5b. (2026-12-23, code review) what is picked AFTER a repair stays when that repair is undone; and the repairs go with the picks they
  // belong to: another save (here a newer copy of this one) starts without them, or its next Prepare is refused for a repair nobody asked for there
  { const t = await real(), T = t.T; await five(t);
    const press = async line => { t.r.dispatch('click', t.QA('.rev-bad [data-action="fixIt"]').find(x=>deep(x.parentNode).includes(line))); await settle(6); };
    await press(fill(T.fxPlanUnpin, {who:'Lucia'})); await press(fill(T.fxPlanKeep, {gone:'Brown jacket', keep:'Red jacket'}));   // the engine's own repair (autoFix unpin; it goes with the first change), then the jackets
    const unpin = t.X.fixAuto.unpin.has('lucia');
    t.type('skill:0:5', '77'); t.X.basket.hair[0].set('style', '04978c49'); t.X.basket.oedit[0].set('0abc0abc', {kits:[[E, ST]], label:'cbe62f7c'});   // three later picks
    t.redraw(); await settle(2);
    const undoOf = said => t.QA('.fx-done').find(x=>deep(x).includes(said))?.querySelector('[data-action="fixUndo"]');
    t.r.dispatch('click', undoOf(fill(T.fxSaidKeep, {gone:'Brown jacket', keep:'Red jacket'}))); await settle(6);
    const b = JSON.parse(t.sig()), O = t.X.basket.oedit[0];
    ok(unpin && JSON.stringify(O.get('9c0b9d3b').kits) === JSON.stringify([[B, ST], [C, ST]]) && O.has('0abc0abc') && t.X.basket.hair[0].get('style') === '04978c49' && b.changes.find(c=>c.inv === 0 && c.idx === 5)?.newValue === 77
      && t.X.fixAuto.unpin.has('lucia'), 'Fix it for me: Undo of one repair brings back only what that repair changed: the skill, the hairstyle and the piece picked after it stay, the other repair too',
      JSON.stringify([unpin, O.get('9c0b9d3b')?.kits, O.has('0abc0abc'), t.X.basket.hair[0].get('style'), b.changes.find(c=>c.inv === 0 && c.idx === 5), [...t.X.fixAuto.unpin]]));
    const lines = t.F.done().length; t.srv.slots[0].revision = 'a newer copy'; for (const f of t.r.timeouts.splice(0)) await f.fn?.(); await settle(6); t.redraw(); await settle(2);
    ok(lines > 0 && !t.X.fixAuto.unpin.size && !t.X.fixAuto.two.size && !t.F.done().length && !JSON.parse(t.sig()).autoFix, 'Fix it for me: another save: the repairs and their Undo lines go with the picks (nothing of them in its Prepare)',
      JSON.stringify([lines, [...t.X.fixAuto.unpin], t.F.done(), JSON.parse(t.sig()).autoFix || null])); }

  // ---- 6. the engine refuses a piercing over another face: the Review names it and why, ONE button leaves just it out, the engine is asked again
  { let n = 0; const t = await real({prepare_check:()=>(++n === 1 ? {status:409, json:{error:'cosmetics_look_face', who:'lucia', kind:'piercings', piece:'f710e223', why:'look_face', detail:'Shop cosmetics: look face (f710e223).'}} : {ok:true, late:[]})}), T = t.T;
    t.type('skill:0:1', '60');
    t.r.sandbox.LookBuilder.cosSet([{on:['f710e223', 'aaaaaaaa'], off:[]}, null]); t.redraw(); await settle(2);
    const b1 = await t.prepare(), row = t.Q('.rev-bad'), say = deep(row);
    ok(!b1 && say.includes(fill(T.fxWhyCosFace, {name:fill(T.pcPiece, {id:'f710e223'}), who:'Lucia'})) && row.querySelector('[data-action="fixIt"]') && deep(row).includes(fill(T.fxPlanOff, {name:fill(T.pcPiece, {id:'f710e223'})})),
      'Fix it for me: a piercing that sits only on the own face: the Review says so in plain words, with Fix it for me (leave it out)', say);
    t.r.dispatch('click', row.querySelector('[data-action="fixIt"]')); await settle(8);
    const cos = t.r.sandbox.LookBuilder.cosGet(), b2 = await t.prepare();
    ok(JSON.stringify(cos[0]?.on) === '["aaaaaaaa"]' && b2 && JSON.stringify(b2.cosmetics) === JSON.stringify({lucia:{on:['aaaaaaaa'], off:[]}}) && n === 2, 'Fix it for me: only that piercing goes, the other shop items stay; the engine is asked again and Prepare goes', JSON.stringify([cos, b2?.cosmetics, n])); }

  // ---- 6b. (first-time users #4) two piercings for one place: the Review names the piece and why, ONE button takes just it out
  { let n = 0; const t = await real({prepare_check:()=>(++n === 1 ? {status:409, json:{error:'cosmetics_two_of_kind', who:'jason', kind:'piercings', piece:'bbbbbbbb', why:'two_of_kind', detail:''}} : {ok:true, late:[]})}), T = t.T;
    t.type('skill:1:101', '60'); t.r.sandbox.LookBuilder.cosSet([null, {on:['aaaaaaaa', 'bbbbbbbb'], off:[]}]); t.redraw(); await settle(2);
    await t.prepare(); const row = t.Q('.rev-bad'), say = deep(row);
    ok(row && say.includes(fill(T.fxWhyCosTwo, {name:fill(T.pcPiece, {id:'bbbbbbbb'})})) && row.querySelector('[data-action="fixIt"]'), 'Fix it for me: two piercings for one place: the Review says which and why, with Fix it for me', say);
    t.r.dispatch('click', row.querySelector('[data-action="fixIt"]')); await settle(8);
    ok(JSON.stringify(t.r.sandbox.LookBuilder.cosGet()[1]?.on) === '["aaaaaaaa"]', 'Fix it for me: only the second piercing goes', JSON.stringify(t.r.sandbox.LookBuilder.cosGet())); }
  // ---- 6c. (first-time users #9) what may come off after the next save in the game: in the Review before Prepare, by name, plain words, a button that takes one off
  { const K = '9300b144', late = [{who:'lucia', kits:[{kit:K, group:2, role:'', name:'Prospect vest'}]}];
    const t = await real({prepare_check:()=>({ok:true, late})}), T = t.T; t.type('skill:0:1', '61');
    t.X.LW.set(0, {on:[[K, ST, {name:'Prospect vest'}]], off:[], only:false}); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const li = t.Q('.rev-late'), say = deep(li);
    ok(li && say.includes(fill(T.pcLate, {who:'Lucia', pieces:'Prospect vest'})) && say.includes(T.pcLateWhy) && li.querySelector('[data-action="fixIt"]'), 'Fix it for me: "Lucia has too many NPC pieces and tattoos. These may be lost …: Prospect vest." with a button that takes it off', say);
    t.r.dispatch('click', li.querySelector('[data-action="fixIt"]')); await settle(8);
    ok(!t.X.LW.has(0, K), 'Fix it for me: that button takes the piece off (its drawing place is free for the others)'); }
  // ---- 6d. (2026-12-23, ATONCE) a shop piece of Wear it now and an NPC piece that can't be worn together: the Review names both, the user
  // keeps one of them (two buttons), the other leaves the picks, Undo brings it back
  { const S1 = 'db6ffe03', N1 = '8824ce5a', fix = {do:'keep', who:'lucia', pieces:[{part:'wearnow', piece:S1, name:'Hazmat suit'}, {part:'npcwear', piece:N1, name:'Cropped tank top'}]};
    let n = 0; const t = await real({prepare_check:()=>(++n === 1 ? {status:409, json:{error:'wearnow_refused', who:'lucia', kind:'wearnow', why:'clash', piece:S1, slot:'1023711e', detail:'', fix}} : {ok:true, late:[]})}), T = t.T;
    t.type('skill:0:1', '62'); t.X.LW.set(0, {on:[[S1, ST, {name:'Hazmat suit'}]], off:[], only:false}); t.X.NW.restore({pick:[[[N1, ST]], []], frees:[[], []], legs:false}); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const row = t.Q('.rev-bad'), say = deep(row), cs = row ? row.querySelectorAll('[data-action="fixPick"]') : [];
    ok(row && say.includes(fill(T.fxWhyClash, {a:'Hazmat suit', b:'Cropped tank top'})) && cs.length === 2 && deep(cs[0]).includes(fill(T.fxKeepIt, {name:'Hazmat suit'})) && deep(cs[1]).includes(fill(T.fxKeepIt, {name:'Cropped tank top'})),
      'Fix it for me: Wear it now and NPC clothes that clash: "Hazmat suit and Cropped tank top can\u2019t be worn together", with "Keep Hazmat suit" / "Keep Cropped tank top"', say);
    const s0 = t.sig(); t.r.dispatch('click', cs[0]); await settle(8);
    ok(t.X.LW.has(0, S1) && !t.X.NW.state().pick[0].length, 'Fix it for me: "Keep Hazmat suit": the NPC top leaves the picks, the suit stays', JSON.stringify([t.X.NW.state().pick, t.X.LW.get(0)]));
    t.r.dispatch('click', t.Q('.fx-done [data-action="fixUndo"]')); await settle(6);
    ok(t.sig() === s0 && t.X.NW.state().pick[0].length === 1 && t.X.LW.has(0, S1), 'Fix it for me: its Undo: both picks back'); }
  // ---- 6e. (2026-12-23, ATONCE) brows from the Hair editor over a look that brings its own: named, ONE button leaves just that pick out
  { const BR = 'ed030e9a', fix = {do:'drop', part:'hair', who:'lucia', piece:BR};
    const t = await real({prepare_check:()=>({status:409, json:{error:'barber_refused', who:'lucia', kind:'hair', why:'barber_no_kind', piece:BR, detail:'', fix}})}), T = t.T;
    t.type('skill:0:1', '63'); t.X.basket.hair[0].set('brows', BR); t.X.basket.hair[0].set('lashes', 'dc8c5595'); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const row = t.Q('.rev-bad'), say = deep(row);
    ok(row && say.includes(fill(T.pcWhy_barber_no_kind, {who:'Lucia'})) && row.querySelector('[data-action="fixIt"]'), 'Fix it for me: brows over a look that brings its own: said in plain words, with Fix it for me', say);
    t.r.dispatch('click', row.querySelector('[data-action="fixIt"]')); await settle(8);
    ok(!t.X.basket.hair[0].has('brows') && t.X.basket.hair[0].get('lashes') === 'dc8c5595', 'Fix it for me: only the brows pick goes, the lashes stay', JSON.stringify([...t.X.basket.hair[0]])); }
  // ---- 6f. (2026-12-23, ATONCE) a make-up worn now that the editor can't take off: the Review names it and the way out, ONE button leaves the new one out
  { const NEW = '747a2e80', fix = {do:'drop', part:'cosmetics', who:'lucia', piece:NEW, old:{piece:'6f7e211c', name:'Subtle Natural'}};
    const t = await real({prepare_check:()=>({status:409, json:{error:'cosmetics_worn_unknown', who:'lucia', kind:'makeup', why:'worn_unknown', piece:NEW, detail:'', fix}})}), T = t.T;
    t.type('skill:0:1', '64'); t.r.sandbox.LookBuilder.cosSet([{on:[NEW, 'aaaaaaaa'], off:[]}, null]); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const row = t.Q('.rev-bad'), say = deep(row);
    ok(row && say.includes(fill(T.fxWhyCosOld, {who:'Lucia', old:'Subtle Natural', name:fill(T.pcPiece, {id:NEW})})) && row.querySelector('[data-action="fixIt"]'), 'Fix it for me: a make-up the editor can\u2019t take off: named, the way out said, with Fix it for me', say);
    t.r.dispatch('click', row.querySelector('[data-action="fixIt"]')); await settle(8);
    ok(JSON.stringify(t.r.sandbox.LookBuilder.cosGet()[0]?.on) === '["aaaaaaaa"]', 'Fix it for me: only the new make-up leaves the picks', JSON.stringify(t.r.sandbox.LookBuilder.cosGet())); }
  // ---- 6g. (2026-12-23, ATONCE) a hair colour alone on a look whose own hair takes none: two ways, the hairstyle with it first, the own look back second
  { const ST2 = '04978c49', fix = {do:'hairfirst', who:'lucia', style:ST2, name:'Long Straight Ponytail', own:true};
    const t = await real({prepare_check:()=>({status:409, json:{error:'barber_refused', who:'lucia', kind:'hair', why:'barber_look_hair', detail:'', fix}})}), T = t.T;
    t.type('skill:0:1', '65'); t.X.basket.hair[0].set('colour', '09002d44'); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const row = t.Q('.rev-bad'), cs = row ? row.querySelectorAll('[data-action="fixPick"]') : [], say = deep(row);
    ok(row && cs.length >= 1 && deep(cs[0]).includes(fill(T.fxHairStyle, {name:'Long Straight Ponytail'})) && say.includes(T.fxPlanHairFirst),
      'Fix it for me: a colour on a look whose own hair takes none: "Pick Long Straight Ponytail with it" first (the own look back where one is on)', say);
    t.r.dispatch('click', cs[0]); await settle(8);
    ok(t.X.basket.hair[0].get('style') === ST2 && t.X.basket.hair[0].get('colour') === '09002d44', 'Fix it for me: the hairstyle is picked with the colour, the colour stays', JSON.stringify([...t.X.basket.hair[0]])); }
  // ---- 6h. (2026-12-23, ATONCE) Take from this NPC: hair + a hairstyle of the Hair editor: two buttons, "Keep Vicki's hair" takes the
  // Hair editor's picks out (Undo), "Keep my hairstyle" takes that NPC's hair out (the page's fix:unlook: a stand-in here, the harness has no Characters tab)
  { const fix = {do:'keep', who:'lucia', pieces:[{part:'look', code:'fix:unlook', piece:'vicki', name:'Vicki', word:'fxKeepNpcHair'}, {part:'hair', piece:'04978c49', also:['09002d44'], name:'Vicki', word:'fxKeepMyHair'}]};
    const t = await real({prepare_check:()=>({status:409, json:{error:'save_playas_take', who:'lucia', kind:'look', why:'two_hairs', detail:'', fix}})}), T = t.T;
    let unlook = 0; t.F.add('fix:unlook', {can:d=>d.fix.piece === 'vicki', run:async()=>{ unlook++; return {ok:true, said:'out', undo:()=>{ unlook--; }}; }});
    t.type('skill:0:1', '66'); t.X.basket.hair[0].set('style', '04978c49'); t.X.basket.hair[0].set('colour', '09002d44'); t.redraw(); await settle(2);
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2);
    const row = t.Q('.rev-bad'), say = deep(row), cs = row ? row.querySelectorAll('[data-action="fixPick"]') : [];
    ok(row && say.includes(fill(T.fxWhyTwoHairs, {who:'Lucia', name:'Vicki'})) && cs.length === 2 && deep(cs[0]).includes(fill(T.fxKeepNpcHair, {name:'Vicki'})) && deep(cs[1]).includes(T.fxKeepMyHair),
      'Fix it for me: hair from Take from this NPC and a Hair editor hairstyle: said, with "Keep Vicki\u2019s hair" / "Keep my hairstyle"', say);
    const s0 = t.sig(); t.r.dispatch('click', cs[0]); await settle(8);
    ok(!t.X.basket.hair[0].size && !unlook, 'Fix it for me: "Keep Vicki\u2019s hair": the Hair editor\u2019s hairstyle and colour leave, the NPC hair stays', JSON.stringify([...t.X.basket.hair[0]]));
    t.r.dispatch('click', t.Q('.fx-done [data-action="fixUndo"]')); await settle(6);
    ok(t.sig() === s0 && t.X.basket.hair[0].size === 2, 'Fix it for me: its Undo: both hair picks back');
    await t.prepare(); t.Q('#review').open = true; t.redraw(); await settle(2); const cs2 = t.QA('.rev-bad [data-action="fixPick"]'); if (cs2[1]) { t.r.dispatch('click', cs2[1]); await settle(8); }
    ok(unlook === 1 && t.X.basket.hair[0].size === 2, '"Keep my hairstyle": that NPC\u2019s hair leaves, the Hair editor\u2019s picks stay', JSON.stringify([cs2.length, unlook, t.X.basket.hair[0].size, t.QA('.rev-bad').map(deep).join('|').slice(0, 300)])); }
  // ---- 7. engine repairs that change Prepare's own steps: unpin and two go as autoFix; a wrong number by the engine; a refusal with no repair keeps its old buttons
  { let ans = {status:409, json:{error:'save_playas_with_outfits', who:'jason', kind:'look', why:'with_outfits', detail:'', fix:{do:'two', who:'jason', first:'outfits'}}};
    const t = await real({prepare_check:()=>ans}), T = t.T; t.type('skill:1:100', '70');
    await t.prepare(); const row = t.Q('.rev-bad');
    ok(row && deep(row).includes(T.fxPlanOutfitsFirst), 'Fix it for me: a look and outfits in one Prepare: "Saves the outfits first, then puts the look on, in one Prepare."', deep(row));
    t.r.dispatch('click', row.querySelector('[data-action="fixIt"]')); await settle(6); ans = {ok:true, late:[]}; const b = await t.prepare();
    ok(b && JSON.stringify(b.autoFix) === JSON.stringify({two:{jason:'outfits'}}) && b.changes.length === 1, 'Fix it for me: Prepare then sends autoFix {two: {jason: outfits}} with the change', JSON.stringify(b?.autoFix));
  }
  { const t = await real({prepare_check:()=>({status:409, json:{error:'npcwear_refused', who:'lucia', kind:'npcwear', why:'verify_failed', piece:null, detail:''}})}); t.type('skill:1:101', '71'); await t.prepare();
    ok(t.Q('.rev-bad') && !t.Q('.rev-bad [data-action="fixIt"]') && t.QA('.rev-bad [data-action="revFix"]').length >= 2, 'Fix it for me: a refusal no repair can mend keeps its own buttons (Show me, Try again)', deep(t.Q('.rev-bad')) + ' | ' + t.QA('.rev-bad button').map(b=>b.attrs['data-action']).join()); }

  // ---- 8. Prepare while something must be fixed: its words are on the page beside it, not only in a tip
  { const t = await real(), T = t.T; t.type('skill:0:2', '9x'); t.redraw(); await settle(2);
    const say = t.Q('.prep-cover .prep-say'); ok(say && deep(say).includes(fill(T.pcNotReady, {n:1})), 'Fix it for me: "Not ready: 1 to fix" stands on the page beside Prepare', deep(say)); }

  // ---- 9. a person put on with the clothes that come along as the Wear it now list: one plain sentence (ui/characters.js with the page's lookSay)
  { const h = createHarness(true); await settle(2); const T = h.sandbox.UI_COPY.en, esc = v => String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    let worn = 7, said = '', err = '';
    try {
      const base = {esc, icon:()=>'', face:()=>'', who:['Lucia', 'Jason'], blocked:()=>false, lang:()=>'en', trial:()=>'Trial', trialTag:()=>'trial', looks:()=>[], body:()=>null, redraw:()=>{}, changed:()=>{}, row:()=>({now:'own', problem:null}),
        seen:()=>false, marks:()=>0, wearsNow:()=>worn, lookSay:(n, name, k)=>fill(T[k > 0 ? 'fxLookWith' : 'fxLookWithout'], {who:['Lucia', 'Jason'][n], name, n:k, all:k})};
      const C = h.sandbox.CharactersTab(new Proxy(base, {get:(o, k)=>k in o ? o[k] : ()=>null}));   // the rest of the page: nothing
      C.npc(1, {name:'Dook', face:[['11223344', ST]], hair:[], body:[], outfit:[], dressed:false});
      said = C.review(1); worn = 0; said += ' || ' + C.review(1);
    } catch (e) { err = String(e?.stack || e).slice(0, 300); }
    ok(!err && said.includes(fill(T.fxLookWith, {who:'Jason', name:'Dook', n:7, all:7})) && said.split(' || ')[1].includes(fill(T.fxLookWithout, {who:'Jason', name:'Dook'})) && !said.split(' || ')[0].includes(fill(T.fxLookWithout, {who:'Jason', name:'Dook'})),
      'Fix it for me: the Review says "Jason becomes Dook, with 7 of 7 clothes"; "without clothes" only when none come along', err + said.slice(0, 500)); }
  // ---- 10. 2026-12-23 (REVIEW2): the page's new repairs are there (a plate another car has: New plate; a piece worn before a swap that does
  // not go on again: on again with Wear it now); the Review names those pieces by name, with that button, once the engine's check said yes
  { const h = createHarness(false); await settle(4); const F = h.sandbox.FixIt, P = h.sandbox.PrepCheck?.it, T = h.sandbox.UI_COPY.en, codes = new Set(F?.codes?.() || []);
    let line = '', up = '', err = '';
    try { up = P.lostLine([{who:'jason', piece:'c3eec7e4', name:'Chrome Hearts jeans', why:'slot_twice'}, {who:'jason', piece:'62660514', name:'Glasses', why:'too_many'}]);
      P._state.ok = P._host.sig(); P._state.lost = [{who:'lucia', piece:'c3eec7e4', name:'Chrome Hearts jeans', why:'slot_twice'}]; line = P.list(''); } catch (e) { err = String(e?.stack || e).slice(0, 300); }
    ok(!err && codes.has('plate:new') && codes.has('again:on') && up.includes(fill(T.pcAgain, {who:'Jason', pieces:'Chrome Hearts jeans, Glasses'})) && !up.includes('data-action')
      && line.includes(fill(T.pcAgain, {who:'Lucia', pieces:'Chrome Hearts jeans'})) && /rev-lost/.test(line),
      'Fix it for me: New plate and Wear it again are repairs; the Upload step and the Review name the clothes that do not go on again after a swap, by name', err + up + ' || ' + line.slice(0, 600)); }
  // ---- 11. 2026-12-23 round 4 (the owner): Upload is grey until the box is ticked: the words beside it say so; the line under it is for the other reasons
  { const u = createHarness(); u.scenario('upload'); await settle(2); const T = u.sandbox.UI_COPY.en, up = () => u.root.querySelector('[data-action="upload"]'), why = () => deep(u.root.querySelector('#up-off')).trim();
    const before = [up()?.disabled, why()], box = u.root.querySelector('#deleted'); let after = [];
    if (box) { box.checked = true; u.dispatch('change', box); await settle(2); after = [up()?.disabled, why()]; }
    const page = deep(u.root.querySelector('.actions') || u.root);
    ok(before[0] === true && page.includes(T.checkFirst) && before[1] === '' && after[0] === false && after[1] === '',
      'Upload: grey until the box is ticked, and the words beside it say so (checkFirst); no second line; ticked, Upload is on', JSON.stringify([before, after])); }
  console.log('PASS: Fix it for me: words, every code, every engine repair, the registry, five faults and Fix all, Undo exact and only its own part, repairs that go with their picks, the piercing, autoFix, Prepare\'s words, a person\'s clothes.');
};
