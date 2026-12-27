'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-22 Character Studio (Trial; the owner: "put them all together in one tab", "categories so organized ... people know exactly
// how to navigate", "one search bar: search and equip anything"). ONE tab in place of Look builder, Create your outfit, Clothes, Outfits
// and NPC clothes. It is only a frame: on top who (Lucia / Jason), one search bar (a code goes on, words search), Undo, Redo, Share and
// the doors to Body sliders and Character Swap; on the left the Look builder's figure with its boxes (ui/look-builder.js, always there,
// so the figure never loads again when the category changes); on the right the categories in four groups (Start, Head, Body, Extras),
// the kinds of the open one and its cards. ONE TRUTH: the cards are the old pages' own parts, hosted as they are (the Look builder's
// shelf, the Outfits page with Create your outfit, the Clothes page, NPC clothes, the tattoo list of the save, the parts of other
// characters). This file keeps no picks and writes nothing: where the studio is, it reads from the pages' own state (app.js edCat, the
// Look builder's slot, the Outfits page's tab). Every old way into one of those pages (Review "Show me", a pasted code, Hair and
// Tattoos, "go to the outfit page" ...) lands in the studio by itself, because the pages keep their category ids.
//   window.Studio = {pane(h, o) -> html, paint(h) -> bool, after(root, h), action(name, el, h) -> bool, input(el, h) -> bool, door(h), oldBar(h), catOf(slot), _state}
//   o: {lb: the Look builder's section, page: the hosted page's section or '', info: {has:Set of category ids, count:{id:n}}}
//   h: app.js csHost() (esc, icon, t, tv, face, who, trial, blocked, render, part, cat, setCat, go, menu, lbh, oz, ozHost, body, parts, nw,
//      clothes, setWho, paste, old, info)
(() => {
  const WHO_KEY = ['lucia', 'jason'];
  // the groups: Start, then the Look builder's own sections with its very words (lbxSec_*, ui/look-builder.locales.js); the categories in them.
  // A slot of the Look builder goes to its category by what it is (clothes by their shop category and kind, the rest by its key or kind,
  // last by its section); only a slot of a kind nobody knows goes to More, so nothing is ever lost
  const GROUPS = [['start', ['outfits', 'shop', 'people']], ['head', ['face', 'eyes', 'hair', 'hats', 'glasses', 'ears']], ['body', ['tops', 'under', 'bottoms', 'shoes']], ['hands', ['jewel', 'nails']],
    ['gear', ['gear']], ['skin', ['tattoos', 'skin']], ['bodies', ['monsters', 'more']]];
  const ICON = {outfits:'hanger', shop:'shirt', people:'users', face:'user', eyes:'eye', hair:'sparkle', hats:'cap', glasses:'glasses', ears:'headphones', tops:'shirt', under:'shirt', bottoms:'trousers', shoes:'shoe', jewel:'gem', nails:'glove',
    gear:'shield', tattoos:'edit', skin:'user', monsters:'sparkle', more:'grid'};
  // 2026-12-23 (the owner: "when I click face ... I'm seeing only the eyes colors ... Faces have to be faces, no? ... We put the masks in faces"): Face opens on
  // the people's faces (only the face goes on), then masks, make-up, teeth (FACE_FIRST); Characters stays the whole person.
  // The same day ("for the face, name them eyes"): the eye colours have their own category, Eyes, right under Face
  const BY_KEY = {face:'people', faces:'face', eyes:'eyes', hair:'hair', haircolour:'hair', beard:'hair', brows:'hair', lashes:'hair', monster:'monsters', tattoos:'tattoos', skin:'skin', nails:'nails'};   // (2026-12-23 COSFIG: Long nails in Gloves and nails)
  const BY_COS = {teeth:'face', makeup:'face', piercings:'ears', nails:'nails', toenails:'nails'};   // (FRAME-5: piercings beside the earrings, their box)
  const BY_SUB = {earrings:'ears', earbuds:'ears', headphones:'ears'};
  const FACE_FIRST = ['slot:faces', 'slot:w:masks:', 'slot:cos:makeup', 'slot:lpmakeup', 'slot:cos:teeth'];
  const BY_CAT = {hats:'hats', masks:'face', headwear:'hats', glasses:'glasses', headphones:'ears', tops:'tops', jackets:'tops', full:'tops', onepiece:'tops', outerwear:'tops', under:'under', underwear:'under', bottoms:'bottoms',   // (2026-12-24 FRAME-5: Underwear & swim, a row of its own)
   
    shoes:'shoes', socks:'shoes', gloves:'nails', jewellery:'jewel', nails:'nails', gear:'gear', bags:'gear', armour:'gear'};
  const BY_SEC = {head:'face', body:'tops', hands:'jewel', gear:'gear', skin:'tattoos', bodies:'monsters', npc:'people', headgear:'hats', tops:'tops', legs:'bottoms'};
  const PAGES = {outfits:'outfits', clothing:'shop', npcclothes:'people', characters:'people'};
  // (2026-12-23 SHARE, S1: XO2 and every newer number too, and a code behind ` * > ( in a chat message)
  const CODE = /(?:^|[\s,;:`*>(\[])(?:XO\d{1,3}|SG\d{1,3}|AX[A-Z]{2,8}\d{1,3})\s?-|\b0x[0-9a-f]{6,16}\b|\b[0-9a-f]{8}(?:[0-9a-f]{8})?\b|six\.mics\.dev/i;
  // 2026-12-24 (tried in 2.3.1 with every kind of code: XONPC1, XOFIT1, XOBODY1, XOCAR1 in the bar said "nothing found"): any code of ours is one too
  // 2026-12-26 a mod menu writes a piece as a plain number (1705998352, -590560844): one or more of them and nothing else are codes; no search word is a number of 6 digits
  const NUMBERS = /^\s*-?\d{6,10}(?:[\s,;]+-?\d{6,10})*\s*$/;
  const isCode = v => CODE.test(v) || NUMBERS.test(v) || !!window.XOCodes?.any?.(v);
  const S = {q:'', paste:false, more:false, host:'', hostSlot:'', slot:null, slotCat:new Map(), keyed:false, h:null, pk:'all', pc:{}};
  const LB = () => window.LookBuilder || null, L = () => window.LookBuilder?._state || null;
  const safe = k => String(k).replace(/[^a-z0-9_-]/gi, '-');
  const word = (h, ...keys) => { for (const k of keys) { const v = h.t(k); if (typeof v === 'string' && v) return v; } return keys.at(-1); };
  const groupName = (h, g) => g === 'start' ? h.t('csG_start') : word(h, 'lbxSec_' + g, 'csG_' + g);

  function catOf(s) {
    if (!s) return '';
    if (s.sec === 'npc') return 'people';
    if (s.kind === 'cos') return BY_COS[s.ck] || BY_SEC[s.sec] || 'more';
    if (s.kind === 'tat') return 'tattoos';
    if (s.kind === 'wear') return BY_SUB[String(s.key).split(':')[2]] || BY_CAT[s.cat] || BY_SEC[s.sec] || 'more';
    return BY_KEY[s.key] || (s.kind === 'eyes' ? 'eyes' : s.kind === 'tone' ? 'hair' : '') || BY_SEC[s.sec] || 'more';
  }
  // 2026-12-23 FRAME (plan part 4, Characters: Everyone, Story people, Police, Gangs, Beach, Face only). The people of the Look builder's
  // faces slot (it sits in Characters here), sorted by what our data says of them: the kind of the look (story), its body (a face only), the
  // game's own names of the people (police, gangs, beach). One nobody can place is under Everyone only. A look nobody proved (no game
  // picture, no face check, nobody saw it work) is not among them: it stands in the last chip, Not checked yet, as in Character Swap's closed tab
  const PK = [['all', ()=>true], ['story', l=>l.kind === 'story'], ['police', l=>/police|\bcops?\b|swat|deputy|sheriff|trooper/i.test(said(l))],
    ['gangs', l=>/gang|cartel|mafia|\bthugs?\b|\bvagos?\b|ballas|cholo/i.test(said(l))], ['beach', l=>/beach|swim|bikini|lifeguard|surf/i.test(said(l))], ['face', l=>l.body === false], ['raw', l=>!proven(l)]];
  const said = l => `${l.name || ''} ${l.aka || ''} ${String(l.id || '').replace(/_/g, ' ')}`;
  const proven = l => !(l.sure === '' && !l.seen);
  // the Look builder asks this for the cards of its two slots of people (Characters, Faces; a hook in its slot list): only in the studio, never on the old
  // pages. Each has its own count (2026-12-23), the kind chosen counts for both; one that is empty here shows Everyone
  const pkOf = c => c[S.pk] ? S.pk : 'all';
  function people(s, list, n) {
    const h = S.h; if (!h || !['face', 'faces'].includes(s?.key) || h.isOld?.() || !Array.isArray(list)) return null;
    // 2026-12-23 (the owner: "we don't have faces and heads ... put everything"): Faces & heads shows every head, the checked ones first, the others after
    // them with a "?"; in Characters the ones nobody checked are the last chip, closed until it is pressed
    const all = s.key === 'faces', base = list.filter(proven), raw = list.filter(l=>!proven(l)), of = f => (all ? [...base, ...raw] : base).filter(f);
    const count = Object.fromEntries(PK.filter(([k])=>s.key === 'face' || k !== 'face').map(([k, f])=>[k, k === 'raw' ? raw.length : of(f).length]));
    S.pc[s.key] = {n, count};
    if (pkOf(count) === 'raw') return raw;
    const q = String(L()?.q || '').trim();   // (a search looks among all of them)
    return of(q ? PK[0][1] : PK.find(x=>x[0] === pkOf(count))[1]);
  }
  const pkRow = (h, n, key) => { const c = S.pc[key]?.n === n ? S.pc[key].count : null; if (!c) return ''; const at = pkOf(c);
    return `<div class="sto-kinds sto-pk" role="group" aria-label="${h.esc(h.t('csPeopleKinds'))}">` + PK.filter(([k])=>c[k] > 0).map(([k])=>`<button type="button" class="sto-kind${at === k ? ' on' : ''}" id="cs-pk-${k}" data-action="csPk" data-pk="${k}" aria-pressed="${at === k}"><span>${h.esc(h.t('csP_' + k))}</span><small>${c[k]}</small></button>`).join('') + '</div>'; };
  const slotList = h => { try { return typeof window.LookBuilderSlots === 'function' ? window.LookBuilderSlots(h.lbh()) || [] : []; } catch { return []; } };
  // the categories with their kinds: Map(category -> [{key, label, n, act, data, slot}]), in the order they show
  function model(h, info) {
    const e = h.esc, by = new Map(), add = (cat, k) => { if (!by.has(cat)) by.set(cat, []); by.get(cat).push(k); }, has = id => info.has.has(id);
    S.slotCat = new Map();
    if (has('outfits')) for (const [tab, word] of [['looks', 'csK_ready'], ['mine', 'csK_mine'], ['make', 'csK_make']]) add('outfits', {key:'oz:' + tab, label:h.t(word), act:'csOz', data:`data-tab="${tab}"`});
    add('outfits', {key:'lb:lkbMine', label:h.t('csK_looks'), act:'csLb', data:'data-lb="lkbMine"'});
    if (has('clothing')) add('shop', {key:'page:clothing', label:h.t('csC_shop'), act:'csCat', data:'data-to="clothing"', n:info.count.clothing || 0});
    for (const s of slotList(h)) { const cat = catOf(s); S.slotCat.set(s.key, cat); add(cat, {key:'slot:' + s.key, label:s.label, n:s.n || 0, act:'csSlot', data:`data-slot="${e(s.key)}"`, slot:s.key}); }
    if (has('npcclothes')) add('people', {key:'page:npcclothes', label:h.t('csK_npc'), act:'csCat', data:'data-to="npcclothes"', n:info.count.npcclothes || 0});
    if (has('characters')) add('people', {key:'page:characters', label:h.t('csK_all'), act:'csCat', data:'data-to="characters"', n:info.count.characters || 0});   // 2026-12-23 (the owner: Character Swap has no tab any more): its page, here
    add('people', {key:'lb:lkbIds', label:h.t('csK_ids'), act:'csLb', data:'data-lb="lkbIds"'});
    if (window.BodyTattoos && by.has('tattoos')) add('tattoos', {key:'host:tats', label:h.t('csK_saved'), act:'csHost', data:'data-host="tats"'});
    if (window.LookParts && by.has('hair')) add('hair', {key:'lb:others', label:h.t('csK_parts'), act:'csOthers', data:''});   // 2026-12-23 (lead): the shelf's own cards with pictures, no old list
    const at = k => { const i = FACE_FIRST.findIndex(x=>k.key === x || x.endsWith(':') && k.key.startsWith(x)); return i < 0 ? FACE_FIRST.length : i; };
    by.get('face')?.sort((a, b)=>at(a) - at(b));                                   // (the same place: the order they came in)
    return by;
  }
  // where the studio is: read from the pages themselves. {cat, key, q}
  function where(h, by) {
    const ec = h.cat(), st = L();
    if (ec === 'outfits') { const tab = h.oz()?._state?.tab; return {cat:'outfits', key:'oz:' + (['looks', 'mine', 'make'].includes(tab) ? tab : 'looks')}; }
    if (ec === 'clothing') return {cat:'shop', key:'page:clothing'};
    if (ec === 'npcclothes' || ec === 'characters') return {cat:'people', key:'page:' + ec};
    if (!st) return {cat:'', key:''};
    if (S.host && S.hostSlot === st.slot) return {cat:S.host.startsWith('ward:') ? 'outfits' : 'tattoos', key:'host:' + S.host};
    S.host = '';
    if (String(st.q || '').trim()) return {cat:'', key:'', q:String(st.q).trim()};
    if (st.filt === 'fav') return {cat:'', key:'fav'};
    if (st.filt === 'lp') return {cat:'hair', key:'lb:others'};
    for (const [cat, ks] of by) if (ks.some(k=>k.slot === st.slot)) return {cat, key:'slot:' + st.slot};
    return {cat:'', key:''};
  }
  const who = () => L()?.n === 1 ? 1 : 0;
  // the Look builder moved to another slot by itself (a box's plus, a pasted piece) while one of the pages was open: its slot is shown.
  // Called by app.js before the studio is drawn; true: it went back to the Look builder
  function follow(h) {
    const st = L(); if (!st) return false;
    const was = S.slot; S.slot = String(st.slot);
    if (was === null || was === S.slot || h.cat() === 'lookbuilder' || !Object.keys(PAGES).includes(h.cat())) return false;
    S.host = ''; h.setCat('lookbuilder'); return true;
  }

  // ---- drawing
  // who: read from the Look builder each time (another page may have turned the figure: AI Detection's Use, a code for the other one)
  const segs = (h, n) => { const e = h.esc, seg = k => `<button type="button" class="sto-seg${k === n ? ' on' : ''}" id="cs-who-${k}" data-action="csWho" data-who="${k}" aria-pressed="${k === n}" title="${e(h.who[k])}">${h.face(k)}<span>${e((t=>t && t !== (k ? 'nlMale' : 'nlFemale') ? t : h.who[k])(h.t(k ? 'nlMale' : 'nlFemale')))}</span></button>`;   // (2026-12-24 FRAME, the owner: "name Lucia and Jason like female and male")
    return `<div class="sto-segs" id="sto-segs" role="group" aria-label="${e(h.t('csWho'))}">${seg(0)}${seg(1)}</div>`; };
  // 2026-12-24 the list's own shelf has the search (ui/npc-places.js #lkb-q): there this field is for codes; words typed here still search
  const ownSearch = h => h.cat() === 'lookbuilder' && !S.host && !!window.NpcPlaces && window.NpcData?.has?.(h.lbh?.()) === true;
  // ONE line: name (its Trial chip says why on hover, a click opens How it works), who, the one search, Undo, Redo, Share, More, Review changes
  function top(h, n) {
    const e = h.esc, t = k => e(h.t(k));
    const btn = (id, act, ic, wd, cls = '', more = '') => `<button type="button" class="sto-btn${cls}" id="${id}" data-action="${act}" title="${t(wd)}"${more}>${h.icon(ic)}<span>${t(wd)}</span></button>`;
    return `<header class="sto-top" id="sto-top"><h2 class="sto-title" id="cs-title">${h.icon('sparkle')}<span>${t('csName')}</span></h2>`
      + `<button type="button" class="trial-chip sto-trial" id="cs-trial" data-action="csHelp" title="${t('csTrial')}" aria-label="${e(h.trial() + ': ' + h.t('csTrial'))}">${e(h.trial())}</button>`
      + (window.NpcEditor?.tabs?.(h, tabOf(h)) || '')   // 2026-12-24 FRAME: NPC Editor | Image Maker | Wardrobe | Discover (ui/npc-editor.js)
      + segs(h, n)
      + `<div class="sto-find" role="search">${h.icon('search')}<input type="search" id="cs-q" class="sto-q" value="${e(S.q)}" placeholder="${t(ownSearch(h) ? 'csPasteHere' : 'csSearch')}" aria-label="${t('csSearch')}" autocomplete="off" spellcheck="false" maxlength="4000"></div>`
      // (2026-12-23 HOOKS, BRIDGE: Undo and Redo off when there is nothing to undo or redo (LOOKBUILDER-10); "Find from a photo" opens AI Detection (#34))
      + `<div class="sto-acts">${btn('cs-undo', 'csUndo', 'undo', 'csUndo', ' ic', LB()?.undoable?.('undo', n) === false ? ' disabled' : '')}${btn('cs-redo', 'csRedo', 'refresh', 'csRedo', ' ic', LB()?.undoable?.('redo', n) === false ? ' disabled' : '')}${btn('cs-share', 'csShare', 'share', 'csShare', ' ic')}`
      + (h.info?.()?.has?.has('aidetect') ? `<button type="button" class="sto-btn ic sto-photo" id="cs-photo" data-action="edCat" data-cat="aidetect" title="${t('brgPhotoSay')}" aria-label="${t('brgPhotoSay')}">${h.icon('camera')}<span>${t('brgPhoto')}</span></button>` : '')
      + `${btn('cs-more', 'csMore', 'grid', 'csMore', ' ic' + (S.more ? ' on' : ''), ` aria-expanded="${S.more}" aria-controls="sto-more"`)}`
      + `<button type="button" class="btn primary sto-apply" id="cs-apply" data-action="csApply"${h.blocked() ? ' disabled' : ''}>${h.icon('check')}<span>${t('barReview')}</span></button></div></header>`
      + `<div class="sto-more" id="sto-more"${S.more ? '' : ' hidden'}>${btn('cs-help', 'csHelp', 'info', 'csHelp', ' small')}${btn('cs-paste', 'csPasteBox', 'download', 'csPasteBox', ' small' + (S.paste ? ' on' : ''), ` aria-pressed="${S.paste}"`)}`
      + (window.NpcEditor ? `<button type="button" class="sto-btn small nlf-wideonly" id="nlf-fromnow" data-action="lkbFromNow"${h.blocked() ? ' disabled' : ''}>${h.icon('refresh')}<span>${t('nlfFromNow')}</span></button><button type="button" class="sto-btn small nlf-wideonly" id="nlf-ids" data-action="lkbIds"${h.blocked() ? ' disabled' : ''}>${h.icon('edit')}<span>${t('nlfIds')}</span></button>${window.NpcEditor.more?.(h, n) || ''}` : '')   // (2026-12-24 FRAME: the tool row is row 2 now; these two of it stay here)
      + `<button type="button" class="sto-link" id="cs-old" data-action="csOld">${t('csOld')}</button></div>`;
  }
  // under the bar: what a typed text does (a code goes on with Enter; words also search the outfits, the shop and NPC clothes)
  function also(h) {
    const e = h.esc, q = S.q.trim();
    if (!q) return `<div class="sto-also" id="sto-also" hidden></div>`;
    if (isCode(q)) return `<div class="sto-also code" id="sto-also" role="status">${h.icon('bolt')}<span>${e(h.t('csCode'))}</span><button type="button" class="sto-btn small hot" id="cs-puton" data-action="csPaste">${e(h.t('csPutOn'))}</button><button type="button" class="sto-link" id="cs-clear" data-action="csClear">${e(h.t('csClear'))}</button></div>`;
    const info = S.info || {has:new Set()}, go = (to, word) => info.has.has(to) ? `<button type="button" class="sto-chip" id="cs-also-${to}" data-action="csAlso" data-to="${to}">${e(h.t(word))}</button>` : '';
    const clear = `<button type="button" class="sto-link" id="cs-clear" data-action="csClear">${e(h.t('csClear'))}</button>`;
    // 2026-12-23 SEARCH2 (the owner: "They can have a search bar and equip anything"): the best hits of the outfits, the shop, NPC clothes,
    // Character Swap and the body shapes as small groups with Wear now and Show all (ui/search-all.js); nothing anywhere: the nearest names
    // and Ask in Discord. Without that file: the chips as before
    const A = window.SearchAll;
    if (A) { const n = who(), g = A.html(h, q, n), shelf = h.find?.('#lkb-app .lkb-shelf-h small'), empty = !g && !!shelf && /\(0\)/.test(shelf.textContent || '');
      return `<div class="sto-also sa-on" id="sto-also" role="status">${g || empty ? '' : `<span>${e(h.t('csAlso'))}</span>`}${g || (empty ? '' : [go('outfits', 'csK_ready'), go('clothing', 'csC_shop'), go('npcclothes', 'csK_npc')].join(''))}${clear}${empty ? A.none(h, q, n) : ''}</div>`; }
    return `<div class="sto-also" id="sto-also" role="status"><span>${e(h.t('csAlso'))}</span>${go('outfits', 'csK_ready')}${go('clothing', 'csC_shop')}${go('npcclothes', 'csK_npc')}${clear}</div>`;
  }
  // 2026-12-23 FRAME (#27, #40): what a category holds, said from what is really in it (its kinds, in the Look builder's own words), so it
  // never promises a thing that is not there (eyes a save has none of, helmets); the pages' categories keep their one line
  const says = (h, c, ks) => { const ls = (ks || []).filter(k=>k.slot || k.act === 'csHost').map(k=>k.label).filter(Boolean);
    return ls.length ? ls.slice(0, 6).join(' · ') + (ls.length > 6 ? ' …' : '') : h.t('csH_' + c); };
  function cats(h, by, at, info) {
    const e = h.esc, ck = {outfits:'outfits', shop:'clothing', people:'npcclothes'};
    return `<nav class="sto-cats" id="sto-cats" aria-label="${e(h.t('csCats'))}">` + GROUPS.map(([g, list])=>{
      const items = list.filter(c=>by.get(c)?.length);
      if (!items.length) return '';
      return `<div class="sto-grp" role="group" aria-labelledby="cs-g-${g}"><h3 class="sto-gh" id="cs-g-${g}">${e(groupName(h, g))}</h3>` + items.map(c=>{ const k = (info.count[ck[c]] || 0) + (c === 'people' ? info.count.characters || 0 : 0), on = c === at.cat;
        return `<button type="button" class="sto-cat${on ? ' on' : ''}" id="cs-c-${c}" data-action="csGo" data-cat="${c}" aria-current="${on}" title="${e(says(h, c, by.get(c)))}">${h.icon(ICON[c])}<span class="sto-cn">${e(h.t('csC_' + c))}</span>`
          + `${k ? `<b class="sto-badge" title="${e(h.tv('csInside', {n:k}))}">${k}</b>` : ''}<i class="sto-dot" aria-hidden="true"></i></button>`; }).join('') + '</div>';
    }).join('') + '</nav>';
  }
  function khead(h, by, at) {
    const e = h.esc;
    if (!at.cat) return at.q ? `<div class="sto-khead" id="sto-khead"><div class="sto-kt"><h3>${h.icon('search')}<span>${e(h.tv('csResults', {q:at.q}))}</span></h3></div></div>` : `<div class="sto-khead none" id="sto-khead"></div>`;
    const ks = by.get(at.cat) || [];
    const kind = k => { const on = k.key === at.key; return `<button type="button" role="tab" class="sto-kind${on ? ' on' : ''}" id="cs-k-${safe(k.key)}" data-action="${k.act}" ${k.data} aria-selected="${on}" tabindex="${on || (!ks.some(x=>x.key === at.key) && k === ks[0]) ? 0 : -1}"><span>${e(k.label)}</span>${k.n ? `<small>${k.n}</small>` : ''}</button>`; };
    return `<div class="sto-khead" id="sto-khead"><div class="sto-kt"><h3>${h.icon(ICON[at.cat])}<span>${e(h.t('csC_' + at.cat))}</span></h3>${ks.length > 1 ? '' : `<p>${e(says(h, at.cat, ks))}</p>`}</div>`
      + (ks.length > 1 ? `<div class="sto-kinds" role="tablist" aria-label="${e(h.t('csKinds'))}">${ks.map(kind).join('')}</div>` : '') + (at.key === 'slot:face' || at.key === 'slot:faces' ? pkRow(h, who(), at.key.slice(5)) : '') + '</div>';
  }
  // the save's tattoos (owned, worn, "Put all on", the tattoo set) of ui/body-tattoos.js, on the Look builder's draft: what is picked
  // here shows on the figure and goes into the changes at once (touch), as a tattoo picked on its shelf does
  function tatHost(h) {
    const st = L(), B = h.body();
    return Object.assign({}, B, {tatSnap:n=>({add:[...(st.look[n].ink?.add || [])], off:[...(st.look[n].ink?.off || [])]}), tatAll:(n, s)=>{ st.look[n].ink = {add:[...s.add], off:[...s.off]}; }});
  }
  function tatPage(h) {
    const st = L(), again = () => h.render();
    return {who, soft:again, redraw:again, again, feed:()=>{}, view:()=>{}, picksShow:()=>true, stage:()=>st?.st || null,
      step:(host, n, fn)=>{ const was = JSON.stringify(st.look[n]); if (fn() === false) return false; if (JSON.stringify(st.look[n]) !== was) { st.hist[n].push(was); if (st.hist[n].length > 80) st.hist[n].shift(); st.redo[n] = []; st.msg = null; LB()?.touch?.(n); } return true; }};
  }
  function hosted(h, n) {
    if (S.host.startsWith('ward:') && window.NpcWardrobe?.page) { const A = LB()?.api; let x = ''; try { x = A ? A.run(h.lbh(), ()=>window.NpcWardrobe.page(A, h.lbh(), n, S.host.slice(5))) : ''; } catch { x = ''; }
      return `<section class="sto-host nlf-wpage" id="nlf-wpage" data-page="${h.esc(S.host.slice(5))}">${x || ''}</section>`; }   // 2026-12-24 FRAME: the Wardrobe tab's own pages (ui/npc-wardrobe.js)
    if (S.host === 'tats' && window.BodyTattoos) return `<section class="sto-host" id="sto-tats">${window.BodyTattoos.tab(tatHost(h), n, tatPage(h))}</section>`;
    return '';
  }
  function parts(h, o) {
    const n = who(), info = o.info || {has:new Set(), count:{}}; S.info = info;
    const by = model(h, info), at = where(h, by), page = o.page || (at.key.startsWith('host:') ? hosted(h, n) : '');
    return {n, by, at, page, mode:page ? 'page' : 'lb', info};
  }
  function pane(h, o) {
    S.h = h; keys();
    const P = parts(h, o);
    return `<div class="sto nle" id="sto-app" data-who="${WHO_KEY[P.n]}" data-mode="${P.mode}" data-cat="${P.at.cat}" data-tab="${tabOf(h)}" data-paste="${S.paste ? 1 : 0}" data-more="${S.more ? 1 : 0}">${top(h, P.n)}${row2(h, P.n)}${also(h)}<div class="sto-work" id="sto-work">`
      + `<div class="sto-figcol">${o.lb}</div>${cats(h, P.by, P.at, P.info)}${khead(h, P.by, P.at)}${wardLine(h)}<div class="sto-page" id="sto-page">${P.page}</div></div>${window.NpcEditor?.version?.(h) || ''}</div>`;
  }
  // after the Look builder drew only its own part (a slot, a pick, a search): the frame follows, never the search box
  function paint(h) {
    const root = h.find?.('#sto-app'); if (!root) return false;
    S.h = h;
    // 2026-12-23 (lead, seen live: Outfits pressed after Characters did nothing): the slot is noted here too, else the next whole draw (a list has come)
    // took the slot picked in between for the Look builder's own move and went back to it (follow)
    if (h.cat() === 'lookbuilder' && L()) S.slot = String(L().slot);
    const P = parts(h, {info:h.info(), page:root.dataset.mode === 'page' && !S.host && h.cat() !== 'lookbuilder' ? 'kept' : ''});
    root.dataset.who = WHO_KEY[P.n]; root.dataset.cat = P.at.cat; root.dataset.mode = P.mode; root.dataset.tab = tabOf(h);
    const own = (id, html) => { if (html && h.find?.('#' + id)) h.part(id, html); };   // (only what is there: a part that is not there would draw the whole page)
    own('nlf-tabs', window.NpcEditor?.tabs?.(h, tabOf(h))); own('nlf-row2', row2(h, P.n)); own('nlf-ward', wardLine(h)); if (window.NpcEditor?.version && h.find?.('#nlf-ver')?.hidden) h.part('nlf-ver', window.NpcEditor.version(h));   // 2026-12-24 FRAME
    h.part('sto-segs', segs(h, P.n)); h.part('sto-cats', cats(h, P.by, P.at, P.info)); h.part('sto-khead', khead(h, P.by, P.at)); h.part('sto-also', also(h));
    if (P.page !== 'kept') h.part('sto-page', `<div class="sto-page" id="sto-page">${P.page}</div>`);
    dots(h.find('#sto-app')); wardNow(h); clearTip(h);
    for (const [id, k] of [['cs-undo', 'undo'], ['cs-redo', 'redo']]) { const b = h.find('#' + id); if (b) b.disabled = LB()?.undoable?.(k, P.n) === false; }   // (2026-12-23 HOOKS BRIDGE, LOOKBUILDER-10: the bar is not drawn again here)
    return true;
  }
  // a dot on a category where something is picked: the Look builder's own rail knows it (hidden here, but drawn)
  function dots(root) {
    if (!root?.querySelectorAll) return;
    const on = new Set();
    for (const i of root.querySelectorAll('#lkb-rail .lkb-ico.dot')) { const c = S.slotCat.get(i.closest?.('[data-slot]')?.dataset?.slot || ''); if (c) on.add(c); }
    for (const b of root.querySelectorAll('.sto-cat')) b.classList?.toggle?.('dot', on.has(b.dataset.cat));
  }
  const after = (root, h) => { if (h) S.h = h; dots(root?.querySelector?.('#sto-app')); if (S.h) { wardNow(S.h); clearTip(S.h); }
    if (!S.roomT && typeof requestAnimationFrame === 'function') { S.roomT = true; requestAnimationFrame(()=>{ S.roomT = false; room(); }); } };
  // (USERTEST2 F4) what Clear does, on its tip: the picks go, the save's own clothes stay (no "take everything off")
  const clearTip = h => { const b = h.find?.('#sto-app #lkb-clear'); if (b && b.setAttribute) b.setAttribute('title', h.t('csClearTip')); };
  // 2026-12-23 FRAME (the lead's walk: the Clothes shop opened empty, "Pieces Lucia does not have yet: 2,158 [Show Lucia's clothes]"): in the
  // studio the clothes stand there at once: the page's own "Show" is pressed for the user, once a character (an error keeps its own button)
  function wardNow(h) {
    const b = h.find?.('#sto-page .bx-none .row-btn.primary[data-action="wardRetry"]'); if (!b || typeof b.click !== 'function' || typeof requestAnimationFrame !== 'function') return;
    const k = String(L()?.n ?? '') + ':' + (h.cat?.() || ''); if (S.ward === k) return; S.ward = k;
    requestAnimationFrame(()=>{ if (b.isConnected) b.click(); });
  }

  // ---- going somewhere: one draw; a slot of the Look builder while the Look builder is open: only its part and the frame
  function toSlot(h, slot) {
    const st = L(); if (!st) return;
    S.host = '';
    if (h.cat() === 'lookbuilder') { LB().action('lkbSlot', {dataset:{slot}}, h.lbh()); slotCam(h, slot); return; }
    Object.assign(st, {slot, q:'', more:0}); if (st.filt === 'fav') st.filt = 'all';
    h.setCat('lookbuilder'); LB().action('lkbSlot', {dataset:{slot}}, h.lbh()); if (!h.lbBack?.()) h.render();   // 2026-12-23 ONEFIG HOOK: only the Look builder's part
    slotCam(h, slot);
  }
  // 2026-12-23 a box beside the figure was pressed (ui/look-builder.js toShelf): its shelf is on show, also when Outfits, the shop, the save's tattoos or a
  // search stood there
  function shelf() {
    const h = S.h, st = L(); if (!h || !st || !h.find?.('#sto-app')) return false;
    const was = S.q || S.host || h.cat() !== 'lookbuilder'; if (S.q && !String(st.q || '').trim()) { S.q = ''; const i = h.find('#cs-q'); if (i) i.value = ''; }
    if (S.host || h.cat() !== 'lookbuilder') toSlot(h, st.slot); else if (was) paint(h); else return false;
    return true;
  }
  // 2026-12-23 FRAME (the lead's walk: "Earrings and earbuds" showed the Top view, the ears out of the picture): the camera of a kind by the
  // studio's category: ears, glasses, hats, faces, hair: the head; gloves, nails, watches, bracelets, rings: the whole figure (the hands in the
  // picture, above the view bar); the rest keeps the Look builder's own view of the slot
  const CAT_CAM = {face:'face', eyes:'face', hair:'face', hats:'face', glasses:'face', ears:'face', people:'face', nails:'full'};
  function slotCam(h, slot) {
    const st = L(), c = S.slotCat.get(slot) || '', to = CAT_CAM[c] || (c === 'jewel' ? (/wrist|watch|bracel|ring|hand/i.test(slot) ? 'full' : 'top') : '');
    if (!st || !to || st.cam === to) return;
    const b = h.find?.('#lkb-cam-' + to); if (b && !b.disabled) LB()?.action('lkbCam', {dataset:{cam:to, by:'page'}}, h.lbh());
  }
  function toOz(h, tab) {
    const O = h.oz(); if (!O) return; S.host = '';
    if (h.cat() === 'outfits') { O.action('ozTab', {dataset:{tab}}, h.ozHost()); paint(h); return; }
    if (tab === 'make') O.goMake(); else { window.OutfitStudio?.leave?.(); O._state.tab = tab; }
    h.go('outfits');
  }
  function go(h, cat, by) {
    const ks = by.get(cat) || [];
    if (cat === 'outfits') return toOz(h, h.cat() === 'outfits' ? h.oz()?._state?.tab || 'looks' : 'looks');
    if (cat === 'shop') { S.host = ''; return h.go('clothing'); }
    const st = L(), k = ks.find(x=>x.slot && x.slot === st?.slot) || ks.find(x=>x.slot) || ks[0];
    if (!k) return;
    if (k.slot) return toSlot(h, k.slot);
    if (k.act === 'csCat') { S.host = ''; return h.go(k.data.match(/data-to="(\w+)"/)[1]); }
  }
  function find(h, text) {
    const q = String(text ?? S.q).trim();
    if (!q) return;
    // 2026-12-23 FRAME (#37): the bar empties only after the code was read; a code nothing could be read from stays, to be put right
    if (isCode(q)) { Promise.resolve(h.paste(q)).then(r=>{ if (r === null || S.q.trim() !== q) return; S.q = ''; const i = h.find('#cs-q'); if (i) i.value = ''; paint(h); }); return; }
    // 2026-12-23 SEARCH2 ("one word, one Enter, one click to wear"): words and Enter: to the first hit's Wear now (a group's, else the shelf's first card)
    h.find('#sa-groups .sa-wear, #lkb-grid .lkb-pick')?.focus?.({preventScroll:false});
  }
  function action(name, el, h) {
    if (/^bdTat/.test(name || '')) { if (!window.BodyTattoos || S.host !== 'tats' || !L()) return false; return window.BodyTattoos.action(name, el, tatHost(h), tatPage(h)); }
    if (!/^cs[A-Z]/.test(name || '')) return false;
    S.h = h;
    const d = el?.dataset || {}, info = h.info(), by = model(h, info);
    switch (name) {
      case 'csWho': h.setWho(Number(d.who) === 1 ? 1 : 0); h.render(); return true;
      case 'csGo': go(h, String(d.cat || ''), by); return true;
      case 'csSlot': toSlot(h, String(d.slot || '')); return true;
      case 'csOz': toOz(h, ['looks', 'mine', 'make'].includes(d.tab) ? d.tab : 'looks'); return true;
      case 'csCat': S.host = ''; if (['clothing', 'npcclothes', 'outfits', 'characters'].includes(d.to)) h.go(d.to); return true;
      case 'csLb': if (/^lkb(Mine|Ids)$/.test(d.lb || '')) { if (h.cat() !== 'lookbuilder') h.setCat('lookbuilder'); LB()?.action(d.lb, {dataset:{}}, h.lbh()); h.render(); } return true;
      case 'csHost': { const st = L(); if (!st || d.host !== 'tats') return true; S.host = d.host; S.hostSlot = st.slot; if (h.cat() !== 'lookbuilder') h.setCat('lookbuilder'); if (d.host === 'tats') h.body().loadTats?.(); h.render(); return true; }
      case 'csOthers': S.host = ''; if (h.cat() !== 'lookbuilder') h.setCat('lookbuilder'); LB()?.action('lkbSlot', {dataset:{slot:'hair'}}, h.lbh()); LB()?.action('lkbFilt', {dataset:{filt:'lp'}}, h.lbh()); h.render(); return true;
      case 'csPk': if (PK.some(x=>x[0] === d.pk)) { S.pk = d.pk; h.render(); } return true;
      case 'csUndo': LB()?.action('lkbUndo', {dataset:{}}, h.lbh()); return true;
      case 'csRedo': LB()?.action('lkbRedo', {dataset:{}}, h.lbh()); return true;
      case 'csShare': LB()?.action('lkbShare', el, h.lbh()); return true;
      case 'csDoor': if (d.to === 'studio') h.menu({cat:'lookbuilder'}); else if (['bodyed', 'characters'].includes(d.to)) h.menu({cat:d.to}); return true;
      case 'csOld': h.old(!h.isOld()); h.render(); return true;
      case 'csPaste': find(h); return true;
      case 'csMore': S.more = !S.more; h.render(); return true;
      case 'csHelp': if (!window.NpcWindows?.open?.(h.lbh(), 'help', null)) LB()?.action('lkbHelp', {dataset:{}}, h.lbh()); h.render(); return true;   // (one help: the window, the same as ? in row 2)
      case 'csApply': LB()?.action('lkbReview', {dataset:{}}, h.lbh()); return true;   // 2026-12-23 HOOKS: every pick is in the changes at once, so this is the way to the Review (then Prepare changes)
      case 'csPasteBox': S.paste = !S.paste; h.render(); if (S.paste) h.find('#ap-text')?.focus?.({preventScroll:true}); return true;
      case 'csClear': S.q = ''; LB()?.input({id:'lkb-q', value:''}, h.lbh()); h.render(); h.find('#cs-q')?.focus?.({preventScroll:true}); return true;
      case 'csFound': case 'csFoundAll': window.SearchAll?.act(name, el, h, who()); return true;   // 2026-12-23 SEARCH2: Wear now, Show all (ui/search-all.js)
      case 'csAlso': { const q = S.q.trim(), O = h.oz(); S.host = '';
        if (d.to === 'outfits' && O) { window.OutfitStudio?.leave?.(); Object.assign(O._state, {tab:'looks', q, group:'all'}); h.go('outfits'); }
        else if (d.to === 'clothing') { h.clothes(q); h.go('clothing'); }
        else if (d.to === 'npcclothes') { h.nw()?.input?.({id:'nw-q', value:q}); h.go('npcclothes'); }
        return true; }
      default: return false;
    }
  }
  // the one search bar: words search everything the Look builder shows (its own search, every slot at once); a code waits for Enter
  function input(el, h) {
    if (el?.id === 'bd-tat-q' && S.host === 'tats' && window.BodyTattoos && L()) return window.BodyTattoos.input(el, tatHost(h), tatPage(h));
    if (el?.id !== 'cs-q') return false;
    S.h = h; S.q = String(el.value || '').slice(0, 4000);
    // (2026-12-24 B3, wish B-3: an 8-digit code a card of the places knows is also looked for on the shelf; Enter still puts it on)
    const q = S.q.trim(), hex = /^[0-9a-f]{8}$/i.test(q) && !!LB()?.api?.run?.(h.lbh(), ()=>LB().api.hasCode(h.lbh(), who(), q)), words = isCode(q) && !hex ? '' : q.slice(0, 60);
    if (h.cat() !== 'lookbuilder' && words) { S.host = ''; h.setCat('lookbuilder'); LB()?.input({id:'lkb-q', value:words}, h.lbh()); h.render(); h.find('#cs-q')?.focus?.({preventScroll:true}); return true; }
    if (String(L()?.q || '') !== words) LB()?.input({id:'lkb-q', value:words}, h.lbh()); else paint(h);
    return true;
  }
  const floats = () => { const m = typeof document === 'undefined' ? null : document.getElementById('sto-more'); return !!m && typeof getComputedStyle === 'function' && getComputedStyle(m).position === 'absolute'; };
  function shutMore() {                                                                // (only its panel goes: nothing is drawn again)
    S.more = false; const m = document.getElementById('sto-more'), b = document.getElementById('cs-more'), a = document.getElementById('sto-app');
    if (m) m.hidden = true; b?.classList?.remove?.('on'); b?.setAttribute?.('aria-expanded', 'false'); a?.setAttribute?.('data-more', '0');
  }
  // the keyboard: arrows go from category to category (up, down) and from kind to kind (left, right); Enter in the search puts a code on
  function keys() {
    if (S.keyed || typeof document === 'undefined' || !document.addEventListener) return; S.keyed = true;
    if (typeof requestAnimationFrame === 'function') document.addEventListener('click', boxCam);
    // More is a small panel: a press on one of its buttons or beside it shuts it, and Escape (in a phone's line it stays until its button)
    document.addEventListener('click', ev=>{ const x = ev.target; if (S.more && !x?.closest?.('#cs-more') && (x?.closest?.('#sto-more button') || floats())) shutMore(); });
    document.addEventListener('keydown', ev=>{ if (ev.key === 'Escape' && S.more && floats()) { shutMore(); document.getElementById('cs-more')?.focus?.({preventScroll:true}); } });
    // (#16) the mouse wheel moves a category line that goes sideways (the phone's layout), not the page
    document.addEventListener('wheel', ev=>{ const r = ev.target?.closest?.('#sto-cats, #sto-app .lkb-bar, #sto-khead .sto-kinds'); if (!r || r.scrollWidth <= r.clientWidth + 1 || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
      const was = r.scrollLeft; r.scrollLeft += ev.deltaY; if (r.scrollLeft !== was) ev.preventDefault?.(); }, {passive:false});
    // 2026-12-24 (the owner: "only this section to scroll down, not all my page"): the wheel over a column moves that column only; one with nothing to
    // move (a short list) keeps the page still too
    document.addEventListener('wheel', ev=>{ if (ev.ctrlKey || ev.defaultPrevented) return; const c = ev.target?.closest?.('#sto-app :is(.lkb-rail,.lkb-shelf,.sto-page,.lkb-build)');
      if (!c || c.scrollHeight > c.clientHeight + 1 || typeof getComputedStyle !== 'function' || !/auto|scroll/.test(getComputedStyle(c).overflowY)) return;
      ev.preventDefault?.(); }, {passive:false});
    if (typeof window !== 'undefined') window.addEventListener?.('resize', ()=>{ room();
      // the window got another size: the studio stays at its place, unless somebody scrolled away from it (or: the page got shorter, and the window is at its end)
      if (S.at != null && (Math.abs(scrollY - S.at) < 3 || (S.at > scrollY && scrollY + innerHeight >= document.documentElement.scrollHeight - 3)) && document.getElementById('sto-app')?.getBoundingClientRect?.().width) toView(0, '', true);
      if (S.h) window.NpcPlaces?.view?.(S.h); });
    // 2026-12-23 SHARE (S1, first-time user: a 112-letter look code pasted into the search was cut at 64 and "can't be read"): a code pasted into a
    // search box of the studio (its own, the Look builder's, Outfits', Clothes') never goes into the box: the whole text goes to the paste tip
    document.addEventListener('paste', ev=>{
      const el = ev.target, h = S.h; if (!h || !el?.closest?.('#sto-app') || !/^(?:cs-q|lkb-q|oz-q|ost-q|ward-search)$/.test(el.id || '')) return;
      const text = String(ev.clipboardData?.getData?.('text/plain') || ev.clipboardData?.getData?.('text') || '').slice(0, 64000);
      if (!text.trim() || !isCode(text)) return;
      // (wish #37: the box empties only after a good read; a code that can't be read comes back whole, to be put right, and its message stays)
      ev.preventDefault?.(); ev.stopPropagation?.();
      Promise.resolve(h.paste(text)).then(r=>{ const i = h.find('#' + el.id) || el;
        const none = !r || (!(r.items || []).length && !(r.parts || []).length && !r.person?.rows?.length && (r.sets || []).every(x=>x.problem));   // (nothing in it could be read)
        if (none) { const v = text.slice(0, 4000); if (el.id === 'cs-q') S.q = v; if (i) { i.value = v; if (el.id !== 'cs-q') i.dispatchEvent?.(new Event('input', {bubbles:true})); } return; }
        if (el.id === 'cs-q') { S.q = ''; if (i) i.value = ''; } });
    }, true);
    document.addEventListener('keydown', ev=>{
      const el = ev.target, h = S.h; if (!h || !el?.closest?.('#sto-app')) return;
      if (el.id === 'lkb-in') { const v = String(el.value || '').trim();      // 2026-12-24 a section's own field: Enter puts a whole code on (or goes to the first hit), Escape empties it
        if (ev.key === 'Enter') { ev.preventDefault?.(); if (/^(?:0x)?[0-9a-f]{8}(?:[0-9a-f]{8})?$/i.test(v) || /^\s*(?:XO|SG|AX)[A-Z]*\d/i.test(v)) void h.paste(v); else h.find('#lkb-grid .lkb-pick')?.focus?.({preventScroll:false}); }
        else if (ev.key === 'Escape' && v) { ev.preventDefault?.(); LB()?.action?.('lkbInClear', el, h.lbh()); } return; }
      if (el.id === 'cs-q') { if (ev.key === 'Enter') { ev.preventDefault?.(); find(h, el.value); } else if (ev.key === 'Escape' && el.value) { ev.preventDefault?.(); action('csClear', el, h); } return; }
      const list = el.classList?.contains('sto-cat') ? [...h.find('#sto-cats').querySelectorAll('.sto-cat')] : el.classList?.contains('sto-kind') ? [...el.parentNode.querySelectorAll('.sto-kind')] : null;
      if (!list) return;
      const k = list.indexOf(el), cat = el.classList.contains('sto-cat'), next = {ArrowDown:cat ? 1 : 0, ArrowUp:cat ? -1 : 0, ArrowRight:cat ? 0 : 1, ArrowLeft:cat ? 0 : -1}[ev.key];
      const to = ev.key === 'Home' ? 0 : ev.key === 'End' ? list.length - 1 : next ? (k + next + list.length) % list.length : -1;
      if (to < 0) return;
      ev.preventDefault?.(); list[to].focus?.();
      if (!cat) list[to].click?.();
    });
  }
  // 2026-12-23 FRAME (#17): a box opened beside the figure turns the camera to its part (head, top, legs, feet), so the piece is seen next
  // to its card; only when the 3D figure is on and another view is shown. After the Look builder drew the card (next frame)
  const CAM_OF = {hat:'face', face:'face', hair:'face', mask:'face', glasses:'face', eyes:'face', beard:'face', teeth:'face', earrings:'face', earbuds:'face', neck:'face',
    jacket:'top', top:'top', gear:'top', hands:'full', wrist:'full', rings:'full', tattoos:'full', body:'full', legs:'legs', under:'legs', shoes:'feet'};
  // 2026-12-23 FRAME (#31): the studio's tab opened from the menu: the studio comes into view (its bar under the page's own sticky bar), as
  // soon as it is drawn (the page may need a moment); not when it was in view already
  const STUDIO_CATS = new Set(['lookbuilder', 'outfits', 'clothing', 'npcclothes', 'characters']);
  // foot: only when that part of it is out of the window or behind the page's bottom bar (2026-12-24, a pasted piece: the figure and the line at its feet are seen)
  // 2026-12-24 how high the columns may be so that the whole studio stands between the page's slim bar and its bottom bar: measured (a longer language, one
  // more line above them, a taller bottom bar), written only when it changed. ui/npc-editor.css reads --nl-over; without this its own number stands
  // the page's own bar at the top once it scrolls: the slim bar of the categories (56 px, ui/cats.css); a phone has its own bar above that one
  const pageBar = () => { const p = document.querySelector('html.phone .phone-bar')?.offsetHeight || 0; return p ? p + 56 : 64; };
  function room() {
    if (typeof document === 'undefined') return; const a = document.getElementById('sto-app'), w = a?.querySelector?.('.sto-work'); if (!w?.getBoundingClientRect || typeof innerHeight !== 'number') return;
    const A = a.getBoundingClientRect(), T = w.getBoundingClientRect(); if (!A.width || !T.width) return;
    const bar = document.querySelector('.action-bar'), open = bar?.querySelector?.('details[open]'), low = open ? S.low || 78 : S.low = (bar?.offsetHeight || 58) + 20, head = pageBar() + 6;
    if (low !== S.lowSet) { S.lowSet = low; measures(); }   // 2026-12-24 the figure's view row stands over the bottom bar (look-builder.css .lkb-figfoot)
    const over = Math.round(head + (T.top - A.top) + low + 14); if (Math.abs(over - (S.over || 0)) < 3) return;
    S.over = over; measures();
  }
  // 2026-12-27 SMOOTH: the two measures are a rule of their own for just the parts that use them (npc-editor.css: they are not handed down). On <html>, as before, the browser styled
  // the whole page again, 20 ms each, when Custom Build opened. Kept for the next start in a window of the same size, so the first drawing has them right
  const ROOM = 'axo.sto.room', roomKey = () => [innerWidth, innerHeight, document.documentElement?.className?.includes?.('phone') ? 1 : 0].join('x');
  let sheet = null;
  function measures(keep = true) {
    try { if (!sheet) { const x = new CSSStyleSheet(); document.adoptedStyleSheets = [...document.adoptedStyleSheets, x]; sheet = x; }
      sheet.replaceSync((S.over ? `.sto-work{--nl-over:${S.over}px}` : '') + (S.lowSet ? `.lkb-figfoot,.nlf-figtop{--nl-low:${S.lowSet}px}` : '')); if (keep) localStorage.setItem(ROOM, JSON.stringify([roomKey(), S.over || 0, S.lowSet || 0])); }
    catch { const st = document.documentElement?.style; if (S.over) st?.setProperty?.('--nl-over', S.over + 'px'); if (S.lowSet) st?.setProperty?.('--nl-low', S.lowSet + 'px'); }
  }
  try { const [k, over, low] = JSON.parse(localStorage.getItem(ROOM) || '[]'); if (k === roomKey() && over > 0 && over < 900 && low > 0 && low < 400) { S.over = over; S.lowSet = low; measures(false); } } catch { /* measured when it opens */ }
  // the words of a section's own field, now over every section
  function search(text) {
    const h = S.h; if (!h || h.isOld?.() || !h.find?.('#cs-q')) return false;
    input({id:'cs-q', value:String(text || '')}, h); h.render(); const i = h.find('#cs-q'); if (i) { i.value = S.q; i.focus?.({preventScroll:true}); } return true;
  }
  function toView(tries = 90, foot = '', still = false) {
    const a = typeof document !== 'undefined' && document.getElementById('sto-app');
    if (!a) { if (tries > 0) requestAnimationFrame(()=>toView(tries - 1, foot)); return; }
    if (foot) { const r = a.querySelector(foot)?.getBoundingClientRect?.(), low = document.querySelector('.action-bar')?.getBoundingClientRect?.().top || innerHeight; if (!r?.height || (r.top >= 64 && r.bottom <= Math.min(low, innerHeight))) return; }
    const top = a.getBoundingClientRect().top, bar = pageBar();   // (the slim bar that comes once the page scrolls: 64 px)
    if (top >= bar - 8 && top <= bar + 24) { S.at = scrollY; return; }   // (the studio's own bar right under the page's: also when the hub above it still shows)
    const calm = still || window.LiteMode?.on?.() || typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    S.at = Math.max(0, scrollY + top - bar - 6); scrollTo({top:S.at, behavior:calm ? 'auto' : 'smooth'});
  }
  // (a phone: the section lies under the figure) after a press on a box the figure stands right under the page's bar, so its section is in view below it
  function under() {
    const at = s => document.querySelector('#sto-app ' + s)?.getBoundingClientRect?.(), a = at('.lkb-stagebox'), s = at('#lkb-shelf'); if (!a?.height || !s?.height || s.top < a.bottom - 4) return;
    const low = document.querySelector('.action-bar')?.getBoundingClientRect?.().top || innerHeight, bar = pageBar();
    if (a.top >= bar - 8 && s.bottom <= Math.min(low, innerHeight) + 2) return;
    const calm = window.LiteMode?.on?.() || typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches; scrollTo({top:Math.max(0, scrollY + a.top - bar - 6), behavior:calm ? 'auto' : 'smooth'});
  }
  function boxCam(ev) {
    const m = ev.target?.closest?.('[data-action="edCat"][data-cat],[data-action="edMain"][data-main="looks"]');      // (2026-12-24 the main tab Custom Build too: the whole figure is in view)
    if (m && !m.closest('#sto-app') && (m.dataset.main || STUDIO_CATS.has(m.dataset.cat))) requestAnimationFrame(()=>toView());
    // (USERTEST2 F4) "Clear" takes the picks out and the save's own clothes stay on: the line after the press says so
    if (ev.target?.closest?.('#sto-app #lkb-clear') && S.h) { const h = S.h; requestAnimationFrame(()=>{ const st = L(); if (!st) return; st.msg = {n:st.n, kind:'ok', text:h.t('csCleared')}; h.render(); }); return; }
    const b = ev.target?.closest?.('#sto-app .lkg-b[data-g]'), h = S.h; if (!b || !h) return;
    requestAnimationFrame(under);
    const g = b.dataset.g, to = CAM_OF[g]; if (!to) return;
    requestAnimationFrame(()=>{ const st = L(); if (!st || (st.gear || st.box) !== g || st.cam === to) return; const c = h.find('#lkb-cam-' + to); if (c && !c.disabled) LB()?.action('lkbCam', {dataset:{cam:to, by:'page'}}, h.lbh()); });
  }
  const door = h => `<div class="sto-door" id="sto-door"><button type="button" class="sto-btn door" id="cs-back" data-action="csDoor" data-to="studio">${h.icon('sparkle')}<span>${h.esc(h.t('csBack'))}</span></button></div>`;
  const oldBar = h => `<div class="sto-door old" id="sto-oldbar" role="note">${h.icon('info')}<span>${h.esc(h.t('csOldNote'))}</span><button type="button" class="sto-btn door" id="cs-old-back" data-action="csOld">${h.icon('sparkle')}<span>${h.esc(h.t('csBack'))}</span></button></div>`;

  // ---- 2026-12-24 FRAME (the owner: "photocopy ... with every tab"): the tabs NPC Editor | Wardrobe, row 2 and the Wardrobe tab's line (ui/npc-editor.js draws them;
  // without that file nothing of them is drawn and the studio is as it was). The Wardrobe tab: its own pages (My looks, Save slots of ui/npc-wardrobe.js) and the
  // studio's hosted pages (Ready outfits, My wardrobe, Create your outfit, Clothes shop, NPC clothes); the figure and Your look stay beside them
  const WARD_CATS = ['outfits', 'clothing', 'npcclothes'];
  const tabOf = h => String(S.host).startsWith('ward:') || WARD_CATS.includes(h.cat?.()) ? 'ward' : 'npc';
  const wardAt = h => String(S.host).startsWith('ward:') ? S.host.slice(5) : h.cat?.() === 'outfits' ? 'oz:' + (['looks', 'mine', 'make'].includes(h.oz?.()?._state?.tab) ? h.oz()._state.tab : 'looks') : h.cat?.() || '';
  const row2 = (h, n) => window.NpcEditor?.row2?.(h, n) || '<div class="nlf-row2" id="nlf-row2" hidden></div>';
  const wardLine = h => tabOf(h) === 'ward' && window.NpcEditor?.ward ? window.NpcEditor.ward(h, wardAt(h)) : '<div class="nlf-ward" id="nlf-ward" hidden></div>';
  function tab(h, which) {
    if (!h || !L()) return false; S.h = h;
    if (which === 'npc') { S.host = ''; if (h.cat() !== 'lookbuilder') toSlot(h, L().slot); else h.render(); return true; }
    const list = window.NpcEditor?.wardList?.(h) || [], at = list.some(x=>x[0] === S.wlast) ? S.wlast : list[0]?.[0];
    return at ? ward(h, at) : false;
  }
  function ward(h, id) {
    const st = L(); if (!h || !st) return false; S.h = h; S.wlast = id;
    if (id === 'looks' || id === 'slots') {
      if (!window.NpcWardrobe?.page) { if (id === 'looks') { S.host = ''; if (h.cat() !== 'lookbuilder') h.setCat('lookbuilder'); LB()?.action('lkbMine', {dataset:{}}, h.lbh()); h.render(); } return true; }
      S.host = 'ward:' + id; S.hostSlot = st.slot; if (h.cat() !== 'lookbuilder') h.setCat('lookbuilder'); h.render(); return true;
    }
    if (id.startsWith('oz:')) { toOz(h, ['looks', 'mine', 'make'].includes(id.slice(3)) ? id.slice(3) : 'looks'); return true; }
    if (id === 'clothing' || id === 'npcclothes') { S.host = ''; h.go(id); return true; }
    return false;
  }
  // Tattoos without its window: the studio's own category of tattoos
  function tats(h) { if (!h) return false; S.h = h; go(h, 'tattoos', model(h, h.info())); return true; }

  window.Studio = Object.freeze({room, search, toView:foot=>toView(0, foot), pane, follow, paint, after, action, input, door, oldBar, catOf, people, raw:l=>!!S.h && !S.h.isOld?.() && !proven(l), shelf, pages:PAGES, tab, ward, tats, tabOf, _state:S});
})();
