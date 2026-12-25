'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// WEAR IT NOW, everything together (2.2.0, Trial; the owner, 2026-12-21: "everything have to stick to the NPC"; the boxes by the figure:
// "whatever we equip, we can see straight away ... he can press unequip, it will go away ... and then there is a plus"). Three parts;
// nothing here asks the engine or writes a save:
//   const LW = window.LookWear(ctx)    the basket. For each character: the pieces that go on, the ones that come off, and whether all
//        other clothes come off. LW.body() is /api/patch's 'wearNow' (engine/wear_now.py); LW.review(n) its line in the Review;
//        LW.set(n, want | null) -> what was asked before (so a refused one can be put back); drop(n, id), has, count, info, reset
//   LookWear.over(base, picks, o)      which of the clothes worn stay on under the picks: the engine's own rules (wear_now._plan), so
//        the figure, the boxes and the list show what the save will hold. The engine checks every bit of it again
//   LookWear.boxOf(piece), .boxes(h, list, o)   the boxes beside the figure: one a place, with the piece's picture, a small x that takes
//        it off, a plus that opens its section, and a card with every piece of that place, each with its share code (Copy code) and a
//        field to paste one ("Replace with a code"; o.field: its HTML, or (box, something is on) => HTML); o.tip: what a pasted code gave, by the
//        box it belongs to (ui/any-piece.js makes both)
(() => {
  const HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90', MOST = 60, NONE = '00000000', UNDER = new Set(['75eb6957', '3edc3c10']);

  // ---- the rules ---------------------------------------------------------------------------------------------------------------
  // base, picks: [{id, slot (the wardrobe place, 8 hex, or null), lay (tights and underwear share one place)}]; o {off: [ids], only,
  // fit: {never, one} (engine/outfit_catalog.py: places the game never wears together)}. A piece of base goes when it is taken off,
  // when only the picks stay (underwear and bras stay on then), or when a pick sits at its place or at one that never goes with it.
  // A piece whose place is not known
  // stays (never guessed), and one that is picked again counts as the pick
  // hits: '' (both can be worn), 'same' (one place) or 'never' (the game never wears the two together)
  const never = (a, b, fit) => [...(fit?.never || []), ...(fit?.one || [])].some(x=>x && ((x.a === a && x.b === b) || (x.a === b && x.b === a)));
  //
  // 2026-12-24 ANY PIECE OF THE LIST (Custom Build; the owner: "I want all the pieces to work", "easily remove, put, change"): a piece can also say
  // place: its place in the game's own list (8 hex digits; ui/npc-data.js card.cat), stack: it goes on beside what sits at its place (the page's
  // "Stack on top"), animal: whose piece it is, full: a full animal body, mate: this whole body comes with its own head and hair. Measured over the
  // 17,291 outfits the game wears itself: never two pieces of one place; clothes: one a wardrobe place (tights go under underwear, a bra under a
  // base top); accessories of two places go together (a cap and a headband, a watch and a bangle, every kind of earring); a whole body (the
  // old-style ones, 8821ab7c) takes the place of head, hair, body and all clothes; a full animal of everything that is not that animal's.
  // 'body': gone for such a body, or such a body gone for a piece it can't be worn with. Without places every answer is the one of before.
  // The engine follows the very same rule (engine/anywear.py; seats(d) takes its lists, so the two can't differ)
  const WHOLE = '8821ab7c', FULL = 'ac82ad6b';
  const HEADS = ['378ad10c', 'ea24b45e', '864b03ae', '50fa3613', '44d2709f', '1a19ee85', 'f693cf81', '129c4311', '7c50ad43', '0242a48f', '83a664e7', '637bc818', '96edae5c', '37ffddaf'];
  const SEATS = {heads:new Set(HEADS), takes:new Set([...HEADS, '3817131d', '44925bfd', '596dbab8', '565051d5', '908852af']), pairs:[['864b03ae', '37ffddaf']],
    clothes:new Set(['025dd593', 'f3c4b861', '022bd537', '106d71ba', '7b3af719', '85fc2386', '1023711e', '2d09b655', '3edc3c10', '75eb6957', '74b680fb', 'f3d6b88d', '9fd13851']),
    together:[['34596ce1', 'a997270c'], ['4e347dc1', '768bc00a'], ['4e347dc1', 'b26e035d']],
    one:{slot:'1023711e', of:'7b3af719', places:['e067789f', 'ac82ad6b']}};      // (2026-12-25 a dress has the trousers' slot but is worn like a one-piece: the old top came through it)
  const oneSlot = x => x.slot === SEATS.one.of && SEATS.one.places.includes(x.place) ? SEATS.one.slot : x.slot;
  function seats(d) {                                   // the engine's own lists (/api/outfit_studio 'wear.seats'), once they are here
    if (!d || SEATS.from === d) return; SEATS.from = d;
    const ids = l => Array.isArray(l) ? l.filter(x=>HEX8.test(x)) : [], two = l => Array.isArray(l) ? l.filter(x=>Array.isArray(x) && x.length === 2 && x.every(y=>HEX8.test(y))) : [];
    if (ids(d.clothes).length) SEATS.clothes = new Set(ids(d.clothes));
    if (two(d.together).length) SEATS.together = two(d.together);
    if (two(d.pairs).length) SEATS.pairs = two(d.pairs);
    if (ids(d.whole?.takes).length) SEATS.takes = new Set([...HEADS, ...ids(d.whole.takes)]);
    if (HEX8.test(d.onePiece?.slot || '') && ids(d.onePiece?.places).length) SEATS.one = {slot:d.onePiece.slot, of:d.onePiece.of, places:ids(d.onePiece.places)};
  }
  const pair = (L, a, b) => L.some(x=>(x[0] === a && x[1] === b) || (x[0] === b && x[1] === a));
  const under = (x, body, newer) => (SEATS.takes.has(x.place) || SEATS.clothes.has(x.slot)) && !(body.mate && !newer && SEATS.heads.has(x.place));
  function hits(x, p, fit) {                            // x is there, p comes
    const a = x.place || '', b = p.place || '';
    if (x.one && p.one) return '';                      // (2026-12-24 one person's own pieces: together as that person wears them)
    if ((p.full && !x.animal) || (x.full && !p.animal)) return 'body';
    if (b === WHOLE && a !== WHOLE && under(x, p, true)) return 'body';
    if (a === WHOLE && b !== WHOLE && under(p, x, false)) return 'body';
    if (a && a === b) return p.stack ? '' : 'same';
    if (a && b && pair(SEATS.pairs, a, b)) return 'same';
    if (!x.slot || !p.slot) return '';
    if (x.slot === p.slot) return x.lay && p.lay && x.lay !== p.lay ? '' : !a || !b ? 'same' : SEATS.clothes.has(x.slot) && !pair(SEATS.together, a, b) ? 'same' : '';
    return never(x.slot, p.slot, fit) || never(oneSlot(x), oneSlot(p), fit) ? 'never' : '';
  }
  function over(base, picks, o = {}) {
    const off = new Set(o.off || []), mine = new Set(picks.map(p=>p.id)), hold = new Set(o.hold || []);      // (hold: 2026-12-24 own pieces 'only' leaves on)
    const stay = [], gone = [];
    for (const x of base) {
      if (mine.has(x.id)) continue;
      const only = o.only && !UNDER.has(x.slot) && !hold.has(x.id), p = off.has(x.id) || only ? null : picks.find(y=>hits(x, y, o.fit));
      if (off.has(x.id) || only || p) gone.push({...x, why:off.has(x.id) ? 'off' : only ? 'only' : hits(x, p, o.fit), by:p?.id || ''}); else stay.push(x);
    }
    return {stay, gone};
  }

  // ---- the boxes beside the figure -----------------------------------------------------------------------------------------------
  // id, side, icon, the wardrobe places in it (engine/outfit_builder.py's places); part: a box of no wardrobe place (the Look builder fills
  // it: hair, beard, eyes, teeth, tattoos, the body). 2026-12-22 Character Studio (the owner: "teeth, earpods, eyeballs ... did you put
  // them also like sections next to the character? The earrings, what are the earpods?"): 22 boxes, from the head down on both sides, two
  // columns a side; earrings (and piercings, the same place 5f8d7725) and earbuds or headphones (1078a25f) are two places of the game,
  // both can be worn together, so they are two boxes. 2026-12-23 Face first (the owner: "Easy way to remove any NPC we switched"): who is on, with
  // its x; the jacket went to the top's side for it (eleven boxes on both sides, Jason's beard makes twelve)
  const GEAR = Object.freeze([
    ['face', 'l', 'user', [], 1], ['hat', 'l', 'cap', ['a037e99f', '54c8d2be']], ['hair', 'l', 'hair', [], 1], ['mask', 'l', 'mask', ['31ef8d0c']], ['glasses', 'l', 'glasses', ['671df70d']],
    ['eyes', 'l', 'eye', [], 1], ['beard', 'l', 'beard', [], 1], ['teeth', 'l', 'tooth', [], 1], ['makeup', 'l', 'lips', [], 1], ['earrings', 'l', 'earring', ['5f8d7725']], ['earbuds', 'l', 'headphones', ['1078a25f']],
    ['neck', 'l', 'gem', ['a94cdcc3']],
    ['jacket', 'r', 'jacket', ['022bd537', '106d71ba', 'f3d6b88d']], ['top', 'r', 'shirt', ['025dd593', 'f3c4b861', '1023711e']], ['tattoos', 'r', 'ink', [], 1],
    ['gear', 'r', 'shield', ['9fd13851']], ['hands', 'r', 'glove', ['f5da1b9e']], ['wrist', 'r', 'clock', ['01add2ee', '0c065c44']], ['rings', 'r', 'ring', ['259c49af']],
    ['legs', 'r', 'trousers', ['7b3af719', '69705384']], ['under', 'r', 'briefs', ['75eb6957', '3edc3c10', '2d09b655', '74b680fb']], ['shoes', 'r', 'shoe', ['85fc2386']]]
    .map(([id, side, icon, slots, part])=>Object.freeze({id, side, icon, slots:Object.freeze(slots), part:!!part})));
  // (2026-12-23 SHELF, the owner's wish FRAME-1: every worn thing in a box: the shops' make-up has its own box, nail polish is in Gloves,
  // brows and lashes in Hair; the body has no box: "Body sliders" under the figure opens our Body Sliders, the owner, 2026-12-23)
  const ROWS = 6;                                       // rows a side (two boxes a row): the same on the left and the right
  const BY_SLOT = new Map(GEAR.flatMap(g=>g.slots.map(s=>[s, g.id])));
  const BY_CAT = {hats:'hat', masks:'mask', glasses:'glasses', tops:'top', jackets:'jacket', bottoms:'legs', shoes:'shoes', gloves:'hands', under:'under', full:'top'};
  const BY_SUB = {ears:'earrings', earrings:'earrings', earbuds:'earbuds', headphones:'earbuds', neck:'neck', neckwear:'neck', wrist:'wrist', watches:'wrist', bracelets:'wrist', rings:'rings', socks:'under', masks:'mask'};
  // the boxes' own little pictures where the app has none (24 x 24, lines in the colour of the text, as ui/app.js ICONS)
  const ICON = {eye:'<path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="3"/>',
    brow:'<path d="M3 13.5c2.5-3.5 6-5 9.5-5 3.300 0 6 1.200 8.500 3.500"/><path d="M4.500 16c2.300-2.400 5-3.500 8-3.500 2.500 0 4.700.8 6.500 2.300"/>',   // 2026-12-23 SHELF: an eyebrow, a nose (piercings, brows)
    nose:'<path d="M12 3c-.5 4-2.500 8-4.500 11.500-.6 1.100.1 2.500 1.400 2.500H10"/><path d="M14 17h.6c1.300 0 2-1.400 1.400-2.500-.8-1.400-1.500-2.800-2-4.300"/><path d="M8.500 20.500c1 .9 2.200 1.300 3.500 1.300s2.500-.4 3.500-1.300"/>',
    tooth:'<path d="M7 3.5c-2.5 0-4 2-4 4.500 0 3 1.500 4 2 6.500.5 2.500.8 6 2.500 6 1.500 0 1.500-4 3-5.500h3c1.500 1.500 1.500 5.500 3 5.500 1.700 0 2-3.500 2.500-6 .5-2.500 2-3.500 2-6.500 0-2.500-1.500-4.500-4-4.500-2 0-3 1-5 1s-3-1-5-1z"/>',
    earring:'<path d="M12 3v3"/><circle cx="12" cy="7.5" r="1.5"/><path d="M12 9l-4.500 7a4.500 4.500 0 0 0 9 0z"/>',
    ring:'<circle cx="12" cy="14.5" r="6"/><path d="M9.500 8.500l1-3.500h3l1 3.500"/>', ink:'<path d="M5 19c4-1 5-4 5-7s2-6 6-7c1 3-1 6-3 7s-3 3-2 7"/><path d="M4 21h8"/>',
    body:'<circle cx="12" cy="4.5" r="2"/><path d="M6 9h12M12 9v5M9 22l3-8 3 8M8 9l-1.500 6M16 9l1.500 6"/>', nail:'<path d="M8 21V9a4 4 0 0 1 8 0v12"/><path d="M10 9.500a2 2 0 0 1 4 0V13h-4z"/>',
    lips:'<path d="M3 12c2.500-3 4.500-4 6-4 1.200 0 2 .8 3 .8S13.800 8 15 8c1.500 0 3.500 1 6 4-2.500 3-5.500 5-9 5s-6.500-2-9-5z"/><path d="M3 12h18"/>',
    palette:'<path d="M12 3a9 9 0 1 0 0 18c1.500 0 2-1 2-2s-1-1.500-1-2.500 1-1.500 2-1.500h2a4 4 0 0 0 4-4c0-4.500-4-8-9-8z"/><circle cx="7.500" cy="11" r="1.200"/><circle cx="11" cy="7" r="1.200"/><circle cx="15.500" cy="8" r="1.200"/>',
    paw:'<circle cx="7" cy="9" r="1.800"/><circle cx="12" cy="6.500" r="1.800"/><circle cx="17" cy="9" r="1.800"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5c0 2-2 2.500-4 2.500S8 19 8 17z"/>',
    bag:'<path d="M5 8h14l-1 13H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>', watch:'<circle cx="12" cy="12" r="5"/><path d="M9 7l1-4h4l1 4M9 17l1 4h4l1-4M12 10v2l1.500 1"/>'};
  const iconOf = (h, name) => ICON[name] ? `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${ICON[name]}</svg>` : h.icon(name);
  // the box of a piece {slot, cat, sub}: a mask by its kind (masks share the hats' places), else by its wardrobe place, else by its kind
  // (LIVE F7, 2026-12-22: a dress sits at the legs' place but is a whole outfit: the Top box; nail polish is on the hands: the Gloves box, there is no Nails box)
  const NAILS = new Set(['908ce235', '6d815602']);
  // 2026-12-24 (seen live: a person's hair, teeth, brows and lashes stood in "Gear", 7 of them): a piece of the head has no wardrobe place, its box goes by the
  // game's own place of it (engine/headcodes.py PLACES)
  const BY_PLACE = {'378ad10c':'face', ea24b45e:'eyes', f87ba513:'eyes', '864b03ae':'hair', '50fa3613':'hair', '37ffddaf':'hair', '7c50ad43':'hair', '0242a48f':'hair', '83a664e7':'hair', '637bc818':'hair', '44d2709f':'beard', '1a19ee85':'beard',
    f693cf81:'beard', '129c4311':'beard', '96edae5c':'teeth', b1b19590:'teeth', '9f7ce58f':'makeup', d45cc3ce:'makeup', '424f80a0':'makeup', '8cbffd53':'makeup', b7f3eca1:'hands', c9469a2b:'hands', '775184b7':'hair', a228cc57:'hair', '904bb7ce':'hair', '13cf4b00':'hair'};
  const boxOf = p => BY_PLACE[p?.place] || (p?.cat === 'ink' ? 'tattoos' : p?.cat === 'masks' || p?.sub === 'masks' ? 'mask' : p?.cat === 'full' || p?.sub === 'dresses' || p?.sub === 'jumpsuits' ? 'top' : NAILS.has(p?.slot) || /\bnails?\b|fingernail|toenail/i.test(p?.name || '') ? 'hands'
    : BY_SLOT.get(p?.slot) || BY_SUB[p?.sub] || BY_CAT[p?.cat] || 'gear');
  // list: [{id, name, box, src: 'pick' | 'now' | 'look', tag, pic (HTML), share: it has a code, take: [action, data attributes] (2026-12-22: the
  // boxes of no wardrobe place say how theirs comes off; else lkbTakeOff by its id), keep: it can't come off here, btn: [action, word, data]
  // one button of its own}]; o {open: the box whose card is open, off: nothing can be pressed, gone: [{id, name,
  // box, tag, back: it can be put back}], add: box -> whether a section has pieces for it, hide: [boxes this character
  // has none of (a beard on Lucia)], who, made: {id, code} the code copied last, field: the paste field (HTML), tip: {box ('': in the
  // middle), name, html}}
  function boxes(h, list, o = {}) {
    const e = h.esc, hide = new Set(o.hide || []), G = GEAR.filter(g=>!hide.has(g.id)), by = new Map(G.map(g=>[g.id, []])), out = new Map(G.map(g=>[g.id, []])), dis = o.off ? ' disabled' : '';
    for (const p of list) (by.get(p.box) || by.get('gear'))?.push(p);
    for (const p of o.gone || []) (out.get(p.box) || out.get('gear'))?.push(p);
    const word = g => h.t('wnG_' + g.id), takeOf = p => p.take ? `data-action="${e(p.take[0])}" ${p.take[1] || ''}` : `data-action="lkbTakeOff" data-id="${e(p.id)}"`;
    const box = (g, i) => {
      const P = by.get(g.id), p = P[P.length - 1], name = word(g), open = o.open === g.id, can = !!P.length || !!out.get(g.id).length || !!o.field || (o.add ? o.add(g.id) : true);
      const say = P.length ? `${name}: ${P.map(x=>x.name).join(', ')}` : `${name}: ${h.t('wnAdd')}`;
      // 2026-12-23 (the owner: "there is have to be like a small X on top. When I press the X, it will remove her necklace ... then there will be like a plus"):
      // the x of a box with several pieces takes all of them off that can come off here (lkbGearOff), in one step
      const goes = P.filter(y=>!y.keep && !y.btn), xs = goes.map(y=>y.name).join(', ');
      // 2026-12-23 (the owner: "Whenever I click on something, I get this like copy code, take off, lock ... how can we fix it so it doesn't keep
      // popping out"): a click opens the box's shelf and nothing pops up; the card (Copy code, Take off, colours, Lock, the paste field) comes with
      // a right click on the box or its three dots at the bottom (2026-12-23, the owner: "there are gonna be 3 dots, yes, down below"). A box whose pieces
      // have no shelf opens the card, as before
      const has = P.length || out.get(g.id).length, shelf = o.add ? o.add(g.id) : true, tip = shelf && !p?.btn ? `${say}\n${h.t(has ? 'wnMenu' : 'wnMenuEmpty')}` : say;
      return `<div class="lkg-box${P.length ? ' on' : ''}${P.some(y=>y.src === 'pick') ? ' new' : ''}${open || o.tip?.box === g.id ? ' open' : ''}${o.sel === g.id ? ' sel' : ''}${g.part ? ' part' : ''}" id="lkg-${g.id}" style="--i:${i}">`
        + `<button type="button" class="lkg-b" id="lkg-b-${g.id}" data-action="${shelf ? 'lkbGearGo' : 'lkbGear'}" data-g="${g.id}" title="${e(tip)}" aria-label="${e(say)}"${can ? '' : ' disabled'}>`
        + `<span class="lkg-pic" aria-hidden="true">${p ? p.pic || iconOf(h, g.icon) : iconOf(h, g.icon)}</span>${p ? '' : '<i class="lkg-plus" aria-hidden="true">+</i>'}<small>${e(name)}</small></button>`
        + (P.length > 1 ? `<b class="lkg-n" aria-hidden="true">${P.length}</b>` : '')
        + (P.some(y=>y.src === 'pick') ? `<i class="lkg-new" title="${e(h.t('wnNotYet'))}" aria-hidden="true"></i>` : '')
        + (goes.length ? `<button type="button" class="lkg-x" ${P.length === 1 ? takeOf(p) : `data-action="lkbGearOff" data-g="${g.id}"`} title="${e(`${h.t('wnTake')}: ${xs}`)}" aria-label="${e(`${h.t('wnTake')}: ${xs}`)}"${dis}>×</button>` : '')
        + (can && !p?.btn ? `<button type="button" class="lkg-m" id="lkg-m-${g.id}" data-action="lkbGear" data-g="${g.id}" aria-expanded="${open}" title="${e(h.t('wnMenuBtn'))}" aria-label="${e(`${name}: ${h.t('wnMenuBtn')}`)}"><i></i><i></i><i></i></button>` : '') + `</div>`;
    };
    // a card beside its box (by its row: up from the lower ones, down from the upper ones)
    const beside = (g, cls, attrs, name, html) => { const at = Math.floor(G.filter(x=>x.side === g.side).indexOf(g) / 2);
      return `<div class="lkg-card ${g.side}${at > ROWS / 2 - 1 ? ' up' : ''}${cls}" ${attrs} role="group" aria-label="${e(name)}" style="--i:${at}">${html}</div>`; };
    const row = (p, g, gone) => {
      const made = !gone && o.made?.id === p.id && o.made.code ? o.made.code : '', id = e(p.id), pid = e(String(p.id).replace(/[^a-z0-9_-]/gi, '-'));
      return `<li class="lkg-row${gone ? ' gone' : ''}${p.src === 'pick' ? ' new' : ''}" id="lkg-r-${pid}"><span class="lkg-pic" aria-hidden="true">${p.pic || iconOf(h, g.icon)}</span><span class="lkg-t"><b>${e(p.name)}</b><small>${e(p.tag || '')}</small>${!gone && /^0x[0-9A-F]{8}$/.test(p.raw || '') ? `<span class="lkg-raw"><code>${e(p.raw)}</code><button type="button" class="lkg-rawcopy" id="lkg-i-${pid}" data-action="lkbCopyId" data-id="${e(p.raw)}" title="${e(h.t('wnCopyId'))}" aria-label="${e(`${h.t('wnCopyId')}: ${p.name}`)}">${h.icon('copy')}</button></span>` : ''}</span>`
        + `<span class="lkg-acts">${gone ? (p.back ? `<button type="button" class="lkb-btn small" data-action="lkbPutBack" data-id="${id}"${dis}>${e(h.t('wnBack'))}</button>` : '')
          : (p.share ? `<button type="button" class="lkb-btn small lkg-copy${made ? ' did' : ''}" id="lkg-c-${pid}" data-action="lkbCopyOne" data-id="${id}" aria-label="${e(`${h.t('wnCopy')}: ${p.name}`)}">${h.icon(made ? 'check' : 'copy')}<span>${e(h.t('wnCopy'))}</span></button>` : '')
            + (p.btn ? `<button type="button" class="lkb-btn small" data-action="${e(p.btn[0])}" ${p.btn[2] || ''}${dis}>${e(p.btn[1])}</button>` : '')
            + (p.keep || p.btn ? '' : `<button type="button" class="lkb-btn small" ${takeOf(p)} aria-label="${e(`${h.t('wnTake')}: ${p.name}`)}"${dis}>${e(h.t('wnTake'))}</button>`) + (p.lock || '')}</span>`
        + (made ? `<code class="lkg-made" id="lkg-made">${e(made)}</code>` : '') + (!gone && p.extra ? `<div class="lkg-extra">${p.extra}</div>` : '') + `</li>`;   // (2026-12-23 FRAME-2: its colours; Lock stands with the other buttons; HTML of the Look builder)
    };
    let card = '';
    const T = o.tip, g = T ? G.find(x=>x.id === T.box) : G.find(x=>x.id === o.open);
    if (T) card = g ? beside(g, ' tip', 'id="xt-tip" data-ap-tip', T.name, T.html) : `<div class="lkg-card tip wide" id="xt-tip" data-ap-tip role="group" aria-label="${e(T.name)}">${T.html}</div>`;
    else if (g) {
      const on = by.get(g.id), gone = out.get(g.id), name = word(g), can = o.add ? o.add(g.id) : true, btn = on.some(p=>p.btn);
      card = beside(g, '', 'id="lkg-card"', name, `<div class="lkg-cardh"><strong>${e(name)}</strong><button type="button" class="lkg-close" id="lkg-close" data-action="lkbGear" data-g="${g.id}" aria-label="${e(h.t('wnClose'))}">×</button></div>`
        + (on.length + gone.length ? `<ul>${on.map(p=>row(p, g, false)).join('')}${gone.map(p=>row(p, g, true)).join('')}</ul>` : `<p class="lkg-none">${e(h.t(g.part ? 'wnEmptyPart' : 'wnEmpty'))}</p>`) + (typeof o.field === 'function' ? o.field(g.id, on.length > 0) : o.field || '')
        + (can && !btn ? `<button type="button" class="lkb-btn small lkg-more" id="lkg-more" data-action="lkbGearAdd" data-g="${g.id}">${h.icon('plus')}<span>${e(h.t(on.length ? 'wnChange' : 'wnAdd'))}</span></button>` : ''));
    }
    const col = s => `<div class="lkg ${s}" role="group" aria-label="${e(h.tv('wnBoxes', {who:o.who || ''}))}">${G.filter(x=>x.side === s).map(box).join('')}</div>`;
    return col('l') + col('r') + card;
  }

  // ---- the basket ----------------------------------------------------------------------------------------------------------------
  // want: {on: [[id, state, {name, slot, box, pic}]], off: [[id, {name, slot, box, pic}]], only}. ctx {esc, t, tv, who: [the names]}
  function basket(ctx) {
    const { esc, t, tv } = ctx, S = [null, null], side = n => n === 1 ? 1 : 0;
    const text = (x, most) => String(x ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, most);
    const about = x => ({name:text(x?.name, 80), slot:HEX8.test(x?.slot || '') ? x.slot : '', box:text(x?.box, 12), pic:/^[a-z0-9_/.-]{1,80}$/i.test(x?.pic || '') ? x.pic : ''});
    function clean(v) {
      if (!v) return null;
      const on = new Map(), off = new Map();
      for (const [id, state, x] of v.on || []) if (HEX8.test(id || '') && on.size < MOST) on.set(id, {...about(x), state:HEX8.test(state || '') && state !== NONE ? state : BASE});
      for (const [id, x] of v.off || []) if (HEX8.test(id || '') && !on.has(id) && off.size < MOST) off.set(id, about(x));
      const w = {on, off, only:v.only === true}, st = (Array.isArray(v.stack) ? v.stack : []).filter(id=>on.has(id));
      if (st.length) w.stack = new Set(st);                                     // (2026-12-24 "Stack on top": only when there is one)
      { const su = (Array.isArray(v.suit) ? v.suit : []).filter(id=>on.has(id)); if (su.length > 1) w.suit = new Set(su); }      // (... and pieces of one outfit the game itself wears together)
      if (v.one === true) { w.one = true; const e = [...new Set((Array.isArray(v.empty) ? v.empty : []).filter(p=>HEX8.test(p || '')))]; if (e.length) w.empty = e; if (typeof v.name === 'string' && v.name) w.name = v.name.slice(0, 80); }      // (2026-12-24 a whole person of the list: engine/anywear.py 'one', 'empty')
      return on.size + off.size ? w : null;
    }
    const give = w => w && {on:[...w.on].map(([id, x])=>[id, x.state, {...x}]), off:[...w.off].map(([id, x])=>[id, {...x}]), only:w.only, ...(w.stack ? {stack:[...w.stack]} : {}), ...(w.suit ? {suit:[...w.suit]} : {}), ...(w.one ? {one:true, empty:[...(w.empty || [])], ...(w.name ? {name:w.name} : {})} : {})};
    const list = m => [...new Set([...m].map(([id, x])=>x.name || id.toUpperCase()))].join(', ');   // (two codes that are one thing, the body's skin: named once)
    const LW = {
      set(n, v) { const was = give(S[side(n)]); S[side(n)] = clean(v); return was; },
      get:n=>give(S[side(n)]),
      has:(n, id)=>{ const w = S[side(n)]; return !!w && (id ? w.on.has(id) || w.off.has(id) : true); },
      drop(n, id) { const w = S[side(n)]; if (!w) return; if (id) { w.on.delete(id); w.off.delete(id); w.stack?.delete(id); if (w.stack && !w.stack.size) delete w.stack; w.suit?.delete(id); if (w.suit && w.suit.size < 2) delete w.suit; } if (!id || !(w.on.size + w.off.size)) S[side(n)] = null; },
      info:(n, id)=>{ const w = S[side(n)], x = w?.on.get(id) || w?.off.get(id); return x ? {...x} : null; },
      count:n=>(n === undefined ? S : [S[side(n)]]).reduce((a, w)=>a + (w ? w.on.size + w.off.size : 0), 0),
      body:()=>[0, 1].filter(n=>S[n]).map(n=>({inv:n, on:[...S[n].on].map(([id, x])=>[id, x.state]), off:[...S[n].off.keys()], only:S[n].only, ...(S[n].stack ? {stack:[...S[n].stack]} : {}), ...(S[n].suit ? {suit:[...S[n].suit]} : {}), ...(S[n].one ? {one:true, ...(S[n].empty ? {empty:[...S[n].empty]} : {})} : {})})),
      review(n) {
        const w = S[side(n)]; if (!w) return '';
        const n1 = w.one && w.name ? [...w.on.values()].filter(x=>!x.colour).length : 0;                              // (2026-12-24 a whole person: their name and how many pieces, not twenty names)
        const said = [n1 ? tv(n1 === 1 ? 'nlnPiece1' : 'nlnPieces', {n:n1}) : w.on.size ? list(w.on) : '', w.off.size ? tv('wnRevOff', {list:list(w.off)}) : '', w.only ? t('wnRevOnly') : ''].filter(Boolean).map(esc).join(' · ');
        return `<li class="basket-wearnow"><span>${esc(n1 ? w.name : tv('wnReview', {who:ctx.who[side(n)]}))} <small>· ${said} <span class="trial">${esc(t('reviewTrial'))}</span></small></span>`
          + `<span class="mono"><b>${[w.on.size ? '+' + w.on.size : '', w.off.size ? '−' + w.off.size : ''].filter(Boolean).join(' ')}</b></span></li>`;
      },
      reset() { S[0] = S[1] = null; }
    };
    return Object.freeze(LW);
  }
  window.LookWear = Object.freeze(Object.assign(ctx=>basket(ctx), {over, hits, seats, SEATS, WHOLE, FULL, boxOf, boxes, GEAR, MOST, ROWS, icon:iconOf}));
})();
