// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-11 Outfits, a category of its own (the owner: "Outfits have to have its own category! and super organize, not
// everything on top of each other", "outfits are very important for me"). Three places, one at a time:
//   Outfits       every outfit this character can get, in groups on the left, small even cards on the right. Ready-made
//                 outfits by the community come first. A click opens the outfit's own card on the spot (ui/popcard.js):
//                 the full picture, its pieces, Add to wardrobe, Wear now, Share code
//   My wardrobe   the places the game's own wardrobe shows: what is in them, Remove, Share code, what comes in
//   Create        the Outfit editor (ui/outfit-studio.js): pick a place, paste a code or change the clothes, save
// One card stands for one outfit: the game's outfit list and our "Wear now" outfits hold many of the same ones twice, so an
// entry of the list (data.named.items) and its twin (data.items, by the number in 'preset') are one card with both buttons.
//
// This file draws and asks. Every pick goes through app.js's own rules (outfitsHost: pick, clear, wear, drop), which check
// room, what is worn and what is locked; nothing is written before Prepare changes. All text from the engine or from a code
// goes through esc(). A click draws only the part that changed (h.paint); the rest of the page stays as it is.
(() => {
  const GROUPS = ['ready', 'story', 'uniform', 'modded', 'everyday', 'adult', 'game'], PAGE = 60, GENERIC = 'cbe62f7c';
  const GROUP_ICON = {all:'grid', ready:'sparkle', story:'star', uniform:'shield', modded:'flask', everyday:'shirt', adult:'lock', game:'check'};
  const GROUP_WORD = {ready:'ozReady', story:'ozStory', uniform:'ozUniform', modded:'ozModded', everyday:'ozEveryday', adult:'ozAdult', game:'ozGame'};
  const HEX8 = /^[0-9a-f]{8}$/, WHO_KEY = ['lucia', 'jason'];
  const UNIFORM = /police|swat|soldier|diver|diving|scuba|jumpsuit|boiler|hazmat|mascot|costume|football|colossus|dirt bike|hidden charges|uniform|racer/i;
  const ADULT = /\+ ?18|\b18\+|naked|nude|nudist|lingerie|stripper|xxx|thong|g-string|underwear|boxers$/i;
  const S = {cols:7};
  function reset() { Object.assign(S, {tab:'looks', group:'all', part:'', q:'', tested:false, adult:false, shown:PAGE, id:'', room:false, every:false, order:[], made:null, msg:null, code:null, busy:null, dbusy:null, pop:'', back:new Map(), forSave:null}); }
  reset();
  const who = h => { const list = h.chars(), n = h.who0(); return list.includes(n) ? n : list[0] ?? 0; };

  // ---- the outfits of one character, as one list --------------------------------------------------------------------------
  const cache = new WeakMap();   // by the engine's answer, so a new answer makes a new list
  const dull = s => !s || /costume|look setting|\bpiece\b|^hair/i.test(s);
  const shoes = s => /sock|stocking|shoe|boot|sneaker|trainer|heel|sandal|flip-?flop|slipper|high tops|brogue/i.test(s || '');
  const trinket = s => /earring|stud|hoop|piercing|ring|bracelet|wristband|watch|necklace|chain|choker|pendant|glove|hair|light|lamp|glasses|shades|goggles|tag\b/i.test(s || '');
  // an outfit nobody named: its two main clothes ("Denim Cutoffs & Crop Top")
  function titleOf(look) {
    const xs = look.map(x=>x[1]).filter(x=>!dull(x)), main = xs.filter(x=>!trinket(x));
    return [...new Set((main.length ? main : xs).map(x=>String(x).replace(/\s*\([^()]*\)/g, '').trim()))].slice(0, 2).join(' & ');
  }
  const plainName = p => p && p.name && !/^\d+ garments$/.test(p.name) ? String(p.name) : '';
  function model(h, n) {
    const L = h.data(n);
    if (!L || L.ok === false) return null;
    const had = cache.get(L);
    if (had && had.lang === h.lang) return had;
    const N = h.listRow(n) && (L.named?.items || []).length ? L.named : null, ph = L.photos || {}, blur = new Set(ph.adult || []), names = ph.names || {};
    const byI = new Map((L.items || []).map(p=>[p.i, p])), twins = new Set(), taken = new Map(), looks = [], pieces = new Map();
    const add = (x, p, g) => {
      const own = !!p?.own, look = x?.look || p?.look || [], pic = [x?.pic, p?.pic, g?.pic].find(h.okStem) || '';
      const name = (g ? String(g.name || '') : plainName(own ? p : x) || (pic && names[pic]) || plainName(p) || titleOf(look)) || h.t('ozOne');
      const hot = !!p?.uncensored || blur.has(pic) || ADULT.test(name);
      const group = g ? 'game' : own ? 'ready' : hot ? 'adult' : x?.set === 'costume' ? 'uniform' : x?.set === 'modded' || x?.src === 'modded' ? 'modded' : x?.set === 'story' || x?.story ? 'story' : UNIFORM.test(name) ? 'uniform' : 'everyday';
      const key = `${group}|${name}|${x?.variant || ''}`, k = (taken.get(key) || 0) + 1;
      taken.set(key, k);
      for (const row of look) if (!pieces.has(row[0])) pieces.set(row[0], row);
      const v = {id:g ? `g${g.n}` : x ? `n${x.n}` : `p${p.i}`, x:x || null, p:p || null, g:g || null, name:k > 1 ? `${name} ${k}` : name, sub:x?.variant || '', look, pic, blur:blur.has(pic), own, group,
        count:Number(x?.pieces ?? p?.pieces) || look.length};
      v.words = ' ' + h.normText([v.name, v.sub, x?.mission, x?.group, p?.name, p?.detail, p?.note, g?.note, own ? h.t('ozReady') : '', ...look.map(y=>y[1])].filter(Boolean).join(' ')) + ' ';
      looks.push(v);
    };
    for (const x of N?.items || []) { const p = x.preset != null ? byI.get(x.preset) : null; if (p) twins.add(p.i); add(x, p, null); }
    for (const p of L.items || []) if (!twins.has(p.i)) add(null, p, null);
    for (const g of ph.game || []) if (h.okStem(g.pic)) add(null, null, g);
    // in a group: the story in its own order, then the ones with a photo, then as the lists give them
    looks.forEach((v, k)=>{ v.at = k; });
    looks.sort((a, b)=>GROUPS.indexOf(a.group) - GROUPS.indexOf(b.group) || (a.x?.ord ?? 1e6) - (b.x?.ord ?? 1e6) || (a.group === 'game' ? 0 : (b.pic ? 1 : 0) - (a.pic ? 1 : 0)) || a.at - b.at);
    const m = {lang:h.lang, n, N, looks, pieces, byId:new Map(looks.map(v=>[v.id, v])), adult:blur.size > 0};
    cache.set(L, m);
    return m;
  }
  // an outfit place of the wardrobe: one of our outfits, or what the user saved there
  function ofPlace(h, n, M, s) {
    const v = s.named != null ? M.byId.get('n' + s.named) : null;
    if (v) return v;
    const ids = (s.look || []).map(x=>x[0]).sort().join(), same = ids && M.looks.find(x=>x.look.length === s.look.length && x.look.map(y=>y[0]).sort().join() === ids);
    const look = s.look || [];
    return same ? {...same, id:'s' + s.slot, x:null, place:s} : {id:'s' + s.slot, x:null, p:null, g:null, place:s, name:[s.name || titleOf(look) || h.t('ozOne'), s.variant].filter(Boolean).join(' · '), sub:'', look, pic:'', blur:false, own:false, group:'mine', count:s.pieces || look.length, words:''};
  }
  function find(h, n, id) {
    const M = model(h, n);
    if (!M) return null;
    if (id === 'code') return S.code?.v || null;
    if (id[0] !== 's') return M.byId.get(id) || null;
    const s = (M.N?.slots || []).find(x=>x.slot === id.slice(1));
    return s && s.state === 'outfit' ? ofPlace(h, n, M, s) : null;
  }
  // 2026-12-11 (the owner: every ready outfit must show in the game, nothing unproven for users): a ready outfit the engine
  // marks 'blocked' ({code, pieces, text} on its entry of the list) stays on the page, greyed, with the reason in the user's
  // words. It opens to be looked at; Add and Wear now are off (the engine refuses it too: outfit_blocked). sg_refused: Save
  // Garage's check refuses it on this save; story_pieces: it needs story clothes the character does not have yet (never given);
  // not_shown: it does not show in the game. pieces: the clothes it is about
  const BLOCK_WORD = {sg_refused:'ozBlockSg', story_pieces:'ozBlockStory', not_shown:'ozBlockShown'};
  // 2026-12-12 (the owner: "why save garage is mention there and why it says refused"): one the check does not take says in
  // plain words what is wrong, from the engine's reasons (blocked.why [[reason, [pieces]]], the check's own first): pieces
  // the character does not own; pieces the character can not wear (the check does not know them for the character, the PS5
  // deletes them, they hid outfits, no console showed them); the other character's pieces; too many items. A reason with no
  // piece (the outfit's name or setting, a worn place, a check that could not run): the general words. Never the checker's
  // name. ui/app.js ozBlockWhy says the first reason the same way. [the card's words, the open card's list]; whole names,
  // so the check of the words finds them
  const WHY_WORDS = {unowned_garment:['ozBlockOwn', 'ozWhyOwn'], unverified_garment:['ozBlockCant', 'ozWhyCant'], garment_dropped:['ozBlockCant', 'ozWhyCant'], hides_outfit:['ozBlockCant', 'ozWhyCant'],
    not_shown:['ozBlockCant', 'ozWhyCant'], not_compatible:['ozBlockNotHers', 'ozWhyNotHers'], item_limit:['ozBlockItems', 'ozWhyItems']};
  const whyOf = b => b?.code === 'sg_refused' && Array.isArray(b.why) ? b.why.filter(x=>Array.isArray(x) && typeof x[0] === 'string' && Array.isArray(x[1])) : [];
  const blockOf = v => [v?.x?.blocked, v?.p?.blocked].find(b=>!!b && typeof b === 'object') || null;
  // 2026-12-12 (Trial; the owner: "cant we just make it tik all of them when we choose the outfit?!"): an outfit of the game's
  // list blocked only by costume pieces nobody can own (the engine's blocked.allow). "Add anyway" puts it in with them as they
  // are (app.js ozPick; the Prepare sends allow:[n]). Never by the quick + of a tile, never Wear now
  const anyway = v => !!(v?.x?.blocked?.allow && !v.x.locked && !v.x.have);
  const blockText = (h, b, n) => { const w = whyOf(b)[0], k = w && WHY_WORDS[w[0]]?.[0];
    return k ? h.tv(k, {who:h.who[n]}) : w && !w[1].some(x=>HEX8.test(String(x).toLowerCase())) ? h.t('ozBlockOther') : h.t(BLOCK_WORD[b.code] || 'ozBlockOther'); };
  function blockLine(h, n, v, b) {   // the reason, and the pieces by name where the card knows them
    const M = model(h, n), hex = a => (Array.isArray(a) ? a : []).map(x=>String(x).toLowerCase()).filter(x=>HEX8.test(x));
    const nameOf = id => String((v.look.find(y=>y[0] === id) || M?.pieces.get(id) || [])[1] || '');
    const why = whyOf(b), by = new Map();   // each reason with all its pieces (two reasons with the same words: one line)
    for (const [code, ps] of why) { const k = WHY_WORDS[code]?.[1] || 'ozWhyOther'; by.set(k, [...(by.get(k) || []), ...hex(ps)]); }
    const lines = [...by].map(([k, all])=>{   // the pieces by name; those no list names are counted, never shown as codes
      const ids = [...new Set(all)], named = ids.filter(nameOf), names = [...new Set(named.map(nameOf))], shown = names.slice(0, 12), more = names.length - shown.length + ids.length - named.length;
      const list = [...shown, more ? (shown.length ? h.tv('ozWhyMore', {n:more}) : more === 1 ? h.t('ozPiece1') : h.tv('ozPieces', {n:more})) : ''].filter(Boolean).join(', ');
      return list ? h.tv(k, {who:h.who[n], list}) : '';
    }).filter(Boolean);
    if (lines.length) return lines.join('. ');
    if (why.length) return blockText(h, b, n);
    const names = [...new Set(hex(b.pieces).slice(0, 12).map(id=>nameOf(id) || id))];
    return [blockText(h, b, n), names.length ? h.tv(b.code === 'story_pieces' ? 'ozBlockMissing' : 'ozBlockPieces', {list:names.join(', ')}) : ''].filter(Boolean).join('. ');
  }
  // what is so now: in the wardrobe, on its way in or out, worn, to be worn
  function status(h, n, v) {
    const B = h.basket, N = h.data(n)?.named, slots = N?.slots || [], block = blockOf(v);
    const place = v.place || (v.x?.have ? slots.find(s=>s.slot === v.x.have) : null) || null, ed = place && B.oedit[n].get(place.slot) || null, out = !!place && !ed && B.nclear[n].has(place.slot);
    // 2.1.8 (Trial): with another character's look on, "Wear now" puts the outfit on over that look (dress: h.dressOn, its pick B.dress)
    const dress = h.dressOn?.(n) || null, over = !!dress && !!v.p && B.dress?.[n]?.preset === v.p.i;
    return {place, out, ed, block, inList:!!place && !out && !ed && !place.hidden, picked:!!v.x && B.named[n].has(v.x.n), wears:!!(place?.worn || v.p?.wearing), puts:!!v.p && B.wear[n] === v.p.i || over, dress, over,
      canList:!!v.x && !place && !v.x.locked && !block && h.listRow(n), canWear:!!v.p && !v.p.locked && !v.p.wearing && !block && (!h.lookOff(n) || !!dress), locked:!!(v.x?.locked || (!v.x && v.p?.locked))};
  }

  // ---- pictures -----------------------------------------------------------------------------------------------------------
  const ICONS = [['headphones',/headphone|earbud/i], ['glasses',/glasses|shades|goggles|aviator/i], ['cap',/\bhat|\bcap\b|helmet|beanie|mask|bandana|hood\b|visor|hair/i], ['onepiece',/jumpsuit|bodysuit|dress\b|romper|gown|onesie|swimsuit|overalls/i], ['jacket',/jacket|coat|vest|hoodie|gilet|blazer|windbreaker/i],
    ['trousers',/trouser|pants|jeans|shorts|skirt|leggings|cargos|joggers/i], ['sock',/sock|stocking/i], ['shoe',/shoe|boot|sneaker|trainer|heel|sandal|flip-?flop|slipper|high tops|brogue/i], ['briefs',/thong|brief|underwear|boxer|bikini|\bbra\b|g-string|panties/i], ['glove',/glove/i], ['gem',/earring|ring\b|bracelet|necklace|chain|watch|stud|piercing|choker|pendant/i], ['shirt',/shirt|\btop\b|tank|tee\b|polo|sweater|corset/i]];
  const iconOf = x => (ICONS.find(([, re])=>re.test(x[1] || '')) || ['hanger'])[0];   // the engine sends a name, no kind
  const cloth = (h, n, x) => h.picBox('g', {pic:x[2] || '', credit:'cloth', sg:`${WHO_KEY[n]}/${x[0]}`, icon:iconOf(x), square:true});
  // an outfit without a photo: its clothes as a collage, the main ones first. A piece no one has a picture of is left out
  function mosaic(h, n, look, most) {
    const art = look.filter(x=>h.sgFits(`${WHO_KEY[n]}/${x[0]}`) || h.okStem(x[2])).sort((a, b)=>dull(a[1]) - dull(b[1]) || trinket(a[1]) - trinket(b[1]) || shoes(a[1]) - shoes(b[1])).slice(0, most);
    return `<span class="oz-mos n${art.length}" aria-hidden="true">${art.length ? art.map(x=>`<span>${cloth(h, n, x)}</span>`).join('') : h.icon('hanger')}</span>`;
  }
  const hidden = v => v.blur && !S.adult;   // a photo stays blurred until "Show 18+ photos"
  const thumb = (h, n, v) => v.pic && h.photos ? `<span class="oz-photo${hidden(v) ? ' pic-adult' : ''}">${h.picBox('o', {pic:v.pic, credit:'own'})}${hidden(v) ? '<span class="adult-tag">18+</span>' : ''}</span>` : mosaic(h, n, v.look, 4);
  const first = s => s ? s[0].toUpperCase() + s.slice(1) : '';
  const mission = v => { const m = String(v.x?.mission || ''); return m && !v.name.startsWith(m) ? m : ''; };
  const pieces = (h, k) => k === 1 ? h.t('ozPiece1') : h.tv('ozPieces', {n:k});

  // ---- one small card -----------------------------------------------------------------------------------------------------
  function card(h, n, v) {   // a blocked one: greyed (off), its reason as the small line
    const s = status(h, n, v), on = s.picked || s.puts, g = v.g, note = s.block ? blockText(h, s.block, n) : g ? h.tv('ozNumber', {n:g.n}) : first(v.sub) || mission(v) || pieces(h, v.count);
    const mark = s.inList ? `<span class="bx-mark ok">${h.icon('check')}</span>` : '';
    const tag = s.wears ? `<span class="bx-tag oz-worn">${h.esc(h.t('ozWornTag'))}</span>` : '';
    const label = [v.name, note, s.inList ? h.tv('ozIn', {who:h.who[n]}) : s.picked ? h.t('ozAdded') : ''].filter(Boolean).join(', ');
    const quick = s.canList ? `<button type="button" class="oz-quick${s.picked ? ' on' : ''}" id="oz-a-${v.id}" data-action="ozPick" data-id="${v.id}" aria-pressed="${s.picked}" aria-label="${h.esc((s.picked ? h.t('ozUndo') : h.t('ozAdd')) + ': ' + v.name)}" title="${h.esc(s.picked ? h.t('ozAdded') : h.t('ozAdd'))}" ${h.blocked() ? 'disabled' : ''}>${h.icon(s.picked ? 'check' : 'plus')}</button>` : '';
    return `<li class="bx-card oz-card${on ? ' on' : ''}${s.block ? ' off' : ''}${S.pop === v.id ? ' pop' : ''}" id="oz-c-${v.id}"><button type="button" class="bx-hit" id="oz-h-${v.id}" data-action="ozOpen" data-id="${v.id}" aria-label="${h.esc(label)}" aria-haspopup="dialog"></button><span class="bx-pic">${thumb(h, n, v)}</span>${tag}${mark}${quick}<b class="bx-name">${h.esc(v.name)}</b><small class="bx-note">${h.esc(note)}</small></li>`;
  }
  const grid = (h, n, list) => `<ul class="bx-grid oz-grid">${list.map(v=>card(h, n, v)).join('')}</ul>`;

  // ---- Outfits: the groups, the search, the cards --------------------------------------------------------------------------
  const title = (h, g) => g === 'all' ? h.t('ozAll') : h.t(GROUP_WORD[g]);
  const partOf = x => !x?.group || !x.chapter && !x.mission ? 'plain' : x.chapter === 'side' ? 'side' : x.chapter ? 'c' + x.chapter : 'other';
  const partName = (h, p) => p === 'side' ? h.t('ozSide') : p === 'other' ? h.t('ozOther') : p === 'plain' ? h.t('ozMore') : h.tv('ozChapter', {n:p.slice(1)});
  const poolOf = (h, M) => { const q = S.q.trim(); return M.looks.filter(v=>(!S.tested || v.x?.ps5) && (!q || h.matches(v.words, q))); };
  function sidePart(h, M, pool) {
    const size = g => g === 'all' ? pool.length : pool.filter(v=>v.group === g).length, has = new Set(M.looks.map(v=>v.group));
    if (S.group !== 'all' && !has.has(S.group)) S.group = 'all';
    const cat = g => `<button type="button" class="bx-cat${S.group === g ? ' on' : ''}${g === 'ready' ? ' oz-ready' : ''}" data-action="ozGroup" data-g="${g}" aria-pressed="${S.group === g}">${h.icon(GROUP_ICON[g])}<span>${h.esc(title(h, g))}${g === 'ready' ? `<em>${h.esc(h.t('ozReadyBy'))}</em>` : ''}</span><small>${h.money(size(g))}</small></button>`;
    return `<nav class="bx-side" id="oz-side" aria-label="${h.esc(h.t('ozName'))}">${['all', ...GROUPS].filter(g=>g === 'all' || has.has(g)).map(cat).join('')}</nav>`;
  }
  function looksTab(h, n, M) {
    const pool = poolOf(h, M), side = sidePart(h, M, pool);
    const ps5 = M.looks.some(v=>v.x?.ps5), hot = M.adult ? `<button type="button" class="bx-chip${S.adult ? ' on' : ''}" data-action="ozAdult" aria-pressed="${S.adult}">${h.icon(S.adult ? 'eyeoff' : 'lock')}<span>${h.esc(h.t(S.adult ? 'ozHide18' : 'ozShow18'))}</span></button>` : '';
    const top = `<div class="bx-top oz-top"><div class="bx-search">${h.icon('search')}<input id="oz-q" type="search" placeholder="${h.esc(h.t('ozSearch'))}" aria-label="${h.esc(h.t('ozSearch'))}" autocomplete="off" spellcheck="false" maxlength="60" value="${h.esc(S.q)}"></div>${ps5 ? `<button type="button" class="bx-chip${S.tested ? ' on' : ''}" data-action="ozTested" aria-pressed="${S.tested}" title="${h.esc(h.t('ozTestedSub'))}">${h.icon('check')}<span>${h.esc(h.t('ozTested'))}</span></button>` : ''}${hot}</div>`;
    return `<div class="bx oz-bx">${side}<div class="bx-main">${top}<div id="oz-list">${listPart(h, n, pool)}</div></div></div>`;
  }
  function listPart(h, n, pool) {
    const q = S.q.trim();
    const head = (g, k, sub, all) => `<div class="bx-head oz-head"><h3>${h.icon(GROUP_ICON[g])}${h.esc(title(h, g))}${g === 'ready' ? ` <em>${h.esc(h.t('ozReadyBy'))}</em>` : ''}</h3><small>${h.money(k)}</small>${all ? `<button type="button" class="oz-all" data-action="ozGroup" data-g="${g}">${h.esc(h.tv('ozSeeAll', {n:h.money(k)}))}${h.icon('chevron')}</button>` : ''}${sub ? `<p>${h.esc(sub)}</p>` : ''}</div>`;
    const sub = g => h.tv(GROUP_WORD[g] + 'Sub', {who:(g === 'story' && h.real ? h.real : h.who)[n]});   // the story's outfits are the character's own
    if (!pool.length) { S.order = []; return `<div class="bx-none">${h.icon('search')}<b>${h.esc(h.t('ozNone'))}</b><span>${h.esc(h.t('ozNoneSub'))}</span></div>`; }
    if (S.group === 'all') {
      const shown = [];
      const out = GROUPS.map(g=>{ const list = pool.filter(v=>v.group === g); if (!list.length) return '';
        // one full row of each group (the community's outfits: two); a search shows everything it found
        const most = q ? Infinity : S.cols * (g === 'ready' ? 2 : 1), cut = list.slice(0, most); shown.push(...cut);
        return `<section class="oz-sec oz-g-${g}" aria-label="${h.esc(title(h, g))}">${head(g, list.length, g === 'ready' && !q ? sub(g) : '', cut.length < list.length)}${grid(h, n, cut)}</section>`; }).join('');
      S.order = shown.map(v=>v.id);
      return out;
    }
    const g = S.group; let list = pool.filter(v=>v.group === g), chips = '';
    if (!list.length) { S.order = []; return `${head(g, 0, '')}<div class="bx-none">${h.icon('search')}<b>${h.esc(h.t('ozNone'))}</b><span>${h.esc(h.t('ozNoneSub'))}</span></div>`; }
    const total = list.length;
    if (g === 'story') {   // the chapters, when the list knows them
      const parts = new Map();
      for (const v of list) { const p = partOf(v.x); parts.set(p, (parts.get(p) || 0) + 1); }
      if (!parts.has(S.part)) S.part = '';
      const chip = (p, name, k) => `<button type="button" class="bx-chip${S.part === p ? ' on' : ''}" data-action="ozPart" data-p="${p}" aria-pressed="${S.part === p}"><span>${h.esc(name)}</span><small>${h.money(k)}</small></button>`;
      if (parts.size > 1) chips = `<div class="oz-parts" role="group" aria-label="${h.esc(h.t('ozStory'))}">${chip('', h.t('ozParts'), total)}${[...parts].map(([p, k])=>chip(p, partName(h, p), k)).join('')}</div>`;
      if (S.part) list = list.filter(v=>partOf(v.x) === S.part);
    }
    const cut = list.slice(0, S.shown); S.order = cut.map(v=>v.id);
    return `<section class="oz-sec oz-g-${g}" aria-label="${h.esc(title(h, g))}">${head(g, total, sub(g))}${chips}${grid(h, n, cut)}${cut.length < list.length ? h.moreBtn(h.tv('ozShowMore', {n:h.money(list.length - cut.length)}), 'ozMore') : ''}</section>`;
  }

  // ---- My wardrobe ---------------------------------------------------------------------------------------------------------
  function rows(h, n, kits, M) { return kits.map(([id])=>M.pieces.get(id) || [id, h.oe.pieceName(n, id), null]); }
  // {used, limit, coming, going}. The game's wardrobe never lists one of its 11 places (hidden), but an outfit in there counts
  function count(h, n) {
    const N = h.data(n)?.named, B = h.basket;
    if (!N) return null;
    const all = N.slots || [], had = s => s.state === 'outfit', out = B.nclear[n], ed = s => B.oedit[n].get(s.slot);
    // an outfit of the editor in an empty place is new, in a filled one it takes the old one's place: the number stays
    const made = all.filter(s=>ed(s)?.kits.length && (!had(s) || out.has(s.slot))).length, emptied = all.filter(s=>ed(s) && !ed(s).kits.length && had(s) && !out.has(s.slot)).length;
    // hid (0.9.6): used places the game never lists (its hidden place), so the bar can say why one more looks free
    return {used:all.filter(had).length, limit:N.limit || 10, coming:B.named[n].size + made, going:out.size + emptied, hid:all.filter(s=>s.hidden && had(s) && !out.has(s.slot)).length};
  }
  function mineTab(h, n, M) {
    const L = h.data(n), B = h.basket, name = h.who[n], off = h.blocked() ? 'disabled' : '';
    const extra = extraPart(h, n, L);
    if (!M.N) { S.order = []; return `<div class="oz-mine"><div class="bx-none">${h.icon('hanger')}<b>${h.esc(h.t('ozNoList'))}</b></div>${extra}</div>`; }
    const c = count(h, n), plan = h.plan(n, M.N), after = Math.max(0, Math.min(c.limit, c.used + c.coming - c.going)), order = [], room = h.cap(n, M.N) - B.named[n].size, hid = room > 0 ? null : hiddenOut(h, n, M.N), freeNote = room > 0 ? h.t('ozPickOne') : hid ? h.tv('ozInstead', {name:h.t('ozHidden')}) : h.t('ozFreeFull');
    const meter = `<div class="oz-meter${after >= c.limit ? ' full' : ''}"><b>${h.esc(h.tv('ozUsed', {n:after, max:c.limit}))}${c.hid ? `<small class="oz-hidn">${h.esc(h.tv('ozHidCount', {n:c.hid}))}</small>` : ''}</b><span class="oz-pips" aria-hidden="true">${Array.from({length:c.limit}, (_, k)=>`<i class="${k < Math.min(c.used - c.going, after) ? 'in' : k < after ? 'new' : ''}"></i>`).join('')}</span>${c.coming || c.going ? `<span class="oz-change">${h.esc([c.coming ? h.tv('ozComing', {n:c.coming}) : '', c.going ? h.tv('ozGoing', {n:c.going}) : ''].filter(Boolean).join(' · '))}</span>` : ''}</div>`;
    const btn = (cls, ic, word, action, data, dis = off) => `<button type="button" class="oz-btn ${cls}" data-action="${action}" ${data} ${dis}${cls === 'ic' ? ` title="${h.esc(word)}" aria-label="${h.esc(word)}"` : ''}>${h.icon(ic)}${cls === 'ic' ? '' : `<span>${h.esc(word)}</span>`}</button>`;
    const place = s => {
      const gone = B.nclear[n].has(s.slot), pick = s.hidden ? undefined : plan.get(s.slot), ed = B.oedit[n].get(s.slot), num = `<span class="oz-num" aria-hidden="true">${h.placeNo(M.N, s)}</span>`, sl = `data-slot="${h.esc(s.slot)}"`;
      const shell = (cls, v, tag, note, acts) => { if (v.id) order.push(v.id);
        return `<li class="bx-card oz-place ${cls}" id="oz-s-${h.esc(s.slot)}">${v.id ? `<button type="button" class="bx-hit" id="oz-h-${v.id}" data-action="ozOpen" data-id="${v.id}" aria-haspopup="dialog" aria-label="${h.esc(v.name)}"></button>` : ''}<span class="bx-pic">${v.look ? thumb(h, n, v) : ''}</span>${s.hidden ? '' : num}${tag}<b class="bx-name">${h.esc(v.name)}</b><small class="bx-note">${h.esc(note)}</small><span class="oz-place-acts">${acts}</span></li>`; };
      const was = s.state === 'outfit' ? ofPlace(h, n, M, s) : null;
      if (pick !== undefined) { const v = M.byId.get('n' + pick);   // a new outfit goes in here
        if (v) return shell('on', v, `<span class="bx-tag oz-new">${h.esc(h.t('ozNew'))}</span>`, was && gone ? h.tv('ozInstead', {name:was.name}) : pieces(h, v.count), btn('', 'undo', h.t('ozUndo'), 'ozUnpick', `data-id="${v.id}" ${gone ? sl : ''}`)); }
      if (ed) { const kits = ed.kits, look = rows(h, n, kits, M), v = {id:'', name:kits.length ? h.oe.labelName(n, ed.label) || h.t('ozOne') : h.t('ozFree'), look:kits.length ? look : null, pic:''};
        return shell('on', v, `<span class="bx-tag oz-new">${h.esc(h.t(was ? 'ozChanged' : 'ozNew'))}</span>`, kits.length ? (was ? h.tv('ozInstead', {name:was.name}) : pieces(h, kits.length)) : '', btn('', 'undo', h.t('ozUndo'), 'ozUnedit', sl)); }
      if (s.hidden) return shell(gone ? 'hid gone' : 'hid', {...was, name:h.t('ozHidden')}, `<span class="bx-tag oz-hid">${h.icon('eyeoff')}</span>`, gone ? h.t('ozOut') : h.tv('ozHiddenSub', {max:c.limit}),
        gone ? btn('', 'undo', h.t('ozUndo'), 'ozKeep', sl) : s.clear ? btn('bad', 'trash', h.t('ozRemove'), 'ozRemove', sl) : `<span class="oz-why">${h.esc(h.tv('ozWornWhy', {who:name}))}</span>`);
      if (was && gone) return shell('gone', was, '', h.t('ozOut'), btn('', 'undo', h.t('ozUndo'), 'ozKeep', sl));
      if (was) return shell(s.worn ? 'worn' : '', was, s.worn ? `<span class="bx-tag oz-worn">${h.esc(h.t('ozWornTag'))}</span>` : '', pieces(h, was.count),
        (s.clear ? btn('bad', 'trash', h.t('ozRemove'), 'ozRemove', sl) : s.worn ? `<span class="oz-why" title="${h.esc(h.tv('ozWornWhy', {who:name}))}">${h.esc(h.tv('ozWornWhy', {who:name}))}</span>` : '') + btn('ic', 'share', h.t('ozShare'), 'ozShareAt', `id="oz-sh-${h.esc(s.slot)}" data-id="${was.id}"`, ''));
      return `<li class="bx-card oz-place free" id="oz-s-${h.esc(s.slot)}"><button type="button" class="bx-hit" data-action="ozTab" data-tab="looks" aria-label="${h.esc(h.t('ozFree') + '. ' + freeNote)}"></button>${num}<span class="oz-plus">${h.icon('plus')}</span><b class="bx-name">${h.esc(h.t('ozFree'))}</b><small class="bx-note">${h.esc(freeNote)}</small>${!h.lib && (room > 0 || hid) ? `<span class="oz-place-acts">${btn('', 'plus', h.t('ozPaste'), 'ozPasteAt', `id="oz-p-${h.esc(s.slot)}" ${sl}`)}</span>` : ''}</li>`;
    };
    // in the game's order; the one it never lists last, and only while it holds an outfit
    const all = M.N.slots || [], list = [...all.filter(s=>!s.hidden), ...all.filter(s=>s.hidden && s.state === 'outfit')].map(place).join(''); S.order = [...new Set(order)];
    const undo = c.coming || c.going ? btn('', 'undo', h.t('ozUndoAll'), 'ozUndoAll', '') : '';
    // 2026-12-12 (audit): a new or changed outfit is not worn when the save loads; how to wear one, by its number here
    const news = [...new Set(all.filter(s=>!s.hidden && (plan.has(s.slot) || B.oedit[n].get(s.slot)?.kits.length)).map(s=>h.placeNo(M.N, s)))].filter(k=>k > 0).sort((a, b)=>a - b);
    const how = news.length ? `<p class="oz-how" id="oz-how" role="note">${h.icon('shirt')}<span>${h.esc(h.wearText(news))}</span></p>` : '';
    return `<div class="oz-mine"><div class="oz-mine-h">${meter}${undo}</div><ul class="bx-grid oz-grid oz-places">${list}</ul>${how}${extra}</div>`;
  }
  // our "Wear now" outfits live in places the game's wardrobe does not list; here they can be seen, taken out and undone
  function extraPart(h, n, L) {
    const B = h.basket, off = h.blocked() ? 'disabled' : '', mine = h.drops(n, L), picked = (L.items || []).filter(p=>B.presets[n].has(p.i)), M = model(h, n);
    const nameOf = p => (M.looks.find(v=>v.p === p) || {name:h.presetName(L, p)}).name;
    const row = (p, state, acts) => `<li><b>${h.esc(nameOf(p))}</b><small>${h.esc(state)}</small>${acts}</li>`;
    const act = (word, action, data) => `<button type="button" class="oz-btn" data-action="${action}" ${data} ${off}><span>${h.esc(word)}</span></button>`;
    // 2.1.8 (Trial): the outfit worn now over another character's look, with Undo (no saved outfit: a list of its own)
    const over = B.dress?.[n] ? `<section class="oz-extra oz-dress-box"><ul><li class="on oz-dress"><b>${h.esc(B.dress[n].name || h.t('ozOne'))}</b><small>${h.esc(h.dressNote?.(n) || h.tv('ozPuts', {who:h.who[n]}))}</small>${act(h.t('ozUndo'), 'ozUndress', '')}</li></ul></section>` : '';
    const lines = picked.map(p=>row(p, B.wear[n] === p.i ? h.tv('ozPuts', {who:h.who[n]}) : h.t('ozNew'), act(h.t('ozUndo'), 'ozUnwear', `data-i="${p.i}"`)))
      .concat((L.items || []).filter(p=>p.have && B.wear[n] === p.i).map(p=>row(p, h.tv('ozPuts', {who:h.who[n]}), act(h.t('ozUndo'), 'ozUnwear', `data-i="${p.i}"`))))
      .concat(mine.filter(p=>B.wear[n] !== p.i).map(p=>B.drops[n].has(p.slot) ? row(p, h.t('ozOut'), act(h.t('ozUndo'), 'ozDrop', `data-slot="${h.esc(p.slot)}" data-on="0"`)) : row(p, h.t('ozSaved'), act(h.t('ozRemove'), 'ozDrop', `data-slot="${h.esc(p.slot)}" data-on="1"`))));
    const main = h.mainRow(n) ? `<li class="${B.wearMain[n] ? 'on' : ''}"><b>${h.esc(h.tv('ozMain', {who:h.who[n]}))}</b><small>${h.esc(h.t('ozMainSub'))}</small><button type="button" class="oz-btn${B.wearMain[n] ? ' on' : ''}" data-action="ozMain" aria-pressed="${!!B.wearMain[n]}" ${off}><span>${h.esc(B.wearMain[n] ? h.t('ozUndo') : h.t('ozMainDo'))}</span></button></li>` : '';
    const no = h.lookOff(n) ? `<p class="oz-off" id="playas-off" role="status">${h.icon('info')}<span>${h.esc(h.lookOff(n))}</span></p>` : '';
    // 2026-12-12 (audit): that look stays on when the save loads. 2.1.8 (the owner: short and plain): one tip, what matters in the
    // game (a wardrobe outfit picked there can bring the own face back: Save Garage's notes), or the way out
    const tip = h.lookTip?.(n) || '';
    const keep = tip ? `<p class="oz-off oz-look-keep" id="oz-look-keep" role="note">${h.icon('info')}<span>${h.esc(tip)}</span></p>` : '';
    return over + (lines.length || main ? `<section class="oz-extra">${lines.length ? `<h3>${h.esc(h.t('ozExtra'))}</h3><p>${h.esc(h.tv('ozExtraSub', {who:h.who[n]}))}</p>` : ''}<ul>${main}${lines.join('')}</ul></section>` : '') + no + keep;
  }

  // ---- Create ---------------------------------------------------------------------------------------------------------------
  function makeTab(h, n) {
    if (h.lib) return `<div class="oz-make"><div class="bx-none">${h.icon('info')}<b>${h.esc(h.lib)}</b></div></div>`;
    return `<div class="oz-make">${h.studio(n)}</div>`;
  }

  // ---- the page ------------------------------------------------------------------------------------------------------------
  // its tabs: Create your outfit first (2.0.2, the owner: "it have to be Create your outfit and make it first"), Outfits, My wardrobe
  function bar(h, n) {
    const M = model(h, n), c = M?.N ? count(h, n) : null, plus = c ? c.coming - c.going : 0, all = M ? M.looks.length : 0;
    const tab = (id, ic, word, k) => `<button type="button" role="tab" class="oz-tab${S.tab === id ? ' on' : ''}" id="oz-tab-${id}" data-action="ozTab" data-tab="${id}" aria-selected="${S.tab === id}" aria-controls="oz-pane">${h.icon(ic)}<span>${h.esc(word)}</span>${k}</button>`;
    // 2.1.8 (the owner: "the save has to detect Vicki"): a character with another character's look is shown as that look, its
    // face (or first letters) and name, with "on Lucia" under it (h.whoFace, h.whoName, h.whoSub: app.js lookTag)
    const people = h.chars().map(w=>{ const sub = h.whoSub?.(w) || ''; return `<button type="button" class="oz-who${w === n ? ' on' : ''} ${w ? 'who-j' : 'who-l'}${sub ? ' oz-who-look' : ''}" data-action="ozWho" data-who="${w}" aria-pressed="${w === n}">${h.whoFace ? h.whoFace(w) : h.face(w)}<span>${h.esc(h.whoName ? h.whoName(w) : h.who[w])}${sub ? ` <small>${h.esc(sub)}</small>` : ''}</span></button>`; }).join('');
    return `<div class="oz-bar" id="oz-bar"><div class="oz-people" role="group" aria-label="${h.esc(h.t('whoLabel'))}">${people}</div><div class="oz-tabs" role="tablist" aria-label="${h.esc(h.t('ozName'))}">${tab('make', 'edit', h.t('ozMake'), '')}${tab('looks', 'hanger', h.t('ozName'), all ? `<small>${h.money(all)}</small>` : '')}${tab('mine', 'grid', h.t('ozMine'), c ? `<small>${c.used}/${c.limit}</small>${plus ? `<em>${plus > 0 ? '+' + plus : '−' + -plus}</em>` : ''}` : '')}</div><button type="button" class="oz-paste" id="oz-paste" data-action="ccPaste">${h.icon('plus')}<span>${h.esc(h.t('ozPaste'))}</span></button></div>`;
  }
  function inner(h) {
    const n = who(h);
    const pane = S.tab === 'make' ? makeTab(h, n) : h.gate(n, L=>L.ok === false ? `<p class="inline-error cat-state">${h.esc(h.t('catFailed'))}</p>` : S.tab === 'mine' ? mineTab(h, n, model(h, n)) : looksTab(h, n, model(h, n)));
    return `${bar(h, n)}${what(h, n)}<div class="oz-pane" id="oz-pane" role="tabpanel" aria-labelledby="oz-tab-${S.tab}">${pane}</div>`;
  }
  // 2.1.8 (the owner: users always understand what they change): one plain line under the bar, what an outfit is and what the
  // two buttons do; with another character's look on, that the look stays
  function what(h, n) {
    const w = h.what?.(n);
    return w ? `<p class="oz-what" id="oz-what" role="note">${h.icon('info')}<span>${h.esc(w.line)}${w.look ? ` <b>${h.esc(w.look)}</b>` : ''}</span></p>` : '';
  }
  function page(h) {
    if (S.forSave !== h.save()) { S.forSave = h.save(); S.id = ''; S.made = null; S.msg = null; S.code = null; S.busy = null; S.dbusy = null; S.back.clear(); }
    return `<div class="oz ${who(h) ? 'who-j' : 'who-l'}" id="oz-page">${inner(h)}</div>`;
  }
  const draw = h => { h.paint('oz-page', page(h), true); after(h); };
  // after a pick: the card, the bar and the open card; My wardrobe as a whole. The grid keeps every other card as it is
  function redraw(h, id) {
    const n = who(h), v = id && S.tab === 'looks' ? find(h, n, id) : null;
    if (v && h.find('#oz-c-' + id)) { h.paint('oz-c-' + id, card(h, n, v), true); h.paint('oz-bar', bar(h, n), true); } else draw(h);
    repop(h);
  }
  // how many cards fit in a row: the groups of "All outfits" show one full row
  function after(h) {
    const g = S.tab === 'looks' && S.group === 'all' && typeof getComputedStyle === 'function' ? h.find('#oz-list .oz-grid') : null;
    if (!g) return;
    const cols = String(getComputedStyle(g).gridTemplateColumns || '').split(' ').filter(Boolean).length;
    if (cols > 1 && cols !== S.cols) { S.cols = cols; h.paint('oz-page', inner(h)); }
  }
  // another group or tab while the page is scrolled down: its first cards come into view, the page does not jump otherwise
  const toTop = h => { const el = h.find('#oz-page'), r = el?.getBoundingClientRect?.(); if (r && r.top < 60) el.scrollIntoView?.({block:'start'}); };

  // ---- the card that pops out -----------------------------------------------------------------------------------------------
  function pop(h) {
    const n = who(h), v = S.id ? find(h, n, S.id) : null;
    if (!v) return null;
    const s = status(h, n, v), name = h.who[n], off = h.blocked() ? 'disabled' : '', at = S.order.indexOf(v.id), code = v.id === 'code';
    const pic = v.pic && h.photos ? `<div class="oz-full${hidden(v) ? ' pic-adult' : ''}">${h.picBox('o', {pic:v.pic, credit:'own'}, '', '', true)}</div>${hidden(v) ? `<button type="button" class="oz-show18" data-action="ozAdult">${h.icon('lock')}<span>${h.esc(h.t('ozShow18'))}</span></button>` : ''}` : `<div class="oz-full mos">${mosaic(h, n, v.look, 6)}</div>`;
    const x = v.x, eyebrow = code ? h.t('ozFromCode') : v.group === 'mine' ? (v.place.hidden ? h.t('ozHidden') : h.tv('ozPlace', {n:h.placeNo(h.data(n)?.named, v.place)})) : v.group === 'ready' ? `${h.t('ozReady')} · ${h.t('ozReadyBy')}` : [title(h, v.group), x?.chapter ? partName(h, partOf(x)) : ''].filter(Boolean).join(' · ');
    const tags = (v.g || v.group === 'mine' ? '' : h.trialTag(v.p?.ownTrial ? 'untried' : 'outfit', s.locked)) + (x?.ps5 ? `<span class="tag of-sg" title="${h.esc(h.t('ozTestedSub'))}">${h.esc(h.t('ozTestedBy'))}</span>` : '') + (v.p?.bodySet ? `<span class="tag">${h.esc(h.t('ozBody'))}</span>` : '');
    const state = [s.block ? ['warn', s.block.code === 'not_shown' ? 'eyeoff' : 'lock', blockLine(h, n, v, s.block)] : null, s.wears ? ['ok', 'user', h.tv('ozWears', {who:name})] : null, s.place?.hidden && !s.out && !s.ed ? ['warn', 'eyeoff', h.tv('ozHiddenSub', {max:h.data(n)?.named?.limit || 10})] : s.inList ? ['ok', 'check', h.tv('ozIn', {who:name})] : s.ed ? ['warn', 'edit', h.t(s.ed.kits.length ? 'ozChanged' : 'ozOut')] : s.out ? ['warn', 'trash', h.t('ozOut')] : s.picked ? ['new', 'check', h.tv('ozWill', {who:name, button:h.t('generate')})] : null, s.puts ? ['new', 'check', h.tv('ozWillWear', {who:name, button:h.t('generate')})] : null]
      .filter(Boolean).map(([c, ic, w])=>`<p class="oz-state ${c}" role="status">${h.icon(ic)}<span>${h.esc(w)}</span></p>`).join('');
    const act = (cls, ic, word, small, action, data = '', dis = off) => `<button type="button" class="oz-act ${cls}" data-action="${action}" ${data} ${dis}>${h.icon(ic)}<span><b>${h.esc(word)}</b>${small ? `<small>${h.esc(small)}</small>` : ''}</span></button>`;
    const id = `data-id="${v.id}"`, N = h.data(n)?.named, left = N ? h.cap(n, N) - h.basket.named[n].size : 0, acts = [], M = model(h, n);
    // 2026-12-12 (audit): an outfit that goes into a wardrobe place is not worn when the save loads; how to wear it in the game
    const planned = s.picked && N && !s.place ? [...h.plan(n, N)].find(([, k])=>k === x?.n)?.[0] : null;
    const into = s.ed?.kits.length && s.place && !s.place.hidden ? s.place : code && S.code?.done ? (N?.slots || []).find(y=>y.slot === S.code.at) : planned ? (N.slots || []).find(y=>y.slot === planned) : null;
    const num = into && N ? h.placeNo(N, into) : 0, how = num > 0 ? `<p class="oz-note oz-how" role="note">${h.icon('shirt')}<span>${h.esc(h.wearText([num]))}</span></p>` : '';
    // a pasted code: into the place that is picked here, a free one from the start when there is one
    const ask = code && !S.code.done && !h.lib ? spots(h, n, M) : [], to = ask.find(y=>y.slot === S.code.at) || null, stop = S.busy ? 'disabled' : off;
    if (code && h.lib) { /* a library save: no Add, the line below says why */ }
    else if (code && S.code.done) acts.push(act('main done', 'check', h.t('ozAdded'), h.t('ozUndo'), 'ozUnedit', `data-slot="${h.esc(S.code.at)}"`));
    else if (code && !N) acts.push(act('main', S.busy ? 'clock' : 'plus', S.busy ? h.t('ozChecking') : h.tv('ozAddTo', {who:name}), h.t('ozAddSub'), 'ozCodeAdd', '', stop));
    else if (code) acts.push(act('main', S.busy ? 'clock' : 'check', S.busy ? h.t('ozChecking') : to ? h.tv('ozApplyTo', {n:to.n}) : h.t('ozApplyAsk'), !to ? h.t('ozFull') : to.full || to.out ? h.tv('ozInstead', {name:to.full ? to.name : h.t('ozHidden')}) : h.t('ozAddSub'), 'ozCodeAdd', '', to ? stop : 'disabled'));
    else if (s.picked) acts.push(act('main done', 'check', h.t('ozAdded'), h.t('ozUndo'), 'ozPick', id));
    else if (s.canList) acts.push(act('main', 'plus', h.t('ozAdd'), left > 0 ? (left === 1 ? h.t('ozLeft1') : h.tv('ozLeft', {n:left})) : h.t('ozFull'), 'ozPick', `${id}${left > 0 ? '' : ` aria-expanded="${S.room}"`}`));
    else if (s.block && x && !s.place && h.listRow(n) && anyway(v)) acts.push(`<button type="button" class="oz-act main oz-anyway" data-action="ozAnyway" ${id}${left > 0 ? '' : ` aria-expanded="${S.room}"`} ${off}>${h.icon('plus')}<span><b>${h.esc(h.t('ozAddAnyway'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></b><small>${h.esc(h.tv('ozAnywaySub', {who:name}))}</small></span></button>`);
    else if (s.block && x && !s.place && h.listRow(n)) acts.push(act('main', 'plus', h.t('ozAdd'), blockText(h, s.block, n), 'ozPick', id, 'disabled'));   // blocked: there, but off
    else if (s.ed) acts.push(act('', 'undo', h.t('ozUndo'), h.t('ozKeepSub'), 'ozUnedit', `data-slot="${h.esc(s.place.slot)}"`));
    else if (s.place && !s.out && s.place.clear) acts.push(act('bad', 'trash', h.t('ozRemove'), h.t('ozRemoveSub'), 'ozRemove', `data-slot="${h.esc(s.place.slot)}"`));
    else if (s.out) acts.push(act('', 'undo', h.t('ozUndo'), h.t('ozKeepSub'), 'ozKeep', `data-slot="${h.esc(s.place.slot)}"`));
    if (s.puts) acts.push(act('done', 'check', h.t('ozWillOn'), h.t('ozUndo'), 'ozWear', id)); else if (s.canWear && S.dbusy === v.id) acts.push(act(s.canList || s.picked ? '' : 'main', 'clock', h.t('ozChecking'), h.tv('ozWearSub', {who:name}), 'ozWear', id, 'disabled'));
    else if (s.canWear) acts.push(act(s.canList || s.picked ? '' : 'main', 'user', h.t('ozWear'), h.tv('ozWearSub', {who:name}), 'ozWear', id));
    else if (s.block && v.p && !v.p.locked && !v.p.wearing && !h.lookOff(n)) acts.push(act(acts.length ? '' : 'main', 'user', h.t('ozWear'), h.tv('ozWearSub', {who:name}), 'ozWear', id, 'disabled'));
    // 2026-12-12 (audit): with another character's look "Wear now" is there, but off, and says why (it was hidden)
    else if (v.p && !v.p.locked && !v.p.wearing && h.wearOff?.(n)) acts.push(act(acts.length ? '' : 'main', 'user', h.t('ozWear'), h.wearOff(n), 'ozWear', id, 'disabled'));
    const made = S.made && S.made.key === n + v.id ? S.made : null, body = !!v.p?.bodySet, small = [];
    if (!v.g && !body && (v.x || v.p || v.place) && !code) small.push(act('ghost', made?.busy ? 'clock' : 'share', h.t('ozShare'), '', 'ozShare', id, made?.busy ? 'disabled' : ''));
    if (!v.g && !body && !code && h.canShow()) small.push(act('ghost', 'edit', h.t('ozEdit'), '', 'ozEdit', id));
    if (v.group === 'mine' && s.place?.clear && !s.place.hidden && !s.ed && !h.lib) small.push(act('ghost', 'plus', h.t('ozPaste'), '', 'ozPasteAt', `data-slot="${h.esc(s.place.slot)}"`));   // another outfit in this place, from a code
    const where = ask.length ? `<div class="oz-room oz-where" role="group" aria-label="${h.esc(h.t('ozApplyAsk'))}"><b>${h.esc(h.t('ozApplyAsk'))}</b><ul>${ask.map(y=>`<li><button type="button" class="${y === to ? 'on' : ''}" data-action="ozCodeTo" data-slot="${h.esc(y.slot)}" aria-pressed="${y === to}" ${stop}><span class="oz-mini">${y.v ? thumb(h, n, y.v) : h.icon('plus')}</span><span><small>${h.esc(h.tv('ozPlace', {n:y.n}))}</small><b>${h.esc(y.name)}</b></span></button></li>`).join('')}</ul></div>` : '';
    const box = made?.code ? `<div class="oz-made">${madeLines(h, made)}<label for="oz-made-code">${h.esc(h.t('ozCode'))}</label><textarea id="oz-made-code" class="mono" rows="2" readonly spellcheck="false">${h.esc(made.code)}</textarea><button type="button" class="oz-btn" data-action="ozCopy">${h.icon('check')}<span>${h.esc(h.t('ozCopyAgain'))}</span></button>${window.ShareHub?.post?.(h, {kind:'outfit', who:n, name:v.name, code:made.code}) || ''}</div>` : made?.error ? `<p class="oz-state bad" role="alert">${h.icon('alert')}<span>${h.esc(made.error)}</span></p>` : '';
    // full: which outfit makes room
    const hid = hiddenOut(h, n, N), free = S.room && (s.canList || (anyway(v) && !s.place && h.listRow(n))) && !s.picked && left <= 0 ? (N?.slots || []).filter(y=>y.hidden ? y === hid : y.clear && !h.basket.nclear[n].has(y.slot) && !h.basket.oedit[n].has(y.slot)).sort((a, b)=>(b.hidden ? 1 : 0) - (a.hidden ? 1 : 0)) : null;
    const room = free ? `<div class="oz-room"><b>${h.esc(free.length ? h.t('ozRoomAsk') : h.t('ozRoomNone'))}</b><ul>${free.map(y=>{ const w = ofPlace(h, n, M, y); return `<li><button type="button" data-action="ozSwap" data-slot="${h.esc(y.slot)}" data-id="${v.id}" ${off}><span class="oz-mini">${thumb(h, n, w)}</span><span>${h.esc(y.hidden ? h.t('ozHidden') : w.name)}</span></button></li>`; }).join('')}</ul></div>` : '';
    const out = code && S.code.done && S.code.left?.length ? `<p class="oz-state warn" role="status">${h.icon('alert')}<span>${h.esc([h.tv('ozLeftOut', {list:S.code.left.join(', ')}), ...S.code.why || []].join(' '))}</span></p>` : '';
    const msg = S.msg && S.msg.id === v.id ? `<p class="oz-state ${S.msg.kind}" role="status">${h.icon(S.msg.kind === 'ok' ? 'check' : 'alert')}<span>${h.esc(S.msg.text)}</span></p>` : '';
    const libNote = code && h.lib ? `<p class="oz-state warn" role="status">${h.icon('info')}<span>${h.esc(h.lib)}</span></p>` : '';
    const list = v.look, most = list.length > 12 && !S.every ? 10 : list.length;
    const part = y => `<li><span class="oz-pp" aria-hidden="true">${cloth(h, n, y)}</span><span>${h.esc(y[1] || h.t('ozNameless'))}</span>${window.ShareHub?.piece?.(h, n, y[0], y[1]) || ''}</li>`;   // 2.1.8 HOOK: each piece's own code, Copy all, Copy for Discord (ui/sharehub.js)
    const parts = list.length ? `<div class="oz-parts-h"><b>${h.esc(pieces(h, v.count))}</b>${window.ShareHub?.pieces?.(h, n, list) || ''}</div><ul class="oz-pieces">${list.slice(0, most).map(part).join('')}</ul>${most < list.length ? `<button type="button" class="oz-btn" data-action="ozEvery"><span>${h.esc(h.tv('ozSeeAll', {n:list.length}))}</span></button>` : ''}` : '';
    const note = (v.p?.ownTrial || v.own) && typeof v.p?.note === 'string' && v.p.note ? `<p class="oz-note">${h.esc(v.p.note)}</p>` : v.g ? `<p class="oz-note">${h.esc(h.tv('ozGameHow', {who:name, n:v.g.n}) + (v.g.note ? ' ' + v.g.note + '.' : ''))}</p>` : '';
    const offNote = v.p && !v.x && h.lookOff(n) ? `<p class="oz-note">${h.esc(h.lookOff(n))}</p>` : '';
    // 2.1.8 (Trial): "Wear now" here goes on over another character's look; it says so, with the look's name
    const over = v.p && s.dress && (s.canWear || s.over) ? `<p class="oz-note oz-dress-note" role="note">${h.icon('flask')}<span>${h.esc(h.dressNote(n))}</span></p>` : '';
    return {id:v.id, label:v.name, cls:`oz-pop ${n ? 'who-j' : 'who-l'}${v.pic && h.photos ? ' tall' : ''}`, pic, prev:at > 0 ? S.order[at - 1] : '', next:at >= 0 && at < S.order.length - 1 ? S.order[at + 1] : '',
      body:`<p class="oz-eyebrow">${h.whoFace ? h.whoFace(n) : h.face(n)}<span>${h.esc(eyebrow)}</span></p><h3>${h.esc(v.name)}</h3>${v.sub || mission(v) ? `<p class="oz-sub">${h.esc([first(v.sub), mission(v)].filter(Boolean).join(' · '))}</p>` : ''}${tags ? `<div class="oz-tags">${tags}</div>` : ''}${note}${libNote}${state}${how}${where}${acts.join('') ? `<div class="oz-acts">${acts.join('')}</div>` : ''}${over}${room}${msg}${out}${small.length ? `<div class="oz-acts small">${small.join('')}</div>` : ''}${box}${offNote}${lines(h, n, v)}${parts}`};
  }
  // the list is full, but only because the outfit the game hides counts too: that outfit, when it can make room for a new one
  function hiddenOut(h, n, N) {
    const B = h.basket, y = (N?.slots || []).find(s=>s.hidden && s.state === 'outfit' && s.clear && !B.nclear[n].has(s.slot) && !B.oedit[n].has(s.slot)), plan = N && h.plan(n, N);
    return y && (N.slots || []).some(s=>!s.hidden && !B.oedit[n].has(s.slot) && !plan.has(s.slot) && (s.state !== 'outfit' || B.nclear[n].has(s.slot))) ? y : null;
  }
  // where a pasted outfit can go: the free places first, then the filled ones (it takes their place). Not the one worn now, not the
  // one the game hides, not one a new outfit of the list goes into, and no empty one while the list is full
  function spots(h, n, M) {
    const N = h.data(n)?.named, B = h.basket;
    if (!N || !M) return [];
    const taken = h.plan(n, N), room = h.cap(n, N) - B.named[n].size > 0, hid = room ? null : hiddenOut(h, n, N), out = [];
    for (const s of N.slots || []) {
      const saved = s.state === 'outfit', ed = B.oedit[n].get(s.slot), mine = !!ed?.kits.length, gone = B.nclear[n].has(s.slot);
      if (s.hidden || s.worn || taken.has(s.slot) || (saved && !s.clear) || (!mine && (gone || !saved) && !room && !hid)) continue;
      const full = mine || (saved && !gone && !ed), v = mine ? {look:rows(h, n, ed.kits, M), pic:''} : full ? ofPlace(h, n, M, s) : null, out_ = !full && !room && !(saved && ed) ? hid.slot : '';
      out.push({slot:s.slot, n:h.placeNo(N, s), full, v, out:out_, name:mine ? h.oe.labelName(n, ed.label) || h.t('ozOne') : full ? v.name : h.t('ozFree')});
    }
    return out.sort((a, b)=>a.full - b.full || a.n - b.n);
  }
  // what is special about an outfit of the story: clothes that come along, clothes from the story it needs, what is left out
  function lines(h, n, v) {
    const x = v.x;
    if (!x) return '';
    const name = h.who[n], need = k => (x.need || []).filter(([, why])=>(why === 'story') === k).map(([y])=>y).join(', '), out = [];
    if (x.add) out.push(x.have ? ['alert', h.tv('ofLacks', {n:x.add, who:name})] : ['plus', h.tv(x.add === 1 ? 'ofComes1' : 'ofComes', {n:x.add, who:name})]);
    if (need(true)) out.push(['alert', h.tv('ofNeedStory', {list:need(true)})]);
    if (need(false)) out.push(['alert', h.tv('ofNeedFirst', {list:need(false)})]);
    if (x.out?.length) out.push(['info', h.tv('ofWithout', {list:x.out.join(', '), who:name})]);
    if (x.mask) out.push(['info', h.t('ofMask')]);
    if (x.untested) out.push(['info', h.t('ofUntested')]);
    return out.length ? `<ul class="oz-lines">${out.map(([ic, text])=>`<li class="${ic}">${h.icon(ic)}<span>${h.esc(text)}</span></li>`).join('')}</ul>` : '';
  }
  const repop = h => { if (window.PopCard?.by() === api) window.PopCard.draw(h); };
  const show = (h, id, el) => { S.id = id; S.room = false; S.every = false; S.msg = null; window.PopCard?.open(api, h, el); };
  const go = (id, h) => { S.id = id; S.room = false; S.every = false; S.msg = null; };
  const closed = () => { if (S.id === 'code') { S.code = null; S.busy = null; } S.id = ''; S.room = false; S.msg = null; };   // busy: an Apply still out ends here, its late answer adds nothing and says nothing

  // ---- share codes ---------------------------------------------------------------------------------------------------------
  const errText = (h, e) => h.codeError(String(e?.code || 'request_failed').slice(0, 60));
  async function share(h, v) {
    const n = who(h), key = n + v.id, save = h.save(), look = !!(v.x || v.p && !v.place);
    if (S.made?.key === key && S.made.busy) return;
    S.made = {key, busy:true}; repop(h);
    let m;
    try {   // an outfit of our lists, or what is in this place of the save
      const r = look ? await h.ask('share_look_code', {who:WHO_KEY[n], look:v.x ? 'n' + v.x.n : 'p' + v.p.i}) : await h.ask('share_outfit_code', {slot:h.selected(), who:WHO_KEY[n], outfit:v.place.slot});
      m = typeof r?.code === 'string' && r.code ? {key, code:r.code, ...(look ? {} : {n, slot:v.place.slot, no:Array.isArray(r.mayRefuse) ? r.mayRefuse : []})} : {key, error:errText(h, {code:'share_unsupported'})};
    } catch (e) { m = {key, error:errText(h, e)}; }
    if (h.save() !== save || S.made?.key !== key) return;   // another save, or another outfit's code was asked for meanwhile
    S.made = m;
    repop(h);
    // the small window with one car's code (ui/share.js, 2026-12-12) is open by now: it shows that car's code, so this one is
    // not copied over it and says nothing (review 2026-12-12); it stays on this outfit's card, with its Copy code
    if (m.code && !window.ShareCodes?.opened?.()) await copy(h, m);
  }
  // the code of a place is made from the save (Share codes, review 2026-12-11): a change of that place picked here is not in it
  // (old), and the engine names the pieces for which some saves refuse it (mayRefuse). The card and the message say so, as the
  // Share codes tab does
  const madeOld = (h, m) => m?.slot != null && !!h.waits?.(m.n, m.slot);
  const madeSome = (h, m) => m?.no?.length ? h.tv('shcMayRefuse', {list:[...new Set(m.no.map(x=>x?.name || h.tv('shcPieceUnknown', {id:String(x?.item || '?')})))].join(', ')}) : '';
  const madeLines = (h, m) => [madeOld(h, m) ? h.t('shcOldCode') : '', madeSome(h, m)].filter(Boolean).map(x=>`<p class="oz-state warn" role="status">${h.icon('alert')}<span>${h.esc(x)}</span></p>`).join('');
  async function copy(h, m) { try { await h.copy(m.code); h.toast(h.t(madeOld(h, m) ? 'shcCopiedOld' : madeSome(h, m) ? 'shcCopiedSome' : 'shcCopied')); } catch { h.toast(h.t('shcCopyFail'), 'error'); } }
  // a pasted outfit code (ui/community.js read it): the same card, with Add
  // false: this save has no outfits to put it to. still: whether the paste card that asked is open yet
  async function openCode(h, r, at = '', still = () => true) {
    const n = r.nth === 1 || r.who === 'jason' ? 1 : 0;
    if (!h.chars().includes(n)) return false;
    if (n !== who(h)) at = '';   // a code for the other character: both have places with the same ids, the picked one was not theirs
    h.setWho(n);
    if (!model(h, n)) { await h.load(); if (!still()) return true; if (!model(h, n)) return false; }   // the other character's outfits were not read yet
    const look = (r.kits || []).filter(k=>k && HEX8.test(String(k.item))).map(k=>[String(k.item), k.name ? String(k.name) : null, null]), M = model(h, n);
    const ids = look.map(x=>x[0]).sort().join(), same = M?.looks.find(v=>v.look.length === look.length && v.look.map(y=>y[0]).sort().join() === ids);
    S.code = {r, n, done:false, left:[], v:{id:'code', x:null, p:null, g:null, name:same?.name || r.labelName && r.label !== GENERIC && String(r.labelName) || titleOf(look) || h.t('ozOne'), sub:'', look:look.map(x=>M?.pieces.get(x[0]) || x), pic:same?.pic || '', blur:same?.blur || false, own:false, group:'mine', count:look.length, words:''}};
    const all = spots(h, n, M); S.code.at = (all.find(x=>x.slot === at) || all.find(x=>!x.full))?.slot || '';
    draw(h); show(h, 'code', null);
    return true;
  }
  // what the Outfit editor writes when a place allows costume pieces (engine/sgx/outfiteditor.py ALLOWED_CODES): no refusal then
  const ALLOWED = ['unwritten_garment', 'untested_state'];
  // into the picked place of the wardrobe. The engine fits the code to that place (/api/share_apply, engine/lookcodes.py: the
  // Outfit editor's own check, costume pieces too, a piece this save cannot wear stays out and is named); nothing is written,
  // it goes in with Prepare changes. The name a code carries is the sharer's: one this save does not use becomes "Outfit"
  async function addCode(h) {
    const c = S.code, n = c?.n, name = h.who[n], key = WHO_KEY[n], B = h.basket;
    if (!c?.r?.code || S.busy || h.lib) return;
    const say = (kind, text) => { S.busy = null; S.msg = {id:'code', kind, text}; redraw(h, ''); };
    const run = S.busy = {}, save = h.save(); S.msg = null; repop(h);
    await h.oe.load();
    if (S.busy !== run) return;
    const a = h.oe.state(), me = a?.data?.characters?.[n];
    if (!a || a.loading || h.save() !== save || a.for !== h.selected()) return say('bad', h.t('shcWait'));
    if (a.error || !me || me.problem) return say('bad', h.tv('shcOeRead', {who:name}));
    // the picked place; in a save without the list, the first empty one. Never the one worn now, never the one the game hides
    const N = h.data(n)?.named, at = N ? spots(h, n, model(h, n)).find(x=>x.slot === c.at)?.slot : null;
    const spot = at && spots(h, n, model(h, n)).find(x=>x.slot === at) || null;
    const s = (me.slots || []).find(x=>x.slot !== me.current?.slot && x.listed !== false && HEX8.test(String(x.slot)) && (N ? x.slot === at : !B.oedit[n].has(x.slot) && !(x.kits || []).length)), was = s && B.oedit[n].get(s.slot);
    if (!s) return say('bad', h.tv('ozCodeFull', {who:name}));
    const word = k => h.t('ostWhy_' + k) ? h.tv('ostWhy_' + k, {who:name}) : String(k).replace(/_/g, ' '), no = why => say('bad', h.tv('shcOeNo', {why:why.length ? [...new Set(why.map(word))].join(' ').slice(0, 400) : '?'}));
    try {
      const r = await h.ask('share_apply', {slot:h.selected(), who:key, outfit:s.slot, text:c.r.code});
      if (S.busy !== run) return;
      if (h.save() !== save || h.oe.state() !== a || h.blocked()) return say('bad', h.t('shcWait'));
      const T = r?.kind === 'outfit' && !r.other ? r.target : null, kits = (Array.isArray(T?.kits) ? T.kits : []).map(k=>Array.isArray(k) ? [String(k[0]), String(k[1])] : []), bad = (Array.isArray(r?.problems) ? r.problems : ['?']).filter(x=>!(T?.allow && ALLOWED.includes(x))), left = Array.isArray(r?.left) ? r.left : [];
      if (bad.length || !kits.length) return no(bad.length ? bad : left.map(x=>x.why || '?'));
      if (!kits.every(k=>HEX8.test(k[0]) && HEX8.test(k[1])) || !HEX8.test(String(T.label))) return say('bad', errText(h, {code:'share_bad_code'}));
      const next = {kits, label:String(T.label), ...(Number.isInteger(T.flag) && T.flag > 0 ? {flag:T.flag} : {}), ...(T.allow ? {allow:true} : {})};
      const twin = [...B.oedit[n]].find(([, x])=>x.label === next.label && x.kits.length === kits.length && x.kits.every((k, i)=>k[0] === kits[i][0] && k[1] === kits[i][1]));
      c.left = left.map(x=>String(x.name || h.t('ozNameless'))); c.why = [...new Set(left.map(x=>x.why).filter(Boolean).map(word))].slice(0, 3);
      if (twin) { c.at = twin[0]; c.done = true; return say('ok', h.t('shcOeSame')); }
      const had = {was:h.snap(n, s.slot)};
      if (B.oedit[n].get(s.slot) !== was || h.fill(n, s.slot)) return say('bad', h.t('shcOeMoved'));   // changed meanwhile, or an outfit picked here needs the place; one ticked Remove is filled again instead
      if (spot?.out && !h.clear(n, spot.out, true)) B.out[n].set(s.slot, spot.out);   // it comes back with the Undo of this outfit, wherever that is pressed
      h.oe.set(n, s, next); had.set = B.oedit[n].get(s.slot) || null; keepBack(n + s.slot, had); c.at = s.slot; c.done = true; h.done();
      say('ok', h.tv('ozWill', {who:name, button:h.t('generate')}));
    } catch (e) { if (S.busy === run) no([e?.detail || e?.code || e]); }
  }

  // Undo of a place the editor or a code changed: what was there before that code comes back (an earlier change, the Remove
  // tick, the hidden outfit that made room). A change made in Create since then goes as a whole: the place is as in the save,
  // or ticked Remove again when the user had done that (cut). When the list would hold too many outfits nothing changes: the reason
  const keepBack = (key, x) => { const list = S.back.get(key) || []; list.push(x); S.back.set(key, list); };
  function giveBack(h, n, slot) {
    const B = h.basket, list = S.back.get(n + slot) || [], x = list.at(-1), same = !!x && x.set === (B.oedit[n].get(slot) || null);
    if (h.back(n, slot, same ? x.was : {ed:null, gone:B.cut[n].get(slot) === true, out:''})) return h.t('ozKeepNo');
    if (same) list.pop(); else S.back.delete(n + slot);
    return '';
  }

  // 2.1.8 (Trial): "Wear now" over another character's look. The engine checks the outfit first (the button says so meanwhile); a
  // refusal is said on the card with what to do; a second press takes it out again. An answer for another save adds nothing
  async function wearOver(h, n, v) {
    if (S.dbusy) return;
    const B = h.basket, id = v.id, save = h.save();
    if (B.dress?.[n]?.preset === v.p.i) { await h.wearOver(n, null); h.done(); redraw(h, ''); return; }
    if (blockOf(v)) { h.toast(blockText(h, blockOf(v), n), 'error'); return; }
    S.dbusy = id; S.msg = null; redraw(h, id);
    const r = await h.wearOver(n, {preset:v.p.i, name:v.name});
    S.dbusy = null;
    if (h.save() !== save) return;
    if (!r.ok) S.msg = {id, kind:'bad', text:r.why};
    S.pop = r.ok ? id : ''; h.done(); redraw(h, r.ok ? '' : id); S.pop = '';   // on: the whole list (the outfit it replaced is off again)
  }

  // ---- clicks --------------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    if (!name || !/^oz[A-Z]/.test(name)) return false;
    const d = el.dataset, n = who(h), B = h.basket, id = String(d.id || ''), popOpen = window.PopCard?.by() === api;
    const picked = why => { h.done(); if (why) h.toast(why, 'error'); };
    switch (name) {
      // another tab: a code still read in Create adds nothing when its answer comes, and Prepare does not wait for it (third review, N4)
      case 'ozTab': S.tab = ['looks', 'mine', 'make'].includes(d.tab) ? d.tab : 'looks'; S.shown = PAGE; if (S.tab === 'make') h.render(); else { window.OutfitStudio?.leave?.(); draw(h); } toTop(h); return true;
      case 'ozWho': h.setWho(Number(d.who) === 1 ? 1 : 0); S.shown = PAGE; S.part = ''; if (S.tab === 'make') h.render(); else draw(h); h.load(); return true;
      case 'ozGroup': S.group = GROUPS.includes(d.g) ? d.g : 'all'; S.part = ''; S.shown = PAGE; draw(h); toTop(h); return true;
      case 'ozPart': S.part = String(d.p || ''); S.shown = PAGE; draw(h); return true;
      case 'ozMore': S.shown += PAGE; draw(h); return true;
      case 'ozTested': S.tested = !S.tested; S.shown = PAGE; draw(h); return true;
      case 'ozAdult': S.adult = !S.adult; redraw(h, ''); return true;
      case 'ozOpen': show(h, id, el); return true;
      case 'ozEvery': S.every = true; window.PopCard?.draw(h); return true;
      case 'ozPick': {
        const v = find(h, n, id); if (!v?.x || h.blocked()) return true;
        const on = !B.named[n].has(v.x.n);
        if (on && blockOf(v)) { h.toast(blockText(h, blockOf(v), n), 'error'); return true; }   // blocked: never added (a click the page does not offer)
        if (h.pick(n, v.x.n, on) === 'full') {   // no place left: its card asks which outfit makes room
          if (popOpen) { S.room = !S.room; window.PopCard.draw(h); } else { show(h, id, el); S.room = true; window.PopCard?.draw(h); }
          return true;
        }
        S.room = false; S.pop = on ? id : ''; picked(); redraw(h, id); S.pop = ''; return true;
      }
      case 'ozAnyway': {   // 2026-12-12 (Trial): a blocked outfit with blocked.allow, by the user's own click. Its Undo is ozPick's
        const v = find(h, n, id); if (!v?.x || h.blocked()) return true;
        if (!anyway(v)) { const b = blockOf(v); if (b) h.toast(blockText(h, b, n), 'error'); return true; }
        if (B.named[n].has(v.x.n)) return true;
        if (h.pick(n, v.x.n, true, true) === 'full') {   // no place left: its card asks which outfit makes room, as for Add
          if (popOpen) { S.room = !S.room; window.PopCard.draw(h); } else { show(h, id, el); S.room = true; window.PopCard?.draw(h); }
          return true;
        }
        S.room = false; S.pop = id; picked(); redraw(h, id); S.pop = ''; return true;
      }
      case 'ozSwap': { const v = find(h, n, id); if (!v?.x || h.blocked()) return true;
        if (blockOf(v) && !anyway(v)) { h.toast(blockText(h, blockOf(v), n), 'error'); return true; }
        S.room = false; S.pop = h.swap(n, v.x.n, d.slot, anyway(v)) ? '' : id;   // it could not go in: the old one stays
        picked(S.pop ? '' : h.t('ozRoomNone')); redraw(h, id); S.pop = ''; return true; }
      case 'ozUnpick': { const v = find(h, n, id); if (v?.x && !h.blocked()) { h.pick(n, v.x.n, false); if (d.slot) h.clear(n, d.slot, false); picked(); } redraw(h, ''); return true; }
      case 'ozRemove': case 'ozKeep': picked(h.clear(n, d.slot, name === 'ozRemove') === 'full' ? h.t('ozKeepNo') : ''); redraw(h, popOpen ? S.id : ''); return true;
      case 'ozUnedit': if (!h.blocked()) { const no = giveBack(h, n, d.slot); if (!no && S.code?.at === d.slot) { S.code.done = false; S.code.left = []; S.msg = null; } picked(no); } redraw(h, ''); return true;
      case 'ozUndoAll': if (!h.blocked()) { for (const k of ['named', 'nclear', 'swap', 'out', 'cut']) B[k][n].clear(); for (const s of h.data(n)?.named?.slots || []) { B.oedit[n].delete(s.slot); S.back.delete(n + s.slot); } window.OutfitStudio?.forget?.(n); picked(); } redraw(h, ''); return true;
      case 'ozWear': { const v = find(h, n, id); if (!v?.p || h.blocked()) return true;
        if (h.dressOn?.(n) || B.dress?.[n]?.preset === v.p.i) { void wearOver(h, n, v); return true; }   // 2.1.8 (Trial): over another character's look
        if (B.wear[n] !== v.p.i && blockOf(v)) { h.toast(blockText(h, blockOf(v), n), 'error'); return true; }   // blocked: never worn; taking it off again stays possible
        const r = h.wear(n, v.p.i, B.wear[n] !== v.p.i); S.pop = r.why ? '' : id; picked(r.why || ''); if (r.made) h.toast(h.tv('ozMadeRoom', {old:r.made})); redraw(h, id); S.pop = ''; return true; }
      case 'ozUnwear': if (!h.blocked()) { h.wear(n, Number(d.i), false); picked(); } redraw(h, ''); return true;
      case 'ozUndress': if (!h.blocked()) void h.wearOver(n, null).then(()=>{ picked(); redraw(h, ''); }); return true;   // 2.1.8 (Trial)
      case 'ozDrop': picked(h.drop(n, d.slot, d.on === '1')); redraw(h, ''); return true;
      case 'ozMain': h.main(n, !B.wearMain[n]); picked(); redraw(h, ''); return true;
      case 'ozShare': { const v = find(h, n, id); if (v) void share(h, v); return true; }
      case 'ozShareAt': { const v = find(h, n, id); if (v) { show(h, id, el); void share(h, v); } return true; }
      case 'ozCopy': if (S.made?.code) void copy(h, S.made); return true;
      case 'ozCodeAdd': void addCode(h); return true;
      case 'ozCodeTo': if (S.code && !S.busy) { S.code.at = String(d.slot || ''); S.msg = null; repop(h); } return true;
      case 'ozPasteAt': closed(); window.CommunityCars?.openPaste(h, el, String(d.slot || '')); return true;   // paste a code for this place
      case 'ozEdit': { const v = find(h, n, id); if (!v) return true;
        const look = v.place ? 's' + v.place.slot : v.x ? 'n' + v.x.n : 'p' + v.p.i;
        window.PopCard?.close(h); S.tab = 'make'; h.showIn(n, look); h.render(); toTop(h); return true; }
      default: return false;
    }
  }
  // typing in the search: only the list and the counts are drawn, the box is never drawn again (Asian keyboards)
  function input(el, h) {
    if (el?.id !== 'oz-q') return false;
    S.q = String(el.value || '').slice(0, 60); S.shown = PAGE;
    const n = who(h), M = model(h, n);
    if (!M) return true;
    const pool = poolOf(h, M);
    h.paint('oz-side', sidePart(h, M, pool), true); h.paint('oz-list', listPart(h, n, pool));
    return true;
  }
  // from other pages: a character's outfits, or one place of the wardrobe (the Share codes page, the Outfit studio)
  function goTo(h, n, slot = '') { h.setWho(n === 1 ? 1 : 0); S.tab = slot ? 'mine' : 'looks'; S.group = 'all'; S.q = ''; S.id = slot && h.data(n) ? 's' + slot : ''; return S.id; }
  function goMake() { S.tab = 'make'; S.id = ''; }   // Create, where a piece's number waits in the code box
  // ---- for the Share codes tab (ui/share.js): an outfit added there goes in by the same rules and with the same Undo ---------
  // the first free place: '' when there is none without taking an outfit out, undefined while the list is not read
  const freeSpot = (h, n) => { const M = model(h, n); return M?.N ? spots(h, n, M).find(x=>!x.full && !x.out)?.slot || '' : undefined; };
  function put(h, n, s, next) {   // 'full': an outfit picked here needs the place
    const B = h.basket, had = {was:h.snap(n, s.slot)};
    if (h.fill(n, s.slot)) return 'full';
    h.oe.set(n, s, next); had.set = B.oedit[n].get(s.slot) || null; keepBack(n + s.slot, had); h.done(); return '';
  }

  const api = Object.freeze({page, after, action, input, reset, pop, go, closed, openCode, goTo, goMake, show, titleOf, freeSpot, put, _state:S, _model:model});
  window.OutfitsPage = api;
})();
