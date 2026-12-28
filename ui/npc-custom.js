'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-28 Custom Build: CUSTOMS (Trial). The owner: "take them all at once and just put them inside, and that's all": any plain piece of the game with any of its pictures, cloths
// or paints, and any print that fits. The lists, the names, the codes and the 50 premium sets are another maker's, used with his written
// permission of 2026-12-27 (NOTICE.md says whose); this file is our own. What a custom is and how its code is counted: engine/customs.py (the same rules here, engine/test_customs.py and the
// page's test compare the two on real codes).
//   ready(h), load(h) ask for the lists once (/api/all_customs) -> bool: they are here; a promise of it
//   read(id8) -> {cut, picture | cloth, print} | null; make({cut, picture | cloth, print}) -> 'id8' | ''; key(what) -> id8 + state
//   look(id8) -> what the big list needs for a card of it (ui/npc-data.js): {model, cat, state, name, a, cs, col, cloth} | null
//   prints(id8) -> the pieces whose prints it carries (ui/stage3d-prints.js); weave(word) -> how its cloth looks, part by part (ui/stage3d-cloth.js)
//   places(h, n), cards(...), shelf(...) -> the group Custom on the left (ui/npc-places.js); hint(h, n, s): from the necklaces to the Astra chains; action, input: nlc..., nl-c-...
//   the Astra chains (2026-12-28, engine/chains.py): 1,207 ready necklaces, and mixes of the same necklaces with the pictures of the customs
// A custom is worn like any other card (NpcPlaces.press): nothing here writes a save.
(() => {
  const BASE = '44e21c90', HEX8 = /^[0-9a-f]{8}$/, LOW = 511, SEATS = 1024, CLOTH = 1536, RUN = 1023, ROW = 12, STEP = 96, KEYS = ['x:custom-mix', 'x:custom-crosses', 'x:custom-sets', 'x:astra-chains'];
  const fresh = () => ({step:'piece', tab:'pic', kind:-1, grp:-1, paint:0, q:'', more:0, cut:-1, look:null, print:null});
  const bare = () => ({grp:-1, col:-1, q:'', more:0});
  const S = {T:null, asked:null, bad:0, ui:[fresh(), fresh()], cr:{tab:'print', more:0}, fam:-1, said:null, busy:false, cuts:[null, null], made:new Map(), put:[[], []], H:null, ch:[bare(), bare()]};
  const data = () => window.NpcData || null, api = () => window.LookBuilder?.api || null, places = () => window.NpcPlaces || null;
  const lang = h => { const l = h?.lang?.(); return typeof l === 'string' && l ? l : 'en'; };
  const t = (h, k, o) => { const W = window.NpcCustomWords, s = W?.[lang(h)]?.[k] ?? W?.en?.[k] ?? k; return String(s).replace(/\{(\w+)\}/g, (m, x)=>o && x in o ? String(o[x]) : m); };

  // ---- the lists ----------------------------------------------------------------------------------------------------------------------------------------------------------
  function use(d) {
    if (!d || d.format !== 'astra-customs/1') return false;
    const count = d.kinds.map(()=>0), place = d.prints.map(p=>count[p[2]]++), start = [0], bin = atob(d.fits), fits = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) fits[i] = bin.charCodeAt(i);
    for (const k of d.of) start.push(start[start.length - 1] + ((count[k] + 7) >> 3));
    if (fits.length !== start[start.length - 1]) return false;
    const weave = new Map(), rows = []; let at = 0;
    for (const [cut, width, ...shares] of d.weaves) { weave.set(cut, {at, width, shares}); rows.push([at, cut]); at += width; }
    const taken = new Set(); at = 0; for (const s of d.taken) taken.add(at += s);
    const mine = d.kinds.map(()=>[]); d.prints.forEach((p, i)=>mine[p[2]].push(i));
    const rooms = d.of.map((k, i)=>[k, i]).filter(([k])=>!count[k] && !d.kinds[k][2]).map(x=>x[1]);
    S.T = {d, count, place, start, fits, weave, rows, taken, mine, rooms, room:new Map(rooms.map((c, i)=>[c, i])), seat:new Map(d.prints.map((p, i)=>[p[2] * SEATS + p[3], i])), no:new Set(d.no), off:new Set(d.off),
      cross:new Map(d.cross.rows.map(r=>[r[0], r])), spots:new Set(d.cross.cuts), bare:new Set(d.cross.bare), firsts:d.sets.first};
    const c = d.chains; S.H = c?.format === 'astra-chains/1' ? {...c, at:new Map(c.rows.map((r, i)=>[r[0], i]))} : null;      // (the ready chains, engine/chains.py)
    S.made.clear(); S.cuts = [null, null];
    return true;
  }
  // -> a promise that always comes: true: the lists are here; false: there are none (now). The big list waits for it (ui/npc-data.js), so a custom in the save is known from the start
  function load(h) {
    if (S.T) return Promise.resolve(true); if (S.asked) return S.asked; if (!h || Date.now() - S.bad < 30000) return Promise.resolve(false);
    const ask = h.MOCK ? window.NpcDemo?.all_customs : b=>h.request('all_customs', b); if (typeof ask !== 'function') return Promise.resolve(false);
    return (S.asked = Promise.resolve().then(()=>ask({})).then(d=>use(d), ()=>false).then(ok=>{ S.asked = null; if (!ok) S.bad = Date.now(); return ok; }));
  }
  function ready(h) {
    if (S.T) return true; if (!h || S.asked) return false;
    void load(h).then(ok=>{ if (!ok) return; places()?.reset?.(); if (h.soon) h.soon(true); else h.render?.(); }); return false;
  }

  // ---- what goes together, and its code (engine/customs.py) --------------------------------------------------------------------------------------------------------------
  const sits = (cut, n) => { const T = S.T; return T.d.prints[n][2] === T.d.of[cut] && !!(T.fits[T.start[cut] + (T.place[n] >> 3)] >> (T.place[n] & 7) & 1); };
  function shows(cut, cloth) {
    const T = S.T, w = T.weave.get(cut), f = T.d.cloths[cloth]; if (!w || !f) return false;
    const x = T.cross.get(cloth); if (x) return T.spots.has(cut) && !(x[1] && T.bare.has(cut));
    return w.shares.reduce((a, s, z)=>a + (f[3] >> z & 1 ? s : 0), 0) >= 50;
  }
  const number = (cut, picture, seat) => (((3 + 2 * (picture >> 9) - (seat >> 9)) << 29) | cut << 18 | (picture & LOW) << 9 | seat & LOW) >>> 0;
  function make(x) {
    const T = S.T, d = T?.d, {cut, print = null} = x || {}; if (!d || !(cut >= 0 && cut < d.cuts.length) || T.no.has(cut)) return '';
    if (print !== null && (!d.prints[print]?.[4] || !sits(cut, print))) return '';
    let n;
    if (Number.isInteger(x.picture)) { if (!d.pictures[x.picture]) return ''; n = number(cut, x.picture, print !== null ? d.prints[print][3] : 0); }
    else {
      if (!Number.isInteger(x.cloth) || !shows(cut, x.cloth)) return '';
      const w = T.weave.get(cut), at = w.at + (print !== null ? T.place[print] + 1 : 0); if (print !== null && T.place[print] + 1 >= w.width || Math.floor(at / RUN) >= T.rooms.length) return '';
      n = number(T.rooms[Math.floor(at / RUN)], x.cloth, 1 + at % RUN);
    }
    return T.taken.has(n) ? '' : n.toString(16).padStart(8, '0');
  }
  function read(id8) {
    const k = String(id8 || '').toLowerCase().replace(/^0x/, ''), T = S.T; if (!T || !HEX8.test(k)) return null;
    const n = parseInt(k, 16), head = n >>> 29, d = T.d; if (head < 2 || T.taken.has(n)) return null;
    const cut = n >>> 18 & 2047, picture = ((head >> 1) - 1) << 9 | n >>> 9 & LOW, seat = (1 - (head & 1)) << 9 | n & LOW;
    if (seat && T.room.has(cut)) {
      const at = T.room.get(cut) * RUN + seat - 1; let low = 0, high = T.rows.length;
      while (low < high) { const mid = (low + high) >> 1; if (T.rows[mid][0] <= at) low = mid + 1; else high = mid; }
      if (!low) return null;
      const [first, piece] = T.rows[low - 1], q = at - first, mine = T.mine[d.of[piece]]; if (T.no.has(piece) || q >= T.weave.get(piece).width || q > mine.length || !shows(piece, picture)) return null;
      const p = q ? mine[q - 1] : null; if (p !== null && (!d.prints[p][4] || !sits(piece, p))) return null;
      return {cut:piece, cloth:picture, print:p};
    }
    if (cut >= d.cuts.length || T.no.has(cut) || !d.pictures[picture]) return null;
    const p = seat ? T.seat.get(d.of[cut] * SEATS + seat) : null; if (seat && (p === undefined || !d.prints[p][4] || !sits(cut, p))) return null;
    return {cut, picture, print:p ?? null};
  }
  const stateOf = x => S.T.d.cuts[x.cut].slice(8), key = x => { const id = make(x); return id ? id + stateOf(x) : ''; };

  // ---- its words and its looks --------------------------------------------------------------------------------------------------------------------------------------------
  const lookName = x => { const d = S.T.d; if (Number.isInteger(x.cloth)) return d.cloths[x.cloth][1]; const p = d.pictures[x.picture]; return p.length === 2 ? `${d.paints[p[1]][0]} ${d.patterns[p[0]][2]}` : p[2]; };
  const kindWord = cut => S.T.d.kinds[S.T.d.of[cut]][1];
  const title = x => `${lookName(x)} ${kindWord(x.cut)}` + (x.print !== null && x.print !== undefined ? `, ${S.T.d.prints[x.print][0]}` : '');
  function look(id8) {
    const id = String(id8 || '').toLowerCase(); if (S.made.has(id)) return S.made.get(id);
    const x = read(id), d = S.T?.d, c = S.H?.at.get(id); let r = null;
    if (c !== undefined) { const H = S.H, y = H.rows[c]; r = {id, model:H.models[y[1]], cat:NECK, state:BASE, name:chainName(y), a:H.maps[y[6]], cs:H.threes[y[7]], col:'', cloth:'', what:{chain:c}, prints:[], pic:id + BASE}; }
    else if (x) {
      r = {id, model:d.models[x.cut], cat:d.kinds[d.of[x.cut]][0], state:stateOf(x), name:title(x), a:'', cs:'', col:'', cloth:'', what:x, prints:x.print !== null ? d.prints[x.print][5].split('+') : []};
      if (Number.isInteger(x.cloth)) {
        const f = d.cloths[x.cloth]; if (S.T.cross.has(x.cloth)) r.a = f[4]; else { r.cloth = 'c' + x.cloth; r.col = d.look.looks[d.look.of[x.cloth][0]]?.[0] || ''; }
      } else { const p = d.pictures[x.picture]; if (p.length === 2) { r.a = d.patterns[p[0]][0]; r.cs = d.paints[p[1]][1]; } else r.a = p[0]; }
    }
    if (S.T) { if (S.made.size > 3000) S.made.clear(); S.made.set(id, r); }
    return r;
  }
  // a ready chain: [code, necklace, group, name, look, more words, picture, its three colours, colours to choose by]
  const NECK = '284f1925', chainName = y => { const H = S.H, look = H.looks[y[4]]; return look ? `${look} ${H.names[y[3]]}` : `${H.groups[y[2]]}: ${H.names[y[3]]}`; };
  const NONE = []; const prints = id8 => (S.T ? look(id8)?.prints || NONE : NONE);
  // 'c12' -> the eight parts of the cloth: [[its colour, ...layers], ...]; a layer [picture, a, b, c, d, e, f, ink | [ink, ink, ink], strength] or [colour, strength]
  const weave = word => { const m = /^c(\d+)$/.exec(String(word || '')), L = m && S.T?.d.look; return L?.of[m[1]]?.length ? {pics:L.pics, parts:L.of[m[1]].map(i=>L.looks[i])} : null; };

  // ---- the plain pieces of a character: those its body takes ----------------------------------------------------------------------------------------------------------
  function byModel(h) { const P = data()?.parts?.(h); if (!P) return null; if (P.custom0 !== P.cards) { P.custom0 = P.cards; P.models = new Map(); for (const c of P.cards) if (!c.custom && !P.models.has(c.model)) P.models.set(c.model, c); } return P.models; }
  function cutsOf(h, n) {
    const M = byModel(h), T = S.T, D = data(); if (!M || !T) return null;
    const adult = !!D.adult?.(), had = S.cuts[n]; if (had && had.M === M && had.adult === adult) return had;
    const list = [], kinds = new Map();
    T.d.cuts.forEach((c, i)=>{ if (T.no.has(i)) return; const card = M.get(T.d.models[i]); if (!card || card.flags & 1 && !adult || !D.fits(card, n, false)) return; list.push({i, card, kind:T.d.of[i]}); kinds.set(T.d.of[i], (kinds.get(T.d.of[i]) || 0) + 1); });
    list.sort((a, b)=>a.kind - b.kind || a.i - b.i);
    return (S.cuts[n] = {M, adult, list, kinds, has:new Set(list.map(x=>x.i))});
  }
  const cardAt = (h, cut) => byModel(h)?.get(S.T.d.models[cut]) || null;
  // the first plain piece of a kind for this character that takes the look and the print (first: the ones that look best, his order)
  function pick(h, n, kind, x, want = null) {
    const C = cutsOf(h, n); if (!C) return -1; const T = S.T, can = c => !!make({...x, cut:c});
    const L = [...(want !== null ? [want] : []), ...T.firsts, ...C.list.map(y=>y.i)].filter(c=>T.d.of[c] === kind && C.has.has(c));
    return L.find(can) ?? -1;
  }

  // ---- putting on -----------------------------------------------------------------------------------------------------------------------------------------------------
  async function wear(h, n, list) {                       // list: [what, ...]; one after the other, each like a press of its card
    const P = data()?.parts?.(h); if (!P || h.blocked?.()) return {ok:false, why:''};
    let last = {ok:true};
    for (const x of list) { const k = key(x), g = k && P.at(k.slice(0, 8), k.slice(8)); if (!g) { last = {ok:false, why:t(h, 'noMix')}; continue; } last = await places().press(h, n, g.card, g.k, {seen:true}); if (last?.ok === false) break; }
    return last;
  }
  // a set takes the place of the set before: what that one put on and this one does not goes off again (the owner's look under a hoodie was the T-shirt of the last set)
  async function wearSet(h, n, list) {
    const A = api(), P = data()?.parts?.(h), ids = list.map(x=>make(x)).filter(Boolean); if (!P || h.blocked?.()) return {ok:false, why:''};
    for (const id of S.put[n]) { const g = ids.includes(id) ? null : P.at(id); if (g && places().lit(A, h, n).has(g.card.i)) await A.offCard(h, n, g.card); }
    S.put[n] = ids; return wear(h, n, list);
  }
  const say = (n, text) => { S.said = text ? {n, text} : null; };
  function go(h, n, list, set = false) {
    if (S.busy || h.blocked?.()) return; S.busy = true; say(n, '');
    void (set ? wearSet : wear)(h, n, list).then(r=>{ if (r?.ok === false && r.why) say(n, r.why); }, ()=>{}).finally(()=>{ S.busy = false; api()?.redraw?.(); });
  }
  // the custom that is worn now becomes the one on the bench, once, when the page opens
  function bench(A, h, n) {
    const u = S.ui[n]; if (u.cut >= 0) return u; const on = places().lit(A, h, n), P = data().parts(h);
    for (const i of [...on.keys()].reverse()) { const w = P.cards[i]?.custom?.what; if (w && cutsOf(h, n)?.has.has(w.cut)) { u.cut = w.cut; u.look = Number.isInteger(w.cloth) ? {cloth:w.cloth} : {picture:w.picture}; u.print = w.print; u.step = 'look'; break; } }
    return u;
  }

  // ---- drawing --------------------------------------------------------------------------------------------------------------------------------------------------------
  const sheet = (kind, i) => { const k = i % (ROW * ROW), s = Math.floor(i / (ROW * ROW)); return `background-image:url(pic/cu/${kind}${String(s).padStart(2, '0')}.webp);background-position:${(k % ROW) / (ROW - 1) * 100}% ${Math.floor(k / ROW) / (ROW - 1) * 100}%`; };
  const swatch = (kind, i, cls = '') => `<i class="nlc-sw${cls}" style="${sheet(kind, i)}"></i>`;
  const lookSw = (x, cls) => (Number.isInteger(x?.cloth) ? swatch('c', x.cloth, cls) : Number.isInteger(x?.picture) ? swatch('p', x.picture, cls) : '<i class="nlc-sw nlc-none" aria-hidden="true"></i>');
  const pieceArt = (h, c) => { const href = data()?.card?.(c) || ''; return href ? `<img src="${h.esc(href)}" alt="" loading="lazy" decoding="async">` : ''; };
  const chip = (h, act, on, label, more, title = '') => `<button type="button" class="lkb-chip nlp-chip nlc-chip${on ? ' on' : ''}" data-action="${act}"${more} aria-pressed="${!!on}"${title ? ` title="${h.esc(title)}"` : ''}>${label}</button>`;
  const tile = (h, id, act, more, on, art, name, tip = '', star = '') => `<div class="lkb-tile nlp-tile nlc-tile${on ? ' chosen' : ''}"><button type="button" class="lkb-pick" id="${id}" data-action="${act}"${more} aria-pressed="${!!on}"${h.blocked?.() ? ' disabled' : ''} title="${h.esc(tip || name)}"><span class="lkb-art nlp-art nlc-art">${art}</span><small>${h.esc(name)}</small></button>${star}</div>`;
  const low = s => String(s || '').toLowerCase();
  const found = (q, s) => !q || low(q).split(/\s+/).every(w=>low(s).includes(w));
  function moreBtn(h, left) { return left > 0 ? `<button type="button" class="lkb-btn lkb-more" id="nlc-more" data-action="nlcMore">${h.esc(api().w('more', {n:left}))}</button>` : ''; }
  const field = (h, u, ph) => `<div class="lkb-in nlc-q${u.q ? ' on' : ''}" role="search">${h.icon('search')}<input type="search" id="nl-c-q" value="${h.esc(u.q)}" placeholder="${h.esc(ph)}" aria-label="${h.esc(ph)}" autocomplete="off" spellcheck="false" maxlength="60"></div>`;

  function mixer(A, h, n) {
    const e = h.esc, T = S.T, d = T.d, u = bench(A, h, n), C = cutsOf(h, n), on = places().lit(A, h, n), P = data().parts(h), worn = new Set(); for (const i of on.keys()) { const w = P.cards[i]?.custom; if (w) worn.add(w.id); }
    const now = u.cut >= 0 && u.look ? {cut:u.cut, ...u.look, print:u.print} : null, code = now ? make(now) : '', card = u.cut >= 0 ? cardAt(h, u.cut) : null;
    const logos = u.cut >= 0 ? T.mine[d.of[u.cut]].filter(i=>d.prints[i][4] && !T.off.has(i) && sits(u.cut, i)) : [];
    const step = (k, no, name, k2, art, what) => `<button type="button" class="nlc-step${u.step === k ? ' on' : ''}" id="nlc-s-${k}" data-action="nlcStep" data-s="${k}" aria-pressed="${u.step === k}"${k !== 'piece' && u.cut < 0 ? ' disabled' : ''}><span class="nlc-th">${art}</span><span class="nlc-st"><small>${no} ${e(name)} <b>${Number(k2).toLocaleString()}</b></small><em>${e(what)}</em></span></button>`;
    let out = `<div class="nlc-steps" role="group" aria-label="${e(t(h, 'steps'))}">`
      + step('piece', 1, t(h, 'piece'), C.list.length, card ? pieceArt(h, card) : '', card ? card.label : t(h, 'choose'))
      + step('look', 2, t(h, 'lookS'), d.pictures.length + d.cloths.length, lookSw(u.look), u.look ? lookName(u.look) : t(h, 'choose'))
      + step('print', 3, t(h, 'print'), logos.length, u.print !== null ? swatch('l', u.print) : '<i class="nlc-sw nlc-none"></i>', u.print !== null ? d.prints[u.print][0] : t(h, 'noPrint')) + '</div>';
    out += `<div class="nlc-line"><button type="button" class="lkb-btn small" id="nlc-dice" data-action="nlcDice">${e(t(h, 'dice'))}</button><button type="button" class="lkb-btn small" id="nlc-all" data-action="nlcAll"${u.look ? '' : ' disabled'} title="${e(t(h, 'allTip'))}">${e(t(h, 'all'))}</button>`
      + (code ? `<code class="nlc-code">0x${code.toUpperCase()}</code><button type="button" class="lkg-rawcopy" data-action="lkbCopyId" data-id="0x${code.toUpperCase()}" title="${e(h.t('wnCopyId'))}" aria-label="${e(h.t('wnCopyId'))}">${h.icon('copy')}</button>` : '') + '</div>';
    let list = [], art, name, isOn, act, chips = '', ph = '', head = '', first = '';
    if (u.step === 'piece') {
      ph = t(h, 'qPiece'); act = 'nlcPiece'; chips = chip(h, 'nlcKind', u.kind < 0, e(A.w('all')), ' data-k="-1"') + [...C.kinds].sort((a, b)=>a[0] - b[0]).map(([k, m])=>chip(h, 'nlcKind', u.kind === k, `${e(d.kinds[k][1])} <b>${m}</b>`, ` data-k="${k}"`)).join('');
      list = C.list.filter(x=>(u.kind < 0 || x.kind === u.kind) && found(u.q, `${d.kinds[x.kind][1]} ${x.card.label} ${x.card.name} ${x.card.model}`)).map(x=>x.i);
      art = i => pieceArt(h, cardAt(h, i)); name = i => { const c = cardAt(h, i); return `${d.kinds[d.of[i]][1]}: ${c.label}`; }; isOn = i => i === u.cut;
    } else if (u.step === 'look') {
      const G = u.tab === 'pic' ? d.groups : u.tab === 'cloth' ? d.cloth_groups : [];
      head = `<div class="nlc-tabs" role="tablist">` + [['pic', t(h, 'pics'), d.pictures.length], ['cloth', t(h, 'cloths'), d.cloths.length - T.cross.size], ['cross', t(h, 'crossT'), T.cross.size]].map(([k, l, m])=>`<button type="button" role="tab" class="nlc-tab${u.tab === k ? ' on' : ''}" id="nlc-t-${k}" data-action="nlcTab" data-t="${k}" aria-selected="${u.tab === k}">${e(l)} <b>${m.toLocaleString()}</b></button>`).join('') + '</div>';
      const cloth = i => ({cloth:i}), pic = i => ({picture:i});
      if (u.tab === 'pic') {
        ph = t(h, 'qPic'); act = 'nlcPic'; const groupOf = p => (p.length === 2 ? d.patterns[p[0]][1] : p[1]), words = (p, i) => p.length === 2 ? `${lookName(pic(i))} ${d.patterns[p[0]][3]} ${d.paints[p[1]][2]}` : `${p[2]} ${p[3] || ''}`;
        chips = chip(h, 'nlcGroup', u.grp < 0, e(A.w('all')), ' data-g="-1"') + G.map((g, i)=>chip(h, 'nlcGroup', u.grp === i, e(g), ` data-g="${i}"`)).join('');
        head += `<div class="nlc-paints" role="group" aria-label="${e(t(h, 'paint'))}"><span>${e(t(h, 'paint'))}: <b>${e(d.paints[u.paint][0])}</b></span>` + d.paints.map((p, i)=>`<button type="button" class="nlc-paint${i === u.paint ? ' on' : ''}" data-action="nlcPaint" data-i="${i}" title="${e(p[0])}" aria-label="${e(p[0])}" aria-pressed="${i === u.paint}" style="background:conic-gradient(${p[1].split(',').map((c, k)=>`#${c} ${k * 33.34}% ${(k + 1) * 33.34}%`).join(',')})"></button>`).join('') + '</div>';
        list = d.pictures.map((p, i)=>i).filter(i=>{ const p = d.pictures[i]; return (u.q || p.length > 2 || p[1] === u.paint) && (u.grp < 0 || groupOf(p) === u.grp) && found(u.q, `${words(p, i)} ${d.groups[groupOf(p)]}`); });
        art = i => swatch('p', i); name = i => lookName(pic(i)); isOn = i => u.look?.picture === i;
      } else {
        const cross = u.tab === 'cross'; ph = t(h, 'qCloth'); act = 'nlcCloth';
        if (!cross) chips = chip(h, 'nlcGroup', u.grp < 0, e(A.w('all')), ' data-g="-1"') + G.map((g, i)=>[g, i]).filter(([, i])=>d.cloths.some((c, k)=>c[0] === i && !T.cross.has(k))).map(([g, i])=>chip(h, 'nlcGroup', u.grp === i, e(g), ` data-g="${i}"`)).join('');
        list = d.cloths.map((c, i)=>i).filter(i=>T.cross.has(i) === cross && (cross || u.grp < 0 || d.cloths[i][0] === u.grp) && (cross || shows(u.cut, i)) && found(u.q, `${d.cloths[i][1]} ${d.cloths[i][2]} ${d.cloth_groups[d.cloths[i][0]]}`));
        if (cross) head += `<p class="lkb-note nlp-note">${e(t(h, 'crossNew'))}</p>`; else if (!T.weave.has(u.cut)) head += `<p class="lkb-note nlp-note">${e(t(h, 'noCloth'))}</p>`;
        art = i => swatch('c', i); name = i => lookName(cloth(i)); isOn = i => u.look?.cloth === i;
      }
    } else {
      ph = t(h, 'qPrint'); act = 'nlcPrint'; const has = new Set(logos.map(i=>d.prints[i][1]));
      chips = chip(h, 'nlcGroup', u.grp < 0, e(A.w('all')), ' data-g="-1"') + d.print_groups.map((g, i)=>[g, i]).filter(([, i])=>has.has(i)).map(([g, i])=>chip(h, 'nlcGroup', u.grp === i, e(g), ` data-g="${i}"`)).join('');
      list = logos.filter(i=>(u.grp < 0 || d.prints[i][1] === u.grp) && found(u.q, `${d.prints[i][0]} ${d.print_groups[d.prints[i][1]]}`));
      if (!u.q && u.grp < 0) first = tile(h, 'nlc-p-none', 'nlcPrint', ' data-i="-1"', u.print === null, '<i class="nlc-sw nlc-none"></i>', t(h, 'noPrint'));
      art = i => swatch('l', i); name = i => d.prints[i][0]; isOn = i => u.print === i;
      if (!logos.length) head = `<p class="lkb-note nlp-note">${e(t(h, 'noLogo'))}</p>`;
    }
    const shown = list.slice(0, STEP + u.more);
    return out + head + field(h, u, ph) + (chips ? `<div class="lkb-chips nlp-chips nlc-chips" role="group">${chips}</div>` : '')
      + `<div class="lkb-grid nlp-grid nlc-grid" id="lkb-grid">${first}${shown.map(i=>tile(h, `nlc-i-${u.step}-${u.tab}-${i}`, act, ` data-i="${i}"`, isOn(i), art(i), name(i))).join('')}</div>` + (list.length ? '' : `<p class="lkb-note nlp-note">${e(t(h, 'none'))}</p>`) + moreBtn(h, list.length - shown.length);
  }

  // a small figure in the looks of a set: its hat, top, trousers and shoes
  const DOLL = {hat:'hat', mask:'hat', top:'top', legs:'legs', feet:'feet'};
  const doll = parts => `<span class="nlc-doll" aria-hidden="true">${parts.filter(p=>DOLL[p[0]]).map(([at, x])=>lookSw(x, ` d-${DOLL[at]}`)).join('')}</span>`;
  // the premium sets: [name, kind of set, [[where, kind of piece, picture, print + 1], ...]]
  function setOf(h, n, row) {
    const out = [];
    for (const [at, kind, picture, print] of row[2]) { let x = {picture, print:print ? print - 1 : null}, c = pick(h, n, kind, x); if (c < 0 && x.print !== null) { x = {picture, print:null}; c = pick(h, n, kind, x); } if (c >= 0) out.push([at, {...x, cut:c}]); }
    return out;
  }
  function sets(A, h, n) {
    const e = h.esc, d = S.T.d, rows = d.sets.rows.map((r, i)=>[r, i]).filter(([r])=>S.fam < 0 || r[1] === S.fam);
    return `<p class="lkb-note nlp-note">${e(t(h, 'setsNote'))}</p><div class="lkb-chips nlp-chips nlc-chips" role="group">${chip(h, 'nlcFam', S.fam < 0, e(A.w('all')), ' data-i="-1"')}${d.sets.kinds.map((f, i)=>chip(h, 'nlcFam', S.fam === i, e(f), ` data-i="${i}"`)).join('')}</div>`
      + `<div class="lkb-grid nlp-grid nlc-grid" id="lkb-grid">${rows.map(([r, i])=>tile(h, 'nlc-set-' + i, 'nlcSet', ` data-i="${i}"`, wearsAll(A, h, n, r), doll(r[2].map(([at, , picture])=>[at, {picture}])), r[0])).join('')}</div>`;
  }
  const codesOn = (A, h, n) => { const P = data().parts(h), out = new Set(); for (const i of places().lit(A, h, n).keys()) { const c = P.cards[i]?.custom; if (c) out.add(c.id); } return out; };
  const wearsAll = (A, h, n, row) => { const on = codesOn(A, h, n); if (!on.size) return false; const L = setOf(h, n, row); return L.length > 0 && L.every(([, x])=>on.has(make(x))); };

  // the crosses: printed ones (the game's own print, on any plain colour) and the cloths woven with them
  const PLAINS = 14, isCrossPrint = (d, i) => /\bcross(?:es)?\b|coloured patches/i.test(d.prints[i][0]) && !!d.prints[i][4];
  function crossRows(h, n) {
    const d = S.T.d, C = cutsOf(h, n); if (!C) return [];
    if (C.cross) return C.cross;
    const PANTS = d.kinds.findIndex(k=>k[1] === 'pants'), TEE = d.kinds.findIndex(k=>k[1] === 'T-shirt'), plain = d.pictures.map((p, i)=>i).filter(i=>d.pictures[i].length > 2 && d.pictures[i][1] === PLAINS);
    const legs = S.T.mine[PANTS].filter(i=>isCrossPrint(d, i)), tee = S.T.mine[TEE].filter(i=>/adorn cross/i.test(d.prints[i][0]) && d.prints[i][4]), out = [];
    for (const p of legs) for (const c of (/^(Black|Small) crosses$/.test(d.prints[p][0]) ? plain : plain.slice(0, 6))) { const a = pick(h, n, PANTS, {picture:c, print:p}); if (a < 0) continue;
      let b = -1, q = null; for (const x of tee) { b = pick(h, n, TEE, {picture:c, print:x}); if (b >= 0) { q = x; break; } }
      out.push({name:`${d.pictures[c][2]}, ${d.prints[p][0]}`, list:[['legs', {cut:a, picture:c, print:p}], ...(b >= 0 ? [['top', {cut:b, picture:c, print:q}]] : [])], sw:p}); }
    return (C.cross = out);
  }
  function crosses(A, h, n) {
    const e = h.esc, T = S.T, d = T.d, cloth = S.cr.tab === 'cloth', on = codesOn(A, h, n), all = cloth ? [...T.cross.keys()] : crossRows(h, n), shown = all.slice(0, STEP + S.cr.more);
    return `<div class="nlc-tabs" role="tablist">${[['print', t(h, 'crossP'), crossRows(h, n).length], ['cloth', t(h, 'crossC'), T.cross.size]].map(([k, l, m])=>`<button type="button" role="tab" class="nlc-tab${S.cr.tab === k ? ' on' : ''}" id="nlc-c-${k}" data-action="nlcCrTab" data-t="${k}" aria-selected="${S.cr.tab === k}">${e(l)} <b>${m}</b></button>`).join('')}</div>`
      + `<p class="lkb-note nlp-note">${e(t(h, cloth ? 'crossNew' : 'crossOld'))}</p><div class="lkb-grid nlp-grid nlc-grid" id="lkb-grid">`
      + shown.map((x, i)=>cloth ? tile(h, 'nlc-cc-' + x, 'nlcCrCloth', ` data-i="${x}"`, crossSet(h, n, x).some(([, y])=>on.has(make(y))), swatch('c', x), d.cloths[x][1])
        : tile(h, 'nlc-cp-' + i, 'nlcCrPrint', ` data-i="${i}"`, x.list.every(([, y])=>on.has(make(y))), `<span class="nlc-two">${lookSw(x.list[0][1])}${swatch('l', x.sw)}</span>`, x.name)).join('') + '</div>' + moreBtn(h, all.length - shown.length);
  }
  // a cloth with crosses on a top and on trousers that take it
  function crossSet(h, n, cloth) {
    const d = S.T.d, at = w => d.kinds.findIndex(k=>k[1] === w), one = L => { for (const w of L) { const c = pick(h, n, at(w), {cloth, print:null}); if (c >= 0) return c; } return -1; };
    return [['top', one(['T-shirt', 'hoodie', 'sweatshirt', 'shirt', 'tank top', 'jacket'])], ['legs', one(['pants', 'shorts', 'leggings', 'skirt'])]].filter(x=>x[1] >= 0).map(([p, c])=>[p, {cut:c, cloth, print:null}]);
  }

  // ---- 2026-12-28 the Astra chains: the ready ones, then our own mixes: the same necklaces with the pictures and patterns of the customs, by theme -----------------------------
  // [word, the groups of pictures, patterns by name, the groups of patterns]
  const THEMES = [['thAnimals', [0, 1], [], [16]], ['thScales', [2], [], [17]], ['thGold', [3, 4], [], []], ['thNeon', [10], ['glow', 'shimmer', 'waves', 'smoke'], []], ['thPaint', [], [], [18]], ['thStreet', [5, 6, 7, 9, 13], [], []],
    ['thFlowers', [8, 11], [], []], ['thDark', [12], ['demon mask', 'masked man', 'skull', 'monster', 'ribs', 'claw marks', 'hound', 'doberman'], []]];
  const HUES = {golden:'gold', white:'silver', grey:'silver', iced:'silver', diamonds:'silver', navy:'blue', teal:'cyan', turquoise:'cyan', brown:'orange', beige:'gold', lime:'green', lilac:'purple', violet:'purple', rose:'pink', scarlet:'red', dark:'black'};
  const huesOf = text => { const C = S.H.colours, out = new Set(); for (const w of low(text).split(/[^a-z]+/)) { const i = C.indexOf(HUES[w] || w); if (i >= 0) out.add(i); } return [...out]; };
  const LIGHT = [2, 6, 3, 8, 11];                         // (the photo a mix is drawn on: a light one, silver, yellow, gold, cyan or pink)
  // every chain of a character: [{id, name, words, grp, cols, card, mix: null | {cut, picture, print}}]
  function chainsOf(h, n) {
    const C = cutsOf(h, n), H = S.H, d = S.T?.d; if (!C || !H) return []; if (C.chains) return C.chains;
    const M = C.M, D = data(), out = [], G = H.groups.length, fits = new Map(), okay = m => { if (!fits.has(m)) { const c = M.get(m); fits.set(m, !!c && !(c.flags & 1 && !C.adult) && D.fits(c, n, false)); } return fits.get(m); };
    const shapes = new Map(), wide = new Set();
    for (const y of H.rows) { const m = H.models[y[1]]; if (!okay(m)) continue; if (y[2]) { const r = LIGHT.indexOf(y[8][0]), had = shapes.get(m); if (!had || r >= 0 && (had[2] < 0 || r < had[2])) shapes.set(m, [H.names[y[3]], y[0], r]); } if (y[2] === 1) wide.add(m); out.push({id:y[0], name:chainName(y), words:y[5], grp:y[2], cols:y[8], mix:null, model:m}); }
    // the necklaces of the rainbow chains show a picture well. Each picture of a theme once, each time on the next necklace; a pattern in four of the paints
    const cuts = C.list.filter(x=>wide.has(d.models[x.i]) && shapes.has(d.models[x.i])).map(x=>x.i); let k = 0;
    if (cuts.length) THEMES.forEach(([, groups, names, kinds], t0)=>{ const seen = new Set();
      d.pictures.forEach((p, i)=>{ const q = p.length === 2 ? d.patterns[p[0]] : null; if (q ? !(names.includes(q[2]) || kinds.includes(q[1])) || (p[0] + p[1]) % 4 : !groups.includes(p[1])) return;
        for (let tries = 0; tries < cuts.length; tries++) { const x = {cut:cuts[(k + tries) % cuts.length], picture:i, print:null}, id = make(x); if (!id || seen.has(id)) continue; seen.add(id); k += tries + 1;
          const [shape, like] = shapes.get(d.models[x.cut]), look = lookName(x), words = q ? `${q[3]} ${d.paints[p[1]][2]}` : p[3] || ''; out.push({id, name:`${look} ${shape}`, words, grp:G + t0, cols:huesOf(`${look} ${words}`), mix:x, like, model:d.models[x.cut]}); break; } }); });
    return (C.chains = out);
  }
  const groupsOf = h => [...S.H.groups.map((g, i)=>i ? t(h, 'cg' + i) : g), ...THEMES.map(x=>t(h, x[0]))];
  const DOTS = {rainbow:'conic-gradient(#ff3b3b,#ffe14a,#3bff6a,#3bd9ff,#7a4bff,#ff4bd0,#ff3b3b)', black:'#17171c', silver:'#cfd5dd', gold:'#e0b030', red:'#e2202c', orange:'#ff8a1e', yellow:'#ffee2e', green:'#22c84a', cyan:'#2be4f0', blue:'#2a5cff', purple:'#8a3cf0', pink:'#ff4fb0'};
  // a mix has no photo: the photo of the same necklace, filled with the picture
  const chainArt = x => x.mix ? `<span class="nlc-mixed"><i style="-webkit-mask:url(pic/p/${x.like}${BASE}.webp) center/contain no-repeat;mask:url(pic/p/${x.like}${BASE}.webp) center/contain no-repeat"><i class="nlc-sw" style="${sheet('p', x.mix.picture)}"></i></i><img src="pic/p/${x.like}${BASE}.webp" alt="" loading="lazy" decoding="async"></span>` : `<img src="pic/p/${x.id}${BASE}.webp" alt="" loading="lazy" decoding="async">`;
  // its star: the same key as its card has (ui/npc-places.js favOf), so it stands under Favourites with everything else
  const chainStar = (A, h, n, x) => A.starBtn?.(h, `${A.WHO_KEY?.[n]}:x:${x.model}:${x.id}${BASE}`, x.name) || '';
  const chainHits = (h, n) => { const u = S.ch[n]; return chainsOf(h, n).filter(x=>(u.grp < 0 || x.grp === u.grp) && (u.col < 0 || x.cols.includes(u.col)) && found(u.q, `${x.name} ${x.words}`)); };
  function chains(A, h, n) {
    const e = h.esc, u = S.ch[n], all = chainsOf(h, n), list = chainHits(h, n), shown = list.slice(0, STEP + u.more), on = codesOn(A, h, n), G = groupsOf(h), many = G.map(()=>0); for (const x of all) many[x.grp]++;
    const worn = all.find(x=>on.has(x.id));
    return `<p class="lkb-note nlp-note">${e(t(h, 'chainsNote'))}</p><div class="nlc-line"><button type="button" class="lkb-btn small" id="nlc-hdice" data-action="nlcChDice">${e(t(h, 'dice'))}</button>${worn ? `<button type="button" class="lkb-btn small" id="nlc-hoff" data-action="nlcChain" data-id="${worn.id}">${e(t(h, 'takeOff'))}</button><b class="nlc-worn">${e(worn.name)}</b>` : ''}</div>`
      + field(h, u, t(h, 'qChain')) + `<div class="nlc-paints" role="group" aria-label="${e(t(h, 'colour'))}"><span>${e(t(h, 'colour'))}</span>${S.H.colours.map((c, i)=>`<button type="button" class="nlc-paint${i === u.col ? ' on' : ''}" id="nlc-hc-${i}" data-action="nlcChCol" data-i="${i}" title="${e(t(h, 'c_' + c))}" aria-label="${e(t(h, 'c_' + c))}" aria-pressed="${i === u.col}" style="background:${DOTS[c]}"></button>`).join('')}</div>`
      + `<div class="lkb-chips nlp-chips nlc-chips" role="group">${chip(h, 'nlcChGrp', u.grp < 0, `${e(A.w('all'))} <b>${all.length}</b>`, ' data-g="-1"')}${G.map((g, i)=>many[i] ? chip(h, 'nlcChGrp', u.grp === i, `${e(g)} <b>${many[i]}</b>`, ` data-g="${i}"`) : '').join('')}</div>`
      + `<div class="lkb-grid nlp-grid nlc-grid" id="lkb-grid">${shown.map(x=>tile(h, 'nlc-h-' + x.id, 'nlcChain', ` data-id="${x.id}"`, on.has(x.id), chainArt(x), x.name, '', chainStar(A, h, n, x))).join('')}</div>` + (list.length ? '' : `<p class="lkb-note nlp-note">${e(t(h, 'none'))}</p>`) + moreBtn(h, list.length - shown.length);
  }
  // one press puts a chain on, another one takes it off
  function wearChain(h, n, id) {
    const g = data()?.parts?.(h)?.at(id); if (!g || S.busy || h.blocked?.()) return; const off = places().lit(api(), h, n).has(g.card.i); S.busy = true; say(n, '');
    void places().press(h, n, g.card, off ? undefined : g.k, {seen:true}).then(r=>{ if (r?.ok === false && r.why) say(n, r.why); }, ()=>{}).finally(()=>{ S.busy = false; api()?.redraw?.(); });
  }
  // the way to them from the game's own necklaces
  const hint = (h, n, s) => s?.key === 'x:necklaces' && S.H && chainsOf(h, n).length ? `<button type="button" class="lkb-btn nlc-hint" id="nlc-hint" data-action="nlcToChains">${pic({g:3})}<span>${h.esc(t(h, 'chains'))} <b>${chainsOf(h, n).length.toLocaleString()}</b></span></button>` : '';

  // ---- for the shelf (ui/npc-places.js) ------------------------------------------------------------------------------------------------------------------------------
  function list(h, n) { if (!ready(h) || !cutsOf(h, n)?.list.length) return []; return KEYS.map((key, g)=>({key, sec:'custom', kind:'custom', g, view:'full', label:t(h, ['mix', 'crosses', 'sets', 'chains'][g])})).filter(x=>x.g < 3 || S.H && chainsOf(h, n).length); }
  const count = (h, n, s) => !S.T ? 0 : s.g === 0 ? cutsOf(h, n)?.list.length || 0 : s.g === 1 ? S.T.cross.size + crossRows(h, n).length : s.g === 2 ? S.T.d.sets.rows.length : chainsOf(h, n).length;
  const pics = ['p', 'c', 'p'], picN = [171, 1232, 515];
  const pic = s => (s.g === 3 ? `<img class="nlc-ph" src="pic/p/${S.H?.rows[0]?.[0] || ''}${BASE}.webp" alt="">` : swatch(pics[s.g], picN[s.g]));
  function shelf(A, h, n, s) {
    if (!S.T) return `<p class="lkb-note nlp-note" role="status">${h.esc(t(h, 'wait'))}</p>`;
    const body = s.g === 0 ? mixer(A, h, n) : s.g === 1 ? crosses(A, h, n) : s.g === 2 ? sets(A, h, n) : chains(A, h, n);
    return `<div class="nlc" id="nlc"><p class="nlc-by">${h.esc(t(h, 'trial'))}</p>` + (S.said && S.said.n === n ? `<p class="lkb-note nlp-note nlp-said" role="status">${h.esc(S.said.text)}</p>` : '') + body + '</div>';
  }

  // ---- buttons and fields -------------------------------------------------------------------------------------------------------------------------------------------
  const any = L => L[Math.floor(Math.random() * L.length)];
  function put(h, n) { const u = S.ui[n]; if (u.cut < 0 || !u.look) return;
    let x = {cut:u.cut, ...u.look, print:u.print};
    if (!make(x) && u.print !== null) { u.print = null; x = {...x, print:null}; say(n, t(h, 'printOff')); }
    if (!make(x)) { say(n, t(h, 'noMix')); api()?.redraw?.(); return; }
    const was = S.said; go(h, n, [x]); if (was) S.said = was; }
  function action(name, el, h) {
    const A = api(), i = Number(el?.dataset?.i), n = A?.S.n === 1 ? 1 : 0, u = S.ui[n], d = S.T?.d; if (!A || !d) return true;
    const back = () => { A.redraw(); const id = el?.id; if (id) h.find?.('#' + id)?.focus?.({preventScroll:true}); };
    switch (name) {
      case 'nlcStep': u.step = ['piece', 'look', 'print'].includes(el.dataset.s) ? el.dataset.s : 'piece'; u.q = ''; u.grp = -1; u.more = 0; back(); return true;
      case 'nlcTab': u.tab = ['pic', 'cloth', 'cross'].includes(el.dataset.t) ? el.dataset.t : 'pic'; u.q = ''; u.grp = -1; u.more = 0; back(); return true;
      case 'nlcKind': u.kind = Number(el.dataset.k); u.more = 0; back(); return true;
      case 'nlcGroup': u.grp = Number(el.dataset.g); u.more = 0; back(); return true;
      case 'nlcPaint': { u.paint = d.paints[i] ? i : 0; const p = Number.isInteger(u.look?.picture) ? d.pictures[u.look.picture] : null;      // (a pattern that is on changes its colours at once)
        if (p?.length === 2) { const to = d.pictures.findIndex(y=>y.length === 2 && y[0] === p[0] && y[1] === u.paint); if (to >= 0) { u.look = {picture:to}; put(h, n); } } back(); return true; }
      case 'nlcMore': u.more += STEP; S.cr.more += STEP; S.ch[n].more += STEP; back(); return true;
      case 'nlcPiece': { if (!d.cuts[i]) return true; const first = u.cut < 0; u.cut = i; if (!u.look) u.look = {picture:any([218, 223, 261, 228])}; if (u.look.cloth !== undefined && !shows(i, u.look.cloth)) u.look = {picture:218}; if (u.print !== null && !sits(i, u.print)) u.print = null;
        put(h, n); if (first) { u.step = 'look'; u.q = ''; u.more = 0; } A.redraw(); return true; }
      case 'nlcPic': if (d.pictures[i]) { u.look = {picture:i}; put(h, n); A.redraw(); } return true;
      case 'nlcCloth': { if (!d.cloths[i]) return true; if (!shows(u.cut, i)) { const to = pick(h, n, d.of[u.cut], {cloth:i, print:null}), c = to >= 0 ? to : crossSet(h, n, i)[0]?.[1].cut ?? -1; if (c < 0) { say(n, t(h, 'noMix')); A.redraw(); return true; } u.cut = c; u.print = null; say(n, t(h, 'otherPiece')); }
        const was = S.said; u.look = {cloth:i}; put(h, n); if (was) S.said = was; A.redraw(); return true; }
      case 'nlcPrint': u.print = i >= 0 && d.prints[i] ? i : null; if (!u.look) u.look = {picture:218}; put(h, n); A.redraw(); return true;
      case 'nlcDice': { const C = cutsOf(h, n); if (!C?.list.length) return true;
        for (let k = 0; k < 40; k++) { const c = u.cut >= 0 && k < 30 ? u.cut : any(C.list).i, cloth = Math.random() < 0.45 && S.T.weave.has(c), x = {cut:c, ...(cloth ? {cloth:Math.floor(Math.random() * d.cloths.length)} : {picture:Math.floor(Math.random() * d.pictures.length)}), print:null}, L = S.T.mine[d.of[c]].filter(p=>d.prints[p][4] && !S.T.off.has(p) && sits(c, p));
          if (cloth && S.T.cross.has(x.cloth)) continue; if (L.length && Math.random() < 0.5) x.print = any(L); if (make(x)) { u.cut = c; u.look = cloth ? {cloth:x.cloth} : {picture:x.picture}; u.print = x.print; break; } }
        put(h, n); back(); return true; }
      case 'nlcAll': {                                                                                    // the same look on every custom that is on
        const P = data().parts(h), L = []; for (const k of places().lit(A, h, n).keys()) { const w = P.cards[k]?.custom?.what; if (!w) continue; let x = {cut:w.cut, ...u.look, print:w.print}; if (!make(x)) x = {...x, print:null}; if (make(x)) L.push(x); }
        if (L.length) go(h, n, L); back(); return true; }
      case 'nlcFam': S.fam = i; back(); return true;
      case 'nlcSet': { const r = d.sets.rows[i]; if (!r) return true; const L = setOf(h, n, r); if (L.length) { const a = L.find(x=>x[0] === 'top') || L[0]; Object.assign(u, {cut:a[1].cut, look:{picture:a[1].picture}, print:a[1].print}); go(h, n, L.map(x=>x[1]), true); } else say(n, t(h, 'noMix')); back(); return true; }
      case 'nlcCrTab': S.cr = {tab:el.dataset.t === 'cloth' ? 'cloth' : 'print', more:0}; back(); return true;
      case 'nlcCrPrint': { const x = crossRows(h, n)[i]; if (x) go(h, n, x.list.map(y=>y[1]), true); back(); return true; }
      case 'nlcCrCloth': { const L = crossSet(h, n, i); if (L.length) go(h, n, L.map(y=>y[1]), true); else say(n, t(h, 'noMix')); back(); return true; }
      case 'nlcChain': wearChain(h, n, String(el.dataset.id || '')); back(); return true;
      case 'nlcChGrp': S.ch[n] = {...S.ch[n], grp:Number(el.dataset.g), more:0}; back(); return true;
      case 'nlcChCol': S.ch[n] = {...S.ch[n], col:S.ch[n].col === i ? -1 : i, more:0}; back(); return true;
      case 'nlcChDice': { const L = chainHits(h, n), on = codesOn(A, h, n), x = any(L.filter(y=>!on.has(y.id))); if (x) wearChain(h, n, x.id); back(); return true; }
      case 'nlcToChains': A.S.slot = KEYS[3]; S.ch[n] = bare(); A.redraw(); return true;
      default: return /^nlc[A-Z]/.test(name);
    }
  }
  let typed = 0;
  function input(el, h) {
    if (el?.id !== 'nl-c-q') return false; const A = api(); if (!A) return true; const u = (A.S.slot === KEYS[3] ? S.ch : S.ui)[A.S.n === 1 ? 1 : 0]; u.q = String(el.value || '').slice(0, 60); u.more = 0;
    clearTimeout(typed); typed = setTimeout(()=>{ const f = typeof document !== 'undefined' && document.activeElement?.id === 'nl-c-q', at = f ? document.activeElement.selectionStart : 0; A.redraw(); if (f) { const b = document.getElementById('nl-c-q'); b?.focus?.({preventScroll:true}); try { b?.setSelectionRange?.(at, at); } catch { /* a field that has no such thing */ } } }, 160);
    return true;
  }
  const reset = () => { S.ui = [fresh(), fresh()]; S.cr = {tab:'print', more:0}; S.fam = -1; S.said = null; S.cuts = [null, null]; S.put = [[], []]; S.ch = [bare(), bare()]; };
  window.NpcCustom = Object.freeze({ready, load, read, make, key, look, title, prints, weave, list, count, pic, shelf, hint, action, input, reset, KEYS, _state:S, _t:{use, sits, shows, setOf, crossSet, crossRows, cutsOf, pick, wear, wearSet, chainsOf, chainHits, wearChain}});
})();
