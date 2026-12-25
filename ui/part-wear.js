'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-24 Custom Build: ANY PIECE OF THE BIG LIST ON AND OFF WITH ONE PRESS (Trial; the owner: "I want all the pieces to work", "I press square 9 and
// square 6, square 14 ... they all got clicked", "We can easily remove, put, change"). The draft stays the Look builder's own (ui/look-builder.js: one
// draft, its Undo, its way into the save's changes): look.wear holds every code of the list, a hat as well as a face, teeth, a scar or a dog's tail.
// This file knows what the rule of the places (ui/look-wear.js hits) does not: whole bodies and full animals, which come with their own pieces and
// give the look of before back; the older picks of the page at the same place (the barber's hair, eyes, polish); what the character wears of its own.
//   PartWear.onNow(A, h, n)              Map(place of the game's list -> [{id, state, src: 'pick' | 'now' | 'look', own, card, k, via}]), the newest last
//   PartWear.putCard(A, h, n, card, k, o) version k of a card on (none: the one it starts with); o.stack: beside what is there -> {ok, why, step}
//   PartWear.offCard(A, h, n, card)      that card off -> {ok, why, step}; the character's own face, eyes ... can't come off: {ok: false, one line}
//   PartWear.put(A, h, n, l, card, v, o) the same inside a step (l: the draft) -> '' or the key of the line why not
//   PartWear.settle(A, h, n, was, l)     after every change of the draft: two picks of one place never stay together, whatever page made them
//   PartWear.strip(A, h, n)              the card Clothes off (behind the 18+ switch): the clothes off, the underwear on; pressed again: back -> {ok, why, step}
//   PartWear.stripped(A, h, n)           true while they are off
//   PartWear.figure(A, h, n)             {code: the face of the list that is on, npc: our look with that very head, places: Set, body, more} for the figure
// A is window.LookBuilder.api. Nothing here asks the engine to write; the engine checks every piece again (engine/anywear.py).
(() => {
  const BASE = '44e21c90', WHOLE = '8821ab7c', FULL = 'ac82ad6b', FACE = '378ad10c', EYES = 'ea24b45e', TROUSERS = '1d4c528a', TROUSERS_SLOT = '7b3af719';
  const TRAIL = [FACE, EYES, '96edae5c', '7cbe434c', '72e9572f'];                         // what goes on with a full animal: head, eyes, teeth, tail, tail feathers
  const AT = {hair:['864b03ae', '37ffddaf'], beard:['44d2709f'], brows:['7c50ad43', '0242a48f'], lashes:['83a664e7', '637bc818']};   // the page's older hair picks
  const COS_AT = {nails:'b7f3eca1', teeth:'b1b19590', toenails:'c9469a2b'};                 // ... and the shops' cosmetics whose card is not in the list
  // the parts of a person (Take from this NPC) and the places of the list they are
  const PART = {face:[FACE, EYES, '7c50ad43', '0242a48f', '83a664e7', '637bc818', '96edae5c', 'f87ba513', '44d2709f', '1a19ee85', 'f693cf81', '129c4311'], hair:['864b03ae', '37ffddaf', '50fa3613'], body:['3817131d', '44925bfd']};
  const BRUTE_LEGS = /^cs_farmm_bodylower/, BRUTE_PANTS = /^cs_farmm_pants/, TWO = {cb9390d3:/harness/, '7505ef42':/gag/, bf718b3a:/gag/};   // (TWO: a harness with a belt, a gag with a mask: beside it, never in its place)

  const COPY = {
    en:{own:'This is {who}’s own. Pick another one to change it.', noBody:'There is no full animal for this piece. Nothing was changed.', strip:'Clothes off', stripTip:'Takes all clothes off. The underwear stays on. Press again to put them back.', stripNo:'This body has no clothes to take off.'},
    zh:{own:'这是{who}自己的。选择另一个即可更换。', noBody:'这个部件没有对应的完整动物。没有任何更改。', strip:'脱掉衣服', stripTip:'脱掉所有衣服，内衣保留。再按一次可穿回。', stripNo:'这个身体没有可脱的衣服。'},
    'zh-TW':{own:'這是{who}自己的。選擇另一個即可更換。', noBody:'這個部件沒有對應的完整動物。沒有任何變更。', strip:'脫掉衣服', stripTip:'脫掉所有衣服，內衣保留。再按一次可穿回。', stripNo:'這個身體沒有可脫的衣服。'},
    ja:{own:'これは{who}本人のものです。変えるには別のものを選んでください。', noBody:'このパーツに合う動物の全身はありません。何も変わっていません。', strip:'服を脱ぐ', stripTip:'服をすべて脱ぎます。下着は残ります。もう一度押すと元に戻ります。', stripNo:'この体には脱がせる服がありません。'},
    ko:{own:'{who} 본인의 것입니다. 바꾸려면 다른 것을 고르세요.', noBody:'이 부위에 맞는 동물 전신이 없습니다. 아무것도 바뀌지 않았습니다.', strip:'옷 벗기', stripTip:'옷을 모두 벗습니다. 속옷은 그대로입니다. 다시 누르면 다시 입습니다.', stripNo:'이 몸에는 벗길 옷이 없습니다.'},
    es:{own:'Es de {who}. Elige otro para cambiarlo.', noBody:'No hay un animal completo para esta pieza. No se cambió nada.', strip:'Quitar la ropa', stripTip:'Quita toda la ropa. La ropa interior se queda. Pulsa otra vez para volver a ponerla.', stripNo:'Este cuerpo no tiene ropa que quitar.'},
    'pt-BR':{own:'É de {who}. Escolha outro para trocar.', noBody:'Não há um animal completo para esta peça. Nada foi alterado.', strip:'Tirar a roupa', stripTip:'Tira toda a roupa. A roupa íntima fica. Toque de novo para vestir outra vez.', stripNo:'Este corpo não tem roupa para tirar.'},
    de:{own:'Das gehört zu {who}. Wähle etwas anderes, um es zu ändern.', noBody:'Für dieses Teil gibt es kein ganzes Tier. Es wurde nichts geändert.', strip:'Kleidung aus', stripTip:'Zieht alle Kleidung aus. Die Unterwäsche bleibt an. Drücke noch einmal, um sie wieder anzuziehen.', stripNo:'Dieser Körper hat keine Kleidung zum Ausziehen.'},
    fr:{own:'C’est celui de {who}. Choisissez-en un autre pour le changer.', noBody:'Il n’y a pas d’animal entier pour cette pièce. Rien n’a été modifié.', strip:'Retirer les vêtements', stripTip:'Retire tous les vêtements. Les sous-vêtements restent. Appuyez encore pour les remettre.', stripNo:'Ce corps n’a pas de vêtements à retirer.'},
    ru:{own:'Это родное для персонажа {who}. Выберите другое, чтобы заменить.', noBody:'Для этой детали нет целого животного. Ничего не изменено.', strip:'Снять одежду', stripTip:'Снимает всю одежду. Бельё остаётся. Нажмите ещё раз, чтобы надеть её снова.', stripNo:'На этом теле нет одежды.'}
  };
  const say = (A, h, n, key) => (COPY[h?.lang?.()] || COPY.en)[key].replace('{who}', A.w(A.WHO_KEY[n]));
  const cat = (A, h, k) => A.listAt(h, k[0], k[1])?.card.cat || '';
  const copy = x => JSON.parse(JSON.stringify(x));

  // ---- whole bodies and full animals ------------------------------------------------------------------------------------------------
  // the one in the draft, as the rule sees it (A.seat), or null
  function bodyOn(A, h, n, l) {
    for (let i = l.wear.length - 1; i >= 0; i--) { const s = A.seat(h, n, l.wear[i][0], l.wear[i][1]); if (s.place === WHOLE || s.full) return s; }
    return null;
  }
  const keep = l => copy({wear:l.wear, stack:l.stack, suit:l.suit, hair:l.hair || {}, eyes:l.eyes || '', face:l.face || '', take:l.take, dressed:!!l.dressed, npc:l.npc || null, skin:l.skin ?? null, ...(l.skinKits ? {skinKits:l.skinKits} : {})});
  // such a body goes: the look of before it is back, and what was put on over it meanwhile stays on
  function back(A, h, n, l) {
    const K = l.kept, its = new Set([K.by, ...(K.with || [])]), more = l.wear.filter(k=>!its.has(k[0]) && !(K.full && A.seat(h, n, k[0], k[1]).animal));
    delete l.kept;
    l.wear = copy(K.wear || []); if (K.stack) l.stack = copy(K.stack); else delete l.stack; if (K.suit) l.suit = copy(K.suit); else delete l.suit;
    if (!Object.keys(l.hair || {}).length) l.hair = copy(K.hair || {});
    if (!l.eyes) l.eyes = K.eyes || '';
    if (K.full && !l.face && K.face) Object.assign(l, copy({face:K.face, take:K.take ?? null, dressed:K.dressed, npc:K.npc, skin:K.skin, ...(K.skinKits ? {skinKits:K.skinKits} : {})}));
    for (const k of more) if (!l.wear.some(y=>y[0] === k[0] && y[1] === k[1])) A.wearOn(h, n, l, k[0], k[1]);
  }
  function off(A, h, n, l, body) { l.wear = l.wear.filter(k=>k[0] !== body.id); if (l.kept) back(A, h, n, l); }
  function whole(A, h, n, l, card, v) {
    const K = l.kept || keep(l), came = [];
    if (l.kept) l.wear = l.wear.filter(k=>k[0] !== K.by && !(K.with || []).includes(k[0]));                // (another such body in its place: the look of before the first one)
    A.wearOn(h, n, l, v.id, v.state);
    l.hair = {}; l.eyes = '';
    for (const m of card.mate || []) { const id = m.slice(0, 8); A.wearOn(h, n, l, id, m.slice(8) || BASE); came.push(id); }     // (it stops at the neck: its own head and hair)
    l.kept = {...K, by:v.id, with:came}; delete l.kept.full;
    return '';
  }
  // the head, eyes, teeth and tail of the same animal: the one made for that body, else the plain one, else the first (never the bare fur layers)
  function trail(P, body, kind, specOf) {
    const suffix = body.model.split('_body_')[1] || '', all = P.cards.filter(c=>TRAIL.includes(c.cat) && !(c.flags & 4) && !c.model.includes('_fur_') && specOf(c.model) === kind);
    return TRAIL.map(p=>{ const L = all.filter(c=>c.cat === p); return (suffix && L.find(c=>c.model.endsWith('_' + suffix))) || L.find(c=>c.model.endsWith('_00')) || L[0] || null; }).filter(Boolean);
  }
  function animal(A, h, n, l, card, v, p, on) {
    if (!p.full && on?.full && on.animal === p.animal) { A.wearOn(h, n, l, v.id, v.state); return ''; }     // a piece of the very animal that is on
    const P = A.listNow(); let b = p.full ? card : null, bv = v;
    if (!b) {
      const L = P.cards.filter(c=>c.cat === FULL && !(c.flags & 4) && A.animalOf(c.model) === p.animal);
      b = L.find(c=>/_body_00$/.test(c.model)) || L[0]; if (!b) return 'noBody';
      bv = b.version(b.start);
    }
    const K = l.kept || keep(l), T = trail(P, b, p.animal, A.animalOf).map(c=>c.version(0));
    Object.assign(l, {wear:[[bv.id, bv.state], ...T.map(x=>[x.id, x.state])], hair:{}, eyes:'', face:'', dressed:false, npc:null, skin:null}); if (l.take) l.take = null; delete l.stack; delete l.suit;
    l.kept = {...K, by:bv.id, with:T.map(x=>x.id), full:true};
    if (b !== card) A.wearOn(h, n, l, v.id, v.state);
    return '';
  }

  // ---- one piece on -------------------------------------------------------------------------------------------------------------------
  // the older picks of the page and the places their pieces sit at: {key, at, ids, drop}
  function old(A, h, n, l) {
    const out = [], H = l?.hair || {}, kits = id => A.lpById(h, n, id)?.kits || [];
    if (H.before === true) out.push({key:'before', at:Object.values(AT).flat(), ids:[], drop:x=>{ delete x.hair.before; }});
    for (const [slot, at] of Object.entries(AT)) { const c = H[slot]; if (!c) continue; const o = c.src === 'bb' ? A.bbOf(h, n, slot, c.id) : null;
      out.push({key:slot + ':' + JSON.stringify(c), at, slot, ids:c.src === 'lp' ? kits(c.id) : [c.id, o?.wears, o?.model].filter(Boolean), drop:x=>{ delete x.hair[slot]; }}); }
    if (l?.eyes && l.eyes !== 'own') out.push({key:'eyes:' + l.eyes, at:[EYES], ids:kits(l.eyes), drop:x=>{ x.eyes = ''; }});
    if (l?.sets?.nails?.length) out.push({key:'nails:' + l.sets.nails.join(), at:[COS_AT.nails], ids:l.sets.nails.flatMap(kits), drop:x=>{ x.sets.nails = []; }});
    for (const id of l?.cos?.on || []) { const at = cosAt(A, h, n, id); if (at) out.push({key:'cos:' + id, at:[at], ids:[id], cos:true, drop:x=>{ x.cos = {...x.cos, on:x.cos.on.filter(y=>y !== id)}; }}); }
    return out;
  }
  const cosAt = (A, h, n, id) => A.listNow()?.byCode.get(id)?.cat || COS_AT[A.cosById(h, n, id)?.kind] || '';
  const rid = (A, h, n, l, places) => { l.wear = l.wear.filter(k=>!places.includes(cat(A, h, k))); for (const o of old(A, h, n, l)) if (o.at.some(p=>places.includes(p))) o.drop(l); };
  function put(A, h, n, l, card, v, o = {}) {
    const p = A.seat(h, n, v.id, v.state), on = bodyOn(A, h, n, l);
    if (card.flags & 1) A.S.extra[n].set(v.id, {name:card.label, slot:card.slot || null, pic:'', adult:true});     // (with the 18+ switch off the list has it no more: still known as 18+)
    if (p.animal && (p.full || on?.full)) return animal(A, h, n, l, card, v, p, on);
    if (p.place === WHOLE) { if (on?.full) off(A, h, n, l, on); return whole(A, h, n, l, card, v); }
    if (on && window.LookWear.hits(on, p) === 'body') off(A, h, n, l, on);
    // what the save has there already, or the character's own one: nothing new goes on, what was picked over it goes
    const N = l.face ? null : A.headNow(h, n), was = N?.codes?.[p.place], own = N?.own?.[p.place], is = x => !!x && x[0] === v.id && x[1] === v.state;
    if (is(was) || is(own)) { rid(A, h, n, l, [p.place]); l.off = (l.off || []).filter(x=>x !== was?.[0]); if (!is(was) && was) l.off.push(was[0]); return ''; }
    if (p.place === TROUSERS && !BRUTE_PANTS.test(card.model)) l.wear = l.wear.filter(k=>!BRUTE_LEGS.test(A.listAt(h, k[0], k[1])?.card.model || ''));
    const there = l.wear.map(k=>A.listAt(h, k[0], k[1])?.card).filter(c=>c && c.cat === card.cat && c !== card), stack = p.place !== FACE && there.length > 0 && (!!o.stack || !!TWO[p.place] && there.some(c=>TWO[p.place].test(c.model) !== TWO[p.place].test(card.model)));
    const r = A.wearOn(h, n, l, v.id, v.state, {stack}); if (r?.full) return 'full';
    if (p.place === FACE) { l.skin = null; delete l.skinKits; }                       // (2026-12-24 every new face brings the body's skin of its colour: look-builder.js listSkin)
    if (p.place === FACE && l.face && Array.isArray(l.take) && l.take.join() === 'face') A.faceOn(l, '');              // (only the face of somebody was on)
    return '';
  }
  // 2026-12-25 a top of the Chrome section has to be seen: what the character wears over it (a shirt, then a hoodie, then a jacket) comes off with the same press
  // (and is on again when that top is pressed off, as with every other card: UNDER, per character {by: the top, off: what it took off, picks: the picks among them})
  const LAYERS = ['025dd593', 'f3c4b861', '106d71ba', '022bd537'], UNDER = [null, null];
  function seen(A, h, n, l, v) {
    const slot = x => A.seat(h, n, x.id, x.state).slot || x.slot, at = LAYERS.indexOf(slot(v)); if (at < 0) return;
    const was = UNDER[n], had = new Set(l.off || []), off = (was?.off || []).filter(x=>had.has(x)), picks = (was?.picks || []).filter(k=>!l.wear.some(w=>w[0] === k[0]));      // (one top after the other: the first one's stay in mind)
    for (const x of A.worn(h, n).all) if (x.id !== v.id && LAYERS.indexOf(slot(x)) > at) { const k = l.wear.find(w=>w[0] === x.id); if (k) picks.push([...k]); A.takeOff(h, n, l, x.id); }
    UNDER[n] = {by:v.id, off:[...off, ...(l.off || []).filter(x=>!had.has(x))], picks};
  }
  function under(A, h, n, l, ids) {
    const U = UNDER[n]; if (!U || !ids.includes(U.by)) return;
    const slot = k => A.seat(h, n, k[0], k[1]).slot; UNDER[n] = null; l.off = (l.off || []).filter(x=>!U.off.includes(x));
    for (const k of U.picks) if (!l.wear.some(w=>w[0] === k[0] || slot(w) === slot(k))) l.wear.push(k);
  }
  async function putCard(A, h, n, card, k, o = {}) {
    if (h.blocked?.()) return {ok:false, why:A.w('wait')};
    const me = A.wearData(h, n); if (me?.loading) { await me.wait; if (h.blocked?.()) return {ok:false, why:A.w('wait')}; }
    if (A.S.n !== n) window.LookBuilder?.side?.(n);
    A.stopNonstop();
    // 2026-12-24 (found by pressing every card twice): the card of what the character wears, pressed off and on again, came back in the card's first
    // colour: without a version asked for, the very one of the save is back
    const wore = Number.isInteger(k) ? null : (A.worn(h, n)?.base || []).map(y=>A.listAt(h, y.id, y.state)).find(g=>g?.card === card && g.k >= 0);
    // 2026-12-24 NO DEAD ENDS: a press starts with a version that goes on in this save (the card's start when it does); a closed one asked for: the same
    const D = window.NpcData, G = window.NpcPlaces?.gate; try { G?.(A, h, n); } catch { /* (what this save opens: NpcData keeps the last one) */ }
    const ok = x => typeof D?.open !== 'function' || D.open(card, x, n), start = typeof D?.first === 'function' && D.first(card, n) >= 0 ? D.first(card, n) : card.start;
    const asked = Number.isInteger(k) && k >= 0 && k < card.n ? k : -1;
    let v = card.version(asked >= 0 && ok(asked) ? asked : wore ? wore.k : asked >= 0 && !ok(start) ? asked : start), why = '';
    // 2026-12-24 (found by pressing every card twice): the save can have a piece on in a state the list does not know (a necklace, c3a087dc in 84ad9a62): the same piece
    // picked again is the save's own one, just as it was, not the plain one as a change
    const mine = (A.worn(h, n)?.base || []).find(y=>y.id === v.id && y.state !== v.state);
    const its = mine && A.listAt(h, mine.id, mine.state);                                    // (a state the list does know is another card's: the ankle monitor over and under the trousers)
    if (its && its.v?.state !== mine.state) v = {...v, state:mine.state};
    const step = A.step(l=>{ why = put(A, h, n, l, card, v, o); if (!why && o.seen) seen(A, h, n, l, v); });
    A.redraw();
    return why ? {ok:false, why:why === 'full' ? h.t('pcWhy_too_many') : say(A, h, n, why), step} : {ok:true, step};
  }

  // ---- what is on, by the places of the list --------------------------------------------------------------------------------------------
  // the pieces of one of our looks as the list has them ([[id, state] ...]), read once; null: not known (yet)
  const T = new Map();
  function pieces(A, h, n, id) {
    const key = n + '|' + id; if (T.has(key)) return T.get(key);
    const N = window.LOOK_BUILDER_DATA?.numbers?.[A.WHO_KEY[n]] || {}, num = Object.keys(N).find(k=>N[k] === id); if (!num || !window.NpcData?.pick) return null;
    T.set(key, null);
    Promise.resolve(window.NpcData.pick(h, 'look', num)).then(r=>{ T.set(key, (r?.pieces || []).map(x=>[x[0], x[1]])); A.redraw(); }, ()=>{ /* not known then */ });
    return null;
  }
  function onNow(A, h, n) {
    const out = new Map(), P = A.listNow(); if (!P) return out;
    const l = A.S.look[n], gone = new Set(l.off || []), B = bodyOn(A, h, n, l), has = p => !!out.get(p)?.length;
    const add = (id, state, src, via, place = '', own = false) => { const g = P.at(id, state), p = place || g?.card.cat; if (!p) return; if (!out.has(p)) out.set(p, []); const L = out.get(p);
      if (!L.some(x=>x.id === id && x.state === state)) L.push({id, state, src, own, card:g && (!place || g.card.cat === place) ? g.card : null, k:g ? g.k : -1, via}); };
    for (const x of A.worn(h, n).all) add(x.id, x.state, x.src || 'now', 'wear');
    for (const o of old(A, h, n, l)) { const id = o.ids.find(x=>P.byCode.has(x)); if (id) add(id, P.at(id).v.state, 'pick', o.cos ? 'cos' : 'old'); else for (const p of o.at) if (!has(p)) out.set(p, []); }
    if (B) return out;                                                                       // (such a body hides what is under it)
    const N = A.headNow(h, n), mates = p => (p === AT.hair[0] ? AT.hair : [p]), free = p => !out.has(p) && !mates(p).some(has);
    const person = l.face && l.face !== 'npc' ? l.face : '', took = person ? A.takeOf(h, n, A.lookOf(h, n, person), true) : null, mine = p => !!person && Object.keys(PART).some(k=>(!took || took.includes(k)) && PART[k].includes(p));
    if (person) for (const [id, state] of pieces(A, h, n, person) || []) { const p = P.at(id, state)?.card.cat; if (p && mine(p) && free(p)) add(id, state, 'look', 'look', p); }
    const its = (p, c) => N.own[p]?.[0] === c[0] && N.own[p]?.[1] === c[1];                      // (the read names the own pieces, too)
    for (const [p, c] of Object.entries(N?.codes || {})) if (c && free(p) && !mine(p) && !gone.has(c[0]) && !its(p, c)) add(c[0], c[1], 'now', 'head', p);
    for (const kind of Object.keys(COS_AT)) for (const x of A.cosAfter(h, n, kind)) if (x.src === 'now' && !x.gone && x.r) { const p = cosAt(A, h, n, x.r.id); if (p && !has(p)) add(x.r.id, P.at(x.r.id)?.v.state || BASE, 'now', 'cos', p); }
    for (const [p, c] of Object.entries(N?.own || {})) if (c && free(p) && !mine(p)) add(c[0], c[1], 'now', 'own', p, true);
    return out;
  }
  function offCard(A, h, n, card) {
    if (h.blocked?.()) return {ok:false, why:A.w('wait')};
    const L = (A.onNow(h, n).get(card.cat) || []).filter(x=>x.card === card), mine = L.filter(x=>!x.own);
    if (!mine.length) return L.length ? {ok:false, why:say(A, h, n, 'own')} : {ok:true, step:false};
    if (A.S.n !== n) window.LookBuilder?.side?.(n);
    A.stopNonstop();
    const step = A.step(l=>{ for (const x of mine) {
      // (a card pressed again takes back that press: the character's own piece it had replaced is on again. The x of a box or a row, A.takeOff, empties the place)
      if (x.via === 'wear') { if (x.src === 'pick') l.wear = l.wear.filter(k=>k[0] !== x.id); else A.takeOff(h, n, l, x.id); }
      else if (x.via === 'head') l.off = [...new Set([...(l.off || []), x.id])];
      else if (x.via === 'cos') A.cosClick(h, n, l, x.id);
      else if (x.via === 'old') { for (const o of old(A, h, n, l)) if (o.ids.includes(x.id)) o.drop(l); }
      else if (x.via === 'look') {                                                             // a part of the person who was picked: all the others stay
        const p = Object.keys(PART).find(k=>PART[k].includes(card.cat)), who = A.lookOf(h, n, l.face), all = window.NpcParts?.has?.(who) || ['face', 'hair', 'body'], left = (A.takeOf(h, n, who, true) || all).filter(k=>k !== p);
        if (left.length) l.take = left; else { A.faceOn(l, ''); l.dressed = false; }
      }
    } under(A, h, n, l, mine.map(x=>x.id)); });
    if (mine.some(x=>x.via === 'look')) A.ticks(h, n);
    A.redraw();
    return {ok:true, step};
  }

  // ---- a whole body of the save comes off ----------------------------------------------------------------------------------------------
  // 2026-12-24 (the owner: "How can I remove the demon?"): the clothes a whole body or a full animal took the place of are in no save any more once it was
  // sent. Its x, in a later edit, left nobody dressed: the engine says no then (nothing_left), or the character stood there without any clothes. So some plain
  // clothes of the shops go on with it, only where nothing else is; what is picked later takes their places, and the body put back on takes them off again
  const PLAIN = {0:[['025dd593', '5768e641'], [TROUSERS_SLOT, '3e4f39a9'], ['85fc2386', 'dc09f658']], 1:[['025dd593', 'c2e3561c'], [TROUSERS_SLOT, 'd0986d59'], ['85fc2386', '07f2fb5a']]};
  function plain(A, h, n, was, l) {
    const its = k=>{ const s = A.seat(h, n, k[0], k[1]); return s.place === WHOLE || s.full; }, body = (A.wearData(h, n)?.d?.wear?.on || []).find(its);
    if (!body) { delete l.plain; return; }
    const all = A.worn(h, n).all, there = all.some(x=>x.id === body[0]);
    if (l.plain && ![...(was?.wear || []), ...l.wear].some(k=>l.plain.includes(k[0]))) delete l.plain;       // (of a draft of before: Clear, another look)
    if (there) { if (l.plain) { l.wear = l.wear.filter(k=>!l.plain.includes(k[0])); delete l.plain; } return; }
    if (l.plain || l.person || l.dressed || l.strip || l.bare || bodyOn(A, h, n, l)) return;                 // (once: what is taken off of it stays off; somebody's own clothes, Clothes off: as they are)
    const slot = x=>A.seat(h, n, x.id, x.state).slot || x.slot, on = new Set(all.map(slot)), whole = all.some(x=>['1023711e', '2d09b655'].includes(slot(x)) || /dress|jumpsuit|bodysuit|outfit/.test(A.listAt(h, x.id, x.state)?.card.key || ''));
    const top = whole || ['f3c4b861', '022bd537', '106d71ba'].some(s=>on.has(s)), more = PLAIN[n].filter(([s])=>!on.has(s) && !(whole && s === TROUSERS_SLOT) && !(top && s === '025dd593'));
    if (!more.length) return;
    for (const [, id] of more) A.wearOn(h, n, l, id, BASE);
    l.plain = more.map(x=>x[1]);
  }

  // 2026-12-25 a top put on over the dress that is worn: the dress comes off (it is worn like a one-piece) and her legs would be bare, so plain trousers of
  // the shops go on with it (once: taken off again they stay off)
  function legs(A, h, n, was, l) {
    if (l.person || l.dressed || l.strip || l.bare) return;
    const had = new Set((was?.wear || []).map(k=>k[0])), W = A.worn(h, n), slot = x=>A.seat(h, n, x.id, x.state).slot || x.slot, one = x=>['e067789f', 'ac82ad6b'].includes(A.seat(h, n, x.id, x.state).place) || slot(x) === '1023711e';
    if (!W.gone.some(x=>x.why === 'never' && x.by && !had.has(x.by) && one(x)) || W.all.some(x=>one(x) || [TROUSERS_SLOT, '69705384', '2d09b655'].includes(slot(x)))) return;
    A.wearOn(h, n, l, PLAIN[n].find(([s])=>s === TROUSERS_SLOT)[1], BASE);
  }

  // ---- after every change of the draft ------------------------------------------------------------------------------------------------
  function settle(A, h, n, was, l) {
    if (!l || !Array.isArray(l.wear)) return;
    if (A.listNow()) {
      const had = new Set((was?.wear || []).map(String)), fresh = l.wear.filter(k=>!had.has(String(k))), now = old(A, h, n, l);
      if (now.length || l.face !== was?.face) {
        const places = new Set(fresh.map(k=>cat(A, h, k))), before = new Set(old(A, h, n, was).map(x=>x.key)), person = !!l.face && l.face !== (was?.face || '');
        for (const o of now) {
          if (o.at.some(p=>places.has(p))) { o.drop(l); continue; }                            // the new piece takes the place of the older pick
          if (before.has(o.key)) continue;
          const B = o.cos ? null : bodyOn(A, h, n, l); if (B && (B.full || !B.mate)) off(A, h, n, l, B);     // hair or eyes picked over a body that has its own
          l.wear = l.wear.filter(k=>!o.at.includes(cat(A, h, k)));                              // ... and the other way round
        }
        if (person) {                                                                        // somebody else: their face and eyes, no body over them
          const B = fresh.length ? null : bodyOn(A, h, n, l); if (B) off(A, h, n, l, B);
          const f = new Set(fresh.map(String)); l.wear = l.wear.filter(k=>f.has(String(k)) || ![FACE, EYES].includes(cat(A, h, k)));
        }
      }
    }
    // a whole body or a full animal went by itself (its x, a piece in its place, one the engine refused): the look of before is back. When everything
    // was changed at once (Clear, Surprise me, a ready outfit), it is not
    if (l.kept && !l.wear.some(k=>k[0] === l.kept.by) && !bodyOn(A, h, n, l)) {
      const its = new Set([l.kept.by, ...(l.kept.with || [])]);
      if ((was?.wear || []).some(k=>k[0] === l.kept.by) && !(was.wear || []).some(k=>!its.has(k[0]) && !l.wear.some(y=>y[0] === k[0]))) back(A, h, n, l); else delete l.kept;
    }
    // a whole person of the list (look-builder.js takeNpc) is on as long as their face is; without it what is left of them are single picks
    if (l.person && !(l.person.face ? l.wear.some(k=>k[0] === l.person.face) : l.face === l.person.look)) { delete l.person; delete l.empty; }
    if (l.skinKits?.by && !(l.wear.some(k=>k[0] === l.skinKits.by) || l.face === l.skinKits.by)) delete l.skinKits;       // (the arms and legs of a person go with their face)
    if (l.stack) { const on = new Set(l.wear.map(k=>k[0])); l.stack = l.stack.filter(id=>on.has(id)); if (!l.stack.length) delete l.stack; }
    if (l.suit) { const on = new Set(l.wear.map(k=>k[0])); l.suit = l.suit.filter(id=>on.has(id)); if (l.suit.length < 2) delete l.suit; }
    plain(A, h, n, was, l);
    legs(A, h, n, was, l);
  }

  // ---- clothes off --------------------------------------------------------------------------------------------------------------------
  // 2026-12-24 (the owner: "we need this plus 18 ... it will remove the character's clothes"): one card behind the 18+ switch. Everything of the tops, the bottoms and
  // the gear comes off; hats, jewellery and tattoos stay. Never bare: the underwear that is worn stays, and where there is none a plain set of the shops
  // goes on (every save has such an outfit of the game's own: its place 5ced8cf1). Pressed again, the clothes are back, with what was put on meanwhile
  const CHEST = '3edc3c10', HIPS = '75eb6957', SOFT = new Set(['a997270c', '768bc00a', 'b26e035d']), COVER = {'a997270c':CHEST, '768bc00a':HIPS, 'b26e035d':''};
  const SET = {0:[[CHEST, '37326c3e'], [HIPS, '8770378f']], 1:[[HIPS, '8211522f']]};
  const clothing = (A, h, n, x) => { const s = A.seat(h, n, x.id, x.state); return SOFT.has(s.place) ? false : s.card ? ['tops', 'bottoms', 'gear'].includes(s.card.sec) : window.LookWear.SEATS.clothes.has(s.slot || x.slot) && ![CHEST, HIPS].includes(s.slot || x.slot); };
  const dressed = (A, h, n) => A.worn(h, n).all.filter(x=>clothing(A, h, n, x));
  const stripped = (A, h, n) => !!A.S.look[n].strip && !dressed(A, h, n).length;
  function dressAgain(A, h, n, l) {
    const K = l.strip, more = l.wear.filter(k=>!K.set.includes(k[0]) && !K.wear.some(y=>y[0] === k[0])); delete l.strip;
    l.wear = copy(K.wear); l.off = [...K.off]; l.bare = K.bare; l.dressed = K.dressed; if (K.stack) l.stack = copy(K.stack); else delete l.stack; if (K.suit) l.suit = copy(K.suit); else delete l.suit;
    for (const k of more) A.wearOn(h, n, l, k[0], k[1]);
  }
  function strip(A, h, n) {
    if (h.blocked?.()) return {ok:false, why:A.w('wait')};
    if (A.S.n !== n) window.LookBuilder?.side?.(n);
    A.stopNonstop();
    let why = '';
    const step = A.step(l=>{
      if (stripped(A, h, n)) { dressAgain(A, h, n, l); return; }
      if (bodyOn(A, h, n, l)) { why = 'stripNo'; return; }
      const was = l.strip || copy({wear:l.wear, off:l.off || [], bare:!!l.bare, stack:l.stack, suit:l.suit, dressed:!!l.dressed}); l.dressed = false;   // (something put on meanwhile comes off too; the clothes of before are still the ones that come back)
      l.bare = false;
      for (let i = 0; i < 4; i++) { const L = dressed(A, h, n); if (!L.length) break; for (const x of L) A.takeOff(h, n, l, x.id); }
      const set = [...(l.strip?.set || [])], has = p => A.worn(h, n).all.some(x=>{ const s = A.seat(h, n, x.id, x.state); return (s.slot || x.slot) === p || COVER[s.place] === p; });
      for (const [p, id] of SET[n]) if (!has(p)) { A.wearOn(h, n, l, id, BASE); set.push(id); }
      l.strip = {...was, set};
    });
    A.redraw();
    return why ? {ok:false, why:say(A, h, n, why), step} : {ok:true, step};
  }
  const stripWords = h => { const c = COPY[h?.lang?.()] || COPY.en; return {name:c.strip, tip:c.stripTip}; };

  // ---- the figure ---------------------------------------------------------------------------------------------------------------------
  // more: head pieces the save has on (not the own ones) that neither the barber's data, the parts of others nor the shops' cosmetics draw
  function figure(A, h, n) {
    const out = {code:null, npc:'', places:new Set(), body:null, more:[]}, l = A.S.look[n];
    for (const p of l.empty || []) out.places.add(p);                                  // (a place this person has nothing at: nothing of the own stands there)
    for (const [id, state] of l.wear) { const s = A.seat(h, n, id, state); if (!s.place) continue; out.places.add(s.place); if (s.place === WHOLE || s.full) out.body = s; if (s.place === FACE) out.code = s; }
    const N = out.body || l.face || l.own || A.faceNow(h, n) ? null : A.headNow(h, n), gone = new Set(l.off || []), at = N ? new Set(old(A, h, n, l).flatMap(o=>o.at)) : null;
    for (const [p, c] of Object.entries(N?.codes || {})) {
      if (!c || out.places.has(p) || at.has(p) || gone.has(c[0]) || (N.own[p]?.[0] === c[0] && N.own[p]?.[1] === c[1])) continue;
      const s = A.seat(h, n, c[0], c[1], p), slot = Object.keys(AT).find(k=>AT[k].includes(p));
      if (!s.card || (slot && A.drawn(h, n, slot)) || (p === EYES && A.eyesWorn(h, n)) || A.cosById(h, n, c[0])) continue;
      if (p === FACE) out.code = s;
      if (p !== FACE || !A.npcHas(n, s.card.look || '')) out.more.push(s);
    }
    // 2026-12-24 a look of ours the figure has no file of (demons, Raul 2 ...), picked or on in the save: its face from the list
    const f = l.face && l.face !== 'npc' ? l.face : l.face || l.own ? '' : A.faceNow(h, n) || '';
    if (f && !out.code && !out.body && !A.npcHas(n, f)) { const c = A.listNow()?.cards.find(c=>c.look === f && c.key === 'x:faces-heads' && (c.body === 'b' || 'lj'[n] === c.body.toLowerCase())), v = c?.version(c.start); if (v) { const s = A.seat(h, n, v.id, v.state); out.more.push(s); out.places.add(FACE); } }
    const look = out.code?.card?.look || ''; if (look && A.npcHas(n, look)) out.npc = look;
    return out;
  }
  window.PartWear = Object.freeze({onNow, putCard, offCard, put, settle, strip, stripped, stripWords, dressAgain, figure, bodyOn, cosAt, AT, COS_AT, EYES, PART, COPY, reset:()=>{ T.clear(); UNDER.fill(null); }});
})();
