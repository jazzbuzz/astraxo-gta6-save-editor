'use strict';
// Contains material from VIce Studio by Loomirr, GPL-3.0 (https://github.com/Loomirr/VIceStudio): the way a piece goes on
// with its drawing data, and the data (engine/npcwear.py, engine/npcwear_data.py, engine/npcclothes_data.py). Who wears each
// piece: Save Garage by NotHGM (https://github.com/NotHGM/save-garage), GPL-3.0. The page is Astra XO's own.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
// 2026-12-16 "Clothes of characters" (Trial): pieces of other characters that no shop sells (Dook's cross-patch jeans
// C3EEC7E4 first), each with a "Put it on", and Dook's outfits in one click. 2.1.9 "NPC clothes" (the owner, 2026-12-19):
// its own Wardrobe tab (Edit, Wardrobe, NPC clothes; app.js shows it as the category 'npcclothes'), many more pieces, Lucia's
// too: the Lucia/Jason switch, a search by name, code or character, the groups by slot, one "Put it on" per piece. The
// Clothes page keeps its group (it opens this tab) and the card of a typed code. The picks go to /api/patch as 'npcWear'
// [{inv, kit, state}]; the engine refuses with words and writes nothing it cannot check.
//   POST /api/npcwear {slot}   {offers: {characters: {lucia, jason}, outfits, groups, places, credit}, save: [{inv, problem, worn, saved, why, free, on}]}
// app.js gives its helpers (ctx), draws pane() as the tab, chip() among the Clothes page's groups, codeCard(n, hex) in the
// code card, and sends body(). PICTURES: ctx.pic(n, piece, icon) draws a piece's picture the page's way (picBox: our own
// picture, piece.pic, when the engine names one; 2.1.11: piece.art, the one ui/npcwear-art.js names (artOf); Save Garage's
// where the build shows them; else the group's drawn icon). 2.1.11: picks(n), name(kit) and pic(n, hex) for the Create page
// (its 3D figure wears the picks, its item ID box shows the picture). 2.1.17: the room counts the records that can still go after
// the last cache entry (read()'s 'past', engine/npcwear.py PAST ENTRY 22, for Lucia and Jason alike: CACHE ROOM); a "How to" box
// gives the steps (the owner: "we need explanation ... do this, then do this"); FREE A PLACE's list names the places past 22 too,
// and with no room left numbered steps say what to do (free a place, or take a Character Swap look off, then "Put it on" again).
window.NpcWearTab = ctx => {
  const {esc, icon, t, tv} = ctx;
  const WHO = ['Lucia', 'Jason'], KEY = ['lucia', 'jason'];
  const GROUP_ICON = {tops:'shirt', jackets:'jacket', bottoms:'trousers', shoes:'shoe', hats:'cap', glasses:'glasses', jewellery:'gem', gloves:'glove', under:'briefs', armour:'shield'};
  const S = {for:'', loading:false, error:'', data:null, who:null, q:'', group:'all', legs:false};
  const pick = [new Map(), new Map()];                       // per character: kit -> state
  const frees = [new Set(), new Set()];                      // 2.1.15 per character: the kits whose place is freed
  const x = (k, v) => esc(v ? tv(k, v) : t(k));
  const trial = () => `<em class="trial-chip">${esc(t('trialTag'))}</em>`;

  function load() {                           // only while its tab or the Clothes page is open: every tab of the editor is drawn at once
    const slot = ctx.file();
    if (!slot || (S.for === slot && (S.loading || S.data || S.error))) return;
    S.for = slot; S.loading = true; S.error = ''; S.data = null;
    const done = (data, error) => { if (S.for !== slot) return; S.loading = false; S.data = data; S.error = error; ctx.render(); };
    if (ctx.MOCK) { Promise.resolve().then(()=>done(window.SaveDemoNpcWear?.() || null, window.SaveDemoNpcWear ? '' : t('nwCantRead'))); return; }
    ctx.request('npcwear', {slot}).then(d=>done(d, ''), e=>done(null, ctx.errorText(e) || t('nwCantRead')));
  }
  function fresh() { if (S.for && S.for !== ctx.file()) { S.for = ''; S.data = null; S.error = ''; clear(); } }
  const offers = n => S.data?.offers?.characters?.[KEY[n]] || [];
  const piece = kit => [0, 1].map(n=>offers(n).find(p=>p.kit === kit)).find(Boolean);
  const save = n => (S.data?.save || []).find(c=>c.inv === n) || null;
  const onNow = (n, kit) => (save(n)?.on || []).find(o=>o.kit === kit && o.record === 'same' && o.row === 'worn');
  const places = () => S.data?.offers?.places || 10;
  // the empty places the picks still need (a piece already on keeps its own place)
  const needs = n => [...pick[n].keys()].filter(k=>!(save(n)?.on || []).some(o=>o.kit === k && o.record !== 'none')).length;
  // 2.1.11 ROOM: a piece on now gives its place back when a pick of its slot goes on instead and nothing else uses its
  // record (engine read()'s 'frees')
  const swapped = n => (save(n)?.on || []).filter(o=>o.frees && [...pick[n].keys()].some(k=>k !== o.kit && piece(k)?.slot === piece(o.kit)?.slot)).map(o=>o.kit);
  // 2.1.15 FREE A PLACE: each place the user frees (engine read()'s 'places', a row's "Free this place") is one more
  // 2.1.17 PAST ENTRY 22 (engine/npcwear.py): with the 10 places taken, a record goes after the last cache entry ('past': how many
  // more can go there, 45 entries in all), so those count as room too
  const room = n => (save(n)?.free || 0) + (save(n)?.past || 0) - needs(n) + new Set([...swapped(n), ...frees[n]]).size;
  // the save's places in all (2.1.17 CACHE ROOM): 12..21, the entries past 22 the list names (records put there before), and those
  // that can still go after the last one
  const placesOf = n => places() + (save(n)?.places || []).filter(p=>p.at > 22).length + (save(n)?.past || 0);
  // the room for picking p: one more when p goes on in place of a piece on now whose place is then free (ROOM)
  const roomFor = (n, p) => room(n) + (p && ![...pick[n].keys()].some(k=>piece(k)?.slot === p.slot)
    && (save(n)?.on || []).some(o=>o.frees && o.kit !== p.kit && piece(o.kit)?.slot === p.slot) ? 1 : 0);
  // 2.1.11 THE LEGS (engine/npcwear.py; the owner's PS5, TEST 14C "perfect"): long pants for Jason ('slims') make his legs
  // slightly slimmer, said in one bold line; with the slimmer legs on and no long NPC pants worn ('legsBack') one button gives
  // his own legs back ({inv:1, legs:'own'})
  const slimPick = n => n === 1 && [...pick[1].keys()].some(k=>piece(k)?.slims);
  const slimOk = () => save(1)?.legsOk !== false;           // a look on (or his sliders differ): the legs stay (legsStay says so)
  const legsOn = () => S.legs && !!save(1)?.legsBack && !slimPick(1);
  const legsLine = () => `<p class="nw-legs" role="note">${trial()}<b>${x('nwLegsSlim', {who:WHO[1]})}</b></p>`;
  // 2026-12-22 (players: "skin comes through the jeans"): with another look on, or other body sliders, the legs stay as they are: said, never silent
  const legsStay = () => `<p class="nw-legs nw-legs-stay" role="note">${icon('info')}<span>${x('nwLegsStay', {who:WHO[1]})}</span></p>`;
  function legsHtml(n) {
    if (n !== 1) return '';
    if (slimPick(1)) return slimOk() ? legsLine() : legsStay();
    if (!save(1)?.legsBack) return '';
    return `<p class="nw-legsback"><button type="button" class="row-btn${legsOn() ? ' on' : ''}" data-action="nwLegs" aria-pressed="${legsOn()}" ${ctx.blocked() ? 'disabled' : ''}>${icon(legsOn() ? 'check' : 'user')}<span>${x('nwLegsBack', {who:WHO[1]})}</span></button></p>`;
  }
  // 2026-12-19: a saved outfit worn now is taken over by the engine ('saved': the pieces go on a copy of it, the saved outfit
  // stays); only clothes the game gave for the moment ('not_worn') or a saved outfit another editor changed ('saved_differs')
  // stop the picks, each with its own words
  const why = n => { const c = save(n); return !c ? '' : c.problem ? t('nwCantRead') : c.why === 'saved_differs' ? tv('nwDiffers', {who:WHO[n]})
    : c.why || (!c.worn && !c.saved) ? tv('nwNotWorn', {who:WHO[n]}) : ''; };
  const took = n => !why(n) && save(n)?.saved ? `<p>${esc(tv('nwSaved', {who:WHO[n]}))}</p>` : '';
  // 2026-12-23 SMALL TABS (the owner: "why I have to get all these texts ... Why don't you make them like very like in a small tabs? We can click
  // them, they will show"): ui/info-tabs.js, closed: the steps, and what is good to know (the save's places, a saved outfit worn now)
  function tabsHtml(n) {
    const list = [{k:'how', icon:icon('info'), title:t('ostHow'), body:howTo()}, {k:'good', icon:icon('alert'), title:t('tsWarn'), body:`<p>${x('nwRoomWhy', {m:placesOf(n)})}</p>${took(n)}`}];
    return window.InfoTabs ? window.InfoTabs.html('nw', list, {label:t('nwHowTitle')}) : list.map(y=>y.body).join('');
  }
  // the character the tab shows: the one picked here, else the one the Clothes page shows
  // 2026-12-23 BRIDGE (OLD-2): in the Character Studio its Lucia / Jason switch decides (ctx.fixed), so the header, the figure, the places, the
  // picks and the buttons speak of one person; elsewhere this tab's own choice, else the Clothes page's
  const whoNow = () => { const f = ctx.fixed?.(); return f === 0 || f === 1 ? f : S.who === 0 || S.who === 1 ? S.who : Number(ctx.who?.()) === 0 ? 0 : 1; };
  // 2.1.11 (the owner: "put a picture of it"): the picture ui/npcwear-art.js names for a piece (tools/gen_npcwear_art.py): Save
  // Garage's of the piece, or of its own model in the colour nearest its own, copied into ui/npcwear ({ui}); or our own of its
  // model ({stem}); null: none (the card keeps the group's drawn icon). The page draws it its way (ctx.pic: picBox), no label
  function artOf(kit) {
    const a = window.NpcWearArt?.pics?.[String(kit || '').toLowerCase()];
    return typeof a !== 'string' ? null : /^npcwear\/(?:lucia|jason)-[0-9a-f]{8}\.webp$/.test(a) ? {ui:a} : /^g:[a-z0-9_]{1,48}$/.test(a) ? {stem:a.slice(2)} : null;
  }
  const picOf = (n, p, ic) => ctx.pic ? ctx.pic(n, {...p, art:artOf(p.kit)}, ic) : '';

  function put(n, kit, state) {               // one piece per wardrobe slot: a pick for the same slot takes the other one's place
    const p = piece(kit);
    if (!p) return;
    frees[n].delete(kit);                     // 2.1.15: a piece picked again is not freed
    for (const k of [...pick[n].keys()]) if (piece(k)?.slot === p.slot) pick[n].delete(k);
    if (!onNow(n, kit) || onNow(n, kit).state !== state) pick[n].set(kit, state);
  }
  function wornBy(p) {
    const w = p.wearers || [], first = w.includes('Dook') ? 'Dook' : w[0] || '', more = (p.more || 0) + Math.max(0, w.length - 1);
    return !first ? t('nwOthers') : more ? tv('nwMore', {who:first, n:more}) : first;
  }
  // why a piece's "Put it on" cannot be pressed now ('' when it can)
  const stopWhy = (n, on, now, p) => ctx.blocked() ? t('nwBusy') : why(n) || (!on && !now && roomFor(n, p) < 1 ? tv('nwNoRoom', {who:WHO[n], m:placesOf(n)}) : '');
  // the search: every word in the name, the code, a wearer's name, the slot or the group
  const norm = s => String(s || '').toLowerCase();
  function hits(p, q) {
    const words = norm(q).split(/\s+/).map(w=>w.replace(/^0x/, '')).filter(Boolean);
    if (!words.length) return true;
    const text = [p.name, p.kit, ...(p.wearers || []), t('nwS' + (p.slotName || 'Piece')), t('nwG_' + p.group)].map(norm).join(' ');
    return words.every(w=>text.includes(w));
  }
  // 2026-12-22 HOOK (SEARCH): ui/search-words.js finds what players call things, the best first (without it: hits() as before)
  const SW_HOW = {name:p=>p.name, text:p=>[p.kit, ...(p.wearers || [])].join(' '), codes:p=>p.kit, kind:p=>`${t('nwS' + (p.slotName || 'Piece'))} ${t('nwG_' + p.group)}`};
  const found = n => { const SW = window.SearchWords; return S.q.trim() && SW ? SW.rank(offers(n), S.q, SW_HOW) : offers(n).filter(p=>hits(p, S.q)); };

  // ---- the tab (2.1.9)
  // 2026-12-23 HOOKS (BRIDGE): in the Character Studio the figure beside this page is the one way to wear: ctx.onFig(n, kit) true/false
  // (null elsewhere) is on it now, ctx.fig(n, [{kit, state}], name) puts it there (or off) and into the changes at once
  const figOf = (n, kit) => { const f = ctx.onFig?.(n, kit); return typeof f === 'boolean' ? f : null; };
  function card(n, p) {
    const f = figOf(n, p.kit), on = f ?? pick[n].has(p.kit), now = onNow(n, p.kit), stop = f === null ? stopWhy(n, on, now, p) : ctx.blocked() ? t('nwBusy') : '';
    const btn = now && !on && f === null ? `<span class="nwp-on">${icon('check')}<span>${x('nwOn')}</span></span>`
      : `<button type="button" class="nwp-btn${on ? ' on' : ''}" data-action="nwPick" data-kit="${esc(p.kit)}" data-who="${n}" aria-pressed="${on}" aria-label="${esc(tv(on ? 'nwUnpick' : 'nwPickOne', {name:p.name}))}"${stop && !on ? ` disabled title="${esc(stop)}"` : ''}>${icon(on ? 'undo' : 'plus')}<span>${x(on ? 'nwBack' : 'nwPut')}</span></button>`;
    const note = [t('nwS' + (p.slotName || 'Piece')), tv('nwWornBy', {who:wornBy(p)})].join(' · ');
    return `<article class="bx-card nwp-card${on ? ' on' : ''}${now ? ' now' : ''}"><div class="bx-pic${artOf(p.kit) ? ' nw-art' : ''}">${picOf(n, p, GROUP_ICON[p.group] || 'shirt')}${p.seen ? `<span class="bx-tag">${x('nwSeenTag')}</span>` : ''}</div>`
      + `<b class="bx-name">${esc(p.name)}</b><span class="bx-note" title="${esc(note)}">${esc(note)}</span><span class="bx-note nwp-code">${x('nwCode', {code:p.kit.toUpperCase()})}</span>${btn}</article>`;
  }
  function outfits(n) {
    const list = (S.data?.offers?.outfits || []).filter(o=>o.inv === n);
    return list.map(o=>{
      const all = o.pieces.every(p=>figOf(n, p.kit) ?? (pick[n].get(p.kit) === p.state || (onNow(n, p.kit)?.state === p.state && !pick[n].has(p.kit))));
      const name = t('nwO_' + o.id) || o.name;
      return `<button type="button" class="row-btn nw-fit${all ? ' on' : ''}" data-action="nwOutfit" data-id="${esc(o.id)}" data-who="${n}" aria-pressed="${all}" ${ctx.blocked() || why(n) ? 'disabled' : ''}>${icon(all ? 'check' : 'hanger')}<span>${esc(name)} <small>${x('nwPieces', {n:o.pieces.length})}${o.seen ? ' · ' + x('nwSeen') : ''}</small></span></button>`;
    }).join('');
  }
  function groupsHtml(n) {
    const all = offers(n), list = found(n), here = (S.data?.offers?.groups || []).filter(g=>all.some(p=>p.group === g));
    const picked = g => [...pick[n].keys()].filter(k=>g === 'all' || piece(k)?.group === g).length;
    const chip = (key, label, ic) => { const num = key === 'all' ? list.length : list.filter(p=>p.group === key).length, pk = picked(key);
      return `<button type="button" class="bx-cat${S.group === key ? ' on' : ''}${num ? '' : ' none'}" data-action="nwGroup" data-group="${esc(key)}" aria-pressed="${S.group === key}" title="${esc(label)}">${icon(ic)}<span>${esc(label)}</span><small>${pk ? `<em>+${pk}</em> ` : ''}${num}</small></button>`; };
    return chip('all', t('catAll'), 'grid') + here.map(g=>chip(g, t('nwG_' + g), GROUP_ICON[g] || 'hanger')).join('');
  }
  function mainHtml(n) {
    const shown = found(n).filter(p=>S.group === 'all' || p.group === S.group);
    const fits = S.group === 'all' && !S.q.trim() ? outfits(n) : '';
    const list = shown.length ? `<div class="bx-grid nwp-grid">${shown.map(p=>card(n, p)).join('')}</div>`
      : `<div class="bx-none">${icon('search')}<b>${x('nwNoHit')}</b>${S.q || S.group !== 'all' ? `<button type="button" class="row-btn" data-action="nwQClear">${x('nwShowAll')}</button>` : ''}</div>${S.q.trim() && window.SearchWords ? window.SearchWords.none(S.q, window.SearchWords.near(offers(n), S.q), esc, t, 'nw-q') : ''}`;
    return `${fits ? `<div class="nw-fits nwp-fits">${fits}</div>` : ''}${list}<p class="muted small nwp-credit">${x('nwCredit')}</p>`;
  }
  // 2.1.15 FREE A PLACE (the owner: no dead end): with no room left, what uses each place in plain words, and one button
  // where the engine says freeing is safe ('free': a piece of ours worn now or in saved outfits, nothing else naming it).
  // The game's own, a story outfit's and a Character Swap look's places are never offered
  const PLACE_ICON = {empty:'plus', unused:'check', worn:'shirt', saved:'hanger', worn_saved:'shirt', story:'lock', look:'user', game:'lock', other:'lock'};
  function placeWords(n, p) {
    const name = p.name || '', saved = (p.saved || []).join(', ');
    return p.kind === 'empty' ? t('nwPlEmpty') : p.kind === 'unused' ? tv('nwPlUnused', {name}) : p.kind === 'worn' ? tv('nwPlWorn', {name})
      : p.kind === 'saved' ? tv('nwPlSaved', {name, n:saved}) : p.kind === 'worn_saved' ? tv('nwPlWornSaved', {name, n:saved})
      : p.kind === 'story' ? tv('nwPlStory', {name}) : p.kind === 'look' ? (name ? tv('nwPlLookPiece', {name}) : t('nwPlLook'))
      : p.kind === 'other' ? tv('nwPlOther', {name}) : t('nwPlGame');
  }
  // 2.1.17 CACHE ROOM: the list is shown when no room is left at all (the 10 places and the room after the last entry) or a place
  // is freed; it names every entry past 22 too ({m}: how many it names)
  const listShown = n => !!(save(n)?.places || []).length && !why(n) && !(room(n) > 0 && !frees[n].size);
  // a Character Swap look's face, hair or body uses places (no piece of ours: no name); "Back to {who}" takes them out
  const lookIn = n => (save(n)?.places || []).some(p=>p.kind === 'look' && !p.name);
  function placesHtml(n) {
    const list = save(n)?.places || [], m = list.length;
    if (!listShown(n)) return '';
    const rows = list.map(p=>{
      const on = frees[n].has(p.kit), can = p.free && !pick[n].has(p.kit);
      const hint = p.kind === 'worn' ? t('nwFreeOff') : p.kind === 'saved' ? tv('nwFreeOut', {n:(p.saved || []).join(', ')}) : tv('nwFreeBoth', {n:(p.saved || []).join(', ')});
      const btn = can ? `<button type="button" class="row-btn nw-free${on ? ' on' : ''}" data-action="nwFree" data-who="${n}" data-kit="${esc(p.kit)}" aria-pressed="${on}" title="${esc(hint)}" ${ctx.blocked() ? 'disabled' : ''}>${icon(on ? 'check' : 'minus')}<span>${x(on ? 'nwFreed' : 'nwFree')}</span></button>` : '';
      return `<li class="nw-place ${esc(p.kind)}${on ? ' on' : ''}">${icon(PLACE_ICON[p.kind] || 'lock')}<span>${esc(placeWords(n, p))}</span>${btn}</li>`;
    }).join('');
    // nothing to free: one plain line (2.1.17: with a look's places, not a dead end: taking the look off makes room, the steps say so)
    const none = list.some(p=>p.free || p.kind === 'empty' || p.kind === 'unused') ? ''
      : `<p class="nw-place-none" role="note">${esc(list.every(p=>p.kind === 'game') ? tv('nwNoFreeGame', {m}) : lookIn(n) ? tv('nwNoFreeLook', {m}) : tv('nwNoFree', {who:WHO[n], m}))}</p>`;
    return `<div class="nw-places" id="nw-places"><b>${x('nwPlHead', {m})}</b><ul>${rows}</ul>${none}</div>`;
  }
  // 2.1.17 (the owner, 2026-12-20: "Just fix it"): with no room left, what to do in numbered steps with the real button names: free a
  // place below (only where the engine says it is safe), or take a Character Swap look off, then "Put it on" again. Nothing to do
  // (the game's own drawing data, a story outfit's ...): no steps, the list's plain line says so
  function roomHowHtml(n) {
    if (!listShown(n)) return '';
    const can = (save(n)?.places || []).some(p=>p.free), look = lookIn(n);
    if (!can && !look) return '';
    const steps = [can ? x('nwRoomHow1') : '', look ? x(can ? 'nwRoomHow2' : 'nwRoomHowLook', {who:WHO[n]}) : '', x('nwRoomHow3')].filter(Boolean);
    return `<div class="ch-steps nw-roomhow" id="nw-roomhow"><p class="ch-bsub">${x('nwRoomHowTitle')}</p><ol>${steps.map(s=>`<li>${s}</li>`).join('')}</ol></div>`;
  }
  function sayHtml(n) {
    const stop = why(n), left = room(n);
    if (stop) return `<p class="nwp-say bad" id="nw-say" role="status">${icon('alert')}<span>${esc(stop)}</span></p>`;
    const line = left > 0 ? tv('nwRoom', {n:left, who:WHO[n], m:placesOf(n)}) : tv(pick[n].size ? 'nwNoRoomPick' : 'nwNoRoom', {who:WHO[n], m:placesOf(n)});
    return `<p class="nwp-say${left > 0 ? '' : ' full'}" id="nw-say" role="status">${trial()}<span>${esc(line)}</span></p>`;
  }
  // 2.1.17 (the owner, 2026-12-20: "we need explanation ... do this, then do this"): the steps, the real button names in quotes,
  // the game's step last (Help & errors has the same: faqA_ed_npcclothes)
  const howTo = () => `<div class="nw-howto" id="nw-howto"><p class="ch-bsub">${x('nwHowTitle')}</p><ol>${['nwHow1', 'nwHow2', 'nwHow3', 'nwHow4', 'nwHow5'].map(k=>`<li>${x(k)}</li>`).join('')}</ol></div>`;
  function pane() {
    fresh();
    if (!ctx.file()) return '';
    if (!S.data) {
      if (ctx.shown()) load();
      return `<div class="nwp" id="nw-page">${S.error ? `<div class="bx-none">${icon('alert')}<b>${esc(S.error)}</b></div>` : `<p class="nwp-say" role="status">${trial()}<span>${x('nwLoading')}</span></p><div class="bx-grid nwp-grid" aria-busy="true">${'<div class="cl-skel skeleton"></div>'.repeat(8)}</div>`}</div>`;
    }
    const n = whoNow();
    // 2026-12-24 Custom Build (the owner: "name Lucia and Jason like female and male"): Female / Male on the two buttons
    const sex = w => { const v = typeof ctx.t === 'function' ? ctx.t(w ? 'nlMale' : 'nlFemale') : ''; return typeof v === 'string' && v && !/^nl(?:Fe)?[Mm]ale$/.test(v) ? v : WHO[w]; };
    const who = [0, 1].map(w=>`<button type="button" class="cl-w${w === n ? ' on' : ''}" data-action="nwWho" data-who="${w}" aria-pressed="${w === n}">${ctx.face ? ctx.face(w) : ''}${esc(sex(w))} <small>${pick[w].size ? '+' + pick[w].size : ''}</small></button>`).join('');
    const search = `<div class="bx-search">${icon('search')}<input id="nw-q" type="search" placeholder="${x('nwSearch')}" aria-label="${x('nwSearch')}" autocomplete="off" spellcheck="false" value="${esc(S.q)}">${S.q ? `<button type="button" class="cl-x" data-action="nwQClear" aria-label="${x('nwQClear')}">${icon('x')}</button>` : ''}</div>`;
    return `<div class="nwp" id="nw-page"><div class="bx-top cl-top nwp-top"><div class="cl-who" role="group" aria-label="${esc(t('whoLabel'))}">${who}</div>${search}</div>${tabsHtml(n)}${sayHtml(n)}${roomHowHtml(n)}${legsHtml(n)}${placesHtml(n)}`
      + `<div class="bx nwp-bx"><div class="bx-side nwp-side" id="nw-groups" role="group" aria-label="${x('nwGroups')}">${groupsHtml(n)}</div><div class="bx-main" id="nw-main">${mainHtml(n)}</div></div></div>`;
  }
  // its group among the Clothes page's groups (the page's own look: an icon, the name, how many pieces): it opens the tab
  function chip() {
    fresh();
    if (!S.data && ctx.file() && ctx.shown()) load();
    const all = [0, 1].reduce((a, n)=>a + offers(n).length, 0), n = count();
    return `<i class="cl-div" aria-hidden="true"></i><button type="button" class="bx-cat nw-cat" data-action="nwOpen" title="${x('nwTitle')}">${icon('users')}<span>${x('nwTitle')} <b class="trial-chip">${esc(t('trialTag'))}</b></span><small>${n ? `<b class="nw-n">+${n}</b> ` : ''}${all}</small></button>`;
  }
  // the code card of the Clothes page's search, for a code of one of these pieces ('' for any other code)
  function codeCard(n, hex) {
    const kit = String(hex || '').toLowerCase();
    if (!/^[0-9a-f]{8}$/.test(kit)) return '';
    if (!S.data) { if (ctx.shown()) load(); return ''; }
    const p = piece(kit);
    if (!p) return '';
    const f = figOf(n, kit), mine = offers(n).some(o=>o.kit === kit), on = f ?? pick[n].has(kit), now = f === null && onNow(n, kit), stop = ctx.blocked() || (f === null && (!!why(n) || (!on && !now && roomFor(n, p) < 1)));
    // 2.1.8 (a user on Lucia searched Dook's jeans): one button switches to the character the piece is made for (the page's own wardWho)
    const act = !mine ? `<p class="muted small">${x('nwSwitch', {who:WHO[1 - n]})}</p><div class="code-row"><button type="button" class="row-btn primary" data-action="wardWho" data-who="${1 - n}">${icon('user')}<span>${x('nwToWho', {who:WHO[1 - n]})}</span></button></div>`
      : now && !on ? `<p class="nw-onsave">${icon('check')}<span>${x('nwOnSave', {who:WHO[n]})}</span></p>`   // 2.1.10 (the owner): said plainly
      : `<div class="code-row"><button type="button" class="row-btn${on ? '' : ' primary'}" data-action="nwPick" data-kit="${esc(kit)}" data-who="${n}" aria-pressed="${on}" ${stop && !on ? 'disabled' : ''}>${icon(on ? 'undo' : 'plus')}${x(on ? 'nwBack' : 'nwPut')}</button></div>${why(n) ? `<p class="inline-error">${esc(why(n))}</p>` : took(n)}`;
    const art = artOf(kit) && ctx.pic ? picOf(p.inv === 0 ? 0 : 1, p, GROUP_ICON[p.group] || 'shirt') : '';   // 2.1.11: its picture, where there is one
    return `<div class="code-card on nw-code"><span class="code-i${art ? ' nw-code-pic' : ''}" aria-hidden="true">${art || icon('shirt')}</span><div class="code-main"><b>${esc(p.name)} ${trial()}</b>`
      + `<small>${x('nwCode', {code:kit.toUpperCase()})} · ${esc(tv('nwWornBy', {who:wornBy(p)}))} · ${x('nwTitle')}</small><p class="small nw-say">${x('nwSay')}</p>${act}${mine && n === 1 && p.slims && !now && slimOk() ? legsLine() : ''}<small class="muted">${x('nwCredit')}</small></div></div>`;
  }
  // 2.1.10 (the owner: "why it's taking me to another section"): the Create page's item ID box puts the piece on right there,
  // with the same picks as this tab (Prepare changes sends them). The save's pieces are read now if they are not yet; null:
  // the code is none of these pieces (the box then says what it said before)
  function idLine(n, hex) {
    const kit = String(hex || '').toLowerCase();
    if (!/^[0-9a-f]{8}$/.test(kit) || !ctx.file()) return null;
    fresh();
    if (!S.data) { load(); return S.error ? `<p class="inline-error">${esc(S.error)}</p>` : `<p class="muted small" aria-busy="true">${x('nwLoading')}</p>`; }
    const p = piece(kit);
    if (!p || !offers(n).some(o=>o.kit === kit)) return null;
    const f = figOf(n, kit), on = f ?? pick[n].has(kit), now = f === null && onNow(n, kit), stop = f === null ? stopWhy(n, on, now, p) : ctx.blocked() ? t('nwBusy') : '';
    if (now && !on) return `<p class="nw-onsave">${icon('check')}<span>${x('nwOnSave', {who:WHO[n]})}</span></p>`;
    const say = on ? `<p class="nw-picked">${icon('check')}<span>${x('nwPickedSay')}</span></p>` : stop ? `<p class="inline-error">${esc(stop)}</p>` : took(n);
    return `<div class="code-row nw-idrow"><button type="button" class="row-btn${on ? '' : ' primary'}" data-action="nwPick" data-kit="${esc(kit)}" data-who="${n}" aria-pressed="${on}" ${stop && !on ? 'disabled' : ''}>${icon(on ? 'undo' : 'plus')}${x(on ? 'nwBack' : 'nwPut')}</button></div>${say}${n === 1 && p.slims && slimOk() ? legsLine() : ''}`;
  }
  function click(action, el) {
    if (action === 'nwOpen') { ctx.go?.(); return true; }   // the Clothes page's group: the NPC clothes tab
    if (action === 'nwWho') { S.who = Number(el.dataset.who) === 0 ? 0 : 1; S.group = 'all'; ctx.render(); return true; }
    if (action === 'nwGroup') { S.group = el.dataset.group || 'all'; ctx.render(); return true; }
    if (action === 'nwQClear') { S.q = ''; S.group = 'all'; ctx.render(); ctx.focus?.('nw-q'); return true; }
    if (action === 'nwLegs') { if (!ctx.blocked() && save(1)?.legsBack) S.legs = !legsOn(); ctx.render(); return true; }
    if (action === 'nwFree') {                // 2.1.15: one place freed when the user prepares; pressed again: not
      const n = Number(el.dataset.who) === 0 ? 0 : 1, kit = String(el.dataset.kit || '');
      const p = (save(n)?.places || []).find(q=>q.kit === kit);
      if (!ctx.blocked() && p) { if (frees[n].has(kit)) frees[n].delete(kit); else if (p.free && !pick[n].has(kit)) frees[n].add(kit); }
      ctx.render();
      return true;
    }
    if (action !== 'nwPick' && action !== 'nwOutfit') return false;
    const n = Number(el.dataset.who) === 0 ? 0 : 1;
    if (ctx.blocked() || !S.data) return true;
    if (ctx.fig) {   // 2026-12-23 HOOKS (BRIDGE): the studio's figure (false: not in the studio, as before)
      const o = action === 'nwOutfit' ? (S.data.offers?.outfits || []).find(f=>f.id === el.dataset.id && f.inv === n) : null, kit = String(el.dataset.kit || '').toLowerCase();
      const kits = o ? o.pieces.map(q=>({kit:q.kit, state:q.state})) : action === 'nwPick' && piece(kit) ? [{kit, state:'44e21c90'}] : [];
      if (kits.length && ctx.fig(n, kits, o ? t('nwO_' + o.id) || o.name : piece(kit)?.name || '')) return true;
    }
    if (action === 'nwPick') {
      const kit = el.dataset.kit;
      if (pick[n].has(kit)) pick[n].delete(kit);
      else if (!why(n) && (roomFor(n, piece(kit)) > 0 || onNow(n, kit))) put(n, kit, '44e21c90');
    } else {
      const o = (S.data.offers?.outfits || []).find(f=>f.id === el.dataset.id && f.inv === n);
      if (o && !why(n)) {
        const all = o.pieces.every(p=>pick[n].get(p.kit) === p.state || (onNow(n, p.kit)?.state === p.state && !pick[n].has(p.kit)));
        if (all) for (const p of o.pieces) pick[n].delete(p.kit);
        else for (const p of o.pieces) put(n, p.kit, p.state);
      }
    }
    ctx.render();
    return true;
  }
  // the search box: only the groups and the cards are drawn again, never the box itself (typing goes on, Asian keyboards too)
  function input(el) {
    if (el?.id !== 'nw-q') return false;
    S.q = String(el.value || '').slice(0, 60); S.group = 'all';
    const n = whoNow();
    if (ctx.part) { ctx.part('nw-groups', groupsHtml(n)); ctx.part('nw-main', mainHtml(n)); } else ctx.render();
    return true;
  }
  // (2026-12-23 BRIDGE #8: count(n) of one character, for the studio that shows one at a time; count() both)
  const count = n => n === 0 || n === 1 ? pick[n].size + (n === 1 && legsOn() ? 1 : 0) + frees[n].size : pick[0].size + pick[1].size + (legsOn() ? 1 : 0) + frees[0].size + frees[1].size;
  const body = () => [...[0, 1].flatMap(n=>[...pick[n]].map(([kit, state])=>({inv:n, kit, state}))), ...(legsOn() ? [{inv:1, legs:'own'}] : []),
    ...[0, 1].flatMap(n=>[...frees[n]].map(kit=>({inv:n, free:kit})))];
  function review() {
    return [0, 1].map(n=>pick[n].size ? `<li><span>${x('nwReview', {who:WHO[n]})} <small>· ${[...pick[n].keys()].map(k=>esc(piece(k)?.name || k.toUpperCase())).join(', ')} <span class="trial">${esc(t('reviewTrial'))}</span></small></span><span class="mono"><b>${pick[n].size}</b></span></li>`
      + (room(n) < 0 ? `<li class="basket-items tt-warn"><span>${esc(WHO[n])}: ${x('nwFull')}</span></li>` : '') : '').join('')
      + (legsOn() ? `<li><span>${x('nwLegsBack', {who:WHO[1]})} <small><span class="trial">${esc(t('reviewTrial'))}</span></small></span><span class="mono"><b>1</b></span></li>` : '')
      + [0, 1].map(n=>frees[n].size ? `<li><span>${x('nwFreeReview', {who:WHO[n]})} <small>· ${[...frees[n]].map(k=>esc(piece(k)?.name || k.toUpperCase())).join(', ')} <span class="trial">${esc(t('reviewTrial'))}</span></small></span><span class="mono"><b>${frees[n].size}</b></span></li>` : '').join('');
  }
  function clear() { pick[0].clear(); pick[1].clear(); S.legs = false; frees[0].clear(); frees[1].clear(); }
  function reset() { clear(); S.for = ''; S.data = null; S.error = ''; S.loading = false; S.q = ''; S.group = 'all'; }
  // 2.1.11 (the owner: "make the 3D like of the jeans on him"): what the Create page's 3D figure needs. picks(n): the pieces
  // picked for that character, [{kit, state, slot, name, group}] (they go on over what is worn now, one per slot, as the engine
  // puts them on); name(kit): a piece's name ('' while the list is not read: it is read then); pic(n, hex): its picture as the page draws it, ''
  // when there is none (the item ID box keeps its icon then)
  const picks = n => [...pick[n === 0 ? 0 : 1]].map(([kit, state])=>{ const p = piece(kit); return p ? {kit, state, slot:p.slot, name:p.name, group:p.group} : null; }).filter(Boolean);
  const name = kit => { const p = piece(String(kit || '').toLowerCase()); if (!p && !S.data && ctx.file()) load(); return p?.name || ''; };   // read once when needed
  function pic(n, hex) {
    const kit = String(hex || '').toLowerCase(), p = piece(kit) || {kit, pic:null};
    return /^[0-9a-f]{8}$/.test(kit) && artOf(kit) ? picOf(n === 0 ? 0 : 1, p, GROUP_ICON[p.group] || 'shirt') : '';
  }
  // 2026-12-22 HOOK for Fix it for me (ui/fixit.js, app.js): the picks as they are, and back exactly so (its Undo); piece(kit): {slot, states, free?} or null
  const state = () => ({pick:pick.map(m=>[...m]), frees:frees.map(f=>[...f]), legs:!!S.legs});
  function restore(v) { if (!v) return; [0, 1].forEach(n=>{ pick[n].clear(); for (const [k, st] of v.pick?.[n] || []) pick[n].set(k, st); frees[n].clear(); for (const k of v.frees?.[n] || []) frees[n].add(k); }); S.legs = !!v.legs; }
  const info = kit => { const p = piece(String(kit || '').toLowerCase()); return p ? {...p} : null; };
  return {pane, chip, codeCard, idLine, click, input, count, body, review, clear, reset, picks, name, pic, state, restore, info, offers, load};   // (offers, load: 2026-12-23 HOOKS, the studio's one search, ui/search-all.js)
};
