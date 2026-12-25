// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 BRIDGE: every pick counts at once, in the whole Character Studio (ui/look-builder.js take, ui/app.js
// lbWear / ozFig / figPieces, ui/outfits.js figWear, ui/npcwear.js ctx.fig). ui/selftest.cjs calls it with its harness:
//   const lookBuilderAtOnceChecks = () => require('./selftest.atonce.cjs')({createHarness, check, Element, STUDIO_JS, handOver});
// What is checked: the 450 ms timer alone puts a pick into /api/patch's body (the demo keeps it: window.SaveDemoSent); Undo takes it out; the
// Review's x takes it off the figure; a pick of Character Swap shows on the figure; two outfits saved go into two places; a ready outfit takes
// the place of the studio's clothes (one line, its Undo), and the old way only for one the figure can't show (said so); then a pick on the
// figure takes its place (said so); the Body box opens the character of the figure (Jason); Fix it for me and its Undo keep draft and changes
// the same; Prepare right after a pick holds it; all of that for the Outfits, Clothes and NPC clothes pages of the studio
module.exports = async function lookBuilderAtOnceChecks({createHarness, check, Element, STUDIO_JS, handOver}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', txt = el => deep(el).replace(/\s+/g, ' ').trim();
  const fill = (s, o) => String(s).replace(/\{(\w+)\}/g, (m, k)=>k in o ? String(o[k]) : m);
  const CS = ['look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'studio.locales.js', 'studio.js', 'ai-detect.js', 'sharehub.locales.js', 'sharehub.js'];
  // one studio of the demo, with the clothes of the Clothes page made of pieces the figure has (the demo's lists are made up apart)
  async function make(now = '', block = 0, lbIds = false) {
    const g = createHarness(true, new Map(), false, '&ch=1', false, [], [...STUDIO_JS, ...CS]); g.language('en');
    const D = g.sandbox.SaveDemo, byI = [new Map(), new Map()], idles = []; g.sandbox.requestIdleCallback = f => { idles.push(f); };   // (run by hand: idle work)
    g.sandbox.SaveDemo = {...D, wardrobe:(n, st)=>{ const r = D.wardrobe(n, st), list = Array.isArray(r) ? r : r?.items || [], M = g.sandbox.LookBuilder._state.wear[n]?.C?.map;
      const free = M ? plain(g, n) : demoFree(g, n); let k = 0;
      for (const x of list) if (x.item && k < free.length) { const [id, e] = free[k++]; x.item = id; x.slot = e.t.slot; byI[n].set(x.i, id); }
      return r; }, catalog:(...a)=>{ const r = D.catalog(...a); if ((!block && !lbIds) || a[0] !== 'outfits' || a[1] !== 0) return r; const x = JSON.parse(JSON.stringify(r)), L = x?.named?.items || [];
        if (lbIds) { const free = demoFree(g, 0); let k = 0; for (const it of [...(x.items || []), ...L]) if (Array.isArray(it.look)) for (const y of it.look) if (Array.isArray(y) && k < free.length) y[0] = free[k++][0]; }   // (the demo's outfits made of pieces the Look builder knows)
        for (const it of L.filter(y=>!y.have && !y.blocked).slice(0, block)) it.blocked = {code:'story_pieces', pieces:[]}; return x; }, create:id=>{ const f = {...D.create(id)}; if (!now) return f; f.state = JSON.parse(JSON.stringify(f.state));
      const row = f.state.slots?.[0]?.items?.find(i=>i.kind === 'characters' && i.inv === 0); if (row) Object.assign(row, typeof now === 'object' ? now : {now, clothes:true}); return f; }};
    g.scenario('clothing_names'); await settle(); g.click('#cat-lookbuilder'); await settle();
    const S = g.sandbox.LookBuilder._state;
    for (let k = 0; k < 30 && !(S.wear[0]?.C?.map && S.wear[1]?.C?.map); k++) { if (k === 2) { g.click('#cs-who-1'); await settle(); g.click('#cs-who-0'); } await settle(); }
    const Q = s=>g.root.querySelector(s), QA = s=>g.root.querySelectorAll(s);
    const force = (action, data = {}) => g.dispatch('click', new Element('button', {'data-action':action, ...Object.fromEntries(Object.entries(data).map(([k, v])=>['data-' + k, String(v)]))}, g.doc));
    const rl = () => txt(Q('#review-list')), wn = n => (rl().match(new RegExp(`Wear now: ${['Lucia', 'Jason'][n]} ·([^·]*)`)) || [])[1] || '';
    const due = async () => { const T = g.timeouts.filter(t=>t.ms === 450 && /settle/.test(String(t.fn))).at(-1); g.timeouts.length = 0; if (T) T.fn(); await settle(); await settle(); return !!T; };
    return {g, idles, S, LB:g.sandbox.LookBuilder, Q, QA, force, rl, wn, due, byI, U:g.sandbox.UI_COPY.en, nm:(n, id)=>S.wear[n].C.map.get(id)?.t.name || id};
  }
  // pieces the figure can wear as they are, that the save does not wear now
  function plain(g, n) {
    const S = g.sandbox.LookBuilder._state, M = S.wear[n]?.C?.map, now = new Set((S.wear[n]?.d?.wear?.on || []).map(k=>k[0]));
    return M ? [...M].filter(([id, x])=>x?.v && x.v.id === id && !x.v.why && !x.v.allow && x.v.o !== 'no' && /^[0-9a-f]{8}$/.test(x.t.slot || '') && !now.has(id) && !/adult|nude|naked/i.test(x.t.name || '')).filter(([, x])=>!x.v.npcw) : [];
  }
  // (the same before the figure has read its list: from the demo's own answer)
  function demoFree(g, n) {
    const d = g.sandbox.SaveDemoOutfitStudio(n, true), now = new Set((d?.wear?.on || []).map(k=>k[0])), out = [];
    for (const t of d?.tiles || []) for (const v of t.v || []) if (/^[0-9a-f]{8}$/.test(v.id || '') && !v.why && !v.allow && v.o !== 'no' && /^[0-9a-f]{8}$/.test(t.slot || '') && !now.has(v.id) && !v.npcw && !/adult|nude|naked/i.test(t.name || '')) out.push([v.id, {t, v}]);
    return out;
  }
  const at = (g, n, slot, not = []) => plain(g, n).find(([id, x])=>x.t.slot === slot && !not.includes(id))?.[0] || '';
  const TOP = '025dd593', LEGS = '7b3af719', SHOES = '85fc2386';
  const shop = async T => { const {g, Q, force} = T; force('csGo', {cat:'shop'}); await settle();
    const b0 = Q('#ward-search'); if (b0) { b0.value = 'crop top'; g.dispatch('input', b0); } await settle();
    if (Q('.bx-hit[data-action="wardColours"]')) g.click('.bx-hit[data-action="wardColours"]'); await settle(); };
  const tickOf = T => T.QA('[data-wearpiece]').find(b=>T.byI[0].has(Number(b.attrs['data-wearpiece'].split(':')[1]))) || null;

  // ---- 1. the Clothes page's "Wear it now": the figure wears it, the 450 ms timer alone puts it into the changes and into what Prepare sends
  { const T = await make(), {g, S, QA, wn, due, byI, nm} = T;
    await shop(T);
    const box = tickOf(T), i = box ? Number(box.attrs['data-wearpiece'].split(':')[1]) : -1, id = byI[0].get(i) || '';
    check(box && id && !('checked' in box.attrs), 'At once (Clothes): in the studio “Wear it now” is there for a piece the figure can wear, not ticked', [QA('[data-wearpiece]').length, id]);
    if (box) { box.checked = true; g.dispatch('change', box); await settle(); }
    const tick = () => QA('[data-wearpiece]').find(b=>b.attrs['data-wearpiece'] === `0:${i}`);
    check(S.look[0].wear.some(k=>k[0] === id) && tick() && 'checked' in tick().attrs && !wn(0).includes(nm(0, id)) && S.due[0],
      'At once (Clothes): ticked, the figure wears it at once (the Look builder’s draft) and the tick stays on; it waits for its moment', [S.look[0].wear, wn(0), S.due, id, tick()?.attrs, T.LB.wears(S.h, 0, id)]);
    const fired = await due();
    check(fired && wn(0).includes(nm(0, id)) && !S.due[0], 'At once (Clothes): the 450 ms timer alone puts it into the changes (the Review: Wear now)', [fired, wn(0)]);
    const t2 = tick(); if (t2) { t2.checked = false; g.dispatch('change', t2); await settle(); await due(); }
    check(!S.look[0].wear.some(k=>k[0] === id) && !wn(0).includes(nm(0, id)) && tick() && !('checked' in tick().attrs), 'At once (Clothes): ticked off, it comes off the figure and out of the changes', [S.look[0].wear, wn(0)]);
    const t3 = tick(); if (t3) { t3.checked = true; g.dispatch('change', t3); await settle(); await due(); }
    g.click('[data-action="patch"]'); await settle();
    const sent = JSON.stringify(g.sandbox.SaveDemoSent || null);
    check(sent.includes(id) && /wearNow/.test(sent), 'At once (Clothes): ... and what Prepare sends holds it (/api/patch’s wearNow)', sent.slice(0, 300)); }

  // ---- 2. Prepare right after a pick (no moment to wait): the pick goes along. Clothes, NPC clothes
  { const T = await make(), {g, byI} = T;
    await shop(T); const box = tickOf(T), id = box ? byI[0].get(Number(box.attrs['data-wearpiece'].split(':')[1])) : '';
    if (box) { box.checked = true; g.dispatch('change', box); }
    g.click('[data-action="patch"]'); await settle();
    const sent = JSON.stringify(g.sandbox.SaveDemoSent || null);
    check(id && sent.includes(id), 'At once: Prepare pressed right after a pick on the Clothes page takes it along', [id, sent.slice(0, 200)]); }
  const nwKit = T => { const M = T.S.wear[0].C.map; return T.QA('[data-action="nwPick"][data-who="0"]').map(b=>b.attrs['data-kit']).find(k=>M.has(k) && !M.get(k).v.why && !M.get(k).v.allow) || ''; };
  { const T = await make(), {g, QA, force} = T;
    force('csCat', {to:'npcclothes'}); await settle(); for (let k = 0; k < 10 && !QA('[data-action="nwPick"]').length; k++) await settle();
    const kit = nwKit(T);
    force('nwPick', {kit, who:0}); g.click('[data-action="patch"]'); await settle();
    const sent = JSON.stringify(g.sandbox.SaveDemoSent || null);
    check(kit && sent.includes(kit), 'At once: Prepare pressed right after an NPC clothes pick takes it along', [kit, sent.slice(0, 200)]); }

  // ---- 3. Undo, Redo, the Review's x, Fix it for me and its Undo, Character Swap: the figure, the buttons and the changes stay the same
  { const T = await make(), {g, S, LB, QA, force, wn, nm} = T, F = g.sandbox.FixIt, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    const a = at(g, 0, SHOES);
    force('csCat', {to:'npcclothes'}); await settle(); for (let k = 0; k < 10 && !QA('[data-action="nwPick"]').length; k++) await settle();
    await LB.take(H(), 0, 'piece', {id:a}); await handOver(g, settle);
    check(a && wn(0).includes(nm(0, a)), 'At once: a piece put on from a page of the studio is in the changes a moment later', wn(0));
    g.click('#cs-undo'); await settle(); await handOver(g, settle);
    check(!S.look[0].wear.some(k=>k[0] === a) && !wn(0).includes(nm(0, a)), 'At once: the studio’s Undo takes it off the figure and out of the changes', [S.look[0].wear, wn(0)]);
    g.click('#cs-redo'); await settle(); await handOver(g, settle);
    check(S.look[0].wear.some(k=>k[0] === a) && wn(0).includes(nm(0, a)), 'At once: Redo puts it on again, and in the changes', wn(0));
    force('revDrop', {rev:'lw:0'}); await settle(); await settle();
    check(!S.look[0].wear.some(k=>k[0] === a) && !wn(0) && !LB.wears(S.h, 0, a), 'At once: the Review’s x takes it off the figure too', [S.look[0].wear, wn(0)]);
    const kit = nwKit(T), btn = () => QA(`[data-action="nwPick"][data-who="0"][data-kit="${kit}"]`)[0];
    force('nwPick', {kit, who:0}); await settle(); await handOver(g, settle);
    check(kit && S.look[0].wear.some(k=>k[0] === kit) && btn()?.attrs['aria-pressed'] === 'true' && wn(0).includes(nm(0, kit)) && !g.sandbox.SaveDemoSent,
      'At once (NPC clothes): Put it on puts it on the figure and into the changes (Wear now), its button says it is on', [kit, wn(0), btn()?.attrs['aria-pressed']]);
    const r = await F.run('fix:drop', {kind:'wearnow', fix:{who:'lucia', piece:kit}}, {t:k=>k, tv:k=>k, esc:x=>x, after:()=>{}}); await settle(); g.click('#cs-who-0'); await settle();
    check(r?.ok && !wn(0).includes(nm(0, kit)) && !S.look[0].wear.some(k=>k[0] === kit) && btn()?.attrs['aria-pressed'] === 'false', 'At once: Fix it for me takes it out of the changes, and off the figure and its button', [r?.ok, wn(0), S.look[0].wear]);
    r?.undo?.(); await settle(); g.click('#cs-who-0'); await settle();
    check(wn(0).includes(nm(0, kit)) && S.look[0].wear.some(k=>k[0] === kit) && btn()?.attrs['aria-pressed'] === 'true', 'At once: ... and its Undo puts it back in both', [wn(0), S.look[0].wear]);
    force('nwPick', {kit, who:0}); await settle(); await handOver(g, settle);
    check(!S.look[0].wear.some(k=>k[0] === kit) && !wn(0).includes(nm(0, kit)) && btn()?.attrs['aria-pressed'] === 'false', 'At once (NPC clothes): pressed again, it comes off the figure and out of the changes', wn(0));
    force('chPick', {who:0, look:'vicki'}); await settle(); g.click('#cs-who-0'); await settle();
    check(S.look[0].face === 'vicki', 'At once: a look picked in Character Swap is on the figure', S.look[0].face);
    force('chPick', {who:0, look:'vicki'}); await settle(); g.click('#cs-who-0'); await settle();
    check(S.look[0].face === '', 'At once: ... and off it again with its own press there', S.look[0].face); }

  // ---- 4. a ready outfit (Outfits page): it takes the place of the studio's clothes, with one line and its Undo; the old way only for one the
  // figure can't show, said so; a later pick on the figure takes the old one's place, said so too
  { const T = await make(), {g, S, LB, Q, force, rl, wn, nm, U} = T, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    const top = at(g, 0, TOP), legs = at(g, 0, LEGS), shoes = at(g, 0, SHOES), asked = [];
    g.sandbox.SaveDemoAnyPiece = body => { asked.push(body.text); return {ok:true, items:[], person:null, parts:[], more:0, said:[], unknown:[], npc:[], outfits:[{code:'X', who:0, name:'Test outfit', look:null, lookGone:false, left:0, problem:null,
      items:[top, legs].map(id=>({id, state:'44e21c90', way:'shop', who:0, name:nm(0, id)}))}]}; };
    await LB.take(H(), 0, 'piece', {id:shoes}); await handOver(g, settle);
    force('csGo', {cat:'outfits'}); await settle();
    const card = () => Q('#oz-c-p17'), on = () => /\bon\b/.test(card()?.attrs.class || '');
    force('ozWear', {id:'p17'}); await settle(); await settle();
    check(asked.length === 1 && S.look[0].wear.map(k=>k[0]).sort().join() === [top, legs].sort().join() && S.look[0].dressed === false,
      'At once (Outfits): Wear now puts the ready outfit’s own pieces on the figure, in place of the clothes picked there (the shoes)', [asked, S.look[0].wear, [top, legs, shoes]]);
    check(wn(0).includes(nm(0, top)) && wn(0).includes(nm(0, legs)) && !wn(0).includes(nm(0, shoes)),
      'At once (Outfits): ... and into the changes at once, as Wear it now', rl().slice(0, 300));
    const said = String(S.msg?.text || ''), name = (said.match(/clothes of (.*?) are on/) || [])[1] || '';
    check(S.msg?.n === 0 && name && said.startsWith(fill(U.wnOneClothes, {who:'Lucia', name, button:U.generate})) && S.msg.act?.some(a=>a[1] === 'lkbTakeBack') && on(),
      'At once (Outfits): one line says it (with Undo), and its card says it is on', [said, card()?.attrs.class]);
    force('ozWear', {id:'p17'}); await settle(); await settle();
    check(S.look[0].wear.map(k=>k[0]).join() === shoes && wn(0).includes(nm(0, shoes)) && !wn(0).includes(nm(0, top)) && !on(), 'At once (Outfits): pressed again, the clothes of before come back on the figure and in the changes', [S.look[0].wear, wn(0)]);
    // most ready outfits have a piece nothing can show (underwear and the like): the figure's way when the rest dresses her, that one named
    g.sandbox.SaveDemoAnyPiece = () => ({ok:true, items:[], parts:[], outfits:[{who:0, name:'Most', items:[...[top, legs].map(id=>({id, state:'44e21c90', way:'shop', who:0, name:nm(0, id)})), {id:'abcdef12', state:'44e21c90', way:'none', name:'Odd piece'}]}]});
    force('ozWear', {id:'p17'}); await settle(); await settle();
    check(S.look[0].wear.map(k=>k[0]).sort().join() === [top, legs].sort().join() && String(S.msg?.text || '').includes(fill(U.wnLeftOut, {list:'Odd piece'})) && on(),
      'At once (Outfits): a ready outfit with one piece nothing can show: the rest goes on the figure, that one is named', [S.look[0].wear, S.msg?.text]);
    force('ozWear', {id:'p17'}); await settle(); await settle();
    check(S.look[0].wear.map(k=>k[0]).join() === shoes && !on(), 'At once (Outfits): ... and off again', S.look[0].wear);
    g.sandbox.SaveDemoAnyPiece = () => ({ok:true, items:[], parts:[], outfits:[{who:0, name:'Odd', items:[{id:'abcdef12', state:'44e21c90', way:'none', name:'Odd piece'}, {id:shoes, state:'44e21c90', way:'shop', name:nm(0, shoes)}]}]});
    force('ozWear', {id:'p17'}); await settle(); await settle(); await settle();
    const line = txt(g.root), nm2 = (line.match(new RegExp(U.brgNoFigGave.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace('{who}', 'Lucia').replace('{name}', '(.+?)').replace(/\{/g, '\\{'))) || [])[1] || '';   // (2026-12-23 ONEFIG: its words say it is in the changes, the figure shows what it can draw)
    check(on() && !wn(0) && S.look[0].wear.length === 0 && nm2 && line.includes(fill(U.brgNoFigGave, {name:nm2, who:'Lucia'})),
      'At once (Outfits): an outfit the figure can’t show goes in the way it always did, the figure’s clothes give way, and the card says so', [on(), wn(0), S.look[0].wear, line.slice(0, 200)]);
    await LB.take(H(), 0, 'piece', {id:shoes}); await handOver(g, settle);
    // 2026-12-23 ONEFIG (the lead: a pick on top must not throw the outfit away): a piece picked on top (nothing off, not "only these") keeps the
    // outfit worn the old way; Prepare sends both, the outfit first (engine/test_outfit_chain.py: the made save wears both after a game save)
    const page = txt(g.root), gone = (page.match(/Lucia no longer wears (.*?) now/) || [])[1] || '';
    force('patch'); await settle(); await settle();
    const sent = g.sandbox.SaveDemoSent || {}, pre = (sent.changes || []).find(c=>c.src === 'preset' && c.inv === 0), wn0 = (sent.wearNow || []).find(x=>x.inv === 0);
    check(!gone && pre && pre.wear != null && wn0 && wn0.only === false && wn0.on.some(k=>k[0] === shoes) && !wn0.off.length,
      'At once: a pick on top of an outfit worn the old way keeps that outfit (no line that it gave way); Prepare sends the outfit (its wear) and the pick on top', [gone, pre, wn0]); }

  // ---- 5. two outfits saved go into two places; the Body box opens the character of the figure (Jason)
  { const T = await make(), {g, S, LB, rl} = T, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    await LB.take(H(), 0, 'piece', {id:at(g, 0, TOP)}); await handOver(g, settle);
    g.click('#lkb-outfit'); await settle(); await settle();
    await LB.take(H(), 0, 'piece', {id:at(g, 0, TOP, [S.look[0].wear[0]?.[0]])}); await handOver(g, settle);
    g.click('#lkb-outfit'); await settle(); await settle();
    check(/Outfit editor for Lucia\s+·\s+2 outfit places/.test(rl()), 'At once: two different outfits saved one after the other go into two outfit places', rl().slice(0, 300));
    g.click('#cs-who-1'); await settle();
    g.dispatch('click', new Element('button', {'data-action':'lkbBody'}, g.doc)); await settle();
    check(g.sandbox.BodyPage?.who?.() === 1, 'At once: the Body box opens Body sliders on the character of the figure (Jason)', g.sandbox.BodyPage?.who?.()); }
  // ---- 6. nothing picked: the figure shows the person the save has on now (Vicki), with the clothes worn now; Character Swap set to the own look: her own
  { const T = await make('vicki'), {g, S, LB, force} = T;
    S.npc[0] = new Map([['vicki', {}]]); g.click('#cs-who-0'); await settle();
    const f1 = LB.figure(S.h, 0);
    const now = (S.wear[0].d.wear?.on || []).map(k=>k[0]).filter(id=>/^[0-9a-f]{8}$/.test(id)), shown = (f1?.pieces || []).filter(p=>p.slot);   // (the figure's own models of the pieces; the hair has no place)
    check(S.look[0].face === '' && f1?.npc === 'vicki' && now.length > 0 && shown.length === now.length, 'At once: nothing picked, the figure shows the person the save has on now (Vicki), in the clothes worn now', [S.look[0].face, f1?.npc, now, shown]);
    force('chPick', {who:0, look:'own'}); await settle(); g.click('#cs-who-0'); await settle();
    const f2 = LB.figure(S.h, 0);
    check(g.sandbox.CharactersTab && S.look[0].face === '' && f2?.npc === '', 'At once: Character Swap set to her own look: the figure shows Lucia herself', [f2?.npc]);
    // 2026-12-23 (the lead's live try): then the person the save has on is put on again in the studio (a card, a friend's code). The other pick stayed in
    // the changes, and the save got the own look (or the other person) while the figure showed Vicki; and the body sliders of the code stayed out
    const ch = S.h.ch(), H = () => Object.assign({}, S.h, {shown:()=>true, stay:true}), other = (S.h.looks?.(0) || []).find(l=>l.id === 'mandy') ? 'mandy' : '', bar = ch.body.table().find(s=>s.opts.length > 1);
    check(ch.pick(0) === 'own' && T.rl().includes('Back to Lucia') && ch.body.why(0) === 'own', 'At once: “Back to Lucia” is in the changes, the body can’t change with it', [ch.pick(0), T.rl().slice(0, 200)]);
    force('lkbLook', {id:'vicki'}); await settle(); await T.due();
    check(S.look[0].face === 'vicki' && !ch.pick(0) && !T.rl().includes('Back to Lucia') && !S.trouble[0], 'At once: Vicki picked in the studio, whom the save has on: “Back to Lucia” is out of the changes again', [S.look[0].face, ch.pick(0), T.rl().slice(0, 200), S.trouble[0]]);
    if (other) { force('chPick', {who:0, look:other}); await settle(); g.click('#cs-who-0'); await settle();
      force('lkbLook', {id:'vicki'}); await settle(); await T.due();
      check(S.look[0].face === 'vicki' && !ch.pick(0) && !/→ Mandy/.test(T.rl()), 'At once: the same with another person picked: that one is out of the changes', [ch.pick(0), T.rl().slice(0, 200)]); }
    force('lkbLook', {id:'vicki'}); await settle(); await T.due(); force('chPick', {who:0, look:'own'}); await settle(); g.click('#cs-who-0'); await settle();
    const code = {name:'', look:'vicki', list:[], parts:[{how:'body', kind:'body', id:'body', name:'Body shape', shape:{[bar.id]:bar.opts.at(-1)[1]}}]};
    const r = await LB.take(H(), 0, 'set', code); await handOver(g, settle);
    check(r?.ok && !r.miss?.length && !r.note && !ch.pick(0) && ch.body.kit(0, bar.id) === bar.opts.at(-1)[1], 'At once: a friend’s code with that person and body sliders over “Back to Lucia”: the sliders go in too, nothing is left out', [r, ch.pick(0), ch.body.kit(0, bar.id)]);
    S.look[0].face = ''; force('chPick', {who:0, look:'own'}); await settle(); g.click('#cs-who-0'); await settle();
    const q = await LB.take(H(), 0, 'parts', {rows:code.parts}); await handOver(g, settle);
    check(q && !q.ok && /Back to Lucia/.test(q.why || '') && !/\bown\b/.test(q.why || ''), 'At once: a body code alone over “Back to Lucia”: the reason in plain words', q);
    // ... and the way back stands beside the figure: “Back to Lucia” by the chip of the person on now; pressed it is Character Swap's own pick, once more it is out
    force('chPick', {who:0, look:'own'}); await settle(); g.click('#cs-who-0'); await settle();
    const own = () => T.Q('#lkb-own'), t0 = [txt(T.Q('#lkb-nowchip')), txt(own()), own()?.attrs['aria-pressed']];
    check(!ch.pick(0) && t0[0].includes('Vicki') && t0[1] === 'Back to Lucia' && t0[2] === 'false' && own().attrs.title, 'At once: beside the chip of the person on now stands “Back to Lucia”, with what comes back', t0);
    g.click('#lkb-own'); await settle();
    check(ch.pick(0) === 'own' && T.rl().includes('Back to Lucia') && own()?.attrs['aria-pressed'] === 'true' && !T.Q('#lkb-nowchip') && LB.figure(S.h, 0)?.npc === '', 'At once: pressed, it is in the changes and the figure is Lucia herself', [ch.pick(0), T.rl().slice(0, 160), LB.figure(S.h, 0)?.npc]);
    g.click('#lkb-own'); await settle();
    check(!ch.pick(0) && !T.rl().includes('Back to Lucia') && T.Q('#lkb-nowchip'), 'At once: pressed once more, it is out again', [ch.pick(0), T.rl().slice(0, 160)]);
    force('lkbLook', {id:'vicki'}); await settle(); await T.due(); check(!own(), 'At once: with a person picked here there is no such button (that pick comes off by its own x)', S.look[0].face);
    const T0 = await make(''); check(!T0.Q('#lkb-own'), 'At once: with her own look on the button is not there'); }
  // ---- 7. costume pieces: never sent to Wear it now (the engine refuses them: npc_only); the chip and the foot say they go in only with
  // "Save as an outfit", and that button puts them in a saved outfit (allow), so nothing is a dead end
  { const T = await make(), {g, S, LB, Q, rl, wn, nm, U} = T, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    const M = S.wear[0].C.map, cos = [...M].find(([id, x])=>x?.v?.id === id && x.v.allow && /^[0-9a-f]{8}$/.test(x.v.state || '') && /^[0-9a-f]{8}$/.test(x.t.slot || '') && !/adult|nude|naked/i.test(x.t.name || ''))?.[0] || '';
    g.click('#lkb-f-cos'); await settle();
    const way = fill(U.brgCostumeWay, {button:U.wnOutfit});
    check(Q('#lkb-f-cos')?.attrs.title?.includes(way) && txt(Q('#lkb-cos-why')).includes(way), 'At once (costume pieces): the chip says they go in only with “Save as an outfit”', Q('#lkb-f-cos')?.attrs.title);
    const r = cos ? await LB.take(H(), 0, 'piece', {id:cos}) : null; await handOver(g, settle);
    const foot = txt(Q('#lkb-state'));
    check(cos && r?.ok && S.look[0].wear.some(k=>k[0] === cos) && !wn(0).includes(nm(0, cos)) && foot.includes(fill(U.brgCostumeLeft, {button:U.wnOutfit, list:(foot.match(/: (.*)\.$/) || [])[1] || '?'})) && foot.includes(nm(0, cos)) && Q('#lkb-outfit'),
      'At once (costume pieces): one picked is on the figure, never in Wear it now; the foot names it with the button that puts it in', [cos, wn(0), foot]);
    if (Q('#lkb-outfit')) g.click('#lkb-outfit'); await settle(); await settle();
    check(/Outfit editor for Lucia/.test(rl()), 'At once (costume pieces): “Save as an outfit” puts it into an outfit place', rl().slice(0, 300));
    g.click('[data-action="patch"]'); await settle();
    const sent = JSON.stringify(g.sandbox.SaveDemoSent || null), wnSent = JSON.stringify(g.sandbox.SaveDemoSent?.wearNow || null);
    check(sent.includes(cos) && !wnSent.includes(cos), 'At once (costume pieces): Prepare sends it in the saved outfit, not in Wear it now', [sent.slice(0, 300)]); }

  // ---- 7b. a pasted whole outfit whose trousers are a costume piece (seen live 2026-12-23: "Something has to stay on. Keep one piece.", nothing could be
  // prepared): the trousers worn now stay on under them, the other clothes worn now come off by name, the rest of the outfit goes on
  { const T = await make(), {g, S, LB, Q, nm, U} = T, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true}), X = S.wear[0].C;
    const LEG = ['7b3af719', '69705384'], now = (S.wear[0].d.wear?.on || []).map(k=>({id:k[0], slot:k[2] || X.map.get(k[0])?.t.slot || ''})), legsNow = now.filter(x=>LEG.includes(x.slot)).map(x=>x.id);
    const cos = at(g, 0, LEGS, now.map(x=>x.id)), cv = X.map.get(cos)?.v, was = cv && {allow:cv.allow, why:cv.why};      // (the demo list has no costume trousers: one of its own is made one)
    if (cv) { cv.allow = true; cv.why = 'unverified_garment'; }
    const top = at(g, 0, TOP, now.map(x=>x.id)), shoes = at(g, 0, SHOES, now.map(x=>x.id));
    const set = {list:[{id:cos, state:'44e21c90'}, {id:top, state:'44e21c90'}, {id:shoes, state:'44e21c90'}], left:[], ids:[cos, top, shoes], look:'', name:'Pasted'};
    const r = cos ? await LB.take(H(), 0, 'set', set) : null; await handOver(g, settle);
    const ask = S.h.wearNowAsked(0), on = (ask?.on || []).map(k=>k[0]), off = (ask?.off || []).map(k=>k[0]), foot = txt(Q('#lkb-state'));
    check(cos && r?.ok && legsNow.length > 0 && S.look[0].bare === true && ask && !ask.only && on.includes(top) && on.includes(shoes) && !on.includes(cos) && !legsNow.some(id=>off.includes(id) || on.includes(id)),
      'At once (pasted outfit with costume trousers): the rest goes on, never "only", and the trousers worn now stay on under them', [cos, legsNow, ask]);
    const others = now.filter(x=>x.slot && !LEG.includes(x.slot) && !['75eb6957', '3edc3c10'].includes(x.slot) && ![top, shoes].includes(x.id)).map(x=>x.id);
    check(others.length > 0 && others.every(id=>off.includes(id)), 'At once (pasted outfit with costume trousers): the other clothes worn now come off, each by name', [others, off]);
    check(foot.includes(nm(0, cos)) && foot.includes(U.wnOutfit), 'At once (pasted outfit with costume trousers): the foot names them and the way they go in', foot);
    // the same outfit with trousers that go in: only the outfit stays on, as before
    if (cv) Object.assign(cv, was); const legs = at(g, 0, LEGS, [cos, ...now.map(x=>x.id)]);
    await LB.take(H(), 0, 'set', {...set, list:[{id:legs, state:'44e21c90'}, ...set.list.slice(1)], ids:[legs, top, shoes]}); await handOver(g, settle);
    const b2 = S.h.wearNowAsked(0);
    check(b2?.only === true && b2.on.map(k=>k[0]).sort().join() === [legs, top, shoes].sort().join() && !b2.off.length, 'At once (pasted outfit): with trousers that go in only the outfit stays on', b2); }

  // ---- 8. a pasted outfit (takeSet): a piece worn now that the shelf has as "can't be picked" is not put on the figure (it would never be asked for), it is named
  { const T = await make(), {S, LB} = T, Q = T.Q, H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    const now = (S.wear[0].d.wear?.on || []).map(k=>k[0]).find(id=>S.wear[0].C.map.get(id)), e = now ? S.wear[0].C.map.get(now) : null, was = e?.v.why;
    if (e) e.v.why = 'story_garment';
    const top = at(T.g, 0, TOP), legs = at(T.g, 0, LEGS);
    const r = e ? await LB.take(H(), 0, 'set', {list:[{id:now, state:'44e21c90', name:'Worn piece'}, {id:top, state:'44e21c90'}, {id:legs, state:'44e21c90'}], left:[], ids:[now, top, legs], look:'', name:'Pasted'}) : null;
    if (e) e.v.why = was;
    check(e && r?.ok && !S.look[0].wear.some(k=>k[0] === now) && S.look[0].wear.some(k=>k[0] === top) && String(S.msg?.text || '').includes('Worn piece'),
      'At once (pasted outfit): a piece worn now that can’t be picked is named as left out, not put on the figure', [now, S.look[0].wear, S.msg?.text]); }

  // ---- 9. the quiet check: a moment after the last pick the engine looks at the edit once (Review closed, studio open); its refusal shows in
  // the foot with Fix it for me; nothing changed: no second ask; while a pick waits: none
  { const T = await make(), {g, S, LB, Q} = T, P = g.sandbox.PrepCheck.it, PH = P._host, asked = [], H = () => Object.assign({}, S.h, {shown:()=>true, stay:true});
    const a = at(g, 0, SHOES);
    Object.assign(PH, {MOCK:false, lib:()=>false, slot:()=>'sdimg_SAVEDATASARC0001', ask:async b=>{ asked.push(b); return {ok:false, code:'wearnow_refused', who:'lucia', kind:'wearnow', piece:a, why:'npc_only', fix:{do:'drop', who:'lucia', piece:a, part:'wearnow'}}; }});
    const timers = () => g.timeouts.filter(t=>t.ms === 1500);
    g.timeouts.length = 0;
    await LB.take(H(), 0, 'piece', {id:a}); await settle();
    check(!timers().length, 'At once (quiet check): not while the pick still waits for its moment', timers().length);
    await handOver(g, settle);
    const t1 = timers();
    check(t1.length === 1 && !asked.length, 'At once (quiet check): once the pick is in the changes, one check waits 1.5 s', [t1.length, asked.length]);
    g.timeouts.length = 0; t1.at(-1)?.fn(); await settle(); await settle();
    const clash = txt(Q('#lkb-clash'));
    check(asked.length === 1 && JSON.stringify(asked[0]).includes(a) && clash.startsWith(T.U.brgClash.split('{')[0]) && Q('#lkb-clash [data-action="fixIt"]'), 'At once (quiet check): the engine is asked once, for the edit as it is; its refusal is in the foot at once, with Fix it for me', [asked.length, clash]);
    g.click('#cs-who-0'); await settle();
    check(!timers().length && asked.length === 1, 'At once (quiet check): nothing changed since: no second check', [timers().length, asked.length]);
    // first-time users #9: what may come off after the next save in the game shows in the foot as soon as the check knows it, with its button
    PH.ask = async b=>{ asked.push(b); return {ok:true, late:[{who:'lucia', kits:[{kit:a, name:'Court shoes'}]}]}; };
    await LB.take(H(), 0, 'piece', {id:at(g, 0, TOP)}); await handOver(g, settle);
    const t2 = timers(); g.timeouts.length = 0; t2.at(-1)?.fn(); await settle(); await settle();
    const late = txt(Q('.lkb-late'));
    check(asked.length === 2 && !Q('#lkb-clash') && late.startsWith(fill(T.U.pcLate, {who:'Lucia', pieces:''}).split(':')[0]) && Q('.lkb-late [data-action="fixIt"]'),
      'At once (quiet check): a change asks again; what may come off after the next save is said in the foot at once, with its button (#9)', [asked.length, late]); }
  // ---- 10. OLD-1: "Put them back" (picks of before) and "a newer save: Download" are SEEN in the studio: no rule of the studio's or the
  // Look builder's styles hides them or what holds them (only the Trial note is hidden there), and they stand above the figure (grid area kept)
  { const T = await make(), {g, Q} = T, fs = require('fs'), path = require('path'), css = ['studio.css', 'look-builder.css'].map(f=>fs.readFileSync(path.join(__dirname, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')).join('\n');
    const none = [...css.matchAll(/([^{}@]+)\{([^{}]*)\}/g)].filter(m=>/display\s*:\s*none/.test(m[2])).flatMap(m=>m[1].split(',').map(x=>x.trim()));
    const has = (el, simple) => (simple.match(/[.#][\w-]+/g) || []).every(t=>t[0] === '#' ? el.attrs?.id === t.slice(1) : String(el.attrs?.class || '').split(/\s+/).includes(t.slice(1)))
      && !(/:empty/.test(simple) && el.children.length) && !(simple.match(/:not\(([^)]*)\)/g) || []).some(n=>has(el, n.slice(5, -1)));
    const chain = el => { const out = []; for (let x = el; x; x = x.parent) out.push(x); return out; };
    const hiddenBy = el => none.filter(sel=>{ const parts = sel.split(/\s*>\s*|\s+/).filter(Boolean); let at = 0; const up = chain(el);
      for (const x of up) { if (!x || at >= parts.length) break; const want = parts[parts.length - 1 - at]; if (has(x, want)) at++; else if (at === 0) return false; } return at === parts.length && up.some(x=>has(x, parts.at(-1))); });
    const H = Object.assign({}, T.S.h, {shown:()=>true, stay:true});
    await T.LB.take(H, 0, 'piece', {id:at(g, 0, TOP)}); await handOver(g, settle);
    g.scenario('vehicles'); await settle(); g.scenario('clothing_names'); await settle(); g.click('#cat-lookbuilder'); await settle();
    const kept = Q('#lkb-kept'), trial = Q('.lkb-trialnote');
    check(kept && Q('#sto-app')?.querySelector('#lkb-keeps #lkb-kept') && !hiddenBy(kept).length && trial && hiddenBy(trial).length && /\.sto-figcol \.lkb-keeps\{grid-area:kept/.test(css) && (css.match(/"kept/g) || []).length >= 3,
      'At once (OLD-1): in the studio “Put them back” is there and no style hides it (only the Trial note is hidden), in its own row above the figure at every width', [!!kept, kept && hiddenBy(kept), trial && hiddenBy(trial)]);
    g.click('#lkb-kept-go'); await settle();
    check(!Q('#lkb-kept') && T.S.look[0].wear.length > 0, 'At once (OLD-1): Put them back works in the studio', T.S.look[0].wear);
    // (whole rounds played live, 2026-12-23) picks the save HAS now are done: a later pick over them must not say they are "still here"
    g.click('#lkb-clear'); await settle(); const on = (T.S.wear[0].d.wear.on || []).find(k=>k[2] === TOP) || (T.S.wear[0].d.wear.on || [])[0], took = T.S.look[0].wear.length;
    T.S.kept = {at:5, slot:'x', sides:[{n:0, kits:[[on[0], on[1]]], parts:[], shape:null, face:'', npc:null, count:1, code:''}]}; T.S.keptMin = undefined;
    g.click('#cs-c-shoes'); await settle(); const first = !!Q('#lkb-kept');
    const other = [...T.S.wear[0].d.tiles.filter(x=>x.slot === on[2]).flatMap(x=>x.v)].find(v=>v.id !== on[0] && !v.allow && !v.why);
    await T.LB.take(Object.assign({}, T.S.h, {shown:()=>true, stay:true}), 0, 'piece', {id:other?.id}); await handOver(g, settle);
    check(!took && !first && T.S.look[0].wear.some(k=>k[0] === other?.id) && !Q('#lkb-kept'), 'At once (OLD-1): what the save has is not offered again, also not after another piece was picked over it', [took, first, on, other?.id, T.S.look[0].wear]); }
  // (whole rounds played live, 2026-12-23) an NPC built from IDs, or an exact street person, that the save has on now: not "still here" either
  for (const has of [true, false]) { const st = '44e21c90', T = await make({now:'mixed', clothes:false, pieces:['1b5cb616', '9489247f', ...(has ? ['9a20772d'] : [])]}), {g, Q} = T;
    T.S.kept = {at:6, slot:'x', sides:[{n:0, kits:[], parts:[], shape:null, face:'', npc:{face:[['9489247f', st], ['9a20772d', st]], hair:[['1b5cb616', st]], body:[], outfit:[], dressed:false, name:'Club dancer 75'}, count:1, code:''}]};
    T.S.keptMin = undefined; g.click('#cs-c-shoes'); await settle();
    check(!!Q('#lkb-kept') === !has && (T.S.kept === null) === has, has ? 'At once (OLD-1): an NPC from IDs that the save has on is done: no line' : 'At once (OLD-1): ... one that is not on (a piece of the face is missing) is still offered', txt(Q('#lkb-kept'))); }
  // ---- 11. OLD-2: NPC clothes in the studio always speak of the studio's person (also after its own Lucia / Jason was pressed on the old page)
  { const T = await make(), {g, S, QA, force} = T;
    force('nwWho', {who:1}); await settle();   // (as on the old page: its own switch on Jason)
    force('csCat', {to:'npcclothes'}); await settle(); for (let k = 0; k < 10 && !QA('[data-action="nwPick"]').length; k++) await settle();
    const whos = () => [...new Set(QA('#sto-page [data-action="nwPick"]').map(b=>b.attrs['data-who']))].join();
    check(S.n === 0 && whos() === '0', 'At once (OLD-2): the studio on Lucia: NPC clothes shows Lucia’s pieces and puts them on Lucia, though its own switch was on Jason', [S.n, whos()]);
    g.click('#cs-who-1'); await settle();
    const kit = QA('#sto-page [data-action="nwPick"]').map(b=>b.attrs['data-kit']).find(k=>S.wear[1].C.map.get(k) && !S.wear[1].C.map.get(k).v.why && !S.wear[1].C.map.get(k).v.allow) || '';
    if (kit) { force('nwPick', {kit, who:1}); await settle(); }
    check(S.n === 1 && whos() === '1' && kit && S.look[1].wear.some(k=>k[0] === kit) && !S.look[0].wear.some(k=>k[0] === kit), 'At once (OLD-2): switched to Jason in the studio: NPC clothes follows, and a pick goes on Jason', [S.n, whos(), kit]);
    force('csGo', {cat:'face'}); await settle(); force('csCat', {to:'npcclothes'}); await settle();
    check(S.n === 1 && whos() === '1', 'At once (OLD-2): back on NPC clothes the studio stays on Jason (the page never turns it round)', [S.n, whos()]); }
  // ---- 11b. (lead, seen live) the studio turned to Jason by something else than its own buttons (a pasted code, a look, an NPC of his): Outfits and the
  // Clothes shop open for Jason, they never turn the studio back to the person they were on; their own Lucia / Jason still turns it
  { const T = await make(), {S, Q, force} = T, on = () => [S.n, Q('#sto-app')?.dataset.who || Q('#sto-app')?.attrs?.['data-who'] || ''];
    force('csCat', {to:'outfits'}); await settle(); force('csCat', {to:'clothing'}); await settle(); force('csGo', {cat:'face'}); await settle();
    const was = S.n; T.LB._state.n = 1; T.S.h?.render?.(); await settle(); const a = on();
    force('csCat', {to:'clothing'}); await settle(); const b = on(); force('csCat', {to:'outfits'}); await settle(); const c = on(); force('csGo', {cat:'hair'}); await settle(); const d = on();
    check(was === 0 && [a, b, c, d].every(x=>x[0] === 1), 'At once (OLD-2): turned to Jason by a pasted code or a look, Clothes shop and Outfits stay on Jason', [was, a, b, c, d]);
    force('csCat', {to:'outfits'}); await settle(); force('ozWho', {who:0}); await settle(); const e = on(); force('csGo', {cat:'hair'}); await settle();
    check(e[0] === 0 && S.n === 0, 'At once (OLD-2): the Lucia / Jason buttons of a hosted page still turn the whole studio', [e, on()]); }
  // ---- 11c. (lead, seen live) a top picked under a closed shirt can't be seen: the words stand on the figure, not under it, and one press takes the shirt off
  { const T = await make(), {S, Q, force, nm} = T, say = () => Q('#lkb-say'), words = () => txt(say());
    force('csGo', {cat:'tops'}); await settle(); const over = at(T.g, 0, 'f3c4b861'), top = at(T.g, 0, TOP);
    force('lkbWear', {id:over}); await settle(); const first = words();
    force('lkbWear', {id:top}); await settle(); const two = words(), btn = Q('#lkb-overoff'), up = say()?.parentNode?.attrs?.class || say()?.parent?.attrs?.class || '';
    check(over && top && !/worn over/.test(first) && two.includes(nm(0, over)) && /worn over/.test(two) && txt(btn).includes(nm(0, over)) && up === 'lkb-lines',
      'At once: a top picked under a closed shirt: the figure says which piece is worn over it, with a button', [first, two, txt(btn), up]);
    if (btn) T.g.click('#lkb-overoff'); await settle();
    check(!S.look[0].wear.some(k=>k[0] === over) && S.look[0].wear.some(k=>k[0] === top) && !say(), 'At once: ... one press takes that shirt off, the new top stays on, the words go', [S.look[0].wear, words()]);
    force('lkbWear', {id:over}); await settle(); check(!/worn over/.test(words()), 'At once: a shirt put on over a top says nothing', words());
    T.LB._state.msg = {n:0, kind:'ok', text:'x'}; T.S.h?.render?.(); await settle(); const had = !!say(); if (had) T.g.click('#lkb-say-x'); await settle();
    check(had && !say(), 'At once: the x of the words takes them away', [had]); }
  // ---- 12. #8: the studio's numbers count THIS person: NPC clothes picked for Jason (the old way, before the studio) show on Jason's
  // badge only, and as many as the Review's NPC clothes row for him
  { const T = await make(), {g, Q, QA, force, rl} = T, X = g.sandbox.PrepCheck.it._host.test(), NW = X.NW;
    force('csCat', {to:'npcclothes'}); await settle(); for (let k = 0; k < 10 && !QA('[data-action="nwPick"]').length; k++) await settle();
    const st = NW.state(), kits = (NW.info ? ['e71417a8', '4004d49f', '2bef8f94', 'c3eec7e4'] : []).filter(k=>NW.info(k)).slice(0, 2);
    NW.restore({...st, pick:[[], kits.map(k=>[k, '44e21c90'])]}); g.click('#cs-who-0'); await settle();
    const badge = () => Number(String(Q('#cs-c-people .sto-badge')?.textContent || '0').trim()) || 0;
    const rev = () => { const m = rl().match(/Jason[^·]*NPC[^·]*·[^0-9]*?(\d+)\s*$/m); return (rl().match(new RegExp('(' + kits.map(k=>NW.name(k)).filter(Boolean).join('|') + ')', 'g')) || []).length; };
    check(kits.length === 2 && badge() === 0, 'At once (#8): on Lucia the NPC clothes badge counts none of Jason’s picks', [kits, badge()]);
    g.click('#cs-who-1'); await settle();
    check(badge() === 2 && rev() === 2, 'At once (#8): on Jason the badge says 2, as many as the Review names', [badge(), rev(), rl().slice(0, 300)]); }
  // ---- 13. #34: "Put this NPC on Lucia" in AI Detection: the studio opens with one line ON TOP (above the figure) of what was put on, with
  // Undo; the studio has a way to AI Detection ("Find from a photo"). LOOKBUILDER-10: the top Undo / Redo are off when there is nothing to undo
  { const T = await make(), {g, S, LB, Q, force} = T, h = S.h, off = id => !!Q('#' + id) && 'disabled' in Q('#' + id).attrs;
    check(off('cs-undo') && off('cs-redo'), 'At once (LOOKBUILDER-10): nothing picked yet: the top Undo and Redo are off', [off('cs-undo'), off('cs-redo')]);
    const photo = Q('#cs-photo');
    check(photo && photo.attrs['data-action'] === 'edCat' && photo.attrs['data-cat'] === 'aidetect' && txt(photo) === T.U.brgPhoto, 'At once (#34): the studio’s bar has “Find from a photo”, which opens AI Detection', photo && txt(photo));
    g.click('#cs-photo'); await settle();
    check(!Q('#sto-app') && Q('#ecat-pane-aidetect') && !('hidden' in Q('#ecat-pane-aidetect').attrs), 'At once (#34): ... and it does', !!Q('#sto-app'));
    const r = await LB.take(h, 0, 'person', {look:'vicki', name:'Vicki'}); await settle(); await settle();
    const msg = Q('#lkb-msg');
    check(r?.ok && Q('#sto-app') && msg && msg.parent?.attrs?.id === 'lkb-keeps' && txt(msg).startsWith(fill(T.U.wnOnePut, {name:'Vicki', who:'Lucia', button:T.U.generate}).split('.')[0]) && Q('#lkb-keeps #lkb-takeback') && !Q('#lkb-build #lkb-msg'),
      'At once (#34): after “Put this NPC on Lucia” the studio opens with its line on top, above the figure, with Undo', [r?.ok, msg?.parent?.attrs?.id, msg && txt(msg)]);
    check(!off('cs-undo') && off('cs-redo'), 'At once (LOOKBUILDER-10): after a change Undo is on, Redo still off', [off('cs-undo'), off('cs-redo')]);
    g.click('#lkb-takeback'); await settle(); await settle();
    check(S.look[0].face === '' && !Q('#lkb-msg'), 'At once (#34): its Undo takes the person off again', S.look[0].face);
    g.click('#cs-undo'); await settle(); g.click('#cs-undo'); await settle();
    check(off('cs-undo') && !off('cs-redo'), 'At once (LOOKBUILDER-10): undone to the start: Undo off, Redo on', [off('cs-undo'), off('cs-redo')]); }
  // ---- 14. REVIEW-7: no place can make room: the line says why and one press opens My wardrobe of that character (never words alone)
  { const T = await make(), {g, Q, QA, force} = T;
    force('csGo', {cat:'outfits'}); await settle();
    const all = []; (function walk(x) { if (!x) return; if (/^oz-c-n\d/.test(x.attrs?.id || '')) all.push(x.attrs.id.slice(5)); for (const c of x.children || []) walk(c); })(g.root);
    const nid = all[0] || '';
    force('ozSwap', {id:nid, slot:'00000000'}); await settle();
    const fx = Q('#oz-fix'), go = fx?.querySelector('[data-action="ozFixGo"]');
    check(nid && fx && txt(fx).includes(T.U.ozRoomNone) && go && txt(go).includes(T.U.brgShowMine), 'At once (REVIEW-7): no room for a new outfit: the line says why, with “Show my wardrobe”', [nid, fx && txt(fx)]);
    if (go) { g.dispatch('click', go); await settle(); }
    check(g.sandbox.OutfitsPage._state.tab === 'mine' && !Q('#oz-fix'), 'At once (REVIEW-7): ... one press opens My wardrobe', g.sandbox.OutfitsPage._state.tab);
    const os = require('fs').readFileSync(require('path').join(__dirname, 'outfit-studio.js'), 'utf8'), oz = require('fs').readFileSync(require('path').join(__dirname, 'outfits.js'), 'utf8');
    check(/emptyFix\(h, n, d, o\)\.length \? emptyFix\(h, n, d, o\) : \[\{act:'ozTab', data:\{tab:'mine'\}/.test(os) && !/h\.toast\(h\.t\('ozKeepNo'\)/.test(oz) && !/picked\(h\.t\('ozRoomNone'\)\)/.test(oz) && !/S\.did = null; h\.toast\(r\.why/.test(oz),
      'At once (REVIEW-7): no toast alone is left for ozKeepNo / ozRoomNone / a repair that could not, and Create’s “list full” always has a button'); }
  // ---- 15. ROUND5 B1: costume pieces left out stand in the Review by name, with the one press "Save as an outfit"
  { const T = await make(), {g, S, LB, Q, rl} = T, H = Object.assign({}, S.h, {shown:()=>true, stay:true});
    const M = S.wear[0].C.map, cos = [...M].find(([id, x])=>x?.v?.id === id && x.v.allow && /^[0-9a-f]{8}$/.test(x.v.state || '') && /^[0-9a-f]{8}$/.test(x.t.slot || '') && !/adult|nude|naked/i.test(x.t.name || ''))?.[0] || '';
    await LB.take(H, 0, 'piece', {id:cos}); await handOver(g, settle);
    const left = Q('#brg-left-0'), nm = T.nm(0, cos);
    check(cos && left && txt(left).includes(nm) && left.querySelector('[data-action="brgCosSave"]'), 'At once (ROUND5 B1): a costume piece left out is in the Review by name, with “Save as an outfit”', left && txt(left));
    g.dispatch('click', left.querySelector('[data-action="brgCosSave"]')); await settle(); await settle();
    check(/Outfit editor for Lucia/.test(rl()) && !Q('#brg-left-0'), 'At once (ROUND5 B1): ... its press puts it in a saved outfit, and the line goes', rl().slice(0, 200)); }
  // ---- 16. ROUND5 B2: the foot is never green while the Review has something to fix; Prepare does not open the Review over the studio
  { const T = await make(), {g, S, LB, Q} = T, P = g.sandbox.PrepCheck.it, PH = P._host, H = Object.assign({}, S.h, {shown:()=>true, stay:true});
    await LB.take(H, 0, 'piece', {id:at(g, 0, SHOES)}); await handOver(g, settle);
    P._state.eng = {x:P.norm({code:'wearnow_refused', who:'lucia', kind:'wearnow', piece:at(g, 0, SHOES), why:'npc_only'}), raw:{}, sig:PH.sig(), from:'check'}; g.click('#cs-who-0'); await settle();
    const foot = txt(Q('#lkb-state'));
    check(foot === fill(T.U.brgFix, {n:1}) && !/\bok\b/.test(Q('#lkb-state').attrs.class) && Q('#lkb-fixgo')?.attrs['data-action'] === 'lkbReview', 'At once (ROUND5 B2): the foot says how many to fix, with Show me (not green)', [foot, Q('#lkb-state')?.attrs.class]);
    await LB.take(H, 0, 'piece', {id:at(g, 0, TOP)}); P._state.eng = {...P._state.eng, sig:'*demo*'}; g.click('[data-action="patch"]'); await settle(); await settle();
    check(!Q('#review')?.open && Q('#sto-app'), 'At once (ROUND5 B2): Prepare with something to fix leaves the Review shut in the studio (its foot says it)', !!Q('#review')?.open); }
  // ---- 17. ROUND5 B3: a greyed ready outfit the figure's way can dress her is no dead end in the studio: not grey, "1 pieces stay off", Wear now
  // puts the rest on and names that piece, pressed again it comes off; one it can't dress stays grey
  { const T = await make('', 2), {g, S, Q, force, wn, nm} = T, top = at(g, 0, TOP), legs = at(g, 0, LEGS);
    const ask = [], ans = {};
    g.sandbox.SaveDemoFigLeft = async b => { ask.push(b); return {outfits:ans}; };
    force('csGo', {cat:'outfits'}); await settle();
    const all = []; (function walk(x) { if (!x) return; if (/^oz-c-n\d/.test(x.attrs?.id || '') && /\boff\b/.test(x.attrs.class || '')) all.push(x.attrs.id.slice(5)); for (const c of x.children || []) walk(c); })(g.root);
    const [k1, k2] = all; Object.assign(ans, {[k1?.slice(1)]:{off:['abcdef12'], names:['Odd piece'], dress:true}, [k2?.slice(1)]:{off:['abcdef13'], names:['Other'], dress:false}});
    T.g.sandbox.SaveDemoFigLeft = async b => { ask.push(b); return {outfits:ans}; };
    g.click('#cs-who-1'); await settle(); g.click('#cs-who-0'); await settle(); await settle();
    const c1 = () => Q('#oz-c-' + k1), c2 = () => Q('#oz-c-' + k2);
    check(k1 && k2 && ask.length === 1 && !/\boff\b/.test(c1()?.attrs.class || '') && txt(c1()).includes(fill(T.U.brgStayOff, {n:1})) && /\boff\b/.test(c2()?.attrs.class || ''),
      'At once (ROUND5 B3): asked once; a greyed outfit the figure can dress is no longer grey and says “1 pieces stay off”; one it can’t dress stays grey', [k1, k2, ask.length, c1()?.attrs.class, c2()?.attrs.class]);
    force('ozOpen', {id:k1}); await settle();
    check(txt(Q('#pop-card') || g.root).includes(fill(T.U.brgStayOffNames, {list:'Odd piece'})), 'At once (ROUND5 B3): its open card names the piece that stays off');
    g.sandbox.SaveDemoAnyPiece = () => ({ok:true, items:[], parts:[], outfits:[{who:0, name:'Greyed', items:[...[top, legs].map(id=>({id, state:'44e21c90', way:'shop', who:0, name:nm(0, id)})), {id:'abcdef12', state:'44e21c90', way:'none', name:'Odd piece'}]}]});
    force('ozWear', {id:k1}); await settle(); await settle();
    check(S.look[0].wear.map(k=>k[0]).sort().join() === [top, legs].sort().join() && String(S.msg?.text || '').includes(fill(T.U.wnLeftOut, {list:'Odd piece'})) && /\bon\b/.test(c1()?.attrs.class || ''),
      'At once (ROUND5 B3): Wear now puts the rest on the figure and names the piece left off', [S.look[0].wear, S.msg?.text]);
    force('ozWear', {id:k1}); await settle(); await settle();
    check(!S.look[0].wear.length && !/\bon\b/.test(c1()?.attrs.class || ''), 'At once (ROUND5 B3): pressed again it comes off', S.look[0].wear); }
  // ---- 2026-12-23 (ATONCE) YOUR HAIR BEFORE in the studio: one card first on the Hair shelf, alone (it takes the other hair picks away), in the
  // box with its x, in the changes at once, to Prepare as barber {lucia: {before: true}}; another hair pick takes it away; a share code leaves it out
  { const T = await make(), {g, S, LB, force, due} = T;
    for (let k = 0; k < 20 && !S.h?.barber?.()?.data; k++) await settle();
    const bd = S.h?.barber?.()?.data, c0 = (bd?.characters || []).find(c=>c.key === 'lucia');
    if (c0) c0.before = {current:{style:'ec0326d7'}, names:{style:'Your old style'}};
    const st = (bd?.offer?.lucia?.style || []).map(o=>o.id).filter(i=>/^[0-9a-f]{8}$/.test(i) && i !== c0?.current?.style?.id);
    force('lkbHair', {slot:'hair', src:'bb', id:st[0] || '04978c49'}); await settle();
    force('lkbHairBefore'); await settle();
    const h1 = JSON.stringify(S.look[0].hair);
    force('lkbHair', {slot:'hair', src:'bb', id:st[1] || 'a187dec1'}); await settle();
    const h2 = S.look[0].hair;
    check(h1 === '{"before":true}' && h2.before !== true && !!h2.hair, 'Hair before (studio): the card goes back alone (the other hair pick is gone); another hairstyle picked takes it away ' + JSON.stringify([h1, h2]));
    force('lkbHairBefore'); await settle(); await due();
    const h3 = JSON.stringify(S.look[0].hair);
    g.click('[data-action="patch"]'); await settle();
    const sent = g.sandbox.SaveDemoSent ? JSON.stringify(g.sandbox.SaveDemoSent) : '';
    check(c0 && h3 === '{"before":true}' && /"barber":\{"lucia":\{"before":true\}\}/.test(sent), 'Hair before (studio): in the changes at once, Prepare sends barber {lucia: {before: true}} ' + sent.slice(Math.max(0, sent.indexOf('"barber"')), sent.indexOf('"barber"') + 120) + ' ' + h3);
    const lbSrc = require('fs').readFileSync(require('path').join(__dirname, 'look-builder.js'), 'utf8');
    check(/const left = \[[^\n]*S\.look\[n\]\.hair\.before === true \? \[h\.t\('bbBefore'\)\]/.test(lbSrc), 'Hair before (studio): a share code leaves it out and says so (its "left out" line names it)'); }
  // ---- 18. one piece, one name: the open card of a ready outfit names its pieces as the Look builder does (the share window's way)
  { const T = await make('', 0, true), {g, LB, QA, force} = T;
    force('csGo', {cat:'outfits'}); await settle();
    const cards = []; (function walk(x) { if (!x) return; if (/^oz-c-[pn]\d/.test(x.attrs?.id || '')) cards.push(x.attrs.id.slice(5)); for (const c of x.children || []) walk(c); })(g.root);
    for (const id of cards.slice(0, 20)) { force('ozOpen', {id}); await settle(); if (QA('.shx-pcode').length) break; }
    // 2026-12-24 Custom Build (rule 14: only XO codes are given out): a piece's button holds our XO1 code of that one piece (data-code), no number
    // of the game; the piece is read out of the code and the code is checked by making it again (ui/xo-codes.js)
    const X = g.sandbox.XOCodes, ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ', BASE = '44e21c90';
    const one = code => { const m = /^XO1-L-([0-9A-Z-]+)$/.exec(code || ''); if (!m || !X) return null;
      const bits = [...m[1].replace(/-/g, '')].map(z=>ABC.indexOf(z).toString(2).padStart(5, '0')).join(''); let at = 0; const num = k => { const v = parseInt(bits.slice(at, at + k) || '0', 2); at += k; return v; }, hex = () => num(32).toString(16).padStart(8, '0');
      if (num(5) !== 1) return null; num(1); if (num(1)) return null; const id = hex(); let st = BASE; if (num(1)) { const w = num(4); st = w === 15 ? hex() : X.WAYS?.[w] || ''; }
      return X.make(0, [[id, st]]) === code ? id : null; };
    const codes = QA('.shx-pcode').map(b=>[one(b.attrs['data-code']), b.attrs['data-name'], b.attrs['data-code'], 'data-id' in b.attrs]), same = codes.filter(([id])=>id && LB.pieceName(0, id));
    check(codes.length && codes.every(([id, , , old])=>id && !old) && same.length && same.every(([id, nm])=>nm === LB.pieceName(0, id)), 'At once: the open card of a ready outfit names its pieces with the Look builder’s names (one piece, one name), each with our XO1 code of it', codes.slice(0, 6)); }
  // ---- 19. the greyed outfits are asked once while the studio is idle (the person on the figure first, then the other), not when Outfits opens;
  // one that can't dress the character says why and what to do instead
  { const T = await make('', 2), {g, idles, Q, force} = T, ask = [];
    g.sandbox.SaveDemoFigLeft = async b => { ask.push(b.who); return {outfits:{}}; };
    for (let k = 0; k < 4 && idles.length; k++) { const f = idles.shift(); await f(); await settle(); }
    check(ask.join() === '0,1', 'At once (fig_left): asked while idle, Lucia then Jason, once each', ask.join());
    force('csGo', {cat:'outfits'}); await settle(); g.click('#cs-who-1'); await settle(); g.click('#cs-who-0'); await settle();
    check(ask.join() === '0,1', 'At once (fig_left): Outfits and the person switch ask nothing again', ask.join());
    const all = []; (function walk(x) { if (!x) return; if (/^oz-c-n\d/.test(x.attrs?.id || '') && /\boff\b/.test(x.attrs.class || '')) all.push(x.attrs.id.slice(5)); for (const c of x.children || []) walk(c); })(g.root);
    const T2 = await make('', 2), ans = {}; T2.g.sandbox.SaveDemoFigLeft = async () => ({outfits:ans});
    T2.force('csGo', {cat:'outfits'}); await settle();
    const ids = []; (function walk(x) { if (!x) return; if (/^oz-c-n\d/.test(x.attrs?.id || '') && /\boff\b/.test(x.attrs.class || '')) ids.push(x.attrs.id.slice(5)); for (const c of x.children || []) walk(c); })(T2.g.root);
    Object.assign(ans, {[ids[0]?.slice(1)]:{off:['abcdef12'], names:['Odd'], dress:false, why:['story_garment']}, [ids[1]?.slice(1)]:{off:['abcdef13'], names:['Other'], dress:false, why:['npc_only']}});
    T2.g.click('#cs-who-1'); await settle(); T2.g.click('#cs-who-0'); await settle(); await settle();
    const t1 = txt(T2.Q('#oz-c-' + ids[0])), t2 = txt(T2.Q('#oz-c-' + ids[1]));
    check(ids.length === 2 && !t1.includes(T.U.brgDoGame) && /story/i.test(t1) && t2.includes(T.U.brgDoCreate) && /\boff\b/.test(T2.Q('#oz-c-' + ids[0]).attrs.class), 'At once (fig_left): a greyed outfit that can’t dress her stays grey and says what to do instead (Create your outfit; a story outfit’s own line already says it)', [t1, t2]); }
  console.log('PASS: every pick of the Character Studio (Clothes, NPC clothes, ready outfits) on its one figure and in the changes at once: the timer alone, Prepare at once, Undo, Redo, the Review’s x, Fix it for me and its Undo, Character Swap, a ready outfit in place of the clothes and its Undo, the old way said so, two outfit places, the Body box, the person the save has on, costume pieces only as a saved outfit, a pasted outfit’s worn piece named, the quiet check');
};
