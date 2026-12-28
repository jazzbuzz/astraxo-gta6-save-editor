'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-23 Custom Build, the NPC Editor (Trial; the owner: "photocopy, with every tab, with every details", "make sure we have all the ...
// outfits"): the ONE place where the page's new files get the big lists and the exact pictures. It asks the engine once (engine/allparts.py,
// read only), keeps the answers while the program is open, and draws the page again when they are here. No picks and no words here.
//   window.NpcData = {
//     adult() -> bool, setAdult(h, v): the 18+ switch. In memory only: off at every start. Off: the engine never sends those rows at all
//     parts(h) -> {places:[place], cards:[card], byCode:Map(item -> its first card), at(id, state) -> {card, k, v} | null, adult:n} | null (asked
//        for, or not to be had: failed(what)). 2026-12-24 (the owner: "exactly the same as him"): one card a part, every colour and form of it inside
//        place: {key, sec, label, cats:[{cat, slot, part}]}: the game's slots of it: cat (8 hex digits), slot = the wardrobe slot ('' = none), part =
//           what it is (engine/drawings.py PLACES: piece | head | hair | brows | nails ...)
//        card: {i, place (index), key, sec, label, name (the game's own name of the version it starts with, or ''), model, body, flags, start (which
//           version a press puts on), pic (the code of its picture), cat, slot, part, n (how many versions), look, hm, eyes, also, mate, codes:[version]}
//           flags: 1 = 18+, 2 = no NPC wears it, 4 = never on the shelf (only so that a worn piece has a name and a picture), 8 = drawn as generated
//           hair, 16 / 32 = covers the chest / the hips; body: l Lucia, j Jason, b both, L/J the other builds of each, s skeletons (fits(card, n, other))
//        version: {id, state, key (id + state), k (its number in the card), name (the game's own, or ''), a (the game's colour map), cs (its three
//           colours 'rrggbb,rrggbb,rrggbb' or ''), col (one plain colour or ''), tone (the colour to show for it, or ''), u (0 the game wears this form of
//           the piece; 3 and more: nobody does; 5: a blank form), est (the colour here is an estimate), rec (its record is), npc, file (seen on an NPC / in
//           an outfit file), side ('l' | 'r' | '': only one of a pair), deco ('crosses' | 'crosses_sleeve' | ''), dot (has a colour dot), how:'g', ref:''}
//        .skins [Lucia, Jason]; skinFor(n, face) -> {torso:[id, state], legs:[id, state], tone} the body's skin of the colour of that face | {same:true} (the own body
//        has it already) | null (no face of a person); skinAt(n, id) -> {place, tone, own} | null: is this code a body's skin, and which half of it; skinWith(n, tone)
//     walk(card, worn, n) -> the versions the arrows go through; dots(card, n) -> those with a colour dot ([] when there is only one colour); n given:
//        only the open ones for character n (and worn)
//     2026-12-24 NO DEAD ENDS (the owner: "Why do I need show others if they're not working?"): the list says per character which versions no writer
//     puts on unless the save has the piece (engine/allparts.py 'closed'); /api/outfit_studio 'wear.opens' names those THIS save takes all the same
//     setOpen(n, keys) -> bool (changed): the closed versions (item + state) that are open all the same for n (the save's opens and what is worn)
//     openV(n) -> a number that changes with them; open(card, k, n) -> bool; any(card, n) -> bool (an open version at all); first(card, n) -> the
//        version a press puts on: its start when that is open, else the first open one the arrows go through, else the first open one; -1: none
//     shut(card, k, n) -> bool: closed in the list for n (whatever the save opens); a list without 'closed' (made before it): nothing is closed
//     shape(id, state) -> {model, a, cs, col, slot, cat, place, label, deco, start, u, look, hm, eyes} | null: what the figure draws for a code
//     has(h) -> bool: can the big list be had here at all (the demo without window.NpcDemo: no)
//     text(card) -> the card's text on the shelf (a face: the game's name of its head, else its label)
//     fits(card, n, other) -> bool: does the card belong to character n (0 Lucia, 1 Jason); other: every other body too (his chip "Other body types")
//     people(h) -> {groups, people:[{id, name, also, group, who, look, flags, n}], faces:[{id, name, who, look, flags}], ideas:[same], looks:n, adult:n} | null
//        look: our look with this very head ('' = nobody knows that face here); flags 4: only the face of that look goes on, 1: 18+
//     outfits(h, {who, group, q, start, count}) -> Promise({total, groups:[[name, n]], rows:[{id, name, group, who, flags, n, go, near, show}], start})
//     pick(h, kind, id) -> Promise({name, who, look, only, group, pieces:[[id, state, place, how]], clothes:[[id, state]]}); kind: npc | face | outfit | idea | look
//     find(h, codes) -> Promise({npc:Set, face:Set, idea:Set}): the numbers of those who have all these pieces
//     show(h, kind, ids) -> Promise(Map(id -> [[id, state, model, place]])): the main pieces of people, for the pictures of their cards
//     pics(h) -> {gt:Set, x:Set} | null; photo(id, model, state) -> {href, by} | null: the picture of its card (engine/rims/parts), else the exact photo
//        of the item (by 'GTATor', or one of GTA 6 Fits), else the exact model's picture; a card's other colour: GTA 6 Fits' photo of that very one ({exact:true});
//        fitsPhoto(h, code) -> the address of GTA 6 Fits' photo of this code, or ''; card(card) -> the address of a card's own picture
//     art(h, id, model, cls, state) -> html of that picture with its small credit under it, or '' (the page then draws its 3D thumb or its icon)
//     failed(what) -> bool, again(h, what), reset(), _state}
// In the demo (h.MOCK) nothing is ever asked: window.NpcDemo gives the same answers ({all_parts, all_people, all_outfits, all_pick, all_show,
// all_pics}: functions of the body), or there is none and the page is as it was without the big lists.
(() => {
  const HOW = 'gfpscu', BASE = '44e21c90', AGAIN = 30000, HEX8 = /^[0-9a-f]{8}$/;
  const S = {adult:false, got:new Map(), wait:new Map(), bad:new Map(), n:0, open:[{sig:'', keys:new Set(), v:0}, {sig:'', keys:new Set(), v:0}]};
  const adult = () => S.adult;
  // one question, asked once: the answer is kept (made: what the page keeps of it); a failure is asked again half a minute later at the next drawing
  async function ask(h, name, body) {
    if (h.MOCK) { const f = window.NpcDemo?.[name]; if (typeof f !== 'function') throw {code:'demo'}; return JSON.parse(JSON.stringify(await f(body))); }
    const more = name === 'all_parts' ? window.NpcCustom?.load?.(h) : null, r = await h.request(name, body); if (more) await more; return r;      // (2026-12-28: a custom in the save has its card from the start)
  }
  function keep(h, key, name, body, made) {
    if (S.got.has(key)) return S.got.get(key);
    const bad = S.bad.get(key);
    if (S.wait.has(key) || (bad && Date.now() - bad < AGAIN)) return null;
    if (h.MOCK && typeof window.NpcDemo?.[name] !== 'function') return null;
    const n = S.n;
    S.wait.set(key, ask(h, name, body).then(r=>{ if (S.n !== n) return; S.got.set(key, made(r)); S.bad.delete(key); }, ()=>{ if (S.n === n) S.bad.set(key, Date.now()); })
      .finally(()=>{ if (S.n !== n) return; S.wait.delete(key); if (h.soon) h.soon(true); else h.render?.(); }));
    return null;
  }
  // a card: its versions are made when they are asked for first (47,000 of them in all), and then kept
  const hex8 = n => n.toString(16).padStart(8, '0');
  class Card {
    constructor(T, [i, place, cat, label, model, body, flags, pic, start, v, more]) {
      const P = T.places[place] || {key:'', sec:'', cats:[]}, C = P.cats[cat] || {cat:'', slot:'', part:''};
      Object.assign(this, {i, place, key:P.key, sec:P.sec, label, model, body, flags, start, cat:C.cat, slot:C.slot || (C.cat === '596dbab8' && T.suits ? Object.entries(T.suits).find(([a])=>String(model || '').startsWith(a))?.[1] : '') || '', part:C.part, n:v.length / 6,
        name:T.names[v[start * 6 + 4]] || '', look:more?.look || '', hm:more?.hm || '', eyes:more?.eyes || null, also:more?.also || '', mate:more?.mate || [], best:'g'});
      Object.defineProperties(this, {T:{value:T}, raw:{value:v}, made:{value:null, writable:true}});
      const first = hex8(v[start * 6]) + T.states[v[start * 6 + 1]];
      this.pic = pic || first; this.own = T.drawn.has(i) ? first : '';   // (own: the photo shows another version or colour than a press puts on: our own figure's picture)
    }
    get codes() { return this.made || (this.made = Array.from({length:this.n}, (_, k)=>this.version(k))); }
    version(k) {
      if (this.made) return this.made[k];
      const T = this.T, v = this.raw, o = k * 6, id = hex8(v[o]), state = T.states[v[o + 1]], tone = T.tones[v[o + 3]] || '', m = v[o + 5], three = tone.includes(',');
      return {id, state, key:id + state, k, name:T.names[v[o + 4]] || '', a:T.maps[v[o + 2]] || '', cs:three ? tone : '', col:three ? '' : tone, tone:mean(tone), u:m & 7, rec:!!(m & 8),
        est:!!(m & 16), npc:!!(m & 32), file:!!(m & 64), side:m & 128 ? 'l' : m & 256 ? 'r' : '', deco:m & 512 ? 'crosses' : m & 1024 ? 'crosses_sleeve' : '', dot:!!(m & 2048), how:'g', ref:''};
    }
  }
  // one colour to show for a version: the first of its three (the main cloth), as his page paints a dot
  const mean = tone => tone.split(',')[0] || '';
  function readParts(r) {
    const places = (r.places || []).map(([key, sec, label, cats])=>({key, sec, label, cats:(cats || []).map(([cat, slot, part])=>({cat, slot, part}))}));
    const T = {places, states:r.states || [BASE], maps:r.maps || [''], tones:r.tones || [''], names:r.names || [''], drawn:new Set(r.drawn || []), suits:r.suits || null};      // (suits: a fur suit counts as a one-piece, a fish tail as trousers: engine/anywear.py SUITS)
    // (closed: per character Map(card number -> null: all its versions | Set of its version numbers); none in an older list)
    T.shut = [0, 1].map(n=>{ const m = new Map(), rows = Array.isArray(r.closed?.[n]) ? r.closed[n] : []; for (const row of rows) if (Array.isArray(row) && Number.isInteger(row[0])) m.set(row[0], row.length > 1 ? new Set(row.slice(1)) : null); return m; });
    const cards = (r.cards || []).map(row=>new Card(T, row)), byCode = new Map(), more = new Map();
    T.shutKeys = T.shut.map(m=>{ const L = new Set(); if (m.size) for (const c of cards) if (m.has(c.i)) { const s = m.get(c.i); for (let k = 0; k < c.n; k++) if (!s || s.has(k)) L.add(hex8(c.raw[k * 6]) + T.states[c.raw[k * 6 + 1]]); } return L; });
    for (const c of cards) for (let o = 0; o < c.raw.length; o += 6) {
      const id = hex8(c.raw[o]), had = byCode.get(id);
      if (!had) byCode.set(id, c); else if (had !== c) { const l = more.get(id); if (!l) more.set(id, [had, c]); else if (!l.includes(c)) l.push(c); }   // (a hat and the same hat the other way round: two cards)
    }
    const kOf = (c, id, state) => { const n = parseInt(id, 16), v = c.raw; for (let o = 0; o < v.length; o += 6) if (v[o] === n && (state === null || T.states[v[o + 1]] === state)) return o / 6; return -1; };
    function at(id, state) {                                                                      // id: 8 hex digits, or 16 (with its state)
      const s = String(id || '').toLowerCase(), it = s.slice(0, 8), st = String(state || s.slice(8) || BASE).toLowerCase(), first = byCode.get(it);
      if (!first) return null;
      for (const c of more.get(it) || [first]) { const k = kOf(c, it, st); if (k >= 0) return {card:c, k, v:c.version(k)}; }
      const k = Math.max(0, kOf(first, it, null)); return {card:first, k, v:first.version(k)};
    }
    // The figure's own index knows an item only by its id: ONE model with ONE colour for it, those of its basic version. plain(id, state): true when this
    // version looks like that one; false when it has another model (a jacket half open, a hat the other way round) or another colour: it needs its own shape
    const looks = new Map();
    function plain(id, state) {
      const it = String(id || '').toLowerCase().slice(0, 8), st = String(state || BASE).toLowerCase(), first = byCode.get(it); if (!first || st === BASE) return true;
      let l = looks.get(it);
      if (!l) { l = new Map(); const n = parseInt(it, 16); for (const c of more.get(it) || [first]) for (let o = 0; o < c.raw.length; o += 6) if (c.raw[o] === n) { const s = T.states[c.raw[o + 1]]; if (!l.has(s)) l.set(s, new Set()); l.get(s).add([c.model, c.raw[o + 2], c.raw[o + 3]].join('|')); } looks.set(it, l); }
      const mine = l.get(st); if (!mine) return true;
      const base = l.get(BASE); return base ? [...mine].every(x=>base.has(x)) : new Set([...l.values()].flatMap(s=>[...s])).size === 1;
    }
    const inks = readInks(r.inks, byCode);
    // 2026-12-28 a custom (ui/npc-custom.js: a plain piece with another picture, cloth or print): its card is made when its code is asked for, with the place and the picture
    // of the plain piece's card. It stands on no shelf (flag 4): the group Custom offers them
    let byModel = null; const had = byCode.get.bind(byCode), known = byCode.has.bind(byCode);
    const push = (L, v) => { const i = L.lastIndexOf(v); return i >= 0 ? i : L.push(v) - 1; };
    function custom(id) {
      const m = window.NpcCustom?.look?.(id); if (!m) return undefined;
      if (!byModel) { byModel = new Map(); for (const c of cards) if (!byModel.has(c.model)) byModel.set(c.model, c); }
      const b = byModel.get(m.model); if (!b) return undefined;
      const cat = Math.max(0, places[b.place].cats.findIndex(x=>x.cat === m.cat)), v = [parseInt(id, 16), push(T.states, m.state), push(T.maps, m.a), push(T.tones, m.cs || m.col), T.names.push(m.name) - 1, 0];
      const c = new Card(T, [cards.length, b.place, cat, m.name, b.model, b.body, b.flags & 1 | 4, b.pic, 0, v]); c.custom = m; c.pic = m.pic || b.pic; c.own = m.pic ? '' : b.own; cards.push(c); byCode.set(m.id, c); return c;
    }
    byCode.get = k => had(k) || (HEX8.test(k) ? custom(k) : undefined); byCode.has = k => known(k) || (HEX8.test(k) && !!custom(k));
    return {places, cards, byCode, at, plain, inks, adult:r.adult || 0, grown:new Set(r.grown || []), ...readSkins(r.skins), hues:r.hues && typeof r.hues === 'object' ? r.hues : {},
      // 2026-12-25 the Chrome section (engine/allparts.py chrome): one card a colour: {g: its group, card, k: which version of it, name, pic: its photo or our own figure's picture}
      chrome:(Array.isArray(r.chrome) ? r.chrome : []).map(([g, id, state, name, from])=>{ const x = at(id, state); return x && x.v.id === id && x.v.state === state ? {g, card:x.card, k:x.k, name, pic:`/pic/${from === 'o' ? 'o' : 'p'}/${id}${state}.webp`} : null; }).filter(Boolean)};
  }
  // 2026-12-24 every tattoo of the game beside the parlours' (engine/inks.py): each one a card like any other piece (its place: the game's own, one tattoo a
  // place), in no place of the list: the tattoo window shows them. ink {zone, owner: 3 worn by NPCs, 4 a variant, 0 no wearer known, pic, by: who wears it}
  const INK0 = 1e6;
  function readInks(r, byCode) {
    const none = {cards:[], sets:[], shop:new Set(), zones:[], zoneOf:()=>''}; if (!Array.isArray(r?.rows) || !r.rows.length) return none;
    const T = {places:r.places.map(p=>({key:'ink:' + p, sec:'ink', label:'', cats:[{cat:p, slot:'', part:'ink'}]})), states:[BASE], maps:[''], tones:[''], names:[''], drawn:new Set(), shut:[new Map(), new Map()], shutKeys:[new Set(), new Set()]};
    const cards = r.rows.map(([id, name, zone, place, owner, who, pic], k)=>{ T.names.push(name);
      const c = new Card(T, [INK0 + k, place, 0, name, 'tattoo', who || 'b', 0, '', 0, [parseInt(id, 16), 0, 0, 0, k + 1, 8]]);
      c.ink = {id, zone:r.zones[zone] || 'none', owner, pic:!!pic, by:[]}; if (!who) for (const n of [0, 1]) { T.shut[n].set(c.i, null); T.shutKeys[n].add(id + BASE); } if (!byCode.has(id)) byCode.set(id, c); return c; });
    const sets = (r.sets || []).map(([person, name, who, L])=>{ const l = L.map(k=>cards[k]).filter(Boolean); for (const c of l) c.ink.by.push(name); return {person, name, who, cards:l}; });
    // (a tattoo the list only knows by its number is called after who wears it)
    cards.forEach((c, k)=>{ if (!c.label && c.ink.by.length) { c.label = c.ink.by[0] + (c.ink.by.length > 1 ? ' +' + (c.ink.by.length - 1) : ''); T.names[k + 1] = c.label; c.name = c.label; } });
    const own = r.parlour && typeof r.parlour === 'object' ? r.parlour : {}, zoneOf = id=>{ const z = Object.hasOwn(own, id) ? r.zones[own[id]] : ''; return z && z !== 'none' ? z : ''; };      // (the body part of a tattoo of the parlours)
    return {cards, sets, shop:new Set(r.shop || []), zones:r.zones, zoneOf};
  }
  // 2026-12-24 the body's skin of every face (engine/allparts.py skins). An engine without it: null, the faces come alone as before
  const TORSO = '3817131d', LEGS = '44925bfd';
  function readSkins(list) {
    if (!Array.isArray(list) || list.length !== 2) return {skins:null, skinFor:()=>null, skinAt:()=>null, skinWith:()=>null};
    const words = s => String(s || '').split(' ').filter(Boolean), skins = list.map(x=>{
      const face = new Map(), kit = new Map(); (x.face || []).forEach((s, n)=>words(s).forEach(k=>face.set(k, n))); words(x.same).forEach(k=>face.set(k, -1));
      for (const [tone, up, low] of x.tone || []) { words(up).forEach(k=>kit.set(k, {place:TORSO, tone, own:false})); words(low).forEach(k=>kit.set(k, {place:LEGS, tone, own:false})); }
      (x.own || []).forEach((k, i)=>kit.set(k, {place:i ? LEGS : TORSO, tone:'', own:true})); (x.mine || []).forEach(k=>kit.set(k, {place:'', tone:'', ...kit.get(k), own:true}));
      return {line:x.line || [], own:x.own || [], face, kit}; });
    const pair = l => (l ? {torso:[l[0], BASE], legs:[l[1], BASE], tone:l[2]} : null);
    return {skins, skinFor:(n, id)=>{ const X = skins[n], i = X?.face.get(String(id || '').toLowerCase()); return i === undefined ? null : i < 0 ? {same:true} : pair(X.line[i]); },
      skinAt:(n, id)=>skins[n]?.kit.get(String(id || '').toLowerCase()) || null, skinWith:(n, tone)=>pair(skins[n]?.line.find(l=>l[2] === tone))};
  }
  // the arrows pass by the forms the game does not use for the piece and one shoe of a pair (when there is nothing else: all of them)
  function walk(card, worn, n) {
    const L = n === 0 || n === 1 ? card.codes.filter(x=>x.key === worn || open(card, x.k, n)) : card.codes, ok = [x=>!x.u && !x.side, x=>!x.side, ()=>true].find(f=>L.some(f));
    return L.filter(x=>x.key === worn || ok(x));
  }
  const dots = (card, n) => { const L = card.codes.filter(x=>x.dot && (n !== 0 && n !== 1 || open(card, x.k, n))); return new Set(L.map(x=>x.cs || x.col)).size > 1 ? L : []; };
  // ---- 2026-12-24 NO DEAD ENDS: what is closed for a character, and what this save opens again
  const who = n => n === 1 ? 1 : 0;
  function setOpen(n, keys) {
    const K = S.got.get('parts|' + S.adult)?.cards?.[0]?.T?.shutKeys?.[who(n)];   // (only the closed ones matter: a press of an open card changes nothing here)
    const L = [...new Set((keys || []).map(k=>String(k || '').toLowerCase()).filter(k=>/^[0-9a-f]{16}$/.test(k) && (!K || K.has(k))))].sort(), sig = L.join(), o = S.open[who(n)];
    if (o.sig === sig) return false;
    S.open[who(n)] = {sig, keys:new Set(L), v:o.v + 1}; return true;
  }
  const openV = n => S.open[who(n)].v;
  const shut = (card, k, n) => { const m = card?.T?.shut?.[who(n)]; if (!m || !m.has(card.i)) return false; const s = m.get(card.i); return !s || s.has(k); };
  const keyAt = (card, k) => hex8(card.raw[k * 6]) + card.T.states[card.raw[k * 6 + 1]];
  const open = (card, k, n) => !!card && Number.isInteger(k) && k >= 0 && k < card.n && (!shut(card, k, n) || S.open[who(n)].keys.has(keyAt(card, k)));
  function any(card, n) {
    const m = card?.T?.shut?.[who(n)]; if (!card || !m || !m.has(card.i)) return !!card;
    const s = m.get(card.i); if (s && s.size < card.n) return true;
    if (!S.open[who(n)].keys.size) return false;
    for (let k = 0; k < card.n; k++) if (open(card, k, n)) return true;
    return false;
  }
  function first(card, n) {
    if (!card) return -1;
    if (open(card, card.start, n)) return card.start;
    const L = walk(card, '', n); if (L.length) return L[0].k;
    for (let k = 0; k < card.n; k++) if (open(card, k, n)) return k;
    return -1;
  }
  function shape(id, state) {
    const got = S.got.get('parts|' + S.adult)?.at(id, state); if (!got) return null;
    const {card:c, v} = got;
    return {model:c.model, a:v.a, cs:v.cs, col:v.col, slot:c.slot, cat:c.cat, part:c.part, place:c.key, label:c.T.places[c.place]?.label || '', deco:v.deco, start:c.start, u:v.u, look:c.look, cloth:c.custom?.cloth || '', hm:c.hm, eyes:c.eyes ? {model:c.eyes[0], a:c.eyes[1], ef:c.eyes[2]} : null};
  }
  const plain = (id, state) => S.got.get('parts|' + S.adult)?.plain(id, state) ?? true;
  const readPeople = r => ({groups:r.groups || [], looks:r.looks || 0, adult:r.adult || 0,
    people:(r.people || []).map(([id, name, also, group, who, look, flags, n, twin, same, has])=>({id, name, also, group:r.groups?.[group] || '', who, look, flags, n, twin:twin || 0, same:!!same, has:has ?? -1})),
    faces:(r.faces || []).map(([id, name, who, look, flags])=>({id, name, who, look, flags})), ideas:(r.ideas || []).map(([id, name, who, look, flags])=>({id, name, who, look, flags}))});
  const parts = h => keep(h, 'parts|' + S.adult, 'all_parts', {adult:S.adult}, readParts);
  // an 18+ piece while the switch is off: only its bare code is known (item + state)
  const grown = (id, state) => !!S.got.get('parts|false')?.grown?.has(String(id || '').toLowerCase() + String(state || BASE).toLowerCase());
  const has = h => !!h && (!h.MOCK || typeof window.NpcDemo?.all_parts === 'function');   // (the demo without its lists: never; the page stays as it was)
  const people = h => keep(h, 'people|' + S.adult, 'all_people', {adult:S.adult}, readPeople);
  const pics = h => keep(h, 'pics|' + S.adult, 'all_pics', {adult:S.adult}, r=>({gt:new Set(r.gt || []), gf:new Set(r.gf || []), n:new Set(r.n || []), near:new Set(r.nz?.near || []), whole:new Set(r.nz?.whole || []), x:new Set(r.x || []), z:new Map(Object.entries(r.z || {}))}));
  // the text of a card on the shelf (his page): a face shows the game's own name of its head when it has one, every other card its label
  const text = c => (c.key === 'x:faces-heads' && c.name) || c.label;
  const fits = (c, n, other) => !!other || c.body === 'b' || c.body === (n ? 'j' : 'l') || c.body === (n ? 'J' : 'L');
  // answers asked for by a click or a scroll: the last 60 are kept
  function once(h, name, body) {
    const key = name + '|' + JSON.stringify(body);
    if (!S.got.has(key)) {
      const p = ask(h, name, body); S.got.set(key, p); p.catch(()=>S.got.delete(key));
      const old = [...S.got.keys()].filter(k=>k.startsWith('all_')); for (const k of old.slice(0, Math.max(0, old.length - 60))) S.got.delete(k);
    }
    return S.got.get(key);
  }
  const outfits = (h, o) => once(h, 'all_outfits', {who:o.who === 1 ? 1 : 0, group:o.group || null, q:String(o.q || '').slice(0, 200), start:o.start || 0, count:o.count || 60, adult:S.adult, ...(Array.isArray(o.ids) ? {ids:o.ids.slice(0, 4000)} : {})});   // (ids: only these, the favourites)
  // who has these pieces (all of them): {npc:Set, face:Set, idea:Set} of their numbers
  const find = (h, codes) => once(h, 'all_find', {codes:codes.slice(0, 24).map(String), adult:S.adult}).then(r=>({npc:new Set(r.npc || []), face:new Set(r.face || []), idea:new Set(r.idea || [])}));
  const pick = (h, kind, id) => once(h, 'all_pick', {kind, id:Number(id), adult:S.adult});
  const show = (h, kind, ids) => once(h, 'all_show', {kind, ids:ids.map(Number).slice(0, 120), adult:S.adult}).then(r=>new Map(Object.entries(r.show || {}).map(([k, v])=>[Number(k), v])));
  function setAdult(h, v) { const on = v === true; if (on === S.adult) return; S.adult = on; if (!on) for (const k of [...S.got.keys()]) if (/\|true$|"adult":true/.test(k)) S.got.delete(k); h?.render?.(); }   // (off: those rows are gone from the page, too)
  // the picture of a piece: that of its card, else its own photo (its very colour), else the picture of its exact model (another colour, maybe)
  const cardPic = c => c.ink ? c.ink.pic ? `pic/j/${c.ink.id}.webp` : '' : c.own ? `pic/o/${c.own}.webp` : `pic/p/${c.pic}.webp`;
  // 2026-12-27 GTA 6 Fits' photo of exactly this code ('' when there is none, or while the list is on its way)
  const fitsPhoto = (h, code) => HEX8.test(code) && pics(h)?.gf?.has(code) ? `pic/gf/${code}.webp` : '';
  // (the same as html, for the pages that draw a piece themselves)
  const fitsArt = (h, code, cls = '') => { const href = fitsPhoto(h, code); return href ? `<span class="nl-pic${cls ? ' ' + h.esc(cls) : ''}"><svg viewBox="0 0 256 256" aria-hidden="true"><image href="${href}" width="256" height="256" preserveAspectRatio="xMidYMid meet"/></svg></span>` : ''; };
  function photo(id, model, state) {
    const k = String(id || '').toLowerCase().slice(0, 8), m = String(model || ''), got = S.got.get('parts|' + S.adult)?.at(id, state);
    const P = S.got.get('pics|' + S.adult);
    // (its photos show a piece worn the plain way, so only that state)
    if (got && !got.card.ink && got.v.state === BASE && got.v.key !== (got.card.own || got.card.pic) && P?.gf?.has(k)) return {href:`pic/gf/${k}.webp`, by:'', exact:true};
    if (got) { const href = cardPic(got.card); return href ? {href, by:'', box:got.card.ink ? '0 0 256 256' : ''} : null; }
    if (!P) return null;
    if (HEX8.test(k) && P.gt.has(k)) return {href:`pic/gt/${k}.webp`, by:'GTATor'};
    if (HEX8.test(k) && P.gf?.has(k)) return {href:`pic/gf/${k}.webp`, by:'', exact:true};
    if (/^[a-z0-9_]{1,96}$/.test(m) && P.x.has(m)) { const z = P.z.get(m); return {href:`pic/x/${m}.webp`, by:'', box:z ? `${+z[0]} ${+z[1]} ${+z[2]} ${+z[2]}` : ''}; }   // (box: the part that shows the piece: a ring's hand)
    return null;
  }
  function art(h, id, model, cls = '', state = '') {
    if (h) pics(h);
    const p = photo(id, model, state); if (!p) return '';
    return `<span class="nl-pic${cls ? ' ' + h.esc(cls) : ''}"><svg viewBox="${p.box || '0 0 256 256'}" aria-hidden="true"><image href="${p.href}" width="256" height="256" preserveAspectRatio="xMidYMid meet"/></svg>${p.by ? `<small class="pic-by">${p.by}</small>` : ''}</span>`;
  }
  // 2026-12-24 one of the game's people (their number; one of our looks: 'l_' + its id) as our own figure shows them, with exactly the pieces that go on ('' while there
  // is no such picture)
  const PEOPLE_BOX = '0 0 240 300', HEAD_BOX = {near:'10 5 220 220', whole:'90 2 60 60', '':'70 4 100 100'};
  // (head: only the head, for a round picture)
  const person = (h, id, cls = '', head = false) => pics(h)?.n?.has(String(id)) ? `<span class="nl-pic nl-person${cls ? ' ' + h.esc(cls) : ''}"><svg viewBox="${head ? HEAD_BOX[pics(h).near.has(String(id)) ? 'near' : pics(h).whole.has(String(id)) ? 'whole' : ''] : PEOPLE_BOX}" aria-hidden="true"><image href="pic/n/${h.esc(String(id))}.webp" width="240" height="300" preserveAspectRatio="xMidYMid slice"/></svg></span>` : '';
  const failed = what => [...S.bad.keys()].some(k=>k.split('|')[0] === what);
  const again = (h, what) => { for (const k of [...S.bad.keys()]) if (!what || k.split('|')[0] === what) S.bad.delete(k); h?.render?.(); };
  const reset = () => { S.n++; S.adult = false; S.got.clear(); S.wait.clear(); S.bad.clear(); S.open = S.open.map(o=>({sig:'', keys:new Set(), v:o.v + 1})); };
  window.NpcData = Object.freeze({find, HOW, adult, setAdult, grown, parts, has, fits, text, walk, dots, setOpen, openV, open, any, first, shut, shape, plain, people, outfits, pick, show, pics, photo, fitsPhoto, fitsArt, card:cardPic, art, person, failed, again, reset, _state:S});
})();
