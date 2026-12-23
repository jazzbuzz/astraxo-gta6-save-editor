// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// 2.0.1 Look builder (Trial; the owner, 2026-12-17: "exactly the same, just in our theme", "very clean, very organized, very
// smooth", the figure "not a cheap dummy, something really really nice"). Astra XO by JazzBuzz, GPL-3.0. A sub tab of Looks.
// The page and its flow follow another look tool's, with its maker's permission (credits: NOTICE.md and README, on GitHub
// only; no names in the page). Restyled to this app: ui/look-builder.css.
//
// FOUR PANELS. The slot rail (sections that fold out, and their slots, each with a count and a dot when picked), the shelf (search every
// part, All / Favourites / On the figure, three cards a row, Show more), the figure (3D, the camera bar at the bottom:
// Body, Head, Top, Legs, Feet, Back, Spin) and Your look (Undo, Redo, Clear, the hair colour row, one row a piece with its
// style stepper, colour dots, Lock, Remove and Favourite; Apply to my save, Keep in My looks). The bar on top: Lucia | Jason, Start from now,
// Surprise me, Non-stop, Wild ideas, My looks, Look # (a ready-made look by its number), Photo, Apply to my save, How it works.
//
// WHAT IS OFFERED is what this editor can show and write: Faces & heads and Bodies & monsters are Characters looks
// (engine/characters.py), on the figure with their own head, body and hair (Stage3D's npc option); hair, beards, brows and
// lashes from the barber (Hair editor) and from other characters (ui/look-parts.js); the tattoos the parlours sell, by body part,
// to put on and take off (the Tattoo editor's list, read through ui/body-tattoos.js, on the figure by ui/stage3d-ink.js); tattoos and
// skin of other characters;
// clothes from the Fitting room's catalogue (ui/outfit-catalog.js), costume pieces of other characters too. Nothing 18+.
// The ready-made look numbers: ui/look-builder-data.js (tools/gen_look_builder_data.py).
//
// It keeps a DRAFT and writes nothing itself. "Apply to my save" hands each part to the writer that already does it, so Prepare
// changes writes them with the existing, tested code:
//   a face, an alien or a monster   Characters' own pick (as a click on its card), "with their clothes" as its own switch
//   barber hair, beard, brows, lashes   the Hair editor's basket (basket.hair)
//   tattoos                         the Tattoo editor's picks (basket.tatAdd, tatOff)
//   other characters' parts         ui/look-parts.js (LookParts.set: the same rules as a click on its card)
//   clothes                         ONE free outfit place: the Outfits page's free place (ten at most), the Outfit editor's
//                                   own check (/api/outfit_editor_check), then the Outfits page's put (as Share codes)
// The engine's rules are kept on the page: with a face, no hair or parts for that character in the same upload (a face brings
// its own); barber hair and another character's hair never together.
//
//   window.LookBuilder.pane(h)   the category's HTML        .after(root, h)   mount and feed the figure after each draw
//   .action(name, el, h) -> bool  its lkb* buttons          .input(el, h) -> bool  the search and the Look # box
//   .reset()  another save: drafts and reads go             .words()  its English words (ui/selftest.cjs)
(() => {
  const WHO_KEY = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/, GENERIC = 'cbe62f7c', BASE = '44e21c90', MAX_LOOK = 60, SHOW = 45, HIST = 80;
  const FAV = 'axo.lookBuilder.favs.v1', MINE = 'axo.lookBuilder.mine.v1', MINE_MOST = 40, FOLDS = 'axo.lookBuilder.folds.v1';
  const PIC = /^(?:playas-mandy|characters\/[a-z0-9_]{2,24})\.webp$/, CREDIT = 'cloth';
  const ADULT = /\b(nud(e|ist)|naked|g-?string|thong|lingerie|strip(per|tease)|pasties|topless|bra|bikini|underwear|briefs|panties|boxers)\b/i;
  const ALLOWED = ['unwritten_garment', 'untested_state'];       // what the Outfit editor writes when a place allows costume pieces
  const EN = {name:'Look builder', hint:'Build a look piece by piece on the 3D figure',
    trial:'Trial: keep a backup of your save. Nobody has tried every mix in the game yet.',
    lucia:'Lucia', jason:'Jason', fromNow:'Start from now', surprise:'Surprise me', nonstop:'Non-stop', ideas:'Wild ideas', mine:'My looks',
    lookNo:'Look #', lookNoHelp:'Start from a ready-made look by its number', go:'Go', photo:'Photo', help:'How it works',
    search:'Search every part (press /)', all:'All', favs:'Favourites', fig:'On the figure', more:'Show more ({n})',
    costume:'Costume pieces', costumeHelp:'Pieces only other characters wear. They go in the save, but the game may not show them on you.',
    sec_head:'Head', sec_headgear:'Masks & headgear', sec_tops:'Tops', sec_legs:'Bottoms & feet', sec_hands:'Hands & jewellery', sec_gear:'Armour & gear',
    sec_skin:'Skin & tattoos', sec_npc:'Other characters’ clothes', sec_bodies:'Bodies & monsters',
    s_face:'Faces & heads', s_hair:'Hair', s_beard:'Beards', s_brows:'Brows', s_lashes:'Lashes', s_tattoos:'Others’ tattoos', s_tat:'Tattoo: {place}', s_skin:'Skin details', s_monster:'Aliens & monsters',
    other:'Other', results:'Search results', styles:'{n} styles', worn:'Worn by {list}',
    cam_full:'Body', cam_face:'Head', cam_top:'Top', cam_legs:'Legs', cam_feet:'Feet', cam_back:'Back', cam_spin:'Spin',
    yours:'Your look', undo:'Undo', redo:'Redo', clear:'Clear', count:'{n} pieces on', countOne:'1 piece on', empty:'Pick parts on the left, or press Surprise me.',
    style:'style {k} of {n}', colour:'colour {k} of {n}', prev:'Previous', next:'Next', take:'Remove', lock:'Lock: keep it through Surprise me and Clear', unlock:'Locked: stays through Surprise me and Clear',
    favAdd:'Add to favourites', favDel:'Remove from favourites', hairColour:'Hair colour', beardColour:'Beard colour', minec:'Mine', minecHelp:'Keep the colour the save has',
    tagSave:'goes in your save', tagNoFig:'goes in your save · not on the figure', tagCostume:'costume piece: may not show', tagFace:'face, hair and body', tagFaceOnly:'face and hair',
    faceRule:'A face brings its own hair: hair, beards, brows, lashes, tattoos and skin of others stay as that face has them.',
    nothingHere:'Nothing here for {who}.', noneQ:'Nothing found for “{q}”.', noneFav:'Tap the star on any part to keep it here.', loading:'Loading…', failed:'This list could not be read.', retry:'Try again',
    noHair:'The hair of this save can’t be changed here.',
    show3d:'Show {who} in 3D', ask3d:'The 3D figure downloads its models from the internet.', failed3d:'The 3D figure could not be shown here.', figHelp:'{who}: drag to turn, wheel to zoom.',
    tatBare:'Clothes are off the figure while you pick tattoos. They stay in your look.', tatUnder:'Tattoos under clothes can’t be seen.',
    no3d:'Not on the figure: {list}', noModel:'No 3D model for this one yet. It still goes into your save.', no3dTag:'no 3D yet',
    noTone:'Colour not on the figure: {list}', sameColours:'Its colours look the same on the figure. In the game they differ.',
    moreJason:'More on Jason: the alien, demons, ghosts, Mr. Mangrove and the merman', toJason:'Switch to Jason', saved:'Saved in My looks (on this PC only).', mineNone:'No saved looks yet. Press Keep in My looks.',
    use:'Use', del:'Delete', close:'Close', ideasHead:'Wild ideas', ideasNote:'A monster or an alien with clothes of a theme. Press one, then change what you like.',
    lookNoBad:'No ready-made look {n} for {who}. Try another number.', lookNoOk:'Look {n}: {name}.',
    putHead:'Put this look in your save', putNote:'Then press {button} and upload, as always.', putIn:'Goes in your save', putWarn:'Good to know',
    w_face:'Faces can fall off on the first load: in the game, load the save twice before you save.', w_legs:'No trousers, shorts or skirt: the game may put the own ones on.',
    w_costume:'Costume pieces of other characters may not show in the game.', w_body:'Nobody has tried a body of its own without clothes yet: the game may put a top and shorts on.', w_trial:'Nobody has tried this exact look in the game yet. Keep your original save.',
    putGo:'Put it in', putting:'Checking the clothes…', putFace:'the look of {name}', putDress:'with their clothes', putHair:'the hair', putTat:'{n} tattoo change(s)', putParts:'{n} part(s) of other characters', putOutfit:'the clothes (outfit place {k})',
    ok:'Done. In your changes now: {list}. Press {button}, then upload.', okWear:'In the game: open the wardrobe, Outfits, and wear “Outfit” (place {k}).',
    nothing:'Pick a piece first.', same:'Nothing new: this look is in your changes already.', full:'All outfit places of {who} are taken. Empty one in Outfits, then try again.',
    checkNo:'The clothes can’t be saved like this: {why}', wait:'Please wait until the save is ready.', faceNo:'This face can’t be put on now: it may be on already. See Character Swap.',
    oeNo:'The outfits of {who} can’t be read in this save.', partsNo:'The parts of other characters could not be read.',
    helpHead:'How it works', help1:'Pick Lucia or Jason. Choose a slot on the left, then a part in the middle: the figure wears it at once.',
    help2:'Change a part’s style and colour in Your look. Lock what you like: Surprise me and Clear leave it on.',
    help3:'Faces & heads and Bodies & monsters change the face, hair and body together. Clothes go into one free outfit place.',
    help4:'Press Apply to my save, then Prepare changes and upload. In the game, wear the new outfit from the wardrobe.',
    help5:'Everything here is a Trial: keep a backup of your save.',
    // 2.1.4 (the owner's screenshot: two tops ticked at once): one piece a wardrobe place; two tops stay together only at two places
    samePlace:'{name} took the place of {list}: they go in the same place, and the game wears one of them.',
    placeUnknown:'The place of {name} is not known, so nothing else came off. The game may show only one piece at one place.',
    putSame:'Left out: {list} (the same place as a piece picked later).'};
  const fill = (s, o) => String(s ?? '').replace(/\{(\w+)\}/g, (m, k)=>k in o ? String(o[k]) : m);
  const w = (k, o) => fill(EN[k] ?? k, o || {});
  const THEME_WORD = {formal:'in a suit', heist:'commando', western:'cowboy', beach:'at the beach', biker:'biker', gym:'at the gym', winter:'in winter gear'};
  // Wild ideas: a monster or an alien that keeps the player's clothes, with a theme of the Fitting room's collections; the
  // monsters with clothes of their own come dressed
  const IDEAS = [['alien', 'formal'], ['alien', 'heist'], ['alien', 'western'], ['alien', 'beach'], ['demon_boss', 'formal'], ['demon_boss', 'biker'],
    ['demon_slow', 'gym'], ['demon_exploder', 'winter'], ['beelzebub', ''], ['the_destroyer', ''], ['merman', ''], ['mister_mangrove', ''], ['ghost', ''],
    ['kyle_monster', ''], ['firewitch', ''], ['swamp_witch', ''], ['demon_fast', ''], ['farm_monster', '']];
  const CAMS = ['full', 'face', 'top', 'legs', 'feet', 'back'];
  const HAIR_PARTS = [['hair', 'style', 'colour'], ['beard', 'beard', 'beardColour'], ['brows', 'brows', ''], ['lashes', 'lashes', '']];   // slot, barber kind, its colour kind
  const SET_KINDS = ['tattoos', 'skin'];
  const TAT_VIEW = {head:'face', torso:'top', back:'back', larm:'top', rarm:'top', lleg:'legs', rleg:'legs', legs:'legs'};   // the body parts of a tattoo, each with its camera
  const VIEW = {face:'face', hair:'face', beard:'face', brows:'face', lashes:'face', tattoos:'top', skin:'face', monster:'full', hats:'face', masks:'face', glasses:'face',
    tops:'top', jackets:'top', full:'full', bottoms:'legs', shoes:'feet', gloves:'top', jewellery:'top', gear:'full'};
  const SEC_OF = {hats:'headgear', masks:'headgear', glasses:'headgear', tops:'tops', jackets:'tops', full:'tops', bottoms:'legs', shoes:'legs', gloves:'hands', jewellery:'hands', gear:'gear'};
  const SECTIONS = ['head', 'headgear', 'tops', 'legs', 'hands', 'gear', 'skin', 'npc', 'bodies'];
  const SEC_ICON = {head:'user', headgear:'cap', tops:'shirt', legs:'trousers', hands:'glove', gear:'shield', skin:'edit', npc:'users', bodies:'sparkle'};
  const blank = () => ({face:'', dressed:false, hair:{}, parts:{}, sets:{tattoos:[], skin:[]}, ink:{add:[], off:[]}, wear:[], npc:null});   // 2.1.3 npc: face 'npc' (Build from IDs)
  const S = {n:0, slot:'hair', q:'', filt:'all', more:0, look:[blank(), blank()], locks:[new Set(), new Set()], hist:[[], []], redo:[[], []], put:[{}, {}],
    wear:[null, null], lp:null, lpWait:null, msg:null, busy:false, pop:'', h:null, st:null, el3d:null, failed3d:false, key3d:'', spin:false, cam:'full', board:null, card:'',
    npc:[null, null], npcAsk:[false, false], favs:null, mine:null, nonstop:0, thumbs:new Map(), t3busy:false, lookNo:'', miss3d:[], missInk:[], keyInk:'', names:new Map(), costume:false,
    untoned:[], ids:{text:'', busy:false, res:null, error:'', name:'', n:0, anyway:{}, eyes:null, how:{}}, npcs:null, npcCode:'', npcMsg:null, npcShow:0,   // 2.1.3 Build from IDs, My NPCs (2.1.17 eyes: the eye kit picked under Eyes; how: its How to opened)
    folds:null, foldAt:'', foldQ:{q:'', m:{}}};   // 2.1.11 the rail's fold-outs: kept open/closed (this session), the slot last opened for, a search's own
  function reset() {
    stopNonstop(); S.look = [blank(), blank()]; S.locks = [new Set(), new Set()]; S.hist = [[], []]; S.redo = [[], []]; S.put = [{}, {}];
    S.wear = [null, null]; S.lp = null; S.lpWait = null; S.msg = null; S.busy = false; S.pop = ''; S.q = ''; S.more = 0; S.lookNo = '';
    S.ids = {...S.ids, busy:false, res:null, error:''}; S.npcMsg = null;
  }

  // ---- storage (this PC only) ------------------------------------------------------------------------------------------------
  const store = {get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* full or off */ } }};
  const favs = () => S.favs || (S.favs = new Set((store.get(FAV, []) || []).filter(x=>typeof x === 'string').slice(-800)));
  // 2.1.11 which sections of the rail are open, for this session (sessionStorage: gone when the editor closes)
  const folds = () => S.folds || (S.folds = (()=>{ try { const v = JSON.parse(window.sessionStorage?.getItem(FOLDS) || '{}') || {}; return Object.fromEntries(SECTIONS.filter(k=>typeof v[k] === 'boolean').map(k=>[k, v[k]])); } catch { return {}; } })());
  const keepFolds = () => { try { window.sessionStorage?.setItem(FOLDS, JSON.stringify(folds())); } catch { /* off */ } };
  const mine = () => S.mine || (S.mine = (store.get(MINE, []) || []).filter(x=>x && (x.who === 0 || x.who === 1) && x.look && typeof x.name === 'string').slice(0, MINE_MOST));

  // ---- the data ---------------------------------------------------------------------------------------------------------------
  const OC = () => window.OutfitCatalog || null;
  const onPage = h => !!h.find?.('#lkb-app');
  const paint = h => { if (!h.paint?.()) h.render(); };
  // clothes: the Fitting room's answer for one character, opened by its catalogue (colours, collections, Surprise me)
  function wearData(h, n) {
    const x = S.wear[n], sel = h.selected();
    if (x && x.for === sel) return x;
    const me = S.wear[n] = {for:sel, loading:true, d:null, C:null, error:''};
    void (async ()=>{
      await null;
      try {
        const d = h.MOCK ? h.demo(n) : await h.request('outfit_studio', {slot:sel, who:n});
        if (S.wear[n] !== me) return;
        for (const t of d?.tiles || []) if (t.pic) for (const v of t.v) v.pic = t.pic;
        me.d = d; me.C = OC()?.open(d, {}) || null; me.loading = false;
      } catch (e) { if (S.wear[n] !== me) return; me.loading = false; me.error = String(e?.detail || e?.code || e); }
      if (onPage(h)) paint(h);
    })();
    return me;
  }
  const C = (h, n) => wearData(h, n).C;
  // the parlours' tattoos: the Body Editor's reading of them (ui/body-tattoos.js), with this draft in place of the basket's picks
  const inkHost = (h, n) => ({...h, tatSnap:()=>S.look[n].ink});
  function tatList(h, n) {   // what the parlours sell this character, and what they wear besides
    const T = window.BodyTattoos; if (!T || !h.tats) return [];
    if (!h.tats()) h.loadTats();
    if (!T.ready(h)) return [];
    const who = h.tats().data.characters[WHO_KEY[n]]; if (!who || who.problem) return [];
    const worn = {...who.have, ...who.otherHave}, sold = h.tats().data.offer.filter(o=>o.who === WHO_KEY[n] && HEX8.test(o.id));
    return [...sold, ...Object.entries(who.otherHave || {}).filter(([id, x])=>x.worn && HEX8.test(id) && !sold.some(o=>o.id === id)).map(([id, x])=>({id, name:x.name}))]
      .map(o=>({o, zone:TAT_VIEW[o.zone] ? o.zone : '', worn:!!worn[o.id]?.worn, fig:!!(TAT_VIEW[o.zone] && o.pic && o.credit), name:T.name(h, n, o.id)}));
  }
  // the draft's tattoos that still change something: put on and not worn, taken off and worn
  function tatPicks(h, n) {
    const m = new Map(tatList(h, n).map(x=>[x.o.id, x])), L = S.look[n].ink;
    return {add:L.add.filter(id=>m.has(id) && !m.get(id).worn), off:L.off.filter(id=>m.get(id)?.worn)};
  }
  const figInk = (h, n) => window.BodyTattoos?.ink(inkHost(h, n), n) || [];
  const tatPic = (h, o) => o.pic && o.credit ? h.picBox('t', o) + `<span class="tt-credit">${h.esc(o.credit)}</span>` : '';
  const tatLink = h => `<button type="button" class="tt-src" data-action="openCredit" data-kind="t" data-id="game8">${h.esc(h.t('ttG8Link'))}</button>`;
  const barber = h => { const b = h.barber?.(); if (!b && h.loadBarber) h.loadBarber(); return b; };
  const bbChar = (b, n) => (b?.data?.characters || []).find(c=>c.key === WHO_KEY[n]) || null;
  const bbOffer = (b, n, kind) => kind ? (b?.data?.offer?.[WHO_KEY[n]]?.[kind] || []).filter(o=>o && HEX8.test(o.id) && !ADULT.test(o.name || '')) : [];
  const bbNow = (b, n, kind) => bbChar(b, n)?.current?.[kind]?.id || '';
  // brows and lashes of the barber only change places: a save whose look has none can't get one (the engine refuses it)
  const bbHas = (b, n, kind) => kind !== 'brows' && kind !== 'lashes' || !!bbNow(b, n, kind);
  // parts of other characters (engine/look_parts.py), read once through ui/look-parts.js
  function lpData(h) {
    const L = h.lp?.(); if (!L?.ensure) return null;
    if (S.lp && S.lp.for === h.selected()) return S.lp;
    if (!S.lpWait) {
      const sel = h.selected();
      S.lpWait = L.ensure(h.lpHost()).then(r=>{ S.lpWait = null; if (h.selected() !== sel) return; S.lp = {for:sel, d:r?.data || null, error:r?.error || ''}; if (onPage(h)) paint(h); },
        ()=>{ S.lpWait = null; S.lp = {for:sel, d:null, error:'failed'}; if (onPage(h)) paint(h); });
    }
    return null;
  }
  const lpOffer = (h, n, kind) => (lpData(h)?.d?.offer?.[WHO_KEY[n]] || []).filter(e=>e && e.kind === kind && typeof e.id === 'string' && Array.isArray(e.names) && !ADULT.test(e.names.join(' ')));
  const lpById = (h, n, id) => (lpData(h)?.d?.offer?.[WHO_KEY[n]] || []).find(e=>e.id === id) || null;
  const lpName = e => !e ? '' : e.names.length > 1 ? `${e.names[0]} +${e.names.length - 1}` : e.names[0] || e.id;
  // Characters looks (faces, bodies, monsters), as the Characters page has them
  const looks = (h, n) => (h.ch?.() ? h.chLooks?.() || [] : []).filter(l=>l && l.inv === n && !ADULT.test(l.name || ''));
  const lookOf = (h, n, id) => id ? looks(h, n).find(l=>l.id === id) || null : null;
  const isMonster = l => l?.kind === 'monster';
  // 2.1.11 (the owner, his PS5: Jason's denim shirt poked through the big body of a monster everywhere): a look with a body of its own
  // (body kits or a monster: 'body'; Characters' own-body looks, the alien and three demons: 'own') comes in its own clothes at first,
  // made for that body; a face with hair only ('face') keeps the player's clothes. The app decides; the box changes it
  const lookBody = l => !l ? 'face' : l.ownBody ? 'own' : l.body !== false || l.kind === 'monster' ? 'body' : 'face';
  // 2.1.17 (engine/characters.py LOOK CLOTHES THAT SHOW): a look none of whose clothes can show ('fit' {show: 0}) keeps the player's
  const noFit = f => !!f && !(Number(f.show) > 0);
  const dressFirst = l => !!l?.clothes && lookBody(l) !== 'face' && !noFit(l.fit);
  // ... and for an NPC from IDs: the IDs' reading says it per clothes piece ('shows', engine/npc_ids.py), while it is the one read
  const npcFit = (n, v) => { const R = S.ids.res, have = new Map((R?.pieces || []).filter(x=>x.ok && x.cat === 'clothes').map(x=>[x.id, !!x.shows]));
    return v && R && S.ids.n === n && v.outfit.length && v.outfit.every(k=>have.has(k[0])) ? {show:v.outfit.filter(k=>have.get(k[0])).length, of:v.outfit.length} : null; };
  // ... the numbers of the face row's clothes line, for side n as the draft has it (a card's 'fit', an NPC's from IDs), else null; here
  // and not in rows() (review of 69080f3: rows() stays as it was, another branch adds an Eyes choice to it)
  const faceFit = (h, n) => { const look = S.look[n]; if (look.face === 'npc') return look.npc ? npcFit(n, look.npc) : null;
    const l = look.face ? lookOf(h, n, look.face) : null; return l && !l.ownBody ? l.fit || null : null; };
  // the figure's models of the characters' looks (through engine/stage3d.py), read once per character while 3D is on
  function npcMap(n) {
    const S3 = window.Stage3D;
    if (S.npc[n] || S.npcAsk[n] || !S3?.npcLooks || !on3dNow()) return S.npc[n];
    S.npcAsk[n] = true;
    S3.npcLooks(WHO_KEY[n]).then(m=>{ S.npc[n] = m && typeof m.has === 'function' ? m : new Map(); if (S.h && onPage(S.h)) paint(S.h); }, ()=>{ S.npc[n] = new Map(); });
    return null;
  }
  const npcHas = (n, id) => !!npcMap(n)?.has(id);
  // a look the figure can't show: known only while 3D is on and its list of models is read (never a guess before that)
  const noModel = (n, id) => !!id && on3dNow() && !!npcMap(n) && !npcHas(n, id);

  // ---- the catalogue: sections, slots, cards -----------------------------------------------------------------------------------
  const okIds = v => !!v && HEX8.test(v.id) && HEX8.test(v.state || '');
  const plainV = v => okIds(v) && !v.why && !v.allow;                 // goes in and shows as the save has it
  const costumeV = v => okIds(v) && !!v.allow;                         // goes in only with "allow": the game may not show it
  const canV = v => plainV(v) || costumeV(v);                          // a piece already picked: its row, its styles, its writing
  const offerV = v => plainV(v) || (S.costume && costumeV(v));         // what the shelf offers: costume pieces only with their chip
  const tileOk = t => t && !ADULT.test(t.name || '') && t.v.some(offerV) && (!t.npc || S.costume);
  function subName(h, n, t) {
    const d = S.wear[n]?.d, X = C(h, n), p = X?.place(t) || {cat:t.cat, sub:t.sub};
    if (p.sub === 'more') return `${catName(h, n, p.cat)}: ${w('other')}`;
    return (d?.subs?.[t.cat] || []).find(s=>s.id === p.sub)?.n || catName(h, n, p.cat);
  }
  const catName = (h, n, cat) => (S.wear[n]?.d?.cats || []).find(c=>c.id === cat)?.n || ({masks:'Masks', jackets:'Jackets', gloves:'Gloves', gear:'Bags & gear', hats:'Hats', glasses:'Glasses'})[cat] || cat;
  // every slot of a character: {key, sec, label, kind, view, tiles?}; wardrobe slots by the catalogue's own kinds
  function slots(h, n) {
    const out = [], b = barber(h), X = C(h, n), face = !!S.look[n].face;
    out.push({key:'face', sec:'head', label:w('s_face'), kind:'look', view:'face'});
    for (const [slot, kind] of HAIR_PARTS) {
      if (slot === 'beard' && n !== 1) continue;
      if (slot === 'lashes' && n !== 0) continue;
      out.push({key:slot, sec:'head', label:w('s_' + slot), kind:'hair', bb:bbHas(b, n, kind) ? kind : '', view:'face'});
    }
    if (X) {
      const seen = new Map();
      for (const t of X.order) {
        if (!tileOk(t)) continue;
        const p = X.place(t), npc = !!t.npc;
        if (!npc && !SEC_OF[p.cat]) continue;
        const key = npc ? 'n:' + p.cat : `w:${p.cat}:${p.sub || ''}`;
        if (!seen.has(key)) seen.set(key, {key, sec:npc ? 'npc' : SEC_OF[p.cat], label:npc ? catName(h, n, p.cat) : subName(h, n, t), kind:'wear', cat:p.cat, view:VIEW[p.cat] || 'full', tiles:[]});
        seen.get(key).tiles.push(t);
      }
      const cats = Object.keys(SEC_OF);
      out.push(...[...seen.values()].sort((a, c)=>SECTIONS.indexOf(a.sec) - SECTIONS.indexOf(c.sec) || cats.indexOf(a.cat) - cats.indexOf(c.cat) || a.label.localeCompare(c.label)));
    }
    const ink = tatList(h, n);
    for (const z of [...Object.keys(TAT_VIEW), '']) { const tats = ink.filter(x=>x.zone === z); if (tats.length) out.push({key:'tt:' + (z || 'none'), sec:'skin', label:h.t('ttZ' + (z || 'none')), kind:'tat', view:TAT_VIEW[z] || 'full', tats}); }
    for (const kind of SET_KINDS) if (lpOffer(h, n, kind).length) out.push({key:kind, sec:'skin', label:w('s_' + kind), kind:'set', view:VIEW[kind]});
    out.push({key:'monster', sec:'bodies', label:w('s_monster'), kind:'look', view:'full'});
    return out.filter(s=>s.kind !== 'look' || looks(h, n).some(l=>(s.key === 'monster') === isMonster(l))).map(s=>({...s, locked:face && (s.kind === 'hair' || s.kind === 'set')}));
  }
  // the cards of a slot: {key, name, find, on, act, data, fav, pic, t3, badge, costume, tag, noFig}
  function cards(h, n, s) {
    const L0 = S.look[n], b = barber(h), e = h.esc;
    if (s.kind === 'look') return looks(h, n).filter(l=>(s.key === 'monster') === isMonster(l)).map(l=>({key:'ch:' + l.id, name:l.name, find:`${l.name} ${l.aka || ''} ${l.kind}`, on:L0.face === l.id, act:'lkbLook',
      data:`data-id="${e(l.id)}"`, fav:'ch:' + l.id, l, look:l.id, tag:l.seen && ['ps5', 'saves', 'players'].includes(l.seen) ? '✓' : '', no3d:noModel(n, l.id)}));
    if (s.kind === 'hair') {
      const hp = HAIR_PARTS.find(x=>x[0] === s.key), cur = L0.hair[s.key];
      const bb = bbOffer(b, n, s.bb).map(o=>({key:'bb:' + o.id, name:o.name, find:o.name, on:cur?.src === 'bb' && cur.id === o.id, act:'lkbHair', data:`data-slot="${s.key}" data-src="bb" data-id="${e(o.id)}"`,
        fav:`bb:${hp[1]}:${o.id}`, o, kind:hp[1], t3:o.model || '', now:bbNow(b, n, hp[1]) === o.id}));
      const lp = lpOffer(h, n, s.key).map(x=>({key:'lp:' + x.id, name:lpName(x), find:x.names.join(' '), on:cur?.src === 'lp' && cur.id === x.id, act:'lkbHair', data:`data-slot="${s.key}" data-src="lp" data-id="${e(x.id)}"`,
        fav:'lp:' + x.id, noFig:true}));
      return [...bb, ...lp];
    }
    if (s.kind === 'tat') return s.tats.map(x=>({key:'tt-' + x.o.id, name:x.name, find:`${x.name} ${s.label}`, on:x.worn ? !L0.ink.off.includes(x.o.id) : L0.ink.add.includes(x.o.id), act:'lkbTat', data:`data-id="${e(x.o.id)}"`,
      fav:'tt:' + x.o.id, tat:x, now:x.worn}));
    if (s.kind === 'set') return lpOffer(h, n, s.key).map(x=>({key:'lp:' + x.id, name:lpName(x), find:x.names.join(' '), on:L0.sets[s.key].includes(x.id), act:'lkbSet', data:`data-slot="${s.key}" data-id="${e(x.id)}"`,
      fav:'lp:' + x.id, noFig:true}));
    return (s.tiles || []).map(t=>{ const on = wornOf(h, n, t), v = on ? t.v.find(x=>x.id === on[0]) : t.v.find(offerV), vs = t.v.filter(offerV);
      return {key:'w:' + (t.k || t.name), name:t.name, find:[t.name, t.sub, ...(t.words || []), ...(t.by || []), ...t.v.map(x=>x.tone || '')].join(' '), on:!!on, act:'lkbWear', data:`data-id="${e(v.id)}"`,
        fav:'w:' + (t.k || t.name), t, v, t3:v.item3d || v.id, badge:vs.length > 1 ? w('styles', {n:vs.length}) : '', costume:!!t.npc || costumeV(v)}; });
  }
  const norm = s => OC()?.norm ? OC().norm(s) : String(s || '').toLowerCase();
  const hit = (text, q) => { const t = ' ' + norm(text); return norm(q).split(' ').filter(Boolean).every(x=>t.includes(x)); };
  function shelfList(h, n, s) {
    const q = S.q.trim(), all = q ? slots(h, n).flatMap(x=>cards(h, n, x).map(c=>({...c, slot:x}))) : s ? cards(h, n, s).map(c=>({...c, slot:s})) : [];
    const figOk = c => c.tat ? c.tat.fig : c.look ? npcHas(n, c.look) : !c.noFig && (window.Stage3D?.hasModel?.(WHO_KEY[n], c.t3) ?? true);
    const favOnly = S.filt === 'fav';
    return (favOnly && !q ? slots(h, n).flatMap(x=>cards(h, n, x).map(c=>({...c, slot:x}))) : all)
      .filter(c=>(!q || hit(c.find, q)) && (!favOnly || favs().has(WHO_KEY[n] + ':' + c.fav)) && (S.filt !== 'fig' || figOk(c)));
  }

  // ---- pictures ---------------------------------------------------------------------------------------------------------------
  const letters = name => String(name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map(x=>x[0]).join('').toUpperCase();
  function facePic(h, n, l) {
    const e = h.esc, info = on3dNow() ? window.Stage3D?.npcInfo?.(WHO_KEY[n], l.id) : null, url = info?.hash ? window.Stage3D.faceUrl?.(info.hash) || '' : '';
    const pic = url || (PIC.test(l.pic || '') ? l.pic : '');
    return `<span class="lkb-face"><b>${e(letters(l.name))}</b>${pic ? `<svg viewBox="0 0 64 64" aria-hidden="true"><image href="${e(pic)}" width="64" height="64" preserveAspectRatio="xMidYMid slice"/></svg>` : ''}</span>`;
  }
  function wearPic(h, n, t, v) {
    const sg = v.sg ? `${WHO_KEY[n]}/${v.id}` : '';
    if (v.pic || (sg && h.sgPic?.(sg) === true)) return h.picBox('g', {pic:v.pic || '', credit:CREDIT, icon:'shirt', sg}, '', '', true);
    return '';
  }
  // a card's picture, made only for the cards drawn: a face, the barber's picture, the clothes' picture
  function cardPic(h, n, c) {
    if (c.pic !== undefined) return c.pic;
    if (c.l) return facePic(h, n, c.l);
    if (c.tat) return tatPic(h, c.tat.o);
    if (c.o) return h.hairPic && (c.o.pic || c.o.alike?.length) ? h.hairPic(c.o, c.kind) : '';
    if (c.t && c.v) return wearPic(h, n, c.t, c.v);
    return '';
  }
  // a card without a picture: one drawn from its 3D model while 3D is on (Stage3D.thumb, one at a time), else its icon
  function art(h, n, c, ico) {
    const pic = cardPic(h, n, c);
    if (pic) return pic;
    const t3 = String(c.t3 || ''), k = WHO_KEY[n] + ':' + t3, url = t3 && on3dNow() ? S.thumbs.get(k) : undefined;
    if (url && url !== 'x' && window.Stage3D?.thumbImg) return window.Stage3D.thumbImg(url, 'lkb-t3');
    const want = HEX8.test(t3) && on3dNow() && url === undefined && window.Stage3D?.hasModel?.(WHO_KEY[n], t3) !== false;
    return `<span class="lkb-ph" aria-hidden="true"${want ? ` data-t3="${h.esc(t3)}"` : ''}>${h.icon(ico || 'hanger')}</span>`;
  }
  function thumbs(root, h) {
    if (S.t3busy || !on3dNow() || typeof window.Stage3D?.thumb !== 'function') return;
    const who = WHO_KEY[S.n], el = [...(root.querySelectorAll?.('#lkb-grid [data-t3]') || [])].find(x=>!S.thumbs.has(who + ':' + x.dataset.t3));
    if (!el) return;
    const id = el.dataset.t3, k = who + ':' + id;
    S.thumbs.set(k, ''); S.t3busy = true;
    window.Stage3D.thumb(who, id, 192, {alive:()=>!!S.h && onPage(S.h)}).then(url=>{ S.thumbs.set(k, url || 'x'); }, ()=>{ S.thumbs.set(k, 'x'); })
      .finally(()=>{ S.t3busy = false; const H = S.h; if (!H || !onPage(H)) return; const ph = H.find(`#lkb-grid [data-t3="${id}"]`), u = S.thumbs.get(k); if (ph && u && u !== 'x') ph.outerHTML = window.Stage3D.thumbImg(u, 'lkb-t3'); thumbs(root, H); });
  }

  // ---- the draft -----------------------------------------------------------------------------------------------------------------
  function step(fn) {   // one change of the draft, with its Undo
    const n = S.n, before = JSON.stringify(S.look[n]);
    fn(S.look[n]);
    if (JSON.stringify(S.look[n]) === before) return false;
    S.hist[n].push(before); if (S.hist[n].length > HIST) S.hist[n].shift(); S.redo[n] = []; S.msg = null;
    return true;
  }
  // a piece on: what sits at its wardrobe place (or one the game never wears with it) goes; at most MAX_LOOK pieces.
  // 2.1.4 (the owner's screenshot: Lucia's Cuban Shirt and a crop top, both ticked): two pieces stay together only at two different
  // wardrobe places, which the game layers (a crop top at upper layer 2 under a shirt at upper layer 3: Save Garage's item data, the
  // hash database's slot names; Lucia's story look Heavy Lifting holds such a pair). A second piece at the SAME place replaces the
  // first: {off: [{id, why: 'same' | 'colour' | 'never', name}], unknown} tells the line. Tights and underwear may share their place
  // (the Outfit editor's TIGHTS UNDER UNDERWEAR: lay). A piece whose place is not known replaces nothing (never guessed; unknown)
  function wearOn(h, n, look, id, state) {
    const X = C(h, n), x = X?.map.get(id), slot = x?.t.slot || null, never = X?.fit?.never || [], off = [];
    const clash = (a, c) => a && c && never.some(y=>y && ((y.a === a && y.b === c) || (y.a === c && y.b === a)));
    const lays = y => x?.v?.lay && y?.v?.lay && x.v.lay !== y.v.lay;
    look.wear = look.wear.filter(([k])=>{
      const y = X?.map.get(k), s = y?.t.slot || null;
      const why = k === id ? 'again' : slot && s === slot && !lays(y) ? 'same' : x && y && y.t === x.t ? 'colour' : clash(slot, s) ? 'never' : '';
      if (why && why !== 'again') off.push({id:k, why, name:y?.t.name || k});
      return !why; });
    if (look.wear.length < MAX_LOOK) look.wear.push([id, state]);
    return {off, unknown:!slot, name:x?.t.name || id};
  }
  // 2.1.4: what "Put in my save" sends: one piece a wardrobe place, the one picked last (a draft from before, My looks); a piece whose
  // place is not known stays (never guessed). {kits, off: [names]}
  function oneEach(h, n, wear) {
    const X = C(h, n), last = new Map(), key = k => { const y = X?.map.get(k), s = y?.t.slot; return s ? s + '|' + (y.v?.lay || '') : null; };
    wear.forEach(([k], i)=>{ const s = key(k); if (s) last.set(s, i); });
    const off = [], kits = wear.filter(([k], i)=>{ const s = key(k); if (!s || last.get(s) === i) return true; off.push(X.map.get(k).t.name || k); return false; });
    return {kits, off};
  }
  const wornOf = (h, n, t) => S.look[n].wear.find(([id])=>t.v.some(v=>v.id === id)) || null;
  const tileOf = (h, n, id) => { const x = C(h, n)?.map.get(id); return x && canV(x.v) ? x : null; };
  // a face drops what it brings itself: hair, beard, brows, lashes and the sets of other characters
  const faceOn = (l, id) => { l.face = id; if (id) { l.hair = {}; l.parts = {}; l.sets = {tattoos:[], skin:[]}; } if (id !== 'npc') l.npc = null; };   // ('npc': an NPC from IDs, its pieces in l.npc)

  // ---- 2.1.3 Build from IDs (Trial; the owner: "people can add easily stuff ... build their own like [NPC] ... with the hashes").
  // Paste a list of piece IDs (a whole message is fine): the engine reads it (POST /api/npc_ids, engine/npc_ids.py; the demo:
  // SaveDemoNpcIds) and sorts every piece into Face, Hair, Body, Skin, Tattoos and Clothes, with what is known of it. A list that IS a
  // look of the cards goes in as that card; any other goes in as "my NPC": the draft's face 'npc' with its pieces, which "Put in my
  // save" hands to Characters (CharactersTab.npc): the same writer as the cards, which checks every piece again. My NPCs keep them on
  // this PC (axo.lookBuilder.npcs.v1), each with a code to share (AXNPC1-, below). Its words are in the ten languages here.
  const NPC_KEY = 'axo.lookBuilder.npcs.v1', NPC_MOST = 40, NPC_GROUPS = ['face', 'hair', 'body', 'outfit'], NPC_MAX = {face:64, hair:64, body:64, outfit:24};
  const NPC_CATS = ['face', 'hair', 'body', 'skin', 'tattoos', 'clothes'];
  const NPC_COPY = {
    en:{ids:'Build from IDs', idsNote:'Paste the piece IDs of a character, as players share them (a whole message is fine). Each ID goes into its part: Face, Hair, Body, Skin, Tattoos or Clothes.',
      idsFind:'How to find IDs:', idsPaste:'Paste IDs here, like 0x9E2DD625', idsRead:'Read the IDs', idsReading:'Reading…', idsNone:'No ID found. An ID has 8 letters and numbers, like 0x9E2DD625.',
      idsFailed:'The IDs could not be read.', idsSum:'{ok} of {all} IDs can go in for {who}.', c_face:'Face', c_hair:'Hair', c_body:'Body', c_skin:'Skin', c_tattoos:'Tattoos', c_clothes:'Clothes', c_out:'Can’t use',
      known:'Known: {list}', own:'{who}’s own', game:'In the game’s data', never:'Never seen in a look', wear:'Clothes',
      why_unknown:'Not known here: it stays out', why_other:'Made for {other}', why_item:'Not a body or clothes piece', why_shop:'Sold in shops: use the Tattoo editor', why_state:'A state no look uses',
      why_child:'Not offered', why_private:'Not offered', why_deco:'Part of the piece before it', why_many:'Too many pieces', why_whole:'Only as its own card in Character Swap',
      match:'This is {name}.', near:'Closest look: {name} ({p}% of its pieces).', useCard:'Use {name}', useNpc:'Use as my NPC', npcName:'NPC name', npcDefault:'My NPC',
      p_no_head:'Add a head (Face) to make an NPC.', p_own_head:'This is {who}’s own face. Add another character’s head.', p_two_heads:'Two heads: keep one.', p_two_eyes:'Two pairs of eyes: keep one.',
      p_two_hair:'Two hairstyles: keep one.', p_half_body:'Hands and feet go together.', p_many:'Too many pieces.',
      npcRow:'NPC from IDs', npcTag:'{n} pieces · goes in your save', putNpc:'the NPC {name}', npcFig:'The figure shows {who} with the NPC’s clothes. Face, hair and body show only in the game.',
      npcWarn:'Nobody has tried this NPC in the game yet. Keep a backup of your save.', myNpcs:'My NPCs', npcSave:'Save in My NPCs', npcSaved:'Saved in My NPCs (on this PC only).',
      npcNone:'No NPCs yet. Build one from IDs.', npcCopy:'Copy code', npcCopied:'Code copied. Share it with friends.', npcAdd:'Add a code', npcCodePh:'Paste an NPC code (AXNPC1-…)',
      kerNote:'Saved NPCs from Kerosene (PC) or an NPC dump (PS5 menus) work too: paste the whole file.', kerOne:'Saved NPC: {name}', kerMany:'{n} saved NPCs here. Pick one:', npcCodeBad:'This is not an NPC code.', npcCodeTypo:'This code has a typo.', npcAdded:'Added to My NPCs.', npcFor:'For {who}', trial:'Trial',
      r_head:'Head', r_eyes:'Eyes', r_eyecaps:'Eye caps', r_teeth:'Teeth', r_brows:'Brows', r_lashes:'Lashes', r_hair:'Hairstyle', r_haircolour:'Hair colour', r_hands:'Hands', r_feet:'Feet', r_build:'Build', r_shape:'Body shape', r_complexion:'Skin tone', r_overlay:'Skin detail', r_decal:'Make-up or mark', r_skinset:'Skin', r_bodydecal:'Body mark', r_tattoo:'Tattoo', r_garment:'Clothes'},
    zh:{ids:'用 ID 制作', idsNote:'粘贴一个角色的部件 ID，就像玩家分享的那样（整条消息也可以）。每个 ID 会放进它的部分：脸、头发、身体、皮肤、纹身或衣服。',
      idsFind:'去哪里找 ID：', idsPaste:'在这里粘贴 ID，例如 0x9E2DD625', idsRead:'读取 ID', idsReading:'正在读取…', idsNone:'没有找到 ID。ID 有 8 个字母和数字，例如 0x9E2DD625。',
      idsFailed:'无法读取这些 ID。', idsSum:'{all} 个 ID 中有 {ok} 个可以用在 {who} 身上。', c_face:'脸', c_hair:'头发', c_body:'身体', c_skin:'皮肤', c_tattoos:'纹身', c_clothes:'衣服', c_out:'不能用',
      known:'已知：{list}', own:'{who} 自己的', game:'在游戏数据里', never:'没有在任何外观里见过', wear:'衣服',
      why_unknown:'这里不认识：不放进去', why_other:'为 {other} 制作', why_item:'不是身体或衣服部件', why_shop:'商店有卖：请用纹身编辑器', why_state:'没有外观用这个状态',
      why_child:'不提供', why_private:'不提供', why_deco:'属于前一个部件', why_many:'部件太多', why_whole:'只能用角色互换里它自己的卡片',
      match:'这就是 {name}。', near:'最接近的外观：{name}（有它 {p}% 的部件）。', useCard:'使用 {name}', useNpc:'作为我的 NPC 使用', npcName:'NPC 名字', npcDefault:'我的 NPC',
      p_no_head:'加一个头（脸）才能做 NPC。', p_own_head:'这是 {who} 自己的脸。请加入其他角色的头。', p_two_heads:'有两个头：留一个。', p_two_eyes:'有两双眼睛：留一双。',
      p_two_hair:'有两个发型：留一个。', p_half_body:'手和脚要一起。', p_many:'部件太多。',
      npcRow:'用 ID 制作的 NPC', npcTag:'{n} 个部件 · 放进你的存档', putNpc:'NPC {name}', npcFig:'人物显示 {who} 穿着 NPC 的衣服。脸、头发和身体只在游戏里显示。',
      npcWarn:'还没有人在游戏里试过这个 NPC。请保留存档备份。', myNpcs:'我的 NPC', npcSave:'保存到我的 NPC', npcSaved:'已保存到我的 NPC（只在这台电脑上）。',
      npcNone:'还没有 NPC。用 ID 制作一个。', npcCopy:'复制代码', npcCopied:'代码已复制。分享给朋友吧。', npcAdd:'添加代码', npcCodePh:'粘贴 NPC 代码（AXNPC1-…）',
      kerNote:'Kerosene（PC）保存的 NPC 或 NPC 导出文件（PS5 菜单）也可以：粘贴整个文件。', kerOne:'保存的 NPC：{name}', kerMany:'这里有 {n} 个保存的 NPC。选一个：', npcCodeBad:'这不是 NPC 代码。', npcCodeTypo:'这个代码有错字。', npcAdded:'已添加到我的 NPC。', npcFor:'给 {who}', trial:'试用',
      r_head:'头部', r_eyes:'眼睛', r_eyecaps:'眼部', r_teeth:'牙齿', r_brows:'眉毛', r_lashes:'睫毛', r_hair:'发型', r_haircolour:'发色', r_hands:'手', r_feet:'脚', r_build:'体格', r_shape:'身体形状', r_complexion:'肤色', r_overlay:'皮肤细节', r_decal:'妆容或痕迹', r_skinset:'皮肤', r_bodydecal:'身体痕迹', r_tattoo:'纹身', r_garment:'衣服'},
    'zh-TW':{ids:'用 ID 製作', idsNote:'貼上一個角色的部件 ID，就像玩家分享的那樣（整則訊息也可以）。每個 ID 會放進它的部分：臉、頭髮、身體、皮膚、刺青或衣服。',
      idsFind:'去哪裡找 ID：', idsPaste:'在這裡貼上 ID，例如 0x9E2DD625', idsRead:'讀取 ID', idsReading:'正在讀取…', idsNone:'沒有找到 ID。ID 有 8 個字母和數字，例如 0x9E2DD625。',
      idsFailed:'無法讀取這些 ID。', idsSum:'{all} 個 ID 中有 {ok} 個可以用在 {who} 身上。', c_face:'臉', c_hair:'頭髮', c_body:'身體', c_skin:'皮膚', c_tattoos:'刺青', c_clothes:'衣服', c_out:'不能用',
      known:'已知：{list}', own:'{who} 自己的', game:'在遊戲資料裡', never:'沒有在任何外觀裡見過', wear:'衣服',
      why_unknown:'這裡不認識：不放進去', why_other:'為 {other} 製作', why_item:'不是身體或衣服部件', why_shop:'商店有賣：請用刺青編輯器', why_state:'沒有外觀用這個狀態',
      why_child:'不提供', why_private:'不提供', why_deco:'屬於前一個部件', why_many:'部件太多', why_whole:'只能用角色互換裡它自己的卡片',
      match:'這就是 {name}。', near:'最接近的外觀：{name}（有它 {p}% 的部件）。', useCard:'使用 {name}', useNpc:'作為我的 NPC 使用', npcName:'NPC 名字', npcDefault:'我的 NPC',
      p_no_head:'加一個頭（臉）才能做 NPC。', p_own_head:'這是 {who} 自己的臉。請加入其他角色的頭。', p_two_heads:'有兩個頭：留一個。', p_two_eyes:'有兩雙眼睛：留一雙。',
      p_two_hair:'有兩個髮型：留一個。', p_half_body:'手和腳要一起。', p_many:'部件太多。',
      npcRow:'用 ID 製作的 NPC', npcTag:'{n} 個部件 · 放進你的存檔', putNpc:'NPC {name}', npcFig:'人物顯示 {who} 穿著 NPC 的衣服。臉、頭髮和身體只在遊戲裡顯示。',
      npcWarn:'還沒有人在遊戲裡試過這個 NPC。請保留存檔備份。', myNpcs:'我的 NPC', npcSave:'儲存到我的 NPC', npcSaved:'已儲存到我的 NPC（只在這台電腦上）。',
      npcNone:'還沒有 NPC。用 ID 製作一個。', npcCopy:'複製代碼', npcCopied:'代碼已複製。分享給朋友吧。', npcAdd:'加入代碼', npcCodePh:'貼上 NPC 代碼（AXNPC1-…）',
      kerNote:'Kerosene（PC）儲存的 NPC 或 NPC 匯出檔（PS5 選單）也可以：貼上整個檔案。', kerOne:'儲存的 NPC：{name}', kerMany:'這裡有 {n} 個儲存的 NPC。選一個：', npcCodeBad:'這不是 NPC 代碼。', npcCodeTypo:'這個代碼有錯字。', npcAdded:'已加入我的 NPC。', npcFor:'給 {who}', trial:'試用',
      r_head:'頭部', r_eyes:'眼睛', r_eyecaps:'眼部', r_teeth:'牙齒', r_brows:'眉毛', r_lashes:'睫毛', r_hair:'髮型', r_haircolour:'髮色', r_hands:'手', r_feet:'腳', r_build:'體格', r_shape:'身體形狀', r_complexion:'膚色', r_overlay:'皮膚細節', r_decal:'妝容或痕跡', r_skinset:'皮膚', r_bodydecal:'身體痕跡', r_tattoo:'刺青', r_garment:'衣服'},
    ja:{ids:'ID から作る', idsNote:'キャラクターのパーツ ID を貼り付けます。プレイヤーが共有する形のままで大丈夫です（メッセージ全体も OK）。各 ID は顔、髪、体、肌、タトゥー、服に分けられます。',
      idsFind:'ID の探し方：', idsPaste:'ここに ID を貼り付け（例：0x9E2DD625）', idsRead:'ID を読む', idsReading:'読み込み中…', idsNone:'ID が見つかりません。ID は 0x9E2DD625 のような 8 文字の英数字です。',
      idsFailed:'ID を読めませんでした。', idsSum:'{all} 個の ID のうち {ok} 個を {who} に使えます。', c_face:'顔', c_hair:'髪', c_body:'体', c_skin:'肌', c_tattoos:'タトゥー', c_clothes:'服', c_out:'使えない',
      known:'既知：{list}', own:'{who} 自身のもの', game:'ゲームのデータにある', never:'どのルックにもない', wear:'服',
      why_unknown:'ここでは不明：入れません', why_other:'{other} 用', why_item:'体や服のパーツではありません', why_shop:'店で売っています：タトゥーエディターで', why_state:'どのルックも使わない状態',
      why_child:'対象外', why_private:'対象外', why_deco:'前のパーツの一部', why_many:'パーツが多すぎます', why_whole:'キャラクター入れ替えの自分のカードでのみ使えます',
      match:'これは {name} です。', near:'いちばん近いルック：{name}（パーツの {p}%）。', useCard:'{name} を使う', useNpc:'自分の NPC として使う', npcName:'NPC の名前', npcDefault:'自分の NPC',
      p_no_head:'NPC にするには頭（顔）を入れてください。', p_own_head:'これは {who} 自身の顔です。ほかのキャラクターの頭を入れてください。', p_two_heads:'頭が 2 つあります：1 つにしてください。', p_two_eyes:'目が 2 組あります：1 組にしてください。',
      p_two_hair:'髪型が 2 つあります：1 つにしてください。', p_half_body:'手と足はセットです。', p_many:'パーツが多すぎます。',
      npcRow:'ID から作った NPC', npcTag:'パーツ {n} 個 · セーブに入ります', putNpc:'NPC {name}', npcFig:'人形は NPC の服を着た {who} を表示します。顔、髪、体はゲームの中でだけ表示されます。',
      npcWarn:'この NPC はまだ誰もゲームで試していません。セーブのバックアップを残してください。', myNpcs:'自分の NPC', npcSave:'自分の NPC に保存', npcSaved:'自分の NPC に保存しました（この PC だけ）。',
      npcNone:'NPC はまだありません。ID から作ってください。', npcCopy:'コードをコピー', npcCopied:'コードをコピーしました。友だちと共有できます。', npcAdd:'コードを追加', npcCodePh:'NPC コードを貼り付け（AXNPC1-…）',
      kerNote:'Kerosene（PC）の保存 NPC や NPC ダンプ（PS5 メニュー）も使えます：ファイルごと貼り付けてください。', kerOne:'保存された NPC：{name}', kerMany:'保存された NPC が {n} 人います。1 人選んでください：', npcCodeBad:'NPC コードではありません。', npcCodeTypo:'このコードには打ち間違いがあります。', npcAdded:'自分の NPC に追加しました。', npcFor:'{who} 用', trial:'お試し',
      r_head:'頭', r_eyes:'目', r_eyecaps:'目のパーツ', r_teeth:'歯', r_brows:'眉', r_lashes:'まつげ', r_hair:'髪型', r_haircolour:'髪の色', r_hands:'手', r_feet:'足', r_build:'体格', r_shape:'体の形', r_complexion:'肌の色', r_overlay:'肌の細部', r_decal:'メイクや跡', r_skinset:'肌', r_bodydecal:'体の跡', r_tattoo:'タトゥー', r_garment:'服'},
    ko:{ids:'ID로 만들기', idsNote:'캐릭터의 부품 ID를 붙여 넣으세요. 플레이어가 공유한 그대로 괜찮아요(메시지 전체도 돼요). 각 ID는 얼굴, 머리, 몸, 피부, 문신, 옷으로 나뉘어요.',
      idsFind:'ID 찾는 곳:', idsPaste:'여기에 ID를 붙여 넣으세요 (예: 0x9E2DD625)', idsRead:'ID 읽기', idsReading:'읽는 중…', idsNone:'ID를 찾지 못했어요. ID는 0x9E2DD625처럼 글자와 숫자 8개예요.',
      idsFailed:'ID를 읽을 수 없어요.', idsSum:'ID {all}개 중 {ok}개를 {who}에게 쓸 수 있어요.', c_face:'얼굴', c_hair:'머리', c_body:'몸', c_skin:'피부', c_tattoos:'문신', c_clothes:'옷', c_out:'쓸 수 없음',
      known:'알려짐: {list}', own:'{who} 본인 것', game:'게임 데이터에 있음', never:'어떤 룩에도 없음', wear:'옷',
      why_unknown:'여기서 모름: 넣지 않아요', why_other:'{other}용', why_item:'몸이나 옷 부품이 아니에요', why_shop:'상점에서 팔아요: 문신 편집기를 쓰세요', why_state:'어떤 룩도 쓰지 않는 상태',
      why_child:'제공 안 함', why_private:'제공 안 함', why_deco:'앞 부품의 일부', why_many:'부품이 너무 많아요', why_whole:'캐릭터 교체의 자기 카드로만 쓸 수 있어요',
      match:'이건 {name}예요.', near:'가장 가까운 룩: {name} (부품의 {p}%).', useCard:'{name} 사용', useNpc:'내 NPC로 사용', npcName:'NPC 이름', npcDefault:'내 NPC',
      p_no_head:'NPC를 만들려면 머리(얼굴)를 넣으세요.', p_own_head:'{who} 본인의 얼굴이에요. 다른 캐릭터의 머리를 넣으세요.', p_two_heads:'머리가 두 개예요: 하나만 남기세요.', p_two_eyes:'눈이 두 쌍이에요: 한 쌍만 남기세요.',
      p_two_hair:'헤어스타일이 두 개예요: 하나만 남기세요.', p_half_body:'손과 발은 함께 가요.', p_many:'부품이 너무 많아요.',
      npcRow:'ID로 만든 NPC', npcTag:'부품 {n}개 · 세이브에 들어가요', putNpc:'NPC {name}', npcFig:'인형은 NPC의 옷을 입은 {who}를 보여 줘요. 얼굴, 머리, 몸은 게임에서만 보여요.',
      npcWarn:'아직 아무도 이 NPC를 게임에서 해 보지 않았어요. 세이브 백업을 남겨 두세요.', myNpcs:'내 NPC', npcSave:'내 NPC에 저장', npcSaved:'내 NPC에 저장했어요 (이 PC에만).',
      npcNone:'아직 NPC가 없어요. ID로 하나 만들어 보세요.', npcCopy:'코드 복사', npcCopied:'코드를 복사했어요. 친구와 공유하세요.', npcAdd:'코드 추가', npcCodePh:'NPC 코드를 붙여 넣으세요 (AXNPC1-…)',
      kerNote:'Kerosene(PC)의 저장된 NPC나 NPC 덤프(PS5 메뉴)도 돼요: 파일 전체를 붙여 넣으세요.', kerOne:'저장된 NPC: {name}', kerMany:'저장된 NPC가 {n}명 있어요. 한 명을 고르세요:', npcCodeBad:'NPC 코드가 아니에요.', npcCodeTypo:'이 코드에 오타가 있어요.', npcAdded:'내 NPC에 추가했어요.', npcFor:'{who}용', trial:'시험판',
      r_head:'머리', r_eyes:'눈', r_eyecaps:'눈 부품', r_teeth:'치아', r_brows:'눈썹', r_lashes:'속눈썹', r_hair:'헤어스타일', r_haircolour:'머리 색', r_hands:'손', r_feet:'발', r_build:'체격', r_shape:'몸 모양', r_complexion:'피부색', r_overlay:'피부 디테일', r_decal:'메이크업이나 자국', r_skinset:'피부', r_bodydecal:'몸 자국', r_tattoo:'문신', r_garment:'옷'},
    es:{ids:'Crear con IDs', idsNote:'Pega los IDs de las piezas de un personaje, tal como los comparten los jugadores (un mensaje entero vale). Cada ID va a su parte: Cara, Pelo, Cuerpo, Piel, Tatuajes o Ropa.',
      idsFind:'Dónde encontrar IDs:', idsPaste:'Pega aquí los IDs, como 0x9E2DD625', idsRead:'Leer los IDs', idsReading:'Leyendo…', idsNone:'No hay ningún ID. Un ID tiene 8 letras y números, como 0x9E2DD625.',
      idsFailed:'No se pudieron leer los IDs.', idsSum:'{ok} de {all} IDs pueden ir en {who}.', c_face:'Cara', c_hair:'Pelo', c_body:'Cuerpo', c_skin:'Piel', c_tattoos:'Tatuajes', c_clothes:'Ropa', c_out:'No se puede usar',
      known:'Conocido: {list}', own:'Propio de {who}', game:'En los datos del juego', never:'No visto en ningún look', wear:'Ropa',
      why_unknown:'No se conoce aquí: se queda fuera', why_other:'Hecho para {other}', why_item:'No es una pieza de cuerpo ni de ropa', why_shop:'Se vende en tiendas: usa el editor de tatuajes', why_state:'Un estado que ningún look usa',
      why_child:'No disponible', why_private:'No disponible', why_deco:'Parte de la pieza anterior', why_many:'Demasiadas piezas', why_whole:'Solo con su propia tarjeta en Cambio de personaje',
      match:'Es {name}.', near:'Look más parecido: {name} ({p}% de sus piezas).', useCard:'Usar {name}', useNpc:'Usar como mi NPC', npcName:'Nombre del NPC', npcDefault:'Mi NPC',
      p_no_head:'Añade una cabeza (Cara) para hacer un NPC.', p_own_head:'Es la cara de {who}. Añade la cabeza de otro personaje.', p_two_heads:'Dos cabezas: deja una.', p_two_eyes:'Dos pares de ojos: deja uno.',
      p_two_hair:'Dos peinados: deja uno.', p_half_body:'Manos y pies van juntos.', p_many:'Demasiadas piezas.',
      npcRow:'NPC hecho con IDs', npcTag:'{n} piezas · va en tu partida', putNpc:'el NPC {name}', npcFig:'La figura muestra a {who} con la ropa del NPC. La cara, el pelo y el cuerpo solo se ven en el juego.',
      npcWarn:'Nadie ha probado aún este NPC en el juego. Guarda una copia de tu partida.', myNpcs:'Mis NPC', npcSave:'Guardar en Mis NPC', npcSaved:'Guardado en Mis NPC (solo en este PC).',
      npcNone:'Aún no hay NPC. Crea uno con IDs.', npcCopy:'Copiar código', npcCopied:'Código copiado. Compártelo con tus amigos.', npcAdd:'Añadir un código', npcCodePh:'Pega un código de NPC (AXNPC1-…)',
      kerNote:'También sirven los NPC guardados de Kerosene (PC) o un volcado de NPC (menús de PS5): pega el archivo entero.', kerOne:'NPC guardado: {name}', kerMany:'Hay {n} NPC guardados. Elige uno:', npcCodeBad:'No es un código de NPC.', npcCodeTypo:'Este código tiene un error.', npcAdded:'Añadido a Mis NPC.', npcFor:'Para {who}', trial:'Prueba',
      r_head:'Cabeza', r_eyes:'Ojos', r_eyecaps:'Párpados', r_teeth:'Dientes', r_brows:'Cejas', r_lashes:'Pestañas', r_hair:'Peinado', r_haircolour:'Color de pelo', r_hands:'Manos', r_feet:'Pies', r_build:'Complexión', r_shape:'Forma del cuerpo', r_complexion:'Tono de piel', r_overlay:'Detalle de piel', r_decal:'Maquillaje o marca', r_skinset:'Piel', r_bodydecal:'Marca del cuerpo', r_tattoo:'Tatuaje', r_garment:'Ropa'},
    'pt-BR':{ids:'Criar com IDs', idsNote:'Cole os IDs das peças de um personagem, do jeito que os jogadores compartilham (uma mensagem inteira serve). Cada ID vai para a sua parte: Rosto, Cabelo, Corpo, Pele, Tatuagens ou Roupas.',
      idsFind:'Onde achar IDs:', idsPaste:'Cole os IDs aqui, como 0x9E2DD625', idsRead:'Ler os IDs', idsReading:'Lendo…', idsNone:'Nenhum ID encontrado. Um ID tem 8 letras e números, como 0x9E2DD625.',
      idsFailed:'Não deu para ler os IDs.', idsSum:'{ok} de {all} IDs podem ir em {who}.', c_face:'Rosto', c_hair:'Cabelo', c_body:'Corpo', c_skin:'Pele', c_tattoos:'Tatuagens', c_clothes:'Roupas', c_out:'Não dá para usar',
      known:'Conhecido: {list}', own:'Da própria {who}', game:'Nos dados do jogo', never:'Nunca visto em um visual', wear:'Roupas',
      why_unknown:'Não é conhecido aqui: fica de fora', why_other:'Feito para {other}', why_item:'Não é peça de corpo nem de roupa', why_shop:'Vendido em lojas: use o editor de tatuagens', why_state:'Um estado que nenhum visual usa',
      why_child:'Não oferecido', why_private:'Não oferecido', why_deco:'Parte da peça anterior', why_many:'Peças demais', why_whole:'Só com o próprio cartão em Troca de personagem',
      match:'É {name}.', near:'Visual mais parecido: {name} ({p}% das peças).', useCard:'Usar {name}', useNpc:'Usar como meu NPC', npcName:'Nome do NPC', npcDefault:'Meu NPC',
      p_no_head:'Adicione uma cabeça (Rosto) para fazer um NPC.', p_own_head:'É o rosto de {who}. Adicione a cabeça de outro personagem.', p_two_heads:'Duas cabeças: deixe uma.', p_two_eyes:'Dois pares de olhos: deixe um.',
      p_two_hair:'Dois penteados: deixe um.', p_half_body:'Mãos e pés vão juntos.', p_many:'Peças demais.',
      npcRow:'NPC feito com IDs', npcTag:'{n} peças · vai no seu save', putNpc:'o NPC {name}', npcFig:'A figura mostra {who} com as roupas do NPC. Rosto, cabelo e corpo só aparecem no jogo.',
      npcWarn:'Ninguém testou este NPC no jogo ainda. Guarde um backup do seu save.', myNpcs:'Meus NPCs', npcSave:'Salvar em Meus NPCs', npcSaved:'Salvo em Meus NPCs (só neste PC).',
      npcNone:'Ainda não há NPCs. Crie um com IDs.', npcCopy:'Copiar código', npcCopied:'Código copiado. Compartilhe com os amigos.', npcAdd:'Adicionar um código', npcCodePh:'Cole um código de NPC (AXNPC1-…)',
      kerNote:'NPCs salvos do Kerosene (PC) ou um dump de NPC (menus de PS5) também servem: cole o arquivo inteiro.', kerOne:'NPC salvo: {name}', kerMany:'Há {n} NPCs salvos aqui. Escolha um:', npcCodeBad:'Isto não é um código de NPC.', npcCodeTypo:'Este código tem um erro de digitação.', npcAdded:'Adicionado a Meus NPCs.', npcFor:'Para {who}', trial:'Teste',
      r_head:'Cabeça', r_eyes:'Olhos', r_eyecaps:'Pálpebras', r_teeth:'Dentes', r_brows:'Sobrancelhas', r_lashes:'Cílios', r_hair:'Penteado', r_haircolour:'Cor do cabelo', r_hands:'Mãos', r_feet:'Pés', r_build:'Porte', r_shape:'Forma do corpo', r_complexion:'Tom de pele', r_overlay:'Detalhe da pele', r_decal:'Maquiagem ou marca', r_skinset:'Pele', r_bodydecal:'Marca no corpo', r_tattoo:'Tatuagem', r_garment:'Roupas'},
    de:{ids:'Aus IDs bauen', idsNote:'Füge die Teile-IDs eines Charakters ein, so wie Spieler sie teilen (eine ganze Nachricht geht auch). Jede ID kommt in ihren Teil: Gesicht, Haare, Körper, Haut, Tattoos oder Kleidung.',
      idsFind:'Wo es IDs gibt:', idsPaste:'IDs hier einfügen, z. B. 0x9E2DD625', idsRead:'IDs lesen', idsReading:'Wird gelesen…', idsNone:'Keine ID gefunden. Eine ID hat 8 Buchstaben und Ziffern, z. B. 0x9E2DD625.',
      idsFailed:'Die IDs konnten nicht gelesen werden.', idsSum:'{ok} von {all} IDs passen zu {who}.', c_face:'Gesicht', c_hair:'Haare', c_body:'Körper', c_skin:'Haut', c_tattoos:'Tattoos', c_clothes:'Kleidung', c_out:'Nicht nutzbar',
      known:'Bekannt: {list}', own:'Von {who} selbst', game:'In den Daten des Spiels', never:'In keinem Look gesehen', wear:'Kleidung',
      why_unknown:'Hier unbekannt: bleibt draußen', why_other:'Für {other} gemacht', why_item:'Kein Körper- oder Kleidungsteil', why_shop:'Im Laden zu kaufen: nimm den Tattoo-Editor', why_state:'Ein Zustand, den kein Look nutzt',
      why_child:'Nicht angeboten', why_private:'Nicht angeboten', why_deco:'Teil des Teils davor', why_many:'Zu viele Teile', why_whole:'Nur mit seiner eigenen Karte unter Charaktertausch',
      match:'Das ist {name}.', near:'Ähnlichster Look: {name} ({p} % seiner Teile).', useCard:'{name} nehmen', useNpc:'Als meinen NPC nehmen', npcName:'Name des NPC', npcDefault:'Mein NPC',
      p_no_head:'Füge einen Kopf (Gesicht) hinzu, um einen NPC zu bauen.', p_own_head:'Das ist das eigene Gesicht von {who}. Füge den Kopf eines anderen Charakters hinzu.', p_two_heads:'Zwei Köpfe: behalte einen.', p_two_eyes:'Zwei Paar Augen: behalte eins.',
      p_two_hair:'Zwei Frisuren: behalte eine.', p_half_body:'Hände und Füße gehören zusammen.', p_many:'Zu viele Teile.',
      npcRow:'NPC aus IDs', npcTag:'{n} Teile · kommt in deinen Spielstand', putNpc:'den NPC {name}', npcFig:'Die Figur zeigt {who} mit der Kleidung des NPC. Gesicht, Haare und Körper zeigen sich nur im Spiel.',
      npcWarn:'Diesen NPC hat noch niemand im Spiel probiert. Behalte eine Sicherung deines Spielstands.', myNpcs:'Meine NPCs', npcSave:'In Meine NPCs speichern', npcSaved:'In Meine NPCs gespeichert (nur auf diesem PC).',
      npcNone:'Noch keine NPCs. Bau einen aus IDs.', npcCopy:'Code kopieren', npcCopied:'Code kopiert. Teile ihn mit Freunden.', npcAdd:'Code hinzufügen', npcCodePh:'NPC-Code einfügen (AXNPC1-…)',
      kerNote:'Gespeicherte NPCs aus Kerosene (PC) oder ein NPC-Dump (PS5-Menüs) gehen auch: füge die ganze Datei ein.', kerOne:'Gespeicherter NPC: {name}', kerMany:'Hier sind {n} gespeicherte NPCs. Wähle einen:', npcCodeBad:'Das ist kein NPC-Code.', npcCodeTypo:'Dieser Code hat einen Tippfehler.', npcAdded:'Zu Meine NPCs hinzugefügt.', npcFor:'Für {who}', trial:'Test',
      r_head:'Kopf', r_eyes:'Augen', r_eyecaps:'Augenlider', r_teeth:'Zähne', r_brows:'Augenbrauen', r_lashes:'Wimpern', r_hair:'Frisur', r_haircolour:'Haarfarbe', r_hands:'Hände', r_feet:'Füße', r_build:'Statur', r_shape:'Körperform', r_complexion:'Hautton', r_overlay:'Hautdetail', r_decal:'Make-up oder Mal', r_skinset:'Haut', r_bodydecal:'Körpermal', r_tattoo:'Tätowierung', r_garment:'Kleidung'},
    fr:{ids:'Créer avec des ID', idsNote:'Collez les ID des pièces d’un personnage, tels que les joueurs les partagent (un message entier convient). Chaque ID va dans sa partie : Visage, Cheveux, Corps, Peau, Tatouages ou Vêtements.',
      idsFind:'Où trouver des ID :', idsPaste:'Collez les ID ici, comme 0x9E2DD625', idsRead:'Lire les ID', idsReading:'Lecture…', idsNone:'Aucun ID trouvé. Un ID a 8 lettres et chiffres, comme 0x9E2DD625.',
      idsFailed:'Les ID n’ont pas pu être lus.', idsSum:'{ok} ID sur {all} peuvent aller sur {who}.', c_face:'Visage', c_hair:'Cheveux', c_body:'Corps', c_skin:'Peau', c_tattoos:'Tatouages', c_clothes:'Vêtements', c_out:'Inutilisable',
      known:'Connu : {list}', own:'À {who}', game:'Dans les données du jeu', never:'Jamais vu dans un look', wear:'Vêtements',
      why_unknown:'Inconnu ici : reste dehors', why_other:'Fait pour {other}', why_item:'Pas une pièce de corps ni de vêtement', why_shop:'Vendu en boutique : utilisez l’éditeur de tatouages', why_state:'Un état qu’aucun look n’utilise',
      why_child:'Non proposé', why_private:'Non proposé', why_deco:'Partie de la pièce d’avant', why_many:'Trop de pièces', why_whole:'Seulement avec sa propre carte dans Échange de personnage',
      match:'C’est {name}.', near:'Look le plus proche : {name} ({p} % de ses pièces).', useCard:'Prendre {name}', useNpc:'Prendre comme mon PNJ', npcName:'Nom du PNJ', npcDefault:'Mon PNJ',
      p_no_head:'Ajoutez une tête (Visage) pour faire un PNJ.', p_own_head:'C’est le visage de {who}. Ajoutez la tête d’un autre personnage.', p_two_heads:'Deux têtes : gardez-en une.', p_two_eyes:'Deux paires d’yeux : gardez-en une.',
      p_two_hair:'Deux coiffures : gardez-en une.', p_half_body:'Les mains et les pieds vont ensemble.', p_many:'Trop de pièces.',
      npcRow:'PNJ fait d’ID', npcTag:'{n} pièces · va dans votre sauvegarde', putNpc:'le PNJ {name}', npcFig:'La figurine montre {who} avec les vêtements du PNJ. Le visage, les cheveux et le corps ne se voient qu’en jeu.',
      npcWarn:'Personne n’a encore essayé ce PNJ en jeu. Gardez une copie de votre sauvegarde.', myNpcs:'Mes PNJ', npcSave:'Enregistrer dans Mes PNJ', npcSaved:'Enregistré dans Mes PNJ (sur ce PC seulement).',
      npcNone:'Pas encore de PNJ. Créez-en un avec des ID.', npcCopy:'Copier le code', npcCopied:'Code copié. Partagez-le avec vos amis.', npcAdd:'Ajouter un code', npcCodePh:'Collez un code de PNJ (AXNPC1-…)',
      kerNote:'Les PNJ enregistrés de Kerosene (PC) ou un dump de PNJ (menus PS5) marchent aussi : collez le fichier entier.', kerOne:'PNJ enregistré : {name}', kerMany:'{n} PNJ enregistrés ici. Choisissez-en un :', npcCodeBad:'Ce n’est pas un code de PNJ.', npcCodeTypo:'Ce code contient une faute.', npcAdded:'Ajouté à Mes PNJ.', npcFor:'Pour {who}', trial:'Essai',
      r_head:'Tête', r_eyes:'Yeux', r_eyecaps:'Paupières', r_teeth:'Dents', r_brows:'Sourcils', r_lashes:'Cils', r_hair:'Coiffure', r_haircolour:'Couleur des cheveux', r_hands:'Mains', r_feet:'Pieds', r_build:'Carrure', r_shape:'Forme du corps', r_complexion:'Teint', r_overlay:'Détail de peau', r_decal:'Maquillage ou marque', r_skinset:'Peau', r_bodydecal:'Marque du corps', r_tattoo:'Tatouage', r_garment:'Vêtements'},
    ru:{ids:'Собрать из ID', idsNote:'Вставьте ID деталей персонажа так, как ими делятся игроки (можно целое сообщение). Каждый ID попадёт в свою часть: лицо, волосы, тело, кожа, тату или одежда.',
      idsFind:'Где найти ID:', idsPaste:'Вставьте ID сюда, например 0x9E2DD625', idsRead:'Прочитать ID', idsReading:'Читаем…', idsNone:'ID не найдено. ID — это 8 букв и цифр, например 0x9E2DD625.',
      idsFailed:'Не удалось прочитать ID.', idsSum:'Для {who} подходит {ok} из {all} ID.', c_face:'Лицо', c_hair:'Волосы', c_body:'Тело', c_skin:'Кожа', c_tattoos:'Тату', c_clothes:'Одежда', c_out:'Нельзя использовать',
      known:'Известно: {list}', own:'Своё у {who}', game:'Есть в данных игры', never:'Не встречалось ни в одном образе', wear:'Одежда',
      why_unknown:'Здесь неизвестно: не добавляется', why_other:'Сделано для {other}', why_item:'Не деталь тела или одежды', why_shop:'Продаётся в магазинах: используйте редактор тату', why_state:'Состояние, которое не использует ни один образ',
      why_child:'Не предлагается', why_private:'Не предлагается', why_deco:'Часть предыдущей детали', why_many:'Слишком много деталей', why_whole:'Только своей карточкой в разделе «Смена персонажа»',
      match:'Это {name}.', near:'Самый похожий образ: {name} ({p}% его деталей).', useCard:'Взять {name}', useNpc:'Сделать моим NPC', npcName:'Имя NPC', npcDefault:'Мой NPC',
      p_no_head:'Добавьте голову (лицо), чтобы сделать NPC.', p_own_head:'Это собственное лицо {who}. Добавьте голову другого персонажа.', p_two_heads:'Две головы: оставьте одну.', p_two_eyes:'Две пары глаз: оставьте одну.',
      p_two_hair:'Две причёски: оставьте одну.', p_half_body:'Руки и ноги идут вместе.', p_many:'Слишком много деталей.',
      npcRow:'NPC из ID', npcTag:'Деталей: {n} · попадёт в сохранение', putNpc:'NPC {name}', npcFig:'Фигура показывает {who} в одежде NPC. Лицо, волосы и тело видны только в игре.',
      npcWarn:'Этот NPC ещё никто не пробовал в игре. Сохраните копию своего сохранения.', myNpcs:'Мои NPC', npcSave:'Сохранить в «Мои NPC»', npcSaved:'Сохранено в «Мои NPC» (только на этом ПК).',
      npcNone:'Пока нет NPC. Соберите его из ID.', npcCopy:'Копировать код', npcCopied:'Код скопирован. Поделитесь им с друзьями.', npcAdd:'Добавить код', npcCodePh:'Вставьте код NPC (AXNPC1-…)',
      kerNote:'Подойдут и сохранённые NPC из Kerosene (ПК) или дамп NPC (меню PS5): вставьте весь файл.', kerOne:'Сохранённый NPC: {name}', kerMany:'Здесь {n} сохранённых NPC. Выберите одного:', npcCodeBad:'Это не код NPC.', npcCodeTypo:'В этом коде опечатка.', npcAdded:'Добавлено в «Мои NPC».', npcFor:'Для {who}', trial:'Проба',
      r_head:'Голова', r_eyes:'Глаза', r_eyecaps:'Веки', r_teeth:'Зубы', r_brows:'Брови', r_lashes:'Ресницы', r_hair:'Причёска', r_haircolour:'Цвет волос', r_hands:'Руки', r_feet:'Ступни', r_build:'Телосложение', r_shape:'Форма тела', r_complexion:'Тон кожи', r_overlay:'Деталь кожи', r_decal:'Макияж или отметина', r_skinset:'Кожа', r_bodydecal:'Отметина на теле', r_tattoo:'Тату', r_garment:'Одежда'}};
  // 2.1.4 Use anyway (Trial; the owner: "say like never seen, but use anyways ... you can confirm"): an ID no table here places can
  // still go in as the part the user picks; the engine checks the pick again (engine/npc_ids.py USE ANYWAY)
  const ANY_COPY = {
    en:{anyNever:'Never seen', anyPick:'Use it as…', anyBtn:'Use anyway', anyFirst:'Pick what the ID is first (Use it as…).',
      anyWarn:'We have never seen this ID. It may not show or may not work in the game. Keep your backup.', anyUsed:'Never seen · used as {part}'},
    zh:{anyNever:'从没见过', anyPick:'当作…使用', anyBtn:'仍然使用', anyFirst:'请先选择这个 ID 是什么（当作…使用）。',
      anyWarn:'我们从没见过这个 ID。它在游戏里可能不显示或不起作用。请保留备份。', anyUsed:'从没见过 · 当作{part}使用'},
    'zh-TW':{anyNever:'從沒見過', anyPick:'當作…使用', anyBtn:'仍然使用', anyFirst:'請先選擇這個 ID 是什麼（當作…使用）。',
      anyWarn:'我們從沒見過這個 ID。它在遊戲裡可能不顯示或不起作用。請保留備份。', anyUsed:'從沒見過 · 當作{part}使用'},
    ja:{anyNever:'見たことがありません', anyPick:'これとして使う…', anyBtn:'それでも使う', anyFirst:'先にこの ID が何かを選んでください（これとして使う…）。',
      anyWarn:'この ID は見たことがありません。ゲームで表示されない、または動かないかもしれません。バックアップを残してください。', anyUsed:'見たことがありません · {part}として使用'},
    ko:{anyNever:'본 적 없음', anyPick:'이것으로 쓰기…', anyBtn:'그래도 사용', anyFirst:'먼저 이 ID가 무엇인지 고르세요 (이것으로 쓰기…).',
      anyWarn:'이 ID는 본 적이 없어요. 게임에서 보이지 않거나 작동하지 않을 수 있어요. 백업을 남겨 두세요.', anyUsed:'본 적 없음 · {part}(으)로 사용'},
    es:{anyNever:'Nunca visto', anyPick:'Usar como…', anyBtn:'Usar igualmente', anyFirst:'Elige primero qué es el ID (Usar como…).',
      anyWarn:'Nunca hemos visto este ID. Puede que no se vea o no funcione en el juego. Guarda tu copia de seguridad.', anyUsed:'Nunca visto · usado como {part}'},
    'pt-BR':{anyNever:'Nunca visto', anyPick:'Usar como…', anyBtn:'Usar mesmo assim', anyFirst:'Escolha primeiro o que é o ID (Usar como…).',
      anyWarn:'Nunca vimos este ID. Ele pode não aparecer ou não funcionar no jogo. Guarde seu backup.', anyUsed:'Nunca visto · usado como {part}'},
    de:{anyNever:'Nie gesehen', anyPick:'Benutzen als…', anyBtn:'Trotzdem benutzen', anyFirst:'Wähle zuerst, was die ID ist (Benutzen als…).',
      anyWarn:'Diese ID haben wir nie gesehen. Sie wird im Spiel vielleicht nicht angezeigt oder funktioniert nicht. Behalte deine Sicherung.', anyUsed:'Nie gesehen · benutzt als {part}'},
    fr:{anyNever:'Jamais vu', anyPick:'Utiliser comme…', anyBtn:'Utiliser quand même', anyFirst:'Choisissez d’abord ce qu’est l’ID (Utiliser comme…).',
      anyWarn:'Nous n’avons jamais vu cet ID. Il peut ne pas s’afficher ou ne pas marcher dans le jeu. Gardez votre sauvegarde.', anyUsed:'Jamais vu · utilisé comme {part}'},
    ru:{anyNever:'Ни разу не видели', anyPick:'Использовать как…', anyBtn:'Всё равно использовать', anyFirst:'Сначала выберите, что это за ID (Использовать как…).',
      anyWarn:'Мы ни разу не видели этот ID. В игре он может не появиться или не работать. Сохраните резервную копию.', anyUsed:'Ни разу не видели · как {part}'}};
  for (const [k, v] of Object.entries(ANY_COPY)) Object.assign(NPC_COPY[k], v);
  // 2.1.11 (the owner: "I don't understand. This is not very clear"; users can't find how to write the look; on his PS5 Jason's denim shirt
  // poked through the big body of a monster): the picked look's box is named with the look ("With Farm Monster Man's clothes") and says
  // what it does as it is now (a body of its own, body kits or a monster's: its own clothes made for it, or the player's that may not fit;
  // a face with hair only: its clothes go on too, or the player's stay); Lock / Remove / Favourite have words; "Apply to my save" (the
  // bar's and the one under Your look) is the main button with the next step under it; "Keep in My looks" (this PC only) the small one;
  // the rail's fold-outs
  const CARD_COPY = {
    en:{apply:'Apply to my save', applyNext:'Then press {button} and upload.', keep:'Keep in My looks', keepNote:'For later, on this PC. It does not change your save.',
      dressWith:'With {name}’s clothes', dressWithBody:'With {name}’s own body', dressBodyHe:'His own clothes, made for his body.', dressBodyShe:'Her own clothes, made for her body.',
      dressOwnHe:'His own body, without your clothes.', dressOwnShe:'Her own body, without your clothes.', dressFaceHe:'His own clothes go on too.', dressFaceShe:'Her own clothes go on too.',
      dressKeepBody:'Your clothes stay. They may not fit this body.', dressKeepFace:'Only face and hair. Your clothes stay.',
      dressFitAll:'Their clothes: all can show ({m}).', dressFitSome:'Their clothes: {n} of {m} can show. No drawing data for the rest ({left}), so your own clothes stay there.', dressFitNone:'Their clothes: none can show ({m} without drawing data), so you keep your own clothes.',
      aLock:'Lock', aLocked:'Locked', aRemove:'Remove', aFav:'Favourite', foldN:'{n} parts', foldHits:'{n} found'},
    zh:{apply:'应用到我的存档', applyNext:'然后按“{button}”，再传回。', keep:'保存到我的造型', keepNote:'留着以后用，只在这台电脑上。不会改变你的存档。',
      dressWith:'穿{name}的衣服', dressWithBody:'用{name}自己的身体', dressBodyHe:'他自己的衣服，为他的身体做的。', dressBodyShe:'她自己的衣服，为她的身体做的。',
      dressOwnHe:'他自己的身体，不穿你的衣服。', dressOwnShe:'她自己的身体，不穿你的衣服。', dressFaceHe:'他自己的衣服也一起穿上。', dressFaceShe:'她自己的衣服也一起穿上。',
      dressKeepBody:'你的衣服保留。可能不合这个身体。', dressKeepFace:'只换脸和头发。你的衣服保留。',
      dressFitAll:'他们的衣服：{m} 件都能显示。', dressFitSome:'他们的衣服：{m} 件中有 {n} 件能显示。另外 {left} 件没有绘制数据，那里会保留你自己的衣服。', dressFitNone:'他们的衣服：{m} 件都不能显示（没有绘制数据），所以你保留自己的衣服。',
      aLock:'锁定', aLocked:'已锁定', aRemove:'移除', aFav:'收藏', foldN:'{n} 个部件', foldHits:'找到 {n} 个'},
    'zh-TW':{apply:'套用到我的存檔', applyNext:'然後按「{button}」，再傳回。', keep:'儲存到我的造型', keepNote:'留著以後用，只在這台電腦上。不會改變你的存檔。',
      dressWith:'穿{name}的衣服', dressWithBody:'用{name}自己的身體', dressBodyHe:'他自己的衣服，為他的身體做的。', dressBodyShe:'她自己的衣服，為她的身體做的。',
      dressOwnHe:'他自己的身體，不穿你的衣服。', dressOwnShe:'她自己的身體，不穿你的衣服。', dressFaceHe:'他自己的衣服也一起穿上。', dressFaceShe:'她自己的衣服也一起穿上。',
      dressKeepBody:'你的衣服保留。可能不合這個身體。', dressKeepFace:'只換臉和頭髮。你的衣服保留。',
      dressFitAll:'他們的衣服：{m} 件都能顯示。', dressFitSome:'他們的衣服：{m} 件中有 {n} 件能顯示。另外 {left} 件沒有繪製資料，那裡會保留你自己的衣服。', dressFitNone:'他們的衣服：{m} 件都不能顯示（沒有繪製資料），所以你保留自己的衣服。',
      aLock:'鎖定', aLocked:'已鎖定', aRemove:'移除', aFav:'收藏', foldN:'{n} 個部件', foldHits:'找到 {n} 個'},
    ja:{apply:'セーブに反映', applyNext:'そのあと「{button}」を押して転送してください。', keep:'マイルックに保存', keepNote:'あとで使うために、この PC だけに残します。セーブは変わりません。',
      dressWith:'{name}の服を着る', dressWithBody:'{name}専用の体にする', dressBodyHe:'この体に合わせて作られた、彼自身の服です。', dressBodyShe:'この体に合わせて作られた、彼女自身の服です。',
      dressOwnHe:'彼自身の体です。あなたの服は脱ぎます。', dressOwnShe:'彼女自身の体です。あなたの服は脱ぎます。', dressFaceHe:'彼自身の服も一緒に着ます。', dressFaceShe:'彼女自身の服も一緒に着ます。',
      dressKeepBody:'あなたの服のままです。この体に合わないかもしれません。', dressKeepFace:'顔と髪だけです。服はあなたのままです。',
      dressFitAll:'このキャラクターの服：{m} 点すべて表示できます。', dressFitSome:'このキャラクターの服：{m} 点中 {n} 点が表示できます。残りの {left} 点は描画データがないので、そこはあなたの服のままです。', dressFitNone:'このキャラクターの服：{m} 点とも表示できません（描画データがありません）。服はあなたのままです。',
      aLock:'ロック', aLocked:'ロック中', aRemove:'外す', aFav:'お気に入り', foldN:'{n} 個のパーツ', foldHits:'{n} 件ヒット'},
    ko:{apply:'내 세이브에 적용', applyNext:'그다음 ‘{button}’ 버튼을 누르고 전송하세요.', keep:'내 룩에 보관', keepNote:'나중을 위해 이 PC에만 둬요. 세이브는 바뀌지 않아요.',
      dressWith:'{name}의 옷 입기', dressWithBody:'{name}의 몸 그대로', dressBodyHe:'그의 몸에 맞게 만든 그 자신의 옷이에요.', dressBodyShe:'그녀의 몸에 맞게 만든 그녀 자신의 옷이에요.',
      dressOwnHe:'그 자신의 몸이에요. 지금 입은 옷은 벗어요.', dressOwnShe:'그녀 자신의 몸이에요. 지금 입은 옷은 벗어요.', dressFaceHe:'그 자신의 옷도 함께 입어요.', dressFaceShe:'그녀 자신의 옷도 함께 입어요.',
      dressKeepBody:'지금 입은 옷은 그대로예요. 이 몸에 맞지 않을 수 있어요.', dressKeepFace:'얼굴과 머리만 바뀌어요. 옷은 그대로예요.',
      dressFitAll:'그 캐릭터의 옷: {m}개 모두 보일 수 있어요.', dressFitSome:'그 캐릭터의 옷: {m}개 중 {n}개가 보일 수 있어요. 나머지 {left}개는 그리기 데이터가 없어서 그 자리에는 내 옷이 그대로 남아요.', dressFitNone:'그 캐릭터의 옷: {m}개 모두 보일 수 없어요(그리기 데이터 없음). 내 옷이 그대로예요.',
      aLock:'잠금', aLocked:'잠김', aRemove:'빼기', aFav:'즐겨찾기', foldN:'파츠 {n}개', foldHits:'{n}개 찾음'},
    es:{apply:'Aplicar a mi partida', applyNext:'Después pulsa «{button}» y envía.', keep:'Guardar en Mis looks', keepNote:'Para más tarde, en este PC. No cambia tu partida.',
      dressWith:'Con la ropa de {name}', dressWithBody:'Con el cuerpo de {name}', dressBodyHe:'Su propia ropa, hecha para su cuerpo.', dressBodyShe:'Su propia ropa, hecha para su cuerpo.',
      dressOwnHe:'Su propio cuerpo, sin tu ropa.', dressOwnShe:'Su propio cuerpo, sin tu ropa.', dressFaceHe:'También se pone su propia ropa.', dressFaceShe:'También se pone su propia ropa.',
      dressKeepBody:'Tu ropa se queda. Puede que no le quede bien a este cuerpo.', dressKeepFace:'Solo cara y pelo. Tu ropa se queda.',
      dressFitAll:'Su ropa: se ve toda ({m}).', dressFitSome:'Su ropa: se puede ver una parte ({n} de {m}). Sin datos de dibujo para el resto ({left}), así que ahí se queda tu propia ropa.', dressFitNone:'Su ropa: no se puede ver nada ({m} sin datos de dibujo), así que te quedas con tu propia ropa.',
      aLock:'Bloquear', aLocked:'Bloqueado', aRemove:'Quitar', aFav:'Favorito', foldN:'{n} piezas', foldHits:'{n} encontradas'},
    'pt-BR':{apply:'Aplicar ao meu save', applyNext:'Depois aperte “{button}” e envie.', keep:'Guardar em Meus looks', keepNote:'Para depois, neste PC. Não muda o seu save.',
      dressWith:'Com as roupas de {name}', dressWithBody:'Com o corpo de {name}', dressBodyHe:'As roupas dele, feitas para o corpo dele.', dressBodyShe:'As roupas dela, feitas para o corpo dela.',
      dressOwnHe:'O próprio corpo dele, sem as suas roupas.', dressOwnShe:'O próprio corpo dela, sem as suas roupas.', dressFaceHe:'As roupas dele também vão junto.', dressFaceShe:'As roupas dela também vão junto.',
      dressKeepBody:'Suas roupas ficam. Elas podem não servir neste corpo.', dressKeepFace:'Só rosto e cabelo. Suas roupas ficam.',
      dressFitAll:'As roupas: tudo pode aparecer ({m}).', dressFitSome:'As roupas: uma parte pode aparecer ({n} de {m}). Sem dados de desenho para o resto ({left}), então ali ficam as suas roupas.', dressFitNone:'As roupas: nada pode aparecer ({m} sem dados de desenho), então você fica com as suas roupas.',
      aLock:'Travar', aLocked:'Travado', aRemove:'Remover', aFav:'Favorito', foldN:'{n} peças', foldHits:'{n} encontradas'},
    de:{apply:'In Spielstand übernehmen', applyNext:'Dann „{button}“ drücken und senden.', keep:'In Meine Looks legen', keepNote:'Für später, auf diesem PC. Dein Spielstand ändert sich nicht.',
      dressWith:'Mit der Kleidung von {name}', dressWithBody:'Mit dem eigenen Körper von {name}', dressBodyHe:'Seine eigene Kleidung, für seinen Körper gemacht.', dressBodyShe:'Ihre eigene Kleidung, für ihren Körper gemacht.',
      dressOwnHe:'Sein eigener Körper, ohne deine Kleidung.', dressOwnShe:'Ihr eigener Körper, ohne deine Kleidung.', dressFaceHe:'Seine eigene Kleidung kommt mit.', dressFaceShe:'Ihre eigene Kleidung kommt mit.',
      dressKeepBody:'Deine Kleidung bleibt. Sie passt vielleicht nicht zu diesem Körper.', dressKeepFace:'Nur Gesicht und Haare. Deine Kleidung bleibt.',
      dressFitAll:'Die Kleidung: Alles kann zu sehen sein ({m}).', dressFitSome:'Die Kleidung: Teilweise zu sehen ({n} von {m}). Für den Rest ({left}) gibt es keine Zeichendaten, dort bleibt deine eigene Kleidung.', dressFitNone:'Die Kleidung: Nichts davon kann zu sehen sein ({m} ohne Zeichendaten), deine eigene Kleidung bleibt.',
      aLock:'Fixieren', aLocked:'Fixiert', aRemove:'Entfernen', aFav:'Favorit', foldN:'{n} Teile', foldHits:'{n} gefunden'},
    fr:{apply:'Appliquer à ma sauvegarde', applyNext:'Puis appuyez sur « {button} » et envoyez.', keep:'Garder dans Mes looks', keepNote:'Pour plus tard, sur ce PC. Votre sauvegarde ne change pas.',
      dressWith:'Avec les vêtements de {name}', dressWithBody:'Avec le corps de {name}', dressBodyHe:'Ses propres vêtements, faits pour son corps.', dressBodyShe:'Ses propres vêtements, faits pour son corps.',
      dressOwnHe:'Son propre corps, sans vos vêtements.', dressOwnShe:'Son propre corps, sans vos vêtements.', dressFaceHe:'Ses propres vêtements viennent aussi.', dressFaceShe:'Ses propres vêtements viennent aussi.',
      dressKeepBody:'Vos vêtements restent. Ils peuvent ne pas aller à ce corps.', dressKeepFace:'Seulement le visage et les cheveux. Vos vêtements restent.',
      dressFitAll:'Ses vêtements : tout peut s’afficher ({m}).', dressFitSome:'Ses vêtements : une partie peut s’afficher ({n} sur {m}). Pas de données d’affichage pour le reste ({left}), donc vos vêtements restent à leur place.', dressFitNone:'Ses vêtements : rien ne peut s’afficher ({m} sans données d’affichage), vous gardez donc vos vêtements.',
      aLock:'Bloquer', aLocked:'Bloqué', aRemove:'Retirer', aFav:'Favori', foldN:'{n} pièces', foldHits:'{n} trouvées'},
    ru:{apply:'Применить к сохранению', applyNext:'Затем нажмите «{button}» и отправьте.', keep:'Оставить в «Мои образы»', keepNote:'На потом, на этом ПК. Ваше сохранение не меняется.',
      dressWith:'В одежде персонажа {name}', dressWithBody:'С телом персонажа {name}', dressBodyHe:'Его собственная одежда, сделанная для его тела.', dressBodyShe:'Её собственная одежда, сделанная для её тела.',
      dressOwnHe:'Его собственное тело, без вашей одежды.', dressOwnShe:'Её собственное тело, без вашей одежды.', dressFaceHe:'Его одежда тоже надевается.', dressFaceShe:'Её одежда тоже надевается.',
      dressKeepBody:'Ваша одежда остаётся. Она может не подойти этому телу.', dressKeepFace:'Только лицо и волосы. Ваша одежда остаётся.',
      dressFitAll:'Одежда персонажа: отображаться могут все вещи ({m}).', dressFitSome:'Одежда персонажа: можно показать {n} из {m}. Для остальных ({left}) нет данных отрисовки, поэтому там остаётся ваша одежда.', dressFitNone:'Одежда персонажа: ни одна вещь ({m}) не может отображаться, нет данных отрисовки. Ваша одежда остаётся.',
      aLock:'Закрепить', aLocked:'Закреплено', aRemove:'Убрать', aFav:'Избранное', foldN:'Деталей: {n}', foldHits:'Найдено: {n}'}};
  for (const [k, v] of Object.entries(CARD_COPY)) Object.assign(NPC_COPY[k], v);
  // 2.1.17 Eyes (Trial; players saw a character from IDs get blue eyes on a PS5 with Sam Billysgang's eye kit): the row under the
  // list ("Eyes", the engine's choices: engine/npc_ids.py EYES), the piece picked there and an eye kit it puts out of the list
  const EYES_COPY = {
    en:{eyesOwn:'Their own eyes', eyesMine:'{who}’s own eyes', eyesOf:'{name}’s eyes', eyesBlue:'Blue', eyesSeen:'players saw it on a PS5', eyesBlueLike:'Blue (like Sam Billysgang’s, not tested on a PS5 yet)',
      eyesLine:'Eye colour works on a character built from IDs. Lucia’s and Jason’s own faces: not yet.', eyesPicked:'Picked under Eyes', why_eyes:'Your pick under Eyes is used instead'},
    zh:{eyesOwn:'原来的眼睛', eyesMine:'{who} 自己的眼睛', eyesOf:'{name} 的眼睛', eyesBlue:'蓝色', eyesSeen:'玩家在 PS5 上看到过', eyesBlueLike:'蓝色（和 Sam Billysgang 的一样，还没在 PS5 上测试过）',
      eyesLine:'眼睛颜色适用于用 ID 制作的角色。Lucia 和 Jason 自己的脸：暂时还不行。', eyesPicked:'在“眼睛”里选的', why_eyes:'改用你在“眼睛”里选的'},
    'zh-TW':{eyesOwn:'原來的眼睛', eyesMine:'{who} 自己的眼睛', eyesOf:'{name} 的眼睛', eyesBlue:'藍色', eyesSeen:'玩家在 PS5 上看過', eyesBlueLike:'藍色（和 Sam Billysgang 的一樣，還沒在 PS5 上測試過）',
      eyesLine:'眼睛顏色適用於用 ID 製作的角色。Lucia 和 Jason 自己的臉：暫時還不行。', eyesPicked:'在「眼睛」裡選的', why_eyes:'改用你在「眼睛」裡選的'},
    ja:{eyesOwn:'元の目', eyesMine:'{who} 自身の目', eyesOf:'{name}の目', eyesBlue:'青', eyesSeen:'プレイヤーが PS5 で確認', eyesBlueLike:'青（Sam Billysgang と同じ。PS5 ではまだ試していません）',
      eyesLine:'目の色は ID から作ったキャラクターで使えます。Lucia と Jason 自身の顔：まだです。', eyesPicked:'「目」で選んだもの', why_eyes:'「目」で選んだものを代わりに使います'},
    ko:{eyesOwn:'원래 눈', eyesMine:'{who} 본인의 눈', eyesOf:'{name}의 눈', eyesBlue:'파란색', eyesSeen:'플레이어가 PS5에서 확인', eyesBlueLike:'파란색 (Sam Billysgang과 같음, 아직 PS5에서 테스트 안 됨)',
      eyesLine:'눈 색은 ID로 만든 캐릭터에 적용돼요. Lucia와 Jason 본인의 얼굴: 아직 안 돼요.', eyesPicked:'‘눈’에서 고른 것', why_eyes:'‘눈’에서 고른 것을 대신 써요'},
    es:{eyesOwn:'Sus propios ojos', eyesMine:'Los propios ojos de {who}', eyesOf:'Ojos de {name}', eyesBlue:'Azul', eyesSeen:'los jugadores lo vieron en una PS5', eyesBlueLike:'Azul (como los de Sam Billysgang, aún sin probar en una PS5)',
      eyesLine:'El color de ojos funciona en un personaje hecho con IDs. Las caras propias de Lucia y Jason: aún no.', eyesPicked:'Elegido en Ojos', why_eyes:'Se usa lo que elegiste en Ojos'},
    'pt-BR':{eyesOwn:'Os próprios olhos', eyesMine:'Os próprios olhos de {who}', eyesOf:'Olhos de {name}', eyesBlue:'Azul', eyesSeen:'jogadores viram no PS5', eyesBlueLike:'Azul (como os de Sam Billysgang, ainda não testado no PS5)',
      eyesLine:'A cor dos olhos funciona em um personagem feito com IDs. Os rostos de Lucia e Jason: ainda não.', eyesPicked:'Escolhido em Olhos', why_eyes:'No lugar vai o que você escolheu em Olhos'},
    de:{eyesOwn:'Eigene Augen', eyesMine:'Eigene Augen von {who}', eyesOf:'Augen von {name}', eyesBlue:'Blau', eyesSeen:'Spieler sahen es auf einer PS5', eyesBlueLike:'Blau (wie bei Sam Billysgang, noch nicht auf einer PS5 getestet)',
      eyesLine:'Die Augenfarbe geht bei einem Charakter aus IDs. Die eigenen Gesichter von Lucia und Jason: noch nicht.', eyesPicked:'Unter Augen gewählt', why_eyes:'Stattdessen kommt deine Wahl unter Augen'},
    fr:{eyesOwn:'Leurs propres yeux', eyesMine:'Les propres yeux de {who}', eyesOf:'Yeux de {name}', eyesBlue:'Bleu', eyesSeen:'des joueurs l’ont vu sur PS5', eyesBlueLike:'Bleu (comme ceux de Sam Billysgang, pas encore testé sur PS5)',
      eyesLine:'La couleur des yeux marche sur un personnage fait d’ID. Les visages de Lucia et de Jason : pas encore.', eyesPicked:'Choisi sous Yeux', why_eyes:'Votre choix sous Yeux est pris à la place'},
    ru:{eyesOwn:'Свои глаза', eyesMine:'Собственные глаза персонажа {who}', eyesOf:'Глаза персонажа {name}', eyesBlue:'Голубые', eyesSeen:'игроки видели это на PS5', eyesBlueLike:'Голубые (как у Sam Billysgang, на PS5 ещё не проверено)',
      eyesLine:'Цвет глаз работает для персонажа, собранного из ID. Собственные лица Lucia и Jason: пока нет.', eyesPicked:'Выбрано в «Глаза»', why_eyes:'Вместо этого берётся ваш выбор в «Глаза»'}};
  for (const [k, v] of Object.entries(EYES_COPY)) Object.assign(NPC_COPY[k], v);
  const nw = (h, k, o) => fill((NPC_COPY[h?.lang?.()] || NPC_COPY.en)[k] ?? NPC_COPY.en[k] ?? k, o || {});
  // a look of ids as the draft keeps it, checked: {name, face, hair, body, outfit: [[id, state]]}, or null
  function cleanNpc(v) {
    if (!v || typeof v !== 'object') return null;
    const out = {name:String(v.name ?? '').replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40)};
    for (const g of NPC_GROUPS) {
      const l = Array.isArray(v[g]) ? v[g] : [];
      if (l.length > NPC_MAX[g] || !l.every(k=>Array.isArray(k) && k.length === 2 && HEX8.test(k[0]) && HEX8.test(k[1]))) return null;
      out[g] = l.map(k=>[k[0], k[1]]);
    }
    const names = v.names && typeof v.names === 'object' ? Object.entries(v.names).filter(([k, x])=>HEX8.test(k) && typeof x === 'string' && x.length <= 60).slice(0, NPC_MAX.outfit) : [];
    if (names.length) out.names = Object.fromEntries(names);   // (the clothes' names, for the figure's words only: never sent)
    const ids = new Set(NPC_GROUPS.flatMap(g=>out[g].map(k=>k[0])));   // 2.1.4 Use anyway: {id: part} of never-seen pieces, each in the lists
    const any = v.anyway && typeof v.anyway === 'object' ? Object.entries(v.anyway) : [];
    if (any.length > 8 || !any.every(([k, x])=>HEX8.test(k) && ids.has(k) && typeof x === 'string' && NPC_COPY.en['r_' + x])) return null;
    if (any.length) out.anyway = Object.fromEntries(any);
    return out.face.length ? out : null;
  }
  const npcCount = v => v ? v.face.length + v.hair.length + v.body.length + v.outfit.length : 0;
  const npcs = () => S.npcs || (S.npcs = (store.get(NPC_KEY, []) || []).map(x=>x && (x.who === 0 || x.who === 1) ? {...x, npc:cleanNpc(x.npc)} : null).filter(x=>x && x.npc).slice(0, NPC_MOST));
  function npcKeep(n, v, dressed) {                 // into My NPCs, the newest first; the same NPC twice is kept once
    const same = (a, b) => JSON.stringify([a.name, ...NPC_GROUPS.map(g=>a[g])]) === JSON.stringify([b.name, ...NPC_GROUPS.map(g=>b[g])]);   // (names of clothes aside)
    const at = Date.now(), M = npcs().filter(x=>!(x.who === n && same(x.npc, v)));
    M.unshift({who:n, at, dressed:!!dressed, npc:v}); S.npcs = M.slice(0, NPC_MOST); store.set(NPC_KEY, S.npcs);
  }

  // AXNPC1: an NPC as one line of text, made and read here (as the AXBODY1 body codes of ui/body-code.js). After the prefix: bits,
  // the highest first, 5 at a time in Crockford's base 32 (no I, L, O or U; small letters are the same), in groups of 4 with '-':
  //   2 for whom (1 Lucia, 2 Jason)   1 a name follows   1 with its clothes
  //   for face, hair, body and clothes: 7 how many, then for each piece 32 its id, 1 a state follows (else base), 32 the state
  //   name: 5 its length in UTF-8 bytes less one (1…32), then the bytes; zeros to a full character; 15 a check sum (CRC-15)
  // A pasted text is only ever matched and counted, never run and never shown as HTML; the engine checks every piece again.
  const ABC = '0123456789ABCDEFGHJKMNPQRSTVWXYZ', CODE_MAX = 4000;
  // UTF-8 without TextEncoder (the page's tests run without it, as ui/qr.js): a name of at most 32 bytes, never half a character
  const utf8 = t => { let out = []; for (const ch of String(t)) { const b = Array.from(unescape(encodeURIComponent(ch)), c=>c.charCodeAt(0)); if (out.length + b.length > 32) break; out = out.concat(b); } return out; };
  const fromUtf8 = b => decodeURIComponent(escape(String.fromCharCode(...b)));   // throws on bytes that are no UTF-8
  function crc15(bits) { let c = 0x7fff; for (const x of bits) { const t = ((c >> 14) & 1) ^ x; c = (c << 1) & 0x7fff; if (t) c ^= 0x4599; } return c; }
  function npcMake(n, v, dressed) {
    const b = [], put = (x, k) => { for (let i = k - 1; i >= 0; i--) b.push(Math.floor(x / 2 ** i) % 2); };
    const name = utf8(v.name || '');
    put(n + 1, 2); put(name.length ? 1 : 0, 1); put(dressed ? 1 : 0, 1);
    for (const g of NPC_GROUPS) { put(v[g].length, 7); for (const [id, st] of v[g]) { put(parseInt(id, 16), 32); put(st === BASE ? 0 : 1, 1); if (st !== BASE) put(parseInt(st, 16), 32); } }
    if (name.length) { put(name.length - 1, 5); for (const x of name) put(x, 8); }
    while (b.length % 5) b.push(0);
    put(crc15(b), 15);
    let t = '';
    for (let i = 0; i < b.length; i += 5) t += ABC[b[i] * 16 + b[i + 1] * 8 + b[i + 2] * 4 + b[i + 3] * 2 + b[i + 4]];
    return 'AXNPC1-' + t.match(/.{1,4}/g).join('-');
  }
  function npcRead(text) {                          // {who, dressed, npc} or {error: 'none' | 'typo' | 'bad'}
    const m = /AXNPC(\d{1,3})-([0-9A-Za-z-]+)/.exec(String(text ?? '').slice(0, CODE_MAX));
    if (!m) return {error:/AXNPC/i.test(String(text ?? '')) ? 'bad' : 'none'};
    if (m[1] !== '1') return {error:'bad'};
    const t = m[2].toUpperCase().replace(/-/g, '').replace(/O/g, '0').replace(/[IL]/g, '1'), bits = [];
    for (const ch of t) { const v = ABC.indexOf(ch); if (v < 0) return {error:'bad'}; for (let i = 4; i >= 0; i--) bits.push((v >> i) & 1); }
    if (bits.length < 15 + 30) return {error:'bad'};
    const body = bits.slice(0, -15); let at = 0;
    const get = k => { if (at + k > body.length) throw new RangeError('short'); let v = 0; while (k--) v = v * 2 + body[at++]; return v; };
    if (bits.slice(-15).reduce((v, x)=>v * 2 + x, 0) !== crc15(body)) return {error:'typo'};
    try {
      const who = get(2), named = get(1), dressed = get(1), v = {name:''};
      if (who !== 1 && who !== 2) return {error:'bad'};
      for (const g of NPC_GROUPS) { const k = get(7); v[g] = []; for (let i = 0; i < k; i++) { const id = get(32).toString(16).padStart(8, '0'); v[g].push([id, get(1) ? get(32).toString(16).padStart(8, '0') : BASE]); } }
      if (named) { const u = []; for (let i = get(5) + 1; i > 0; i--) u.push(get(8)); v.name = fromUtf8(u); }
      while (at < body.length) if (body.length - at >= 5 || get(1)) return {error:'bad'};
      const npc = cleanNpc(v);
      return npc ? {who:who - 1, dressed:!!dressed, npc} : {error:'bad'};
    } catch { return {error:'bad'}; }
  }

  // 2.1.17 the owner's rule (2026-12-20: "we need explanation ... this do this, then do this, then do that"): a feature's numbered
  // steps on its own page, the very words of its answer in Help & errors (ui/help.locales.js faqQ_/faqA_<topic>, one step a line);
  // one the user opened stays open when the panel is drawn again (a read, a pick: S.ids.how, action lkbHowTo)
  const howTo = (h, id, topic) => { const q = h.t?.('faqQ_' + topic), a = String(h.t?.('faqA_' + topic) || '').split('\n').map(x=>x.trim()).filter(Boolean);
    return typeof q === 'string' && q && a.length ? `<details class="lkb-howto" id="lkb-howto-${id}"${S.ids.how?.[id] ? ' open' : ''}><summary data-action="lkbHowTo" data-id="${id}">${h.esc(q)}</summary><ol>${a.map(x=>`<li>${h.esc(x)}</li>`).join('')}</ol></details>` : ''; };
  // the panel: the pasted text, what the engine read, the match, Use / Use as my NPC
  function idsPop(h, n, head) {
    const e = h.esc, X = S.ids, R = X.res && X.n === n ? X.res : null, off = h.blocked(), who = w(WHO_KEY[n]), other = w(WHO_KEY[1 - n]);
    let out = head(nw(h, 'ids')) + `<p class="lkb-popnote"><em class="trial-chip">${e(nw(h, 'trial'))}</em> ${e(nw(h, 'idsNote'))}</p>`
      + `<p class="lkb-popnote" id="lkb-ids-ker">${e(nw(h, 'kerNote'))}</p>`   // 2.1.10 Saved NPCs (engine/npc_ids.py people)
      + `<p class="lkb-popnote lkb-idsfind">${e(nw(h, 'idsFind'))} <button type="button" class="lkb-link" id="lkb-ids-site" data-action="openCredit" data-kind="i" data-id="mics">six.mics.dev</button></p>`
      + howTo(h, 'eyes', 'ed_eyes') + howTo(h, 'ker', 'ed_kerosene')   // 2.1.17 How to: other eyes; a character from Kerosene (PC)
      + `<p class="lkb-popnote">${e(nw(h, 'npcFor', {who}))}</p><textarea id="lkb-ids-text" class="lkb-idstext" rows="5" maxlength="64000" spellcheck="false" placeholder="${e(nw(h, 'idsPaste'))}" aria-label="${e(nw(h, 'idsPaste'))}">${e(X.text)}</textarea>`
      + `<div class="lkb-cardrow"><button type="button" class="btn primary" id="lkb-ids-read" data-action="lkbIdsRead"${X.busy || !X.text.trim() ? ' disabled' : ''}>${h.icon(X.busy ? 'refresh' : 'check')}<span>${e(X.busy ? nw(h, 'idsReading') : nw(h, 'idsRead'))}</span></button></div>`;
    if (X.error && X.n === n) out += `<p class="lkb-msg bad" id="lkb-ids-msg" role="alert">${e(X.error)}</p>`;
    if (!R) return out;
    const P = R.pieces || [], ok = P.filter(x=>x.ok), m = R.match, probs = R.problems || [];
    if (Array.isArray(R.people) && R.people.length) {   // 2.1.10 Saved NPCs: a Kerosene file (or an NPC dump) holds one or more people
      const pk = R.pick | 0;
      out += R.people.length === 1 ? `<p class="lkb-popnote" id="lkb-ids-who">${e(nw(h, 'kerOne', {name:npcLabel(R.people[0])}))}</p>`
        : `<p class="lkb-popnote" id="lkb-ids-who">${e(nw(h, 'kerMany', {n:R.people.length}))}</p><div class="lkb-cardrow lkb-ids-people" id="lkb-ids-people">`
          + R.people.map((x, i)=>`<button type="button" class="lkb-btn small${i === pk ? ' on' : ''}" data-action="lkbIdsPick" data-i="${i}" aria-pressed="${i === pk}"${X.busy ? ' disabled' : ''}>${e(npcLabel(x))}</button>`).join('') + `</div>`;
    }
    out += `<p class="lkb-ids-sum" id="lkb-ids-sum" role="status">${e(nw(h, 'idsSum', {ok:ok.length, all:P.length, who}))}</p>`;
    if (m && (m.same || m.share >= 0.5)) {
      const l = lookOf(h, n, m.id);
      out += `<div class="lkb-ids-match" id="lkb-ids-match"><p>${e(m.same ? nw(h, 'match', {name:m.name}) : nw(h, 'near', {name:m.name, p:Math.round(m.share * 100)}))}</p>`
        + (l ? `<button type="button" class="lkb-btn" id="lkb-ids-card" data-action="lkbIdsCard"${off ? ' disabled' : ''}>${facePic(h, n, l)}<span>${e(nw(h, 'useCard', {name:m.name}))}</span></button>` : '') + `</div>`;
    }
    const E = R.eyes, eyes = Array.isArray(E?.choices) ? E.choices.filter(c=>c && HEX8.test(String(c.kit))) : [];
    if (eyes.length) {   // 2.1.17 Eyes (Trial): their own eyes, or another character's (the engine's choices, blue first); a pick reads the list again
      const now = E.now && E.now !== E.own ? E.now : '', label = c => c.blue ? nw(h, c.ps5 ? 'eyesBlue' : 'eyesBlueLike') : nw(h, 'eyesOf', {name:String(c.name || '').slice(0, 40)});
      const chip = (kit, text, more = '') => `<button type="button" class="lkb-btn small${kit === now ? ' on' : ''}" data-action="lkbIdsEyes" data-kit="${e(kit)}" aria-pressed="${kit === now}"${X.busy ? ' disabled' : ''}><span>${e(text)}</span>${more}</button>`;
      out += `<div class="lkb-ids-eyes" id="lkb-ids-eyes"><h4>${e(nw(h, 'r_eyes'))} <em class="trial-chip">${e(nw(h, 'trial'))}</em></h4><div class="lkb-cardrow lkb-ids-eyechips" role="group" aria-label="${e(nw(h, 'r_eyes'))}">`
        + chip('', E.own ? nw(h, 'eyesOwn') : nw(h, 'eyesMine', {who}))   // (a list without an eye kit gets Lucia's or Jason's own: npc_ids.custom)
        + eyes.map(c=>chip(c.kit, label(c), c.blue && c.ps5 ? ` <small>${e(nw(h, 'eyesSeen'))}</small>` : '')).join('')
        + `</div><p class="lkb-popnote" id="lkb-ids-eyesline">${e(nw(h, 'eyesLine'))}</p></div>`;
    }
    if (probs.length) out += `<ul class="lkb-warnlist" id="lkb-ids-probs">${probs.map(c=>`<li>${e(nw(h, 'p_' + c, {who}))}</li>`).join('')}</ul>`;
    else if (!m?.same) out += `<div class="lkb-ids-npc"><label class="lkb-idsname"><span>${e(nw(h, 'npcName'))}</span><input id="lkb-ids-name" maxlength="40" autocomplete="off" value="${e(X.name)}" placeholder="${e(nw(h, 'npcDefault'))}"></label>`
      + `<button type="button" class="btn primary" id="lkb-ids-npc" data-action="lkbIdsNpc"${off ? ' disabled' : ''}>${h.icon('user')}<span>${e(nw(h, 'useNpc'))}</span></button></div>`;
    const mark = x => x.picked ? nw(h, 'eyesPicked') + ' · ' + nw(h, 'trial')   // 2.1.17 the eyes picked under Eyes
      : x.used ? nw(h, 'anyUsed', {part:nw(h, 'r_' + x.used)}) + ' · ' + nw(h, 'trial')   // 2.1.4 Use anyway
      : x.why === 'unknown' && x.never ? nw(h, 'anyNever') + (x.role && NPC_COPY.en['r_' + x.role] ? ' · ' + nw(h, 'r_' + x.role) : '')
      : x.why ? nw(h, 'why_' + x.why, {other}) : x.seen === 'looks' && x.by?.length ? nw(h, 'known', {list:x.by.join(', ') + (x.more ? ` +${x.more}` : '')})
      : x.seen === 'own' ? nw(h, 'own', {who}) : x.seen === 'clothes' ? nw(h, 'wear') : x.seen === 'game' ? nw(h, 'game') : nw(h, 'never');
    const anyway = x => !x.ok && x.never && (x.anyway || []).length && (!x.state || x.state === BASE)   // 2.1.4: Use it as… / Use anyway · Trial
      ? `<span class="lkb-anyway"><select id="lkb-any-${e(x.id)}" aria-label="${e(nw(h, 'anyPick') + ' ' + x.id)}"><option value="">${e(nw(h, 'anyPick'))}</option>`
        + x.anyway.filter(p=>NPC_COPY.en['r_' + p]).map(p=>`<option value="${e(p)}"${x.anyway.length === 1 ? ' selected' : ''}>${e(nw(h, 'r_' + p))}</option>`).join('')
        + `</select><button type="button" class="lkb-btn small" id="lkb-anybtn-${e(x.id)}" data-action="lkbIdsAnyway" data-id="${e(x.id)}"${off ? ' disabled' : ''}>${e(nw(h, 'anyBtn'))} · ${e(nw(h, 'trial'))}</button></span>` : '';
    const role = x => x.role && NPC_COPY.en['r_' + x.role] ? nw(h, 'r_' + x.role) : '';
    const label = x => x.cat === 'clothes' && ADULT.test(x.name || '') ? nw(h, 'wear') : x.name || role(x);   // (nothing 18+ by name, as the shelf)
    const row = x => `<li class="lkb-idrow${x.ok ? ' ok' : ' no'}${x.never ? ' unseen' : ''}"><code>${e(x.id)}${x.state && x.state !== BASE ? '·' + e(x.state) : ''}</code><span>${e(label(x))}</span><small class="${(x.ok && !x.seen) || x.never ? 'never' : ''}">${e(mark(x))}</small>${anyway(x)}</li>`;
    for (const c of NPC_CATS) { const L = P.filter(x=>x.cat === c && x.ok); if (L.length) out += `<h4>${e(nw(h, 'c_' + c))} <small>(${L.length})</small></h4><ul class="lkb-idlist" id="lkb-ids-${c}">${L.map(row).join('')}</ul>`; }
    const no = P.filter(x=>!x.ok);
    if (no.length) out += `<h4>${e(nw(h, 'c_out'))} <small>(${no.length})</small></h4><ul class="lkb-idlist" id="lkb-ids-out">${no.map(row).join('')}</ul>`;
    return out;
  }
  // My NPCs, under My looks: Use, Copy code, Delete; Add a code
  function npcsPop(h, n) {
    const e = h.esc, M = npcs().filter(x=>x.who === n), off = h.blocked();
    return `<h4 class="lkb-npch">${e(nw(h, 'myNpcs'))}</h4>` + (M.length ? `<div class="lkb-cards">${M.map(x=>`<div class="lkb-card"><strong>${e(x.npc.name || nw(h, 'npcDefault'))}</strong><small>${e(nw(h, 'npcTag', {n:npcCount(x.npc)}))}</small>`
      + `<div class="lkb-cardrow"><button type="button" class="lkb-btn small" data-action="lkbNpcUse" data-at="${x.at}"${off ? ' disabled' : ''}>${e(w('use'))}</button><button type="button" class="lkb-btn small" data-action="lkbNpcCode" data-at="${x.at}">${e(nw(h, 'npcCopy'))}</button>`
      + `<button type="button" class="lkb-btn small" data-action="lkbNpcDel" data-at="${x.at}" aria-label="${e(w('del') + ': ' + x.npc.name)}">${e(w('del'))}</button></div></div>`).join('')}</div>`
      : `<p class="lkb-popnote">${e(nw(h, 'npcNone'))}</p>`)
      + (() => { const x = M.find(y=>y.at === S.npcShow); return x ? `<textarea class="lkb-npccode" id="lkb-npc-out" readonly rows="3" aria-label="${e(nw(h, 'npcCopy') + ': ' + x.npc.name)}">${e(npcMake(x.who, x.npc, x.dressed))}</textarea>` : ''; })()
      + `<div class="lkb-npcadd"><input id="lkb-npc-code" maxlength="4000" autocomplete="off" spellcheck="false" placeholder="${e(nw(h, 'npcCodePh'))}" aria-label="${e(nw(h, 'npcAdd'))}" value="${e(S.npcCode)}">`
      + `<button type="button" class="lkb-btn" id="lkb-npc-add" data-action="lkbNpcAdd">${e(nw(h, 'npcAdd'))}</button></div>`
      + (S.npcMsg && S.npcMsg.n === n ? `<p class="lkb-msg ${S.npcMsg.kind}" id="lkb-npc-msg" role="${S.npcMsg.kind === 'bad' ? 'alert' : 'status'}">${e(S.npcMsg.text)}</p>` : '');
  }
  // 2.1.10 Saved NPCs: a person's name as the paste or our Characters page has it, else the model, else the place in the file
  const npcLabel = x => String(x?.name || x?.label || x?.model || ('#' + (x?.n ?? ''))).slice(0, 40);
  async function idsRead(h) {
    const n = S.n, X = S.ids, text = X.text, sel = h.selected(), pick = Number.isInteger(X.pick) ? X.pick : null;
    if (X.n !== n) X.eyes = null;   // 2.1.17 Eyes: a pick is made for one character's body
    const eyes = typeof X.eyes === 'string' && HEX8.test(X.eyes) ? X.eyes : null;
    X.busy = true; X.error = ''; X.res = null; X.n = n; paint(h);
    try {
      const any = Object.fromEntries(Object.entries(X.anyway || {}).filter(([k])=>text.toLowerCase().includes(k)).slice(0, 8));   // 2.1.4 Use anyway
      const r = h.MOCK ? window.SaveDemoNpcIds?.(WHO_KEY[n], text, any, pick, eyes)
        : await h.request('npc_ids', {who:WHO_KEY[n], text, ...(Object.keys(any).length ? {anyway:any} : {}), ...(pick !== null ? {pick} : {}), ...(eyes ? {eyes} : {})});
      if (S.n !== n || h.selected() !== sel) { X.busy = false; return; }
      if (!r || !Array.isArray(r.pieces)) throw new Error('no answer');
      X.res = r.pieces.length ? r : null; X.error = r.pieces.length ? '' : nw(h, 'idsNone');
      const who = Array.isArray(r.people) ? r.people[r.pick | 0] : null;   // 2.1.10: the saved person's name for the NPC, unless one was typed
      if (who && (!X.name || X.autoName)) { X.name = npcLabel(who); X.autoName = true; }
    } catch { X.error = nw(h, 'idsFailed'); }
    X.busy = false; if (onPage(h)) paint(h);
  }


  // ---- drawing ---------------------------------------------------------------------------------------------------------------
  function pane(h) {
    S.h = h;
    const n = S.n, all = slots(h, n), e = h.esc;
    if (!all.some(s=>s.key === S.slot)) S.slot = all.find(s=>s.key === 'hair')?.key || all[0]?.key || '';
    const s = all.find(x=>x.key === S.slot);
    return `<div class="lkb" id="lkb-app" data-who="${WHO_KEY[n]}">${bar(h, n)}<div class="lkb-warn"><p role="note">${h.icon('alert')}<span>${e(w('trial'))}</span></p>`
      + `<button type="button" class="lkb-btn small" id="lkb-help" data-action="lkbHelp"><b class="lkb-q-mark" aria-hidden="true">?</b><span>${e(w('help'))}</span></button></div>`
      + `<div class="lkb-main"><nav class="lkb-rail" id="lkb-rail" aria-label="${e(w('name'))}">${rail(h, n, all)}</nav>`
      + `<section class="lkb-shelf" id="lkb-shelf" aria-label="${e(s?.label || w('name'))}">${shelf(h, n, s)}</section>`
      + `<section class="lkb-stagebox" id="lkb-stagebox" aria-label="${e(w('cam_full'))}">${stage(h, n)}</section>`
      + `<aside class="lkb-build" id="lkb-build" aria-label="${e(w('yours'))}">${build(h, n)}</aside></div>${pop(h, n)}</div>`;
  }
  function bar(h, n) {
    const e = h.esc, off = h.blocked(), b = (id, act, label, ic, cls = '', more = '') => `<button type="button" class="lkb-btn${cls}" id="${id}" data-action="${act}"${more}>${ic ? h.icon(ic) : ''}<span>${e(label)}</span></button>`;
    const who = k => `<button type="button" class="lkb-seg${k === n ? ' on' : ''}" id="lkb-who-${k}" data-action="lkbWho" data-who="${k}" aria-pressed="${k === n}">${h.face(k)}<span>${e(w(WHO_KEY[k]))}</span></button>`;
    const mineN = mine().filter(x=>x.who === n).length;
    return `<header class="lkb-bar"><h2 class="lkb-title">${h.icon('sparkle')}<span>${e(w('name'))}</span><em class="trial-chip">${e(h.trial())}</em></h2>`
      + `<div class="lkb-segs" role="group" aria-label="${e(w('name'))}">${who(0)}${who(1)}</div>`
      + b('lkb-fromnow', 'lkbFromNow', w('fromNow'), 'refresh', '', off ? ' disabled' : '')
      + b('lkb-ids', 'lkbIds', nw(h, 'ids'), 'edit', ' lkb-idsbtn', off ? ' disabled' : '')   // 2.1.3 Build from IDs (Trial)
      + `<span class="lkb-grow"></span>`
      + b('lkb-surprise', 'lkbSurprise', w('surprise'), 'sparkle', '', off ? ' disabled' : '')
      + b('lkb-nonstop', 'lkbNonstop', w('nonstop'), '', S.nonstop ? ' on' : '', ` aria-pressed="${!!S.nonstop}"${off ? ' disabled' : ''}`)
      + b('lkb-ideas', 'lkbIdeas', w('ideas'), '', '', off ? ' disabled' : '')
      + `<button type="button" class="lkb-btn" id="lkb-mine" data-action="lkbMine">${h.icon('folder')}<span>${e(w('mine'))}</span>${mineN ? `<b class="lkb-badge">${mineN}</b>` : ''}</button>`
      + `<span class="lkb-lookno" title="${e(w('lookNoHelp'))}"><input id="lkb-lookno" type="number" min="1" inputmode="numeric" placeholder="${e(w('lookNo'))}" aria-label="${e(w('lookNoHelp'))}" value="${e(S.lookNo)}"><button type="button" class="lkb-btn" id="lkb-lookgo" data-action="lkbLookNo"${off ? ' disabled' : ''}>${e(w('go'))}</button></span>`
      + b('lkb-photo', 'lkbPhoto', w('photo'), 'camera', '', use3d(h) && !noModel(n, S.look[n].face) ? '' : ' disabled')   // no photo of a figure that can't show the look
      + `<button type="button" class="btn primary lkb-make" id="lkb-make" data-action="lkbMake"${off || S.busy ? ' disabled' : ''}>${h.icon('check')}<span>${e(nw(h, 'apply'))}</span></button></header>`;
  }
  // 2.1.11 (the owner: "drop downs, like an arrow for everyone. Like everything is closed ... People can close it and open it ... very very
  // professional, very nice with the frames"): each section is a framed fold-out with its arrow and its count (the parts in it), closed at
  // first but the one holding the open slot, which opens again whenever the slot changes (the user never loses the place). A click, Enter
  // or Space opens or closes one (the closed lists are inert: no Tab stops in them), kept for this session; the arrow keys, Home and End go
  // from section to section. A search opens the sections with hits (their counts are the hits then) and closes the others while it lasts,
  // without changing what is kept; a closed section with a pick in it has a dot
  function rail(h, n, all) {
    const e = h.esc, L0 = S.look[n], picked = s => s.kind === 'look' ? !!L0.face && (s.key === 'monster') === isMonster(lookOf(h, n, L0.face))
      : s.kind === 'hair' ? !!L0.hair[s.key] : s.kind === 'set' ? L0.sets[s.key].length > 0 : s.kind === 'tat' ? s.tats.some(x=>L0.ink.add.includes(x.o.id) || L0.ink.off.includes(x.o.id)) : (s.tiles || []).some(t=>wornOf(h, n, t));
    let out = '';
    const favN = slots(h, n).flatMap(s=>cards(h, n, s)).filter(c=>favs().has(WHO_KEY[n] + ':' + c.fav)).length;
    if (favN) out += `<button type="button" class="lkb-slot special${S.filt === 'fav' && !S.q ? ' on' : ''}" id="lkb-s-favs" data-action="lkbFilt" data-filt="fav"><span class="lkb-ico">${star(true)}</span><span class="lkb-sl">${e(w('favs'))}</span><span class="lkb-n">${favN}</span></button>`;
    const q = S.q.trim(), hits = q ? new Map() : null, F = folds(), cur = all.find(s=>s.key === S.slot);
    if (hits) for (const c of shelfList(h, n, null)) hits.set(c.slot.key, (hits.get(c.slot.key) || 0) + 1);
    if (S.foldQ.q !== q) S.foldQ = {q, m:{}};
    if (S.foldAt !== n + '|' + S.slot) { S.foldAt = n + '|' + S.slot; if (cur && !F[cur.sec]) { F[cur.sec] = true; keepFolds(); } }
    const secs = new Map();
    for (const s of all) { if (!secs.has(s.sec)) secs.set(s.sec, []); secs.get(s.sec).push(s); }
    for (const [sec, list] of secs) {
      const ks = list.map(s=>hits ? hits.get(s.key) || 0 : s.tiles ? s.tiles.length : cards(h, n, s).length), sum = ks.reduce((a, b)=>a + b, 0), dots = list.map(picked);
      const open = hits ? S.foldQ.m[sec] ?? sum > 0 : !!F[sec], here = cur?.sec === sec && !S.q && S.filt !== 'fav';
      out += `<div class="lkb-fold${open ? ' open' : ''}${here ? ' here' : ''}" id="lkb-g-${sec}"><h3 class="lkb-fold-hd">`
        + `<button type="button" class="lkb-fold-h" id="lkb-gh-${sec}" data-action="lkbFold" data-sec="${sec}" aria-expanded="${open}" aria-controls="lkb-gb-${sec}">`
        + `<span class="lkb-sec">${e(w('sec_' + sec))}</span>${!open && dots.some(Boolean) ? '<i class="lkb-fold-dot" aria-hidden="true"></i>' : ''}`
        + `<span class="lkb-fold-n${hits && sum ? ' hit' : ''}" title="${e(nw(h, hits ? 'foldHits' : 'foldN', {n:sum}))}">${sum}</span>${h.icon('chevron', 'lkb-chev')}</button></h3>`
        + `<div class="lkb-fold-b" id="lkb-gb-${sec}" role="group" aria-labelledby="lkb-gh-${sec}"${open ? '' : ' inert'}><div class="lkb-fold-in">`;
      list.forEach((s, i)=>{
        const on = s.key === S.slot && !S.q && S.filt !== 'fav';
        out += `<button type="button" class="lkb-slot${on ? ' on' : ''}${s.locked ? ' locked' : ''}${hits && !ks[i] ? ' nohit' : ''}" id="lkb-s-${e(s.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="lkbSlot" data-slot="${e(s.key)}" aria-current="${on}">`
          + `<span class="lkb-ico${dots[i] ? ' dot' : ''}">${h.icon(s.kind === 'look' ? (s.key === 'monster' ? 'sparkle' : 'user') : s.kind === 'hair' ? 'user' : SEC_ICON[s.sec] || 'hanger')}</span>`
          + `<span class="lkb-sl">${e(s.label)}</span><span class="lkb-n">${ks[i]}</span></button>`;
      });
      out += `</div></div></div>`;
    }
    return out;
  }
  const star = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"${on ? ' fill="currentColor"' : ''}/></svg>`;
  function shelf(h, n, s) {
    const e = h.esc, chip = (id, label) => `<button type="button" class="lkb-chip${S.filt === id ? ' on' : ''}" id="lkb-f-${id}" data-action="lkbFilt" data-filt="${id}" aria-pressed="${S.filt === id}">${e(label)}</button>`;
    const q = S.q.trim();
    let note = '', more = '';
    const title = q ? w('results') : S.filt === 'fav' ? w('favs') : s?.label || '';
    if (s?.kind === 'wear' || q) { const x = wearData(h, n); if (x.loading) note = w('loading'); else if (x.error && s?.kind === 'wear') note = w('failed'); }
    if (!q && s?.locked) note = w('faceRule');
    else if (!q && s?.kind === 'hair' && !barber(h)?.data && !lpData(h)) note = w('loading');
    else if (!q && s?.kind === 'hair' && bbChar(barber(h), n)?.problem) note = w('noHair');
    const list = shelfList(h, n, s), shown = list.slice(0, SHOW + S.more), left = list.length - shown.length;
    if (!list.length && !note) note = S.filt === 'fav' ? w('noneFav') : q ? w('noneQ', {q}) : w('nothingHere', {who:w(WHO_KEY[n])});
    const jason = !q && n === 0 && s?.key === 'monster' && looks(h, 1).some(isMonster)
      ? `<div class="lkb-morejason" id="lkb-morejason"><span>${e(w('moreJason'))}</span><button type="button" class="lkb-btn small" id="lkb-tojason" data-action="lkbWho" data-who="1">${h.face(1)}<span>${e(w('toJason'))}</span></button></div>` : '';
    if (left > 0) more = `<button type="button" class="lkb-btn lkb-more" id="lkb-more" data-action="lkbMore">${e(w('more', {n:left}))}</button>`;
    const inkNote = shown.some(c=>c.tat) ? `<p class="lkb-note">${s?.kind === 'tat' && !q ? e(window.BodyPage?.words?.(h, 'btSpot') || '') + ' ' : ''}${tatLink(h)}</p>` : '';
    return `<input type="search" id="lkb-q" class="lkb-q" value="${e(S.q)}" placeholder="${e(w('search'))}" aria-label="${e(w('search'))}" autocomplete="off">`
      + `<div class="lkb-chips" role="group">${chip('all', w('all'))}${chip('fav', w('favs'))}${on3dNow() ? chip('fig', w('fig')) : ''}`
      + `<button type="button" class="lkb-chip lkb-cos${S.costume ? ' on' : ''}" id="lkb-f-cos" data-action="lkbCostume" aria-pressed="${S.costume}" title="${e(w('costumeHelp'))}">✦ ${e(w('costume'))}</button></div>`
      + (S.costume ? `<p class="lkb-note">${e(w('costumeHelp'))}</p>` : '')
      + `<h3 class="lkb-shelf-h">${e(title)} <small>(${list.length})</small></h3>${jason}${note ? `<p class="lkb-note" role="status">${e(note)}</p>` : ''}${inkNote}`
      + `<div class="lkb-grid" id="lkb-grid">${shown.map(c=>tile(h, n, c, c.slot)).join('')}</div>${more}`;
  }
  function tile(h, n, c, s) {
    const e = h.esc, fk = WHO_KEY[n] + ':' + c.fav, fav = favs().has(fk), dis = h.blocked() || (s.locked && !c.on);
    const ico = s.kind === 'look' || s.kind === 'hair' ? 'user' : SEC_ICON[s.sec] || 'hanger';
    return `<div class="lkb-tile${c.on ? ' chosen' : ''}${c.now ? ' now' : ''}"><button type="button" class="lkb-pick" id="lkb-c-${e(c.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="${c.act}" ${c.data} aria-pressed="${!!c.on}"${dis ? ' disabled' : ''} title="${e(c.name)}">`
      + `<span class="lkb-art">${art(h, n, c, ico)}</span><small>${e(c.name)}</small></button>`
      + `<button type="button" class="lkb-heart${fav ? ' on' : ''}" data-action="lkbFav" data-key="${e(fk)}" aria-pressed="${fav}" title="${e(w(fav ? 'favDel' : 'favAdd'))}" aria-label="${e(w(fav ? 'favDel' : 'favAdd') + ': ' + c.name)}">${star(fav)}</button>`
      + `${c.badge ? `<span class="lkb-versions">${e(c.badge)}</span>` : ''}${c.costume ? `<span class="lkb-costume" title="${e(w('tagCostume'))}">✦</span>` : ''}${c.tag ? `<span class="lkb-seen" title="${e(c.tag)}">${e(c.tag)}</span>` : ''}`
      + `${c.no3d ? `<span class="lkb-no3d" title="${e(w('noModel'))}">${e(w('no3dTag'))}</span>` : ''}</div>`;
  }

  // ---- Your look ---------------------------------------------------------------------------------------------------------------
  function rows(h, n) {
    const look = S.look[n], X = C(h, n), b = barber(h), out = [];
    if (look.face === 'npc' && look.npc) out.push({lock:'face', slot:nw(h, 'npcRow'), name:look.npc.name || nw(h, 'npcDefault'), pic:`<span class="lkb-face lkb-npcface"><b>${h.esc(letters(look.npc.name || 'NPC'))}</b></span>`, act:'lkbOffLook', data:'',
      tag:nw(h, 'npcTag', {n:npcCount(look.npc)}), dress:look.npc.outfit.length > 0, body:look.npc.body?.length ? 'body' : 'face', fav:'npc:' + (look.npc.name || '')});   // 2.1.3 an NPC from IDs
    else if (look.face) { const l = lookOf(h, n, look.face); out.push({lock:'face', slot:isMonster(l) ? w('s_monster') : w('s_face'), name:l?.name || look.face, pic:l ? facePic(h, n, l) : '', act:'lkbOffLook', data:'', tag:w(lookBody(l) === 'face' ? 'tagFaceOnly' : 'tagFace'), dress:!!l?.clothes, body:lookBody(l), fav:'ch:' + look.face}); }
    for (const [slot, kind] of HAIR_PARTS) {
      const cur = look.hair[slot]; if (!cur) continue;
      if (cur.src === 'bb') { const o = bbOffer(b, n, kind).find(x=>x.id === cur.id); out.push({lock:slot, slot:w('s_' + slot), name:o?.name || cur.id, pic:o && h.hairPic && (o.pic || o.alike?.length) ? h.hairPic(o, kind) : '', t3:o?.model || '', act:'lkbOffHair', data:`data-slot="${slot}"`, tag:w('tagSave'), fav:`bb:${kind}:${cur.id}`}); }
      else { const x = lpById(h, n, cur.id); out.push({lock:slot, slot:w('s_' + slot), name:lpName(x) || cur.id, act:'lkbOffHair', data:`data-slot="${slot}"`, tag:w('tagNoFig'), fav:'lp:' + cur.id}); }
    }
    const tats = look.ink.add.length + look.ink.off.length ? new Map(tatList(h, n).map(x=>[x.o.id, x])) : null;
    for (const way of ['add', 'off']) for (const id of look.ink[way]) { const x = tats.get(id);
      out.push({lock:'tt:' + id, slot:w('s_tat', {place:h.t('ttZ' + (x?.zone || 'none'))}), name:x?.name || id, pic:x ? tatPic(h, x.o) : '', act:'lkbOffTat', data:`data-id="${h.esc(id)}"`, tag:way === 'off' ? h.t('ttGone') : w(x?.fig ? 'tagSave' : 'tagNoFig'), fav:'tt:' + id}); }
    for (const kind of SET_KINDS) for (const id of look.sets[kind]) { const x = lpById(h, n, id); out.push({lock:'set:' + id, slot:w('s_' + kind), name:lpName(x) || id, act:'lkbOffSet', data:`data-slot="${kind}" data-id="${h.esc(id)}"`, tag:w('tagNoFig'), fav:'lp:' + id}); }
    for (const [id] of look.wear) {
      const x = X?.map.get(id), vs = x ? x.t.v.filter(canV) : [], k = vs.findIndex(v=>v.id === id);
      out.push({lock:'w:' + (x?.t.k || id), slot:x ? (x.t.npc ? catName(h, n, X.place(x.t).cat) : subName(h, n, x.t)) : w('other'), name:x?.t.name || id, pic:x ? wearPic(h, n, x.t, x.v) : '', t3:x?.v.item3d || id,
        act:'lkbOffWear', data:`data-id="${h.esc(id)}"`, tag:x?.v.allow || x?.t.npc ? w('tagCostume') : w('tagSave'), fav:'w:' + (x?.t.k || x?.t.name || id),
        step:vs.length > 1 ? {k, total:vs.length, act:'lkbStyle', data:`data-id="${h.esc(id)}"`} : null, sw:vs.length > 1 ? vs : null, id, same3d:vs.length > 1 && sameOnFigure(n, vs)});
    }
    return out;
  }
  // 2.1.3 (the owner: "I'm changing colors. Nothing is working"): a colour on the figure is its own model, or the same model in its
  // own colour (Stage3D.look3d). A piece whose colours (or styles) all have one model file and one colour looks the same on the
  // figure whichever is picked: its row says so, so the page never shows a change the figure does not make. Known only while
  // 3D is on and the figure's list of models is read (never a guess before that)
  function sameOnFigure(n, vs) {
    const L = window.Stage3D?.look3d;
    if (!on3dNow() || typeof L !== 'function') return false;
    const all = vs.map(v=>L(WHO_KEY[n], v.item3d || v.id));
    if (all.some(x=>x === undefined)) return false;
    const got = all.filter(Boolean), one = x=>x.file + '|' + (Array.isArray(x.tint) ? x.tint.join(',') : '');
    return got.length > 1 && got.every(x=>one(x) === one(got[0]));
  }
  function build(h, n) {
    const e = h.esc, R = rows(h, n), off = h.blocked(), look = S.look[n];
    const row = r => {
      const locked = S.locks[n].has(r.lock), fk = WHO_KEY[n] + ':' + r.fav, fav = favs().has(fk);
      const stepper = r.step ? `<div class="lkb-step"><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="-1" ${r.step.data} aria-label="${e(w('prev'))}"${off ? ' disabled' : ''}>‹</button><span>${e(w('style', {k:r.step.k + 1, n:r.step.total}))}</span><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="1" ${r.step.data} aria-label="${e(w('next'))}"${off ? ' disabled' : ''}>›</button></div>` : '';
      const sw = r.sw ? `<div class="lkb-swatches" role="group" aria-label="${e(r.name)}">${r.sw.slice(0, 24).map((v, i)=>`<button type="button" class="lkb-sw${v.id === r.id ? ' on' : ''}" data-action="lkbTone" data-id="${e(r.id)}" data-to="${e(v.id)}" aria-pressed="${v.id === r.id}" title="${e(v.tone || w('colour', {k:i + 1, n:r.sw.length}))}" aria-label="${e(v.tone || w('colour', {k:i + 1, n:r.sw.length}))}" style="--sw:${swatch(v)}"${off ? ' disabled' : ''}></button>`).join('')}</div>` : '';
      // 2.1.11 the box named with the look, and what it does as it is now: a body of its own (body kits, a monster: 'body'; Characters'
      // own-body looks: 'own') or a face with hair only ('face'); her or his by the side the look is on
      const rf = r.dress ? faceFit(h, n) : null, none = noFit(rf), on = look.dressed && !none;   // 2.1.17: none can show: the box stays off
      const say = !r.dress ? '' : on ? nw(h, (r.body === 'own' ? 'dressOwn' : r.body === 'face' ? 'dressFace' : 'dressBody') + (n === 0 ? 'She' : 'He')) : nw(h, r.body === 'face' ? 'dressKeepFace' : 'dressKeepBody');
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of its clothes can show (engine 'fit', or the IDs' 'shows'), and what stays where they can't
      const m = Number(rf?.of) || 0, k = Math.min(m, Number(rf?.show) || 0);
      const fit = r.dress && m > 0 ? ' ' + nw(h, k >= m ? 'dressFitAll' : k > 0 ? 'dressFitSome' : 'dressFitNone', {n:k, m, left:m - k}) : '';
      const dress = r.dress ? `<label class="lkb-dress"><input type="checkbox" id="lkb-dress" data-action="lkbDress" aria-describedby="lkb-dress-say"${on ? ' checked' : ''}${off || none ? ' disabled' : ''}><span>${e(nw(h, r.body === 'own' ? 'dressWithBody' : 'dressWith', {name:r.name}))}</span></label>`
        + `<small class="lkb-dress-say" id="lkb-dress-say">${e(say + fit)}</small>` : '';
      const same = r.same3d ? `<span class="lkb-tag lkb-same3d">${e(w('sameColours'))}</span>` : '';
      return `<li class="lkb-row"><span class="lkb-rart">${r.pic || art(h, n, {t3:r.t3}, 'hanger')}</span><div class="lkb-rtext"><div class="lkb-rslot">${e(r.slot)}</div><div class="lkb-rname">${e(r.name)}</div>${stepper}${sw}${same}<span class="lkb-tag">${e(r.tag)}</span>${dress}</div>`
        + `<div class="lkb-acts"><button type="button" class="lkb-act lkb-lock${locked ? ' on' : ''}" data-action="lkbLock" data-key="${e(r.lock)}" aria-pressed="${locked}" title="${e(w(locked ? 'unlock' : 'lock'))}" aria-label="${e(nw(h, locked ? 'aLocked' : 'aLock') + ': ' + r.name)}">${h.icon('lock')}<span>${e(nw(h, locked ? 'aLocked' : 'aLock'))}</span></button>`
        + `<button type="button" class="lkb-act lkb-x" data-action="${r.act}" ${r.data} title="${e(w('take'))}" aria-label="${e(nw(h, 'aRemove') + ': ' + r.name)}"${off ? ' disabled' : ''}>${h.icon('x')}<span>${e(nw(h, 'aRemove'))}</span></button>`
        + `<button type="button" class="lkb-act lkb-heart small${fav ? ' on' : ''}" data-action="lkbFav" data-key="${e(fk)}" aria-pressed="${fav}" title="${e(w(fav ? 'favDel' : 'favAdd'))}" aria-label="${e(nw(h, 'aFav') + ': ' + r.name)}">${star(fav)}<span>${e(nw(h, 'aFav'))}</span></button></div></li>`;
    };
    const m = S.msg && S.msg.n === n && !S.pop ? `<p class="lkb-msg ${S.msg.kind}" id="lkb-msg" role="${S.msg.kind === 'bad' ? 'alert' : 'status'}">${e(S.msg.text)}</p>` : '';
    return `<div class="lkb-buildhead"><h3>${e(w('yours'))}</h3><div class="lkb-headacts"><button type="button" class="lkb-btn small" id="lkb-undo" data-action="lkbUndo"${off || !S.hist[n].length ? ' disabled' : ''}>${e(w('undo'))}</button>`
      + `<button type="button" class="lkb-btn small" id="lkb-redo" data-action="lkbRedo"${off || !S.redo[n].length ? ' disabled' : ''}>${e(w('redo'))}</button><button type="button" class="lkb-btn small" id="lkb-clear" data-action="lkbClear"${off || !R.length ? ' disabled' : ''}>${e(w('clear'))}</button></div></div>`
      + `<p class="lkb-count">${e(R.length ? (R.length === 1 ? w('countOne') : w('count', {n:R.length})) : w('empty'))}</p>${m}${figInk(h, n).length || look.ink.off.length ? `<p class="lkb-note">${tatLink(h)}</p>` : ''}${colours(h, n)}<ul class="lkb-picks" id="lkb-picks">${R.map(row).join('')}</ul>`
      // 2.1.11 the main button by the look (the bar's, the same words and action) with the next step under it; Keep in My looks the small one
      + `<div class="lkb-foot" id="lkb-foot"><button type="button" class="btn primary lkb-apply" id="lkb-apply" data-action="lkbMake"${off || S.busy || !plan(h, n).length ? ' disabled' : ''}>${h.icon('check')}<span>${e(nw(h, 'apply'))}</span></button>`
      + `<p class="lkb-next" id="lkb-next">${e(nw(h, 'applyNext', {button:h.t('generate')}))}</p>`
      + `<button type="button" class="lkb-btn small lkb-keep" id="lkb-save" data-action="lkbSave"${!R.length ? ' disabled' : ''}>${h.icon('folder')}<span>${e(nw(h, 'keep'))}</span></button>`
      + `<small class="lkb-keepnote" id="lkb-keepnote">${e(nw(h, 'keepNote'))}</small></div>`;
  }
  const swatch = v => String(OC()?.colour ? OC().colour(v) : '#888').replace(/[^#(),.%\w\s-]/g, '');
  // the hair colour rows (the barber's colours; "Mine" keeps the save's own): with barber hair or none picked, and no face
  function colours(h, n) {
    const look = S.look[n], b = barber(h), e = h.esc, off = h.blocked();
    if (look.face || !b?.data || bbChar(b, n)?.problem) return '';
    return HAIR_PARTS.filter(([slot, , tone])=>tone && (slot !== 'beard' || n === 1) && look.hair[slot]?.src !== 'lp' && (look.hair[slot] || slot === 'hair')).map(([slot, , tone])=>{
      const list = bbOffer(b, n, tone); if (!list.length) return '';
      const cur = look.hair[tone] || '', dot = o => { const s = (b.data.swatches?.[o.id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')); return s.length > 1 ? `linear-gradient(135deg,${s[0]} 50%,${s[1]} 50%)` : s[0] || '#777'; };
      const word = w(slot === 'beard' ? 'beardColour' : 'hairColour');
      return `<div class="lkb-hairrow" id="lkb-hc-${tone}" role="group" aria-label="${e(word)}"><span>${e(word)}</span>`
        + `<button type="button" class="lkb-mine${cur ? '' : ' on'}" data-action="lkbColour" data-kind="${tone}" data-id="" aria-pressed="${!cur}" title="${e(w('minecHelp'))}"${off ? ' disabled' : ''}>${e(w('minec'))}</button>`
        + list.map(o=>`<button type="button" class="lkb-dot${cur === o.id ? ' on' : ''}" data-action="lkbColour" data-kind="${tone}" data-id="${e(o.id)}" aria-pressed="${cur === o.id}" aria-label="${e(o.name)}" title="${e(o.name)}" style="--c:${dot(o)}"${off ? ' disabled' : ''}></button>`).join('') + `</div>`;
    }).join('');
  }

  // ---- the figure --------------------------------------------------------------------------------------------------------------
  const has3d = () => typeof window.Stage3D?.create === 'function';
  const on3dNow = () => has3d() && window.Stage3D.choice?.() === true && !S.failed3d;
  const on3d = h => { if (!has3d()) return false; const c = window.Stage3D.choice?.(); return c === true || (c == null && h.owner?.() === true); };
  const use3d = h => !S.failed3d && on3d(h);
  // what the figure wears: the draft's clothes; its hair, beard, brows and lashes (barber ones with a model), else the save's own
  // bare: without the clothes, as at the game's tattoo parlour (the stage draws its plain vest and shorts); the draft keeps them
  const atParlour = () => S.slot.startsWith('tt:') && !S.q && S.filt !== 'fav';
  function pieces(h, n, bare = false) {
    const X = C(h, n), b = barber(h), look = S.look[n], out = [];
    for (const [id, state] of bare ? [] : look.wear) { const x = X?.map.get(id); out.push({item:x?.v.item3d || id, code:x?.v.code || null, slot:x?.t.slot || null, place:x?.t.place || 'extras', name:x?.t.name || id, pic:x?.v.pic || null, state}); }
    if (!bare && look.face === 'npc' && look.dressed && look.npc) for (const [id, state] of look.npc.outfit) { const x = X?.map.get(id); out.push({item:x?.v.item3d || id, code:x?.v.code || null, slot:x?.t.slot || null, place:x?.t.place || 'extras', name:x?.t.name || look.npc.names?.[id] || id, pic:x?.v.pic || null, state}); }   // 2.1.3
    if (!look.face) for (const [slot, kind] of HAIR_PARTS) {
      const cur = look.hair[slot]; if (cur?.src === 'lp') continue;
      const id = cur?.id || bbNow(b, n, kind), o = id && bbOffer(b, n, kind).find(x=>x.id === id), m = o?.model || null;
      if (m && HEX8.test(m) && (cur || kind === 'style' || kind === 'beard')) out.push({item:m, code:null, slot:null, place:'head', name:o.name, pic:null, state:BASE});
    }
    return out.slice(0, MAX_LOOK);
  }
  // 2.1.3 (the owner: "I'm changing colors. Nothing is working"): the hair and beard colour picked here, on the figure's hair (Stage3D
  // setLook's tones): the barber's swatch of that colour, a root tone and a tip tone (the same colours as the dots). Mine (none
  // picked) and a face: the hair as its model has it
  function tones(h, n) {
    const look = S.look[n], b = barber(h);
    const sw = id => { const s = (b?.data?.swatches?.[id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')); return s.length ? [s[0], s[1] || null] : null; };
    if (look.face || !b?.data) return {hair:null, beard:null};
    return {hair:look.hair.colour ? sw(look.hair.colour) : null, beard:n === 1 && look.hair.beardColour ? sw(look.hair.beardColour) : null};
  }
  function stage(h, n) {
    const e = h.esc, look = S.look[n], l = lookOf(h, n, look.face), on = use3d(h);
    const cams = CAMS.map(c=>`<button type="button" class="lkb-cam${S.cam === c ? ' on' : ''}" id="lkb-cam-${c}" data-action="lkbCam" data-cam="${c}" aria-pressed="${S.cam === c}"${on ? '' : ' disabled'}>${e(w('cam_' + c))}</button>`).join('')
      + `<button type="button" class="lkb-cam${S.spin ? ' on' : ''}" id="lkb-cam-spin" data-action="lkbSpin" aria-pressed="${S.spin}"${on ? '' : ' disabled'}>${e(w('cam_spin'))}</button>`;
    const none = !!l && on && noModel(n, l.id);
    const chip = l && !none ? `<div class="lkb-facechip">${facePic(h, n, l)}<span><strong>${e(l.name)}</strong></span></div>`
      : look.face === 'npc' && look.npc ? `<div class="lkb-facechip"><span class="lkb-face lkb-npcface"><b>${e(letters(look.npc.name || 'NPC'))}</b></span><span><strong>${e(look.npc.name || nw(h, 'npcDefault'))}</strong><small>${e(nw(h, 'npcRow'))}</small></span></div>` : '';   // 2.1.3
    const noCard = none ? `<div class="lkb-nomodel" id="lkb-nomodel" role="status"><div class="lkb-nm-card"><span class="lkb-nm-pic">${facePic(h, n, l)}</span>`
      + `<strong class="lkb-nm-name">${e(l.name)}</strong><span class="lkb-nm-kind">${e(isMonster(l) ? w('s_monster') : w('s_face'))}</span><p>${e(w('noModel'))}</p></div></div>` : '';
    const gone = [...S.miss3d, ...S.missInk.map(id=>window.BodyTattoos?.name(h, n, id) || id)];
    const under = !look.wear.length ? '' : atParlour() ? w('tatBare') : figInk(h, n).length ? w('tatUnder') : '';
    const lines = [under, look.face === 'npc' ? nw(h, 'npcFig', {who:w(WHO_KEY[n])}) : '', gone.length ? w('no3d', {list:gone.slice(0, 5).join(', ') + (gone.length > 5 ? ` +${gone.length - 5}` : '')}) : '',
      S.untoned.length ? w('noTone', {list:S.untoned.slice(0, 3).join(', ')}) : ''].filter(Boolean);
    const miss = on && lines.length ? `<p class="lkb-miss" id="lkb-miss" role="status">${lines.map(e).join('<br>')}</p>` : '';
    if (on) return `<div class="lkb-stage d3${none ? ' nomodel' : ''}"><div class="lkb-stage-host" id="lkb-stage-host" data-who="${WHO_KEY[n]}" title="${e(w('figHelp', {who:w(WHO_KEY[n])}))}"></div>${chip}${noCard}${none ? '' : miss}`
      + `${none ? '' : `<div class="lkb-views" role="group" aria-label="${e(w('cam_full'))}">${cams}</div>`}</div>`;
    const W3 = window.Stage3D?.words?.() || {};
    const card = `<div class="lkb-3d-card"><span class="lkb-3d-face">${h.face(n)}</span><strong>${e(w(WHO_KEY[n]))}</strong>${has3d() ? `<small>${e(S.failed3d ? W3.failed || w('failed3d') : W3.askNote ? fill(W3.askNote, {who:w(WHO_KEY[n])}) : w('ask3d'))}</small><button type="button" class="btn primary" id="lkb-3d-go" data-action="lkb3d">${e(S.failed3d ? w('retry') : w('show3d', {who:w(WHO_KEY[n])}))}</button>` : ''}</div>`;
    let flat = card; S.card = card;
    if (window.OutfitStage) {
      S.board ||= window.OutfitStage.create({esc:h.esc, label:p=>(S.h || h).t('ostPlace_' + p) || p, pic:(stem, x)=>x.pic ? (S.h || h).picBox('g', {pic:x.pic, credit:CREDIT, icon:'shirt'}, '', '', true) : '', center:()=>S.card || ''});
      S.board.setLook(WHO_KEY[n], pieces(h, n)); S.board.setFocus('');
      flat = S.board.html();
    }
    return `<div class="lkb-stage flat">${flat}${chip}<div class="lkb-views" role="group">${cams}</div></div>`;
  }
  function drop3d() { stopSpin(); try { S.st?.dispose?.(); } catch { /* gone */ } S.st = null; S.el3d = null; S.key3d = S.keyInk = ''; S.missInk = []; }
  function after(root, h) {
    S.h = h;
    if (!root?.querySelector?.('#lkb-app')) { stopNonstop(); if (S.st) drop3d(); return; }   // another page: the figure and its WebGL context go
    keys();
    if (!use3d(h)) return;
    const host = root.querySelector('#lkb-stage-host'); if (!host) return;
    try {
      if (!S.st) {
        if (window.Stage3D.choice?.() == null) window.Stage3D.setEnabled(true);   // on here as in the Fitting room: kept like a click
        S.st = window.Stage3D.create({tier:'face', notes:false, ink:{load:()=>import('./stage3d-ink.js'), url:id=>(S.h || h).tatUrl(id)}});
        S.st.on?.('failed', ()=>{ S.failed3d = true; drop3d(); (S.h || h).render(); });
        S.st.on?.('ready', d=>{ const H = S.h || h; S.miss3d = (d?.missing || []).map(m=>S.names.get(m?.item || m) || String(m?.item || m));
          S.untoned = (d?.untoned || []).map(id=>S.names.get(id) || String(id)); if (onPage(H)) paint(H); });
        // tattoos the figure has no room for (a body part holds a few); one without a picture says so in Your look
        S.st.on?.('ink', d=>{ const H = S.h || h, more = d?.who === WHO_KEY[S.n] ? d.more || [] : []; if (more.join() === S.missInk.join()) return; S.missInk = more; if (onPage(H)) paint(H); });
        S.el3d = document.createElement('div'); S.el3d.className = 'lkb-3d'; S.st.mount(S.el3d);
      }
      if (S.el3d && S.el3d.parentNode !== host) host.appendChild(S.el3d);
      const n = S.n, list = pieces(h, n, atParlour()), face = S.look[n].face, npc = face && npcHas(n, face) ? face : '', tone = tones(h, n);
      const key = WHO_KEY[n] + '|' + npc + '|' + list.map(p=>p.item + ':' + p.state).join(',') + '|' + JSON.stringify(tone);
      if (key !== S.key3d) { S.key3d = key; S.names = new Map(list.map(p=>[p.item, p.name])); S.miss3d = []; S.untoned = []; void S.st.setLook(WHO_KEY[n], list.map(({place, name, pic, ...p})=>p), {npc, tones:tone}); }
      const ink = figInk(h, n), inkKey = WHO_KEY[n] + '|' + ink.map(x=>x.id).join();
      if (inkKey !== S.keyInk) { S.keyInk = inkKey; void S.st.setInk?.(WHO_KEY[n], ink); }
    } catch { S.failed3d = true; drop3d(); h.render(); return; }
    thumbs(root, h);
  }
  function cam(name) { S.cam = name; stopSpin(); try { S.st?.view?.(name); } catch { /* the stage's own problem */ } }
  function stopSpin() { if (!S.spin) return; S.spin = false; try { S.st?.stage?.spinEnd?.(); } catch { /* gone */ } }
  async function photo() {
    try {
      const blob = await S.st?.photo?.({w:900, h:1200});
      if (!blob) return;
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${w(WHO_KEY[S.n])}-look.png`; document.body.append(a); a.click(); a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href), 4000);
    } catch { /* the stage's own words say why */ }
  }
  // "/" puts the cursor in the search, as in the other tool; Escape closes a panel. Face pictures come a moment later
  // (Stage3D.faceUrl answers '' first and fetches): the page draws again when they arrive ('stage3d-faces', at most every 150 ms)
  let keyed = false;
  function keys() {
    if (keyed || typeof document === 'undefined' || !document.addEventListener) return;
    keyed = true;
    window.addEventListener?.('stage3d-faces', ()=>{ const H = S.h; if (H && onPage(H)) paint(H); });
    document.addEventListener('keydown', ev=>{
      const H = S.h; if (!H || !onPage(H)) return;
      if (ev.key === 'Escape' && S.pop) { S.pop = ''; paint(H); return; }
      if (ev.key === 'Enter' && ev.target?.id === 'lkb-lookno') { ev.preventDefault?.(); S.lookNo = String(ev.target.value || '').replace(/\D/g, '').slice(0, 5); action('lkbLookNo', ev.target, H); return; }
      if (ev.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(ev.target?.tagName || '')) { ev.preventDefault?.(); H.find('#lkb-q')?.focus?.(); }
      if (/^(ArrowDown|ArrowUp|Home|End)$/.test(ev.key) && ev.target?.classList?.contains?.('lkb-fold-h')) {   // 2.1.11 the rail's section headers
        const all = [...(H.find('#lkb-rail')?.querySelectorAll('.lkb-fold-h') || [])], i = all.indexOf(ev.target); if (i < 0) return;
        const j = ev.key === 'Home' ? 0 : ev.key === 'End' ? all.length - 1 : (i + (ev.key === 'ArrowDown' ? 1 : -1) + all.length) % all.length;
        ev.preventDefault?.(); all[j].focus?.();
      }
    });
  }

  // ---- panels: Wild ideas, My looks, How it works, Put in my save ----------------------------------------------------------------
  function pop(h, n) {
    if (!S.pop) return '';
    const e = h.esc, head = t => `<div class="lkb-pophead"><h3>${e(t)}</h3><button type="button" class="lkb-btn lkb-round" id="lkb-close" data-action="lkbClose" aria-label="${e(w('close'))}">×</button></div>`;
    let body = '';
    if (S.pop === 'ideas') {
      const list = ideas(h, n);
      body = head(w('ideasHead')) + `<p class="lkb-popnote">${e(w('ideasNote'))}</p><div class="lkb-cards">${list.map((x, i)=>`<button type="button" class="lkb-card" id="lkb-idea-${i}" data-action="lkbIdea" data-i="${i}"${h.blocked() ? ' disabled' : ''}>${facePic(h, n, x.l)}<strong>${e(x.name)}</strong></button>`).join('') || `<p>${e(w('nothingHere', {who:w(WHO_KEY[n])}))}</p>`}</div>`;
    } else if (S.pop === 'mine') {
      const M = mine().filter(x=>x.who === n);
      body = head(w('mine')) + (M.length ? `<div class="lkb-cards">${M.map(x=>`<div class="lkb-card"><strong>${e(x.name)}</strong><small>${e(summary(x.look))}</small><div class="lkb-cardrow"><button type="button" class="lkb-btn small" data-action="lkbUse" data-at="${x.at}"${h.blocked() ? ' disabled' : ''}>${e(w('use'))}</button><button type="button" class="lkb-btn small" data-action="lkbDel" data-at="${x.at}" aria-label="${e(w('del') + ': ' + x.name)}">${e(w('del'))}</button></div></div>`).join('')}</div>` : `<p class="lkb-popnote">${e(w('mineNone'))}</p>`)
        + npcsPop(h, n);   // 2.1.3 My NPCs
    } else if (S.pop === 'ids') {
      body = idsPop(h, n, head);
    } else if (S.pop === 'help') {
      body = head(w('helpHead')) + `<ol class="lkb-helplist">${['help1', 'help2', 'help3', 'help4', 'help5'].map(k=>`<li>${e(w(k))}</li>`).join('')}</ol>`;
    } else if (S.pop === 'put') {
      const P = plan(h, n), warn = warnings(h, n);
      body = head(w('putHead')) + `<h4>${e(w('putIn'))}</h4><ul class="lkb-putlist">${P.map(x=>`<li>${e(x)}</li>`).join('') || `<li>${e(w('nothing'))}</li>`}</ul>`
        + (warn.length ? `<h4>${e(w('putWarn'))}</h4><ul class="lkb-warnlist">${warn.map(x=>`<li>${e(x)}</li>`).join('')}</ul>` : '')
        + `<p class="lkb-popnote">${e(w('putNote', {button:h.t('generate')}))}</p><div class="lkb-cardrow"><button type="button" class="btn primary" id="lkb-put" data-action="lkbPut"${h.blocked() || S.busy || !P.length ? ' disabled' : ''}>${h.icon(S.busy ? 'refresh' : 'check')}<span>${e(S.busy ? w('putting') : w('putGo'))}</span></button></div>`
        + (S.msg && S.msg.n === n ? `<p class="lkb-msg ${S.msg.kind}" id="lkb-msg" role="${S.msg.kind === 'bad' ? 'alert' : 'status'}">${e(S.msg.text)}</p>` : '');
    }
    return `<div class="lkb-pop" id="lkb-pop" role="dialog" aria-modal="true" aria-labelledby="lkb-pop-h"><div class="lkb-popbox">${body.replace('<h3>', '<h3 id="lkb-pop-h">')}</div></div>`;
  }
  function ideas(h, n) {
    return IDEAS.map(([id, theme])=>({l:lookOf(h, n, id), theme})).filter(x=>x.l && (!x.theme || x.l.ownBody)).map(x=>({...x, name:x.theme ? `${x.l.name} ${THEME_WORD[x.theme]}` : x.l.name}));
  }
  function summary(look) {
    const k = (look.face ? 1 : 0) + HAIR_PARTS.filter(([slot])=>look.hair?.[slot]).length + (look.sets?.tattoos?.length || 0) + (look.sets?.skin?.length || 0) + (look.ink?.add?.length || 0) + (look.ink?.off?.length || 0) + (look.wear?.length || 0);
    return k === 1 ? w('countOne') : w('count', {n:k});
  }
  // what "Put in my save" will hand on, in words, and what is good to know
  function plan(h, n) {
    const look = S.look[n], out = [], l = lookOf(h, n, look.face);
    if (l) out.push(w('putFace', {name:l.name}) + (look.dressed && l.clothes && !noFit(l.fit) ? ` (${w('putDress')})` : ''));   // (2.1.17: some can show)
    if (look.face === 'npc' && look.npc) out.push(nw(h, 'putNpc', {name:look.npc.name || nw(h, 'npcDefault')}) + (look.dressed && look.npc.outfit.length && !noFit(npcFit(n, look.npc)) ? ` (${w('putDress')})` : ''));   // 2.1.3
    if (!look.face) {
      if (HAIR_PARTS.some(([slot, , tone])=>look.hair[slot]?.src === 'bb' || (tone && look.hair[tone]))) out.push(w('putHair'));
      const parts = HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').length + look.sets.tattoos.length + look.sets.skin.length;
      if (parts) out.push(w('putParts', {n:parts}));
    }
    const ink = tatPicks(h, n), k = ink.add.length + ink.off.length;
    if (k) out.push(w('putTat', {n:k}));
    if (look.wear.length) out.push(w('putOutfit', {k:S.put[n].k || '…'}));
    return out;
  }
  function warnings(h, n) {
    const look = S.look[n], X = C(h, n), out = [w('w_trial')];
    if (look.face) out.push(w('w_face'));
    if (look.dressed && lookOf(h, n, look.face)?.ownBody) out.push(w('w_body'));   // 2.1.11 (Characters says the same of it)
    if (look.face === 'npc') out[0] = nw(h, 'npcWarn');   // 2.1.3: the same note, said of the NPC
    const most = Math.max(h.tats?.()?.data?.seenMost || 17, tatList(h, n).filter(x=>x.worn).length);
    if (tatPicks(h, n).add.length && window.BodyTattoos.after(inkHost(h, n), n).length > most) out.push(h.tv('ttMany', {most}));
    if (look.wear.length) {
      const cats = look.wear.map(([id])=>X?.map.get(id)).filter(Boolean).map(x=>X.place(x.t).cat);
      if (!cats.some(c=>c === 'bottoms' || c === 'full')) out.push(w('w_legs'));
      if (look.wear.some(([id])=>{ const x = X?.map.get(id); return x?.t.npc || x?.v.allow; })) out.push(w('w_costume'));
    }
    return out;
  }

  // ---- Surprise me, Non-stop, Wild ideas, Look #, Start from now ---------------------------------------------------------------------
  const pick = a => a[Math.floor(Math.random() * a.length)];
  function surpriseClothes(h, n, lockIds, theme) {
    const X = C(h, n); if (!X || !OC()?.surprise) return null;
    const lock = [...lockIds];
    if (theme) { const t = X.order.filter(t=>!t.npc && !ADULT.test(t.name || '') && t.v.some(plainV) && (t.col || []).includes(theme)); if (t.length) { const x = pick(t), v = pick(x.v.filter(plainV)); if (v) lock.push(v.id); } }
    const keep = S.look[n].wear.filter(([id])=>lockIds.includes(id));
    return OC().surprise(X, {lock, keep}).filter(([id])=>{ const x = X.map.get(id); return x && (plainV(x.v) || lockIds.includes(id)) && !ADULT.test(x.t.name || ''); });
  }
  function surprise(h) {
    const n = S.n, locks = S.locks[n], b = barber(h);
    step(l=>{
      const X = C(h, n), wearLock = l.wear.filter(([id])=>locks.has('w:' + (X?.map.get(id)?.t.k || id))).map(([id])=>id);
      const clothes = surpriseClothes(h, n, wearLock, '');
      if (clothes) { const keep = l.wear.filter(([id])=>wearLock.includes(id)); l.wear = []; for (const [id, st] of [...keep, ...clothes]) wearOn(h, n, l, id, st); }
      if (!l.face && b?.data && !bbChar(b, n)?.problem) for (const [slot, kind, tone] of HAIR_PARTS) {
        if (locks.has(slot) || (slot === 'beard' && n !== 1) || (kind !== 'style' && kind !== 'beard')) continue;
        const list = bbOffer(b, n, kind).filter(o=>o.model && window.Stage3D?.hasModel?.(WHO_KEY[n], o.model) !== false);
        if (list.length) { l.hair[slot] = {src:'bb', id:pick(list).id}; const tones = bbOffer(b, n, tone); if (tones.length) l.hair[tone] = pick(tones).id; }
      }
    });
  }
  function stopNonstop() { if (S.nonstop) { clearInterval(S.nonstop); S.nonstop = 0; } }
  function idea(h, i) {
    const n = S.n, x = ideas(h, n)[i]; if (!x) return;
    step(l=>{ faceOn(l, x.l.id); l.dressed = !x.theme && !!x.l.clothes;
      if (x.theme) { const c = surpriseClothes(h, n, [], x.theme); if (c) { l.wear = []; for (const [id, st] of c) wearOn(h, n, l, id, st); } } });
  }
  function lookNumber(h) {
    const n = S.n, num = String(S.lookNo || '').trim(), id = /^\d{1,5}$/.test(num) ? window.LOOK_BUILDER_DATA?.numbers?.[WHO_KEY[n]]?.[num] : null, l = lookOf(h, n, id);
    if (!l) { S.msg = {n, kind:'bad', text:w('lookNoBad', {n:num || '?', who:w(WHO_KEY[n])})}; return; }
    step(x=>{ faceOn(x, l.id); x.dressed = dressFirst(l); });   // 2.1.11 the app decides, as for a card
    S.msg = {n, kind:'ok', text:w('lookNoOk', {n:num, name:l.name})};
  }
  function fromNow(h) {
    const n = S.n, d = wearData(h, n).d;
    step(l=>{ l.face = ''; l.dressed = false; l.hair = {}; l.parts = {}; l.sets = {tattoos:[], skin:[]}; l.ink = {add:[], off:[]}; l.wear = [];
      for (const [id, st] of d?.now?.kits || []) { const x = C(h, n)?.map.get(id); if (x && plainV(x.v) && !ADULT.test(x.t.name || '')) wearOn(h, n, l, id, st); } });
  }

  // ---- "Put in my save": each part to its own writer ---------------------------------------------------------------------------
  async function put(h) {
    const n = S.n, look = JSON.parse(JSON.stringify(S.look[n])), b = barber(h), done = [], sel = h.selected(), P = S.put[n], X = C(h, n);
    const one = oneEach(h, n, look.wear); look.wear = one.kits;   // 2.1.4: one piece a wardrobe place goes to the save (the last picked)
    const say = (kind, text) => { S.msg = {n, kind, text}; S.busy = false; if (onPage(h)) paint(h); };
    if (h.blocked()) return say('bad', w('wait'));
    if (!plan(h, n).length) return say('bad', w('nothing'));
    const ch = h.ch?.(), tap = id => ch.click('chPick', {dataset:{who:String(n), look:id}});
    const npc = look.face === 'npc' ? cleanNpc(look.npc) : null;   // 2.1.3 an NPC from IDs: Characters' own pick of it (ch.npc)
    if (look.face && (!ch || (npc ? typeof ch.npc !== 'function' : !lookOf(h, n, look.face)))) return say('bad', w('faceNo'));
    S.busy = true; S.msg = null; paint(h);
    // 1. the clothes first (they can be refused): the Outfit editor's own check, then the Outfits page's rules for a place
    if (look.wear.length) {
      await h.oeLoad();
      const a = h.oeState(), c = a?.data?.characters?.[n];
      if (h.selected() !== sel || !a || a.loading || a.for !== sel) return say('bad', w('wait'));   // the list is still read (another page asked first)
      if (a.error || !c || c.problem) return say('bad', w('oeNo', {who:w(WHO_KEY[n])}));
      const list = c.slots || [], worn = c.current?.slot, allow = look.wear.some(([id])=>{ const x = X?.map.get(id); return !!(x?.v.allow || x?.t.npc); });
      const next = {kits:look.wear.map(k=>[String(k[0]), String(k[1])]), label:GENERIC, ...(allow ? {allow:true} : {})};
      let s = P.slot && h.oedit[n].has(P.slot) ? list.find(x=>x.slot === P.slot) : null;   // a second time: the same place again
      if (!s) {
        const at = await h.freePlace(n);
        if (h.selected() !== sel) return say('bad', w('wait'));
        // the game lists 10 outfits: without the Outfits page's own answer (at undefined) count as it does (engine list_full)
        const busy = x => (x.kits || []).length > 0 || x.label === GENERIC, listed = list.filter(x=>x.listed !== false).length;
        if (at === undefined && list.filter(busy).length >= listed) return say('bad', w('full', {who:w(WHO_KEY[n])}));
        s = list.find(x=>x.slot !== worn && x.listed !== false && HEX8.test(String(x.slot)) && !h.oedit[n].has(x.slot) && (at === undefined ? !(x.kits || []).length : x.slot === at)) || null;
      }
      if (!s) return say('bad', w('full', {who:w(WHO_KEY[n])}));
      let probs = [];
      if (!h.MOCK) {
        try {
          const r = await h.request('outfit_editor_check', {slot:sel, edit:{[WHO_KEY[n]]:{slots:{[s.slot]:{kits:next.kits, label:next.label, ...(allow ? {allowUnwritten:true} : {})}}}}, soft:true});
          probs = r?.refused ? [String(r.refused.text || r.refused.code || 'refused')] : Array.isArray(r?.problems?.[WHO_KEY[n]]?.[s.slot]) ? r.problems[WHO_KEY[n]][s.slot].map(String) : ['no answer'];
          if (allow) probs = probs.filter(x=>!ALLOWED.includes(x));
        } catch (e) { probs = [String(e?.detail || e?.code || e)]; }
      }
      if (h.selected() !== sel || h.blocked()) return say('bad', w('wait'));
      if (probs.length) return say('bad', w('checkNo', {why:[...new Set(probs.map(x=>{ const t = h.t('ostWhy_' + x); return t && t !== 'ostWhy_' + x ? fill(t, {who:w(WHO_KEY[n]), code:x}) : x; }))].join(' ').slice(0, 300)}));
      if (h.putOutfit(n, s, next)) return say('bad', w('full', {who:w(WHO_KEY[n])}));
      P.slot = s.slot; P.k = (list.filter(x=>x.listed !== false).indexOf(s) + 1) || '?'; done.push(w('putOutfit', {k:P.k}));
    }
    // 2. a face, alien or monster: Characters' own pick (a click on its card) and its clothes switch; ours goes when the draft has none
    let bad = '';
    if (npc) {
      // (2.1.17, review of 69080f3: none of its clothes can show, as the IDs' reading says: no clothes, so Characters says so too)
      if (!ch.npc(n, {...npc, name:npc.name || nw(h, 'npcDefault'), dressed:!!look.dressed && !noFit(npcFit(n, npc))})) bad = w('faceNo');
      else { P.look = 'npc'; done.push(nw(h, 'putNpc', {name:npc.name || nw(h, 'npcDefault')}) + (look.dressed && npc.outfit.length && !noFit(npcFit(n, npc)) ? ` (${w('putDress')})` : '')); }
    } else if (look.face) {
      if (ch.pick(n) === 'npc') ch.npc(n, null);
      // 2.1.11 its switches first, as the draft has them (so a look the save has in other clothes can still be picked): a body of its
      // own is Characters' "show its own body"; other clothes its "With their clothes", with "Also clothes nobody has tried" for those
      const l = lookOf(h, n, look.face), sw = (k, on) => { try { ch.toggled({dataset:{[k]:String(n)}, checked:!!on}); } catch { /* the switch stays as it is */ } };
      if (l?.ownBody) sw('chBare', look.dressed);
      else if (l?.clothes) { if (look.dressed && l.try) sw('chTry', true); sw('chClothes', look.dressed); }
      if (ch.pick(n) !== look.face) tap(look.face);
      if (ch.pick(n) !== look.face) bad = w('faceNo');
      else {
        P.look = look.face;
        done.push(w('putFace', {name:l?.name || look.face}) + (look.dressed && l?.clothes && !noFit(l?.fit) ? ` (${w('putDress')})` : ''));
      }
    } else if (ch && P.look && ch.pick(n) === P.look) { if (P.look === 'npc') ch.npc(n, null); else tap(P.look); P.look = ''; }
    // 3. without a face: the barber's hair (only the kinds this page set: a pick of the Hair editor stays) and the parts of others
    if (!look.face) {
      P.hair ||= {}; let k = 0;
      const lpHair = new Set(HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').map(([slot])=>slot));
      if (b?.data) for (const [slot, kind, tone] of HAIR_PARTS) {
        for (const [kk, id] of [[kind, look.hair[slot]?.src === 'bb' ? look.hair[slot].id : ''], [tone, tone && !lpHair.has(slot) ? look.hair[tone] || '' : '']]) {
          if (!kk) continue;
          if (id) { const now = bbNow(b, n, kk); h.hairSet(n, kk, id === now ? null : id); P.hair[kk] = id; if (id !== now) k++; }
          else if (P.hair[kk] && h.hair(n)?.get(kk) === P.hair[kk]) { h.hairSet(n, kk, null); delete P.hair[kk]; }
        }
      }
      if (k) done.push(w('putHair'));
      const LP = h.lp?.();
      if (LP?.set) {
        const want = [...HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').map(([slot])=>look.hair[slot].id), ...look.sets.tattoos, ...look.sets.skin];
        if (want.length) { const r = await LP.ensure(h.lpHost()); if (!r?.data) bad = bad || w('partsNo'); }
        let j = 0;
        for (const id of P.parts || []) if (!want.includes(id)) LP.set(n, id, false);
        for (const id of want) if (LP.set(n, id, true, 'its')) j++;
        P.parts = want.slice();
        if (j) done.push(w('putParts', {n:j}));
        h.synced?.();
      }
    }
    // 4. the tattoos, on the look worn after this: the Tattoo editor's own picks stay, only what this page set before goes
    const ink = tatPicks(h, n);
    if (window.BodyTattoos?.ready(h) && (ink.add.length || ink.off.length || P.ink)) {
      const was = P.ink || {add:[], off:[]}, snap = h.tatSnap(n), other = {add:'off', off:'add'};
      const next = way => [...new Set([...snap[way].filter(id=>!was[way].includes(id) && !ink[other[way]].includes(id)), ...ink[way]])];
      const ours = way => ink[way].filter(id=>was[way].includes(id) || !snap[way].includes(id));
      P.ink = {add:ours('add'), off:ours('off')};
      h.tatAll(n, {add:next('add'), off:next('off')});
      if (ink.add.length + ink.off.length) done.push(w('putTat', {n:ink.add.length + ink.off.length}));
    }
    if (!done.length) return say(bad ? 'bad' : 'ok', bad || w('same'));
    say(bad ? 'bad' : 'ok', [bad, w('ok', {list:done.join(', '), button:h.t('generate')}), look.wear.length ? w('okWear', {k:P.k}) : '',
      one.off.length ? w('putSame', {list:one.off.join(', ')}) : ''].filter(Boolean).join(' '));
    h.render();
  }

  // ---- clicks and typing ----------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    if (!/^lkb[A-Z0-9]/.test(name || '')) return false;
    S.h = h;
    const n = S.n, d = el?.dataset || {}, redraw = () => paint(h), blocked = h.blocked();
    if (name !== 'lkbNonstop') stopNonstop();
    switch (name) {
      case 'lkbWho': { const k = Number(d.who) === 1 ? 1 : 0; if (k !== S.n) { S.n = k; S.more = 0; S.msg = null; S.key3d = ''; } redraw(); return true; }
      case 'lkbSlot': { S.slot = String(d.slot || ''); S.q = ''; S.more = 0; if (S.filt === 'fav') S.filt = 'all'; const s = slots(h, n).find(x=>x.key === S.slot); if (s?.view) cam(s.view); redraw(); return true; }
      case 'lkbFilt': S.filt = ['all', 'fav', 'fig'].includes(d.filt) ? d.filt : 'all'; S.more = 0; redraw(); return true;
      case 'lkbFold': { const sec = String(d.sec || ''); if (!SECTIONS.includes(sec)) return true;   // 2.1.11 a section of the rail opens or closes
        const open = el?.getAttribute?.('aria-expanded') !== 'true';
        if (S.q.trim()) S.foldQ.m[sec] = open; else { folds()[sec] = open; keepFolds(); }
        redraw(); return true; }
      case 'lkbCostume': S.costume = !S.costume; S.more = 0; if (!S.costume && S.slot.startsWith('n:')) S.slot = 'hair'; redraw(); return true;
      case 'lkbMore': S.more += SHOW * 2; redraw(); return true;
      case 'lkbFav': { const k = String(d.key || ''); if (k) { const f = favs(); if (f.has(k)) f.delete(k); else f.add(k); store.set(FAV, [...f].slice(-800)); } redraw(); return true; }
      case 'lkbLock': { const k = String(d.key || ''); if (k) { if (S.locks[n].has(k)) S.locks[n].delete(k); else S.locks[n].add(k); } redraw(); return true; }
      case 'lkb3d': window.Stage3D?.setEnabled?.(true); S.failed3d = false; h.render(); return true;
      case 'lkbCam': if (CAMS.includes(d.cam)) cam(d.cam); redraw(); return true;
      case 'lkbSpin': { const st = S.st?.stage; if (S.spin) stopSpin(); else { try { st?.spinStart?.(1); S.spin = typeof st?.spinStart === 'function'; } catch { S.spin = false; } } redraw(); return true; }
      case 'lkbPhoto': void photo(); return true;
      case 'lkbIdeas': S.pop = 'ideas'; redraw(); return true;
      case 'lkbMine': S.pop = 'mine'; S.npcMsg = null; redraw(); return true;
      case 'lkbIds': S.pop = 'ids'; redraw(); return true;   // 2.1.3 Build from IDs
      case 'lkbIdsRead': if (!S.ids.busy && S.ids.text.trim()) void idsRead(h); return true;
      case 'lkbIdsPick': if (!S.ids.busy && S.ids.text.trim()) { S.ids.pick = Math.max(0, parseInt(el.dataset.i, 10) || 0); void idsRead(h); } return true;   // 2.1.10 Saved NPCs
      case 'lkbIdsEyes': { const k = String(d.kit || '');   // 2.1.17 Eyes (Trial): their own eyes ('') or one of the engine's choices; the list is read again with it
        if (!S.ids.busy && S.ids.text.trim() && S.ids.n === n && (!k || (S.ids.res?.eyes?.choices || []).some(c=>c?.kit === k))) { S.ids.eyes = k || null; void idsRead(h); }
        return true; }
      case 'lkbHowTo': { const id = String(d.id || ''), x = el?.closest?.('details');   // 2.1.17 a How to opened or closed (its summary): kept for the
        if (id === 'eyes' || id === 'ker') { S.ids.how = {...(S.ids.how || {}), [id]:x ? !x.open : !S.ids.how?.[id]}; if (!x) redraw(); }   // next drawing;
        return true; }   // the browser opens or closes it itself after this click (nothing drawn here, so the keyboard stays on it)
      case 'lkbIdsAnyway': {   // 2.1.4 Use anyway (Trial): the part picked for a never-seen ID, after the warning; the engine reads it again
        const id = String(d.id || ''), x = (S.ids.res?.pieces || []).find(y=>y.id === id), part = h.find('#lkb-any-' + id)?.value || '';
        if (!x || S.ids.busy || h.blocked() || S.ids.n !== n || !(x.anyway || []).includes(part)) { if (x && !part) { S.ids.error = nw(h, 'anyFirst'); S.ids.n = n; paint(h); } return true; }
        if (!window.confirm(nw(h, 'anyWarn'))) return true;
        S.ids.anyway = {...(S.ids.anyway || {}), [id]:part}; void idsRead(h); return true; }
      case 'lkbNpcCode': { const x = npcs().find(y=>String(y.at) === String(d.at)); if (!x) return true; S.npcShow = x.at;
        try { void navigator.clipboard?.writeText?.(npcMake(x.who, x.npc, x.dressed))?.catch?.(()=>{}); } catch { /* the box shows it */ }
        S.npcMsg = {n, kind:'ok', text:nw(h, 'npcCopied')}; redraw(); return true; }
      case 'lkbNpcDel': S.npcs = npcs().filter(y=>String(y.at) !== String(d.at)); store.set(NPC_KEY, S.npcs); S.npcMsg = null; redraw(); return true;
      case 'lkbNpcAdd': { const r = npcRead(S.npcCode);
        if (r.error) S.npcMsg = {n, kind:'bad', text:nw(h, r.error === 'typo' ? 'npcCodeTypo' : 'npcCodeBad')};
        else { npcKeep(r.who, r.npc, r.dressed); S.npcCode = ''; S.npcMsg = {n, kind:'ok', text:nw(h, 'npcAdded') + (r.who !== n ? ' ' + nw(h, 'npcFor', {who:w(WHO_KEY[r.who])}) : '')}; }
        redraw(); return true; }
      case 'lkbHelp': S.pop = 'help'; redraw(); return true;
      case 'lkbMake': S.pop = 'put'; S.msg = null; redraw(); return true;
      case 'lkbClose': S.pop = ''; redraw(); return true;
      case 'lkbDel': S.mine = mine().filter(y=>String(y.at) !== String(d.at)); store.set(MINE, S.mine); redraw(); return true;
      case 'lkbSave': { if (!rows(h, n).length) return true;
        const M = mine(), at = Date.now(), k = M.filter(x=>x.who === n).length + 1;
        M.unshift({who:n, at, name:`${w(WHO_KEY[n])} · ${w('name')} ${k}`, look:JSON.parse(JSON.stringify(S.look[n]))}); S.mine = M.slice(0, MINE_MOST); store.set(MINE, S.mine);
        S.msg = {n, kind:'ok', text:w('saved')}; redraw(); return true; }
    }
    if (blocked) return true;
    switch (name) {
      case 'lkbNonstop': if (S.nonstop) stopNonstop(); else { surprise(h); S.nonstop = setInterval(()=>{ const H = S.h; if (!H || !onPage(H) || H.blocked()) { stopNonstop(); return; } surprise(H); paint(H); }, 3500); } redraw(); return true;
      case 'lkbSurprise': surprise(h); cam('full'); redraw(); return true;
      case 'lkbFromNow': fromNow(h); redraw(); return true;
      case 'lkbIdea': idea(h, Number(d.i)); S.pop = ''; cam('full'); redraw(); return true;
      case 'lkbLookNo': lookNumber(h); cam('full'); redraw(); return true;
      case 'lkbUse': { const x = mine().find(y=>String(y.at) === String(d.at) && y.who === n);
        if (x) step(l=>{ const v = x.look, ok = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]);
          l.face = typeof v.face === 'string' ? v.face : ''; l.dressed = !!v.dressed; l.npc = l.face === 'npc' ? cleanNpc(v.npc) : null; if (l.face === 'npc' && !l.npc) l.face = ''; l.hair = v.hair && typeof v.hair === 'object' ? JSON.parse(JSON.stringify(v.hair)) : {}; l.parts = {};
          l.sets = {tattoos:(v.sets?.tattoos || []).filter(x=>typeof x === 'string'), skin:(v.sets?.skin || []).filter(x=>typeof x === 'string')};
          l.ink = {add:(v.ink?.add || []).filter(x=>HEX8.test(x)), off:(v.ink?.off || []).filter(x=>HEX8.test(x))}; l.wear = (v.wear || []).filter(ok).slice(0, MAX_LOOK); });
        S.pop = ''; redraw(); return true; }
      case 'lkbIdsCard': { const m = S.ids.res?.match, l = m && S.ids.n === n ? lookOf(h, n, m.id) : null; if (!l) return true;   // 2.1.3 the list is a card's
        step(x=>{ faceOn(x, l.id); x.dressed = !!m.clothes && !!l.clothes && !noFit(l.fit); }); S.pop = ''; cam('full'); redraw(); return true; }   // (2.1.17: none can show: off)
      case 'lkbIdsNpc': { const R = S.ids.res, names = Object.fromEntries((R?.pieces || []).filter(x=>x.ok && x.cat === 'clothes' && x.name).map(x=>[x.id, ADULT.test(x.name) ? nw(h, 'r_garment') : x.name]));
        const v = R && S.ids.n === n && !(R.problems || []).length ? cleanNpc({...R.npc, names, name:S.ids.name.trim() || nw(h, 'npcDefault')}) : null; if (!v) return true;
        const dz = v.outfit.length > 0 && !noFit(npcFit(n, v));   // (2.1.17: with its clothes only where some of them can show)
        step(x=>{ faceOn(x, 'npc'); x.npc = v; x.dressed = dz; }); npcKeep(n, v, dz);
        S.pop = ''; S.msg = {n, kind:'ok', text:nw(h, 'npcSaved')}; cam('full'); redraw(); return true; }
      case 'lkbNpcUse': { const x = npcs().find(y=>String(y.at) === String(d.at) && y.who === n); if (!x) return true;
        step(l=>{ faceOn(l, 'npc'); l.npc = JSON.parse(JSON.stringify(x.npc)); l.dressed = !!x.dressed; }); S.pop = ''; cam('full'); redraw(); return true; }
      case 'lkbLook': { const id = String(d.id || ''), l = lookOf(h, n, id); if (!l) return true; step(x=>{ faceOn(x, x.face === id ? '' : id); x.dressed = x.face === id && dressFirst(l); }); redraw(); return true; }
      case 'lkbOffLook': step(x=>{ x.face = ''; x.dressed = false; x.npc = null; }); redraw(); return true;
      case 'lkbDress': step(x=>{ x.dressed = !!el.checked; }); redraw(); return true;
      case 'lkbHair': { const slot = String(d.slot || ''), src = d.src === 'lp' ? 'lp' : 'bb', id = String(d.id || ''), hp = HAIR_PARTS.find(x=>x[0] === slot);
        if (!hp || S.look[n].face || (src === 'bb' && !HEX8.test(id))) return true;
        step(l=>{ const cur = l.hair[slot]; if (cur && cur.src === src && cur.id === id) { delete l.hair[slot]; if (hp[2]) delete l.hair[hp[2]]; } else { l.hair[slot] = {src, id}; if (src === 'lp' && hp[2]) delete l.hair[hp[2]]; } });
        redraw(); return true; }
      case 'lkbOffHair': { const hp = HAIR_PARTS.find(x=>x[0] === d.slot); step(l=>{ delete l.hair[d.slot]; if (hp?.[2]) delete l.hair[hp[2]]; }); redraw(); return true; }
      case 'lkbColour': { const kind = String(d.kind || ''), id = String(d.id || ''); if (!['colour', 'beardColour'].includes(kind) || S.look[n].face) return true;
        step(l=>{ if (id && HEX8.test(id)) l.hair[kind] = id; else delete l.hair[kind]; }); redraw(); return true; }
      case 'lkbSet': { const kind = String(d.slot || ''), id = String(d.id || ''); if (!SET_KINDS.includes(kind) || S.look[n].face) return true;
        step(l=>{ const a = l.sets[kind]; l.sets[kind] = a.includes(id) ? a.filter(x=>x !== id) : [...a, id]; }); redraw(); return true; }
      case 'lkbTat': { const id = String(d.id || ''), x = tatList(h, n).find(y=>y.o.id === id); if (!x) return true;
        step(l=>{ const way = x.worn ? 'off' : 'add', a = l.ink[way]; l.ink[way] = a.includes(id) ? a.filter(y=>y !== id) : [...a, id]; });
        if (S.q && TAT_VIEW[x.zone]) cam(TAT_VIEW[x.zone]);
        redraw(); return true; }
      case 'lkbOffTat': step(l=>{ l.ink = {add:l.ink.add.filter(x=>x !== d.id), off:l.ink.off.filter(x=>x !== d.id)}; }); redraw(); return true;
      case 'lkbOffSet': step(l=>{ if (SET_KINDS.includes(d.slot)) l.sets[d.slot] = l.sets[d.slot].filter(x=>x !== d.id); }); redraw(); return true;
      case 'lkbWear': { const id = String(d.id || ''), x = tileOf(h, n, id); if (!x) return true;
        let r = null; const on = wornOf(h, n, x.t); step(l=>{ if (on) l.wear = l.wear.filter(k=>k[0] !== on[0]); else r = wearOn(h, n, l, id, x.v.state); });
        const same = (r?.off || []).filter(o=>o.why === 'same');   // 2.1.4: a second piece at one place replaced the first: say so
        if (same.length) S.msg = {n, kind:'ok', text:w('samePlace', {name:r.name, list:same.map(o=>o.name).join(', ')})};
        else if (r?.unknown && S.look[n].wear.length > 1) S.msg = {n, kind:'ok', text:w('placeUnknown', {name:r.name})};
        if (!on && !S.q) { const v = VIEW[C(h, n)?.place(x.t).cat]; if (v && v !== S.cam) cam(v); }
        redraw(); return true; }
      case 'lkbOffWear': step(l=>{ l.wear = l.wear.filter(k=>k[0] !== d.id); }); redraw(); return true;
      case 'lkbStyle': { const id = String(d.id || ''), x = tileOf(h, n, id); if (!x) return true;
        const vs = x.t.v.filter(canV), k = vs.findIndex(v=>v.id === id), v = vs[(k + (Number(d.dir) < 0 ? vs.length - 1 : 1)) % vs.length];
        if (v && v.id !== id) step(l=>{ const i = l.wear.findIndex(q=>q[0] === id); if (i >= 0) l.wear[i] = [v.id, v.state]; });
        redraw(); return true; }
      case 'lkbTone': { const id = String(d.id || ''), to = String(d.to || ''), x = tileOf(h, n, id), v = x?.t.v.find(y=>y.id === to && canV(y)); if (!v) return true;
        step(l=>{ const i = l.wear.findIndex(q=>q[0] === id); if (i >= 0) l.wear[i] = [v.id, v.state]; }); redraw(); return true; }
      case 'lkbUndo': if (S.hist[n].length) { S.redo[n].push(JSON.stringify(S.look[n])); S.look[n] = JSON.parse(S.hist[n].pop()); S.msg = null; } redraw(); return true;
      case 'lkbRedo': if (S.redo[n].length) { S.hist[n].push(JSON.stringify(S.look[n])); S.look[n] = JSON.parse(S.redo[n].pop()); S.msg = null; } redraw(); return true;
      case 'lkbClear': { const lk = S.locks[n]; step(l=>{ const X = C(h, n);
        if (!lk.has('face')) { l.face = ''; l.dressed = false; l.npc = null; }
        for (const [slot, , tone] of HAIR_PARTS) if (!lk.has(slot)) { delete l.hair[slot]; if (tone) delete l.hair[tone]; }
        for (const kind of SET_KINDS) l.sets[kind] = l.sets[kind].filter(id=>lk.has('set:' + id));
        l.ink = {add:l.ink.add.filter(id=>lk.has('tt:' + id)), off:l.ink.off.filter(id=>lk.has('tt:' + id))};
        l.wear = l.wear.filter(([id])=>lk.has('w:' + (X?.map.get(id)?.t.k || id))); }); redraw(); return true; }
      case 'lkbPut': void put(h); return true;
    }
    return false;
  }
  function input(el, h) {
    if (el?.id === 'lkb-q') { S.q = String(el.value || '').slice(0, 60); S.more = 0; paint(h); return true; }
    if (el?.id === 'lkb-lookno') { S.lookNo = String(el.value || '').replace(/\D/g, '').slice(0, 5); return true; }
    if (el?.id === 'lkb-ids-text') { const had = !!S.ids.text.trim(); S.ids.text = String(el.value || '').slice(0, 64000); S.ids.pick = null; S.ids.eyes = null; S.ids.autoName = true; if (had !== !!S.ids.text.trim()) paint(h); return true; }   // 2.1.10: a whole Kerosene file; a new paste: the name follows its person, their own eyes again (2.1.17)   // 2.1.3
    if (el?.id === 'lkb-ids-name') { S.ids.name = String(el.value || '').slice(0, 40); S.ids.autoName = false; return true; }
    if (el?.id === 'lkb-npc-code') { S.npcCode = String(el.value || '').slice(0, 4000); return true; }
    return false;
  }
  window.LookBuilder = Object.freeze({pane, after, action, input, reset, words:()=>EN, npcWords:()=>NPC_COPY, npcCode:Object.freeze({make:npcMake, read:npcRead}), _state:S});
})();
