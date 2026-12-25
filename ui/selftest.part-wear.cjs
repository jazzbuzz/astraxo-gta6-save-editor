// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-24 Custom Build: EVERY CARD OF THE BIG LIST ON AND OFF (ui/part-wear.js, ui/look-wear.js, ui/look-builder.js; the owner: "press everything",
// "I press square 9 and square 6 ... they all got clicked", "We can easily remove, put, change"). ui/selftest.cjs calls it:
//   const partWear = part => require('./selftest.part-wear.cjs')({createHarness, check, STUDIO_JS, ozServer}, part);     part: 0 the woman's cards, 1 the man's, 'rules'
// alone: node tools/page_parts.cjs <tree> --part partWearWomanChecks (partWearManChecks, partWearRuleChecks); PW_ALL=1 names every fault, not only the first
// The real page code with the real list (engine/allparts.py parts(), 18+ off and on), no network. For the woman and for the man every card that fits is
// pressed once: it is on (LookBuilder.api.onNow at its place: that card and no other), it is in what goes into the save with its very state, and on the
// figure's list; pressed off it is gone, and the draft is the one of before. Then the rules one by one.
const path = require('path'), {spawnSync} = require('child_process');
module.exports = async function partWearChecks({createHarness, check:one, STUDIO_JS, ozServer}, part) {
  const check = (ok, name, more) => { if (process.env.PW_ALL && !ok) console.log('BAD  ' + name + '  ' + JSON.stringify(more)?.slice(0, 700)); else one(ok, name, more); };
  const ROOT = path.join(__dirname, '..'), J = x => JSON.stringify(x), copy = x => JSON.parse(J(x)), WHO = ['lucia', 'jason'], BASE = '44e21c90';
  const py = spawnSync(process.env.PYTHON || 'python', ['-X', 'utf8', '-B', '-c', 'import sys, json; sys.path.insert(0, "engine"); import allparts as A; print(json.dumps([A.parts(False), A.parts(True)], separators=(",", ":")))'],
    {cwd:ROOT, maxBuffer:96 << 20, encoding:'utf8', env:{...process.env, GSE_OFFLINE:'1', PYTHONIOENCODING:'utf-8'}, windowsHide:true});
  let LIST = null; try { LIST = JSON.parse(py.stdout); } catch { /* said below */ }
  check(LIST?.[0]?.cards?.length > 5000 && LIST[1].cards.length > LIST[0].cards.length, 'Part wear: the engine gives the big list (18+ off and on)', py.stderr?.slice(0, 400) || py.error?.message); if (!LIST) return;

  // the own head pieces of both (engine/headcodes.py owns()), as the read of the parts of others gives them
  const own = (...k) => Object.fromEntries(['378ad10c', 'ea24b45e', '864b03ae', '7c50ad43', '83a664e7', '96edae5c', 'f87ba513', '83bc550a', 'bc5d1108', '3817131d', '44925bfd'].map((p, i)=>[p, [k[i], BASE]]));
  const OWN = {lucia:own('144e6ee3', '9b098d4e', 'c3705dc9', '2e50b2e8', '5305781b', '9a20772d', 'adb206b7', 'b9691420', '776b20b8', '492eee75', '07d27af3'), jason:own('1ffa54dc', '90355d25', 'cce8414e', '025f155a', '5d08bce5', '9bb292b4', 'bf43d9dd', 'ca00e972', 'bdbfef4d', 'b9bab173', '25789079')};
  const D0 = createHarness().sandbox, parts = {characters:WHO.map(who=>({who, look:'own', on:[], also:[], codes:copy(OWN[who]), own:copy(OWN[who])})), offer:{lucia:[], jason:[]}};
  const answer = {outfit_studio:b=>D0.SaveDemoOutfitStudio(b.who, true), all_parts:b=>LIST[b.adult ? 1 : 0], all_pics:()=>({gt:[], x:[]}), all_pick:()=>({pieces:[], clothes:[]}), all_people:()=>({groups:[], people:[], faces:[], ideas:[]}),
    look_parts:()=>copy(parts), barber:()=>D0.SaveDemo.barber?.() || {}, cosmetics:()=>D0.SaveDemoCosmetics?.() || {}};
  const CH1 = createHarness(true, new Map(), false, '&ch=1').sandbox.SaveDemo.create('edit').state;
  const t = await ozServer('edit', {more:[...STUDIO_JS, 'look-builder.locales.js', 'body-tattoos.js', 'look-parts.locales.js', 'look-parts.js', 'npc-parts.locales.js', 'npc-parts.js', 'npc-data.js', 'part-wear.js', 'npc-places.locales.js', 'npc-places.js'], answer, state:x=>{ for (const k of Object.keys(x)) delete x[k]; Object.assign(x, copy(CH1)); }}), {r} = t;
  const flush = () => new Promise(ok=>setImmediate(ok)), settle = async (n = 16) => { for (let k = 0; k < n; k++) await flush(); };
  const LB = r.sandbox.LookBuilder, A = LB.api, S = A.S, LW = r.sandbox.LookWear;
  r.click('#cat-lookbuilder'); await settle(40);
  const h = S.h; await A.listWait(h); await settle();
  const P = A.listNow(); check(h && P?.cards.length === LIST[0].cards.length && !!A.headNow(h, 0), 'Part wear: the page has the list and the own head pieces', [P?.cards.length, !!A.headNow(h, 0)]); if (!P) return;

  const run = fn => A.run(h, fn), clean = n => { Object.assign(S.look[n], A.blank()); delete S.look[n].kept; delete S.look[n].stack; delete S.look[n].own; delete S.look[n].plain; S.hist[n] = []; S.redo[n] = []; S.extra[n].clear(); };
  const at = (n, c) => run(()=>A.onNow(h, n).get(c.cat) || []), wants = n => run(()=>A.wants(h, n)), fig = n => run(()=>A.figure(h, n)), fits = (c, n) => r.sandbox.NpcData.fits(c, n, false) && r.sandbox.NpcData.open(c, c.start, n);
  // 2026-12-24 NO DEAD ENDS: the cards the page offers (fit, no under-layer, a version that goes on: NpcData.any) and the version a press puts on (NpcData.first)
  const ND = r.sandbox.NpcData, offered = (c, n) => ND.fits(c, n, false) && !(c.flags & 4) && ND.any(c, n), startOf = (c, n) => ND.first(c, n);
  const put = (n, c, k, o) => { let why = ''; const step = A.step(l=>{ why = r.sandbox.PartWear.put(A, h, n, l, c, c.version(k ?? startOf(c, n)), o); }); return {why, step}; };
  const quick = {...A, redraw:()=>{}}, off = (n, c) => r.sandbox.PartWear.offCard(quick, h, n, c), isOwn = (n, v) => Object.values(OWN[WHO[n]]).some(k=>k[0] === v.id && k[1] === v.state);      // (quick: the page is not drawn after each one)
  const side = async n => { LB.side(n); const me = A.wearData(h, n); if (me?.loading) await me.wait; await settle(); };
  const by = (n, re, cat) => P.cards.find(c=>re.test(c.model) && fits(c, n) && (!cat || c.cat === cat)), codes = n => S.look[n].wear.map(k=>k[0]);

  // ---- 1. every card of both characters: on alone at its place, into the save with its state, off again: as before
  for (const n of [0, 1].filter(n=>n === part)) {
    await side(n);
    const bad = {lit:[], more:[], save:[], figure:[], off:[], why:[], first:[]}, L = P.cards.filter(c=>offered(c, n)); let k = 0; const t0 = Date.now();
    const fit = P.cards.filter(c=>ND.fits(c, n, false) && !(c.flags & 4)), moved = L.filter(c=>startOf(c, n) !== c.start);
    for (const c of L) {
      const f = startOf(c, n); if (!(f >= 0 && ND.open(c, f, n)) || ND.open(c, c.start, n) && f !== c.start) bad.first.push(c.i + ' ' + c.model + ' ' + f);
      clean(n); const was = J(S.look[n]), v = c.version(f), p = put(n, c);
      if (p.why) { bad.why.push(c.i + ' ' + c.model + ': ' + p.why); continue; }
      const on = at(n, c), mine = isOwn(n, v); if (!on.some(x=>x.card === c && x.id === v.id && x.state === v.state && (mine ? x.own : x.src === 'pick'))) bad.lit.push(c.i + ' ' + c.model); if (new Set(on.map(x=>x.card)).size !== 1) bad.more.push(c.i + ' ' + c.model + ': ' + on.length);
      if (mine) { if (wants(n).want || off(n, c).ok) bad.save.push('own ' + c.i); continue; }                             // (the own face, brows: nothing to change, and they can't come off)
      const W = wants(n); if (!W.want?.on.some(x=>x[0] === v.id && x[1] === v.state) || W.left.length) bad.save.push(c.i + ' ' + c.model + ' ' + W.left.join());
      if (k++ % 9 === 0) { const F = fig(n); if (!F.pieces.some(x=>x.item === v.id || c.look) && !(c.look && F.npc === c.look)) bad.figure.push(c.i + ' ' + c.model); }
      const o = off(n, c); if (!o.ok || at(n, c).some(x=>x.card === c && x.src === 'pick') || J(S.look[n]) !== was || wants(n).want) bad.off.push(c.i + ' ' + c.model + ' ' + J(S.look[n]) + ' was ' + was);
    }
    clean(n); const s = x => x.slice(0, 5);
    check(!bad.first.length && L.length < fit.length && L.every(c=>fits(c, n) || moved.includes(c)), `Part wear (${WHO[n]}): the page offers ${L.length} of the ${fit.length} cards for this body (the others can't go on in this save); a press starts with the card's own version when it goes on, else the first open one (${moved.length} cards)`, [s(bad.first), bad.first.length]);
    check(L.length > 2500 && !bad.lit.length && !bad.why.length, `Part wear (${WHO[n]}): every one of ${L.length} cards goes on with one press (${Math.round((Date.now() - t0) / 100) / 10} s)`, [s(bad.lit), s(bad.why), bad.lit.length, bad.why.length]);
    check(!bad.more.length, `Part wear (${WHO[n]}): only the pressed card is lit at its place`, [bad.more.length, s(bad.more)]);
    check(!bad.save.length, `Part wear (${WHO[n]}): each one is in what goes into the save, with its state`, [bad.save.length, s(bad.save)]);
    check(!bad.figure.length, `Part wear (${WHO[n]}): and on the figure’s list (every ninth asked)`, [bad.figure.length, s(bad.figure)]);
    check(!bad.off.length, `Part wear (${WHO[n]}): pressed again it is gone, everything as before (the own clothes, too), nothing for the save`, [bad.off.length, s(bad.off)]);
  }

  if (part !== 'rules') return;

  // ---- 2. two cards of one place: the new one in place of the old one, in every place of the list
  for (const n of [0, 1]) { await side(n); const bad = [], cats = [...new Set(P.cards.map(c=>c.cat))]; let k = 0;
    for (const p of cats) { const L = P.cards.filter(c=>c.cat === p && fits(c, n) && !(c.flags & 4)); if (L.length < 2) continue; k++; clean(n); put(n, L[0]); put(n, L[1]);
      const on = at(n, L[1]); if (on.length !== 1 || on[0].card !== L[1]) bad.push(p + ' ' + L[0].model + ' ' + L[1].model + ' ' + on.length); }
    clean(n); check(k > 40 && !bad.length, `Part wear (${WHO[n]}): in each of ${k} places the second card takes the place of the first`, bad.slice(0, 6)); }

  // ---- 2b. 2026-12-24 (the owner: "when the face is black, the body has to be the same color ... Apply to all"): every face of the list brings the body's skin of
  // its colour by itself, or the own body has it already; one button switches it; the face gone, the own body is back
  const MONSTER_HEADS = [1, 4];      // the fast demon; the alien, the boss, the exploder and the slow demon
  for (const n of [0, 1]) { await side(n); const L = P.cards.filter(c=>c.key === 'x:faces-heads' && fits(c, n) && !(c.flags & 4)), bad = [], k = {with:0, same:0, monster:0}, on = () => (wants(n).want?.on || []).map(x=>x[0]), off = () => (wants(n).want?.off || []).map(x=>x[0]);
    for (const c of L) { const v = c.version(c.start); if (isOwn(n, v)) continue; clean(n); put(n, c); const F = P.skinFor(n, v.id), a = run(()=>A.skinOf(h, n)), W = on();
      // (the heads of the demons and the alien, models sc_*: no human body colour is theirs, so none comes along and no button asks)
      if (/^sc_/.test(c.model)) { k.monster++; if (F || a?.can || a?.on || W.length !== 1) bad.push('monster ' + c.i + ' ' + W); } else if (F?.same) { k.same++; if (a.can || !a.same || W.length !== 1) bad.push('same ' + c.i); } else if (F) { k.with++; if (!a.on || !a.can || W.length !== 3 || W[1] !== F.torso[0] || W[2] !== F.legs[0]) bad.push('with ' + c.i + ' ' + W); } else bad.push('no answer ' + c.i + ' ' + v.id); }
    check(L.length > (n ? 880 : 580) && !bad.length && k.with > 350 && k.same > 150 && k.monster === MONSTER_HEADS[n], `Part wear (${WHO[n]}): every one of ${L.length} faces brings the body in its colour (${k.with}), or the own body has it (${k.same}), or is a monster's and brings none (${k.monster})`, [L.length, k, bad.slice(0, 6)]);
    const face = L.find(c=>P.skinFor(n, c.version(c.start).id)?.tone === '#5f4238'), tan = L.find(c=>P.skinFor(n, c.version(c.start).id)?.same && !isOwn(n, c.version(c.start))), F = P.skinFor(n, face.version(face.start).id), B = () => run(()=>A.skinOf(h, n));
    clean(n); put(n, face); const names = wants(n).want.on.map(x=>x[2].name); check(new Set(names).size === 2 && names[1] === names[2] && names[1] && !/\{/.test(names[1]), `Part wear (${WHO[n]}): the arms and legs are named as one thing`, names);
    A.redraw(); await settle(); check(r.root.querySelector('#lkb-skin')?.attrs['aria-pressed'] === 'true', `Part wear (${WHO[n]}): the button beside the face is on`, r.root.querySelector('#lkb-skin')?.attrs);
    A.step(l=>{ l.skin = false; }); check(!B().on && on().length === 1 && fig(n).skin?.upper, `Part wear (${WHO[n]}): switched off, only the face goes on and the figure has the own body colour`, [B(), on(), fig(n).skin]);
    put(n, tan); check(S.look[n].skin === null && on().length === 1 && B().same, `Part wear (${WHO[n]}): the next face starts anew`, [S.look[n].skin, on()]);
    // the save has that face with its body: nothing to do; the x of the face: the own body comes back with the own face; another face whose colour the own body has: the same
    const C0 = S.lp.d.characters.find(x=>x.who === WHO[n]), was = copy(C0.codes), v = face.version(face.start); Object.assign(C0.codes, {'378ad10c':[v.id, v.state], '3817131d':F.torso, '44925bfd':F.legs}); clean(n);
    check(!wants(n).want && B()?.on && B().was, `Part wear (${WHO[n]}): the save has the face and its body already: nothing to do, the button is on`, [wants(n).want, B()]);
    A.step(l=>{ l.off = [v.id]; }); check(off().length === 3 && [v.id, F.torso[0], F.legs[0]].every(x=>off().includes(x)), `Part wear (${WHO[n]}): the face taken off: its body colour goes with it`, off());
    clean(n); put(n, tan); check(on().length === 1 && off().length === 2 && off().includes(F.torso[0]) && off().includes(F.legs[0]), `Part wear (${WHO[n]}): a face of the own body’s colour over it: the own body is back`, [on(), off()]);
    clean(n); A.step(l=>{ l.skin = false; }); check(off().length === 2 && !off().includes(v.id) && !B().on, `Part wear (${WHO[n]}): switched off for the face of the save: only the body colour goes`, off());
    C0.codes = was; clean(n);
    // the very arms and legs of a person (a pasted code): no piece of clothing, the body's skin; they go with another face
    const other = n ? ['18cf22e3', '316cc30d'] : ['5c9871da', '19cc4248']; A.step(l=>{ for (const x of other) A.wearOn(h, n, l, x, BASE); });
    check(!S.look[n].wear.length && J(on()) === J(other) && B()?.on && fig(n).skin, `Part wear (${WHO[n]}): arms and legs from a code: the body’s skin, both in the save’s changes`, [S.look[n].wear, on(), B()]);
    put(n, face); check(on()[1] === F.torso[0] && !S.look[n].skinKits, `Part wear (${WHO[n]}): a face picked after that brings its own`, on()); clean(n); }

  // ---- 3. the versions of one card: another one takes the place of the first, the same card stays lit; putCard is the page's own door
  { const n = 1; await side(n); clean(n); const c = P.cards.find(c=>c.cat === '1d4c528a' && fits(c, n) && c.n > 5), a = await A.putCard(h, n, c), k2 = c.codes.findIndex((v, k)=>v.id !== c.version(c.start).id), b = await A.putCard(h, n, c, k2), on = at(n, c);
    check(a.ok && b.ok && on.length === 1 && on[0].card === c && on[0].k === k2 && codes(n).length === 1, 'Part wear: another version of a card takes the place of the first, one card stays lit', [a, b, on.length, codes(n)]);
    const x = A.offCard(h, n, c), y = A.offCard(h, n, c); check(x.ok && x.step && y.ok && !y.step && !codes(n).length, 'Part wear: pressed off, and off again: nothing left, no step for nothing', [x, y]); }

  // 2026-12-24 (found by pressing every card twice in the real page): the card of what the character wears, pressed off and on again: the save's own version
  // is back, not the card's first colour, and the draft is the one of before
  { const bad = []; let many = 0; for (const n of [0, 1]) { await side(n); clean(n); const W = A.wearData(h, n).d.wear, kept = W.on, was = J(S.look[n]);
      // (the demo save wears made-up numbers: here it wears the last version of a top, trousers, shoes, a hat and a watch of the list)
      const L = ['b7174333', '1d4c528a', 'd7c6badd', '9925c067', '7fe84e9e'].map(cat=>P.cards.find(c=>c.cat === cat && fits(c, n) && !(c.flags & 4) && c.n > 2)).filter(Boolean); W.on = L.map(c=>{ const v = c.version(c.n - 1); return [v.id, v.state, c.slot]; });
      for (const c of L) { const v = c.version(c.n - 1), lit0 = at(n, c)[0], a = A.offCard(h, n, c), gone = !at(n, c).length, b = await A.putCard(h, n, c), on = at(n, c); many++;
        if (lit0?.card !== c || lit0.src !== 'now' || !a.ok || !a.step || !gone || !b.ok || J(S.look[n]) !== was || on.length !== 1 || on[0].id !== v.id || on[0].state !== v.state || on[0].src !== 'now') bad.push([n, c.model, v.id, lit0?.src, gone, on.map(x=>[x.id, x.state, x.src]), S.look[n].wear, S.look[n].off]); clean(n); }
      W.on = kept; A.redraw(); }
    check(many === 10 && !bad.length, 'Part wear: a worn piece, its card pressed off and on again: the very same version is back, everything as before', [many, bad.slice(0, 4)]); }
  // the same for a piece the save has on in a state the list does not know (a necklace, seen in real saves): no change either. A state the list knows as another card's
  // (the ankle monitor over the trousers is a card of its own): the first card's version of the same code goes on as picked, it is not taken for the worn one
  { const n = 0; await side(n); clean(n); const W = A.wearData(h, n).d.wear, kept = W.on, was = J(S.look[n]), neck = P.byCode.get('c3a087dc'), under = P.byCode.get('843b3916'), over = P.at('843b3916', 'a0872cbe');
    W.on = [['c3a087dc', '84ad9a62', 'a94cdcc3'], ['843b3916', 'a0872cbe', null]]; A.redraw();
    const a = A.offCard(h, n, neck), b = await A.putCard(h, n, neck), on = A.worn(h, n).all.filter(x=>x.id === 'c3a087dc').map(x=>x.state).join();
    check(P.at('c3a087dc', '84ad9a62').v.state !== '84ad9a62' && a.ok && b.ok && on === '84ad9a62' && J(S.look[n]) === was, 'Part wear: a worn piece in a state the list does not know, its card pressed off and on again: as the save has it, no change', [on, S.look[n].wear, S.look[n].off]);
    clean(n); const k = under.codes.findIndex(v=>v.id === '843b3916' && v.state === BASE), c = await A.putCard(h, n, under, k), lit = at(n, under);
    check(over.card !== under && k >= 0 && c.ok && lit.length === 1 && lit[0].card === under && lit[0].k === k && codes(n).join() === '843b3916', 'Part wear: the same code in the other form of another card goes on as picked', [over.card.i, under.i, k, lit.length, codes(n)]);
    W.on = kept; clean(n); A.redraw(); }

  // 2026-12-24 (the owner: "How can I remove the demon?") the save itself has a whole body or a full animal on, sent in an edit before: its x puts plain clothes on with it (the
  // engine leaves nobody bare, it said no); put back on, they go; a shirt picked first keeps its place; a pair of trousers taken off of them stays off
  { const bad = []; let many = 0; for (const n of [0, 1]) for (const cat of ['8821ab7c', 'ac82ad6b']) { await side(n); clean(n); const W = A.wearData(h, n).d.wear, kept = W.on, body = P.cards.find(c=>c.cat === cat && fits(c, n) && !c.mate.length && !(c.flags & 5)), v = body.version(body.start);
      W.on = [[v.id, v.state, null]]; A.redraw(); many++; const slots = ()=>codes(n).map(id=>A.seat(h, n, id, BASE).slot).sort().join();
      const lit0 = at(n, body).length, a = A.offCard(h, n, body), dressed = slots(), out = wants(n).want.off || []; A.step(l=>A.putBack(h, n, l, v.id)); const back = codes(n).length, lit1 = at(n, body).length;
      A.offCard(h, n, body); const jeans = codes(n).find(id=>A.seat(h, n, id, BASE).slot === '7b3af719'); A.step(l=>A.takeOff(h, n, l, jeans)); const less = codes(n).length;
      clean(n); const shirt = by(n, /./, '1b3e549c'); A.redraw(); put(n, shirt); const own = slots();
      if (lit0 !== 1 || !a.ok || dressed !== '025dd593,7b3af719,85fc2386' || !out.some(x=>(Array.isArray(x) ? x[0] : x) === v.id) || back || lit1 !== 1 || less !== 2 || own !== '7b3af719,85fc2386,f3c4b861') bad.push([n, cat, lit0, a, dressed, out, back, lit1, less, own]);
      W.on = kept; clean(n); A.redraw(); }
    check(many === 4 && !bad.length, 'Part wear: a whole body of the save comes off with one press: plain clothes go on with it, and go again when it is put back', bad.slice(0, 3)); }

  // ---- 3b. 2026-12-24 every tattoo of the game (the owner: "check tattoos ... You can press X and remove them all and add new ones. They will not go to the this one undo"): each a piece
  // of its own place (one tattoo a place), on with one press and off again without a trace; another one there takes its place; the ones of the save too; all of them with one press
  { const I = P.inks, can = n=>I.cards.filter(c=>ND.fits(c, n, false) && ND.open(c, 0, n));
    check(I.cards.length === 4493 && I.sets.length === 983 && I.shop.size > 150 && can(0).length === 4240 && can(1).length === 4240, 'Part wear (tattoos): the list has the 4,493 of the game’s people, 4,240 of them can go on, on both', [I.cards.length, I.sets.length, I.shop.size, can(0).length, can(1).length]);
    for (const n of [0, 1]) { await side(n); clean(n); const who = WHO[n], L = can(n), bad = []; let k = 0;
      for (const c of L.filter((_, i)=>i % 11 === n)) { clean(n); const was = J(S.look[n]), id = c.ink.id, p = put(n, c), on = at(n, c), W = wants(n); k++;
        if (p.why || on.length !== 1 || on[0].card !== c || !W.want?.on.some(x=>x[0] === id) || W.left.length || !off(n, c).ok || J(S.look[n]) !== was || wants(n).want) bad.push([id, p.why, on.length, W.left]); }
      if (process.env.PW_ALL && bad.length) console.log('BAD', bad.length, J(bad.slice(0, 6)));
      check(k > 290 && !bad.length, `Part wear (tattoos, ${who}): ${k} of them on with one press, in the save’s changes, off again without a trace`, bad.slice(0, 4));
      clean(n); const by1 = new Map(); for (const c of L) { if (!by1.has(c.cat)) by1.set(c.cat, []); by1.get(c.cat).push(c); } const two = [...by1.values()].filter(x=>x.length > 1), first = two.map(x=>x[0]), second = two.map(x=>x[1]);
      for (const c of first.slice(0, 12)) put(n, c); const all = codes(n).length; for (const c of second.slice(0, 5)) put(n, c);
      check(all === 12 && codes(n).length === 12 && second.slice(0, 5).every(c=>at(n, c).length === 1 && at(n, c)[0].card === c) && first.slice(5, 12).every(c=>codes(n).includes(c.ink.id)) && first.slice(0, 5).every(c=>!codes(n).includes(c.ink.id)),
        `Part wear (tattoos, ${who}): twelve places at once; another tattoo at a place takes the first one’s place, the others stay`, [all, codes(n).length]);
      check(run(()=>A.figure(h, n)).ink.length === 12 && LW.boxOf({place:second[0].cat, cat:'ink'}) === 'tattoos', `Part wear (tattoos, ${who}): the figure gets all twelve, the box Tattoos holds them`, run(()=>A.figure(h, n)).ink.length);
      // the save has two on: they are there, the x takes one off for good (the save is told), another one at the place of the other takes that off
      clean(n); const C0 = S.lp.d.characters.find(x=>x.who === who), was = copy(C0.codes), [a, b] = first, a2 = second[0]; Object.assign(C0.codes, {[a.cat]:[a.ink.id, BASE], [b.cat]:[b.ink.id, BASE]}); A.redraw(); await settle();
      const now = [a, b].every(c=>at(n, c).some(x=>x.src === 'now' && x.card === c)); const o = off(n, b), W1 = wants(n).want; put(n, a2); const W2 = wants(n).want;
      check(now && o.ok && !at(n, b).length && W1?.off.some(x=>x[0] === b.ink.id) && at(n, a2).length === 1 && at(n, a2)[0].card === a2 && W2.on.some(x=>x[0] === a2.ink.id), `Part wear (tattoos, ${who}): a tattoo of the save comes off with its x and stays off; a new one takes the place of the other`, [now, o, W1, W2]);
      C0.codes = was; clean(n); A.redraw(); await settle(); } }

  // ---- 4. clothes and accessories: a wardrobe place holds one garment, accessories of two places go together
  { const n = 0; await side(n); clean(n); const pants = by(n, /jeans/, '1d4c528a'), skirt = by(n, /skirt/, 'a0e3ab7f'), bra = by(n, /./, 'a997270c'), base = by(n, /./, '34596ce1'), hat = by(n, /./, '9925c067'), band = by(n, /./, 'b8f8d0ae'), watch = by(n, /./, '7fe84e9e'), bangle = by(n, /./, '192e2c0b');
    put(n, pants); put(n, skirt); check(codes(n).join() === skirt.version(skirt.start).id, 'Part wear: a skirt takes the place of the jeans (one wardrobe place)', codes(n));
    clean(n); for (const c of [bra, base, hat, band, watch, bangle]) put(n, c);
    check(codes(n).length === 6, 'Part wear: a bra under a base top, a cap with a bandana, a watch with a bangle stay on together (as the game wears them)', codes(n));
    const hat2 = P.cards.find(c=>c.cat === '9925c067' && fits(c, n) && c.version(c.start).id !== hat.version(hat.start).id); put(n, hat2, undefined, {stack:true});
    check(codes(n).length === 7 && S.look[n].stack?.join() === hat2.version(hat2.start).id && wants(n).want.stack?.join() === hat2.version(hat2.start).id && at(n, hat).length === 2, 'Part wear (Stack on top): a second cap goes on over the first, both are lit, and the save is told', [codes(n).length, S.look[n].stack]);
    off(n, hat2); check(!S.look[n].stack && codes(n).length === 6, 'Part wear (Stack on top): off again, nothing of it is left', S.look[n].stack); clean(n); }

  // ---- 5. a whole body: everything gives way, a coat over it takes it off again, and the look of before is back
  { const n = 1; await side(n); clean(n); const jeans = by(n, /jeans/, '1d4c528a'), shirt = by(n, /./, '1b3e549c'), watch = by(n, /./, '7fe84e9e'), body = P.cards.find(c=>c.cat === '8821ab7c' && fits(c, n) && !c.mate.length), mated = P.cards.find(c=>c.cat === '8821ab7c' && fits(c, n) && c.mate.length);
    for (const c of [jeans, shirt, watch]) put(n, c); S.look[n].hair.hair = {src:'bb', id:'11111111'}; const before = J([S.look[n].wear, S.look[n].hair]);
    put(n, body); const W = wants(n), F = fig(n), all = run(()=>A.worn(h, n).all);
    check(codes(n).join() === [watch, body].map(c=>c.version(c.start).id).join() && !S.look[n].hair.hair && !all.some(x=>LW.SEATS.clothes.has(x.slot)), 'Part wear (whole body): the clothes and the hair give way, the watch stays', [codes(n), all.map(x=>x.slot)]);
    check(W.want.on.some(x=>x[0] === body.version(body.start).id) && W.want.off.length === run(()=>A.worn(h, n).gone.filter(x=>x.why === 'body').length) && F.npc === '' && !F.ink.length, 'Part wear (whole body): the save is told what comes off; the figure shows no other head, no tattoos', [W.want.off.length, F.npc]);
    off(n, body); check(J([S.look[n].wear, S.look[n].hair]) === before && !S.look[n].kept, 'Part wear (whole body): off again, the look of before is back, the hair too', [before, J([S.look[n].wear, S.look[n].hair])]);
    put(n, body); put(n, shirt); check(codes(n).includes(shirt.version(shirt.start).id) && codes(n).includes(jeans.version(jeans.start).id) && !codes(n).includes(body.version(body.start).id), 'Part wear (whole body): a shirt pressed over it: the body goes, the look of before is back with the shirt', codes(n));
    if (mated) { clean(n); put(n, mated); const m = mated.mate.map(x=>x.slice(0, 8)); check(m.every(x=>codes(n).includes(x)) && codes(n).length === 1 + m.length, 'Part wear (whole body): one that stops at the neck comes with its own head and hair', [codes(n), m]);
      off(n, mated); check(!codes(n).length, 'Part wear (whole body): and takes them along when it goes', codes(n)); }
    clean(n); }

  // ---- 6. a full animal: head, eyes, teeth and tail of the same animal come with it; a head, horns or a tail alone go on the person (as on his page)
  { const n = 0; await side(n); clean(n); const jeans = by(n, /jeans/, '1d4c528a'), full = P.cards.filter(c=>c.cat === 'ac82ad6b' && A.animalOf(c.model)), kinds = new Set(full.map(c=>A.animalOf(c.model)));
    const heads = P.cards.filter(c=>['378ad10c', '7cbe434c', '96edae5c', 'ea24b45e'].includes(c.cat) && kinds.has(A.animalOf(c.model))), piece = heads.find(c=>P.cards.some(x=>x !== c && x.cat !== 'ac82ad6b' && A.animalOf(x.model) === A.animalOf(c.model))), kind = A.animalOf(piece.model), body = full.find(c=>A.animalOf(c.model) === kind);
    put(n, jeans); const before = J(S.look[n].wear); put(n, body); const all = S.look[n].wear.map(k=>P.at(k[0], k[1]).card);
    check(all.length > 1 && all.every(c=>A.animalOf(c.model) === kind) && all.filter(c=>c.cat === 'ac82ad6b').length === 1 && new Set(all.map(c=>c.cat)).size === all.length, `Part wear (animal): ${kind}: its own head, eyes, teeth or tail come with the body, one of each`, all.map(c=>c.model));
    off(n, body); check(J(S.look[n].wear) === before, 'Part wear (animal): off again: the jeans are back', [before, J(S.look[n].wear)]);
    put(n, piece); check(codes(n).join() === [jeans, piece].map(c=>c.version(c.start).id).join(), 'Part wear (animal): a head or a tail of it alone goes on the person, the jeans stay', codes(n)); off(n, piece);
    put(n, body); put(n, piece); check(at(n, piece).length === 1 && at(n, piece)[0].card === piece && at(n, body).length === 1, 'Part wear (animal): on the animal it takes the place of the animal’s own one', codes(n));
    const other = full.find(c=>A.animalOf(c.model) !== kind && P.cards.some(x=>x.cat !== 'ac82ad6b' && A.animalOf(x.model) === A.animalOf(c.model))), part2 = P.cards.find(x=>x.cat !== 'ac82ad6b' && A.animalOf(x.model) === A.animalOf(other.model));
    put(n, part2); check(S.look[n].wear.every(k=>A.animalOf(P.at(k[0], k[1]).card.model) === A.animalOf(other.model)) && codes(n).includes(part2.version(part2.start).id), 'Part wear (animal): a piece of another animal on it: that animal, whole', S.look[n].wear.map(k=>P.at(k[0], k[1]).card.model));
    put(n, jeans); check(codes(n).join() === jeans.version(jeans.start).id && !S.look[n].kept, 'Part wear (animal): jeans pressed on it: a person again, the look of before', codes(n));
    const lone = P.cards.find(c=>A.animalOf(c.model) && c.cat !== 'ac82ad6b' && !kinds.has(A.animalOf(c.model)));
    if (lone) { put(n, body); const was = J(S.look[n]), x = put(n, lone); check(x.why === 'noBody' && J(S.look[n]) === was, 'Part wear (animal): a piece on it whose animal has no body: nothing changes, one line says why', x); const y = await A.putCard(h, n, lone); check(!y.ok && /full animal/.test(y.why), 'Part wear (animal): ... in plain words', y); }
    clean(n); }

  // ---- 7. the head: a face, hair, eyes, brows of the list and the page's older picks never hold one place together
  { const n = 1; await side(n); clean(n); const hair = P.cards.find(c=>c.cat === '864b03ae' && fits(c, n)), eyes = P.cards.find(c=>c.cat === 'ea24b45e' && fits(c, n)), faces = P.cards.filter(c=>c.cat === '378ad10c' && fits(c, n) && !A.animalOf(c.model)), plain = faces.find(c=>!c.look), look = faces.find(c=>c.look);
    A.step(l=>{ l.hair.hair = {src:'bb', id:'22222222'}; }); put(n, hair); check(!S.look[n].hair.hair && codes(n).length === 1, 'Part wear (head): a hairstyle of the list takes the place of the barber’s pick', [S.look[n].hair, codes(n)]);
    A.step(l=>{ l.hair.hair = {src:'bb', id:'33333333'}; }); check(S.look[n].hair.hair?.id === '33333333' && !codes(n).length, 'Part wear (head): ... and the barber’s pick the place of the one of the list', [S.look[n].hair, codes(n)]);
    clean(n); put(n, eyes); A.step(l=>{ l.eyes = 'j-eyes-00000000'; }); check(!codes(n).length && S.look[n].eyes, 'Part wear (head): eyes picked elsewhere take the place of the eyes of the list', codes(n)); put(n, eyes); check(!S.look[n].eyes && codes(n).length === 1, 'Part wear (head): ... and the other way round', S.look[n].eyes);
    put(n, plain); const F = fig(n); check(codes(n).length === 2 && F.pieces.some(x=>x.item === plain.version(plain.start).id && x.state === plain.version(plain.start).state), 'Part wear (head): a face goes on with the eyes; the figure gets both', F.pieces.map(x=>x.item));
    if (look) { put(n, look); check(run(()=>A.figWho(h, n)).code.id === look.version(look.start).id && codes(n).length === 2, 'Part wear (head): another face takes its place', codes(n)); }
    const own = r.sandbox.PartWear && copy(OWN.jason['378ad10c']), mine = own && P.at(own[0], own[1])?.card; if (mine) { put(n, mine); check(!codes(n).includes(own[0]) && at(n, mine).some(x=>x.card === mine && x.own) && !A.offCard(h, n, mine).ok, 'Part wear (head): the own face pressed: the other one goes; the own one can’t come off, a line says so', [codes(n), A.offCard(h, n, mine)]); }
    clean(n); }

  // ---- 8. what the save has on already: a head piece of the list is lit, comes off by name, a new one takes its place; the older drawing stays out
  { const n = 0; await side(n); clean(n); const L = P.cards.filter(c=>c.cat === '378ad10c' && fits(c, n) && !A.animalOf(c.model) && !c.look), v = L[0].version(L[0].start), lp = S.lp.d.characters[0], keep = copy(lp.codes); lp.codes['378ad10c'] = [v.id, v.state];
    const on = at(n, L[0]); check(on.length === 1 && on[0].card === L[0] && on[0].src === 'now' && !on[0].own && fig(n).pieces.some(x=>x.item === v.id), 'Part wear (worn now): a face the save has on is lit, and on the figure', on);
    check(A.offCard(h, n, L[0]).ok && S.look[n].off.join() === v.id && wants(n).want?.off.some(x=>x[0] === v.id) && at(n, L[0])[0]?.own !== false && !fig(n).pieces.some(x=>x.item === v.id), 'Part wear (worn now): pressed off: the save is told, the own face is on', [S.look[n].off, at(n, L[0])]);
    put(n, L[0]); check(!S.look[n].off.length && !codes(n).length, 'Part wear (worn now): pressed again: as the save has it, nothing to change', [S.look[n].off, codes(n)]);
    put(n, L[1]); check(at(n, L[1]).length === 1 && codes(n).length === 1, 'Part wear (worn now): another face takes its place', at(n, L[1]).length); clean(n); lp.codes = keep; }

  // ---- 9. Undo: one step a press
  { const n = 0; await side(n); clean(n); const a = by(n, /./, 'b7174333'), b = P.cards.find(c=>c.cat === '8821ab7c' && fits(c, n)); await A.putCard(h, n, a); await A.putCard(h, n, b); const steps = S.hist[n].length; S.look[n] = JSON.parse(S.hist[n].pop());
    check(steps === 2 && codes(n).join() === a.version(a.start).id && !S.look[n].kept, 'Part wear: one Undo gives back the state before the press', [steps, codes(n)]); clean(n); }

  // ---- 10. the ways round the cards: a pasted code, the mouse resting on a card, a face of the list with the own hair, looks kept by 2.3.0 and 2.3.1
  { const NP = r.sandbox.NpcPlaces, twins = P.cards.filter(c=>c.n > 1).flatMap(c=>c.codes.slice(0, 40).map(v=>[c, v])).filter(([c, v])=>P.byCode.get(v.id) !== c).slice(0, 60);
    const wrong = twins.filter(([c, v])=>NP.cardOf(h, v.id, v.state) !== c || NP.cardOf(h, '0x' + (v.id + v.state).toUpperCase()) !== c);
    check(twins.length > 20 && !wrong.length && NP.cardOf(h, twins[0][1].id) === P.byCode.get(twins[0][1].id) && NP.cardOf(h, 'deadbeef', BASE) === null, 'Part wear: a pasted code finds the card of that very version, also where the item stands in two cards', [twins.length, wrong.length, wrong[0]?.[1].key]); }
  { // one item, one model at Save Garage: a version with another model or another colour than the item's basic one is told apart (it gets its own shape)
    const by = new Map(); for (const c of P.cards) for (const v of c.codes) { let m = by.get(v.id); if (!m) by.set(v.id, m = new Map()); if (!m.has(v.state)) m.set(v.state, new Set()); m.get(v.state).add(c.model + '|' + v.a + '|' + (v.cs || v.col)); }
    let other = 0, model = 0; const wrong = []; for (const [id, m] of by) { const base = m.get(BASE), all = new Set([...m.values()].flatMap(s=>[...s])); for (const [st, mine] of m) { const want = st === BASE || (base ? [...mine].every(x=>base.has(x)) : all.size === 1), got = P.plain(id, st);
      if (got !== want) wrong.push([id, st, want, got]); if (!got) { other++; if (base && ![...mine].some(x=>[...base].some(y=>y.split('|')[0] === x.split('|')[0]))) model++; } } }
    check(!wrong.length && other > 500 && model > 50 && P.plain('deadbeef', '12345678') === true, 'Part wear: a version that looks different from the basic one is told apart, every other one is not', [wrong.length, wrong[0], other, model]); }
  { const n = 0; await side(n); const asked = [], was = r.sandbox.Stage3D, on = {}; r.sandbox.window.Stage3D = {...(was || {}), ahead:(who, x)=>{ asked.push([who, x.item, x.state]); return Promise.resolve(true); }};
    r.sandbox.NpcPlaces.after({addEventListener:(k, fn)=>{ on[k] = fn; }}, h); const c = P.cards.find(c=>c.cat === 'b7174333' && fits(c, n)), over = i => on.pointerover?.({target:{closest:()=>i === null ? null : {dataset:{i:String(i)}}}}), due = []; const was2 = r.sandbox.setTimeout; r.sandbox.window.setTimeout = (fn, ms)=>{ due.push([fn, ms]); return due.length; }; const run2 = () => { for (const [fn] of due.splice(0)) fn(); };
    over(c.i); over(c.i); const early = asked.length || due.length !== 1 || due[0][1] < 200; run2(); over(c.i + 1); over(null); run2(); r.sandbox.window.setTimeout = was2;
    check(typeof on.pointerover === 'function' && !early && J(asked) === J([['lucia', c.version(c.start).id, c.version(c.start).state]]), 'Part wear: the mouse resting on a card fetches its shape once; passing by fetches nothing', [typeof on.pointerover, early, asked]); r.sandbox.window.Stage3D = was; }
  { const n = 0; await side(n); clean(n); const c = P.cards.find(c=>c.cat === '378ad10c' && fits(c, n) && c.look && c.version(c.start).id !== OWN.lucia['378ad10c'][0]), wasNpc = S.npc[n]; S.npc[n] = new Map([[c.look, {}]]); const f0 = fig(n); put(n, c); const f = fig(n), hair = f.pieces.filter(p=>f0.pieces.some(y=>y.item === p.item)).length;
    check(f.npc === c.look && (f.hair.hair === 'own' || hair > 0) && f.hair.hair !== c.look, 'Part wear: only the face of the list goes on: the own hair stays, not the hair of the person whose face it is', [f.npc, f.hair, hair]); S.npc[n] = wasNpc; clean(n); }
  { const n = 0; await side(n); clean(n); const c = by(n, /./, 'b7174333'), g = LIST[1].cards.find(x=>x[6] & 1 && 'lb'.includes(x[5]) && !LIST[0].cards.some(y=>y[0] === x[0])), v = c.version(c.start), gid = (g[9][g[8] * 6] >>> 0).toString(16).padStart(8, '0'), gst = LIST[1].states[g[9][g[8] * 6 + 1]];
    S.mine = [{at:77, who:n, name:'old', look:{...A.blank(), raw:[[v.id, v.state, 'x', '', ''], [gid, gst, 'y', '', '']]}}]; A.action('lkbUse', {dataset:{at:'77'}}, h); const got = codes(n);
    check(got.join() === v.id && at(n, c).length === 1 && !S.look[n].raw.length && wants(n).want?.on?.length === 1, 'Part wear: a look kept by 2.3.0 (its pieces were on the figure only then): they go on like every piece now, the 18+ one not while the switch is off', [got, gid, S.look[n].raw]); clean(n); S.mine = null; }

  // ---- 11. the card Clothes off (behind the 18+ switch): the clothes come off, the underwear is on, hats and jewellery stay; pressed again: as before
  for (const n of [0, 1]) { await side(n); clean(n); const PW = r.sandbox.PartWear, NP = r.sandbox.NpcPlaces, who = WHO[n], first = re => P.cards.find(c=>re.test(c.key) && fits(c, n) && !(c.flags & 5)), l = () => S.look[n];
    const jeans = first(/^x:pants$/), shirt = first(/^x:t-shirts$/), hat = first(/^x:hats$/), watch = first(/^x:watches$/), jacket = first(/^x:jackets$/), bra = first(/^x:bras$/), id = c => c.version(c.start).id, press = () => run(()=>PW.strip(quick, h, n)), is = () => run(()=>PW.stripped(A, h, n));
    for (const c of [jeans, shirt, hat, watch]) put(n, c);
    const state = () => J([l().wear, l().off || [], !!l().bare]), before = state(), kept = [hat, watch].map(id), slots = () => run(()=>A.worn(h, n).all).map(x=>run(()=>A.seat(h, n, x.id, x.state)).slot || x.slot), clothes = [...LW.SEATS.clothes].filter(x=>!['3edc3c10', '75eb6957'].includes(x));
    const a = press(), now = slots(), W = wants(n).want;
    check(a.ok && a.step && is() && kept.every(x=>codes(n).includes(x)) && !codes(n).includes(id(jeans)) && !codes(n).includes(id(shirt)) && !now.some(x=>clothes.includes(x)), `Part wear (Clothes off, ${who}): the clothes are off, the hat and the watch stay`, [a, now]);
    check(now.includes('75eb6957') && (n === 1 || now.includes('3edc3c10')), `Part wear (Clothes off, ${who}): never bare: the underwear is on`, now);
    check(run(()=>A.worn(h, n).base).filter(x=>clothes.includes(run(()=>A.seat(h, n, x.id, x.state)).slot || x.slot)).every(x=>W.off.some(y=>y[0] === x.id)) && W.on.every(x=>!clothes.includes(run(()=>A.seat(h, n, x[0], x[1])).slot)), `Part wear (Clothes off, ${who}): and that is what goes into the save`, W);
    press(); check(state() === before && !l().strip && !is(), `Part wear (Clothes off, ${who}): pressed again the clothes are back, everything as before`, [before, state()]);
    press(); put(n, jacket); check(!is() && codes(n).includes(id(jacket)), `Part wear (Clothes off, ${who}): a jacket put on after it stays on, the card is dark`, codes(n));
    press(); check(is() && !codes(n).includes(id(jacket)), `Part wear (Clothes off, ${who}): pressed then, the jacket comes off too`, codes(n)); press(); check(state() === before, `Part wear (Clothes off, ${who}): ... and the clothes of before come back`, [before, state()]);
    if (bra) { clean(n); put(n, bra); press(); check(codes(n).includes(id(bra)) && slots().filter(x=>x === '3edc3c10').length === 1, 'Part wear (Clothes off): a bra that is worn stays, none is put over it', codes(n)); press(); }
    clean(n); put(n, jeans); put(n, shirt); const b2 = state(); press(); run(()=>A.drop18(h)); check(state() === b2 && !is(), `Part wear (Clothes off, ${who}): the 18+ switch off: the clothes are on again`, [b2, state()]);
    const body = P.cards.find(c=>c.cat === '8821ab7c' && fits(c, n)); clean(n); put(n, body); const b3 = state(), x = press(); check(!x.ok && x.why && state() === b3, `Part wear (Clothes off, ${who}): on a whole body it says so and changes nothing`, x); clean(n); }
  { const PW = r.sandbox.PartWear, keys = Object.values(PW.COPY); check(keys.length === 10 && keys.every(c=>['strip', 'stripTip', 'stripNo'].every(k=>typeof c[k] === 'string' && c[k].length > 2)) && new Set(keys.map(c=>c.stripTip)).size === 10, 'Part wear (Clothes off): its words in ten languages'); }
};
