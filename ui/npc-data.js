'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-23 Custom Build, the NPC Editor (Trial; the owner: "photocopy, with every tab, with every details", "make sure we have all the ...
// outfits"): the ONE place where the page's new files get the big lists and the exact pictures. It asks the engine once (engine/allparts.py,
// read only), keeps the answers while the program is open, and draws the page again when they are here. No picks and no words here.
//   window.NpcData = {
//     adult() -> bool, setAdult(h, v): the 18+ switch. In memory only: off at every start. Off: the engine never sends those rows at all
//     parts(h) -> {places:[{key, sec, label}], cards:[card], byCode:Map(item -> card), adult:n} | null (asked for, or not to be had: failed(what))
//        card: {i, place (index), key, sec, name, label, model, body, flags, codes:[{id, state, tone, how, ref}], best}
//        how: g goes on | f a face that goes on (ref: our look) | p goes on as a part (hair, brows ...) | s this shape in another colour goes on
//             (ref: that piece) | c the closest other piece goes on (ref) | u not checked yet; best: the best of them, in this very order
//        flags: 1 = 18+, 2 = no NPC wears it; body: l Lucia, j Jason, b both, L/J the other body types of each, s skeletons (fits(card, n, other))
//     fits(card, n, other) -> bool: does the card belong to character n (0 Lucia, 1 Jason); other: the other body types too
//     people(h) -> {groups, people:[{id, name, also, group, who, look, flags, n}], faces:[{id, name, who, look, flags}], ideas:[same], looks:n, adult:n} | null
//        look: our look with this very head ('' = nobody knows that face here); flags 4: only the face of that look goes on, 1: 18+
//     outfits(h, {who, group, q, start, count}) -> Promise({total, groups:[[name, n]], rows:[{id, name, group, who, flags, n, go, near, show}], start})
//     pick(h, kind, id) -> Promise({name, who, look, only, group, pieces:[[id, state, place, how]], clothes:[[id, state]]}); kind: npc | face | outfit | idea | look
//     find(h, codes) -> Promise({npc:Set, face:Set, idea:Set}): the numbers of those who have all these pieces
//     show(h, kind, ids) -> Promise(Map(id -> [[id, state, model, place]])): the main pieces of people, for the pictures of their cards
//     pics(h) -> {gt:Set, x:Set} | null; photo(id, model) -> {href, by} | null: the exact photo of the item (by 'GTATor'), else the exact model's picture
//     art(h, id, model, cls) -> html of that picture with its small credit under it, or '' (the page then draws its 3D thumb or its icon)
//     failed(what) -> bool, again(h, what), reset(), _state}
// In the demo (h.MOCK) nothing is ever asked: window.NpcDemo gives the same answers ({all_parts, all_people, all_outfits, all_pick, all_show,
// all_pics}: functions of the body), or there is none and the page is as it was without the big lists.
(() => {
  const HOW = 'gfpscu', BASE = '44e21c90', AGAIN = 30000, HEX8 = /^[0-9a-f]{8}$/;
  const S = {adult:false, got:new Map(), wait:new Map(), bad:new Map(), n:0};
  const adult = () => S.adult;
  // one question, asked once: the answer is kept (made: what the page keeps of it); a failure is asked again half a minute later at the next drawing
  async function ask(h, name, body) {
    if (h.MOCK) { const f = window.NpcDemo?.[name]; if (typeof f !== 'function') throw {code:'demo'}; return JSON.parse(JSON.stringify(await f(body))); }
    return h.request(name, body);
  }
  function keep(h, key, name, body, made) {
    if (S.got.has(key)) return S.got.get(key);
    const bad = S.bad.get(key);
    if (S.wait.has(key) || (bad && Date.now() - bad < AGAIN)) return null;
    if (h.MOCK && typeof window.NpcDemo?.[name] !== 'function') return null;
    const n = S.n;
    S.wait.set(key, ask(h, name, body).then(r=>{ if (S.n !== n) return; S.got.set(key, made(r)); S.bad.delete(key); }, ()=>{ if (S.n === n) S.bad.set(key, Date.now()); })
      .finally(()=>{ if (S.n !== n) return; S.wait.delete(key); h.render?.(); }));
    return null;
  }
  const best = codes => codes.reduce((a, c)=>HOW.indexOf(c.how) < HOW.indexOf(a) ? c.how : a, 'u');
  function readParts(r) {
    const places = (r.places || []).map(([key, sec, label])=>({key, sec, label})), byCode = new Map();
    const cards = (r.cards || []).map(([i, place, name, label, model, body, flags, codes])=>{
      const c = {i, place, key:places[place]?.key || '', sec:places[place]?.sec || '', name, label, model, body, flags, codes:codes.map(([id, state, tone, how, ref])=>({id, state:state || BASE, tone, how, ref:ref || ''}))};
      c.best = best(c.codes); for (const x of c.codes) if (!byCode.has(x.id)) byCode.set(x.id, c);
      return c;
    });
    return {places, cards, byCode, adult:r.adult || 0};
  }
  const readPeople = r => ({groups:r.groups || [], looks:r.looks || 0, adult:r.adult || 0,
    people:(r.people || []).map(([id, name, also, group, who, look, flags, n])=>({id, name, also, group:r.groups?.[group] || '', who, look, flags, n})),
    faces:(r.faces || []).map(([id, name, who, look, flags])=>({id, name, who, look, flags})), ideas:(r.ideas || []).map(([id, name, who, look, flags])=>({id, name, who, look, flags}))});
  const parts = h => keep(h, 'parts|' + S.adult, 'all_parts', {adult:S.adult}, readParts);
  const people = h => keep(h, 'people|' + S.adult, 'all_people', {adult:S.adult}, readPeople);
  const pics = h => keep(h, 'pics|' + S.adult, 'all_pics', {adult:S.adult}, r=>({gt:new Set(r.gt || []), x:new Set(r.x || []), z:new Map(Object.entries(r.z || {}))}));
  const fits = (c, n, other) => 'bs'.includes(c.body) || c.body === (n ? 'j' : 'l') || (!!other && 'LJ'.includes(c.body));
  // answers asked for by a click or a scroll: the last 60 are kept
  function once(h, name, body) {
    const key = name + '|' + JSON.stringify(body);
    if (!S.got.has(key)) {
      const p = ask(h, name, body); S.got.set(key, p); p.catch(()=>S.got.delete(key));
      const old = [...S.got.keys()].filter(k=>k.startsWith('all_')); for (const k of old.slice(0, Math.max(0, old.length - 60))) S.got.delete(k);
    }
    return S.got.get(key);
  }
  const outfits = (h, o) => once(h, 'all_outfits', {who:o.who === 1 ? 1 : 0, group:o.group || null, q:String(o.q || '').slice(0, 200), start:o.start || 0, count:o.count || 60, adult:S.adult});
  // who has these pieces (all of them): {npc:Set, face:Set, idea:Set} of their numbers
  const find = (h, codes) => once(h, 'all_find', {codes:codes.slice(0, 24).map(String), adult:S.adult}).then(r=>({npc:new Set(r.npc || []), face:new Set(r.face || []), idea:new Set(r.idea || [])}));
  const pick = (h, kind, id) => once(h, 'all_pick', {kind, id:Number(id), adult:S.adult});
  const show = (h, kind, ids) => once(h, 'all_show', {kind, ids:ids.map(Number).slice(0, 120), adult:S.adult}).then(r=>new Map(Object.entries(r.show || {}).map(([k, v])=>[Number(k), v])));
  function setAdult(h, v) { const on = v === true; if (on === S.adult) return; S.adult = on; if (!on) for (const k of [...S.got.keys()]) if (/\|true$|"adult":true/.test(k)) S.got.delete(k); h?.render?.(); }   // (off: those rows are gone from the page, too)
  // the exact picture of an item: its own photo (its very colour), else the picture of its exact model (another colour, maybe)
  function photo(id, model) {
    const P = S.got.get('pics|' + S.adult); if (!P) return null;
    const k = String(id || '').toLowerCase(), m = String(model || '');
    if (HEX8.test(k) && P.gt.has(k)) return {href:`pic/gt/${k}.webp`, by:'GTATor'};
    if (/^[a-z0-9_]{1,96}$/.test(m) && P.x.has(m)) { const z = P.z.get(m); return {href:`pic/x/${m}.webp`, by:'', box:z ? `${+z[0]} ${+z[1]} ${+z[2]} ${+z[2]}` : ''}; }   // (box: the part that shows the piece: a ring's hand)
    return null;
  }
  function art(h, id, model, cls = '') {
    if (h) pics(h);
    const p = photo(id, model); if (!p) return '';
    return `<span class="nl-pic${cls ? ' ' + h.esc(cls) : ''}"><svg viewBox="${p.box || '0 0 256 256'}" aria-hidden="true"><image href="${p.href}" width="256" height="256" preserveAspectRatio="xMidYMid meet"/></svg>${p.by ? `<small class="pic-by">${p.by}</small>` : ''}</span>`;
  }
  const failed = what => [...S.bad.keys()].some(k=>k.split('|')[0] === what);
  const again = (h, what) => { for (const k of [...S.bad.keys()]) if (!what || k.split('|')[0] === what) S.bad.delete(k); h?.render?.(); };
  const reset = () => { S.n++; S.adult = false; S.got.clear(); S.wait.clear(); S.bad.clear(); };
  window.NpcData = Object.freeze({find, HOW, adult, setAdult, parts, fits, people, outfits, pick, show, pics, photo, art, failed, again, reset, _state:S});
})();
