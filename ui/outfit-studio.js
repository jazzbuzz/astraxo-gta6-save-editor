'use strict';
// 2026-12-11 Outfit editor (Trial; the owner on Save Garage's: "lets do the same and bring everything ... inside our loader
// and even more organized and very user friendly like him in our theme!"). It grew out of the Outfit studio of 2026-12-10:
// the file, the ost* names and window.OutfitStudio stay.
//
// One page, three steps: pick an outfit, change its clothes, save (Outfits, Create has the Lucia/Jason switch). The data comes from POST /api/outfit_studio
// (engine/outfit_builder.py, read only). The picked outfit IS the look: every tap goes at once into the Outfit editor's
// basket (basket.oedit; the same as the save's own outfit takes it out again), the Outfit editor's own check (POST
// /api/outfit_editor_check) says by itself whether it can be saved, and Prepare changes writes it as 'outfitEditor'.
// Nothing here writes a save or decides what may be written. "Wear it now" is the Clothing tab's single-piece path.
//
// app.js hands in a host object (studioHost there) and calls embed(h, who), action(name, el, h), input(el, h),
// change(el, h) and after(root, h). No timers, no network of its own, no pictures but the page's picBox. A click draws only
// the parts that changed (h.redraw). The steps, the categories, the crop of the pictures and the words of the share line
// follow Save Garage 1.57.0's Outfit editor (its ui/app.js, Copyright (C) 2026 NotHGM, GPL-3.0 with the additional terms in
// NOTICE-SaveGarage).
(() => {
  const PAGE = 36, DOTS = 9, MAX_LOOK = 60;                           // 36: whole rows of 2, 3, 4 and 6 cards
  const GENERIC = 'cbe62f7c', NONE = '00000000', BASE = '44e21c90';   // the name "Outfit", no name, the usual way of wearing
  const BRA = '3edc3c10', TOP = '025dd593';       // Lucia never wears a bra with a top in 145 game-written outfits (data)
  const HEX8 = /^[0-9a-f]{8}$/, WHO_KEY = ['lucia', 'jason'], CREDIT = 'via six.mics.dev (Mic Scripts)';
  const CATS = ['all', 'tops', 'bottoms', 'shoes', 'hats', 'glasses', 'jewellery', 'under', 'full', 'other', 'npc', 'looks'];
  // what belongs to one save: another save (reset) starts it again
  const blank = () => ({data:[null, null], idx:[null, null], sel:['now', 'now'], hist:[[], []], pick:[new Map(), new Map()], checks:new Map(), run:null, hide:[new Set(), new Set()],
    paste:{text:'', busy:false, res:null}, msg:null, place:null, pop:null, menu:'', cols:'', peek:'', lit3d:''});
  const S = {n:0, cat:'all', sub:'', q:'', owned:false, page:1, adv:false, how:false, want:null, wish:'', then:'', forSave:null, h:null, root:null,
    stage:null, stage3d:null, el3d:null, failed3d:false, key3d:'', hid3d:'', names3d:new Map(), miss3d:[], sim3d:[], thumbs:new Map(), seen3d:null,
    box:new Map(), bare:new Set(), lit:null, bar:null, barSize:null, ...blank()};
  // the page's line icons by category and kind; by body place for the flat board
  const CAT_ICON = {all:'grid', tops:'shirt', bottoms:'trousers', shoes:'shoe', hats:'cap', glasses:'glasses', jewellery:'gem', under:'briefs', full:'onepiece', other:'glove', npc:'users', looks:'hanger'};
  const SUB_ICON = {jackets:'jacket', gilets:'jacket', hoodies:'jacket', socks:'sock', wrist:'clock', armour:'shield', badges:'star', bags:'folder'};
  const PLACE_ICON = {head:'cap', face:'glasses', top:'shirt', under:'briefs', hands:'glove', legs:'trousers', feet:'shoe', extras:'sparkle'};
  const PLACE_CAT = {head:'hats', face:'glasses', top:'tops', under:'under', hands:'jewellery', legs:'bottoms', feet:'shoes', extras:'other'};
  const CAT_VIEW = {all:'full', looks:'full', full:'full', under:'full', tops:'top', bottoms:'legs', shoes:'feet', hats:'face', glasses:'face'}, SUB_VIEW = {ears:'face', neck:'top', neckwear:'top', wrist:'hands', gloves:'hands', bags:'back', belts:'legs', holsters:'legs', armour:'top'};
  const iconOf = x => SUB_ICON[x?.sub] || CAT_ICON[x?.cat] || PLACE_ICON[x?.place] || 'hanger';
  const GLYPH = {more:'<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>', eye:'<path d="M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6z"/><circle cx="12" cy="12" r="2.8"/>',
    copy:'<rect x="8.5" y="8.5" width="12" height="12" rx="2.5"/><path d="M15.5 8.5V6A2.5 2.5 0 0 0 13 3.5H6A2.5 2.5 0 0 0 3.5 6v7A2.5 2.5 0 0 0 6 15.5h2.5"/>', code:'<path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/>'};
  const glyph = k => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${GLYPH[k]}</svg>`;

  // ---- drawing ----------------------------------------------------------------------------------------------------------
  // parts: [[selector, html], ...]; none: the whole editor. rest() gives the parts that follow right after the next picture,
  // so the clicked card answers at once, on a slow PC too. What also changes the page outside keeps h.render()
  const draw = (h, parts, rest) => h.redraw ? h.redraw(parts || [['#ost-app', page(h)]], rest) : h.render();
  const ready = h => { const d = dataOf(h, S.n)?.d; return d && !d.problem ? d : null; };
  const boardPart = h => use3d(h) ? [] : [['#ost-board', board(h, S.n)]];   // the 3D stage draws itself (after)
  function pickParts(h) {   // the categories, the cards and the flat board, which lights the open place
    const d = ready(h), V = d && view(h, S.n, d);
    return d ? [['#ost-areas', areas(h, V)], ['#ost-main', main(h, S.n, d, V)], ...boardPart(h)] : [];
  }
  function sideParts(h) {   // what follows from a change of the picked outfit
    const n = S.n, d = ready(h);
    return d ? [['#ost-outfits', outfits(h, n, d)], ['#ost-code', codeLine(h, n, d)], ['#ost-look', lookPanel(h, n, d)], ['#ost-save', saveCard(h, n, d)], ['#ost-areas', areas(h, view(h, n, d))],
      ['#ost-adv', advanced(h, n, d)], ['#ost-space', space(h, n, d)], ...boardPart(h)] : [];
  }
  // a tap that changes the outfit: first the cards that went on or off (no element comes or goes there), then everything
  // that follows from it, and the page's bar at the bottom (h.bar). also: ids of more pieces whose cards changed
  function tap(h, act, also = []) {
    const n = S.n, d = ready(h); if (!d) return;
    const looks = S.cat === 'looks' ? d.looks || [] : [], was = new Set(ids(h, n)), had = looks.filter(l=>lookOn(h, n, l));
    act();
    const now = new Set(ids(h, n)), ix = index(h, n), parts = [], add = (id, html) => { if (h.find('#' + id)) parts.push(['#' + id, html()]); };
    const gone = [...was].filter(x=>!now.has(x)), came = [...now].filter(x=>!was.has(x));
    for (const t of new Set([...gone, ...came, ...also].map(x=>ix.get(x)?.t).filter(Boolean))) add(cardId(n, t), ()=>card(h, n, t, now));
    for (const l of looks) if (had.includes(l) !== lookOn(h, n, l)) add(lookId(n, l), ()=>lookCard(h, n, l));
    const rest = () => { if (!ready(h)) return []; S.then = S.lead || 'row'; S.lead = ''; return h.bar?.() ? [] : sideParts(h); };
    if (parts.length) { draw(h, parts, rest); return; }
    const more = rest(); if (more.length) draw(h, more);
  }
  // the new row of the outfit is in view in its own list; the page itself never moves
  function toRow(h) {
    const r = h.find('.ost-look-row.pop'), l = r?.parentNode?.parentNode;
    if (!l || typeof r.offsetTop !== 'number' || typeof l.scrollTop !== 'number' || l.scrollHeight <= l.clientHeight) return;
    const a = r.getBoundingClientRect(), b = l.getBoundingClientRect();
    if (a.top < b.top) l.scrollTop += a.top - b.top - 6; else if (a.bottom > b.bottom) l.scrollTop += a.bottom - b.bottom + 6;
  }
  // another category, filter or search starts at its first card, also when the old list was scrolled far down
  function toTop(h) {
    const y = h.find('#ost-main')?.getBoundingClientRect?.().top, bar = h.find('#ost-top');
    if (typeof y !== 'number' || !bar) return;
    const stick = parseFloat(getComputedStyle(bar).top) || 0;
    if (y < stick - 1) window.scrollBy(0, y - stick);
  }
  // where the categories do not all fit (a low window) the open one comes into view
  function toTab(h) {
    const row = h.find('#ost-areas'), on = row?.querySelector?.('.ost-tab.on');
    if (!on || (S.lit?.row === row && S.lit.cat === S.cat)) return;
    const a = row.getBoundingClientRect?.(), b = on.getBoundingClientRect?.(); if (!a || !b) return;
    S.lit = {row, cat:S.cat};
    if (b.top < a.top || b.bottom > a.bottom) row.scrollTop += b.top - a.top - (a.height - b.height) / 2;
  }
  // how much of the window the page's bar at the bottom covers (its rows differ by window and language): the parts that stay
  // in view end above it. On <html>, so a redraw of the page leaves it there
  function foot(root) {
    const bar = root?.querySelector?.('.action-bar') || null, css = document.documentElement?.style;
    if (bar === S.bar || typeof ResizeObserver !== 'function' || !css?.setProperty) return;
    S.barSize?.disconnect(); S.bar = bar; S.barSize = null;
    if (!bar) { css.removeProperty('--ost-foot'); return; }
    S.barSize = new ResizeObserver(()=>{ if (bar.isConnected) css.setProperty('--ost-foot', `${Math.round(bar.offsetHeight) + 28}px`); });
    S.barSize.observe(bar);
  }

  // ---- data -------------------------------------------------------------------------------------------------------------
  function dataOf(h, n) { const d = S.data[n]; return d && d.for === h.selected() ? d : null; }
  async function load(h, n, force) {
    const cur = S.data[n], sel = h.selected();
    if (!force && cur && cur.for === sel && (cur.loading || cur.d || cur.error)) return;
    // 2026-12-11 review (page-logic-1): the answer belongs to the save (and the ask) it was asked for: one that comes after
    // the save changed (reset, a newer ask) is dropped, never stored under the save chosen meanwhile
    const mine = S.data[n] = {for:sel, loading:true, d:null, error:''}; S.idx[n] = null;
    await null;   // asked while the page draws: the answer draws after that
    try {
      const d = h.MOCK ? h.demo(n) : await h.request('outfit_studio', {slot:sel, who:n});
      if (S.data[n] !== mine) return;
      for (const t of d?.tiles || []) if (t.pic) for (const v of t.v) v.pic = t.pic;   // the picture all of its colours share stands on the style once
      S.data[n] = {for:sel, loading:false, d, error:''};
    } catch (e) { if (S.data[n] !== mine) return; S.data[n] = {for:sel, loading:false, d:null, error:e?.detail || e?.code || String(e)}; }
    const wish = !!S.want; draw(h);
    if (wish && !S.want && !h.bar?.()) { const d = ready(h); if (d) draw(h, [['#ost-save', saveCard(h, S.n, d)]]); }   // show() put an outfit in: the page's bar counts it
  }
  // id -> {t, v} (a style and one of its colours). Beside it pos (style -> its number, for the card's id) and order.
  // 2026-12-11 (the owner: "it should only be clickable and stay in its place!"): the order is fixed once per save, never by
  // what is on: styles that can be saved, then those with a picture, then by name
  function index(h, n) {
    const d = S.data[n]?.d;
    if (!d) return new Map();
    if (S.idx[n]?.d === d) return S.idx[n].map;
    const map = new Map(), pos = new Map(), key = new Map(), tiles = d.tiles || [];
    tiles.forEach((t, i)=>{ pos.set(t, i); for (const v of t.v) map.set(v.id, {t, v}); key.set(t, [t.v.every(v=>v.why) ? 1 : 0, t.v.some(v=>hasPic(h, n, v)) ? 0 : 1]); });
    const order = [...tiles].sort((a, b)=>{ const x = key.get(a), y = key.get(b); return x[0] - y[0] || x[1] - y[1] || a.name.localeCompare(b.name); });
    S.idx[n] = {d, map, pos, order, hay:null};
    return map;
  }
  const cardId = (n, t) => `ost-c${n}-${S.idx[n].pos.get(t)}`, vOf = (h, n, id) => index(h, n).get(id)?.v || null;
  function info(h, n, id) {
    const x = index(h, n).get(id), d = S.data[n]?.d;
    if (x) return {id, name:x.t.name, tone:x.v.tone || null, slot:x.t.slot || null, place:x.t.place || 'extras', cat:x.t.cat, sub:x.t.sub, pic:x.v.pic || null, sg:!!x.v.sg, code:x.v.code || null, v:x.v, t:x.t};
    const p = d?.pieces?.[id] || d?.others?.[id];
    return {id, name:p?.name || `Piece ${id}`, tone:p?.tone || null, slot:p?.slot || null, place:p?.place || 'extras', cat:p?.cat || 'other', sub:p?.sub || 'more', pic:p?.pic || null, sg:!!p?.sg, code:null, v:null, t:null};
  }
  const catName = (h, id) => h.t('oec_' + id) || S.data[S.n]?.d?.cats?.find(c=>c.id === id)?.n || id;
  const subName = (h, id) => h.t('oes_' + id) || id;
  const kindText = (h, x) => x.sub && x.sub !== 'more' ? subName(h, x.sub) : catName(h, x.cat);
  const piecesText = (h, n) => n === 1 ? h.t('ostPieceOne') : h.tv('ostPieces', {n});
  // 2026-12-11 (the owner: "i see couple of things there?"): a piece the game has no name for comes as 'Piece <its code>'
  const bareName = s => !s || /^(piece )?[0-9a-f]{8}$/i.test(s), noName = x => bareName(x.name);
  const bareText = (h, n) => n === 1 ? h.t('ostBareOne') : h.tv('ostBareMany', {n});
  const listText = (h, names) => {   // "Pendant necklace, Smartwatch + 10 more pieces without a name"
    const named = names.filter(s=>!bareName(s)).join(', '), n = names.filter(bareName).length;
    return !n ? named : named ? `${named} ${bareText(h, n)}` : piecesText(h, n);
  };

  // ---- the picked outfit ------------------------------------------------------------------------------------------------
  const kitsEq = (a, b) => a.length === b.length && a.every(([id, st])=>b.some(k=>k[0] === id && k[1] === st));
  const full = x => ({kits:x?.kits || [], label:x?.label || NONE, flag:x?.flag || 0, allow:!!x?.allow});
  const lean = t => ({kits:t.kits, label:t.label, ...(t.flag ? {flag:t.flag} : {}), ...(t.allow ? {allow:true} : {})});
  const own = (d, slot) => (d?.outfits || []).find(o=>o.slot === slot) || null;
  // what a place holds now, the changes counted: one ticked Remove in My wardrobe holds nothing (h.gone)
  const holds = (h, n, o) => full(h.oedit[n].get(o.slot) || (h.gone?.(n, o.slot) ? null : o));
  // the second round of the Outfits rules: a place holds an outfit (t: full()) as the engine counts it (neon_outfits._vacant,
  // Save Garage's own count): pieces, or none but the name "Outfit" (a naked outfit the player saved: the game lists it), or
  // no name and a flag. Such a place is never free; it counts, it can be emptied
  const busy = t => t.kits.length > 0 || t.label === GENERIC || (t.label === NONE && !!t.flag);
  // what a place holds, in words: its name and pieces, an outfit with none ("Outfit · 0 pieces"), or Free
  const holdText = (h, d, t, o, sep) => t.kits.length ? [labelName(d, t, o), piecesText(h, t.kits.length)].filter(Boolean).join(sep)
    : busy(t) ? [o?.name || h.t('ozOne'), piecesText(h, 0)].join(sep) : h.tv('ozFree');
  // what is on the page: o its place in the save (null: Wearing now), x its change, gone: it will be emptied, t what it holds now
  function cur(h, n) {
    const d = S.data[n]?.d, o = S.sel[n] === 'now' ? null : own(d, S.sel[n]);
    if (!o) { S.sel[n] = 'now'; return {o:null, x:null, gone:false, locked:true, t:{kits:d?.now?.kits || [], label:GENERIC, flag:0, allow:false}}; }
    const x = h.oedit[n].get(o.slot) || null;
    return {o, x, gone:!x && !!h.gone?.(n, o.slot), locked:!!o.lock, t:holds(h, n, o)};
  }
  const ids = (h, n) => cur(h, n).t.kits.map(k=>k[0]);
  // the number of a place: among the ten the game lists, in the save's order (the hidden one has none), as My wardrobe says it
  const numOf = (d, o) => d.outfits.filter(x=>x.listed !== false).indexOf(o) + 1;
  const placeText = (h, d, o) => o.listed === false ? h.tv('ozHidden') : h.tv('ozPlace', {n:numOf(d, o)});
  const labelName = (d, t, o) => t.label === GENERIC || t.label === NONE ? '' : (d.labels || []).find(l=>l.hash === t.label)?.name || (o?.label === t.label ? o.name : '') || '';
  const takenBy = (h, n) => h.taken?.(n) || new Map();   // place -> the outfit picked on the Outfits page that goes into it
  function freePlace(h, n) {   // the first listed place that holds nothing and that no outfit picked on the Outfits page goes into
    const taken = takenBy(h, n);
    return S.data[n].d.outfits.find(o=>!o.lock && o.listed !== false && !taken.has(o.slot) && !busy(holds(h, n, o))) || null;
  }
  const target = (h, n) => { const c = cur(h, n); return c.o && !c.locked && c.o.listed !== false ? c.o : freePlace(h, n); };   // where a pasted code goes
  // an outfit picked on the Outfits page goes into this place, or the list has no room for one more: why nothing changed
  const roomText = (h, n, slot, word) => { const name = takenBy(h, n).get(slot); return name ? h.tv('ostTaken', {name}) : h.t(word); };
  const noRoom = (h, n, slot, word) => { h.toast(roomText(h, n, slot, word), 'error'); return false; };
  // 2026-12-11 (the owner: every outfit must show in the game). The place the game hides (listed false) is only emptied or
  // moved out, never given pieces (the engine refuses a record there: hidden_place). And the game shows 10 outfits: a step
  // that would make one more (the hidden one counted, and the outfits picked on the Outfits page) is not done, unless the
  // save had more already: then never more than it had (Save Garage's rule; the engine's list_full is the same). The page
  // says why; while the hidden place holds an outfit it offers to empty that one first and then do the step (S.msg.full,
  // the button ostHidOut)
  const isHid = c => !!c.o && c.o.listed === false && !c.locked;
  const hidNo = h => { h.toast(h.t('ostHidOnly'), 'error'); return false; };
  const listedOf = d => d.outfits.filter(o=>o.listed !== false).length;   // 10
  // how many places may hold an outfit (busy) after a step: 10, or what the save holds as it is when that is more
  const most = d => Math.max(listedOf(d), d.outfits.filter(o=>busy(full(o))).length);
  const hasOne = (h, n, taken) => x => busy(holds(h, n, x)) || taken.has(x.slot);   // with the outfits picked on the Outfits page
  function oneMore(h, n, o, t) {
    const d = S.data[n].d, has = hasOne(h, n, takenBy(h, n));
    return busy(t) && !has(o) && d.outfits.filter(has).length >= most(d);
  }
  const hidOut = (h, n, d) => { const o = d.outfits.find(x=>x.listed === false); return o && !o.lock && busy(holds(h, n, o)) ? o : null; };   // the hidden outfit, when it can make room
  // into the changes at once; the save's own outfit again takes it out of them, an emptied place is ticked Remove where the
  // list can do that (h.empty). stay: the picked outfit stays picked
  function set(h, n, slot, next, stay) {
    const o = own(S.data[n].d, slot), was = h.snap(n, slot), from = S.sel[n];
    const t = next.kits.length ? {...next, label:!next.label || next.label === NONE ? GENERIC : next.label, allow:!!next.allow && next.kits.some(([id])=>{ const v = vOf(h, n, id); return !v || !!v.allow; })} : full(null);
    const back = kitsEq(t.kits, o.kits) && (t.label === o.label || (o.label === NONE && t.label === GENERIC)) && t.flag === (o.flag || 0);
    if (!back && t.kits.length && o.listed === false) return hidNo(h);
    if (oneMore(h, n, o, t)) { S.msg = {n, kind:'bad', text:h.tv('ostListFull', {max:listedOf(S.data[n].d)}), full:{slot, next, stay:!!stay}}; return false; }
    if (back) { if (h.back(n, slot, {ed:null, gone:false, out:''})) return noRoom(h, n, slot, 'ozKeepNo'); }
    else if (t.kits.length || !h.empty(n, slot)) { if (h.fill(n, slot)) return noRoom(h, n, slot, 'ozFreeFull'); h.oedit[n].set(slot, lean(t)); }
    S.hist[n].push({slot, was, now:JSON.stringify(h.oedit[n].get(slot) || null), sel:from}); if (S.hist[n].length > 80) S.hist[n].shift();
    if (!stay) S.sel[n] = slot;
    S.msg = null; S.place = null; h.syncPicks(); check(h, n, slot); return true;
  }
  // fn(pieces) -> the new pieces, or null for no change. What is worn now can't be changed: its copy goes into a free place
  function edit(h, n, fn) {
    const c = cur(h, n), d = S.data[n].d;
    if (h.blocked()) return false;
    if (isHid(c)) return hidNo(h);   // the place the game hides: Empty or Move to, no pieces
    const to = c.o && !c.locked ? c.o : freePlace(h, n);
    // 0.9.6 (the owner, 2026-12-12: "when i press X to remove i cant ... it should automatically lead u where to go!"): no
    // free place for the copy, so the page asks which place takes the changed look (as for a ready outfit) and shows the
    // places. Steps taken while it asks add up: each starts from the look waiting for its place
    if (!to) {
      const from = c.o ? c.o.slot : 'now', wait = S.place?.n === n && S.place.from === from ? S.place.t.kits : c.t.kits;
      const kits = fn(wait); if (!kits) return false;
      S.place = {n, from, name:c.o ? placeText(h, d, c.o) : h.t('ostKind_worn'), t:{kits, label:GENERIC, flag:0, allow:false}};
      S.lead = '#ost-outfits';
      return false;
    }
    const kits = fn(c.t.kits); if (!kits) return false;
    if (to === c.o) return set(h, n, to.slot, {...c.t, kits});
    if (!set(h, n, to.slot, {kits, label:GENERIC, flag:0, allow:false})) return false;
    S.msg = {n, kind:'info', text:h.tv('ostCopiedTo', {place:placeText(h, d, to), who:h.who[n]})};
    return true;
  }
  // one piece per wardrobe place: a new one takes the old one's line in the list
  function put(h, n, id, state, slot) {
    return edit(h, n, kits=>{
      if (kits.some(k=>k[0] === id)) return null;
      const at = slot ? kits.findIndex(k=>info(h, n, k[0]).slot === slot) : -1, next = slot ? kits.filter(k=>info(h, n, k[0]).slot !== slot) : kits.slice(), max = S.data[n].d.maxKits || MAX_LOOK;
      if (next.length >= max) { h.toast(h.tv('ostTooMany', {n:max}), 'error'); return null; }
      next.splice(at < 0 ? next.length : Math.min(at, next.length), 0, [id, state]);
      return next; });
  }
  function undo(h, n) {
    const x = S.hist[n].at(-1); if (!x) return;
    if (JSON.stringify(h.oedit[n].get(x.slot) || null) !== x.now) { S.hist[n] = []; return; }   // changed on another page meanwhile: those steps are over
    if (h.back(n, x.slot, x.was)) { noRoom(h, n, x.slot, 'ozKeepNo'); return; }   // an outfit picked or pasted meanwhile needs the room: the step waits
    S.hist[n].pop();
    S.sel[n] = x.sel === 'now' || own(S.data[n].d, x.sel) ? x.sel : 'now'; S.msg = null; h.syncPicks(); check(h, n, x.slot);
    if (x.pair && S.hist[n].at(-1)?.slot === x.pair) undo(h, n);   // the hidden outfit emptied for this step comes back with it: one press, one Undo
  }
  // a ready outfit, whole. apart: into a free place (another page's "Change it"); none free: the page asks which one to replace
  function useLook(h, n, l, apart) {
    const d = S.data[n].d, c = cur(h, n), to = !apart && c.o && !c.locked && c.o.listed !== false ? c.o : freePlace(h, n);   // never into the one the game hides
    const t = {kits:l.kits.map(k=>[...k]), label:(d.labels || []).find(x=>x.name === l.name)?.hash || GENERIC, flag:0, allow:false};
    S.pop = {id:l.id, at:Date.now()};
    if (to) set(h, n, to.slot, t); else S.place = {n, name:l.name, t};
  }
  // the hidden place emptied first, then step(): when that step can't be done after all, the hidden one stays as it was
  function hidFirst(h, n, hid, step) {
    const was = h.snap(n, hid.slot);
    if (!set(h, n, hid.slot, full(null), true)) return false;
    if (step()) { const x = S.hist[n].at(-1); if (x && x.slot !== hid.slot) x.pair = hid.slot; return true; }
    if (!h.back(n, hid.slot, was)) { if (S.hist[n].at(-1)?.slot === hid.slot) S.hist[n].pop(); h.syncPicks(); check(h, n, hid.slot); }
    return false;
  }
  // "Move to": the hidden place's outfit into a place the game shows (emptied there first, then copied: never one outfit more)
  function moveOut(h, n, to) {
    const d = S.data[n].d, hid = cur(h, n).o, t = hid && holds(h, n, hid);
    if (!hid || hid.listed !== false || hid.lock || !t.kits.length || !to || to.listed === false || to.lock) return;
    if (hidFirst(h, n, hid, ()=>set(h, n, to.slot, {...t, kits:t.kits.map(k=>[...k]), flag:0}))) S.msg = {n, kind:'ok', text:h.tv('ostMovedDone', {place:placeText(h, d, to)})};
  }

  // ---- the check: by itself after every tap, one at a time, for what the place holds then ---------------------------------
  const why = (h, n, code) => h.t('ostWhy_' + code) ? h.tv('ostWhy_' + code, {who:h.who[n]}) : h.tv('ostWhy_other', {code});
  // 2026-12-11 review (save-safety-2): a piece a saved outfit may not hold: the outfit gives the character every piece in it,
  // so an unowned story piece, locked piece or hideout watch would come early (the engine refuses these too)
  const barred = v => !!v && !v.owned && !!(v.story || v.watch || v.why === 'story_garment' || v.why === 'stall_locked' || v.why === 'hideout_watch');
  // what the data says already, so the piece is named at once. A costume piece is the engine's to say: a whole outfit of the
  // game may hold it; and so is a piece the save's own outfit has the same way
  function known(h, n, slot, t) {
    const had = new Set((own(S.data[n].d, slot)?.kits || []).map(k=>k.join()));
    return t.kits.flatMap(([id, st])=>{
      const v = vOf(h, n, id), code = v?.why || (barred(v) ? (v.story ? 'story_garment' : 'hideout_watch') : '');
      if (barred(v)) return [{id, code}];
      if (!code || code === 'unowned_garment' || code === 'unverified_garment' || had.has(`${id},${st}`) || st !== v.state) return [];
      return [{id, code}]; });
  }
  const body = t => t.kits.length ? {kits:t.kits, label:t.label, ...(t.flag ? {flag:t.flag} : {}), ...(t.allow ? {allowUnwritten:true} : {})} : null;   // as Prepare sends it (app.js oeBody)
  function check(h, n, slot) {
    const x = h.oedit[n].get(slot), k = n + slot;
    if (!x || !x.kits.length) { S.checks.delete(k); return; }
    const sig = JSON.stringify(x); if (S.checks.get(k)?.sig === sig) return;
    const bad = known(h, n, slot, full(x));
    S.checks.set(k, {n, slot, sig, bad, wait:!bad.length, busy:!bad.length});
    if (!bad.length) void run(h);
  }
  const ask = async (h, route, b) => h.MOCK ? demo(h, route, b) : h.request(route, b);
  async function run(h) {
    if (S.run) return;
    const me = S.run = {};
    await null;
    while (S.run === me) {
      const c = [...S.checks.values()].find(x=>x.wait); if (!c) break;
      const sel = h.selected(), mine = S.data[c.n], x = h.oedit[c.n].get(c.slot);
      c.wait = false;
      if (!x || JSON.stringify(x) !== c.sig) { if (S.checks.get(c.n + c.slot) === c) S.checks.delete(c.n + c.slot); continue; }
      const bad = await says(h, c, sel, full(x));
      // 2026-12-11 review (page-logic-2): an answer for another save, an older revision or an older look is dropped
      if (S.run !== me || h.selected() !== sel || S.data[c.n] !== mine || S.checks.get(c.n + c.slot) !== c) continue;
      c.busy = false; c.bad = bad;
      const d = S.n === c.n && h.find('#ost-save') && ready(h);
      if (!h.bar?.() && d) draw(h, [['#ost-save', saveCard(h, S.n, d)], ['#ost-outfits', outfits(h, S.n, d)]]);
    }
    if (S.run === me) S.run = null;
  }
  // the engine's answer as [{id, code, text}]: what must change before this outfit can be saved; [] when nothing does
  const ALLOWED = ['unwritten_garment', 'untested_state'];   // no refusal where the place allows costume pieces (outfiteditor.py ALLOWED_CODES)
  async function says(h, c, sel, t) {
    const who = WHO_KEY[c.n];
    try {
      const r = await ask(h, 'outfit_editor_check', {slot:sel, edit:{[who]:{slots:{[c.slot]:body(t)}}}, soft:true}), f = r?.refused;
      if (f) return [{id:HEX8.test(f.piece || '') ? f.piece : null, code:String(f.code || ''), text:String(f.text || '')}];
      const list = r?.problems?.[who]?.[c.slot];
      if (!Array.isArray(list)) return [{id:null, code:'', text:''}];   // no clear answer is not a yes
      return [...new Set(list)].filter(p=>!t.allow || !ALLOWED.includes(p)).flatMap(code=>{ const at = t.kits.filter(([id])=>vOf(h, c.n, id)?.why === code); return at.length ? at.map(([id])=>({id, code})) : [{id:null, code}]; });
    } catch (e) {   // a refusal in words (an engine without 'soft'): its piece by name, not only its code
      const raw = String(e?.detail || e?.code || e), id = /\bPiece ([0-9a-f]{8})\b/i.exec(raw)?.[1].toLowerCase() || null;
      return [{id, code:id && vOf(h, c.n, id)?.why || '', text:raw.replace(/\b([0-9a-f]{8})\b/g, (m, p)=>{ const i = info(h, c.n, p); return noName(i) ? m : `${i.name} (${p})`; })}];
    }
  }
  const faults = (h, n, slot) => { const x = h.oedit[n].get(slot), c = x && S.checks.get(n + slot); return c && c.sig === JSON.stringify(x) ? c : null; };
  // the outfits in the changes that can't be saved as they are: [{who, slot, name}] (Prepare would refuse them)
  function blockedOutfits(h) {
    return [0, 1].flatMap(n=>[...h.oedit[n].keys()].filter(s=>faults(h, n, s)?.bad.length).map(slot=>{ const d = S.data[n]?.d, o = own(d, slot); return {who:n, slot, name:o ? placeText(h, d, o) : ''}; }));
  }
  // the demo (?mock=1) has no engine: the same answers for its made-up pieces
  function demo(h, route, b) {
    if (route === 'outfit_editor_check') {
      const [who, e] = Object.entries(b.edit)[0], [slot, x] = Object.entries(e.slots)[0], m = WHO_KEY.indexOf(who), p = (x?.kits || []).find(([id])=>/^un(owned|verified)_/.test(vOf(h, m, id)?.why || '') && !x.allowUnwritten);
      return {problems:{[who]:{[slot]:[]}}, refused:p ? {code:vOf(h, m, p[0]).why, piece:p[0], who, slot, text:''} : null}; }
    const n = b.who === 1 ? 1 : 0;
    if (route === 'share_kits_code') { const code = `SG1-${n ? 'J' : 'L'}-${b.kits.map(k=>k[0]).join('')}`; return {code, length:code.length}; }
    const text = String(b.text || ''), c = /\bSG1-([LJ])-([0-9a-f]{8,480})/i.exec(text), p = /\b0x([0-9a-f]{8})\b/i.exec(text), st = id => vOf(h, n, id)?.state || BASE;
    if (c) { const m = /j/i.test(c[1]) ? 1 : 0, kits = c[2].toLowerCase().match(/.{8}/g).map(id=>[id, st(id)]); return {kind:'outfit', who:m, other:m !== n, name:'Outfit', pieces:kits.length, target:{kits, label:GENERIC, flag:0, allow:false}, left:[], notes:[], problems:[]}; }
    if (p) return {kind:'piece', id:p[1].toLowerCase(), name:info(h, n, p[1].toLowerCase()).name, who:[WHO_KEY[n]], state:st(p[1].toLowerCase()), why:null};
    throw {code:text.trim() ? 'share_not_code' : 'share_empty', detail:''};
  }

  // ---- "Wear it now" ------------------------------------------------------------------------------------------------------
  // 2026-12-11 review (save-safety-1): what it may send: a catalogue piece the character owns, or one with no reason against
  // it. Never an unowned story piece, locked piece or hideout watch: the 0.6.5 rule of the "all" buttons (owning one early can
  // stop a mission, or a hideout's watch from counting). One can still be ticked by hand in Clothing.
  const wearable = v => !!v && (v.owned || (!v.why && !v.story && !v.watch));
  // why a piece is left out of "Wear it now": 'story' (a story or locked piece), 'watch' (a hideout watch), 'other'
  function leftOut(v) {
    if (wearable(v)) return '';
    return v && (v.why === 'story_garment' || v.why === 'stall_locked' || (v.story && !v.why)) ? 'story' : v && (v.why === 'hideout_watch' || v.watch) ? 'watch' : 'other';
  }
  function leftTag(h, v) {   // its small tag in the list, so the user sees it before pressing (the texts of the cards' own tags)
    const k = leftOut(v);
    if (!v || !k) return '';
    if (v.why === 'stall_locked') return `<span class="tag warn">${h.icon('lock')}${h.esc(h.t('ostLocked'))}</span>`;
    if (k === 'story') return `<span class="tag story">${h.esc(h.t('ostStory'))}</span>`;
    if (k === 'watch') return `<span class="tag">${h.esc(h.t('ostWatch'))}</span>`;
    return v.why === 'unknown_state' || v.why === 'untested_state' ? `<span class="tag">${h.esc(h.t('ostNotTested'))}</span>` : '';
  }
  // 2026-12-11 review (save-safety-3): "Wear it now" goes on top of what the character wears now (the single-piece path keeps
  // every worn piece whose body slot no new piece takes). The worn pieces that stay on: those that are not in the outfit and
  // whose slot no piece in 'over' (ids that go on) uses. A piece with no slot always stays.
  function staysOn(h, n, over) {
    const on = new Set(ids(h, n)), used = new Set(over.map(id=>info(h, n, id).slot).filter(Boolean));
    return (S.data[n]?.d?.now?.kits || []).map(([id])=>info(h, n, id)).filter(i=>!on.has(i.id) && !(i.slot && used.has(i.slot)));
  }
  const staysText = (h, list) => list.length ? h.tv('ostStaysOn', {list:listText(h, list.map(i=>i.name)), wear:h.t('ostWear')}) : '';
  async function wear(h) {
    // the message says what was left out and why (the page's studioWear leaves out a story piece or hideout watch its Clothing
    // list marks, too)
    const n = S.n, rows = ids(h, n).map(id=>info(h, n, id)), go = rows.filter(i=>wearable(i.v)).map(i=>i.id), left = {story:0, watch:0};
    for (const i of rows) { const k = leftOut(i.v); if (k === 'story' || k === 'watch') left[k]++; }
    S.msg = null;
    try {
      const r = await h.wearPieces(n, go);
      const added = r?.added || 0, story = left.story + (r?.story || 0), watch = left.watch + (r?.watch || 0), skipped = rows.length - added - story - watch;
      const text = [added ? h.tv('ostWearDone', {n:added, button:h.t('generate')}) : h.t('ostWearNone'), story ? h.tv('ostWearStory', {n:story}) : '', watch ? h.tv('ostWearWatch', {n:watch}) : '',
        added && skipped > 0 ? h.tv('ostWearSkip', {n:skipped}) : '', added ? staysText(h, staysOn(h, n, Array.isArray(r?.ids) ? r.ids : go)) : ''];   // save-safety-3: what stays on
      S.msg = {n, kind:added ? 'ok' : 'bad', text:text.filter(Boolean).join(' '), wear:true};
    } catch (e) { S.msg = {n, kind:'bad', text:String(e?.detail || e?.code || e)}; }
    h.render();
  }

  // ---- codes --------------------------------------------------------------------------------------------------------------
  const errText = (h, e) => h.t('shcErr_' + e?.code) || e?.detail || h.tv('shcErrOther', {code:e?.code || '?'});
  const nOf = x => x === 1 || x === 'jason' ? 1 : x === 0 || x === 'lucia' ? 0 : -1;
  const say = (h, res) => { S.paste = {...S.paste, busy:false, res}; const d = ready(h); draw(h, d ? [['#ost-code', codeLine(h, S.n, d)]] : null); };
  // a pasted code (an outfit, an outfit file, one piece) goes into the picked outfit, or into a free place. The engine reads it
  // and gives back only what may go into this place of this save; names in it come from other people (esc, always)
  // 2026-12-11 (the lead): the answer belongs to the place it was asked for. After another place, Lucia/Jason, closing, another
  // page or another save it adds nothing and says nothing; the text stays in the box (run: the ask that is out)
  const leave = () => { if (S.paste.run) { S.paste = {...S.paste, busy:false, run:null}; S.h?.bar?.(); } };   // Prepare waited for it (busy)
  async function apply(h, pick) {
    const n = S.n, d = ready(h), text = S.paste.text.trim();
    if (!d || h.blocked() || S.paste.busy) return;
    if (!text) { say(h, {kind:'bad', text:h.t('shcErr_share_empty')}); h.find('#ost-code-in')?.focus?.(); return; }
    const to = target(h, n); if (!to) { say(h, {kind:'bad', text:h.tv('ostNoFree', {who:h.who[n]})}); return; }
    const sel = h.selected(), mine = S.data[n], was = S.sel[n], had = h.oedit[n].get(to.slot), gone = h.gone?.(n, to.slot), me = {};
    S.paste = {...S.paste, busy:true, res:null, run:me}; draw(h, [['#ost-code', codeLine(h, n, d)]]); h.bar?.();   // Prepare changes waits for the answer (busy)
    let r; try { r = await ask(h, 'share_apply', {slot:sel, who:n, outfit:to.slot, text, ...(Number.isInteger(pick) ? {pick} : {})}); } catch (e) { r = {error:e}; }
    if (S.paste.run !== me) return;
    S.paste = {...S.paste, busy:false, run:null}; h.bar?.();
    if (h.selected() !== sel || S.data[n] !== mine || S.n !== n || S.sel[n] !== was || !h.find('#ost-code')) return;
    if (h.blocked()) { say(h, {kind:'bad', text:h.t('shcWait')}); return; }   // a job runs by now (Prepare, a download): it would come too late for it
    if (h.oedit[n].get(to.slot) !== had || h.gone?.(n, to.slot) !== gone) { say(h, {kind:'bad', text:h.t('shcOeMoved')}); return; }   // the same place, changed meanwhile: the newer change stays
    if (r?.error) { say(h, {kind:'bad', text:errText(h, r.error)}); return; }
    if (r?.kind === 'vehicle') { say(h, {kind:'bad', text:h.t('ostIsCar')}); return; }
    const piece = r?.kind === 'piece', for_ = piece ? (Array.isArray(r.who) && r.who.length && !r.who.some(w=>nOf(w) === n) ? nOf(r.who[0]) : n) : r?.other ? nOf(r.who) : n;
    if (for_ !== n && for_ >= 0) { say(h, {kind:'ask', go:for_, text:h.tv(piece ? 'ostPieceOf' : 'ostOther', {who:h.who[for_]})}); return; }
    const good = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]), kits = piece ? [] : (r?.target?.kits || []).filter(good).map(k=>[k[0], k[1]]);
    if (piece ? !HEX8.test(r.id) : !kits.length) { const p = (Array.isArray(r?.problems) ? r.problems : []).find(x=>h.t('ostWhy_' + x)); say(h, {kind:'bad', text:p && !r?.left?.length ? why(h, n, p) : h.t('ostNothingFits'), left:r?.left}); return; }
    const left = S.paste.text.trim() === text ? '' : S.paste.text;   // what was typed meanwhile stays
    const msg0 = S.msg, full_ = () => S.msg !== msg0 && S.msg?.full ? S.msg.text : '';   // one outfit too many: the save card says it too, with its button
    tap(h, ()=>{
      if (piece) {
        const x = index(h, n).get(r.id), name = x?.t.name || String(r.name || r.id), was = S.sel[n];
        if (!put(h, n, r.id, HEX8.test(r.state || '') ? r.state : x?.v.state || BASE, info(h, n, r.id).slot) && !ids(h, n).includes(r.id)) { S.paste = {...S.paste, res:{kind:'bad', text:full_() || h.t('ostNothingFits')}}; return; }
        S.pop = {id:r.id, at:Date.now()}; S.paste = {text:left, busy:false, res:{kind:'ok', text:h.tv('ostPutOn', {name, place:placeText(h, d, to)})}};
        if (was === 'now') S.msg = null;
      } else {
        if (!set(h, n, to.slot, {kits, label:r.target.label, flag:Number(r.target.flag) || 0, allow:r.target.allow === true})) { S.paste = {...S.paste, res:{kind:'bad', text:full_() || roomText(h, n, to.slot, 'ozFreeFull')}}; return; }
        S.paste = {text:left, busy:false, res:{kind:'ok', text:h.tv('ostApplied', {place:placeText(h, d, to), pieces:piecesText(h, kits.length)}), left:r.left, notes:r.notes, file:Array.isArray(r.outfits) && r.outfits.length > 1 ? {text, at:r.pick, list:r.outfits} : null}};
      }
    });
  }
  async function applyOther(h, m) {   // "Switch to Jason and apply"
    if (m !== 0 && m !== 1) return;
    S.paste.res = null;
    h.setWho(m); turn(m);
    if (!dataOf(h, m)?.d) await load(h, m); else h.render();
    if (S.n === m && ready(h)) await apply(h);
  }
  async function copyCode(h, text, done) {
    try { await h.copy(text); h.toast(done); }
    catch { leave(); S.paste = {text, busy:false, res:{kind:'bad', text:h.t('shcCopyFail')}}; const d = ready(h); draw(h, d ? [['#ost-code', codeLine(h, S.n, d)]] : null); }
  }
  async function shareOut(h) {
    const n = S.n, t = cur(h, n).t;
    if (!t.kits.length) { h.toast(h.t('shcErr_share_empty_outfit'), 'error'); return; }
    try { const r = await ask(h, 'share_kits_code', {who:n, kits:t.kits, label:t.label, flag:t.flag}); const code = r?.code; if (typeof code !== 'string' || !code) throw {code:'request_failed'}; await copyCode(h, code, h.t('ostCodeCopied')); }
    catch (e) { h.toast(errText(h, e), 'error'); }
  }
  async function fileIn(h, f) {   // an outfit file, opened or dropped
    if (!f) return;
    if (f.size > 65536) { say(h, {kind:'bad', text:h.t('shcErr_share_too_long')}); return; }
    leave(); const at = S.paste, text = await f.text().catch(()=>''); if (S.paste !== at) return;
    S.paste = {text:String(text).trim(), busy:false, res:null}; await apply(h);
  }

  // ---- pictures -----------------------------------------------------------------------------------------------------------
  // x: {id, pic, sg}. Save Garage's picture of this colour where this build may show it (state.sgPics), else our own (this
  // colour's or its style's), else one drawn from its 3D model, else the icon
  const sgOf = (n, x) => x.sg ? `${WHO_KEY[n]}/${x.id}` : '';
  const hasPic = (h, n, x) => !!x.pic || (!!x.sg && h.sgPic?.(sgOf(n, x)) === true);
  const id3 = x => x?.item3d || x?.v?.item3d || x?.id;   // item3d only in the demo data, whose ids are made up
  function pict(h, n, x, mark) {
    if (hasPic(h, n, x)) return crop(h.picBox('g', {pic:x.pic || '', credit:CREDIT, icon:iconOf(x), sg:sgOf(n, x)}, '', '', true));
    const on = use3d(h), k = WHO_KEY[n] + ':' + id3(x), url = on ? S.thumbs.get(k) : undefined;
    if (url && url !== 'x') return window.Stage3D.thumbImg(url, 'ost-card-3d') + (mark ? simMark(h, WHO_KEY[n], id3(x)) : '');
    return `<span class="ost-card-ph" aria-hidden="true"${on && url === undefined ? ` data-t3="${h.esc(id3(x))}"${mark ? ' data-mark="1"' : ''}` : ''}>${h.icon(iconOf(x))}</span>`;
  }
  // Save Garage's tb3: the pictures frame a ring or a glove with a lot of empty space, so each is zoomed to what it shows. When
  // one has loaded, the box of its pixels is found once and kept (S.box); the picture is then drawn larger in the same square.
  // Two things far apart (gloves, earrings) show one of them
  const boxKey = s => String(s || '').replace(/\?.*$/, '');
  function crop(html) {
    const tag = /<image\b[^>]*>/.exec(html)?.[0]; if (!tag) return html;
    const sg = /data-sg="([^"]+)"/.exec(tag)?.[1], k = sg ? `pic/sg/${sg}.webp` : boxKey(/href="([^"]+)"/.exec(tag)?.[1]), b = S.box.get(k);
    if (b === undefined) return html.replace('class="pic-box', 'class="ost-wait pic-box');
    return b ? html.replace(tag, tag.replace('width="160" height="160"', `x="${b.x}" y="${b.y}" width="${b.w}" height="${b.w}"`)) : html;
  }
  let pad = null;
  function boxOf(im) {   // {x, y, w} in the picture's 160 units, or null: it fills its square already (or can't be read)
    try {
      const N = 96; if (!pad) { const c = document.createElement('canvas'); c.width = c.height = N; pad = c.getContext('2d', {willReadFrequently:true}); }
      pad.clearRect(0, 0, N, N); pad.drawImage(im, 0, 0, N, N);
      const px = pad.getImageData(0, 0, N, N).data, col = new Uint16Array(N), parts = [];
      for (let p = 0; p < N * N; p++) if (px[p * 4 + 3] > 12) col[p % N]++;
      for (let x = 0, gap = N; x < N; x++) { if (!col[x]) { gap++; continue; } if (gap > N * .3) parts.push({a:x, z:x, n:0}); const r = parts.at(-1); r.z = x; r.n += col[x]; gap = 0; }
      if (!parts.length) return null;
      const r = parts.reduce((a, b)=>b.n > a.n * 1.15 ? b : a); let y0 = N, y1 = -1;
      for (let y = 0; y < N; y++) for (let x = r.a; x <= r.z; x++) if (px[(y * N + x) * 4 + 3] > 12) { if (y < y0) y0 = y; y1 = y; break; }
      const x0 = r.a / N, x1 = (r.z + 1) / N, t = y0 / N, b = (y1 + 1) / N, side = Math.min(1, Math.max((x1 - x0) * 1.2, (b - t) * 1.2, 1 / 3.5));
      if (side >= .92 && parts.length < 2) return null;
      const at = (lo, hi, l, g) => l && !g ? lo : g && !l ? hi - side : (lo + hi) / 2 - side / 2, w = 160 / side, f = v => Math.round(v * 10) / 10;   // a side the picture cut stays at the edge
      return {x:f(-at(x0, x1, x0 <= 0, x1 >= 1) * w), y:f(-at(t, b, t <= 0, b >= 1) * w), w:f(w)};
    } catch { return null; }
  }
  function fit(im) {
    const box = im?.closest?.('.pic-box'), k = boxKey(im?.getAttribute?.('href')); if (!box || !k) return;
    if (!S.box.has(k)) S.box.set(k, boxOf(im));
    const b = S.box.get(k); if (b) for (const [a, v] of [['x', b.x], ['y', b.y], ['width', b.w], ['height', b.w]]) im.setAttribute(a, v);
    box.classList.remove('ost-wait');
  }

  // ---- stage (2026-12-10, the owner: "i want real lucia and jason body"): the real 3D body (ui/stage3d.js, Save Garage's
  // models) is the dummy. Where 3D is not on (not chosen yet, off, offline, failed) the stage's place shows a card with the
  // character's portrait and one button, beside the piece board (ui/outfit-stage.js, no drawn body): the page works
  // without 3D too.
  // THE DEFAULT of the users' build: 'ask' (a big button the first time; one click turns it on for good) or 'on' (on from
  // the start). The owner build is always 'on' (his PC, his wish). A user's own choice (on / off) is kept by stage3d.js.
  const USERS_3D = 'ask';
  const has3d = () => typeof window.Stage3D?.create === 'function';
  function on3d(h) {
    if (!has3d()) return false;
    const c = window.Stage3D.choice?.();
    return c === true || (c == null && (h.owner?.() === true || USERS_3D === 'on'));
  }
  const use3d = h => !S.failed3d && on3d(h);
  const W3 = () => window.Stage3D?.words?.() || {};
  const fill3 = (s, o) => String(s || '').replace(/\{(\w+)\}/g, (m, k)=>k in o ? o[k] : m);
  // the pieces the stage draws: the picked outfit; with "Wearing now" also the hat or glasses worn on top of it
  function stagePieces(h, n) {
    const now = S.sel[n] === 'now' ? (S.data[n]?.d?.now?.over || []).map(x=>[x.id, BASE]) : [];
    return [...cur(h, n).t.kits, ...now].map(([id, state])=>{ const i = info(h, n, id); return {id, item:id3(i), code:i.code, slot:i.slot, place:i.place, name:i.name, pic:i.pic, shown:hasPic(h, n, i), state}; });
  }
  function stage(h) {
    if (!S.stage && window.OutfitStage) S.stage = window.OutfitStage.create({pic:(stem, x)=>pict(S.h || h, S.n, info(S.h || h, S.n, x.id)), esc:h.esc, label:p=>h.t('ostPlace_' + p) || p,
      art:p=>h.icon(PLACE_ICON[p] || 'hanger'), center:who=>card3d(h, who === 'jason' ? 1 : 0)});
    return S.stage;
  }
  // the card in the stage's place while 3D is not on: portrait, one line, one big button
  function card3d(h, n) {
    const W = W3(), who = h.who[n], failed = S.failed3d && on3d(h);
    const line = !has3d() ? '' : failed ? W.failed : fill3(W.askNote, {who});
    const btn = !has3d() ? '' : `<button type="button" class="btn primary ost-3d-go" data-action="ost3d" data-go="1">${h.esc(failed ? W.retry || 'Try again' : fill3(W.show, {who}))}</button>`;
    return `<div class="ost-3d-card${failed ? ' failed' : ''}${line ? '' : ' bare'}"><span class="ost-3d-face">${h.face(n)}</span><span class="ost-fig-who">${h.esc(who)}</span>`
      + (line ? `<small class="ost-3d-line"${failed ? ' role="status"' : ''}>${h.esc(line)}</small>` : '') + btn + `</div>`;
  }
  // with 3D on: a small switch to turn it off again, above the stage
  function bar3d(h) {
    const W = W3();
    return `<div class="ost-3d-bar"><button type="button" class="ost-3d-switch on" data-action="ost3d" data-go="0" aria-pressed="true"><span class="ost-3d-knob" aria-hidden="true"></span><b>${h.esc(W.switchLabel || '3D')}</b></button></div>`;
  }
  // 2026-12-11 review (real-data-2): the pieces drawn with a stand-in (the nearest model of their kind, the 'ready' event's
  // similar list) are named beside the missing ones, so a look-alike is not taken for the real piece
  const simWord = () => String(W3().similar || 'similar model');
  function missNote(h) {
    if (!S.miss3d.length && !S.sim3d.length) return '';
    const miss = S.miss3d.length ? fill3(W3().missingList || '{list}', {list:listText(h, S.miss3d)}) : '', w = simWord();
    const sim = S.sim3d.length ? `${w.charAt(0).toUpperCase() + w.slice(1)}: ${listText(h, S.sim3d)}` : '';
    return `<p class="muted small ost-3d-miss" id="ost-3d-miss" role="status">${h.icon('info')}<span>${[miss, sim].filter(Boolean).map(h.esc).join('<br>')}</span></p>`;
  }
  // a card picture drawn from a stand-in model gets a small mark (Stage3D.isSimilar, when the 3D stage has it)
  const simMark = (h, who, id) => window.Stage3D?.isSimilar?.(who, id) === true ? `<span class="ost-card-sim">${h.esc(simWord())}</span>` : '';
  function board(h, n) {
    if (use3d(h)) return `<div class="ost-board d3" id="ost-board">${bar3d(h)}<div class="ost-stage-host" id="ost-stage-host" data-who="${WHO_KEY[n]}"></div>${missNote(h)}</div>`;
    const st = stage(h);
    if (!st) return '<div class="ost-board" id="ost-board"></div>';
    st.setLook(WHO_KEY[n], stagePieces(h, n)); st.setFocus(Object.keys(PLACE_CAT).find(p=>PLACE_CAT[p] === S.cat) || '');
    return `<div class="ost-board" id="ost-board">${st.html()}</div>`;
  }
  function drop3d() {
    try { S.stage3d?.dispose?.(); } catch { /* gone */ }
    S.stage3d = null; S.el3d = null; S.key3d = S.hid3d = ''; S.miss3d = []; S.sim3d = [];
    stopThumbs(true);
  }
  // the card pictures still waiting go (another category, a search, paging, Lucia/Jason, closing); close also frees the
  // hidden picture viewer (its WebGL context)
  function stopThumbs(close) {
    S.seen3d?.disconnect?.(); S.seen3d = null;
    for (const [k, v] of S.thumbs) if (v === '') S.thumbs.delete(k);
    try { if (close) window.Stage3D?.thumbClose?.(); else window.Stage3D?.thumbCancel?.(); } catch { /* gone */ }
  }
  // after the page drew: a 3D stage lives in one element of its own, moved into the new host each time; the look is
  // sent again only when it changed (a page redraw is not a new look)
  function after(root, h) {
    if (!root?.querySelector?.('#ost-app')) { leave(); if (S.stage3d && !root?.querySelector?.('.oz')) drop3d(); return; }   // another page: the 3D stage, its WebGL context and the pictures are freed; the other tabs of Outfits keep it
    S.h = h; listen(root); foot(root); toTab(h);
    const then = S.then; S.then = '';
    if (then === 'top') toTop(h); else if (then === 'row') toRow(h); else if (then.startsWith('#')) h.find(then)?.scrollIntoView?.({block:'center'});
    if (!use3d(h)) return;
    const host = root?.querySelector?.('#ost-stage-host');
    if (!host) return;
    try {
      if (!S.stage3d) {
        if (window.Stage3D.choice?.() == null) window.Stage3D.setEnabled(true);   // on by default here: kept like a click
        S.stage3d = window.Stage3D.create({tier:'face'});
        S.stage3d.on?.('failed', ()=>{ S.failed3d = true; drop3d(); h.render(); });
        S.stage3d.on?.('ready', d=>{
          S.miss3d = (d?.missing || []).map(m=>S.names3d.get(m.item) || String(m.item));
          S.sim3d = (d?.similar || []).map(item=>S.names3d.get(item) || String(item));   // 2026-12-11 review (real-data-2)
          const el = h.find('#ost-3d-miss'), html = missNote(h);
          if (el) { if (html) el.outerHTML = html; else el.remove(); } else if (html) h.find('#ost-stage-host')?.insertAdjacentHTML?.('afterend', html);
        });
        S.el3d = document.createElement('div'); S.el3d.className = 'ost-3d'; S.stage3d.mount(S.el3d);
      }
      if (S.el3d && S.el3d.parentNode !== host) host.appendChild(S.el3d);
      // the pieces the eye hides are left out on the stage only (an older stage without hide(): they are not sent)
      const can = typeof S.stage3d.hide === 'function', all = stagePieces(h, S.n), off = all.filter(p=>S.hide[S.n].has(p.id)), pieces = can ? all : all.filter(p=>!off.includes(p));
      const key = WHO_KEY[S.n] + '|' + pieces.map(p=>p.item).join(','), hid = off.map(p=>p.item).join(',');
      if (key !== S.key3d) { S.key3d = key; S.names3d = new Map(all.map(p=>[p.item, p.name])); S.stage3d.setLook(WHO_KEY[S.n], pieces.map(({id, ...p})=>p)); S.hid3d = ''; }
      if (can && hid !== S.hid3d) { S.hid3d = hid; S.stage3d.hide(off.map(p=>p.item)); }
    } catch { S.failed3d = true; drop3d(); h.render(); return; }
    thumbs3d(root, h);
  }
  // pieces without a picture: one drawn from the piece's 3D model, only for those on screen, one at a time (Stage3D.thumb
  // queues them after an idle moment); kept for this page visit
  function thumbs3d(root, h) {
    if (typeof IntersectionObserver !== 'function' || typeof window.Stage3D.thumb !== 'function') return;
    S.seen3d?.disconnect();
    const who = WHO_KEY[S.n];
    S.seen3d = new IntersectionObserver(list=>{
      for (const e of list) {
        if (!e.isIntersecting) continue;
        const ph = e.target, id = ph.dataset.t3, k = who + ':' + id;
        S.seen3d.unobserve(ph);
        if (S.thumbs.has(k)) continue;
        S.thumbs.set(k, '');
        // asked only while its card is still on the page and in view (checked again just before the download starts)
        const alive = ()=>{ if (!ph.isConnected) return false; const b = ph.getBoundingClientRect?.(); return !b || (b.bottom > -120 && b.top < (window.innerHeight || 0) + 120); };
        window.Stage3D.thumb(who, id, 192, {alive}).then(url=>{
          S.thumbs.set(k, url);
          if (ph.isConnected && use3d(h)) ph.outerHTML = window.Stage3D.thumbImg(url, 'ost-card-3d') + (ph.dataset.mark ? simMark(h, who, id) : '');
        }, e=>{ if (e?.code === 'none' || e?.code === 'bad') S.thumbs.set(k, 'x'); else S.thumbs.delete(k); });   // no model: the icon stays, never asked again
      }
    }, {rootMargin:'120px'});
    for (const ph of root.querySelectorAll('.ost-card-ph[data-t3]')) S.seen3d.observe(ph);
  }
  // pointing at a colour shows it on its card, at a row its piece on the stage; a loaded picture is zoomed to its piece; Enter in
  // the code box and a dropped file apply it. Once for the page: root stays, what is in it is redrawn
  function listen(root) {
    if (!root?.addEventListener || S.root === root) return;
    S.root = root;
    const here = fn => e => { if (S.h && e.target?.closest?.('#ost-app')) fn(e, e.target); };
    root.addEventListener('pointerover', e=>{ if (S.h && e.pointerType !== 'touch') point(S.h, e.target); });
    root.addEventListener('load', here((e, el)=>fit(el)), true);
    root.addEventListener('keydown', here((e, el)=>{ if (e.key === 'Enter' && el.id === 'ost-code-in') { e.preventDefault(); void apply(S.h); } }));
    root.addEventListener('dragover', here((e, el)=>{ if (el.closest('#ost-code')) e.preventDefault(); }));
    root.addEventListener('drop', here((e, el)=>{ if (!el.closest('#ost-code')) return; e.preventDefault(); const f = e.dataTransfer?.files?.[0], text = e.dataTransfer?.getData?.('text/plain');
      if (f) void fileIn(S.h, f); else if (text) { leave(); S.paste = {text:text.trim(), busy:false, res:null}; void apply(S.h); } }));
  }
  function point(h, el) {
    const n = S.n, id = el?.closest?.('.ost-swatch')?.dataset.id || '', row = el?.closest?.('.ost-look-row')?.dataset.id || '';
    if (row !== S.lit3d) { S.lit3d = row; try { S.stage3d?.glow?.(row ? id3(info(h, n, row)) : null); } catch { /* the stage's own problem */ } }
    if (id === S.peek) return;
    const was = S.peek; S.peek = id;
    if (!ready(h)) return;
    const ix = index(h, n), on = new Set(ids(h, n)), parts = [...new Set([was, id].map(x=>ix.get(x)?.t).filter(Boolean))].filter(t=>h.find('#' + cardId(n, t))).map(t=>['#' + cardId(n, t), card(h, n, t, on)]);
    if (parts.length) draw(h, parts);
  }

  // ---- search ------------------------------------------------------------------------------------------------------------
  const COLOURS = {black:'#16141c', white:'#f4f1ea', ivory:'#efe6cf', cream:'#eadfc4', red:'#d23a3a', cherry:'#b3122e', burgundy:'#6d1a2c', pink:'#ff7eb6', rose:'#e88aa0',
    orange:'#ff8a3d', yellow:'#ffd23f', gold:'#d9a93a', amber:'#e0a03a', green:'#3c9a5b', olive:'#6f7a3a', khaki:'#b9a86f', teal:'#1f9aa0', blue:'#3a6fd8', navy:'#1f2c57',
    indigo:'#33407a', denim:'#4a6a9a', purple:'#7d4bc4', violet:'#8a62d9', lilac:'#c3a6e6', gray:'#8b8b95', grey:'#8b8b95', silver:'#c9ccd3', charcoal:'#3a3a42',
    brown:'#6f4a2f', tan:'#c19a6b', camel:'#c19a6b', beige:'#d8c3a0', taupe:'#8e7f6f', sand:'#d6c29a', mint:'#9fe0c2', camo:'#6b6b45', platinum:'#e5e4e2', clear:'#dfe7ee'};
  function toneColour(v) {   // the game's own colour of a dot, else one from its colour word
    if (/^#[0-9a-f]{6}$/i.test(v?.rgb || '')) return v.rgb;
    const c = (String(v?.tone || '').toLowerCase().match(/[a-z]+/g) || []).map(w=>COLOURS[w]).filter(Boolean);
    if (c.length >= 2 && c[0] !== c[1]) return `linear-gradient(135deg,${c[0]} 0 50%,${c[1]} 50% 100%)`;
    if (c.length) return c[0];
    let x = 0; for (const ch of String(v?.tone || '?')) x = (x * 31 + ch.charCodeAt(0)) % 360;
    return `hsl(${x} 55% 52%)`;
  }
  // a colour is found by its word in every language of the page
  const TONE_WORDS = {black:'schwarz negro preto noir чёрный 黑 黒 ブラック 검정 블랙', white:'weiß blanco branco blanc белый 白 ホワイト 흰 화이트', red:'rot rojo vermelho rouge красный 红 紅 赤 レッド 빨강 레드', blue:'blau azul bleu синий голубой 蓝 藍 青 ブルー 파랑 블루', green:'grün verde vert зелёный 绿 綠 緑 グリーン 초록 그린',
    yellow:'gelb amarillo amarelo jaune жёлтый 黄 黃 イエロー 노랑', pink:'rosa rose розовый 粉 ピンク 핑크 분홍', orange:'naranja laranja оранжевый 橙 オレンジ 주황', purple:'lila violett morado roxo violet фиолетовый 紫 パープル 보라', brown:'braun marrón marrom brun коричневый 棕 茶 ブラウン 갈색', gray:'grau gris cinza серый 灰 グレー 회색', grey:'grau gris cinza серый 灰 グレー 회색',
    gold:'dorado dourado doré золотой 金 ゴールド 금', silver:'silber plateado prata argenté серебряный 银 銀 シルバー 은', beige:'бежевый 米色 ベージュ 베이지', navy:'marineblau dunkelblau marino marinho marine тёмносиний 海军蓝 海軍藍 紺 네이비', cream:'creme crema crème кремовый 奶油 クリーム 크림'};
  const norm = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/ß/g, 'ss').replace(/[^\p{L}\p{N}\p{M}]+/gu, ' ').trim();
  // what a style is found by: its name, kind and category in English and in the page's language, what its model is, who wears it
  function hay(h, n, t) {
    const X = S.idx[n], lang = h.t('oec_tops') + h.t('oes_jackets');
    if (X.hay?.lang !== lang) X.hay = {lang, map:new Map()};
    let y = X.hay.map.get(t);
    if (!y) X.hay.map.set(t, y = {t:norm([t.name, X.d.cats?.find(c=>c.id === t.cat)?.n, X.d.subs?.[t.cat]?.find(s=>s.id === t.sub)?.n, catName(h, t.cat), t.sub === 'more' ? '' : subName(h, t.sub), ...(t.words || []), ...(t.find || []), ...(t.by || [])].join(' ')),
      v:new Map(t.v.map(v=>[v.id, norm(`${v.id} ${v.tone || ''} ${(String(v.tone || '').toLowerCase().match(/[a-z]+/g) || []).map(w=>TONE_WORDS[w] || '').join(' ')}`)]))});
    return y;
  }
  // every word must fit: its style, or one of its colours (that colour is then the one the card shows). A word starts a word of
  // the name ("tan" is not in "standard"); when that finds nothing at all, anywhere in it
  const fits = (text, w, loose) => loose || /[^\x00-\x7f]/.test(w) ? text.includes(w) : ` ${text}`.includes(` ${w}`);
  function view(h, n, d) {
    index(h, n);
    const X = S.idx[n], words = norm(S.q).split(' ').filter(Boolean).map(w=>w.replace(/^0x(?=[0-9a-f]{4,8}$)/, '')), key = [words.join(' '), S.owned, h.t('oec_tops'), h.t('oes_jackets')].join('|');
    if (X.view?.key !== key) {
      const tone = new Map(), pass = loose => X.order.filter(t=>{
        if (S.owned && !t.v.some(v=>v.owned)) return false;
        if (!words.length) return true;
        const H = hay(h, n, t), hits = x => words.filter(w=>fits(H.v.get(x.id), w, loose)), rest = words.filter(w=>!fits(H.t, w, loose));
        const of = rest.length ? t.v.filter(x=>rest.every(w=>hits(x).includes(w))) : t.v; if (!of.length) return false;
        const v = of.reduce((a, b)=>hits(b).length > hits(a).length ? b : a); if (hits(v).length) tone.set(t, v.id);   // the colour asked for
        return true; });
      let list = pass(false); if (!list.length && words.length) list = pass(true);
      const count = {all:list.length}; for (const t of list) { count[t.cat] = (count[t.cat] || 0) + 1; if (t.npc) count.npc = (count.npc || 0) + 1; }
      const looks = (d.looks || []).filter(l=>(l.kind === 'game' || l.kind === 'preset') && words.every(w=>fits(norm(l.name), w, true)));
      count.looks = looks.length;
      X.have ||= new Set(['all', ...X.order.map(t=>t.cat), ...(X.order.some(t=>t.npc) ? ['npc'] : []), ...((d.looks || []).some(l=>l.kind === 'game' || l.kind === 'preset') ? ['looks'] : [])]);
      X.view = {key, words, list, tone, count, looks};
    }
    const V = X.view; V.cats = CATS.filter(c=>X.have.has(c));
    if (!V.cats.includes(S.cat)) { S.cat = 'all'; S.sub = ''; }
    return V;
  }
  const inCat = (list, id) => id === 'all' ? list : id === 'npc' ? list.filter(t=>t.npc) : list.filter(t=>t.cat === id);

  // ---- markup -----------------------------------------------------------------------------------------------------------
  const popped = id => !!S.pop && S.pop.id === id && Date.now() - S.pop.at < 420;   // just put on: the short pop plays once
  const pill = (cls, text) => `<em class="ost-pill ${cls}">${text}</em>`;
  // up to four of an outfit's pieces, the big ones first
  const BIG = ['full', 'tops', 'bottoms', 'shoes', 'hats', 'under', 'other', 'glasses', 'jewellery'];
  function mosaic(h, n, kits) {
    const list = kits.map(([id])=>info(h, n, id)).sort((a, b)=>(hasPic(h, n, b) ? 1 : 0) - (hasPic(h, n, a) ? 1 : 0) || BIG.indexOf(a.cat) - BIG.indexOf(b.cat)).slice(0, 4);
    return `<span class="ost-mosaic n${list.length}" aria-hidden="true">${list.map(x=>`<span>${pict(h, n, x)}</span>`).join('') || h.icon('plus')}</span>`;
  }
  // step 1: what is worn now and the places of the save, ten in the game's list; the one it hides comes last, and only while it
  // holds something or is open
  function outfits(h, n, d) {
    const sel = S.sel[n], dis = h.blocked() ? 'disabled' : '', asks = S.place?.n === n;
    const one = (id, o, t, name, line, pills) => { const on = sel === (o ? o.slot : 'now'), no = asks && !!o && (!!o.lock || o.listed === false);   // while the page asks for a place: not this one
      return `<div class="ost-of${on ? ' on' : ''}${busy(full(t)) ? '' : ' free'}${no ? ' no' : ''}" id="ost-o${n}-${id}"><button type="button" class="bx-hit" data-action="ostPick" data-slot="${o ? h.esc(o.slot) : 'now'}" aria-pressed="${on}" aria-label="${h.esc([name, line].filter(Boolean).join(', '))}" ${no ? 'disabled' : dis}></button>${mosaic(h, n, t.kits)}<span class="ost-of-t"><b>${o?.listed === false ? h.icon('eyeoff') : ''}${h.esc(name)}</b><small>${h.esc(line)}</small><span class="ost-pills">${pills}</span></span></div>`; };
    const now = d.now?.kits || [], taken = takenBy(h, n), open = on => on ? pill('open', h.esc(h.t('ostEditing'))) : '';
    const place = o => { const t = holds(h, n, o), x = h.oedit[n].has(o.slot), bad = x && faults(h, n, o.slot)?.bad.length;
      const line = taken.has(o.slot) ? h.tv('ostTakenBy', {name:taken.get(o.slot)}) : t.kits.length ? holdText(h, d, t, o, ' · ') : o.lock === 'unknown' ? h.t('ostUnreadable')
        : !x && h.gone?.(n, o.slot) ? `${h.tv('ozFree')} · ${h.tv('ozInstead', {name:o.name || h.t('ozOne')})}` : holdText(h, d, t, o, ' · ');
      return one(d.outfits.indexOf(o), o, t, placeText(h, d, o), line, open(sel === o.slot) + (bad ? pill('bad', h.icon('alert') + h.esc(h.t('ostNotReady'))) : x || h.gone?.(n, o.slot) ? pill('ch', h.esc(h.t('ostChangedTag'))) : '') + (o.lock === 'worn' ? pill('', h.esc(h.tv('ozWornTag'))) : '')); };
    const p = S.place?.n === n ? `<div class="ost-ask" role="status">${h.icon('hanger')}<span>${h.esc(h.tv('ostPlaceAsk', {name:S.place.name}))}</span>${h.button(h.t('ostCancel'), 'ostPlaceNo', 'ghost small-btn')}</div>` : '';
    const list = d.outfits.filter(o=>o.listed !== false), hid = d.outfits.filter(o=>o.listed === false && (busy(holds(h, n, o)) || sel === o.slot));
    return `<div class="ost-outfits${p ? ' asking' : ''}" id="ost-outfits" role="group" aria-label="${h.esc(h.t('ostStepOutfit'))}">${p}${one('now', null, {kits:now}, h.t('ostKind_worn'), piecesText(h, now.length), sel === 'now' ? pill('', h.esc(h.t('ostLookOnly'))) : '')}${[...list, ...hid].map(place).join('')}</div>`;
  }
  // one line for the picked outfit: a code in, its code out, empty it
  function codeLine(h, n, d) {
    const c = cur(h, n), to = target(h, n), P = S.paste, off = h.blocked(), R = P.res, free = !c.o || c.locked;
    const where = to ? h.tv('ostApplyTo', {place:placeText(h, d, to)}) : h.t('ostApply');
    const leftOut_ = Array.isArray(R?.left) && R.left.length ? `<p>${h.esc(h.t('ostLeft'))}</p><ul>${R.left.slice(0, 60).map(x=>`<li><b>${h.esc(bareName(x?.name) ? h.tv('ostBareId', {id:String(x?.id || '?')}) : x.name)}</b> ${h.esc(why(h, n, String(x?.why || '')))}</li>`).join('')}</ul>` : '';
    const notes = (Array.isArray(R?.notes) ? R.notes : []).filter(k=>h.t('ostNote_' + k)).map(k=>`<p>${h.esc(h.t('ostNote_' + k))}</p>`).join('');
    const many = R?.file ? `<p class="ost-filemany"><span>${h.esc(h.t('ostFileMany'))}</span>${R.file.list.slice(0, 24).map((x, i)=>i === R.file.at ? '' : `<button type="button" class="bx-chip" data-action="ostFilePick" data-i="${i}" ${off ? 'disabled' : ''}>${h.esc([x?.name || 'Outfit', h.who[nOf(x?.who)] || ''].filter(Boolean).join(' · '))} <small>${Number(x?.pieces) || 0}</small></button>`).join('')}</p>` : '';
    const res = !R ? '' : `<div class="ost-res ${R.kind}" role="status">${h.icon({ok:'check', ask:'user', tip:'info'}[R.kind] || 'alert')}<div><b>${h.esc(R.text)}</b>${leftOut_}${notes}${many}</div>${R.kind === 'ask' ? h.button(h.tv('ostOtherGo', {who:h.who[R.go]}), 'ostOtherGo', 'primary small-btn', off, `data-who="${R.go}"`) : ''}<button type="button" class="ost-x" data-action="ostResX" aria-label="${h.esc(h.t('ostClose'))}">${h.icon('x')}</button></div>`;
    const b = (label, action, ic, no = false) => `<button type="button" class="btn ghost small-btn" data-action="${action}" ${off || no ? 'disabled' : ''}>${ic}${h.esc(label)}</button>`;
    return `<div class="ost-code" id="ost-code"><div class="ost-code-in">${glyph('code')}<input id="ost-code-in" type="text" maxlength="70000" placeholder="${h.esc(h.tv('ozPaste'))}" aria-label="${h.esc(h.tv('ozPaste'))}" autocomplete="off" spellcheck="false" value="${h.esc(P.text)}" ${off ? 'disabled' : ''}><label class="ost-file" title="${h.esc(h.t('ostFile'))}">${h.icon('folder')}<input id="ost-file" type="file" accept=".txt,.json,.code,text/plain,application/json" aria-label="${h.esc(h.t('ostFile'))}" ${off ? 'disabled' : ''}></label></div>`
      + h.button(P.busy ? h.t('ostChecking') : where, 'ostApply', 'primary small-btn ost-apply', off || P.busy || !to)
      + `<span class="ost-code-b">${b(h.t('shcCopy'), 'ostCopy', glyph('copy'), !c.t.kits.length)}${free ? (freePlace(h, n) && c.t.kits.length ? b(h.t('ostCopyFree'), 'ostCopyNow', h.icon('plus')) : '') : b(h.t('ostEmpty'), 'ostEmpty', h.icon('trash'), !busy(c.t))}</span>${res}</div>`;
  }
  // the small words on a card's picture, never over its name
  function marks(h, v) {
    const tag = (cls, text) => `<span class="bx-tag ${cls}">${text}</span>`;
    return tag('wearing', h.icon('check') + h.esc(h.t('ostWorn')))   // always there, shown while it is on: a click adds no element
      + (v.why === 'stall_locked' ? tag('warn', h.icon('lock') + h.esc(h.t('ostLocked'))) : v.story && !v.owned ? tag('story', h.esc(h.t('ostStory')))
        : v.watch && !v.owned ? tag('', h.esc(h.t('ostWatch'))) : '')   // 2026-12-11 review (save-safety-2): the Clothing tab's Hideout watch tag
      + (v.why === 'unknown_state' || v.why === 'untested_state' ? tag('', h.esc(h.t('ostNotTested'))) : '')
      + (v.trial || v.allow ? tag('trial', h.esc(h.t('trialTag'))) : '');
  }
  // the colours of a style: round dots under the name; "+8" opens all of them over the card
  function dots(h, n, t, cur, on, dis) {
    if (t.v.length < 2) return '';
    const open = S.cols === t.v[0].id, few = open || t.v.length <= DOTS + 1, list = few ? t.v : t.v.slice(0, DOTS);
    if (!list.includes(cur)) list[DOTS - 1] = cur;   // the shown colour always has its dot
    const dot = v => `<button type="button" class="ost-swatch${v.id === cur.id ? ' on' : ''}${v.why && !v.allow ? ' off' : ''}${on.has(v.id) ? ' worn' : ''}" style="--sw:${toneColour(v)}" data-action="ostPut" data-id="${h.esc(v.id)}" title="${h.esc(v.tone || t.name)}" aria-label="${h.esc([t.name, v.tone].filter(Boolean).join(', '))}" aria-pressed="${on.has(v.id)}" ${dis}></button>`;
    const n_ = h.esc(h.tv('ostColours', {n:t.v.length}));
    const more = few && !open ? '' : `<button type="button" class="ost-sw-more" data-action="ostCols" data-id="${h.esc(t.v[0].id)}" aria-expanded="${open}" aria-label="${n_}">${open ? h.icon('x') : '+' + (t.v.length - DOTS)}</button>`;
    return `<div class="ost-sw${open ? ' open' : ''}" role="group" aria-label="${n_}">${open ? more : ''}${list.map(dot).join('')}${open ? '' : more}</div>`;
  }
  // one style: the whole card is the button (bx-hit), its dots stand above it. It shows the colour that is on, the one pointed
  // at, picked last or searched for, else the first that can be saved
  function card(h, n, t, on) {
    const worn = t.v.find(v=>on.has(v.id)), cur = worn || t.v.find(v=>v.id === S.pick[n].get(t.k)) || t.v.find(v=>v.id === S.idx[n].view?.tone.get(t)) || t.v.find(v=>!v.why) || t.v[0];
    const v = t.v.find(x=>x.id === S.peek) || cur, off = t.v.every(x=>x.why && !x.allow), dis = h.blocked() ? 'disabled' : '', x = {...v, cat:t.cat, sub:t.sub, place:t.place};
    const label = [t.name, v.tone, worn ? h.t('ostWorn') : v.owned ? h.t('ostOwned') : ''].filter(Boolean).join(', '), tip = v.why && !v.allow ? why(h, n, v.why) : t.by?.length ? h.tv('ostByWho', {list:t.by.join(', ')}) : '';
    return `<div class="ost-card bx-card${worn ? ' on' : ''}${off ? ' off' : ''}${worn && popped(worn.id) ? ' pop' : ''}" id="${cardId(n, t)}"><button type="button" class="ost-card-main bx-hit" data-action="ostPut" data-id="${h.esc(cur.id)}" aria-pressed="${!!worn}" aria-label="${h.esc(label)}" ${dis}${tip ? ` title="${h.esc(tip)}"` : ''}></button>`
      + `<span class="ost-card-pic bx-pic">${pict(h, n, x, true)}<span class="ost-card-marks">${marks(h, v)}</span>${v.owned ? `<span class="bx-mark ok" title="${h.esc(h.t('ostOwned'))}" aria-hidden="true">${h.icon('check')}</span>` : ''}<span class="ost-off" aria-hidden="true">${h.esc(h.t('ostTapOff'))}</span></span>`
      + `<b class="bx-name">${h.esc(t.name)}</b><small class="bx-note"><span>${h.esc(v.tone || kindText(h, t))}</span>${t.v.length > 1 ? `<i>${h.esc(h.tv('ostColours', {n:t.v.length}))}</i>` : ''}</small>${dots(h, n, t, cur, on, dis)}</div>`;
  }
  const lookId = (n, l) => `ost-l${n}-${S.data[n].d.looks.indexOf(l)}`;
  const lookOn = (h, n, l) => kitsEq(cur(h, n).t.kits, l.kits);
  function lookCard(h, n, l) {   // a ready outfit: one tap puts all of it into the picked place
    const on = lookOn(h, n, l);
    return `<div class="ost-lookcard bx-card${on ? ' on' : ''}${on && popped(l.id) ? ' pop' : ''}" id="${lookId(n, l)}"><button type="button" class="bx-hit" data-action="ostLook" data-id="${h.esc(l.id)}" aria-pressed="${on}" aria-label="${h.esc(`${l.name}, ${piecesText(h, l.kits.length)}`)}" ${h.blocked() ? 'disabled' : ''}></button><span class="bx-pic">${mosaic(h, n, l.kits)}<span class="ost-card-marks"><span class="bx-tag wearing">${h.icon('check')}${h.esc(h.t('ostOnNow'))}</span></span></span><b class="bx-name">${h.esc(l.name)}</b><small class="bx-note"><span>${h.esc(piecesText(h, l.kits.length))}</span></small></div>`;
  }
  // the categories: tiles beside the cards (above them on a narrow page), each with how many styles it holds and, while the
  // outfit has one of its pieces, that piece's picture and a dot
  function areas(h, V) {
    const n = S.n, mine = ids(h, n).map(id=>info(h, n, id));
    const one = id => { const on = id === S.cat, has = mine.filter(x=>x.cat === id), x = has.find(y=>hasPic(h, n, y)) || has[0], c = V.count[id] || 0;
      return `<button type="button" role="tab" class="ost-tab${on ? ' on' : ''}${c ? '' : ' none'}${x ? ' has' : ''}" data-action="ostCat" data-cat="${id}" aria-selected="${on}">${h.icon(CAT_ICON[id])}<span><b>${h.esc(catName(h, id))}</b><small>${c}</small></span><i class="ost-tab-pic" aria-hidden="true">${x ? pict(h, n, x) : ''}</i></button>`; };
    return `<div class="ost-areas" id="ost-areas" role="tablist" aria-label="${h.esc(h.t('ostAdd'))}">${V.cats.map(one).join('')}</div>`;
  }
  function main(h, n, d, V) {
    const looks = S.cat === 'looks', on = new Set(ids(h, n)), shown = S.page * PAGE, find = h.t(looks ? 'ostFindLook' : 'ostSearch');
    const head = (name, count) => `<div class="bx-head"><h4>${h.esc(name)}</h4><small class="ost-count" role="status">${h.esc(count)}</small></div>`, styles = c => c === 1 ? h.t('ostStyleOne') : h.tv('ostCount', {n:c});
    const here = looks ? [] : inCat(V.list, S.cat), all = looks ? [] : inCat(S.idx[n].order, S.cat);
    const subs = S.cat === 'all' || S.cat === 'npc' ? [] : (d.subs?.[S.cat] || []).map(s=>s.id).filter(s=>all.some(t=>t.sub === s));
    if (S.sub && !subs.includes(S.sub)) S.sub = '';
    const chip = (id, name, c) => `<button type="button" class="bx-chip${S.sub === id ? ' on' : ''}${c ? '' : ' none'}" data-action="ostSub" data-sub="${id}" aria-pressed="${S.sub === id}">${h.esc(name)} <small>${c}</small></button>`;
    const subRow = subs.length > 1 && (here.length || S.sub) ? `<div class="ost-subs" role="group" aria-label="${h.esc(h.t('ostLayers'))}">${chip('', h.t('ostAll'), here.length)}${subs.map(s=>chip(s, subName(h, s), here.filter(t=>t.sub === s).length)).join('')}</div>` : '';
    const top = `<div class="bx-top ost-top" id="ost-top"><label class="bx-search">${h.icon('search')}<input class="ost-q" id="ost-q" type="search" placeholder="${h.esc(find)}" aria-label="${h.esc(find)}" autocomplete="off" spellcheck="false" value="${h.esc(S.q)}"></label>`
      + (looks ? '' : `<button type="button" class="bx-chip ost-own${S.owned ? ' on' : ''}" data-action="ostOwned" aria-pressed="${S.owned}"><i class="ost-ok" aria-hidden="true">${h.icon('check')}</i>${h.esc(h.t('ostOwnedOnly'))}</button>`) + subRow + `</div>`;
    const wrap = html => `<div class="ost-main" id="ost-main">${top}${html}</div>`, more = left => left > 0 ? h.moreBtn(h.tv('ostShowMore', {n:left}), 'ostMore') : '';
    const other = V.cats.filter(id=>id !== S.cat && id !== 'all' && id !== 'npc' && V.count[id]);
    const none = () => `<div class="ost-none bx-none">${h.icon('search')}<b>${h.esc(h.t('ostNoneTitle'))}</b><span>${h.esc(h.t('ostNone'))}</span>`
      + (V.words.length && other.length ? `<p class="ost-else"><span>${h.esc(h.t('ostElse'))}</span>${other.map(id=>`<button type="button" class="bx-chip" data-action="ostCat" data-cat="${id}">${h.icon(CAT_ICON[id])}${h.esc(catName(h, id))} <small>${V.count[id]}</small></button>`).join('')}</p>` : '')
      + (V.words.length || S.owned || S.sub ? h.button(h.t('ostReset'), 'ostReset', 'row-btn') : '') + `</div>`;
    const grid = html => `<div class="ost-grid bx-grid">${html}</div>`;
    if (looks) return wrap(V.looks.length ? `<p class="muted small ost-hint">${h.esc(h.t('ostLooksHint'))}</p>${head(catName(h, 'looks'), String(V.looks.length))}${grid(V.looks.slice(0, shown).map(l=>lookCard(h, n, l)).join(''))}${more(V.looks.length - shown)}` : none());
    // a search looks in every category: the open one first, what the others hold under it
    const list = S.sub ? here.filter(t=>t.sub === S.sub) : here, rest = V.words.length && S.cat !== 'all' && S.cat !== 'npc' ? other.filter(id=>id !== 'looks') : [];
    const found = [[S.sub ? subName(h, S.sub) : catName(h, S.cat), list], ...rest.map(id=>[catName(h, id), inCat(V.list, id)])].filter(x=>x[1].length);
    let left = shown;
    const groups = found.map(([name, of])=>{ const part = of.slice(0, left); left -= part.length;
      return part.length ? `<section class="ost-group">${head(name, styles(of.length))}${grid(part.map(t=>card(h, n, t, on)).join(''))}</section>` : ''; }).join('');
    return wrap(groups ? groups + more(found.reduce((a, x)=>a + x[1].length, 0) - shown) : none());
  }
  function picker(h, n, d) { const V = view(h, n, d); return `<div class="ost-pick"><div class="ost-pickin">${areas(h, V)}${main(h, n, d, V)}</div></div>`; }
  // what is in the outfit. 2026-12-11 (the owner: "i see couple of things there?"): named pieces first, those the game has no
  // name for in one line that opens (by kind when none has a name)
  const ORDER = ['hats', 'glasses', 'full', 'tops', 'under', 'jewellery', 'other', 'bottoms', 'shoes'];
  function lookPanel(h, n, d) {
    const c = cur(h, n), who = h.who[n], off = h.blocked() || isHid(c), eye = use3d(h), had = c.x || c.gone ? new Map(c.o.kits) : null;   // the hidden place: no piece off or back
    const rows = c.t.kits.map(([id])=>info(h, n, id)).sort((a, b)=>ORDER.indexOf(a.cat) - ORDER.indexOf(b.cat)), bare = rows.filter(noName), named = rows.filter(x=>!noName(x));
    const isNew = x => !!had && had.size > 0 && !had.has(x.id), inNow = new Set(rows.map(x=>x.id)), gone = had ? [...had.keys()].filter(id=>!inNow.has(id)).map(id=>info(h, n, id)) : [];
    const text = x => [x.tone, kindText(h, x)].filter(Boolean).join(' · '), nameOf = x => noName(x) ? `${kindText(h, x)} ${x.id}` : x.name;
    const b = (action, x, label, ic, cls = '', more = '') => `<button type="button" class="ost-x ${cls}" data-action="${action}" data-id="${h.esc(x.id)}" aria-label="${h.esc(label)}" title="${h.esc(label)}" ${more}>${ic}</button>`;
    const row = x => { const no = noName(x), hid = S.hide[n].has(x.id), open = S.menu === x.id;
      return `<li class="ost-look-row${no ? ' bare' : ''}${popped(x.id) ? ' pop' : ''}${hid ? ' hid' : ''}" data-id="${h.esc(x.id)}"><span class="ost-look-pic">${pict(h, n, x)}</span><span class="ost-look-t"><b>${h.esc(no ? kindText(h, x) : x.name)}</b><small>${isNew(x) ? `<em class="ost-new">${h.esc(h.t('ostNew'))}</em>` : ''}${h.esc(no ? h.tv('ostBareId', {id:x.id}) : text(x))}</small></span>${leftTag(h, x.v)}`
        + (eye ? b('ostEye', x, h.tv(hid ? 'ostEyeShow' : 'ostEyeHide', {name:nameOf(x)}), hid ? h.icon('eyeoff') : glyph('eye'), hid ? 'lit' : '', `aria-pressed="${hid}"`) : '')
        + b('ostMenu', x, h.tv('ostMoreFor', {name:nameOf(x)}), glyph('more'), open ? 'lit' : '', `aria-expanded="${open}"`)
        + b('ostDel', x, h.tv('ostRemove', {name:nameOf(x)}), h.icon('x'), 'del', off ? 'disabled' : '')
        + (open ? `<span class="ost-menu">${`<button type="button" class="btn row-btn" data-action="ostPieceCode" data-id="${h.esc(x.id)}">${glyph('copy')}${h.esc(h.tv('ostPieceCode', {code:'0x' + x.id.toUpperCase()}))}</button>`}${x.t ? h.button(h.t('ostShowIn'), 'ostShowIn', 'row-btn', false, `data-id="${h.esc(x.id)}"`) : ''}</span>` : '') + `</li>`; };
    const fold = (key, label, x, list) => { const open = S.bare.has(key);
      return `<li class="ost-look-more${open ? ' open' : ''}"><button type="button" data-action="ostBare" data-key="${key}" aria-expanded="${open}"><span class="ost-look-pic"><span class="ost-card-ph" aria-hidden="true">${h.icon(iconOf(x))}</span></span><span>${h.esc(label)}</span>${h.icon('chevron')}</button></li>${open ? list.map(row).join('') : ''}`; };
    const rest = !bare.length ? '' : named.length ? fold('all', bareText(h, bare.length), {cat:'looks'}, bare)
      : [...new Set(bare.map(x=>x.cat))].map(id=>{ const list = bare.filter(x=>x.cat === id); return fold(id, `${catName(h, id)} · ${piecesText(h, list.length)}`, {cat:id}, list); }).join('');
    const over = c.o ? '' : (d.now?.over || []).map(({id})=>{ const x = info(h, n, id); return `<li class="ost-look-row over" data-id="${h.esc(id)}"><span class="ost-look-pic">${pict(h, n, x)}</span><span class="ost-look-t"><b>${h.esc(nameOf(x))}</b><small>${h.esc(h.t('ostOnTop'))}</small></span></li>`; }).join('');
    const back = gone.length ? `<h5 class="ost-look-sub">${h.esc(h.t('ostTakenOff'))} <small>${gone.length}</small></h5><ul class="ost-look off">${gone.map(x=>`<li class="ost-look-row gone" data-id="${h.esc(x.id)}"><span class="ost-look-pic">${pict(h, n, x)}</span><span class="ost-look-t"><b>${h.esc(noName(x) ? kindText(h, x) : x.name)}</b><small>${h.esc(noName(x) ? h.tv('ostBareId', {id:x.id}) : text(x))}</small></span>${h.button(h.t('ostPutBack'), 'ostBack', 'row-btn', off, `data-id="${h.esc(x.id)}"`)}</li>`).join('')}</ul>` : '';
    const list = rows.length || over ? `<ul class="ost-look">${named.map(row).join('')}${rest}${over}</ul>` : `<div class="ost-look-empty">${h.icon('hanger')}<span>${h.esc(h.t('ostEmptyLook'))}</span></div>`;
    const cmp = had ? h.tv('ostCompared', {on:rows.filter(x=>!had.has(x.id)).length, off:gone.length}) : !c.o ? h.tv('ostNoteWorn', {who}) : '';
    return `<section class="ost-lookbox" id="ost-look" aria-label="${h.esc(h.tv('ostWearing', {who}))}"><div class="ost-lookhead"><b>${h.esc(h.tv('ostWearing', {who}))}</b>${rows.length ? `<span class="ost-num">${rows.length}</span>` : ''}${cmp ? `<small>${h.esc(cmp)}</small>` : ''}</div><div class="ost-lookscroll">${list}${back}</div></section>`;
  }
  function warnings(h, n, d, t) {
    const slots = new Set(t.kits.map(([id])=>info(h, n, id).slot)), top = d.warnPieces || 11, has = k => t.kits.some(([id])=>(d.tips?.[k] || []).includes(id)), out = [];
    if (n === 0 && slots.has(BRA) && slots.has(TOP)) out.push(h.t('ostWarnBra'));
    if (t.kits.length > top) out.push(h.tv('ostWarnMany', {n:top}));
    if (has('mask') || has('trunk')) out.push(h.t('ostTipMask'));
    if (has('armour')) out.push(h.t('ostTipArmour'));
    return out;
  }
  // 2026-12-11: a step refused for one outfit too many says why; while the hidden place holds an outfit, one button empties
  // that one and does the step (ostHidOut). The hidden place itself, when it is picked: what can be done there
  function fullNote(h, n, d, off) {
    const f = S.msg && S.msg.n === n && S.msg.full, hid = f && hidOut(h, n, d);
    if (!f) return '';
    return `<div class="oe-check bad ost-full" role="status">${h.icon('alert')}<span>${h.esc(h.tv(hid ? 'ostListFullHid' : 'ostListFull', {max:listedOf(d)}))}</span>${hid ? h.button(h.t('ostFullGo'), 'ostHidOut', 'row-btn', off) : ''}</div>`;
  }
  function hidNote(h, n, d, c, off) {
    if (!isHid(c) || !c.t.kits.length) return '';
    const to = freePlace(h, n);
    return `<div class="oe-check warn ost-hid">${h.icon('eyeoff')}<span>${h.esc(h.t('ostHidOnly'))}</span>${to ? h.button(h.tv('ostMoveTo', {place:placeText(h, d, to)}), 'ostHidMove', 'row-btn', off, `data-slot="${h.esc(to.slot)}"`) : ''}</div>`;
  }
  // step 3: ready, or what is wrong and the button that fixes it; Prepare changes is the page's own (data-action "patch")
  function saveCard(h, n, d) {
    const c = cur(h, n), off = h.blocked(), x = c.x, f = x && faults(h, n, c.o.slot), bad = f?.bad || [], busy = !!f?.busy, total = h.oedit[0].size + h.oedit[1].size + (h.outs?.() || 0), others = blockedOutfits(h).filter(o=>o.who !== n || o.slot !== c.o?.slot), wait = [...S.checks.values()].some(y=>y.busy && h.oedit[y.n].has(y.slot));
    const state = busy ? ['busy', '', h.t('ostChecking')] : bad.length ? ['bad', 'alert', h.t('ostNotReady')] : x || c.gone ? ['ok', 'check', h.t('ostReady')] : total ? (others.length ? ['bad', 'alert', h.t('ostNotReady')] : ['ok', 'check', h.tv('ostInChanges', {n:total})]) : ['none', '', h.t('ostNothing')];
    const fix = p => { const i = p.id ? info(h, n, p.id) : null, v = i?.v, name = i ? (noName(i) ? `${kindText(h, i)} ${i.id}` : [i.name, i.tone].filter(Boolean).join(', ')) : '';
      // 2026-12-12 (Trial): look_garment, a piece of another character's look the character has on (engine app._oe_look): the
      // engine says it only when "Allow" lets it in; such a piece mostly has no tile, and set() keeps allow for one without
      const can = !c.t.allow && (p.code === 'look_garment' ? !v || !!v.allow : p.id ? v?.allow && (!p.code || p.code === 'unowned_garment' || p.code === 'unverified_garment') : ALLOWED.includes(p.code) && c.t.kits.some(([id])=>vOf(h, n, id)?.allow)), line = p.text && (!p.code || !h.t('ostWhy_' + p.code)) ? p.text : p.code ? why(h, n, p.code) : h.t('ostNoAnswer');
      return `<li class="ost-bad">${i ? `<span class="ost-look-pic">${pict(h, n, i)}</span>` : h.icon('alert')}<span class="ost-look-t">${name ? `<b>${h.esc(name)}</b>` : ''}<small>${h.esc(line)}</small></span><span class="ost-fix">${can ? h.button(`${h.t('ostAllow')} · ${h.t('trialTag')}`, 'ostAllow', 'row-btn', off) : ''}${p.id ? h.button(h.t('ostTakeItOff'), 'ostDel', 'row-btn primary', off, `data-id="${h.esc(p.id)}"`) : p.code === 'unknown_label' || p.code === 'bad_label' ? h.button(h.t('ostUsePlain'), 'ostPlain', 'row-btn primary', off) : h.button(h.t('ostRetry'), 'ostRecheck', 'row-btn', off)}</span></li>`; };
    const go = others.map(o=>`<button type="button" class="bx-chip" data-action="ostGoto" data-who="${o.who}" data-slot="${h.esc(o.slot)}">${h.icon('alert')}${h.esc(`${h.who[o.who]} · ${o.name}`)}</button>`).join('');
    const msg = S.msg && S.msg.n === n && !S.msg.full ? `<p class="oe-check ${S.msg.kind}" role="status">${h.icon(S.msg.kind === 'ok' ? 'check' : S.msg.kind === 'info' ? 'info' : 'alert')}<span>${h.esc(S.msg.text)}</span></p>` : '';
    const warn = x && !bad.length ? warnings(h, n, d, c.t).map(w=>`<p class="oe-check warn">${h.icon('info')}<span>${h.esc(w)}</span></p>`).join('') : '';
    const full_ = fullNote(h, n, d, off) + hidNote(h, n, d, c, off);
    const list = c.t.kits.map(([id])=>info(h, n, id)), go1 = list.filter(i=>wearable(i.v)).map(i=>i.id), wearOn = !!c.o && h.canWear(n);
    const b = (label, action, ic, no) => `<button type="button" class="btn ghost small-btn" data-action="${action}" ${no ? 'disabled' : ''}>${ic}${h.esc(label)}</button>`;
    // 2026-12-12 (audit): an outfit saved into a place is not worn when the save loads: how to wear it in the game (the place's
    // number, as My wardrobe says it). With another character's look "Wear it now" is there, but off, with why; that look
    // stays on when the save loads (and, where the page knows it, the way out)
    const wearNo = !!c.o && !wearOn && h.wearOff ? h.wearOff(n) : '', stays = h.lookStays?.(n) || '', first = stays ? h.ownFirst?.(n) || '' : '', at = c.o && c.x?.kits.length && c.o.listed !== false ? numOf(d, c.o) : 0;
    // the page's own wear line (.wear-how): not an .oe-check (those are what the outfit's checks say), not .ost-how (the How box)
    const how = at > 0 && h.wearText ? `<p class="wear-how ost-wear-how" id="ost-wear-how" role="note">${h.icon('shirt')}<span>${h.esc(h.wearText([at]))}</span></p>` : '';
    const keep = wearNo || stays ? `<p class="oe-check warn ost-look-keep" id="ost-look-keep" role="note">${h.icon('info')}<span>${h.esc([wearNo, stays].filter(Boolean).join(' '))}${first ? ` <b>${h.esc(first)}</b>` : ''}</span></p>` : '';
    const wearBtn = wearOn ? b(h.t('ostWear'), 'ostWear', h.icon('shirt'), off || !go1.length) : wearNo ? `<button type="button" class="btn ghost small-btn" data-action="ostWear" disabled title="${h.esc(wearNo)}">${h.icon('shirt')}${h.esc(h.t('ostWear'))}</button>` : '';
    return `<section class="ost-save ${state[0]}" id="ost-save"><div class="ost-save-h"><i class="ost-no">3</i><b>${h.esc(h.t('ostStepSave'))}</b><span class="ost-state" role="status">${state[1] ? h.icon(state[1]) : ''}<span>${h.esc(state[2])}</span></span></div>`
      + (bad.length ? `<ul class="ost-bads">${bad.map(fix).join('')}</ul>` : '') + (go ? `<p class="ost-others"><span>${h.esc(h.t('ostAlsoNot'))}</span>${go}</p>` : '') + msg + warn + full_
      // wave 3a: this save is prepared, but the page holds no picks for it (the page's rule, app.js picksWarnOn)
      + ((w => w ? `<p class="ost-picks-warn" role="note">${h.icon('alert')}<span>${h.esc(w)}</span></p>` : '')(h.picksWarn ? h.picksWarn() : ''))
      + `<button type="button" class="btn primary ost-go" data-action="patch" ${off || wait || bad.length || others.length || !(h.canPatch ? h.canPatch() : total) ? 'disabled' : ''} title="${h.esc(h.t('ostSaveSub'))}">${h.esc(h.t('generate'))}</button>`
      + `<div class="ost-acts">${b(h.tv('ozUndo'), 'ostUndo', h.icon('undo'), off || !S.hist[n].length)}${b(h.t('shcCopy'), 'ostCopy', glyph('copy'), off || !c.t.kits.length)}${wearBtn}</div>` + how + keep
      // 2026-12-11 review (save-safety-3): before pressing, which worn pieces Wear it now leaves on (not again under its message)
      + (wearOn && list.length && !(S.msg && S.msg.n === n && S.msg.wear) ? (t => t ? `<p class="muted small ost-stays">${h.esc(t)}</p>` : '')(staysText(h, staysOn(h, n, go1))) : '') + `</section>`;
  }
  // closed by default: what few need. The place the game hides: no other name, way of wearing or costume piece there; its
  // "Copy to" is a move (it is emptied, never one outfit more)
  function advanced(h, n, d) {
    const c = cur(h, n), hidden = isHid(c), keep = h.blocked() || !c.o || c.locked, off = keep || hidden, head = `<button type="button" class="ost-fold" data-action="ostAdv" aria-expanded="${S.adv}">${h.icon('edit')}<b>${h.esc(h.t('ostAdv'))}</b>${h.icon('chevron')}</button>`;
    if (!S.adv) return `<section class="ost-adv" id="ost-adv">${head}</section>`;
    const labels = d.labels || [], at = c.t.label === NONE ? GENERIC : c.t.label, names = labels.some(l=>l.hash === at) ? labels : [{hash:at, name:labelName(d, c.t, c.o) || 'Outfit'}, ...labels];
    const field = (label, html, hint = '') => `<div class="ost-field"><b>${h.esc(label)}</b>${hint ? `<small>${h.esc(hint)}</small>` : ''}${html}</div>`;
    const way = new Map((d.states || []).map(s=>[s.id, s.name])), wayName = (s, i) => s === BASE ? h.t('ostWayUsual') : way.get(s) || h.tv('ostWayN', {n:i + 1});
    const ways = c.t.kits.map(([id, st])=>({i:info(h, n, id), st, list:[...new Set([st, ...(d.ways?.[id] || [])])]})).filter(x=>x.list.length > 1);
    const waysUi = ways.length ? `<ul class="ost-ways">${ways.map(({i, st, list})=>`<li><span>${h.esc(noName(i) ? `${kindText(h, i)} ${i.id}` : i.name)}</span><select id="ost-way-${h.esc(i.id)}" aria-label="${h.esc(i.name)}" ${off ? 'disabled' : ''}>${list.map((s, k)=>`<option value="${h.esc(s)}" ${s === st ? 'selected' : ''}>${h.esc(wayName(s, k))}</option>`).join('')}</select></li>`).join('')}</ul>` : `<small>${h.esc(h.t('ostWaysNone'))}</small>`;
    const places = d.outfits.filter(o=>o.listed !== false && !o.lock && o !== c.o), b = (label, action, no = off, style = 'ghost small-btn', more = '') => h.button(label, action, style, no, more), to = h.t(hidden ? 'ostMoveAny' : 'ostCopyTo');
    const copy = places.length ? `<span class="ost-inline"><select id="ost-to" aria-label="${h.esc(to)}">${places.map(o=>`<option value="${h.esc(o.slot)}">${h.esc(`${placeText(h, d, o)} · ${holdText(h, d, holds(h, n, o), o, ', ')}`)}</option>`).join('')}</select>${b(h.t(hidden ? 'ostMoveGo' : 'ostCopyGo'), 'ostCopyTo', h.blocked() || !c.t.kits.length)}</span>` : '';
    return `<section class="ost-adv open" id="ost-adv">${head}<div class="ost-fields">`
      + field(h.t('ostLabel'), `<select id="ost-label" aria-label="${h.esc(h.t('ostLabel'))}" ${off || !c.t.kits.length ? 'disabled' : ''}>${names.map(l=>`<option value="${h.esc(l.hash)}" ${l.hash === at ? 'selected' : ''}>${h.esc(l.name)}</option>`).join('')}</select>`)
      + field(h.t('ostWays'), waysUi) + (copy ? field(to, copy) : '')
      + field(h.t('ostAllowAll'), `<button type="button" class="bx-chip${c.t.allow ? ' on' : ''}" data-action="ostAllow" aria-pressed="${c.t.allow}" ${off || !c.t.kits.some(([id])=>{ const v = vOf(h, n, id); return v ? v.allow : c.t.allow; }) ? 'disabled' : ''}>${h.esc(h.t('ostAllow'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></button>`, h.t('ostAllowSub'))
      + `<div class="ost-field wide"><span class="ost-inline">${d.bare ? b(h.t('ostBareAll'), 'ostBareAll', off && !(freePlace(h, n) && !h.blocked())) : ''}${b(h.t('ostEmptyThis'), 'ostEmpty', (h.blocked() || !c.o || c.o.lock === 'worn') || !busy(c.t))}${b(h.t('ostOrig'), 'ostOrig', keep || !(c.x || c.gone))}</span>${d.bare ? `<small>${h.esc(h.t('ostBareTip'))}</small>` : ''}</div></div></section>`;
  }
  function space(h, n, d) {
    const s = d.space || {}, list = d.outfits.filter(o=>o.listed !== false), used = list.filter(hasOne(h, n, takenBy(h, n))).length, fmt = x => Number(x).toLocaleString('en-US');   // counted as the engine counts
    const m = (label, a, b, text) => { const p = b > 0 ? Math.min(100, Math.round(a / b * 100)) : 0; return `<div class="ost-meter${p >= 95 ? ' full' : ''}"><span><b>${h.esc(label)}</b><em>${h.esc(text)}</em></span><i aria-hidden="true"><u style="width:${p}%"></u></i></div>`; };
    const of = (a, b) => h.tv('ostOf', {n:fmt(a), max:fmt(b)}), c = s.clothes, mb = Number(s.bytes) > 0 ? (s.bytes / 1048576).toFixed(1) + ' MB' : '';
    return `<section class="ost-space" id="ost-space"><h4>${h.esc(h.t('ostSpace'))}</h4><div class="ost-meters">${m(h.t('ostSpaceOutfits'), used, list.length, of(used, list.length))}${c && c.max > 0 ? m(h.tv('ostSpaceItems', {who:h.who[n]}), c.used, c.max, of(c.used, c.max)) : ''}${mb ? `<div class="ost-meter size"><span><b>${h.esc(h.t('ostSpaceSize'))}</b><em>${h.esc(mb)}</em></span></div>` : ''}</div></section>`;
  }
  function page(h) {
    if (S.forSave !== h.selected()) { reset(); S.forSave = h.selected(); }
    if (S.wish) { leave(); S.paste = {text:S.wish, busy:false, res:{kind:'tip', text:h.t('ozPieceCode')}}; S.wish = ''; S.then = '#ost-code'; }
    wanted(h);
    const n = S.n, x = dataOf(h, n), trial = `<em class="trial-chip">${h.esc(h.t('trialTag'))}</em>`; let k = 0;
    if (!x) void load(h, n);
    const step = (title, tail = '') => `<h3 class="ost-step"><i class="ost-no">${++k}</i><span>${h.esc(title)}</span>${tail}</h3>`;
    const how = `<button type="button" class="ost-howb" data-action="ostHow" aria-expanded="${S.how}">${h.icon('info')}<span>${h.esc(h.t('ostHow'))}</span>${h.icon('chevron')}</button>`;
    const howBox = S.how ? `<ol class="ost-how">${[h.t('ostHowA'), h.t('ostHowB'), h.t('ostHowC'), h.tv('ostHowD', {button:h.t('generate')})].map(s=>`<li>${h.esc(s)}</li>`).join('')}</ol>` : '';
    const tail = trial + how, wrap = html => `<div class="ost embed ${n ? 'who-j' : 'who-l'}" id="ost-app">${howBox}${html}</div>`;   // no title: the first step says Trial
    if (!x || x.loading) return wrap(`<div class="ost-loading" role="status">${h.skeleton(3)}<span class="muted small">${h.esc(h.tv('ostLoading', {who:h.who[n]}))}</span></div>`);
    if (x.error) return wrap(`<p class="inline-error">${h.esc(x.error)}</p>${h.button(h.t('ostRetry'), 'ostRetry', 'row-btn')}`);
    if (x.d.problem || !Array.isArray(x.d.outfits)) return wrap(`<p class="inline-error">${h.esc(h.tv('ostProblem', {who:h.who[n]}))}</p>`);
    const d = x.d, c = cur(h, n); if (c.x) check(h, n, c.o.slot);   // a change another page made is checked when it is opened here
    const two = `<section class="ost-sec">${step(h.t('ostStepOutfit'), tail)}${outfits(h, n, d)}${codeLine(h, n, d)}</section>`, title = step(h.t('ostStepClothes')), pick = picker(h, n, d);   // the picker first: it settles which category is open, the flat board lights it
    return wrap(`${two}<section class="ost-sec">${title}<div class="ost-body"><div class="ost-left-col">${board(h, n)}<div class="ost-side">${lookPanel(h, n, d)}${saveCard(h, n, d)}</div></div>${pick}</div></section><div class="ost-end">${advanced(h, n, d)}${space(h, n, d)}</div><p class="muted small ost-foot">${h.esc(h.t('ostFoot'))}</p>`);
  }
  // the open editor, for the Outfits page, whose own Lucia/Jason switch it follows: who 0 or 1
  function embed(h, who) {
    if (!window.OutfitStage) return '';
    const n = who === 1 ? 1 : 0; if (n !== S.n) turn(n);
    return page(h);
  }
  function turn(n) { leave(); stopThumbs(); S.n = n; S.msg = null; S.page = 1; S.cols = S.menu = S.peek = ''; S.place = null; }
  // 2026-12-11: another page's "Change it": the editor on character n (0 Lucia, 1 Jason) with one outfit, id as
  // /api/outfit_studio names it: 'worn', 's<place>' (that outfit is picked), 'n<k>', 'b<id>', 'p<i>' (it goes into a free
  // place). Only a wish: the caller draws, the draw does it (wanted), once the clothes are there. It goes with the save it was
  // made for. The page's own switch must stand on n too
  // place: the place itself, whatever is in it now
  function show(n, id, place) { S.want = {n:n === 1 ? 1 : 0, id:String(id ?? ''), sel:null, place:!!place}; }
  // a code that only the editor can put on (a piece's number 0x...): the text stands in the box, Apply puts it on
  function paste(text) { S.wish = String(text || '').slice(0, 200).trim(); }
  function wanted(h) {
    const w = S.want, sel = h.selected();
    if (!w) return;
    if (w.sel !== null && w.sel !== sel) { S.want = null; return; }
    w.sel = sel;
    const x = dataOf(h, w.n), d = x && !x.loading ? x.d : null;
    if (w.n !== S.n) turn(w.n);
    if (!x || x.loading) return;   // its clothes are still asked for
    S.want = null;
    if (!d || d.problem) return;   // the page says so itself
    // the same clothes may stand in the list under another name only: the engine names such a double on the one that stays (also)
    const l = w.place ? null : (d.looks || []).find(y=>y.id === w.id || (Array.isArray(y.also) && y.also.includes(w.id))), id = l?.id || w.id;
    let o = id[0] === 's' ? own(d, id.slice(1)) : null;
    if (o && l && l.id !== w.id && !kitsEq(holds(h, w.n, o).kits, l.kits)) o = null;   // that place is changed by now: the outfit asked for goes into a free one
    if (id === 'worn' || o) { S.sel[w.n] = o ? o.slot : 'now'; S.msg = null; S.hide[w.n].clear(); }
    else if (l) { if (!h.blocked()) useLook(h, w.n, l, true); }
    else h.toast(h.t('ostCantOpen'), 'error');   // more pieces than the editor takes, or not in this save
  }

  // ---- events -----------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    if (!name || !name.startsWith('ost')) return false;
    const n = S.n, d = ready(h), id = el.dataset?.id, side = () => { if (d) draw(h, [['#ost-look', lookPanel(h, n, d)]]); };
    // another category, kind or filter; a pressed tile lights up at once, its cards follow
    const go = (to, tile) => { stopThumbs(); Object.assign(S, to); S.page = 1; S.cols = S.peek = ''; const rest = () => { S.then = 'top'; return pickParts(h); };
      if (tile && d) draw(h, [['#ost-areas', areas(h, view(h, n, d))]], rest); else draw(h, d ? rest() : null); };
    const cat = (c, sub = '') => { const to = CAT_VIEW[c] || SUB_VIEW[sub]; go({cat:c, sub}, true); try { if (to) S.stage3d?.view?.(to); } catch { /* the stage's own problem */ } };
    const pickOut = s => { leave(); S.sel[n] = s; S.msg = null; S.menu = ''; S.hide[n].clear(); };
    switch (name) {
      case 'ost3d': {   // the big button (on, or Try again) and the small switch (off); the choice is kept
        const on = el.dataset.go === '1';
        window.Stage3D?.setEnabled?.(on);
        S.failed3d = false;
        if (!on) drop3d();
        h.render(); return true;
      }
      case 'ostHow': S.how = !S.how; draw(h); return true;
      case 'ostAdv': S.adv = !S.adv; if (d) draw(h, [['#ost-adv', advanced(h, n, d)]]); return true;
      case 'ostRetry': void load(h, n, true); draw(h); return true;
      case 'ostPick': {   // an outfit; while the page asks where a ready outfit goes, its place
        const slot = el.dataset.slot || 'now', o = d && slot !== 'now' ? own(d, slot) : null;
        if (!d || (slot !== 'now' && !o)) return true;
        if (S.place?.n === n && o) { if (o.lock || o.listed === false) return true; const t = S.place.t; tap(h, ()=>{ if (!h.blocked()) set(h, n, slot, t); }); return true; }
        tap(h, ()=>{ pickOut(slot); if (o) check(h, n, slot); }); return true;
      }
      case 'ostPlaceNo': S.place = null; if (d) draw(h, [['#ost-outfits', outfits(h, n, d)]]); return true;
      case 'ostGoto': { const w = Number(el.dataset.who) === 1 ? 1 : 0, slot = el.dataset.slot; if (w !== n) { h.setWho(w); turn(w); } leave(); if (own(S.data[w]?.d, slot)) S.sel[w] = slot; if (w !== n) h.render(); else draw(h); return true; }
      case 'ostCat': cat(CATS.includes(el.dataset.cat) ? el.dataset.cat : 'all'); return true;
      case 'ostPlace': cat(PLACE_CAT[el.dataset.place] || 'all'); return true;
      case 'ostSub': { const s = el.dataset.sub || ''; go({sub:s}); try { if (SUB_VIEW[s]) S.stage3d?.view?.(SUB_VIEW[s]); } catch { /* the stage's own problem */ } return true; }
      case 'ostOwned': go({owned:!S.owned}); return true;
      case 'ostMore': stopThumbs(); S.page++; draw(h, d ? pickParts(h) : null); return true;
      case 'ostReset': go({q:'', owned:false, sub:''}); return true;
      case 'ostCols': {   // all colours of one card, over the card; a second press closes them
        const was = S.cols, ix = d ? index(h, n) : null, on = d && new Set(ids(h, n));
        if (!ix?.has(id)) return true;
        S.cols = was === id ? '' : id;
        const parts = [...new Set([id, was].map(x=>ix.get(x)?.t).filter(Boolean))].filter(t=>h.find('#' + cardId(n, t))).map(t=>['#' + cardId(n, t), card(h, n, t, on)]);
        if (parts.length) draw(h, parts); return true;
      }
      case 'ostPut': {   // a piece goes on; the whole card of one that is on takes it off
        const x = d && !h.blocked() ? index(h, n).get(id) : null;
        if (!x) return true;
        const has = ids(h, n).includes(id), cols = S.cols; S.cols = ''; S.pop = null;
        tap(h, ()=>{
          S.pick[n].set(x.t.k, id);
          if (has && String(el.getAttribute?.('class') || '').includes('ost-card-main')) edit(h, n, kits=>kits.filter(k=>k[0] !== id));
          else if (put(h, n, id, x.v.state, x.t.slot)) S.pop = {id, at:Date.now()};
        }, [id, cols]); return true;
      }
      case 'ostDel': if (d) tap(h, ()=>{ S.menu = ''; S.hide[n].delete(id); edit(h, n, kits=>kits.filter(k=>k[0] !== id)); }); return true;
      case 'ostBack': { const c = d && cur(h, n), k = c?.o?.kits.find(x=>x[0] === id); if (k) tap(h, ()=>{ if (put(h, n, k[0], k[1], info(h, n, id).slot)) S.pop = {id, at:Date.now()}; }); return true; }
      case 'ostEmpty': { const c = d && cur(h, n); if (c?.o && c.o.lock !== 'worn' && !h.blocked()) tap(h, ()=>{ S.hide[n].clear(); set(h, n, c.o.slot, full(null)); }); return true; }
      case 'ostHidOut': {   // one outfit too many: the hidden one is emptied, then the step is done. It comes back when that outfit goes out again
        const f = d && S.msg?.n === n ? S.msg.full : null, hid = f && !h.blocked() ? hidOut(h, n, d) : null;
        if (hid) tap(h, ()=>{ if (hidFirst(h, n, hid, ()=>set(h, n, f.slot, f.next, f.stay))) h.room?.(n, f.slot, hid.slot); }); return true;
      }
      case 'ostHidMove': { const c = d && cur(h, n), to = c && isHid(c) && !h.blocked() ? own(d, el.dataset.slot) : null; if (to) tap(h, ()=>moveOut(h, n, to)); return true; }   // the hidden place's outfit into a free place the game shows
      case 'ostOrig': { const c = d && cur(h, n); if ((c?.x || c?.gone) && !h.blocked()) tap(h, ()=>set(h, n, c.o.slot, full(c.o))); return true; }
      case 'ostBareAll': if (d?.bare && !h.blocked()) tap(h, ()=>useLook(h, n, {id:'bare', name:'', kits:d.bare.kits})); return true;
      case 'ostCopyNow': if (d) tap(h, ()=>edit(h, n, kits=>kits.map(k=>[...k]))); return true;
      case 'ostCopyTo': { const to = d && own(d, h.find('#ost-to')?.value), c = d && cur(h, n); if (to && !to.lock && to.listed !== false && !h.blocked()) { const t = c.t;
        if (isHid(c)) tap(h, ()=>moveOut(h, n, to));   // from the place the game hides: a move
        else tap(h, ()=>{ if (set(h, n, to.slot, {...t, kits:t.kits.map(k=>[...k]), flag:0}, true)) S.msg = {n, kind:'ok', text:h.tv('ostCopiedDone', {place:placeText(h, d, to)})}; }); } return true; }
      case 'ostAllow': { const c = d && cur(h, n); if (c?.o && !c.locked && !isHid(c) && !h.blocked()) tap(h, ()=>set(h, n, c.o.slot, {...c.t, allow:!c.t.allow})); return true; }
      case 'ostPlain': { const c = d && cur(h, n); if (c?.o && !c.locked && !isHid(c) && !h.blocked()) tap(h, ()=>set(h, n, c.o.slot, {...c.t, label:GENERIC})); return true; }
      case 'ostRecheck': { const c = d && cur(h, n); if (c?.x) { S.checks.delete(n + c.o.slot); check(h, n, c.o.slot); draw(h, [['#ost-save', saveCard(h, n, d)]]); } return true; }
      case 'ostUndo': if (d && !h.blocked()) tap(h, ()=>undo(h, n)); return true;
      case 'ostLook': { const l = (d?.looks || []).find(x=>x.id === id); if (l && !h.blocked()) tap(h, ()=>useLook(h, n, l)); return true; }
      case 'ostBare': { const k = el.dataset.key; if (S.bare.has(k)) S.bare.delete(k); else S.bare.add(k); side(); return true; }   // the pieces without a name
      case 'ostMenu': S.menu = S.menu === id ? '' : id; side(); return true;
      case 'ostEye': if (S.hide[n].has(id)) S.hide[n].delete(id); else S.hide[n].add(id); side(); return true;   // on the stage only, nothing is saved
      case 'ostPieceCode': if (HEX8.test(id || '')) void copyCode(h, '0x' + id.toUpperCase(), h.t('shcCopied')); return true;
      case 'ostShowIn': {   // the piece's own card, with all its colours
        const t = d && index(h, n).get(id)?.t; if (!t) return true;
        S.menu = ''; stopThumbs(); Object.assign(S, {cat:t.cat, sub:'', q:'', owned:false, cols:'', peek:''});
        const at = inCat(view(h, n, d).list, t.cat).indexOf(t); S.page = Math.max(1, Math.ceil((at + 1) / PAGE)); S.then = '#' + cardId(n, t);
        draw(h, [['#ost-look', lookPanel(h, n, d)], ...pickParts(h)]); return true;
      }
      case 'ostApply': void apply(h); return true;
      case 'ostOtherGo': void applyOther(h, Number(el.dataset.who)); return true;
      case 'ostFilePick': { const f = S.paste.res?.file; if (f) { S.paste.text = f.text; void apply(h, Number(el.dataset.i)); } return true; }   // another outfit of the same file
      case 'ostResX': S.paste.res = null; if (d) draw(h, [['#ost-code', codeLine(h, n, d)]]); return true;
      case 'ostCopy': if (d) void shareOut(h); return true;
      case 'ostWear': if (d && !h.blocked() && S.sel[n] !== 'now') void wear(h); return true;
      default: return false;
    }
  }
  function input(el, h) {
    if (el?.id === 'ost-code-in') { S.paste.text = String(el.value || '').slice(0, 70000); return true; }   // kept here: a redraw writes it back
    if (el?.id !== 'ost-q') return true;
    S.q = String(el.value || '').slice(0, 40); S.page = 1; S.cols = S.peek = ''; stopThumbs(); S.then = 'top'; draw(h, ready(h) ? pickParts(h) : null);
    const i = h.find('#ost-q'); if (i && i !== document.activeElement) { i.focus?.(); i.setSelectionRange?.(i.value.length, i.value.length); }
    return true;
  }
  function change(el, h) {
    const n = S.n, d = ready(h), c = d && cur(h, n), can = c?.o && !c.locked && !isHid(c) && !h.blocked(), k = /^ost-way-([0-9a-f]{8})$/.exec(el?.id || '')?.[1];
    if (el?.id === 'ost-file') { const f = el.files?.[0]; void fileIn(h, f); return true; }
    if (el?.id === 'ost-label') { if (can && (d.labels || []).some(l=>l.hash === el.value)) tap(h, ()=>set(h, n, c.o.slot, {...c.t, label:el.value})); return true; }
    if (k) { if (can && (d.ways?.[k] || []).concat(c.o.kits.filter(x=>x[0] === k).map(x=>x[1])).includes(el.value)) tap(h, ()=>set(h, n, c.o.slot, {...c.t, kits:c.t.kits.map(x=>x[0] === k ? [k, el.value] : x)})); return true; }
    return el?.id === 'ost-to';
  }
  // a different save: everything of the old one goes (its pieces and places belong to that save)
  function reset() { stopThumbs(); Object.assign(S, blank()); S.then = ''; S.page = 1; S.bare.clear(); }
  // 2026-12-11 review (page-logic-3): the save was read again (a new revision after a download, another PSN user): its data is
  // asked again when the editor draws; the page emptied its changes with it, so the checks and the undo steps go too
  function reload() { S.data = [null, null]; S.idx = [null, null]; S.checks = new Map(); S.run = null; S.hist = [[], []]; S.place = null; S.msg = null; S.paste = {text:S.paste.text, busy:false, res:null}; }
  // 2026-12-11 (third review, N3): "Undo all" (the bar's, or My wardrobe's for one character) ends Create's steps. Its Undo is off
  // then and never brings back what "Undo all" took away (an "Empty" is a Remove tick, which the steps' own check can't see)
  function forget(n) { for (const k of n === 0 || n === 1 ? [n] : [0, 1]) S.hist[k] = []; }
  window.OutfitStudio = Object.freeze({embed, show, paste, action, input, change, after, reset, reload, blocked:()=>S.h ? blockedOutfits(S.h) : [], busy:()=>!!S.paste.run, leave, forget, _state:S, _look:n=>S.h && S.data[n]?.d ? ids(S.h, n) : []});
})();
