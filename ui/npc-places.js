'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-24 Custom Build, the NPC Editor (Trial): THE LEFT SIDE: the rail of places, the shelf of cards, the one search and the chips. The owner: "exactly like
// him ... like when we click things", "only the pressed card lights up", "if they are colours, why they are not together in one". So the rail and the shelf are
// the big list itself (window.NpcData.parts: his sections, his categories, his cards, in his order, one card a part with all its versions inside) and only a
// few places of ours that his list has not: Make-up (our shop's and the others' in one grid), Hair colour, Skin & tattoos, Aliens & monsters (and Animals, for
// the item wheel's mascot heads and the Mascot outfit that no card of the list is).
//   merge(A, h, n, L) -> the rail's places [{key, sec, label, kind, view, xp?}] (L: the Look builder's own places, ui/look-builder.js slots0) | null (no NpcData)
//     an old key (hair, faces, w:tops:, cos:nails ...) opens its new place
//   cards(A, h, n, s, own) -> the cards of a place: his ({x: card, k: the version shown, on}) or ours (own(s))
//   rail(A, h, n, all) -> html of the rail; shelf(A, h, n, s, F) -> html of the shelf (F: the Look builder's tile, dots and cards of its own places)
//   press(h, n, card, k) -> Promise({ok, why}): the one door: k given = that version goes on (never off); no k = on, or off when worn
//   lit(A, h, n) -> Map(card number -> the version worn); placeName(h, key), groupName(h, sec), cardOf(h, id, state), key(ev), action(name, el, h), after(root, h)
//   gate(A, h, n) -> NpcData.openV(n): 2026-12-24 NO DEAD ENDS: tells NpcData what this save opens again (/api/outfit_studio 'wear.opens') and what is
//     worn (the save's and the draft's pieces); a card with no open version for the character on show is in no place, count, search or favourites
// The wearing itself is the Look builder's core (A.onNow, A.putCard, A.offCard): nothing here writes a save.
(() => {
  const BASE = '44e21c90', STEP = 90, FACES = 'x:faces-heads';
  const SECS = ['chrome', 'custom', 'head', 'masks', 'monsters', 'tops', 'bottoms', 'gear', 'hands', 'skin', 'damage', 'animals', 'bodyhair'];
  const EN_GROUP = {chrome:'Chrome', custom:'Custom', head:'Head', masks:'Masks & headgear', monsters:'Bodies & monsters', tops:'Tops', bottoms:'Bottoms & feet', gear:'Armour & gear', hands:'Hands & jewellery',
    skin:'Skin & tattoos', damage:'Battle damage', animals:'Animal parts', bodyhair:'Body hair'};
  const KEEP = 'axo.npcPlaces.folds.v2';                  // (the owner: every group is closed at the start, one opens at a time)
  const VIEW = {head:'face', masks:'face', monsters:'full', tops:'top', bottoms:'legs', gear:'full', hands:'top', skin:'top', damage:'full', animals:'full', bodyhair:'full'};
  const FEET = /^x:(?:boots|shoes|socks|anklets|toe-nails)$/;
  // our own places beside his: their group and the place they stand after ('' = the group's end)
  const OWN = {haircolour:['head', 'x:hair'], 'cos:makeup':['head', 'x:lashes'], monster:['monsters', ''], animals:['monsters', '']};
  const ownPlace = s => !!OWN[s.key] || s.key === 'lpmakeup' || s.kind === 'tat' || s.key === 'tattoos';
  // old keys of the Look builder and of the other pages (Search, Help, the boxes, Paste): the new place they open
  const ALIAS = {face:FACES, faces:FACES, hair:'x:hair', beard:'x:beards', brows:'x:brows', lashes:'x:lashes', eyes:'x:eyes', 'cos:teeth':'x:teeth', 'cos:nails':'x:nails', nails:'x:nails',
    'cos:toenails':'x:toe-nails', 'cos:piercings':'x:piercings', lpmakeup:'cos:makeup'};
  const CAT_PLACE = {hats:'x:hats', masks:'x:masks', glasses:'x:shades', tops:'x:t-shirts', jackets:'x:jackets', full:'x:full-outfits', under:'x:bras', bottoms:'x:pants', shoes:'x:shoes',
    gloves:'x:gloves', jewellery:'x:necklaces', gear:'x:belt-gear'};
  const SUB_PLACE = {bikinis:'x:bras', underwear:'x:underwear-swim', swim:'x:swimsuits', sneakers:'x:shoes', trainers:'x:shoes', jeans:'x:pants', trousers:'x:pants', tees:'x:t-shirts', tanks:'x:tank-tops',
    earrings:'x:piercings', chains:'x:necklaces', bracelet:'x:bracelets', watch:'x:watches', ring:'x:rings', caps:'x:hats', sunglasses:'x:shades'};
  const S = {other:false, nonpc:false, plan:[null, null], open:null, rail:false, at:undefined, atWho:-1, railAt:'', idx:null, tiles:new Map(), pend:null, said:null, bad:new Set(), root:null};
  const api = () => window.LookBuilder?.api || null;
  const data = () => window.NpcData || null;
  const lang = h => { const l = h?.lang?.(); return typeof l === 'string' && l ? l : 'en'; };
  const t = (h, k, o) => { const W = window.NpcPlacesWords, s = W?.[lang(h)]?.[k] ?? W?.en?.[k] ?? k; return String(s).replace(/\{(\w+)\}/g, (m, x)=>o && x in o ? String(o[x]) : m); };
  const folds = () => S.open || (S.open = (()=>{ try { const v = JSON.parse(window.sessionStorage?.getItem(KEEP) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } })());
  const keepFolds = () => { try { window.sessionStorage?.setItem(KEEP, JSON.stringify(S.open || {})); } catch { /* private mode: for this visit only */ } };
  const only = (sec, on = true) => { const F = folds(); for (const k of Object.keys(F)) if (k.startsWith('g:')) delete F[k]; if (on && sec) F['g:' + sec] = true; keepFolds(); };
  const slug = key => String(key || '').replace(/^x:/, '').replace(/-/g, '_');
  const parts = h => { try { return data()?.parts?.(h) || null; } catch { return null; } };
  const live = h => !!data() && (typeof data().has !== 'function' || data().has(h));   // (no big list to be had: the Look builder's own page)
  const text = c => data()?.text ? data().text(c) : c.label;
  const fitsMe = (c, n) => !!data()?.fits?.(c, n, false);
  const visible = (c, n) => !(c.flags & 4) && !!data()?.fits?.(c, n, S.other) && (!S.nonpc || !!(c.flags & 2)) && openCard(c, n);
  // 2026-12-24 NO DEAD ENDS (the owner: "I want all the pieces to work"): a card that can't go on in this save is not offered
  const openCard = (c, n) => typeof data()?.any !== 'function' || data().any(c, n);
  const firstOf = (c, n) => { const k = typeof data()?.first === 'function' ? data().first(c, n) : c.start; return k >= 0 ? k : c.start; };
  function gate(A, h, n) {
    const D = data(); if (!D?.setOpen || !A) return 0;
    let opens = [], worn = [];
    try { const d = A.wearData?.(h, n)?.d; opens = Array.isArray(d?.wear?.opens) ? d.wear.opens : []; } catch { opens = []; }
    try { const w = A.worn?.(h, n); worn = [...(w?.base || []), ...(w?.all || [])]; } catch { worn = []; }
    D.setOpen(n, [...opens, ...worn.map(y=>String(y?.id || '').toLowerCase() + String(y?.state || BASE).toLowerCase())]);
    return D.openV(n);
  }

  // ---- names ------------------------------------------------------------------------------------------------------------------------
  function placeName(h, key) {
    const k = ALIAS[key] || key, W = window.NpcPlacesWords, w = W?.[lang(h)]?.['p_' + slug(k)] ?? W?.en?.['p_' + slug(k)];
    if (w) return w;
    if (h && /^ink:/.test(k)) { const c = parts(h)?.inks?.cards.find(x=>x.key === k); return h.t('ttZ' + (c?.ink.zone || 'none')) + ' · ' + (W?.[lang(h)]?.p_tattoo ?? W?.en?.p_tattoo ?? 'Tattoo'); }   // (2026-12-24 a tattoo of the game's people)
    const P = h ? parts(h) : null, p = P?.places.find(x=>x.key === k);
    if (p) return p.label;
    const A = api(), sl = h && A ? A.slots(h, A.S.n).find(x=>x.key === key) : null;
    return sl?.label || String(key || '');
  }
  const groupName = (h, g) => { const s = t(h, 'g_' + g); return s !== 'g_' + g ? s : EN_GROUP[g] || g; };
  const cardOf = (h, id, state) => { const P = parts(h), k = String(id || '').toLowerCase().replace(/^0x/, ''), it = k.slice(0, 8), st = String(state || k.slice(8) || ''); return (st && P?.byCode?.has(it) && P.at?.(it, st)?.card) || P?.byCode?.get(it) || null; };   // (an item can stand in several cards: a hat and the same hat the other way round)
  const byI = (h, i) => { const P = parts(h); if (!P) return null; const c = P.cards[i]; return c && c.i === Number(i) ? c : P.cards.find(x=>x.i === Number(i)) || null; };

  // ---- the plan of a character: the visible cards of each place (kept while the list and the chips are the same) -------------------
  // 2026-12-25 (the owner: "put the jeans in the pants as well ... so people when can click it, they can see it straight away"): the jeans with the black crosses
  // are the first card of Pants, for both characters; the button Chrome Hearts under the figure puts them on and opens Pants there
  const CROSSED = 'pantsjeans_mr1_011_loose_mw_long_full', crossed = P => P.cards.find(c=>c.model === CROSSED && c.key === 'x:pants') || null;
  // 2026-12-25 THE CHROME SECTION (the owner: "we can do like a Chrome section for all the Chromes ... Chrome tops and same style ... exactly take the photos and let them fit exactly"): the first
  // group of the rail with three places, one card a COLOUR, each with its own photo (engine/others/chrome.json). A card is one exact version of a card of the list: a press puts that one on,
  // and only that one is lit. The crosses are cut for a man and stand there for both; the pieces of the same style only for the body they are made for (the chip shows the others)
  const CHROME = ['x:chrome-pants', 'x:chrome-tops', 'x:chrome-style'], CHROME_VIEW = ['legs', 'top', 'full'];
  const chromeOf = (h, n, g) => (parts(h)?.chrome || []).filter(x=>x.g === g && (g < 2 || !!data()?.fits?.(x.card, n, S.other)) && openK(x.card, x.k, n));
  const chromeCards = (A, h, n, g) => { const on = lit(A, h, n); return chromeOf(h, n, g).map(x=>({...xCard(n, x.card, on, x.k), name:x.name, pic:x.pic, fav:'chrome:' + x.card.codes[x.k].key, find:'chrome hearts cross crosses patch gothic'})); };
  // the button under the figure: the section opens, and the first pair goes on when none of them is worn
  async function chrome(h) {
    const A = api(), P = parts(h), n = A ? A.S.n : 0, L = P ? chromeOf(h, n, 0) : [], c = P && crossed(P); if (!A || !L.length && !c) return false;
    const to = L.length ? {sec:'chrome', key:CHROME[0]} : c; only(to.sec); A.action?.('lkbSlot', {dataset:{slot:to.key}}, h);
    const on = lit(A, h, n);
    if (!h.blocked?.()) { if (L.length) { if (!L.some(x=>on.get(x.card.i) === x.k)) await press(h, n, L[0].card, L[0].k, {seen:true}); } else if (!on.has(c.i)) await press(h, n, c, openAt(c, n)); }
    A.redraw?.(); return true;
  }
  // "Wear the full set": the first pair of trousers and the first black top with the crosses
  async function chromeSet(h) {
    const A = api(); if (!A || h.blocked?.()) return false;
    const n = A.S.n, L = [chromeOf(h, n, 0)[0], chromeOf(h, n, 1).find(x=>/tee/i.test(x.name)) || chromeOf(h, n, 1)[0]].filter(Boolean), on = lit(A, h, n);
    for (const x of L) if (on.get(x.card.i) !== x.k || x.g) await press(h, n, x.card, x.k, {seen:true});      // (the top also when it is on already: it can be under a shirt)
    A.redraw?.(); return true;
  }
  const openAt = (c, n) => { const k = firstOf(c, n); return k >= 0 ? k : c.start; };
  function plan(h, n) {
    const D = data(), P = parts(h); if (!P) return null;
    const adult = !!D.adult?.(), o = S.plan[n], ov = gate(api(), h, n);
    if (o && o.P === P && o.adult === adult && o.other === S.other && o.nonpc === S.nonpc && o.ov === ov) return o;
    const by = P.places.map(()=>[]);
    for (const c of P.cards) if (visible(c, n) && by[c.place]) by[c.place].push(c);
    { const c = crossed(P); if (c && by[c.place] && openCard(c, n)) by[c.place] = [c, ...by[c.place].filter(x=>x !== c)]; }
    return (S.plan[n] = {P, adult, other:S.other, nonpc:S.nonpc, ov, by});
  }

  // ---- what is worn: the core's onNow (ui/look-builder.js) ------------------------------------------------------------------------------
  // -> Map(card number -> version number)
  function lit(A, h, n) {
    const P = parts(h); if (!P || !A) return new Map();
    const now = typeof A.onNow === 'function' ? A.onNow(h, n) : new Map(), key = [now, P, S.pend];
    if (S.litKey && S.litKey.every((x, i)=>x === key[i]) && S.litN === n) return S.lit;
    const out = new Map();
    for (const list of (now instanceof Map ? now.values() : [])) for (const x of list || []) {
      let c = x.card, k = x.k;
      if (!c || !Number.isInteger(k)) { const got = P.at(x.id, x.state); if (!got) continue; c = got.card; k = got.k; }
      out.set(c.i, k);
    }
    const p = S.pend;
    if (p && p.n === n) { if (p.on && !p.stack) for (const i of [...out.keys()]) if (P.cards[i]?.cat === p.cat) out.delete(i); if (p.on) out.set(p.i, p.k); else out.delete(p.i); }   // (pressed: lit at once)
    S.litKey = key; S.litN = n; S.lit = out;
    return out;
  }
  const putCard = (A, h, n, card, k, o) => A.putCard(h, n, card, k, o);   // (the core: ui/look-builder.js)
  const offCard = (A, h, n, card) => A.offCard(h, n, card);

  // ---- the places of the rail -------------------------------------------------------------------------------------------------------
  function aliasOf(key, has) {
    const k = String(key || '');
    if (ALIAS[k] && has(ALIAS[k])) return ALIAS[k];
    const m = /^[wn]:([a-z]+)(?::([a-z0-9_-]*))?/.exec(k);
    if (m) { const sub = m[2] || '', to = [sub && 'x:' + sub, sub && SUB_PLACE[sub], CAT_PLACE[m[1]]].find(x=>x && has(x)); if (to) return to; }
    if (k.startsWith('tt:') && has('tattoos')) return 'tattoos';
    return '';
  }
  function merge(A, h, n, L) {
    if (!Array.isArray(L) || !live(h)) return null;
    const M = plan(h, n), own = L.filter(ownPlace), out = [];
    const mk = L.find(s=>s.key === 'cos:makeup'), lp = L.find(s=>s.key === 'lpmakeup');
    const mine = own.filter(s=>s.key !== 'lpmakeup' && s.key !== 'cos:makeup').sort((a, b)=>(a.key === 'monster') - (b.key === 'monster'))   // (Aliens & monsters: the last of its group)
     .map(s=>({...s, sec:s.kind === 'tat' || s.key === 'tattoos' ? 'skin' : (OWN[s.key] || [s.sec])[0]}));
    if (mk || lp) mine.push({...(mk || lp), key:'cos:makeup', sec:'head', label:mk?.label || lp.label, ...(mk && lp ? {join:lp} : {})});   // (one grid: ours and the others')
    if (M) CHROME.forEach((key, g)=>{ if (chromeOf(h, n, g).length) out.push({key, sec:'chrome', label:placeName(h, key), kind:'chrome', g, view:CHROME_VIEW[g]}); });
    if (M) out.push(...(window.NpcCustom?.list?.(h, n) || []));                                  // 2026-12-28 the customs (ui/npc-custom.js)
    if (M) {
      const P = M.P, placed = new Set();
      P.places.forEach((p, i)=>{
        if (!M.by[i].length) return;
        out.push({key:p.key, sec:p.sec, label:placeName(h, p.key), kind:'x', xp:i, view:p.sec === 'head' ? 'face' : FEET.test(p.key) ? 'feet' : VIEW[p.sec] || 'full'});
        for (const s of mine) if (OWN[s.key]?.[1] === p.key) { out.push(s); placed.add(s); }
      });
      for (const s of mine) { if (placed.has(s)) continue; const at = out.map(x=>x.sec).lastIndexOf(s.sec); if (at >= 0) out.splice(at + 1, 0, s); else out.push(s); }
    } else out.push(...mine);
    const list = out.map((s, i)=>({s, i, r:SECS.indexOf(s.sec)})).sort((a, b)=>(a.r < 0 ? 99 : a.r) - (b.r < 0 ? 99 : b.r) || a.i - b.i).map(x=>x.s);
    const keys = new Set(list.map(s=>s.key)), has = k => keys.has(k), S0 = A.S;
    if (S0 && S0.slot && !has(S0.slot)) { const to = aliasOf(S0.slot, has); if (to) S0.slot = to; else if (!M) S.want = {slot:S0.slot, fall:list[0]?.key || ''}; }   // (an old key opens its new place)
    if (M && S.want) { const to = has(S.want.slot) ? S.want.slot : aliasOf(S.want.slot, has); if (to && S0.slot === S.want.fall) S0.slot = to; S.want = null; }   // (asked for while the list was read)
    if (!M) list.wait = true;
    return list;
  }

  // ---- the cards of a place ---------------------------------------------------------------------------------------------------------
  const favKey = c => 'x:' + c.model + ':' + (c.codes[0]?.key || '');
  // 2026-12-24 (the owner: "Everything have to be favored"): what else has a star, in the windows of this page (their files make the keys): how many are kept,
  // and the way to each: [the window, its argument, the kinds of its keys, its name]
  const FAV_WINS = [['npcs', '*fav', ['npc:'], h=>h.t('nlfNpcs')], ['outfits', '*fav', ['out:'], h=>h.t('nlfOutfits')], ['outfits', 'faces*fav', ['face:'], h=>h.t('nlnTabFaces')], ['ideas', '*fav', ['idea:'], h=>h.t('nlnIdeas')], ['tattoos', 'npc*fav', ['tset:'], h=>h.t('nltTatNpc')]];
  const favWins = (A, n) => { const who = A.WHO_KEY[n] + ':', L = [...A.favs()].filter(k=>k.startsWith(who)).map(k=>k.slice(who.length)); return FAV_WINS.map(([win, arg, kinds, name])=>({win, arg, name, k:L.filter(x=>kinds.some(y=>x.startsWith(y))).length})).filter(x=>x.k); };
  // favourites kept before this list (2.3.1 and older: a hairstyle 'bb:', a tile of the wardrobe 'w:', a shop's item 'cos:'): once, as the cards of the same pieces
  const MOVED = new Set();
  function moveFavs(A, h, n, M) {
    if (MOVED.has(n)) return; const F = A.favs(), who = A.WHO_KEY[n] + ':', old = [...F].filter(k=>/^\w+:(?:bb|w|cos):/.test(k) && k.startsWith(who)); if (!old.length) { MOVED.add(n); return; }
    const X = old.some(k=>k.startsWith(who + 'w:')) ? A.C?.(h, n) : null; if (X === null && old.some(k=>k.startsWith(who + 'w:'))) return;      // (the wardrobe is still being read)
    MOVED.add(n); const tiles = new Map(); for (const x of X?.map?.values?.() || []) if (x?.t) tiles.set('w:' + (x.t.k || x.t.name), x.t);
    let k = 0;
    for (const f of old) { const what = f.slice(who.length), ids = what.startsWith('w:') ? (tiles.get(what)?.v || []).map(v=>v.id) : [what.split(':').pop()];
      const card = ids.map(id=>M.P.at?.(id, '')?.card).find(Boolean); if (!card || !M.by[card.place]?.includes(card)) continue;
      F.delete(f); F.add(who + favKey(card)); k++; }
    if (k) A.keepFavs();
  }
  // 2026-12-28 a star on an Astra chain (ui/npc-custom.js): its card stands in no place of the list, so it is found by its code
  const favCustoms = (A, n, M) => { const who = A.WHO_KEY[n] + ':x:'; return [...A.favs()].filter(k=>k.startsWith(who) && /:[0-9a-f]{16}$/.test(k)).map(k=>k.slice(-16)).filter(k=>window.NpcCustom?.look?.(k.slice(0, 8))).map(k=>M.P.at(k.slice(0, 8), k.slice(8))?.card).filter(c=>c?.custom); };
  function xCard(n, c, on, exact) {
    const w = exact !== undefined ? exact : on.has(c.i) ? on.get(c.i) : firstOf(c, n), v = c.codes[w] || c.codes[0];
    return {key:'x:' + c.i + (exact !== undefined ? '-' + exact : ''), name:text(c), x:c, k:w, exact, on:on.has(c.i) && (exact === undefined || on.get(c.i) === exact), act:'nlpPress', fav:favKey(c), code:v.id, other:!fitsMe(c, n)};
  }
  function cards(A, h, n, s, own) {
    if (!s || s.kind === 'custom') return [];
    if (s.kind === 'chrome') return plan(h, n) ? chromeCards(A, h, n, s.g) : [];
    if (s.kind === 'x') { const M = plan(h, n); if (!M) return []; const on = lit(A, h, n); return (M.by[s.xp] || []).map(c=>xCard(n, c, on)); }
    if (s.join) return [...own(s), ...own(s.join).map(c=>({...c, slot:s}))];
    if (s.key === 'animals') { const P = parts(h); return own(s).filter(c=>c.act !== 'lkbLook' && !(c.ani?.how?.writer === 'wearNow' && P?.byCode?.has(String(c.ani.how.want?.on?.[0]?.[0] || '')))); }   // (what his list has stays there)
    return own(s);
  }
  // the place a box by the figure opens (its plus, Pick another): the place of the piece worn there, else the first place of its game slots
  // (2026-12-25, the owner: "It doesn't take me to the thing": each box its own list by name; the first place of its game slots was the helmets for the hat
  // and the boots for the shoes)
  const BOX_PLACE = {face:FACES, hair:'x:hair', beard:'x:beards', eyes:'x:eyes', teeth:'x:teeth', makeup:'cos:makeup', tattoos:'tattoos', hands:'x:gloves', under:'x:underwear-swim',
    hat:'x:hats', mask:'x:masks', glasses:'x:glasses', earrings:'x:earring-studs', earbuds:'x:headphones', neck:'x:necklaces', jacket:'x:jackets', top:'x:shirts', gear:'x:body-armour', wrist:'x:watches', rings:'x:rings', legs:'x:pants', shoes:'x:shoes'};
  // is there a list for this box (all: the places, asked for once by the page)? undefined: the big list is not here yet
  function boxHas(h, n, g, all) {
    if (!live(h)) return undefined;
    return g === 'tattoos' ? all.some(s=>s.key === 'tattoos' || s.kind === 'tat') : all.some(s=>s.key === BOX_PLACE[g]) || !!window.LookWear?.GEAR?.find(x=>x.id === g)?.slots?.some(y=>plan(h, n)?.P.places.some(q=>q.cats.some(x=>x.slot === y)));
  }
  function forBox(A, h, n, g, id) {                       // (id: the piece the box shows)
    if (!live(h)) return undefined;
    const all = A.slots(h, n), M = plan(h, n), P = M?.P, at = k => all.find(s=>s.key === k) || null, G = window.LookWear?.GEAR?.find(x=>x.id === g);
    const own = P && /^[0-9a-f]{8}/i.test(String(id || '')) ? P.byCode.get(String(id).slice(0, 8).toLowerCase()) : null, its = own && all.find(s=>s.kind === 'x' && s.xp === own.place); if (its) return its;
    if (P) { const on = lit(A, h, n); for (const [i] of [...on].reverse()) { const c = P.cards[i]; if (c && G?.slots?.includes(c.slot)) { const s = all.find(x=>x.xp === c.place); if (s) return s; } } }
    if (g === 'tattoos') return all.find(s=>s.key === 'tattoos' || s.kind === 'tat') || null;
    if (BOX_PLACE[g] && at(BOX_PLACE[g])) return at(BOX_PLACE[g]);
    if (P && G?.slots?.length) for (const s of all) if (s.kind === 'x' && P.places[s.xp]?.cats.some(x=>G.slots.includes(x.slot))) return s;
    return null;
  }
  // how many cards a place has (the rail's number)
  const count = (A, h, n, s, own) => s.kind === 'custom' ? window.NpcCustom?.count?.(h, n, s) || 0 : s.kind === 'x' ? plan(h, n)?.by[s.xp]?.length || 0 : cards(A, h, n, s, own).length;

  // ---- the one search: every word in the section, category, name, model, the game's names, the codes, the words of the colours ---------
  const fold = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  function index(h) {
    const P = parts(h); if (!P) return null;
    return S.idx && S.idx.P === P ? S.idx : (S.idx = {P, base:new Array(P.cards.length), ids:new Map(), done:0, words:new Map(), full:null, lang:''});
  }
  // a part of the work, as much as fits (idle time), or all of it when a search can't wait
  function grow(A, h, I, until = Infinity) {
    const P = I.P, tone = x => { if (!I.words.has(x)) I.words.set(x, fold(x.split(',').map(y=>A?.colourWords?.(h, '#' + y) || '').join(' '))); return I.words.get(x); };
    const t0 = Date.now();
    while (I.done < P.cards.length && Date.now() - t0 < until) {
      const c = P.cards[I.done], L = c.codes, names = new Set(), tones = new Set();
      L.forEach((v, k)=>{ const ids = I.ids.get(v.id) || []; ids.push([I.done, k]); I.ids.set(v.id, ids); if (v.name) names.add(v.name); if (v.cs || v.col) tones.add(v.cs || v.col); });
      I.base[I.done] = fold(`${c.label} ${c.model} ${c.also || ''} ${[...names].join(' ')} ${L.map(v=>v.id).join(' ')} ${[...tones].map(tone).join(' ')}`);
      I.done++;
    }
    I.full = null;
    return I.done >= P.cards.length;
  }
  function soon(A, h) {
    const I = index(h); if (!I || I.done >= I.P.cards.length || S.growing) return;
    S.growing = true;
    const go = dl => { S.growing = false; if (S.idx !== I) return; grow(A, h, I, dl?.timeRemaining ? Math.max(4, dl.timeRemaining() - 2) : 8); if (I.done < I.P.cards.length) soon(A, h); };
    if (typeof window.requestIdleCallback === 'function') window.requestIdleCallback(go, {timeout:1500}); else setTimeout(go, 30);
  }
  // the words of the places in the page's language and in English (made again when the language changes)
  function fullText(h, I) {
    const l = lang(h); if (I.full && I.lang === l) return I.full;
    const P = I.P, pl = P.places.map(p=>fold(`${placeName(h, p.key)} ${p.label} ${groupName(h, p.sec)} ${EN_GROUP[p.sec] || ''}`));
    I.lang = l; I.full = P.cards.map((c, i)=>I.base[i] + ' ' + (pl[c.place] || ''));
    return I.full;
  }
  const hexOf = q => { const m = /^(?:0x)?([0-9a-f]{8})([0-9a-f]{8})?$/i.exec(String(q || '').trim()); return m ? {id:m[1].toLowerCase(), state:m[2] ? m[2].toLowerCase() : ''} : null; };
  // -> [{c, k (the exact version, for a code)}] in the list's order
  function find(A, h, n, q) {
    const I = index(h); if (!I) return [];
    if (I.done < I.P.cards.length) grow(A, h, I);
    const P = I.P, x = hexOf(q);
    if (x) {   // (a code: its exact versions that can go on; none but closed ones: out.shut, the shelf says this save can't take it)
      const all = (I.ids.get(x.id) || []).filter(([i, k])=>!x.state || P.cards[i].codes[k].state === x.state).map(([i, k])=>({c:P.cards[i], k}));
      const out = all.filter(r=>visible(r.c, n) && openK(r.c, r.k, n));
      if (!out.length && all.some(r=>!(r.c.flags & 4) && !openK(r.c, r.k, n))) out.shut = true;
      return out;
    }
    const words = fold(q).split(/\s+/).filter(Boolean); if (!words.length) return [];
    const T = fullText(h, I), out = [];
    for (let i = 0; i < P.cards.length; i++) { const c = P.cards[i]; if (!visible(c, n)) continue; const s = T[i]; if (words.every(w=>s.includes(w))) out.push({c}); }
    return out;
  }
  const openK = (c, k, n) => typeof data()?.open !== 'function' || data().open(c, k, n);
  // our own places are found too (make-up, tattoos, hair colour, monsters): every word in the card's words and its place's name
  const ownHit = (h, c, s, words) => { const x = fold(`${c.name} ${c.find || ''} ${s.label} ${groupName(h, s.sec)}`); return words.every(w=>x.includes(w)); };
  const ownCode = (c, id) => [c.code, c.v?.id, c.o?.id, c.tat?.o?.id, ...(c.lp?.kits || [])].some(y=>String(y || '').toLowerCase() === id);
  function ownFound(A, h, n, all, q) {
    const x = hexOf(q), words = fold(q).split(/\s+/).filter(Boolean), out = [];
    for (const o of all) if (o.kind !== 'x' && !(x && o.kind === 'chrome')) for (const c of A.cards(h, n, o)) if (x ? ownCode(c, x.id) : ownHit(h, c, o, words)) out.push({...c, slot:o});      // (a code finds its card in the list itself)
    return out;
  }

  // ---- the rail ---------------------------------------------------------------------------------------------------------------------
  const picAt = (h, href) => `<svg viewBox="0 0 256 256" aria-hidden="true"><image href="${h.esc(href)}" width="256" height="256" preserveAspectRatio="xMidYMid meet" decoding="async"/></svg>`;      // (a picture of its own: the Chrome section)
  const picOf = (h, c) => `<svg viewBox="0 0 256 256" aria-hidden="true"><image href="${h.esc(data()?.card?.(c) || '')}" width="256" height="256" preserveAspectRatio="xMidYMid meet" decoding="async"/></svg>`;
  function rail(A, h, n, all) {
    if (!live(h) || !Array.isArray(all) || !all.some(s=>s.kind === 'x') && !all.wait) return null;
    const e = h.esc, S0 = A.S, q = String(S0.q || '').trim(), F = folds(), M = plan(h, n), on = lit(A, h, n);
    const memo = new Map(), cardsOf = s => { if (!memo.has(s.key)) memo.set(s.key, A.cards(h, n, s)); return memo.get(s.key); };
    const hits = q ? new Map() : null;
    if (hits) { if (M) for (const r of find(A, h, n, q)) { const k = M.P.places[r.c.place]?.key; hits.set(k, (hits.get(k) || 0) + 1); } for (const c of ownFound(A, h, n, all, q)) hits.set(c.slot.key, (hits.get(c.slot.key) || 0) + 1); }
    const cur = all.find(s=>s.key === S0.slot);
    if (S.atWho !== n || S.at === undefined) { S.atWho = n; S.at = S0.slot; } else if (S.at !== S0.slot) { S.at = S0.slot; if (cur && F['g:' + cur.sec] !== true) only(cur.sec); }
    const litPlace = new Set(); if (M) for (const i of on.keys()) { const c = M.P.cards[i]; if (c) litPlace.add(c.place); }
    let out = '';
    const favN = A.favs().size ? favCount(A, h, n, all, cardsOf) : 0;
    if (favN) out += `<button type="button" class="lkb-slot nlp-row special${S0.filt === 'fav' && !q ? ' on' : ''}" id="lkb-s-favs" data-action="lkbFilt" data-filt="fav"><span class="nlp-pic">${A.star(true)}</span><span class="lkb-sl">${e(A.w('favs'))}</span><span class="lkb-n">${favN}</span></button>`;
    if (all.wait) { const bad = !!data().failed?.('parts');
      out += `<p class="lkb-note nlp-wait" id="nlp-wait" role="status">${e(t(h, bad ? 'listBad' : 'listWait'))}${bad ? ` <button type="button" class="lkb-btn small" id="nlp-again" data-action="nlpAgain">${e(t(h, 'again'))}</button>` : ''}</p>`; }
    const secs = new Map();
    for (const s of all) { if (s.hide) continue; if (!secs.has(s.sec)) secs.set(s.sec, []); secs.get(s.sec).push(s); }
    for (const [sec, list] of secs) {
      const rows = list.map(s=>{ const xs = s.kind === 'x' ? M?.by[s.xp] || [] : null;
        if (s.kind === 'custom') return {s, k:hits ? 0 : window.NpcCustom.count(h, n, s), d:false, first:null, own:'', sw:window.NpcCustom.pic(s)};
        return {s, k:hits ? hits.get(s.key) || 0 : xs ? xs.length : cardsOf(s).length, d:xs ? litPlace.has(s.xp) : cardsOf(s).some(c=>c.on), first:xs?.[0] || null, own:s.kind === 'chrome' ? cardsOf(s)[0]?.pic || '' : ''}; }).filter(r=>r.k || r.s.key === S0.slot || hits);
      if (!rows.length) continue;
      const shut = F['g:' + sec] !== true && !(hits && rows.some(r=>r.k)), dot = rows.some(r=>r.d), here = cur?.sec === sec, gpic = rows.find(r=>r.first)?.first, gown = rows.find(r=>r.own)?.own, gsw = rows.find(r=>r.sw)?.sw;
      out += `<div class="nlp-group${shut ? ' shut' : ''}${here ? ' here' : ''}" id="nlp-g-${e(sec)}"><h3 class="nlp-gh"><button type="button" class="nlp-ghb" id="nlp-gh-${e(sec)}" data-action="nlpGroup" data-g="${e(sec)}" aria-expanded="${!shut}">`
        + `<i class="nlp-pic${gpic || gown || gsw ? ' ph' : ''}">${gpic ? picOf(h, gpic) : gown ? picAt(h, gown) : gsw || A.ico(h, A.slotIcon(rows[0].s))}${shut && dot ? '<i class="nlp-dot" aria-hidden="true"></i>' : ''}</i><span>${e(groupName(h, sec))}${shut && here ? `<em>${e(cur.label)}</em>` : ''}</span>${h.icon('chevron', 'nlp-chev')}</button></h3>`;
      if (!shut) out += `<div class="nlp-rows" role="group" aria-labelledby="nlp-gh-${e(sec)}">` + rows.map(({s, k, d, first, own, sw})=>{
        const sel = s.key === S0.slot && !q && S0.filt !== 'fav', pic = first ? picOf(h, first) : own ? picAt(h, own) : sw || A.ico(h, A.slotIcon(s));
        return `<button type="button" class="lkb-slot nlp-row${sel ? ' on' : ''}${s.locked ? ' locked' : ''}${hits && !k ? ' nohit' : ''}" id="lkb-s-${e(s.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="lkbSlot" data-slot="${e(s.key)}" aria-current="${sel}"${d ? ` title="${e(t(h, 'dotTip'))}"` : ''}>`
          + `<span class="nlp-pic${first || own || sw ? ' ph' : ''}">${pic}${d ? '<i class="nlp-dot" aria-hidden="true"></i>' : ''}</span><span class="lkb-sl">${e(s.label)}</span><span class="lkb-n">${k}</span></button>`;
      }).join('') + `</div>`;
      out += `</div>`;
    }
    soon(A, h);   // (the search's words, made while nothing else happens)
    return `<div class="nlp-rail" data-who="${A.WHO_KEY[n]}">${out}</div>`;
  }
  function favCount(A, h, n, all, cardsOf) {
    const who = A.WHO_KEY[n] + ':', favs = A.favs(), M = plan(h, n); let k = 0;
    if (M) moveFavs(A, h, n, M);
    if (M) { for (const L of M.by) for (const c of L) if (favs.has(who + favKey(c))) k++; k += favCustoms(A, n, M).length; }
    for (const s of all) if (s.kind !== 'x') k += cardsOf(s).filter(c=>c.fav && favs.has(who + c.fav)).length;
    return k + favWins(A, n).reduce((a, x)=>a + x.k, 0);
  }

  // ---- the shelf ------------------------------------------------------------------------------------------------------------------------
  // F = {tile: (c, s) -> the Look builder's html of one of its own cards, dots: list -> the round dots of a colour place, dotKind: s -> bool}
  function shelf(A, h, n, s, F) {
    if (!live(h)) return null;
    const e = h.esc, S0 = A.S, q = String(S0.q || '').trim(), M = plan(h, n), all = A.slots(h, n), on = lit(A, h, n), fav = S0.filt === 'fav' && !q, favs = A.favs(), who = A.WHO_KEY[n] + ':';
    if (s?.kind === 'custom' && !q && !fav) return bar(A, h, n, s, q) + `<h3 class="lkb-shelf-h" id="nlp-title">${e(s.label)} <small>(${window.NpcCustom.count(h, n, s).toLocaleString()})</small></h3>` + window.NpcCustom.shelf(A, h, n, s);
    let list = [], title = ''; const wins = fav ? favWins(A, n) : [];
    let shut = false;
    if (q) {
      const x = hexOf(q), got = find(A, h, n, q);
      list = got.map(r=>({...xCard(n, r.c, on, x ? r.k : undefined), slot:placeOf(all, r.c)}));
      list.push(...ownFound(A, h, n, all, q));
      shut = !!got.shut && !list.length;
      title = A.w('results');
    } else if (fav) {
      if (M) { for (const L of M.by) for (const c of L) if (favs.has(who + favKey(c))) list.push({...xCard(n, c, on), slot:placeOf(all, c)}); for (const c of favCustoms(A, n, M)) list.push({...xCard(n, c, on), slot:placeOf(all, c)}); }
      for (const o of all) if (o.kind !== 'x') for (const c of A.cards(h, n, o)) if (c.fav && favs.has(who + c.fav)) list.push({...c, slot:o});
      title = A.w('favs');
    } else if (s) { list = A.cards(h, n, s).map(c=>({...c, slot:c.slot || s})); title = s.label; }
    const shown = list.slice(0, STEP + (S0.more || 0)), left = list.length - shown.length;
    const notes = [];
    if (!q && !fav && s?.key === 'x:gloves') notes.push(t(h, 'noteGloves'));
    const ch = !q && !fav && s?.kind === 'chrome'; if (ch && !n && s.g < 2) notes.push(t(h, 'chromeHer'));
    if (!q && !fav && s?.sec === 'animals') notes.push(t(h, s.key === 'x:animal-full-bodies' ? 'noteAnimalFull' : 'noteAnimal'));
    if (!list.length && !(fav && wins.length)) notes.push(all.wait && !q ? t(h, 'listWait') : fav ? A.w('noneFav') : shut ? t(h, 'noteShut') : t(h, 'noteNone'));
    const dots = !q && !fav && !!s && s.kind !== 'x' && !s.join && !!F.dotKind?.(s);
    const grid = dots ? F.dots(list) : `<div class="lkb-grid nlp-grid" id="lkb-grid">${!q && !fav && s && STRIP_AT.has(s.key) ? stripTile(A, h, n) : ''}${shown.map(c=>c.x ? tile(A, h, n, c) : F.tile(c, c.slot || s)).join('')}</div>`
      + (left > 0 ? `<button type="button" class="lkb-btn lkb-more" id="lkb-more" data-action="lkbMore">${e(A.w('more', {n:left}))}</button>` : '');
    return bar(A, h, n, s, q)
      + `<h3 class="lkb-shelf-h" id="nlp-title">${e(title)} <small>(${list.length})</small></h3>`
      + (notes.length ? `<p class="lkb-note nlp-note" id="nlp-note" role="status">${e(notes.join(' '))}</p>` : '')
      + (S0.stack ? `<p class="lkb-note nlp-note" id="nlp-stack-note" role="status">${e(t(h, 'stackNote'))}</p>` : '')
      + (S.said && S.said.n === n ? `<p class="lkb-note nlp-note nlp-said" id="nlp-said" role="status">${e(S.said.text)}</p>` : '')
      + (wins.length ? `<div class="lkb-chips nlp-favwins" id="nlp-favwins" role="group" aria-label="${e(A.w('favs'))}">${wins.map((x, i)=>`<button type="button" class="lkb-chip nlp-chip" id="nlp-fw-${i}" data-action="nlwOpen" data-win="${e(x.win)}" data-arg="${e(x.arg)}">${A.star(true)}<span>${e(x.name(h))}</span><b>${x.k}</b></button>`).join('')}</div>` : '')
      + (ch && n && s.g < 2 ? `<div class="lkb-chips nlp-chips nlp-chrome"><button type="button" class="lkb-chip nlp-chip on" id="nlp-set" data-action="nlpSet"${h.blocked?.() ? ' disabled' : ''}>${e(t(h, 'chromeSet'))}</button></div>` : '')
      + (!q && !fav && window.NpcCustom?.hint?.(h, n, s) || '') + (F.extra?.(s, q) || '') + grid;      // (hint: from the necklaces to the Astra chains)
  }
  const placeOf = (all, c) => all.find(s=>s.xp === c.place) || {key:c.key, sec:c.sec, label:c.T?.places?.[c.place]?.label || '', kind:'x', xp:c.place};
  // the search field (one: it searches every place; "/" goes to it), the chips: All | Favourites | Not on any NPC (one of the three), Other body types, Stack on top, Tattoos
  function bar(A, h, n, s, q) {
    const e = h.esc, S0 = A.S, ph = t(h, 'search'), b = (id, act, on, label, tip = '', more = '') => `<button type="button" class="lkb-chip nlp-chip${on ? ' on' : ''}" id="nlp-f-${id}" data-action="${act}"${more} aria-pressed="${!!on}"${tip ? ` title="${e(tip)}"` : ''}>${e(label)}</button>`;
    const all = S0.filt !== 'fav' && !S.nonpc;
    return `<div class="lkb-inrow nlp-qrow"><button type="button" class="nlp-open" id="nlp-open" data-action="nlpRail" aria-expanded="${!!S.rail}" aria-controls="lkb-rail" title="${e(t(h, 'inPlaces'))}">${A.ico(h, s ? A.slotIcon(s) : 'grid')}<span>${e(s?.label || '')}</span>${h.icon('chevron', 'nlp-chev')}</button>`
      + `<div class="lkb-in${q ? ' on' : ''}" role="search">${h.icon('search')}<input type="search" id="lkb-q" class="nlp-q" value="${e(S0.q || '')}" placeholder="${e(ph)}" title="${e(ph)}" aria-label="${e(ph)}" autocomplete="off" spellcheck="false" maxlength="60">`
      + `<button type="button" class="lkb-inx" id="lkb-inx" data-action="nlpClear" aria-label="${e(h.t('csClear'))}" title="${e(h.t('csClear'))}"${q ? '' : ' hidden'}>×</button></div></div>`
      + `<div class="lkb-chips nlp-chips" role="group" aria-label="${e(t(h, 'chips'))}">`
      + b('all', 'lkbFilt', all, A.w('all'), '', ' data-filt="all"') + b('fav', 'nlpChip', S0.filt === 'fav', A.w('favs'), '', ' data-f="fav"') + b('nonpc', 'nlpChip', S.nonpc, t(h, 'noNpc'), t(h, 'noNpcTip'), ' data-f="nonpc"')
      + b('other', 'nlpChip', S.other, t(h, 'other'), t(h, 'otherTip'), ' data-f="other"') + b('stack', 'nlpChip', !!S0.stack, t(h, 'stack'), t(h, 'stackTip'), ' data-f="stack"')
      + `<button type="button" class="lkb-chip nlp-chip" id="nlp-f-tattoos" data-action="nlpTattoos">${e(t(h, 'tattoos'))}</button></div>`;
  }
  // one card of the list: his picture (the place's icon under it: never an empty box), his name, the heart, "18+", "N IDs"; lit when worn
  function tile(A, h, n, c) {
    const e = h.esc, x = c.x, v = x.codes[c.k] || x.codes[0], fk = A.WHO_KEY[n] + ':' + c.fav, fav = A.favs().has(fk), off = !!h.blocked?.(), place = x.key;
    const href = c.pic || data()?.card?.(x) || '', bad = S.bad.has(href);
    const key = [x.i, c.k, c.on, fav, off, lang(h), c.exact, n, c.other, bad, c.pic || ''].join('|'), had = S.tiles.get(key); if (had) return had;
    const tip = `${placeName(h, place)}: ${v.name || c.name}\n0x${v.id.toUpperCase()}${c.other ? '\n' + t(h, 'otherCard') : ''}`, id = 'lkb-c-x-' + x.i + (c.exact !== undefined ? '-' + c.exact : '');
    const ico = A.ico(h, A.slotIcon({key:ALIAS[place] || place, kind:'wear', sec:x.sec}) || 'hanger');
    const marks = (x.flags & 1 ? `<span class="nlp-18">18+</span>` : '') + (place !== FACES && x.n > 1 && !c.pic ? `<span class="nlp-ids">${e(t(h, 'ids', {n:x.n}))}</span>` : '');
    const code = '0x' + v.id.toUpperCase();
    const raw = c.on ? `<span class="lkg-raw lkb-raw"><code>${e(code)}</code><button type="button" class="lkg-rawcopy" data-action="lkbCopyId" data-id="${e(code)}" title="${e(h.t('wnCopyId'))}" aria-label="${e(`${h.t('wnCopyId')}: ${c.name}`)}">${h.icon('copy')}</button></span>` : '';
    const html = `<div class="lkb-tile nlp-tile${c.on ? ' chosen' : ''}" id="nlp-t-${x.i}${c.exact !== undefined ? '-' + c.exact : ''}" data-cat="${e(x.cat)}"><button type="button" class="lkb-pick" id="${id}" data-action="nlpPress" data-i="${x.i}"${c.exact !== undefined ? ` data-k="${c.exact}"` : ''}${c.pic ? ' data-seen="1"' : ''} aria-pressed="${!!c.on}"${off ? ' disabled' : ''} title="${e(tip)}">`
      + `<span class="lkb-art nlp-art${bad ? ' bad' : ''}"><span class="lkb-ph" aria-hidden="true">${ico}</span>${bad ? '' : c.pic ? picAt(h, c.pic) : picOf(h, x)}</span><small>${e(c.name)}</small></button>`
      + A.starBtn(h, fk, c.name)
      + (marks ? `<span class="nlp-marks">${marks}</span>` : '') + (raw ? `<span class="lkb-cfoot">${raw}</span>` : '') + `</div>`;
    if (S.tiles.size > 4000) S.tiles.clear();
    S.tiles.set(key, html);
    return html;
  }

  // 2026-12-24 the card Clothes off, the first one of these places while the 18+ switch is on (ui/part-wear.js strip: the underwear stays on)
  const STRIP_AT = new Set(['x:bras', 'x:lingerie', 'x:underwear-swim', 'x:shorts']);
  function stripTile(A, h, n) {
    const W = window.PartWear?.stripWords?.(h); if (!W || !data()?.adult?.()) return '';
    const e = h.esc, on = !!window.PartWear.stripped(A, h, n);
    return `<div class="lkb-tile nlp-tile${on ? ' chosen' : ''}" id="nlp-t-strip"><button type="button" class="lkb-pick" id="lkb-c-x-strip" data-action="nlpStrip" aria-pressed="${on}"${h.blocked?.() ? ' disabled' : ''} title="${e(W.tip)}" aria-label="${e(W.name + '. ' + W.tip)}">`
      + `<span class="lkb-art nlp-art"><svg viewBox="0 0 64 64" width="72%" height="72%" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path stroke-dasharray="5 4" d="M23 12 9 20l6 12 6-3v23h22V29l6 3 6-12-14-8c-2 5-5 7-9 7s-7-2-9-7z"/><path stroke-width="3.4" d="M13 54 51 10"/></svg></span><small>${e(W.name)}</small></button><span class="nlp-marks"><span class="nlp-18">18+</span></span></div>`;
  }

  // ---- a press --------------------------------------------------------------------------------------------------------------------------
  const say = (n, text) => { S.said = text ? {n, text} : null; };
  async function press(h, n, card, k, more = {}) {
    const A = api(); if (!A || !h || !card) return {ok:false, why:''};
    n = n === 1 ? 1 : 0;
    if (A.S.n !== n) window.LookBuilder?.side?.(n);
    const kk = Number.isInteger(k) && card.codes[k] ? k : undefined, off = kk === undefined && lit(A, h, n).has(card.i), o = {stack:!!A.S.stack, ...more};
    return go(A, h, n, card, kk, off, o);
  }
  async function go(A, h, n, card, k, off, o = {stack:!!A.S.stack}) {
    say(n, !off && !fitsMe(card, n) ? t(h, 'otherCard') : '');
    S.pend = {n, i:card.i, k:k ?? firstOf(card, n), cat:card.cat, on:!off, stack:!!o.stack}; S.litKey = null;
    let r;
    try { r = await (off ? offCard(A, h, n, card) : putCard(A, h, n, card, k, o)); } catch (err) { r = {ok:false, why:String(err?.message || '')}; }
    S.pend = null; S.litKey = null;
    if (r && r.ok === false && r.why) say(n, r.why);
    return r || {ok:false, why:''};
  }
  // the pressed card lights up at once, before anything is asked (the drawing follows): the other cards of its game slot go dark
  function lightNow(el, on, stack) {
    const tl = el?.closest?.('.lkb-tile'), grid = tl?.parentElement; if (!tl || !grid) return;
    if (on && !stack) for (const x of grid.querySelectorAll(`.lkb-tile.chosen[data-cat="${tl.dataset.cat}"]`)) { x.classList.remove('chosen'); x.querySelector('.lkb-pick')?.setAttribute('aria-pressed', 'false'); }
    tl.classList.toggle('chosen', on); el.setAttribute('aria-pressed', String(on));
  }

  // ---- buttons, fields, keys ----------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    const A = api(), d = el?.dataset || {}; if (!A) return false;
    const n = A.S.n;
    switch (name) {
      case 'nlpPress': { if (h.blocked?.()) return true; const c = byI(h, d.i); if (!c) return true;
        const k = d.k !== undefined && d.k !== '' && Number.isInteger(Number(d.k)) ? Number(d.k) : undefined, worn = lit(A, h, n), off = k === undefined ? worn.has(c.i) : worn.get(c.i) === k, id = el?.id || '';
        lightNow(el, !off, !!A.S.stack);
        const work = () => { const p = go(A, h, n, c, k, off, {stack:!!A.S.stack, ...(d.seen ? {seen:true} : {})}); A.redraw(); refocus(id); void p.then(()=>{ A.redraw(); refocus(id); }, ()=>A.redraw()); };   // (lit at once: S.pend)
        // (in the browser the lit card is painted first, in the next frame; the putting on and the new drawing come after it)
        if (el?.isConnected === true && typeof requestAnimationFrame === 'function') requestAnimationFrame(()=>setTimeout(work, 0)); else work();
        return true; }
      case 'nlpSet': void chromeSet(h).then(()=>refocus('nlp-set')); return true;
      case 'nlpStrip': { if (h.blocked?.()) return true; const r = window.PartWear?.strip?.(A, h, n); say(n, r && r.ok === false && r.why || ''); A.redraw(); refocus('lkb-c-x-strip'); return true; }
      case 'nlpRawOff': { const id = String(d.id || ''); A.step(l=>{ l.raw = (l.raw || []).filter(r=>r[0] !== id); }); A.redraw(); return true; }   // (a piece of an older draft)
      case 'nlpGroup': { const g = String(d.g || ''), F = folds(); only(g, F['g:' + g] !== true); A.redraw(); railView(h); h.find?.('#nlp-gh-' + g)?.focus?.({preventScroll:true}); return true; }
      case 'nlpChip': { const f = String(d.f || '');
        if (f === 'fav') { A.S.filt = A.S.filt === 'fav' ? 'all' : 'fav'; S.nonpc = false; } else if (f === 'other') S.other = !S.other; else if (f === 'nonpc') { S.nonpc = !S.nonpc; if (S.nonpc && A.S.filt === 'fav') A.S.filt = 'all'; } else if (f === 'stack') A.S.stack = !A.S.stack;
        A.S.more = 0; S.litKey = null; A.redraw(); h.find?.('#nlp-f-' + f)?.focus?.({preventScroll:true}); return true; }
      case 'nlpClear': A.S.q = ''; A.S.more = 0; A.redraw(); h.find?.('#lkb-q')?.focus?.({preventScroll:true}); return true;
      case 'nlpAgain': data()?.again?.(h, 'parts'); return true;
      // (a phone, one column): the place's name opens the list of places in its stead; a place picked closes it
      case 'nlpRail': S.rail = !S.rail; A.redraw(); railView(h); h.find?.(S.rail ? '#lkb-rail .nlp-row.on' : '#nlp-open')?.focus?.({preventScroll:true}); return true;
      case 'nlpTattoos': { if (window.NpcWindows?.open?.(h, 'tattoos')) return true;   // (no window: the parlours' tattoos of the rail)
        const s = A.slots(h, n).find(x=>x.kind === 'tat' || x.key === 'tattoos'); if (s) { A.S.slot = s.key; A.S.q = ''; A.S.more = 0; only(s.sec); A.redraw(); } return true; }
    }
    return false;
  }
  const refocus = id => { if (!id || typeof document === 'undefined') return; const b = document.getElementById(id); if (b && document.activeElement !== b && b.isConnected) b.focus?.({preventScroll:true}); };
  const input = () => false;
  // left and right: the next or the previous card of the open shelf goes on (not in a field); up and down go through the places of the rail
  function key(ev) {
    const k = ev?.key, el = ev?.target, A = api(); if (!A || !k || ev.ctrlKey || ev.metaKey || ev.altKey || typeof document === 'undefined') return false;
    if (el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName || '') || el.isContentEditable)) return false;
    if (k === '/') { const q = document.getElementById('lkb-q'); if (!q || !q.closest('.nlp-qrow')) return false; ev.preventDefault?.(); q.focus({preventScroll:true}); q.select?.(); return true; }   // (his: "/" goes to the search)
    if ((k === 'ArrowUp' || k === 'ArrowDown') && (el?.classList?.contains('nlp-row') || el?.classList?.contains('nlp-ghb'))) {
      const all = [...(el.closest('.nlp-rail')?.querySelectorAll('.nlp-row, .nlp-ghb') || [])], to = all[all.indexOf(el) + (k === 'ArrowUp' ? -1 : 1)];
      if (to) { ev.preventDefault?.(); to.focus({preventScroll:false}); } return !!to;
    }
    if (k !== 'ArrowLeft' && k !== 'ArrowRight') return false;
    if (el?.closest?.('.lkb-stagebox, .lkb-views, [role="slider"], .nlw, .lkb-chips')) return false;
    const grid = document.getElementById('lkb-grid'); if (!grid) return false;
    const picks = [...grid.querySelectorAll('.lkb-tile > .lkb-pick:not(:disabled)')]; if (!picks.length) return false;
    const now = picks.indexOf(el) >= 0 ? picks.indexOf(el) : picks.findIndex(b=>b.closest('.lkb-tile')?.classList.contains('chosen'));
    const to = picks[now < 0 ? (k === 'ArrowRight' ? 0 : picks.length - 1) : (now + (k === 'ArrowRight' ? 1 : -1) + picks.length) % picks.length];
    if (!to) return false;
    ev.preventDefault?.();
    if (!to.closest('.lkb-tile')?.classList.contains('chosen')) to.click();   // (the next one goes on; one that is on already stays on)
    to.focus?.({preventScroll:true}); to.scrollIntoView?.({block:'nearest'});
    return true;
  }
  // the open place is in view in the column of places (a box or the search opened it): only the column moves, never the page
  function railView(h) {
    const r = h?.find?.('#lkb-rail'), b = r?.querySelector?.('.nlp-row.on') || r?.querySelector?.('.nlp-group:not(.shut) .nlp-ghb, .nlp-group.here .nlp-ghb'); if (!b?.getBoundingClientRect || !r.clientHeight || r.scrollHeight <= r.clientHeight + 1) return;
    const R = r.getBoundingClientRect(), B = b.getBoundingClientRect(); if (B.top < R.top + 4) r.scrollTop += B.top - R.top - 40; else if (B.bottom > R.bottom - 26) r.scrollTop += B.bottom - R.bottom + 60;
  }
  // a card the mouse rests on for 0.3 s: its shape is fetched meanwhile (Stage3D.ahead, one at a time), so the piece is on the figure right after the press
  let rest = 0, restOn = '';
  function hover(ev) {
    const b = ev.target?.closest?.('.nlp-tile .lkb-pick'), i = b?.dataset?.i || ''; if (i === restOn) return;
    clearTimeout(rest); restOn = i; if (!i) return;
    const k = b.dataset.k;
    rest = setTimeout(()=>{ const A = api(), c = restOn === i && A?.S.h ? byI(A.S.h, i) : null; if (!c) return; const v = c.version(k && c.codes[k] ? Number(k) : firstOf(c, A.S.n));
      try { window.Stage3D?.ahead?.(A.WHO_KEY[A.S.n], {item:v.id, state:v.state}); } catch { /* only a head start */ } }, 300);
  }
  function after(root, h) {
    const A = api(), k = A ? A.S.n + ':' + A.S.slot : ''; if (h && k !== S.railAt) { S.railAt = k; railView(h); }
    // a picture that can't be read: its card shows the place's icon instead (never an empty box), from now on
    if (root?.addEventListener && S.root !== root) { S.root = root; root.addEventListener('error', ev=>{ const im = ev.target, art = im?.closest?.('.nlp-art'); if (!art || im.tagName?.toLowerCase() !== 'image') return;
      const href = im.getAttribute('href') || ''; if (href) S.bad.add(href); art.classList.add('bad'); im.remove(); }, true); root.addEventListener('pointerover', hover, {passive:true}); }
  }
  const step = () => S.plan.some(Boolean) ? STEP : null;
  const reset = () => { S.plan = [null, null]; S.idx = null; S.tiles.clear(); S.litKey = null; S.said = null; S.pend = null; MOVED.clear(); };
  window.NpcPlaces = Object.freeze({favOf:favKey, gate, first:firstOf, merge, cards, count, forBox, boxHas, chrome, rail, shelf, tile, press, lit, find, placeName, groupName, cardOf, action, input, key, after, step, reset, view:railView,
    openGroup:sec=>only(String(sec || '')), showAll:()=>{ S.nonpc = false; }, alias:key=>ALIAS[key] || '', SECS, _state:S});
})();
