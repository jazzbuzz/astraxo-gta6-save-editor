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
// WHAT IS OFFERED is what this editor can show and write: Characters, Faces and Aliens & monsters are Characters looks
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
//   clothes                         worn right away with "Wear it now" (2.2.0, ui/look-wear.js, engine/wear_now.py): the picks, what is
//                                   taken off, the closest pieces for a look's clothes; or, as before, ONE free outfit place: the
//                                   Outfits page's free place (ten at most), the Outfit editor's own check (/api/outfit_editor_check),
//                                   then the Outfits page's put (as Share codes)
// The engine's rules are kept on the page: 2.2.0 hair, beards, brows, lashes, tattoos and skin of others go on over a face picked here
// too (Prepare writes the look first, the hair after it; until now a face threw them away: "whenever I add hair from other npcs it
// removes my character swap"). Only a whole character (Niko Bellic) keeps its own. Barber hair and another character's hair never together.
//
// 2.2.0 THE DRAFT LIES OVER WHAT THE CHARACTER WEARS: the figure and the boxes beside it show the clothes of the save, a look's own
// clothes or the closest pieces that can show, and the picks over them, by the engine's own rules (LookWear.over).
//
//   window.LookBuilder.pane(h)   the category's HTML        .after(root, h)   mount and feed the figure after each draw
//   .action(name, el, h) -> bool  its lkb* buttons          .input(el, h) -> bool  the search and the Look # box
//   .take(h, n, use, item)  a piece, clothes or hair another page hands over (Paste anything, AI Detection)   .side(n)  Lucia | Jason
//   .reset()  another save: drafts and reads go             .words(lang)  its words, English without lang (ui/selftest.cjs, Help)
(() => {
  const WHO_KEY = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/, GENERIC = 'cbe62f7c', BASE = '44e21c90', MAX_LOOK = 60, SHOW = 45, HIST = 80, DUE_MS = 450;
  const FAV_MOST = 4000, FAV = 'axo.lookBuilder.favs.v1', MINE = 'axo.lookBuilder.mine.v1', MINE_MOST = 100, MINE_PICS = 'axo.lookBuilder.minePics.v1', WORKED = 'axo.lookBuilder.worked.v1', KEPT = 'axo.lookBuilder.kept.v1', CARRY = 'axo.lookBuilder.carry.v1', FOLDS = 'axo.lookBuilder.folds.v1';
  const PIC = /^(?:playas-mandy|characters\/[a-z0-9_]{2,24})\.webp$/, CREDIT = 'cloth';
  // (2026-12-22: "Skinny Thong Flip Flops" and "Thong Sandals" are shoes, not 18+: they get their picture and code)
  // 2026-12-24 (the owner: bras, bikinis, swimsuits and underwear are clothes like the others; lingerie shows like other clothes while the
  // 18+ switch is on): nude, naked, stripper, pasties, topless never; thongs, G-strings and lingerie only with NpcData's 18+ switch on
  const ADULT_NEVER = /\b(nud(e|ist)|naked|strip(per|tease)|pasties|topless)\b/i, ADULT_18 = /\b(g-?string|thong(?!\s+(?:flip|sandal))|lingerie)\b/i;
  const adultOn = () => window.NpcData?.adult?.() === true;
  const adultWas = new Map();      // (2026-12-27 SMOOTH: a name is looked at once: 2 never, 1 with the switch on, 0 always)
  const ADULT = Object.freeze({test:s=>{ let k = adultWas.get(s); if (k === undefined) { if (adultWas.size > 60000) adultWas.clear(); adultWas.set(s, k = ADULT_NEVER.test(s) ? 2 : ADULT_18.test(s) ? 1 : 0); } return k === 2 || (k === 1 && !adultOn()); }});
  // 2026-12-24: a piece of the big list is 18+ by its card's own mark (a name like "Nudist costume piece" is a plain swimsuit there), all others by their words
  const grown = (id, state) => !!window.NpcData?.grown?.(id, state);      // (an 18+ piece of the list: known by its code also while the switch is off)
  const clean18 = a => !adultOn() && grown(a.id, a.state) ? false : a.card ? !(a.card.flags & 1) || adultOn() : a.adult ? adultOn() : !ADULT.test(a.name || '');
  const ALLOWED = ['unwritten_garment', 'untested_state'];       // what the Outfit editor writes when a place allows costume pieces
  const EN = {name:'Look builder', hint:'Build a look piece by piece on the 3D figure',
    trial:'Trial: keep a backup of your save. Nobody has tried every mix in the game yet.',
    lucia:'Lucia', jason:'Jason', fromNow:'Start from now', surprise:'Surprise me', nonstop:'Non-stop', ideas:'Wild ideas', mine:'My looks',
    lookNo:'Look #', lookNoHelp:'Start from a ready-made look by its number', go:'Go', photo:'Photo', help:'How it works',
    search:'Search every part (press /)', all:'All', favs:'Favourites', fig:'On the figure', more:'Show more ({n})',
    costume:'Costume pieces', costumeHelp:'Pieces only other characters wear. They go in the save, but the game may not show them on you.',
    sec_head:'Head', sec_headgear:'Masks & headgear', sec_tops:'Tops', sec_legs:'Bottoms & feet', sec_hands:'Hands & jewellery', sec_gear:'Armour & gear',
    sec_skin:'Skin & tattoos', sec_npc:'Other characters’ clothes', sec_bodies:'Bodies & monsters',
    s_face:'Characters', s_faces:'Faces', s_hair:'Hair', s_beard:'Beards', s_brows:'Brows', s_lashes:'Lashes', s_tattoos:'Others’ tattoos', s_tat:'Tattoo: {place}', s_skin:'Skin details', s_nails:'Long nails', s_monster:'Aliens & monsters',
    other:'Other', results:'Search results', styles:'{n} styles', worn:'Worn by {list}',
    cam_full:'Body', cam_face:'Head', cam_top:'Top', cam_legs:'Legs', cam_feet:'Feet', cam_back:'Back', cam_spin:'Spin',
    camLock:'Lock view', camLocked:'View locked', camLockTip:'Keep the view still, whatever you click. The view buttons and your mouse still move it.',
    yours:'Your look', undo:'Undo', redo:'Redo', clear:'Clear', count:'{n} pieces on', countOne:'1 piece on', empty:'Press a box beside the figure, or pick a part on the right.',
    style:'style {k} of {n}', colour:'colour {k} of {n}', prev:'Previous', next:'Next', take:'Remove', lock:'Lock: keep it through Surprise me and Clear', unlock:'Locked: stays through Surprise me and Clear',
    favAdd:'Add to favourites', favDel:'Remove from favourites', hairColour:'Hair colour', beardColour:'Beard colour', minec:'Mine', minecHelp:'Keep the colour the save has',
    tagSave:'goes in your save', tagNoFig:'goes in your save · not on the figure', tagCostume:'costume piece: may not show', tagFace:'face, hair and body', tagFaceOnly:'face and hair',
    nothingHere:'Nothing here for {who}.', noneQ:'Nothing found for “{q}”.', noneFav:'Tap the star on any part to keep it here.', loading:'Loading…', failed:'This list could not be read.', retry:'Try again',
    noHair:'The hair of this save can’t be changed here.',
    show3d:'Show {who} in 3D', ask3d:'The 3D figure downloads its models from the internet.', failed3d:'The 3D figure could not be shown here.', figHelp:'{who}: drag to turn, wheel to zoom.',
    tatBare:'Clothes are off the figure while you pick tattoos. They stay in your look.', tatUnder:'Tattoos under clothes can’t be seen.', tatAllOff:'Remove all tattoos', tatAllDone:'All tattoos are off. Undo brings them back.',
    no3d:'Not on the figure: {list}', away3d:'Can\'t load in 3D right now: {list}. They still go in your save.', late3d:'Still loading in 3D: {list}. The site it comes from is slow right now.', inkNoRoom:'No room left on the figure for: {list}. They still go in your save.', inkNoPic:'No picture yet, so the figure can\'t show: {list}. They stay in your save.', noModel:'No 3D model for this one yet. It still goes into your save.', no3dTag:'no 3D yet',
    noFig:'No 3D model of {name} yet, so you see {who} here. In the game it is {name}.', noFigHair:'The figure can’t show these yet ({n})', personBack:'{who} comes back.', personOut:'{name} is off again.',
    facesNote:'The face changes and your body gets its colour. Hair, body shape and clothes stay.', facesBodySkin:'The figure shows the body of {name} too. In the game the face changes and your body gets its colour.', facesBody:'The figure shows the body of {name} too. In the game only the face changes.',
    noTone:'Colour not on the figure: {list}', sameColours:'Its colours look the same on the figure. In the game they differ.',
    moreJason:'More on Jason: the alien, demons, ghosts, Mr. Mangrove and the merman', toJason:'Switch to Jason', mineRename:'Rename', mineRenameOk:'Save', mineNameLabel:'Name of this look', mineDefault:'Character Studio', cyLine:'You shared a look from another save. Put it on here?', cyPut:'Put it on', kpBack:'Your picks from before are still here ({n}).', kpPut:'Put them back', kpHide:'Hide this', kpUp:'These saves are on your PS5 now. Download them again before you change something.', worked:'Worked in my game', workedTip:'Your own mark, kept on this PC only. Set it when the look worked on your PS5.', saved:'Saved in My looks (on this PC only).', mineFull:'My looks is full ({n}). Delete one first, then keep this one. Nothing was lost.', mineStore:'This look could not be kept: there is no room left for the tool on this PC. Delete some looks first.', mineNone:'No saved looks yet. Press Keep in My looks.',
    use:'Use', del:'Delete', close:'Close', ideasHead:'Wild ideas', ideasNote:'A monster or an alien with clothes of a theme. Press one, then change what you like.',
    lookNoBad:'No ready-made look {n} for {who}. Try another number.', lookNoOk:'Look {n}: {name}.',
    putWarn:'Good to know',
    w_face:'Faces can fall off on the first load: in the game, load the save twice before you save.', w_legs:'No trousers, shorts or skirt: the game may put the own ones on.',
    w_top:'No top: the game may put the own one on.',
    w_costume:'Costume pieces of other characters may not show in the game.', w_body:'Nobody has tried a body of its own without clothes yet: the game may put a top and shorts on.', w_trial:'Nobody has tried this exact look in the game yet. Keep your original save.',
    putFace:'the look of {name}', putDress:'with their clothes', putHair:'the hair', putTat:'tattoos changed: {n}', putParts:'parts of other characters: {n}', putOutfit:'the clothes (outfit place {k})',
    ok:'Done. In your changes now: {list}. Press {button}, then upload.', okWear:'In the game: open the wardrobe, Outfits, and wear “Outfit” (place {k}).',
    nothing:'Pick a piece first.', same:'Nothing new: this look is in your changes already.', full:'All outfit places of {who} are taken. Empty one in Outfits, then try again.',
    checkNo:'The clothes can’t be saved like this: {why}', wait:'Please wait until the save is ready.', faceNo:'This face can’t be put on now: it may be on already. See Character Swap.',
    oeNo:'The outfits of {who} can’t be read in this save.', partsNo:'The parts of other characters could not be read.',
    helpHead:'How it works', help1:'Pick Lucia or Jason. Choose a slot on the left, then a part in the middle: the figure wears it at once.',
    help2:'Change a part’s style and colour in Your look. Lock what you like: Surprise me and Clear leave it on.',
    help3:'Characters changes the face, hair and body together, Faces & heads only the face. The boxes by the figure show what is worn: press one to change it, the × takes it off, a right click has its code, its colours and Lock.',
    help4:'Everything you pick is in your changes at once. When you are done, press Send to PS5 and upload. Load the save twice in the game.',
      stIdle:'Pick something. It goes into your changes at once.', stWait:'Adding it to your changes…', stOk:'It is all in your changes.', stPart:'In your changes, but not this: {list}.', stOnly:'Here the clothes can only be saved as an outfit. Press “{button}”.',
    help5:'Everything here is a Trial: keep a backup of your save.',
    // 2.1.4 (the owner's screenshot: two tops ticked at once): one piece a wardrobe place; two tops stay together only at two places
    samePlace:'{name} took the place of {list}: they go in the same place, and the game wears one of them.',
    placeUnknown:'The place of {name} is not known, so nothing else came off. The game may show only one piece at one place.',
    putSame:'Left out: {list} (the same place as a piece picked later).',
    putTatL:'tattoos: {list}',
    putPartsL:'parts of others: {list}',
    andMore:'and {n} more',
    costumeNone:'No costume pieces here. Pick another place, or turn off Costume pieces.',
    pierceMost:'{name} took the place of {list}: the game wears {n} piercings at most.',
    pierceFull:'The game wears {n} piercings at most. Take one off first.',
    // the Wild ideas' themes, after the look's name (2026-12-22: were THEME_WORD, English only)
    th_formal:'in a suit', th_heist:'commando', th_western:'cowboy', th_beach:'at the beach', th_biker:'biker', th_gym:'at the gym', th_winter:'in winter gear'};
  const fill = (s, o) => String(s ?? '').replace(/\{(\w+)\}/g, (m, k)=>k in o ? String(o[k]) : m);
  // 2026-12-22 WORDS: the page's language, from the host of the last call (w() has no host); its words in ui/look-builder.locales.js, English behind
  let LANG = 'en';
  const here = h => { const l = h?.lang?.(); if (typeof l === 'string' && l) LANG = l; return h; };
  const w = (k, o) => fill(window.LookBuilderWords?.[LANG]?.[k] ?? EN[k] ?? k, o || {});
  // Wild ideas: a monster or an alien that keeps the player's clothes, with a theme of the Fitting room's collections; the
  // monsters with clothes of their own come dressed
  const IDEAS = [['alien', 'formal'], ['alien', 'heist'], ['alien', 'western'], ['alien', 'beach'], ['demon_boss', 'formal'], ['demon_boss', 'biker'],
    ['demon_slow', 'gym'], ['demon_exploder', 'winter'], ['beelzebub', ''], ['the_destroyer', ''], ['merman', ''], ['mister_mangrove', ''], ['ghost', ''],
    ['kyle_monster', ''], ['firewitch', ''], ['swamp_witch', ''], ['demon_fast', ''], ['farm_monster', '']];
  const CAMS = ['full', 'face', 'top', 'legs', 'feet', 'back'];
  const HAIR_PARTS = [['hair', 'style', 'colour'], ['beard', 'beard', 'beardColour'], ['brows', 'brows', ''], ['lashes', 'lashes', '']];   // slot, barber kind, its colour kind
  const SET_KINDS = ['tattoos', 'skin', 'nails'];   // (2026-12-23 COSFIG: Lucia's long nails of other characters, one at a time)
  const TAT_VIEW = {head:'face', torso:'top', back:'back', larm:'top', rarm:'top', lleg:'legs', rleg:'legs', legs:'legs'};   // the body parts of a tattoo, each with its camera
  const VIEW = {face:'face', hair:'face', beard:'face', brows:'face', lashes:'face', tattoos:'top', skin:'face', monster:'full', hats:'face', masks:'face', glasses:'face',
    tops:'top', jackets:'top', full:'full', bottoms:'legs', shoes:'feet', gloves:'top', jewellery:'top', gear:'full', under:'full'};
  // 2026-12-22 Character Studio: the rail in seven groups, from the head down (Head; Body; Jewellery and hands; Gear and bags; Tattoos and
  // skin; Other characters' clothes; Monsters and animals)
  const SEC_OF = {hats:'head', masks:'head', glasses:'head', tops:'body', jackets:'body', full:'body', bottoms:'body', shoes:'body', gloves:'hands', jewellery:'hands', gear:'gear', under:'body'};   // (2026-12-24 under: bras, bikinis, swimsuits, underwear, clothes like the others)
  const SECTIONS = ['head', 'body', 'hands', 'gear', 'skin', 'npc', 'bodies'];
  const SUB_ICON = {hair:'hair', beard:'beard', brows:'brow', lashes:'lash', hats:'cap', masks:'mask', glasses:'glasses', jackets:'jacket', dresses:'onepiece', jumpsuits:'onepiece', shoes:'shoe', gloves:'glove', ears:'headphones', jewellery:'gem', gear:'shield',
    tops:'shirt', full:'onepiece', bottoms:'trousers', neck:'gem', earrings:'earring', earbuds:'headphones', watches:'watch', bracelets:'clock', wrist:'clock', rings:'ring', bags:'bag', armour:'shield', tattoos:'ink', skin:'user', bras:'shirt', swim:'onepiece', under:'trousers'};   // (2026-12-22)
  const slotIcon = s => s.key === 'brows' || s.key === 'lashes' ? 'brow' : s.kind === 'ani' ? 'sparkle' : s.kind === 'look' ? (s.key === 'monster' ? 'sparkle' : 'user') : s.kind === 'cos' ? COS_ICON[s.ck] : s.kind === 'tone' ? 'palette' : s.kind === 'eyes' ? 'eye' : s.kind === 'tat' ? 'ink'
    : SUB_ICON[s.kind === 'wear' ? s.key.split(':')[2] || s.cat : s.key] || SUB_ICON[s.cat] || SEC_ICON[s.sec] || 'hanger';
  const ico = (h, name) => window.LookWear?.icon ? window.LookWear.icon(h, name) : h.icon(name);   // (2026-12-22: the boxes' own icons too)
  const SEC_ICON = {head:'user', body:'shirt', hands:'gem', gear:'bag', skin:'ink', npc:'users', bodies:'paw'};
  // 2.1.3 npc: face 'npc' (Build from IDs). 2.2.0 off: the pieces worn now (or with the look) that are taken off; bare: only the picks stay on
  const blank = () => ({face:'', dressed:false, hair:{}, parts:{}, sets:{tattoos:[], skin:[], nails:[]}, ink:{add:[], off:[]}, wear:[], npc:null, off:[], bare:false, eyes:'', cos:{on:[], off:[]}, ani:[], skin:null, raw:[]});   // (2026-12-23 raw: Custom Build's pieces "Not checked yet" [[id, state, name, place, model]]: shown, never written)   // (2026-12-22 eyes, cos, animals; 2026-12-23 skin: Match body to face: true | false | null as it is)
  const S = {n:0, slot:'hair', q:'', filt:'all', more:0, look:[blank(), blank()], locks:[new Set(), new Set()], hist:[[], []], redo:[[], []], put:[{}, {}],
    wear:[null, null], lp:null, lpWait:null, msg:null, busy:false, pop:'', h:null, st:null, el3d:null, failed3d:false, key3d:'', spin:false, cam:'full', board:null, card:'',
    root:null, scroll:false, npc:[null, null], npcAsk:[false, false], favs:null, mine:null, nonstop:0, thumbs:new Map(), t3busy:false, lookNo:'', miss3d:[], away3d:[], late3d:false, missInk:[], keyInk:'', names:new Map(), costume:false,
    untoned:[], ids:{text:'', busy:false, res:null, error:'', name:'', n:0, anyway:{}, eyes:null, how:{}}, npcs:null, npcCode:'', npcMsg:null, npcShow:0,   // 2.1.3 Build from IDs, My NPCs (2.1.17 eyes: the eye kit picked under Eyes; how: its How to opened)
    way:'now', gear:'', cards:new Map(), extra:[new Map(), new Map()], stop:null, made:null, back:null,   // 2.2.0 how the clothes go in, the box that is open, the looks' clothes read, pieces another page handed over, the piece the engine refused, the share code copied last {id, code}, what the one click's Undo brings back (takePerson)
    ren:null, renText:'', minePics:null, kept:undefined,   // 2026-12-23 My looks: the one renamed now, its name so far
    tones:null,   // the hair colours folded (false) or open (true); null: open while the hair is chosen
    folds:null, foldAt:'', foldQ:{q:'', m:{}},
    cos:null, cosWait:null, cosPut:[null, null], sub:'', ani:null, aniWait:null, aniPut:[null, null],
    due:[false, false], dueT:0, run:null, trouble:['', ''], cosGo:null, aniGo:null, good:false};   // 2026-12-23 every pick counts at once: what is not in the changes yet, its timer, the hand-over at work, what went wrong
      // 2026-12-22 the shops' cosmetics read, what Apply handed to Prepare, the kind filter of a slot   // 2.1.11 the rail's fold-outs: kept open/closed (this session), the slot last opened for, a search's own
  function reset() {
    stopNonstop(); S.look = [blank(), blank()]; S.locks = [new Set(), new Set()]; S.hist = [[], []]; S.redo = [[], []]; S.put = [{}, {}];
    S.wear = [null, null]; S.lp = null; S.lpWait = null; S.msg = null; S.busy = false; S.pop = ''; S.q = ''; S.more = 0; S.lookNo = ''; S.costume = false; S.qIn = ''; S.unseen = null;
    S.ids = {...S.ids, busy:false, res:null, error:''}; S.npcMsg = null; S.gear = ''; S.extra = [new Map(), new Map()]; S.stop = null; S.made = null; S.back = null;
    S.cos = null; S.cosWait = null; S.cosPut = [null, null]; S.sub = ''; S.ani = null; S.aniWait = null; S.aniPut = [null, null];   // 2026-12-22
    clearTimeout(S.dueT); S.dueT = 0; S.due = [false, false]; S.trouble = ['', ''];   // 2026-12-23 (a hand-over at work sees that S.put is another one, and ends)
    S.camLock = true; bodyView(false);   // 2026-12-24 (the owner: "always on body and lock ... when he starts"): another save starts on Body, the view locked
    window.NpcWardrobe?.game?.reset?.();   // 2026-12-24 HOOK: the game's own outfits picked for that save go too
  }
  // 2026-12-24 another person (fresh) or another save: the Body view again; for another person the stage frames the new body itself (S.fresh, see
  // holdStage) until the user moves the camera; the lock keeps what the user set in this visit
  function bodyView(fresh = true) { S.cam = 'full'; S.fresh = fresh; stopSpin(); try { S.st?.view?.('full', 'page'); } catch { /* the stage's own problem */ } }

  // ---- storage (this PC only) ------------------------------------------------------------------------------------------------
  const MISS_OFF = 'gse_lkb_miss_off';                          // the lines over the figure that were closed (stage())
  const store = {get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; /* full or off */ } }};
  const favs = () => S.favs || (S.favs = new Set((store.get(FAV, []) || []).filter(x=>typeof x === 'string').slice(-FAV_MOST)));
  const keepFavs = () => store.set(FAV, [...favs()].slice(-FAV_MOST));
  // 2.1.11 which sections of the rail are open, for this session (sessionStorage: gone when the editor closes)
  const folds = () => S.folds || (S.folds = (()=>{ try { const v = JSON.parse(window.sessionStorage?.getItem(FOLDS) || '{}') || {}; return Object.fromEntries(SECTIONS.filter(k=>typeof v[k] === 'boolean').map(k=>[k, v[k]])); } catch { return {}; } })());
  const keepFolds = () => { try { window.sessionStorage?.setItem(FOLDS, JSON.stringify(folds())); } catch { /* off */ } };
  // the code of a kept look (2026-12-23): what was kept with it, else (a look kept before) its clothes and its character
  const mineCode = x => { const X = window.XOCodes; if (!X) return ''; const v = x.share, L = x.look || {};
    return v ? X.make(x.who, v.kits || [], {name:x.name, look:v.look || '', parts:v.parts || [], npc:v.npc || null}) || X.make(x.who, v.kits || [], {name:x.name, look:v.look || ''})
      : X.make(x.who, (L.wear || []).filter(k=>Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1])).slice(0, 24), {name:x.name, look:typeof L.face === 'string' && L.face !== 'npc' ? L.face : ''}); };
  // 2026-12-23 a small still picture of each kept look, made once when it is kept: the one live figure (dressed: only when nothing is bare, or the
  // grey vest and shorts are really drawn there), 96 x 128, as a small webp in the page's own store (on this PC), at most MINE_MOST
  const minePics = () => S.minePics || (S.minePics = Object.fromEntries(Object.entries(store.get(MINE_PICS, {}) || {}).filter(([k, v])=>/^\d{1,16}$/.test(k) && PIC_DATA.test(String(v)))));
  const PIC_DATA = /^data:image\/(?:webp|png);base64,[A-Za-z0-9+/]+=*$/;
  const minePicArt = at => { const v = minePics()[at]; return v && PIC_DATA.test(v) ? `<span class="lkb-minepic" aria-hidden="true"><svg viewBox="0 0 96 128" style="width:100%;height:100%;display:block"><image href="${v}" width="96" height="128"/></svg></span>` : ''; };
  function dressedNow() {
    try { const g = S.st?.stage, b = g?.bare || {}, I = g?.v?.base?.root?.userData?.s3dStandIn, on = k => !!I && Array.isArray(I[k]) && I[k].some(m=>m.visible);
      return !!g && (!b.chest || on('chest')) && (!b.hips || on('hips')); } catch { return false; }
  }
  async function minePic(h, n, at) {
    if (S.n !== n || !use3d(h) || !S.st?.photo || !dressedNow() || typeof document === 'undefined') return;
    try {
      // 2026-12-23 the whole figure, not the face the camera is on, and nothing the user sees moves (Lock view): the stage draws the photo in the moment
      // it is asked for one (stage3d.js photo), so the camera stands at the full view for that moment only
      const g = S.st.stage; for (let k = 0; k < 100 && (g?.mute || g?.basing); k++) await new Promise(r=>setTimeout(r, 100));
      const v = g?.v, to = v?.home && typeof g.viewPose === 'function' ? g.viewPose('full') : null, put = (t, p) => { v.controls.target.copy(t); v.camera.position.copy(p); v.controls.update(); }, at0 = to && [v.controls.target.clone(), v.camera.position.clone()]; let got;
      try { if (to) put(to.target, to.position); got = S.st.photo({w:96, h:128}); } finally { if (to) { put(...at0); g.draw(); } }
      const blob = await got; if (!blob || !dressedNow()) return;
      const bmp = await createImageBitmap(blob), c = document.createElement('canvas'); c.width = 96; c.height = 128; c.getContext('2d').drawImage(bmp, 0, 0, 96, 128); bmp.close?.();
      let url = c.toDataURL('image/webp', 0.72); if (!PIC_DATA.test(url)) url = c.toDataURL('image/png');
      if (!PIC_DATA.test(url) || url.length > 40000 || !mine().some(x=>x.at === at)) return;
      const keep = new Set(mine().map(x=>String(x.at))), P = Object.fromEntries(Object.entries({...minePics(), [at]:url}).filter(([k])=>keep.has(k)));
      S.minePics = P; store.set(MINE_PICS, P); if (S.pop === 'mine' && onPage(h)) paint(h);
    } catch { /* no picture: the card is fine without */ }
  }
  // ... and the mark "Worked in my game" of a pasted look (any-piece.js; kept by its code on this PC, never in a save, never sent)
  const worked = (code, set) => { const k = String(code || '').toUpperCase(); if (!/^XO[12]-[LJ]-[0-9A-Z-]{3,2100}$/.test(k)) return false; const all = store.get(WORKED, {}) || {};
    if (set === true || set === false) { if (set) all[k] = 1; else delete all[k]; const keys = Object.keys(all); store.set(WORKED, Object.fromEntries(keys.slice(-200).map(x=>[x, 1]))); }
    return !!all[k]; };
  // ---- 2026-12-23 KEEP-1 (a player: "You uploaded these saves. Download them again before you change them" ... and after the download his 44 picks
  // were gone; the owner: nobody loses his work). Before the picks go (app.js resetBasket: a new download, another save, an Upload taken back),
  // the picks of both characters are kept on this PC (only what was picked, as the whole-look code holds it: clothes, the character, hair and
  // its colours, eyes, other characters' parts, tattoos put on, shop items put on, body sliders moved, an NPC from IDs); only the newest.
  // Taken off things (a tattoo or a piece taken off) are not kept: a code has no "off". A line at the top says it while some of them are not on;
  // Put them back puts them on as a pasted look (takeSet: what this save can't take is named, the rest goes on, Undo as for every pick)
  function pickSpec(h, n) {
    const L = S.look[n], parts = [], ok = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]);
    const kits = (L.wear || []).filter(ok).slice(0, 24).map(k=>[k[0], k[1]]);
    for (const [slot, kind, tone] of HAIR_PARTS) { const c = L.hair?.[slot];
      if (c?.src === 'bb' && HEX8.test(c.id || '')) parts.push({how:'bb', kind, id:c.id}); else if (c?.src === 'lp' && typeof c.id === 'string') parts.push({how:'lp', kind:slot, id:c.id});
      if (tone && HEX8.test(L.hair?.[tone] || '')) parts.push({how:'bb', kind:tone, id:L.hair[tone]}); }
    if (L.eyes && L.eyes !== 'own' && typeof L.eyes === 'string') parts.push({how:'lp', kind:'eyes', id:L.eyes});
    for (const k of SET_KINDS) for (const id of L.sets?.[k] || []) if (typeof id === 'string') parts.push({how:'lp', kind:k, id});
    for (const id of L.ink?.add || []) if (HEX8.test(id)) parts.push({how:'ink', id});
    for (const id of L.cos?.on || []) if (HEX8.test(id)) parts.push({how:'cos', id});
    let shape = null; try { const p = h.ch?.()?.body?.snap?.(n)?.picks || {}, kk = Object.entries(p).filter(([, k])=>HEX8.test(k || '')); if (kk.length) shape = Object.fromEntries(kk); } catch { /* no body here */ }
    const face = L.face && L.face !== 'npc' ? L.face : '', npc = L.face === 'npc' && L.npc ? {face:L.npc.face, hair:L.npc.hair, body:L.npc.body, outfit:L.npc.outfit, dressed:!!L.dressed, name:L.npc.name || ''} : null;
    if ((face || npc) && skinOf(h, n)?.on) parts.push({how:'skin'});   // 2026-12-23 Match body to face
    if (L.skinKits) kits.push(...[L.skinKits.torso, L.skinKits.legs].filter(ok));   // (2026-12-24 the very arms and legs of a person of the list)
    { const l = face ? lookOf(h, n, face) : null, keep = l ? takeOf(h, n, l, true) : null, has = l ? window.NpcParts?.has?.(l) || [] : [];   // Take from this NPC
      const gone = keep ? WITHOUT.filter(p=>has.includes(p) && !keep.includes(p)) : []; if (gone.length && gone.length < WITHOUT.length) parts.push(...gone.map(id=>({how:'without', id}))); }
    const count = kits.length + parts.length + (shape ? 1 : 0) + (face ? 1 : 0) + (npc ? 1 : 0);
    if (!count) return null;
    const code = window.XOCodes?.make(n, kits, {look:face, parts:[...parts.filter(x=>x.how !== 'lp' || x.id.startsWith('lj'[n] + '-')), ...(shape ? [{how:'body', kits:Object.values(shape), whole:false}] : [])], npc}) || '';
    return {n, kits, parts, shape, face, npc, count, code};
  }
  function keepPicks(h) {
    try { const sides = [0, 1].map(n=>pickSpec(h, n)).filter(Boolean); if (!sides.length) return false;
      S.kept = {at:Date.now(), slot:String(h.selected?.() || ''), sides}; store.set(KEPT, S.kept); return true; } catch { return false; }
  }
  const kept = () => { if (S.kept === undefined) { const v = store.get(KEPT, null); S.kept = v && Array.isArray(v.sides) && v.sides.length ? v : null; } return S.kept; };
  // how many of them are not on now (data still read: counted as not on); 0: nothing to put back (the save has them, e.g. after the Upload)
  // draft: what is picked again already counts as on too (seen live 2026-12-23: Undo all, the shared code pasted back, and the line still asked)
  function keptLeft(h, v, draft = false) {
    const P = draft ? pickSpec(h, v.n) : null, key = x => [x.how, x.kind || '', x.id || ''].join(':'), D = new Set((P?.parts || []).map(key)), DK = new Map(P?.kits || []);
    const n = v.n, b = barber(h), now = new Map((worn(h, n).all || []).map(x=>[x.id, x.state])), lpOn = new Set(((lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n])?.on || []).map(x=>x.id));
    const tats = new Map(tatList(h, n).map(x=>[x.o.id, x])), saved = (() => { try { return h.ch?.()?.body?.saved?.(n) || {}; } catch { return {}; } })();
    let k = v.kits.filter(([id, st])=>now.get(id) !== st && DK.get(id) !== st).length + (v.npc && !h.npcOn?.(n, v.npc) && JSON.stringify(P?.npc) !== JSON.stringify(v.npc) ? 1 : 0) + (v.face && h.lookNow?.(n) !== v.face && P?.face !== v.face ? 1 : 0);
    { const gone = v.parts.filter(x=>x.how === 'without').map(x=>x.id), t = h.took?.(n);   // (Take from this NPC: 0 when the save has exactly these parts of the person)
      if (v.face && gone.length && !(P?.face === v.face && WITHOUT.every(p=>gone.includes(p) === D.has('without::' + p))) && !(t && t.look === v.face && WITHOUT.every(p=>gone.includes(p) !== (t.parts || []).includes(p)))) k++; }
    for (const x of v.parts.filter(y=>y.how !== 'without' && !D.has(key(y)))) k += x.how === 'bb' ? (bbNow(b, n, x.kind) === x.id ? 0 : 1) : x.how === 'lp' ? (lpOn.has(x.id) ? 0 : 1) : x.how === 'ink' ? (tats.get(x.id)?.worn ? 0 : 1) : x.how === 'cos' ? (cosWorn(h, n, x.id) ? 0 : 1) : x.how === 'skin' ? (h.ch?.()?.skin?.(n, '', null)?.on ? 0 : 1) : 1;
    if (v.shape && Object.entries(v.shape).some(([s, kit])=>saved[s] !== kit && P?.shape?.[s] !== kit)) k++;
    return k;
  }
  // 2026-12-23 (players: "copy outfits out of someone else's save"): a look shared while a save FILE is open (My saves > Open a save file, a
  // friend's) is kept on this PC; back in a save of his own the top line offers it: Put it on = the code goes into the paste tip (its card,
  // one button), x forgets it. Nothing is ever read from the other save here: only the code that was shared
  function carryKeep(h, v) {
    if (h.selected?.() !== 'LIBRARY' || !window.XOCodes) return;
    const code = window.XOCodes.make(v.who, v.pieces.map(p=>[p.id, p.state]), {look:v.look?.id || '', parts:(v.parts || []).map(({how, kind, id, kits, whole})=>({how, kind, id, ...(how === 'body' ? {kits, whole} : {})})), npc:v.npc || null})
      || window.XOCodes.make(v.who, v.pieces.map(p=>[p.id, p.state]), {look:v.look?.id || ''});
    if (code) store.set(CARRY, {code, who:v.who, at:Date.now()});
  }
  function carryLine(h) {
    const c = store.get(CARRY, null), e = h.esc;
    if (!c || typeof c.code !== 'string' || !/^XO[12]-[LJ]-/.test(c.code) || !h.selected?.() || h.selected() === 'LIBRARY') return '';
    return `<div class="lkb-warn lkb-carry" id="lkb-carry"><p role="status">${h.icon('share')}<span>${e(w('cyLine'))}</span></p><button type="button" class="lkb-btn small" id="lkb-carry-go" data-action="lkbCarry"${h.blocked() || !h.tipPaste ? ' disabled' : ''}>${e(w('cyPut'))}</button>`
      + `<button type="button" class="lkb-btn small lkb-round" id="lkb-carry-x" data-action="lkbCarryNo" aria-label="${e(w('kpHide'))}" title="${e(w('kpHide'))}">×</button></div>`;
  }
  function keptLine(h) {
    // 2026-12-23 HOOKS (EDITAGAIN): sa: the save that went up opens again without a download
    const e = h.esc, sa = h.upOld?.() && h.sentAgain?.() || null, up = h.upOld?.() ? `<div class="lkb-warn lkb-keptup" id="lkb-up"><p role="status">${h.icon('alert')}<span>${e(sa ? sa.text : w('kpUp'))}</span></p><button type="button" class="lkb-btn small" id="lkb-up-get" ${sa ? `data-action="${e(sa.action)}" data-id="${e(sa.data.id)}" data-ver="${e(sa.data.ver)}"` : 'data-action="cmDownload" data-to="edit"'}${h.blocked() ? ' disabled' : ''}>${e(sa ? sa.label : h.t('ssDownload'))}</button></div>` : '';
    const K = h.selected?.() ? kept() : null; if (!K) return up;
    const n0 = K.sides.reduce((a, v)=>a + keptLeft(h, v), 0);
    // 2026-12-23 (whole rounds played live): once the save itself has them, a swap picked later must not count them as missing again: the number only goes down
    S.keptMin = {at:K.at, n:S.keptMin?.at === K.at ? Math.min(S.keptMin.n, n0) : n0}; const n = Math.min(S.keptMin.n, K.sides.reduce((a, v)=>a + keptLeft(h, v, true), 0));
    // ... nor after the page is opened anew: all of them are in the save and nothing is picked: forgotten (what is taken off later was meant)
    if (!n0 && !K.sides.some(v=>pickSpec(h, v.n)) && !h.ch?.()?.pick?.(0) && !h.ch?.()?.pick?.(1)) { store.set(KEPT, null); S.kept = null; }
    if (!n) return up;
    return up + `<div class="lkb-warn lkb-kept" id="lkb-kept"><p role="status">${h.icon('undo')}<span>${e(w('kpBack', {n}))}</span></p><button type="button" class="lkb-btn small" id="lkb-kept-go" data-action="lkbKeptBack"${h.blocked() || h.upOld?.() ? ' disabled' : ''}>${e(w('kpPut'))}</button>`
      + `<button type="button" class="lkb-btn small lkb-round" id="lkb-kept-x" data-action="lkbKeptNo" aria-label="${e(w('kpHide'))}" title="${e(w('kpHide'))}">×</button></div>`;
  }
  const BB_PART = {style:'hair', colour:'colour', beard:'beard', beardColour:'beardColour', brows:'brows', lashes:'lashes'};
  async function keptBack(h) {
    const K = kept(); if (!K || h.blocked()) return;
    let last = null;
    for (const v of [...K.sides].sort((a, b)=>(a.n === S.n) - (b.n === S.n))) {       // (the one open now last: its words stay)
      const rows = v.parts.filter(x=>x.how !== 'skin' && x.how !== 'without').map(x=>x.how === 'bb' ? {kind:BB_PART[x.kind] || x.kind, who:v.n, how:'bb', id:x.id, name:''} : x.how === 'ink' ? {kind:'tattoo', who:v.n, how:'ink', id:x.id, name:''}
        : x.how === 'cos' ? {kind:cosById(h, v.n, x.id)?.kind || 'teeth', who:v.n, how:'cos', id:x.id, name:cosName(h, cosById(h, v.n, x.id))} : {kind:x.kind, who:v.n, how:'lp', id:x.id, name:''});
      if (v.shape) rows.push({kind:'sliders', who:v.n, how:'body', id:'', name:'', shape:{...v.shape}, whole:false, n:Object.keys(v.shape).length});
      last = await take(h, v.n, 'set', {list:v.kits.map(([id, state])=>({id, state, name:''})), left:[], ids:v.kits.map(k=>k[0]), look:v.face, name:'', parts:rows, npc:v.npc, skin:v.parts.some(x=>x.how === 'skin'), without:v.parts.filter(x=>x.how === 'without').map(x=>x.id)});
    }
    if (last?.ok) { store.set(KEPT, null); S.kept = null; }
    if (onPage(h)) paint(h);
  }
  const mine = () => S.mine || (S.mine = (store.get(MINE, []) || []).filter(x=>x && (x.who === 0 || x.who === 1) && x.look && typeof x.name === 'string').slice(0, MINE_MOST));

  // ---- the data ---------------------------------------------------------------------------------------------------------------
  const OC = () => window.OutfitCatalog || null;
  const onPage = h => !!h.find?.('#lkb-app');
  const paint = h => { if (!h.paint?.()) h.render(); };
  const arrived = h => { if (h.soon) h.soon(); else paint(h); };   // 2026-12-27 SMOOTH: a list came from the engine: drawn with the others that come in the same moment (app.js drawSoon)
  // clothes: the Fitting room's answer for one character, opened by its catalogue (colours, collections, Surprise me)
  function wearData(h, n) {
    const x = S.wear[n], sel = h.selected();
    if (x && x.for === sel) return x;
    const me = S.wear[n] = {for:sel, loading:true, d:null, C:null, error:''};
    me.wait = (async ()=>{
      await null;
      try {
        const d = h.MOCK ? h.demo(n) : await h.request('outfit_studio', {slot:sel, who:n});
        if (S.wear[n] !== me) return;
        for (const t of d?.tiles || []) if (t.pic) for (const v of t.v) v.pic = t.pic;
        me.d = withNpc(d); me.C = withParts(OC()?.open(me.d, {}) || null); me.loading = false;
        LWR()?.seats?.(me.d?.wear?.seats); window.NpcData?.parts?.(h);   // 2026-12-24 (what goes together, as the engine has it; the big list, once)
      } catch (e) { if (S.wear[n] !== me) return; me.loading = false; me.error = String(e?.detail || e?.code || e); }
      if (onPage(h)) arrived(h);
    })();
    return me;
  }
  const C = (h, n) => wearData(h, n).C;
  // the way a piece goes on (e: its tile and colour): the asked one where this save (a shop's piece) or its drawing data (an NPC's) has it
  const wayIn = (h, n, e, st) => ((e.v.npcw ? e.v.ways : S.wear[n]?.d?.ways?.[e.v.id]) || []).includes(st) || (HEX8.test(st || '') && listAt(h, e.v.id, st, true)?.v.state === st) ? st : e.v.state;
  // 2026-12-24 THE CORE OF CUSTOM BUILD (Trial; the owner: "I want all the pieces to work", "easily remove, put, change"): every code of the big list
  // (ui/npc-data.js) is a piece like those of the shops. A shop's piece that goes in and shows keeps its own tile; one that would not show, and one no
  // shop has, is its card in the list: one tile a card, its codes the tile's. So the draft, the figure, the rows and the save's changes know them all
  // (what goes in place of what: ui/look-wear.js hits; whole bodies, animals, the older hair picks: ui/part-wear.js)
  const listNow = () => { const D = window.NpcData; return D?._state?.got?.get('parts|' + D.adult()) || null; };
  const listAt = (h, id, state, known) => { const P = listNow(); if (P) return P.at(id, state) || null; if (!known) window.NpcData?.parts?.(h || S.h); return null; };   // (known: the shop knows it: no reason to ask for the list)
  const listWait = async h => { if (!listNow() && !window.NpcData?.parts?.(h)) await window.NpcData?._state?.wait?.get('parts|' + window.NpcData.adult()); return listNow(); };
  const SLOT_CAT = {'31ef8d0c':'masks', 'a037e99f':'hats', '54c8d2be':'hats', '671df70d':'glasses', '7b3af719':'bottoms', '69705384':'bottoms', '85fc2386':'shoes', '75eb6957':'under', '3edc3c10':'under', '2d09b655':'under',
    '74b680fb':'under', '025dd593':'tops', 'f3c4b861':'tops', '022bd537':'jackets', '106d71ba':'jackets', '1023711e':'full', 'f5da1b9e':'gloves'};
  function withParts(X) {
    if (!X) return null;
    const own = X.map; let P = null, tiles = new Map(), mine = new Map();
    const tile = c => {
      let t = tiles.get(c); if (t) return t;
      const at = c.version(c.start), seen = new Set(), v = [];
      for (const x of c.codes) { if (seen.has(x.id)) continue; seen.add(x.id); const st = x.id === at.id ? at.state : x.state; v.push({id:x.id, state:st, tone:'', npcw:true, trial:true, ways:[st], item3d:x.id, pic:'', o:'no', os:st, list:true}); }
      t = {k:'x:' + c.i, name:window.NpcData.text?.(c) || c.label, slot:c.slot || null, cat:c.ink ? 'ink' : SLOT_CAT[c.slot] || 'gear', sub:'', npcw:true, card:c, v}; tiles.set(c, t); return t;
    };
    const get = id => {
      const x = own.get(id); if (x && plainV(x.v)) return x;
      const L = listNow(); if (L !== P) { P = L; tiles = new Map(); mine = new Map(); }
      if (!P) return x;
      if (mine.has(id)) return mine.get(id);
      const c = P.byCode.get(id); let r = x;
      if (c && x) { const {why, allow, ...v} = x.v, g = P.at(id, x.v.state); r = {t:x.t, v:{...v, npcw:true, trial:true, state:g.v.state, ways:[g.v.state], o:allow ? 'allow' : 'no', os:x.v.state, list:true}}; }
      else if (c) { const t = tile(c); r = {t, v:t.v.find(v=>v.id === id)}; }
      mine.set(id, r); return r;
    };
    return Object.freeze({...X, map:Object.freeze({get, has:id=>!!get(id), get size() { return own.size; }, keys:()=>own.keys(), values:()=>own.values(), entries:()=>own.entries(), [Symbol.iterator]:()=>own.entries()})});      // (gone through: the shops' own; the list's are asked for one by one)
  }
  // the animal a model is of ('' = none): crm_dog_boxer_m_00_body_00 -> dog_boxer
  const animalOf = m => { const x = /^cr[a-z]_(?:(.+?)_[mf]_|(.+?)_\d|(.+))/.exec(String(m || '')); return x ? x[1] || x[2] || x[3] : ''; };
  // a piece as the rule of what goes together sees it (ui/look-wear.js): its wardrobe slot, its place in the game's own list (place: the engine's word for
  // a piece the list has not), whose animal piece it is, whether it is a whole one, and whether this whole body comes with its own head
  function seat(h, n, id, state, place = '') {
    const a = about(h, n, id, state), c = a.card, at = c?.cat || (HEX8.test(place) ? place : ''), an = animalOf(c?.model);
    return {id, state, slot:a.slot, lay:a.lay, place:at, animal:an, full:!!an && at === LWR()?.FULL, mate:!!c?.mate?.length, card:c, k:a.k};
  }
  const seatOf = s => ({...(s.place ? {place:s.place} : {}), ...(s.animal ? {animal:s.animal} : {}), ...(s.full ? {full:true} : {}), ...(s.mate ? {mate:true} : {})});   // (only what there is to say: a row of before stays as it was)
  // 2.2.0 NPC CLOTHES ON THE SHELF. The pieces only other characters wear that the game has the drawing data of (engine/npcwear.py; the
  // answer's 'npcw', a card a piece) stand with the shop's clothes: they show in the game with Wear it now. One that has a tile already
  // stays there, now as a piece that can show; one that was a costume piece ("may not show") moves to its card. v.o remembers what a saved
  // outfit can do with it: '' hold it, 'allow' only as a costume piece, 'no'; v.os the way of wearing the outfit editor writes
  function withNpc(d) {
    if (!Array.isArray(d?.npcw) || !d.npcw.length || !Array.isArray(d.tiles)) return d;
    const at = new Map(), cards = [];
    for (const t of d.tiles) for (const v of t.v) at.set(v.id, {t, v});
    const can = (v, x) => { const {why, allow, ...rest} = v; return {...rest, state:x.state, ways:x.ways, ...(x.slims ? {slims:true} : {}), npcw:true, trial:true, o:allow ? 'allow' : why ? 'no' : '', os:v.state}; };
    for (const c of d.npcw) {
      const vs = [];
      for (const v of c.v || []) {
        const x = at.get(v.id);
        if (!x) vs.push({...v, npcw:true, trial:true, o:'no', os:v.state});
        else if (!x.t.npc) { x.t.v[x.t.v.indexOf(x.v)] = can(x.v, v); x.t.by = [...new Set([...(x.t.by || []), ...(c.by || [])])]; }
        else { x.t.v = x.t.v.filter(y=>y !== x.v); vs.push({...can(x.v, v), pic:v.pic || x.v.pic || x.t.pic || ''}); }
      }
      if (vs.length) cards.push({...c, npcw:true, v:vs});
    }
    return {...d, tiles:[...d.tiles.filter(t=>t.v.length), ...cards]};
  }
  // the parlours' tattoos: the Body Editor's reading of them (ui/body-tattoos.js), with this draft in place of the basket's picks
  const inkShop = id => !!listNow()?.inks?.shop.has(id);   // (2026-12-24: the big list has this tattoo of the parlours too: its picture and its place on the skin)
  const inkHost = (h, n) => { const O = ownNow(h, n), T0 = O?.tattoos ? h.tats?.() : null;   // (2026-12-23 ONEFIG: the own tattoos that "Back to" gives)
    return {...h, tatSnap:()=>S.look[n].ink, placed:inkShop, ...(T0?.data?.characters ? {tats:()=>({...T0, data:{...T0.data, characters:{...T0.data.characters, [WHO_KEY[n]]:O.tattoos}}})} : {})}; };
  function tatList(h, n) {   // what the parlours sell this character, and what they wear besides
    const T = window.BodyTattoos; if (!T || !h.tats) return [];
    if (!h.tats()) h.loadTats();
    if (!T.ready(h)) return [];
    const who = h.tats().data.characters[WHO_KEY[n]]; if (!who || who.problem) return [];
    const worn = {...who.have, ...who.otherHave}, sold = h.tats().data.offer.filter(o=>o.who === WHO_KEY[n] && HEX8.test(o.id));
    return [...sold, ...Object.entries(who.otherHave || {}).filter(([id, x])=>x.worn && HEX8.test(id) && !sold.some(o=>o.id === id)).map(([id, x])=>({id, name:x.name}))]
      .map(o=>({o, zone:TAT_VIEW[o.zone] ? o.zone : listNow()?.inks?.zoneOf(o.id) || '', worn:!!worn[o.id]?.worn, fig:!!(TAT_VIEW[o.zone] && o.pic && o.credit) || inkShop(o.id), name:T.name(h, n, o.id)}));
  }
  // the draft's tattoos that still change something: put on and not worn, taken off and worn
  function tatPicks(h, n) {
    const m = new Map(tatList(h, n).map(x=>[x.o.id, x])), L = S.look[n].ink;
    return {add:L.add.filter(id=>m.has(id) && !m.get(id).worn), off:L.off.filter(id=>m.get(id)?.worn)};
  }
  // (2026-12-24: beside the parlours' tattoos the ones of the game's people that are on, engine/inks.py: ui/stage3d-inkmap.js knows where each one sits)
  const inkCards = (h, n) => { const P = listNow(); if (!P?.inks?.cards.length) return []; const out = []; for (const L of API.onNow(h, n).values()) for (const x of L) if (x.card?.ink) out.push({id:x.id, zone:x.card.ink.zone}); return out; };
  // 2026-12-25 (the owner: "It should show any tattoo I put with code. They have to show on the body"): the tattoos, skin marks and make-up that came as a part of
  // another person (look.sets: a pasted code, "Bones's tattoo: upper body"; or on in the save) go on the figure too, each drawing at its own place in the game
  // -> Map(drawing -> the part it belongs to). What the list has no drawing of comes back as missed (S.missInk) and is said by the name of its part
  function partInk(h, n) {
    const out = new Map(); if (wholeOf(h, n)) return out;
    const look = S.look[n], gone = new Set(partsGone(h, n)), on = (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n])?.on || [];
    const put = id => { const x = lpById(h, n, id); if (['tattoos', 'skin'].includes(x?.kind)) for (const k of x.kits || []) if (!out.has(k)) out.set(k, id); };
    for (const y of on) if (!gone.has(y?.id)) put(y?.id);
    for (const kind of ['tattoos', 'skin']) (look.sets?.[kind] || []).forEach(put);
    return out;
  }
  const partSeen = (h, n, x) => use3d(h) && !!listNow()?.inks?.cards.length && (x?.kits || []).some(k=>!S.missInk.includes(k));      // it is on the figure
  const inkArt = id => `<svg class="lkb-inkart" viewBox="0 0 160 160" aria-hidden="true"><image href="pic/j/${id}.webp" width="160" height="160"/></svg>`;
  const partPic = x => { const at = listNow()?.byCode, k = (x?.kits || []).find(k=>HEX8.test(k) && at?.get(k)?.ink?.pic); return k ? inkArt(k) : ''; };      // (its first drawing that has a picture)
  const figInk = (h, n) => { const seen = new Set(); return [...(window.BodyTattoos?.ink(inkHost(h, n), n) || []), ...inkCards(h, n), ...[...partInk(h, n).keys()].map(id=>({id, zone:''}))].filter(x=>!seen.has(x.id) && seen.add(x.id)); };
  const tatPic = (h, o) => o.pic && o.credit ? h.picBox('t', o) + `<span class="tt-credit">${h.esc(o.credit)}</span>` : inkShop(o.id) ? inkArt(h.esc(o.id)) : '';
  const tatLink = h => `<button type="button" class="tt-src" data-action="openCredit" data-kind="t" data-id="game8" title="${h.esc(h.t('ttG8Link'))}">Game8.co</button>`;   // (2026-12-24 the owner: "like very tiny names")
  const barber = h => { const b = h.barber?.(); if (!b && h.loadBarber) h.loadBarber(); return b; };
  // 2.2.0 with another face in the draft: nothing of the save's hair is on it (what that person has isn't in this read), the save's own
  // trouble with the hair doesn't count, and brows and lashes are there where the barber can change them (h.hairOver, app.js)
  const bbChar = (b, n) => { let c = (b?.data?.characters || []).find(c=>c.key === WHO_KEY[n]) || null; const f = S.look[n].face, O = !f && c ? ownNow(S.h, n) : null;
    if (O?.barber) c = {...c, current:O.barber};   // (2026-12-23 ONEFIG: the own hair that "Back to" gives)
    return !c || !f || !S.h?.hairOver || wholeOf(S.h, n) ? c : S.h.hairOver(n, f, S.look[n].npc) || c; };
  const bbOffer = (b, n, kind) => kind ? (b?.data?.offer?.[WHO_KEY[n]]?.[kind] || []).filter(o=>o && HEX8.test(o.id) && !ADULT.test(o.name || '')) : [];
  // what is worn now, as the barber's offer names it (2026-12-23 #26: the save holds the worn kit, ca49803a, and its shop beard, 673142a6
  // "Chevron Mustache"; only story stubble had the same id, so the Beard box said "Add something" and the figure drew its own full beard)
  // 2026-12-23 HOOK (ATONCE) YOUR HAIR BEFORE (engine/hair_before.py): the hair kept on this PC before a Prepare changed it, while it is not the one
  // worn (the engine leaves 'before' out then) and no other face is in the draft (it goes back only on the own look); one card, the whole hair
  const bbBefore = (h, n) => { const c = (barber(h)?.data?.characters || []).find(c=>c.key === WHO_KEY[n]); return c?.before?.current && !S.look[n].face && !wholeOf(h, n) ? c.before : null; };
  const bbNow = (b, n, kind) => { const c = bbChar(b, n)?.current?.[kind], id = c?.id || ''; if (!id) return '';
    const L = bbOffer(b, n, kind), shop = HEX8.test(c.shop || '') ? c.shop : ''; return (shop && L.find(o=>o.id === shop) || L.find(o=>o.id === id) || L.find(o=>o.wears === id))?.id || id; };
  // 2026-12-23 (seen live: "Only the face", the own hair on the figure and "+" in the Hair box): with a face picked bbNow names what stays the
  // own one (app.js bbOver; '' for what comes with the person), so the boxes and a share code hold it too
  const bbMine = (h, n) => !S.look[n].face || typeof h.hairOver === 'function';
  // a beard the figure cuts from the full one (stage3d-cosmetics.js SHAPES): its own 3D model is not its shape, so no picture is made of it
  const shaped = (kind, o) => kind === 'beard' && !!window.Stage3DCos?.beardSource?.(o?.id);
  // brows and lashes of the barber only change places: a save whose look has none can't get one (the engine refuses it)
  const hcWait = (h, n) => bbChar(barber(h), n)?.lookHair?.recolour === false && !S.look[n].hair.hair;
  const bbHas = (b, n, kind) => kind !== 'brows' && kind !== 'lashes' || !!bbChar(b, n)?.current?.[kind];
  // parts of other characters (engine/look_parts.py), read once through ui/look-parts.js
  function lpData(h) {
    const L = h.lp?.(); if (!L?.ensure) return null;
    if (S.lp && S.lp.for === h.selected()) return S.lp;
    if (!S.lpWait) {
      const sel = h.selected();
      S.lpWait = L.ensure(h.lpHost()).then(r=>{ S.lpWait = null; if (h.selected() !== sel) return; S.lp = {for:sel, d:r?.data || null, error:r?.error || ''}; if (onPage(h)) arrived(h); },
        ()=>{ S.lpWait = null; S.lp = {for:sel, d:null, error:'failed'}; if (onPage(h)) arrived(h); });
    }
    return null;
  }
  // 2026-12-27 SMOOTH: one list a kind, made once for the answer it comes from (and for the 18+ switch); it was sorted out anew for every single tattoo of the page
  const lpMade = new WeakMap();
  const lpOffer = (h, n, kind) => { const L = lpData(h)?.d?.offer?.[WHO_KEY[n]]; if (!L) return []; let M = lpMade.get(L); if (!M) lpMade.set(L, M = new Map()); const key = kind + (adultOn() ? '+' : '') + L.length;
    let got = M.get(key); if (!got) M.set(key, got = Object.freeze(L.filter(e=>e && e.kind === kind && typeof e.id === 'string' && Array.isArray(e.names) && !ADULT.test(e.names.join(' '))))); return got; };
  // 2026-12-23 SHELF (engine look_parts ONE BY ONE, tattoo_places.py): the tattoos and the make-up of others by what the game says they are
  // (e.what), from both kinds (the kind only says how a piece is written: Lucia's 'tattoos' are make-up, her tattoos are kind 'skin'). A set
  // of 2+ pieces also comes piece by piece (one kit each). l.sets[kind] stays as it was (saved looks and codes keep working)
  // 2026-12-23 (the lead, live: the first face was letters only, "JH"): inside each run of the same proof (seen, sure) the faces with a
  // picture come first, the letters-only ones after them; the runs keep their order, the counts stay
  const lookPic = (h, n, l) => !!lookFace(h, n, l).url;
  function lookOrder(h, n, L) {
    const out = []; let run = [], key = null;
    const flush = () => { out.push(...run.filter(l=>lookPic(h, n, l)), ...run.filter(l=>!lookPic(h, n, l))); run = []; };
    for (const l of L) { const k = `${l.seen || ''}|${l.sure ?? ''}`; if (k !== key) { flush(); key = k; } run.push(l); }
    flush(); return out;
  }
  const lpSort = e => e.what === 'tattoo' ? 'tattoo' : e.what === 'makeup' ? 'makeup' : 'mark';
  const lpInk = (h, n, what) => SET_KINDS.filter(k=>(k === 'nails') === (what === 'nails')).flatMap(k=>lpOffer(h, n, k)).filter(e=>Array.isArray(e.kits) && e.kits.length && (what === 'nails' || (what === 'makeup' ? lpSort(e) === 'makeup' : lpSort(e) !== 'makeup')));   // (COSFIG: long nails only in their own slot)
  const lpIndex = new WeakMap(), NO_SETS = Object.freeze([]);      // (2026-12-27 SMOOTH: the sets by their pieces, made once for a list; before, every card went through all of them)
  const lpSetsOf = (h, n, e) => { if (e.kits?.length !== 1) return NO_SETS; const L = lpOffer(h, n, e.kind); let M = lpIndex.get(L);
    if (!M) { lpIndex.set(L, M = new Map()); for (const x of L) if (x.kits?.length > 1) for (const k of new Set(x.kits)) if (M.has(k)) M.get(k).push(x); else M.set(k, [x]); }
    return M.get(e.kits[0]) || NO_SETS; };
  const lpSingles = (h, n, set) => (set.kits || []).map(k=>lpOffer(h, n, set.kind).find(x=>x.kits?.length === 1 && x.kits[0] === k)).filter(Boolean);
  const lpPicked = (l, e) => !!l.sets?.[e.kind]?.includes(e.id);
  const lpCover = (h, n, l, e) => lpSetsOf(h, n, e).find(x=>lpPicked(l, x)) || null;          // a single piece that is part of a picked set
  // 2026-12-23 BOXES: the worn parts of others that are taken off in the draft: long nails a polish took the place of (nailsOff), and what the x of a box
  // took off (partsOff: their tattoos, skin marks, make-up, long nails). Only what is on in the save counts
  const partsGone = (h, n, l = S.look[n]) => { const on = l.partsOff?.length ? lpWorn(h, n) : null;
    return [...new Set([...(l.nailsOff || []).filter(id=>lpById(h, n, id)?.kind === 'nails'), ...(l.partsOff || []).filter(id=>on.has(id) && lpById(h, n, id))])]; };
  const lpWorn = (h, n) => { const c = (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n]); return new Set([...(c?.on || []).map(x=>x?.id), ...(c?.also || [])].filter(Boolean)); };
  const lpZone = e => (e.zones || []).length && e.zones.every(z=>z === e.zones[0]) ? e.zones[0] : '';
  const lpPart = e => e.kits?.length === 1 && /^[a-z]+$/.test(e.parts?.[0] || '') ? e.parts[0] : '';
  const lpFind = (h, e) => [e.called || '', e.names.join(' '), window.LookParts?.partWord?.(h, e) || '', window.LookParts?.sortWord?.(h, e) || '', (e.zones || []).map(z=>h.t('ttZ' + z)).join(' ')].join(' ');
  const lpById = (h, n, id) => (lpData(h)?.d?.offer?.[WHO_KEY[n]] || []).find(e=>e.id === id) || null;
  // 2026-12-23 (#35, small-10: "Bianca Celestino +18" read like an adult mark): "… and 18 more" in words
  const andMore = (l, k) => l.slice(0, k).join(', ') + (l.length > k ? ' ' + w('andMore', {n:l.length - k}) : '');
  // 2026-12-23 (seen live under a ready outfit: "Piece 1aca4373, Piece 524db099 ..."): pieces nobody has a name for are counted, not read out
  const andBare = (h, l, k) => { const known = l.filter(x=>!/^(Piece )?[0-9a-f]{8}$/i.test(x)), bare = l.length - known.length;
    return !known.length ? h.t(bare === 1 ? 'ozPiece1' : 'ozPieces').replace('{n}', bare) : bare || known.length > k ? known.slice(0, k).join(', ') + ' ' + w('andMore', {n:bare + Math.max(0, known.length - k)}) : known.join(', '); };
  const lpName = e => !e ? '' : (SET_KINDS.includes(e.kind) || e.called) && S.h && window.LookParts?.title ? window.LookParts.title(S.h, e) : e.names.length > 1 ? andMore(e.names, 1) : e.names[0] || e.id;
  // Characters looks (faces, bodies, monsters), as the Characters page has them
  // 2026-12-23 HOOKS (SEARCH2, speed: a letter of the studio's search asked for this list hundreds of times, 5 ms): once a list of looks (read only)
  const LOOKS = new WeakMap();
  const looks = (h, n) => { const all = h.ch?.() ? h.chLooks?.() || [] : []; let m = LOOKS.get(all); if (!m) { m = []; if (typeof all === 'object') LOOKS.set(all, m); }
    const k = n + (adultOn() ? 2 : 0); return m[k] || (m[k] = all.filter(l=>l && l.inv === n && !ADULT.test(l.name || ''))); };
  const lookOf = (h, n, id) => id ? looks(h, n).find(l=>l.id === id) || null : null;
  // 2.2.0 the face picked is a whole character (Niko Bellic): the engine writes it as it is, so no hair or part of others goes over it
  const wholeOf = (h, n) => { const l = lookOf(h, n, S.look[n].face); return l?.whole ? l : null; };
  // ... and whose 3D hair the figure takes for a part of others (Stage3D setLook's hair): the one its colour is of, else the first of its
  // wearers with that part in their file; '' none, or the 3D files' list isn't here
  const partOf = (n, x) => x && HAIR_PARTS.some(([k])=>k === x.kind) ? [x.colourLook, ...(x.looks || [])].find(i=>i && window.Stage3D?.npcInfo?.(WHO_KEY[n], i)?.hair?.includes(x.kind)) || '' : '';
  // 2026-12-23 (seen live: Alex's hair on Jason, saved, loaded again: the figure had the own hair and the Hair box a "+"): the hair, beard, brows or
  // lashes of another person worn NOW, {x: the part, colour: 'its' or an own colour's}, null: none, or this draft changes it. The hair's reader names
  // the kit worn ({id, look: true}); what it doesn't read (Jason's brows) is in the parts' own list, where look: true is the piece of the person on now
  function lpHair(h, n, slot) {
    const look = S.look[n]; if (look.hair[slot] || look.hair.before === true || wholeOf(h, n)) return null;
    const c = bbChar(barber(h), n)?.current?.[HAIR_PARTS.find(x=>x[0] === slot)[1]], on = (lpData(h)?.d?.characters || []).find(x=>x.who === WHO_KEY[n])?.on || [];
    if (c?.id && !c.look) return null;
    const mine = c?.id ? lpOffer(h, n, slot).find(x=>(x.kits || []).includes(c.id)) : null, y = on.find(o=>o?.kind === slot && (mine ? o.id === mine.id : o.look !== true));
    const x = mine || (!c?.id && !look.face && h.ch?.()?.pick?.(n) !== 'own' && y ? lpById(h, n, y.id) : null);
    return x ? {x, colour:y?.colour || 'its'} : null;
  }
  const isMonster = l => l?.kind === 'monster';
  // 2.1.11 (the owner, his PS5: Jason's denim shirt poked through the big body of a monster everywhere): a look with a body of its own
  // (body kits or a monster: 'body'; Characters' own-body looks, the alien and three demons: 'own') comes in its own clothes at first,
  // made for that body; a face with hair only ('face') keeps the player's clothes. The app decides; the box changes it
  const lookBody = l => !l ? 'face' : l.ownBody ? 'own' : l.body !== false || l.kind === 'monster' ? 'body' : 'face';
  // 2.1.17 (engine/characters.py LOOK CLOTHES THAT SHOW): a look none of whose clothes can show ('fit' {show: 0}) keeps the player's
  const noFit = f => !!f && !(Number(f.show) > 0);
  const dressFirst = (h, n, l) => !!l?.clothes && lookBody(l) !== 'face' && (!noFit(l.fit) || wayOf(h, n) === 'now');   // (2.2.0: the closest pieces can show)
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

  // ---- 2.2.0 what is worn: the save's clothes, a look's clothes, the picks ----------------------------------------------------------
  // The owner, 2026-12-21: "everything have to stick to the NPC"; "whatever we equip, we can see straight away what he is equipping in the
  // photo next to the dummy ... he can press unequip, it will go away". The rules are the engine's (ui/look-wear.js)
  const LWR = () => window.LookWear || null;
  let memo = null;                                     // one drawing asks the same things many times: answered once
  const once = (key, fn) => { const m = memo; if (!m) return fn(); if (!m.has(key)) m.set(key, fn()); return m.get(key); };   // (2026-12-23: a drawing inside a drawing ends its own answers only)
  const CHEST = ['025dd593', 'f3c4b861', '1023711e', '3edc3c10', '2d09b655'], LEGS = ['7b3af719', '1023711e', '69705384', '2d09b655', '75eb6957'], UNDER = ['75eb6957', '3edc3c10'];
  // the pieces cover the character: legs and top (Jason may go without one). Nothing here ever undresses anybody by itself
  const DRESS = new Set(['x:dresses', 'x:full-outfits', 'x:swimsuits', 'x:bodysuits']), dress = x => !!x.id && DRESS.has(x.card?.key || (S.h ? listAt(S.h, x.id, x.state, true)?.card?.key : ''));      // (2026-12-24 a dress of the list sits at the legs' place and covers all)
  const covers = (n, list, lost = []) => list.some(x=>LEGS.includes(x.slot) && dress(x)) || list.some(x=>LEGS.includes(x.slot)) && (list.some(x=>CHEST.includes(x.slot)) || (n === 1 && !lost.some(s=>CHEST.includes(s)))) || list.some(x=>x.full || (x.place && x.place === LWR()?.WHOLE));   // (2026-12-24: a whole body or a full animal covers all)
  // one piece by every list that knows it: the shelf's tile, the studio's list of pieces, the names of what is worn, the look's own
  // clothes, an NPC from IDs, a piece another page handed over; else its item id
  // (2026-12-24: card, k: its card in the big list and which of its versions this state is, else null and -1)
  function about(h, n, id, state) {
    const d = S.wear[n]?.d, x = C(h, n)?.map.get(id) || null, L = S.look[n], st = state || L.wear.find(k=>k[0] === id)?.[1] || '', g = listAt(h, id, st || undefined, !!x), card = g?.card || null, k = g ? g.k : -1;
    if (x?.t.card && card) return {id, state:st, name:g.v.name && !ADULT.test(g.v.name) ? g.v.name : window.NpcData.text?.(card) || card.label, tone:'', slot:card.slot || null, lay:'', cat:card.ink ? 'ink' : SLOT_CAT[card.slot] || 'gear', sub:'', item3d:id, code:null, pic:'', x, card, k};
    if (x) return {id, state:st, name:x.t.name || id, tone:x.v.tone || '', slot:x.t.slot || null, lay:x.v.lay || '', cat:x.t.cat, sub:x.t.sub, item3d:x.v.item3d || id, code:x.v.code || null, pic:x.v.pic || '', x, card, k};
    const rows = L.face ? lookRows(h, n) : null, p = d?.pieces?.[id] || d?.wear?.names?.[id] || (Array.isArray(rows) ? rows.find(y=>y.id === id) : null) || S.extra[n].get(id) || null;
    const bare = !p?.name || /^Piece [0-9a-f]{8}$/i.test(p.name);   // (2026-12-23 whole rounds: "Not on the figure: Piece c5560645" = Valentina's long nails: the part's own name)
    return {id, state:st, name:(bare ? L.npc?.names?.[id] || once('kn/' + n + '/' + id, ()=>{ try { return window.LookParts?.kitName?.(n, id, h) || ''; } catch { return ''; } }) : '') || p?.name || id.toUpperCase(), tone:p?.tone || '', slot:p?.slot || null, lay:p?.lay || '', cat:p?.cat || '', sub:p?.sub || '', item3d:id, code:null, pic:p?.pic || '', x:null, card, k, ...(p?.adult ? {adult:true} : {})};
  }
  const full = a => a.name + (a.tone && !a.name.includes(a.tone) ? ` (${a.tone})` : '');
  // the clothes of a look, piece by piece (engine/npc_card.py: its place, whether it can show, the closest pieces that can), read once.
  // -> the rows, null (nobody knows them) or undefined (still read)
  function lookCard(h, n, id) {
    const ask = Array.isArray(id) ? id.map(k=>[k[0], k[1]]) : id, key = WHO_KEY[n] + '/' + String(ask);
    if (!S.cards.has(key)) {
      const me = {rows:undefined, wait:null}; S.cards.set(key, me);
      me.wait = (async ()=>{
        await null; let l = null;
        try { const r = await h.npcCard?.(WHO_KEY[n], ask); l = Array.isArray(ask) ? r?.wears : r?.card?.wears; } catch { l = null; }
        me.rows = Array.isArray(l) ? l.filter(x=>x && HEX8.test(x.id || '') && !ADULT.test(x.name || '')) : null;
        if (S.h && onPage(S.h)) paint(S.h);
      })();
    }
    return S.cards.get(key).rows;
  }
  const lookAsk = (n, look = S.look[n]) => look.face === 'npc' ? (look.npc?.outfit.length ? look.npc.outfit : null) : look.face || null;
  const lookRows = (h, n) => { const id = lookAsk(n); return id ? lookCard(h, n, id) : null; };
  // the clothes the save has the character wear now: [{id, state, slot, lay, src: 'now'}], null when that can't be told
  const canNow = (h, n) => !!LWR() && typeof h.wearNow === 'function' && !!S.wear[n]?.d?.wear && !S.wear[n].d.wear.problem;
  const wayOf = (h, n) => S.way !== 'outfit' && canNow(h, n) ? 'now' : 'outfit';
  // 2026-12-23 ONEFIG (the lead saw it live: "Back to Jason" picked while Bush was on, the made save right, the figure with Bush's clothes,
  // hair and beard): with the own look picked while another one is on, "now" is what that Prepare will give. The engine makes that save in
  // memory (/api/own_now: the same steps, the kept copy of this PC, nothing written) and reads it back: {worn, barber, tattoos}; asked once
  // a download and look, null meanwhile (the save's own as before)
  function ownNow(h, n, part = false) {   // (part: only a part of a person is picked: what is not taken is the own one)
    if (!h || (n !== 0 && n !== 1) || !part && h.ch?.()?.pick?.(n) !== 'own' || !h.lookNow?.(n)) return null;
    const k = h.selected() + '|' + h.lookNow(n), x = (S.ownNow ||= [null, null])[n];
    if (x && x.k === k) return x.d;
    const me = S.ownNow[n] = {k, d:null};
    (async ()=>{
      await null;
      try {
        const d = h.MOCK ? (window.SaveDemoOwnNow?.(n) || null) : await h.request('own_now', {slot:h.selected(), who:n});
        if (S.ownNow[n] !== me || !d?.other || !Array.isArray(d.worn)) return;
        me.d = d; S.key3d = S.keyInk = '';
        if (onPage(h)) paint(h); else h.render?.();
      } catch { /* the save's own then, as before */ }
    })();
    return null;
  }
  // 2026-12-23 (lead, seen live: Vicki on in her own clothes, then a person who comes without any: the save got Lucia's own clothes back, the figure
  // went on in Vicki's): with a person picked, "now" is what that Prepare leaves under the picks: the own clothes again (ownNow, asked as soon as
  // somebody is seen in their own clothes) and what was put on over the person before (the engine's stay_on.next_swap: wear.theirs, wear.stays
  // {id: 2 stays on also over a person who brings clothes, 1 only over one without}). null: what the save has on, as before
  const nowRow = (h, n) => ([id, state, slot, place]) => { const a = seat(h, n, id, state, place || ''); return {id, state, slot:slot || a.slot, lay:a.lay, src:'now', ...seatOf(a)}; };
  const onAlready = (h, n) => { const f = S.look[n].face; return !!f && h.lookNow?.(n) === f && h.ch?.()?.pick?.(n) !== f; };   // (the save has this very look on: nothing is written for it)
  function nextNow(h, n) {
    const W = wearData(h, n).d?.wear, O = W?.theirs && W.stays && Array.isArray(W.on) ? ownNow(h, n, true) : null;
    if (!O || !S.look[n].face || onAlready(h, n)) return null;
    const put = W.on.filter(k=>W.stays[k?.[0]]).map(nowRow(h, n)), own = O.worn.filter(k=>HEX8.test(k?.[0] || '') && !put.some(y=>y.id === k[0])).map(nowRow(h, n));
    return [...(LWR()?.over(own, put, {fit:C(h, n)?.fit}).stay || own), ...put];
  }
  // ... and over a person who brings clothes: only what was put on over the one before, where the new clothes leave its place free (nothing over a monster)
  function staysOver(h, n, L) {
    const W = wearData(h, n).d?.wear; if (!W?.stays || !Array.isArray(W.on) || L.wait || !L.list.some(x=>x.slot && !UNDER.includes(x.slot))) return [];
    const put = W.on.filter(k=>W.stays[k?.[0]] === 2 && !L.list.some(x=>x.id === k[0])).map(nowRow(h, n));
    return put.length ? LWR()?.over(put, L.list, {fit:C(h, n)?.fit}).stay || [] : [];
  }
  // 2026-12-23 (the owner: "I can see a demon on now ... but I can put here still"; the figure went on in the glasses of the one before): the clothes of
  // these people are their body. With them nothing of before stays on: the save takes it all off (engine/stay_on.py BODY_OUTFIT, and a look's own body)
  const BODY_OUTFIT = new Set(['0|demon_save']), bodyOutfit = (h, n) => { const l = lookOf(h, n, S.look[n].face); return !!l && S.look[n].dressed && (!!l.ownBody || BODY_OUTFIT.has(n + '|' + l.id)); };
  function nowList(h, n) {
    const O = ownNow(S.h || h, n), OW = !O ? (S.h || h).oldWear?.(n) : null;
    // (2026-12-23 ONEFIG: an outfit that goes in the old way is what the save wears then: the figure shows it, what it can't draw is named by its line)
    if (OW?.kits?.length) return OW.kits.map(([id, state])=>nowRow(h, n)([id, state]));
    if (O) return O.worn.filter(k=>HEX8.test(k?.[0] || '')).map(nowRow(h, n));
    const A = nextNow(S.h || h, n); if (A) return A;
    const W = wearData(h, n).d?.wear; if (!W || W.problem || !Array.isArray(W.on)) return null;
    return W.on.filter(k=>HEX8.test(k?.[0] || '')).map(nowRow(h, n));
  }
  // THE CLOTHES OF A LOOK, when they are asked for ("with their clothes"). {all, list}: they come alone and Characters writes them (a look
  // whose clothes are known to work; a look with its own body: none). Else what Wear it now puts on: their own pieces where the game can
  // show them, else the closest that can (the same style in another colour, else a near style; a piece this save can't wear is never
  // taken), one a place, the real ones first: {list: [{id, state, slot, lay, src: 'look', how: 'own' | 'same' | 'near', of: the row}],
  // miss: the rows with nothing like them, keep: what is worn now at those places, only: they cover the character, so the own clothes
  // come off, all: how many rows, wait}. ask: also when they are not asked for (the numbers of the box)
  function lookWears(h, n, ask = false) {
    const look = S.look[n], npc = look.face === 'npc', l = npc ? null : lookOf(h, n, look.face);
    if (npc ? !look.npc?.outfit.length : !l) return null;
    if (!look.dressed && !l?.whole && !ask) return null;
    if (l?.ownBody) return look.dressed ? {all:true, list:[], miss:[], of:0} : null;
    if (!npc && !l.clothes) return null;
    return once(`look|${n}|${wayOf(h, n)}`, ()=>{
      const rows = lookRows(h, n), own = r => ({id:r.id, state:r.state, slot:r.slot || null, lay:'', src:'look', how:'own', of:r, ...seatOf(seat(h, n, r.id, r.state))});
      // 2026-12-24 Kodak: of his clothes the save gets only the chain (engine: characters.looks 'puts'); it goes on over what is worn, like a piece put on
      const on = !npc && l.puts ? (rows || []).filter(r=>l.puts.includes(r.id)) : rows || [];
      if (!npc && !l.try) return {all:true, over:!!l.puts, wait:rows === undefined, list:on.map(own), miss:[], of:on.length};
      return rows ? standIns(h, n, rows) : {wait:rows === undefined, list:[], miss:[], keep:[], only:false, of:0};
    });
  }
  function standIns(h, n, rows) {
    const X = C(h, n), fit = X?.fit, now = wayOf(h, n) === 'now', can = id => { const x = X?.map.get(id); return x && plainV(x.v) ? x : null; };
    const take = (r, i) => {
      const x = (r.can !== 'no' && (now || r.can === 'npc')) || (now && listAt(h, r.id, r.state, true)) ? can(r.id) : null;   // (2026-12-24: a code of the big list goes on as it is)
      if (x) return {id:r.id, state:wayIn(h, n, x, r.state), x, how:'own', of:r, i};
      const y = now ? (r.like || []).find(z=>can(z.id)) : null;
      return y ? {id:y.id, state:can(y.id).v.state, x:can(y.id), how:y.how === 'same' ? 'same' : 'near', of:r, i} : {of:r, i};
    };
    const got = rows.map(take), rank = {own:0, same:1, near:2}, list = [], miss = got.filter(c=>!c.id).map(c=>c.of);
    for (const c of got.filter(c=>c.id).sort((a, b)=>rank[a.how] - rank[b.how] || a.i - b.i)) {
      const p = {id:c.id, state:c.state, slot:c.x.t.slot || null, lay:c.x.v.lay || '', src:'look', how:c.how, of:c.of, ...seatOf(seat(h, n, c.id, c.state))};
      if (!list.some(y=>y.id === p.id || LWR()?.hits(y, p, fit))) list.push(p);
    }
    const lost = miss.map(r=>r.slot).filter(Boolean), only = now && covers(n, list, lost);
    const keep = only ? (nowList(h, n) || []).filter(x=>!UNDER.includes(x.slot) && lost.includes(x.slot) && !list.some(y=>LWR()?.hits(x, y, fit))) : [];
    return {list, miss, keep, only, wait:false, of:rows.length};
  }
  // the clothes under the picks: the save's, with the look's over them when they are asked for
  function base(h, n) {
    const now = nowList(h, n) || [], L = lookWears(h, n);
    if (!L || L.all && onAlready(h, n)) return now;
    if (!L.wait && bodyOutfit(h, n)) return L.list;
    if (L.all && !L.over) return [...staysOver(h, n, L), ...L.list];
    const o = LWR()?.over(now, L.list, {only:L.only, fit:C(h, n)?.fit});
    return [...(o ? o.stay : now), ...(L.keep || []).filter(x=>!o?.stay.some(y=>y.id === x.id)), ...L.list];
  }
  // (2026-12-24: the pieces of one person, or of one outfit of the list ('suit'), stay together as the game wears them)
  const together = (n, id) => !!(S.look[n].person?.ids.includes(id) || S.look[n].suit?.includes(id));
  const picks = (h, n) => S.look[n].wear.map(([id, state])=>{ const a = seat(h, n, id, state); return {id, state, slot:a.slot, lay:a.lay, src:'pick', ...seatOf(a), ...(S.look[n].stack?.includes(id) ? {stack:true} : {}), ...(together(n, id) ? {one:true} : {})}; });
  // 2026-12-24 the head pieces the save has on now, by the places of the big list (engine/look_parts.py's read: codes {place: [kit, state] | null}, own
  // {place: [kit, state]} the character's own ones); null: not read (yet)
  // (codes: {place: [id, state]}; the engine says [] for a place that is empty where the own look has a piece: kept apart, in `empty`)
  const headNow = (h, n) => { const c = (lpData(h)?.d?.characters || []).find(x=>x.who === WHO_KEY[n]); if (!c?.codes) return null; const E = Object.entries(c.codes);
    return {codes:Object.fromEntries(E.filter(([, x])=>x?.length === 2)), own:c.own || {}, mine:new Set(c.mine || []), empty:new Set(E.filter(([, x])=>x && !x.length).map(([p])=>p))}; };
  // 2026-12-24 (seen live with Roxy Rashad on in the save: the boxes Face, Hair and Teeth said "+", nothing of her could be taken off): the pieces of the head
  // the save has on that are not the character's own, one by one: [{id, state, place, src: 'now', keep (a look of Character Swap brings it: it comes off with
  // that look), why: 'off' (taken off in this edit)}]. Nothing while a look or a person is picked (they bring theirs) or where a pick stands. face: the head too
  const HEAD_SAID = ['b7f3eca1', 'c9469a2b', '13cf4b00', '904bb7ce', 'a228cc57', '775184b7', '9f7ce58f', 'd45cc3ce', '424f80a0', '8cbffd53', '96edae5c', 'b1b19590', '637bc818', '83a664e7', '0242a48f', '7c50ad43', '129c4311', 'f693cf81', '1a19ee85', '44d2709f', '50fa3613', '864b03ae'];
  function headOn(h, n, face = false) {
    const H = headNow(h, n), look = S.look[n]; if (!H || look.face || look.person || look.own) return [];
    const held = new Set([...picks(h, n).map(p=>p.place), ...(look.empty || [])]), base0 = new Set(base(h, n).map(x=>x.id)), l = lookOf(h, n, faceNow(h, n)), b = barber(h), one = !!h.ch?.()?.back?.(n)?.person;
    // (one the barber sells is the Hair page's, but not while one of the game's people is on: theirs comes off like any piece of them)
    const shop = p => Object.entries(HAIR_AT).some(([slot, at])=>{ const kind = slot === 'hair' ? 'style' : slot, id = at === p && !one && bbMine(h, n) ? bbNow(b, n, kind) : ''; return at === p && (look.hair[slot] || !!id && bbOffer(b, n, kind).some(o=>o.id === id)); });
    return [...(face ? [FACE_AT] : []), ...HEAD_SAID].filter(p=>H.codes[p] && !H.mine.has(p) && H.own[p]?.[0] !== H.codes[p][0] && !held.has(p) && !base0.has(H.codes[p][0]) && !shop(p))
      .map(p=>({id:H.codes[p][0], state:H.codes[p][1], place:p, src:'now', keep:!!l && !one, why:(look.off || []).includes(H.codes[p][0]) ? 'off' : ''}));
  }
  // only the picks stay on (Surprise me, a look kept in My looks): as long as they cover the character
  // (a whole person of the list wears what that person wears, nothing of Lucia's or Jason's: the engine leaves the underwear on where they bring none)
  const isBare = (h, n, P = picks(h, n)) => !!S.look[n].bare && (S.look[n].person?.how === 'all' || covers(n, P));
  // 2026-12-24 somebody of the list whose trousers (or top) nobody has the data of (Francisco, Kent Paul): the own ones stay on under the rest, as the engine
  // does it (engine/anywear.py 'one'): the ids of those
  function ownHeld(n, B, P) {
    if (S.look[n].person?.how !== 'all' || P.some(x=>dress(x) || x.full || (x.place && x.place === LWR()?.WHOLE))) return [];
    const no = L => !P.some(x=>L.includes(x.slot)), legs = no(LEGS), chest = n === 0 && no(CHEST);
    return B.filter(x=>(legs && LEGS.includes(x.slot)) || (chest && CHEST.includes(x.slot))).map(x=>x.id);
  }
  // all of it: {base, picks, stay: what of base stays on, gone: [{..., why, by}], all: what the character wears then}
  function worn(h, n) {
    return once('worn|' + n, ()=>{
      const B = base(h, n), P = picks(h, n), o = LWR()?.over(B, P, {off:S.look[n].off || [], only:isBare(h, n, P), hold:ownHeld(n, B, P), fit:C(h, n)?.fit}) || {stay:[], gone:[]};
      return {base:B, picks:P, stay:o.stay, gone:o.gone, all:[...o.stay, ...P]};
    });
  }
  // 2026-12-23 (lead, seen live: a tank top picked while a closed shirt is worn can't be seen on the figure, and nothing said why): the piece worn over
  // the one just put on. Only the closed places of the chest (a jacket stands open on most pieces: not named). -> {id, name} or null
  const OVER = {'025dd593':['f3c4b861', '106d71ba'], 'f3c4b861':['106d71ba']};
  function overIt(h, n, id) {
    const up = OVER[about(h, n, id).slot]; if (!up) return null;
    const at = y => about(h, n, y.id).slot || y.slot, o = worn(h, n).all.find(y=>y.id !== id && up.includes(at(y)));
    return o ? {id:o.id, name:about(h, n, o.id).name} : null;
  }
  // a piece comes off with a click (the x of a box): its place is empty then, so what the pick had replaced there stays off too
  function takeOff(h, n, l, id) {
    const W = worn(h, n), mine = l.wear.some(k=>k[0] === id);
    l.wear = l.wear.filter(k=>k[0] !== id);
    const off = mine ? W.gone.filter(x=>x.by === id && x.why === 'same').map(x=>x.id) : W.base.some(x=>x.id === id) || Object.values(headNow(h, n)?.codes || {}).some(c=>c?.[0] === id) ? [id] : [];   // (2026-12-24: a head piece of the save, too)
    l.off = [...new Set([...(l.off || []), ...off])];
  }
  function putBack(h, n, l, id) {   // ... and goes on again: taken off by name, for a pick, or because only the picks stay
    const x = worn(h, n).gone.find(y=>y.id === id);
    l.off = (l.off || []).filter(k=>k !== id);
    if (x?.why === 'only') { wearOn(h, n, l, id, x.state); return; }
    for (let i = 0; i < 6; i++) { const y = worn(h, n).gone.find(z=>z.id === id); if (!y?.by) break; l.wear = l.wear.filter(k=>k[0] !== y.by); }   // the picks at its place go
  }
  // a look none of whose clothes Characters can show (2.1.17) still gets the closest pieces with Wear it now
  const tried = (h, n) => { const f = S.look[n].face, l = f && f !== 'npc' ? lookOf(h, n, f) : null; return wayOf(h, n) === 'now' && (f === 'npc' ? !!S.look[n].npc?.outfit.length : !!l?.clothes && !!l.try && !l.ownBody); };
  const dressable = (h, n) => { if (!tried(h, n)) return !noFit(faceFit(h, n)); const T = lookWears(h, n, true); return !!T && (T.wait || T.list.length > 0); };
  const isDressed = (h, n) => !!S.look[n].dressed && dressable(h, n);

  // ---- the catalogue: sections, slots, cards -----------------------------------------------------------------------------------
  const okIds = v => !!v && HEX8.test(v.id) && HEX8.test(v.state || '');
  const plainV = v => okIds(v) && !v.why && !v.allow;                 // goes in and shows as the save has it
  const costumeV = v => okIds(v) && !!v.allow;                         // goes in only with "allow": the game may not show it
  const canV = v => plainV(v) || costumeV(v);                          // a piece already picked: its row, its styles, its writing
  // what the shelf offers: costume pieces with their chip, in a search ("All" is all, with their mark: first-time users found no SWAT vest)
  // and a costume piece that is picked (2026-12-23; the chip no longer turns on by itself for it)
  const offerV = v => plainV(v) || ((S.costume || !!String(S.q || '').trim() || !!S.look?.[S.n]?.wear?.some(k=>k[0] === v.id)) && costumeV(v));
  // 2.2.0: told by the piece, no more by its style. A style other characters wear too (t.npc) has colours of the shops: about 1,060 pieces a
  // save (546 for Lucia, 518 for Jason in one) stood behind the chip, and Wear it now left them out, though the engine takes every one
  const tileOk = t => t && !ADULT.test(t.name || '') && t.v.some(offerV);
  const costumeT = t => !!t.npc && !t.v.some(plainV);                  // a style with costume pieces only: its own section
  function subName(h, n, t) {
    const d = S.wear[n]?.d, X = C(h, n), p = X?.place(t) || {cat:t.cat, sub:t.sub};
    if (p.sub === 'more') return `${catName(h, n, p.cat)}: ${w('other')}`;
    return (d?.subs?.[t.cat] || []).find(s=>s.id === p.sub)?.n || catName(h, n, p.cat);
  }
  const catName = (h, n, cat) => (S.wear[n]?.d?.cats || []).find(c=>c.id === cat)?.n || ({masks:'Masks', jackets:'Jackets', gloves:'Gloves', gear:'Bags & gear', hats:'Hats', glasses:'Glasses'})[cat] || cat;
  // every slot of a character: {key, sec, label, kind, view, tiles?}; wardrobe slots by the catalogue's own kinds
  // 2026-12-23 Custom Build: the big list's places joined with these (ui/npc-places.js merge; without its data: these alone)
  const slots = (h, n) => once('slots|' + n, ()=>{ const L = slots0(h, n); return window.NpcPlaces?.merge?.(API, h, n, L) || L; });
  // 2026-12-27 SMOOTH: the places of the clothes, sorted out of 1,000 styles twice at every drawing: worked out again only when something they hang on changes (offerV: the costume
  // chip, a search, what is worn; 18+; the language). Each caller gets its own copies
  const slotsWas = new WeakMap();
  function clothesSlots(h, n, X) {
    const sig = JSON.stringify([n, h.lang?.() || '', !!S.costume, !!String(S.q || '').trim(), adultOn(), S.n, (S.look?.[S.n]?.wear || []).map(k=>k[0])]); let was = slotsWas.get(X);
    if (was?.sig !== sig) slotsWas.set(X, was = {sig, list:clothesSlots0(h, n, X)});
    return was.list.map(s=>({...s}));
  }
  function clothesSlots0(h, n, X) {
    const seen = new Map(), no = new Map();
    for (const t of X.order) {
      // 2026-12-23 SHELF (EVERYTHING-1/14, #35): the colours that can't go on (480 of Lucia's, 363 of Jason's in save01) are kept for the
      // slot's "Show the others", with why; before, they vanished without a word
      const ok = tileOk(t), bad = t && !ADULT.test(t.name || '') ? t.v.filter(v=>v.why && !canV(v)) : [];
      if (!ok && !bad.length) continue;
      const p = X.place(t), npc = costumeT(t), k = npc ? null : kindOf(t, p);   // (2026-12-22: one slot a kind of clothes, the jewellery by its place)
      if (!npc && !SEC_OF[k.cat]) continue;
      const key = npc ? 'n:' + p.cat : `w:${k.cat}:${k.sub}`;
      if (bad.length) { if (!no.has(key)) no.set(key, {cat:npc ? p.cat : k.cat, list:[]}); no.get(key).list.push(...bad.map(v=>({t, v}))); }
      if (!ok) continue;
      if (!seen.has(key)) seen.set(key, {key, sec:npc ? 'npc' : SEC_OF[k.cat], label:npc ? catName(h, n, p.cat) : kindLabel(h, k) || subName(h, n, t), kind:'wear', cat:npc ? p.cat : k.cat, view:VIEW[p.cat] || 'full', tiles:[], merged:!npc && !k.sub});
      seen.get(key).tiles.push(t);
    }
    for (const [key, x] of no) { const s = seen.get(key) || [...seen.values()].find(y=>!y.key.startsWith('n:') && y.cat === x.cat); if (s) (s.no ||= []).push(...x.list); }   // (no slot of its own: its kind's first slot)
    const cats = Object.keys(SEC_OF), kinds = new Map();
    for (const s of seen.values()) kinds.set(s.sec + s.cat, (kinds.get(s.sec + s.cat) || 0) + 1);
    for (const s of seen.values()) if (s.key.endsWith(':more') && kinds.get(s.sec + s.cat) === 1) s.label = catName(h, n, s.cat);   // 2.2.0: its only kind: "Glasses", not "Glasses: Other"
    return [...seen.values()].sort((a, c)=>SECTIONS.indexOf(a.sec) - SECTIONS.indexOf(c.sec) || cats.indexOf(a.cat) - cats.indexOf(c.cat) || a.label.localeCompare(c.label));
  }
  function slots0(h, n) {
    const out = [], b = barber(h), X = C(h, n), whole = !!wholeOf(h, n);
    out.push({key:'face', sec:'head', label:w('s_face'), kind:'look', view:'face'}, {key:'faces', sec:'head', label:w('s_faces'), kind:'look', view:'face'});   // 2026-12-23 (the owner: "Faces have to be faces, no?"): the whole person, only the face
    for (const [slot, kind] of HAIR_PARTS) {
      if (slot === 'beard' && n !== 1) continue;
      if (slot === 'lashes' && n !== 0) continue;
      out.push({key:slot, sec:'head', label:w('s_' + slot), kind:'hair', bb:bbHas(b, n, kind) ? kind : '', view:'face'});
    }
    if (X) out.push(...clothesSlots(h, n, X));
    const ink = tatList(h, n);
    for (const z of [...Object.keys(TAT_VIEW), '']) { const tats = ink.filter(x=>x.zone === z); if (tats.length) out.push({key:'tt:' + (z || 'none'), sec:'skin', label:h.t('ttZ' + (z || 'none')), kind:'tat', view:TAT_VIEW[z] || 'full', tats}); }
    // (2026-12-23: Tattoos of others = the tattoos of both kinds, then the skin marks; Make-up of others in the head's group, by the Make-up box)
    if (lpInk(h, n, 'tattoo').length) out.push({key:'tattoos', sec:'skin', label:w('s_tattoos'), kind:'set', what:'tattoo', view:'top'});
    if (lpInk(h, n, 'makeup').length) out.push({key:'lpmakeup', sec:'head', label:lx(h, 'S_lpmakeup'), kind:'set', what:'makeup', view:'face'});
    if (lpOffer(h, n, 'nails').length) out.push({key:'nails', sec:'hands', label:w('s_nails'), kind:'set', what:'nails', view:'hands'});   // 2026-12-23 (COSFIG) Lucia's long nails of others
    out.push({key:'monster', sec:'bodies', label:w('s_monster'), kind:'look', view:'full'});
    moreSlots(h, n, out, whole);   // 2026-12-22 eyes, hair colour, the shops' cosmetics; then the rail's order, from the head down
    return out.filter(s=>s.kind !== 'look' || looks(h, n).some(l=>inSlot(s, l))).map(s=>({...s, locked:whole && (s.kind === 'hair' || s.kind === 'set')}))
      .map((s, i)=>({s, i, r:SECTIONS.indexOf(s.sec) * 1000 + railRank(s)})).sort((a, b)=>a.r - b.r || a.i - b.i).map(x=>x.s);
  }
  // 2026-12-23 FACES (the owner: "when I click face ... I'm seeing only the eyes colors ... Faces have to be faces, no?"): the same people as in Characters,
  // but only their face goes on (Take from this NPC, ui/npc-parts.js: 'face'); hair, body and clothes stay the own ones. A monster, a whole
  // character and a look with a body of its own come only whole
  // (2.2.0 FACES AND HEADS: l.only 'face' = a head that has no card of its own in Characters: here only)
  const faceCan = l => l?.only === 'face' ? !!window.NpcParts?.pick : !!l && !isMonster(l) && !l.whole && !l.ownBody && l.split !== false && !!window.NpcParts?.pick && window.NpcParts.has(l).includes('face') && window.NpcParts.has(l).length > 1;
  const inSlot = (s, l) => s.key === 'faces' ? faceCan(l) : !l.only && (s.key === 'monster') === isMonster(l);
  // only the face of l is picked (or, now: on in the save)
  const justFace = t => Array.isArray(t) && t.length === 1 && t[0] === 'face';
  const onlyFace = (h, n, l) => !!l && (l.only === 'face' ? S.look[n].face === l.id : S.look[n].face === l.id && justFace(h.ch?.()?.pick?.(n) === l.id ? takeOf(h, n, l, true) : S.look[n].take));
  // ... handed to the ticks of Character Swap at the click (so the own hair stays on the figure at once) and with the pick (put); everything of the person
  // again when the draft says so and the ticks were ours
  function ticks(h, n, look = S.look[n]) {
    const NP = window.NpcParts, l = lookOf(h, n, look.face), P = S.put[n]; if (!l || !NP?.pick) return;
    if (Array.isArray(look.take) && look.take.length) { NP.pick(n, l, look.take); P.took = l.id; } else if (P.took === l.id) { NP.pick(n, l, null); P.took = ''; }
  }
  const allCards = (h, n) => slots(h, n).flatMap(x=>cards(h, n, x).filter(c=>x.key !== 'faces' || c.l?.only).map(c=>({...c, slot:x})));   // (a search finds a person once: in Characters; a head without a card there in Faces)
  // the cards of a slot: {key, name, find, on, act, data, fav, pic, t3, badge, costume, tag, noFig, noFigure}
  function cards(h, n, s) { return window.NpcPlaces?.cards?.(API, h, n, s, x=>cards0(h, n, x)) || cards0(h, n, s); }   // (2026-12-23 Custom Build)
  function cards0(h, n, s) {
    if (s.kind === 'tone' || s.kind === 'eyes' || s.kind === 'cos') return moreCards(h, n, s);   // 2026-12-22
    if (s.kind === 'ani') return aniCards(h, n, s);
    const L0 = S.look[n], b = barber(h), e = h.esc;
    const fo = s.key === 'faces', ch = fo ? 'fo:' : 'ch:';
    if (s.kind === 'look') return lookOrder(h, n, (L=>window.Studio?.people?.(s, L, n) || L)(looks(h, n).filter(l=>inSlot(s, l)))).map(l=>({key:ch + l.id, name:l.name, find:`${l.name} ${l.aka || ''} ${l.kind}`, on:L0.face === l.id && fo === onlyFace(h, n, l), act:fo ? 'lkbFaceOnly' : 'lkbLook',
      data:`data-id="${e(l.id)}"`, fav:ch + l.id, l, look:l.id, tag:l.seen && ['ps5', 'saves', 'players'].includes(l.seen) ? '✓' : fo && window.Studio?.raw?.(l) ? '?' : '', no3d:noModel(n, l.id)}));   // (the studio's kinds of people: Studio.people, HOOKS by FRAME 2026-12-23)
    if (s.kind === 'hair') {
      const hp = HAIR_PARTS.find(x=>x[0] === s.key), cur = L0.hair[s.key];
      const bb = bbOffer(b, n, s.bb).filter(o=>!BAND_ONLY.has(o.id)).map(o=>({key:'bb:' + o.id, name:o.name, find:o.name, on:cur?.src === 'bb' && cur.id === o.id, act:'lkbHair', data:`data-slot="${s.key}" data-src="bb" data-id="${e(o.id)}"`,
        fav:`bb:${hp[1]}:${o.id}`, o, kind:hp[1], t3:hp[1] === 'brows' || hp[1] === 'lashes' || shaped(hp[1], o) ? '' : o.model || '', now:bbNow(b, n, hp[1]) === o.id, ...(hp[1] === 'style' && unFig(n, o) ? {noFigure:true, no3d:true} : {})}));   // (2026-12-23 #35: brows and lashes drawn by the figure were near-empty tiles: their drawn icon)
      const lpOnNow = lpHair(h, n, s.key)?.x.id || '';
      const L = lpOffer(h, n, s.key), all = L.length ? new Map(looks(h, n).map(l=>[l.id, l])) : null;
      const lp = L.map(x=>{ const fig = partOf(n, x); return {key:'lp:' + x.id, name:lpName(x), find:lpFind(h, x), on:cur?.src === 'lp' && cur.id === x.id, act:'lkbHair', data:`data-slot="${s.key}" data-src="lp" data-id="${e(x.id)}"`,
        fav:'lp:' + x.id, l:[fig, ...(x.looks || [])].map(i=>all.get(i)).find(Boolean), noFig:!fig, now:lpOnNow === x.id, ...(!fig && s.key === 'hair' && on3dNow() && !!npcMap(n) ? {noFigure:true, no3d:true} : {})}; });
      for (const [, L] of lp.reduce((m, c)=>m.set(c.name, [...(m.get(c.name) || []), c]), new Map())) if (L.length > 1) L.forEach((c, i)=>{ c.name = `${c.name} · ${i + 1}`; });   // (round 5: two "Street man" beards side by side)
      const bf = (s.key === 'hair' || s.key === 'beard') && bbBefore(h, n);   // 2026-12-23 HOOK (ATONCE): "Your hair before" first
      const before = bf ? [{key:'bb:before', name:h.t('bbBefore'), find:`${h.t('bbBefore')} ${Object.values(bf.names || {}).join(' ')}`, on:L0.hair.before === true, act:'lkbHairBefore', data:'', fav:'', badge:Object.values(bf.names || {}).filter(Boolean).join(' · ')}] : [];
      return [...before, ...bb, ...lp];
    }
    if (s.kind === 'tat') return [...s.tats.map(x=>({key:'tt-' + x.o.id, name:x.name, find:`${x.name} ${s.label}`, on:x.worn ? !L0.ink.off.includes(x.o.id) : L0.ink.add.includes(x.o.id), act:'lkbTat', data:`data-id="${e(x.o.id)}"`,
      fav:'tt:' + x.o.id, tat:x, now:x.worn})), ...lpCards(h, n, {what:'tattoo', zone:s.key.slice(3)})];   // (2026-12-23: and the others' single tattoos of that body part)
    if (s.kind === 'set') return lpCards(h, n, s);   // (lp: 2026-12-23 HOOKS SEARCH2, the one search reads its make-up or body part: lipstick, chest)
    const W = worn(h, n), stay = new Map(W.stay.map(x=>[x.id, x])), off = new Set(L0.off || []);   // 2.2.0: what is worn now is marked on the shelf too
    return twins(s.tiles, (s.tiles || []).map(t=>{ const on = wornOf(h, n, t), now = on ? null : t.v.find(x=>stay.has(x.id)), v = on ? t.v.find(x=>x.id === on[0]) : now || t.v.find(x=>off.has(x.id) && canV(x)) || (S.costume && t.v.find(costumeV)) || t.v.find(offerV), vs = t.v.filter(offerV);
      return {key:'w:' + (t.k || t.name), name:t.name, find:[t.name, t.sub, ...(t.words || []), ...(t.by || []), ...t.v.map(x=>x.tone || '')].join(' '), on:!!on, now:!!now, press:!!now, act:'lkbWear', data:`data-id="${e(v.id)}"`,
        fav:'w:' + (t.k || t.name), t, v, t3:v.item3d || v.id, badge:vs.length > 1 ? w('styles', {n:vs.length}) : '', costume:costumeV(v), npcw:t.npcw ? h.tv('wnNpc', {list:(t.by || []).slice(0, 6).join(', ') || '?'}) : ''}; }));
  }
  // 2026-12-23 (the owner: "I'm clicking on them, but no hair is coming ... why they are there?"): a hairstyle the figure has no 3D model of (known only
  // while 3D is on) goes into a closed group at the end of the shelf; the ones the game names by the print of a headband only are left out: on his PS5
  // one of them was a bald head with that band. An empty list here brings them back
  const BAND_ONLY = new Set(['08fe0e70', '304fc071', 'c03607ff', '1e259c1d', '33c163f6', '41dd638c', '88eb8e49', '8513909b', '947d308e']);
  const unFig = (n, o) => HEX8.test(o?.model || '') && on3dNow() && window.Stage3D?.hasModel?.(WHO_KEY[n], o.model) === false;
  // 2026-12-23 SEARCH2 (ROUND4 3, #35: two "Ankle Strap Stilettos" side by side): cards of one slot with the same name say their colour
  // ("Ankle Strap Stilettos · Gold"), a number when the colour is the same too; the card itself (its key, its styles) stays as it was
  const TWINS = new WeakMap();   // (the names twice in a slot's tiles, read once a list of tiles: a letter typed passes here for every slot)
  function twins(tiles, list) {
    const k = c => String(c.name || '').toLowerCase();
    // the names (as written) whose lower-case name is there twice; kept with the slot's first tile (the slot's list itself is made anew at each draw)
    const at = tiles?.length ? TWINS.get(tiles[0]) : null; let dup = at && at.n === tiles.length && at.last === tiles[tiles.length - 1] ? at.dup : null;
    if (!dup) { S.work = (S.work || 0) + 1;   // (Round 5: counted by the page check: once a list of tiles, never at each letter)
      const n = new Map(); for (const c of list) n.set(k(c), (n.get(k(c)) || 0) + 1); dup = new Set(list.filter(c=>n.get(k(c)) > 1).map(c=>c.name)); if (tiles?.length) TWINS.set(tiles[0], {n:tiles.length, last:tiles[tiles.length - 1], dup}); }
    if (!dup.size) return list;
    const by = new Map(); for (const c of list) if (dup.has(c.name)) by.set(k(c), (by.get(k(c)) || 0) + 1);
    const tone = c => String(c.v?.tone || c.t?.v?.find(x=>x.tone)?.tone || '').split(',')[0].trim(), many = new Map();
    for (const c of list) if (dup.has(c.name) && by.get(k(c)) > 1) { const y = k(c) + '\u0001' + tone(c).toLowerCase(); many.set(y, (many.get(y) || 0) + 1); }
    const seen = new Map();
    return list.map(c=>{ if (!dup.has(c.name) || !(by.get(k(c)) > 1)) return c; const tn = tone(c), y = k(c) + '\u0001' + tn.toLowerCase(), i = (seen.get(y) || 0) + 1; seen.set(y, i);
      return {...c, name:`${c.name} · ${tn && many.get(y) < 2 ? tn : (tn ? tn + ' ' : '') + '#' + i}`}; });
  }

  // 2026-12-23 SHELF (#24): the Costume pieces chip shows only them (it added 16 to 292 tops, the costume ones at the end)
  const cosCard = c => !!c.t && c.t.v.some(costumeV);
  const ownCard = c => !!c.t && c.t.v.some(v=>v.owned && canV(v));   // 2026-12-23 (the owner's wish FRAME-10): the clothes the save owns
  // 2026-12-23 SHELF a click on a set or one of its pieces: never the same kit twice in the draft. A picked one goes; a piece of a picked set
  // is on as a part of it, so its click takes it off: the set becomes its other pieces; a set picked takes the place of its picked pieces
  function lpToggle(h, n, l, x) {
    const k = x.kind, a = l.sets[k] || [];
    if (a.includes(x.id)) { l.sets[k] = a.filter(y=>y !== x.id); return; }
    const cover = x.kits?.length === 1 ? lpCover(h, n, l, x) : null;
    if (cover) { const rest = lpSingles(h, n, cover).filter(y=>y.id !== x.id && y.kits[0] !== x.kits[0]).map(y=>y.id); l.sets[k] = [...new Set([...a.filter(y=>y !== cover.id), ...rest])]; return; }
    if (x.kits?.length > 1) { const mine = new Set(x.kits); l.sets[k] = [...a.filter(y=>{ const e = lpOffer(h, n, k).find(z=>z.id === y); return !(e?.kits?.length === 1 && mine.has(e.kits[0])); }), x.id]; return; }
    l.sets[k] = [...a, x.id];
  }
  // 2026-12-23 SHELF the cards of Tattoos of others / Make-up of others (s.what), or (s.zone) the others' single tattoos of one body part:
  // whole sets first, then the single pieces, then the skin marks; worn ones marked; a single of a picked set is on as a part of it
  const capW = v => String(v || '').charAt(0).toUpperCase() + String(v || '').slice(1);
  function lpCards(h, n, s) {
    const L0 = S.look[n], e = h.esc, worn = lpWorn(h, n);
    const all = lpInk(h, n, s.what).filter(x=>!s.zone || (x.kits.length === 1 && lpSort(x) === 'tattoo' && lpZone(x) === s.zone));
    const rank = x => (lpSort(x) === 'mark' ? 2 : x.kits.length > 1 ? 0 : 1);
    return lpTwins(h, all.map((x, i)=>[rank(x), i, x]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(([, , x])=>{ const cover = x.kits.length === 1 ? lpCover(h, n, L0, x) : null, part = lpPart(x), z = lpZone(x);
      return {key:'lp:' + x.id, name:lpName(x), find:lpFind(h, x), on:lpPicked(L0, x) || !!cover, now:worn.has(x.id), act:'lkbSet', data:`data-slot="${e(x.kind)}" data-id="${e(x.id)}"`, fav:'lp:' + x.id, noFig:!partPic(x), ...(partPic(x) ? {pic:partPic(x)} : {}),
        badge:x.kits.length > 1 ? h.tv('lpPieces', {n:x.kits.length}) : '', tag:cover ? lx(h, 'LpOfSet') : lpSort(x) === 'mark' ? lx(h, 'LpMark') : '',
        sub:s.what === 'makeup' ? (part ? capW(h.t('lpP_' + part)) : lx(h, 'LpMore')) : z ? h.t('ttZ' + z) : lx(h, 'LpMore'), of:lpSetsOf(h, n, x).map(y=>y.id), lp:x,
        ico:lpSort(x) === 'makeup' ? 'lips' : 'ink'}; }));   // (ROUND5 H2: the drawing of what it is, not the letters of a name)
  }
  // 2026-12-23 (ROUND5 H2: two cards "Bledar's tattoo: neck and 1 other"): cards of one shelf with the same name say what differs: the other
  // wearers, else the body parts, else a number
  function lpTwins(h, list) {
    const by = new Map(); for (const c of list) by.set(c.name, [...(by.get(c.name) || []), c]);
    for (const [, L] of by) { if (L.length < 2) continue;
      const word = c => { const o = c.lp.names.slice(1).join(', '); return o && L.filter(y=>y.lp.names.slice(1).join(', ') === o).length === 1 ? o : ''; };
      const parts = c => (c.lp.parts || []).filter(Boolean).map(p=>h.t('lpP_' + p)).join(', ');
      L.forEach((c, i)=>{ const d = word(c) || (L.filter(y=>parts(y) === parts(c)).length === 1 ? parts(c) : '') || String(i + 1); c.name = `${c.name} · ${d}`; c.find += ' ' + d; }); }
    return list;
  }
  const norm = s => OC()?.norm ? OC().norm(s) : String(s || '').toLowerCase();
  const hit = (text, q) => { const t = ' ' + norm(text); return norm(q).split(' ').filter(Boolean).every(x=>t.includes(x)); };
  // 2026-12-23 (lead, seen live: Hair > "From other characters" was a closed fold with an old list without pictures): filter 'lp' = the hair, beards,
  // brows and lashes of other characters as the shelf's own cards, all kinds together; S.sub is one of them
  // 2026-12-23 (lead, seen live: a pasted outfit left the shelf on "Costume pieces", and Hair said "No costume pieces here"): the switch filters
  // only the shelves that have costume pieces; every other shelf shows all it has, and says nothing about them
  const cosApplies = (h, n, s) => S.costume && (!!S.q.trim() || S.filt === 'fav' || (S.filt !== 'lp' && !!s && cards(h, n, s).some(cosCard)));
  const lpHairSlots = (h, n) => slots(h, n).filter(x=>x.kind === 'hair').map(x=>({s:x, list:cards(h, n, x).filter(c=>c.key.startsWith('lp:'))})).filter(x=>x.list.length);
  function shelfList(h, n, s) {
    const q = S.q.trim(), hexQ = /^[0-9a-f]{8}$/i.test(q) ? q.toLowerCase() : '';
    if (hexQ) return allCards(h, n).filter(c=>inCodes(c).includes(hexQ));                                  // 2026-12-24: a whole code: the card that has it
    const all = q ? allCards(h, n).map(c=>({...c, find:`${c.find} ${c.slot.label}`})) : S.filt === 'lp' ? lpHairSlots(h, n).filter(x=>!S.sub || x.s.key === S.sub).flatMap(x=>x.list.map(c=>({...c, slot:x.s}))) : s ? cards(h, n, s).map(c=>({...c, slot:s})).filter(c=>!S.sub || (c.t ? subName(h, n, c.t) === S.sub : c.lp ? (S.sub.startsWith('set:') ? c.of.includes(S.sub.slice(4)) : c.sub === S.sub) : true)) : [];   // (2026-12-22: the slot's name and kind filter)
    const figOk = c => c.tat ? c.tat.fig : c.look ? npcHas(n, c.look) : !c.noFig && (c.key.startsWith('lp:') || (window.Stage3D?.hasModel?.(WHO_KEY[n], c.t3) ?? true));
    const favOnly = S.filt === 'fav', co = cosApplies(h, n, s);
    const SW = window.SearchWords, list = (favOnly && !q ? slots(h, n).flatMap(x=>cards(h, n, x).map(c=>({...c, slot:x}))) : all)
      .filter(c=>(!q || SW || hit(c.find, q)) && (!favOnly || favs().has(WHO_KEY[n] + ':' + c.fav)) && (S.filt !== 'fig' || figOk(c)) && (S.filt !== 'own' || ownCard(c)) && (!co || cosCard(c)));
    const out = q && SW ? SW.rank(list, q, SW_HOW(h)) : list;   // 2026-12-22 HOOK (SEARCH): ui/search-words.js finds what players call things, the best first
    return q ? clothesFirst(out, q, SW?.norm || norm, list) : threeGroups(out, '');
  }
  // 2026-12-23 SHELF (#14, first-time users: "police" showed 44 faces before the duty belt): a search shows the clothes and the shop's items
  // first (costume pieces too: live, Jason's SWAT pieces are all costume pieces), the ones only called "… costume piece" after them, then
  // faces, hair, tattoos (each in the search's own order); a card whose whole name was typed stays first (SEARCH's 230 phrases: 116 of the studio's 130 in the first five, 115 before)
  // 2026-12-23 SEARCH2 (ROUND4 2): when only a part of the words fit anywhere, the search's own order stays ("pink rat man": the Colossus pieces);
  // only the words "tattoo" or "make-up": the parlour's tattoos first, others' after them ("face tattoo": others' faces beside the parlour's)
  // 2026-12-23 SEARCH2 (the owner's rule for every search and shelf): 1. what can go on now, with a name; 2. what can go on, without a name;
  // 3. what can't go on this save (folded behind "Show the others"). "Best first" only inside each; the piece whose own name or code was typed stands first
  function threeGroups(list, q, nm = s=>String(s || '').toLowerCase().trim()) {
    const qn = nm(q), code = String(q || '').trim().toLowerCase().replace(/^0x/, ''), own = c => !!qn && (nm(c.name) === qn || (!!c.code && c.code === code));
    const g = c => own(c) ? -1 : c.grey ? 2 : c.noName ? 1 : c.noFigure ? .5 : 0;                // (2026-12-23 noFigure: a hairstyle the figure can't show, after the others)
    if (!list.some(c=>c.grey || c.noName || c.noFigure) && !qn) return list;
    const out = list.map((c, i)=>[g(c), i, c]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(x=>x[2]); out.how = list.how; out.said = list.said; return out;
  }
  function clothesFirst(list, q, nm, all) { return kindTags(threeGroups(clothesFirst0(list, q, nm, all), q, nm)); }
  // (USERTEST2 Q4, "vicki hair": "Vicki" the person and "… like Vicki's" the hair side by side) a person's and a hair's card say which they are
  function kindTags(L) {
    // (in a search always: "Vicki" there was another character's hair named by its person, beside the barber's "… like Vicki's")
    const out = L.map(c=>c.slot?.kind === 'look' || c.slot?.kind === 'hair' ? {...c, tag:[c.slot.label, c.tag].filter(Boolean).join(' · ')} : c); out.how = L.how; out.said = L.said; return out;
  }
  function clothesFirst0(list, q, nm, all = list) {
    const SW = window.SearchWords, bare = !!SW && SW.score('tattoo tattoos make up makeup ink', '', q) > 0;
    // (Round 5: a short word typed, "bun", that a piece of clothing only has as the start of a longer word, "Bunny", is no reason to put it first)
    const pairs = nm(q).split(' ').flatMap((w, i, W)=>i + 1 < W.length && W[i + 1].length ? [w + W[i + 1]] : []), short = nm(q).split(' ').filter(w=>w.length <= 3 && /^[a-z]+$/.test(w)), weak = c => short.some(w=>{ const t = ' ' + nm(c.name) + ' '; return !t.includes(' ' + w + ' ') && !t.includes(' ' + w + 's ') && t.includes(' ' + w) && !pairs.some(j=>t.includes(' ' + j)); });
    // (Q5 "blue eyes": the eyes of that colour before Cat Eye Shades) the word of the eyes' own slot typed: its cards first
    const eyesAsked = list.some(c=>c.slot?.kind === 'eyes') && nm(q).split(' ').some(w=>w.length > 2 && SW && SW.score(list.find(c=>c.slot?.kind === 'eyes').slot.label, '', w) > 0);
    const qn = nm(q), band = c => nm(c.name) === qn ? 0 : eyesAsked && c.slot?.kind === 'eyes' ? 0.5 : c.t ? (weak(c) ? 3.5 : c.costume && /\bcostume piece\b/i.test(c.name || '') ? 2 : 1) : c.slot?.kind === 'cos' ? 1 : c.lp && bare ? 4 : 3;
    // only a part of the words fit anywhere ("mandy bikini"): the clothes whose own name (or players' name for it) holds one of the words first,
    // then the rest, each in the search's order ("pink rat man": the Colossus pieces by their players' name, first)
    const H = S.h && SW ? SW_HOW(S.h) : null, fits = (c, w) => !!H && SW.score(H.name(c), H.text(c), w, H.codes(c), H.kind(c)) > 0;
    // (USERTEST2 Q3, "long nails" for Jason: long sleeves) only a part of the words fit and the last one, what is asked for, fits nothing this
    // character has at all: nothing fits (the line says so, with the nearest names)
    const last = nm(q).split(' ').filter(w=>w.length > 2 && !SW?.FILL?.has(w)).pop();
    if (list.how === 'part' && last && H && !list.some(c=>fits(c, last)) && !all.some(c=>fits(c, last))) { const none = []; none.how = 'part'; none.said = list.said; return none; }
    if (list.how === 'part') { if (!SW) return list; const ws = nm(q).split(' ').filter(w=>w.length > 2), codes = c => c.t ? c.t.v.map(v=>v.id).join(' ') : '';
      // (Q3: what fits the last word, the thing asked for, before what fits only the others: "long nails" no long sleeves first)
      const out = list.map((c, i)=>[(last && H && fits(c, last) ? 0 : 2) + ((c.t || c.slot?.kind === 'cos') && ws.some(w=>SW.score(c.name, '', w, codes(c)) > 0) ? 0 : 1), i, c]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(x=>x[2]);
      out.how = list.how; out.said = list.said; return out; }
    // (USERTEST2 Q1, "tactical vest" brought hair, beards and "Dre'Quan and 426 more" by the names of their wearers): two words or more and some
    // cards hold them all in their own name, kind or players' names: only those (the best group), not the ones that fit by who wears them
    let L = list;
    const many = nm(q).split(' ').filter(w=>w.length > 1 && !SW?.FILL?.has(w)).length > 1;
    const own = c => c.t ? [c.t.sub, ...(c.t.words || []), ...(c.t.find || []), ...c.t.v.map(v=>v.tone || '')].join(' ') : String(c.key || '').startsWith('lp:') ? '' : c.find || '';   // (what the card itself is, not who wears it)
    if (many && H && !list.how) { const strong = list.filter(c=>SW.score(H.name(c), own(c), q, H.codes(c), H.kind(c)) > 0); if (strong.length) L = strong; }
    // (Q2, "camo trousers": the Hunting Cargos showed another colour) a colour or pattern word typed that a style of the piece has: the card shows that style
    const words = nm(q).split(' ').filter(w=>w.length > 2), toneFit = v => { const t = ' ' + nm(v?.tone || '') + ' '; return words.some(w=>t.includes(' ' + w + ' ')); };
    L = L.map(c=>{ if (!c.t || toneFit(c.v)) return c; const v2 = c.t.v.find(v=>offerV(v) && toneFit(v)); if (!v2) return c;
      return {...c, v:v2, data:`data-id="${String(v2.id).replace(/[^0-9a-z]/gi, '')}"`, t3:v2.item3d || v2.id, costume:costumeV(v2), name:c.name.includes(v2.tone) ? c.name : `${c.name.split(' · ')[0]} · ${String(v2.tone).split(',')[0]}`}; });
    const out = L.map((c, i)=>[band(c), i, c]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(x=>x[2]);
    out.how = list.how; out.said = list.said; return out;
  }
  // what the one search reads of a card: its name, its words (and the catalogue's own search words), its codes, its slot and section
  const SW_HOW = h => ({name:c=>c.lp && window.LookParts?.title ? window.LookParts.title(h, c.lp) : c.name, text:   // (lp: 2026-12-23 SEARCH2, its own name: Bones’s tattoo: neck)
    c=>c.t?.find?.length ? c.find + ' ' + c.t.find.join(' ') : c.find, codes:c=>c.t ? c.t.v.map(v=>v.id).join(' ') : c.look || c.tat?.o?.id || c.o?.id || '',
    kind:c=>c.lp && window.SearchAll?.partText ? window.SearchAll.partText(h, c.lp) : c.slot ? `${c.slot.label} ${c.t?.sub || ''} ${lx(h, 'Sec_' + c.slot.sec)}` : '',   // (Round 5: and a piece's own kind, "jeans": "baggy jeans" before the Baggy Denim Shorts)
      // (2026-12-23 SEARCH2: another character's tattoo or make-up by what it is and where, never by its slot: Lucia's 'tattoos' are make-up)
    id:c=>c.t || c.l || c.tat || c.o || c.lp || null});   // 2026-12-23 HOOKS (SEARCH2, speed): the card's own data, the same at every letter: SearchWords keeps its words with it

  // ---- pictures ---------------------------------------------------------------------------------------------------------------
  const letters = name => String(name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map(x=>x[0]).join('').toUpperCase();
  // 2026-12-23 (the lead: JOH Hostess showed "JH" though Character Swap has her photo): ONE place for a look's picture, used by every card:
  // the 3D face when it is the look's head (AI Detection's rule), else its picture file of ui/characters (every one of them was looked at;
  // the owner's own photos have no credit line), else the 3D face of its face3d id, else nothing (the initials)
  function lookFace(h, n, l) {
    const info = on3dNow() ? window.Stage3D?.npcInfo?.(WHO_KEY[n], l.face3d || l.id) : null, url = info?.hash ? window.Stage3D.faceUrl?.(info.hash) || '' : '';
    const P = window.AIDetectPic?.({hash:info?.hash, pic:l.pic, no3d:l.no3d}, ()=>url) || null, file = PIC.test(l.pic || '') ? l.pic : '';
    const pic = P?.url || file || (!l.no3d && /^blob:/.test(url) ? url : '');
    return {url:pic, credit:P?.credit || (file && pic === file ? window.CharactersTab?.credit?.(file) || '' : '')};
  }
  function facePic(h, n, l) {
    const e = h.esc, P = lookFace(h, n, l), pic = P.url;
    return `<span class="lkb-face"><b>${e(letters(l.name))}</b>${pic ? `<svg viewBox="0 0 64 64" aria-hidden="true"><image href="${e(pic)}" width="64" height="64" preserveAspectRatio="xMidYMid slice"/></svg>` : ''}</span>`;
  }
  // 2026-12-22 (Andrea's "Rings, style 6" showed denim shorts): our own pictures of the rings' models (pic/g/rings*) show the hips and a hand,
  // the ring a dot on a finger. A ring gets the picture of the ring alone (ui/npcwear-art.js) or none: then its 3D model alone, or the icon
  const RING = '259c49af', ringArt = id => { const a = window.NpcWearArt?.pics?.[id]; return typeof a === 'string' && /^npcwear\/(?:lucia|jason)-[0-9a-f]{8}\.webp$/.test(a) ? a : ''; };
  // 2026-12-27 GTA 6 Fits' photo of exactly this piece in its own colour, worn the plain way ('' when there is none): nothing has to be drawn then
  const fitsArt = (h, id, state = '') => !state || state === BASE ? window.NpcData?.fitsArt?.(h, String(id || '')) || '' : '';
  function wearPic(h, n, t, v) {
    const sg = v.sg ? `${WHO_KEY[n]}/${v.id}` : '', ring = t.slot === RING, pic = ring ? '' : v.pic || '';
    if (ring && ringArt(v.id)) return h.picBox('g', {pic:'', uiPic:ringArt(v.id), credit:CREDIT, icon:'gem', sg:''}, '', '', true);
    const own = ring ? '' : fitsArt(h, v.id); if (own) return own;
    if (pic || (sg && h.sgPic?.(sg) === true)) return h.picBox('g', {pic, credit:CREDIT, icon:'shirt', sg}, '', '', true);
    return '';
  }
  // a card's picture, made only for the cards drawn: a face, the barber's picture, the clothes' picture
  function cardPic(h, n, c) {
    if (c.pic !== undefined) return c.pic;
    if (c.dot !== undefined || c.ico) return dotArt(h, c);   // 2026-12-22 eyes, colours, the shops' cosmetics
    if (c.l) return facePic(h, n, c.l);
    if (c.tat) return tatPic(h, c.tat.o);
    if (c.o) return h.hairPic && (c.o.pic || c.o.alike?.length) ? h.hairPic(c.o, c.kind) : '';
    if (c.t && c.v) return wearPic(h, n, c.t, c.v);
    return '';
  }
  // a card without a picture: one drawn from its 3D model while 3D is on (Stage3D.thumb, one at a time), else its icon. 2.2.0: a piece of
  // clothing too, over the picture of its style (that shows one colour for all of them, this one the piece's own)
  function art(h, n, c, ico) {
    const pic = cardPic(h, n, c);
    return pic && !(c.t && c.v) || c.v && fitsArt(h, c.v.id) ? pic : exact(h, n, c.t3, pic, ico, c.v?.tone);
  }
  // (a model without colours of its own is drawn in one: a piece of many colours, or with a print, keeps the picture of its style)
  const PLAIN = new Set(('white black grey gray red blue green yellow orange pink purple brown beige tan cream mint teal burgundy gold golden silver navy olive plum lilac fuchsia magenta coral ivory indigo salmon '
    + 'walnut chestnut cocoa chocolate apricot ecru scarlet charcoal putty nude raspberry emerald aquamarine marsala cranberry almond russet taupe sand sandstone honey platinum camel grape champagne oyster stone cinnamon '
    + 'chartreuse tangerine strawberry ocher khaki cedar copper bronze rose maroon lavender turquoise seafoam sage moss fern ruby cherry rust blossom peach violet cyan graphite '
    + 'light dark deep pale bright vibrant faded muted neon hot warm cool icy dusty dirty powder baby sky midnight classic rich pastel stained worn weathered shabby washed wash acid bleach bleached sun stonewash overdye medium raw matte '
    + 'gloss off mono solid lime forest grass earthy port storm steel slate cloudy ash iron flat space electric cracked natural sheer padded distressed studded mirrored '
    + 'leather suede satin lace velvet linen mesh denim knit rib cotton wool silk patent heather melange dye straw raffia woven weave glitter sequin rhinestone ripstop neoprene nylon twill resin viscose polyester seersucker broderie '
    + 'embossed lettuce edge fiberglass shop colour').split(' '));
  // ("Red & White" too: its style's picture is of another colour more often than not, the model's own red is nearer)
  const plainTone = s => String(s || '').toLowerCase().split(/[\s-]+/).every(x=>!x || x === '&' || PLAIN.has(x) || /^\d+$/.test(x));
  const oneTone = (n, id, tone) => !plainTone(tone) && Array.isArray(window.Stage3D?.look3d?.(WHO_KEY[n], id)?.tint);
  function exact(h, n, id, pic, ico, tone = '') {
    const t3 = String(id || ''), can = HEX8.test(t3) && on3dNow() && !(pic && oneTone(n, t3, tone)), url = can ? S.thumbs.get(WHO_KEY[n] + ':' + t3) : 'x';
    if (url && url !== 'x' && window.Stage3D?.thumbImg) return window.Stage3D.thumbImg(url, 'lkb-t3');
    const want = can && url !== 'x' && window.Stage3D?.hasModel?.(WHO_KEY[n], t3) !== false ? ` data-t3="${h.esc(t3)}"` : '';
    return pic ? want ? `<span class="lkb-soon"${want}>${pic}</span>` : pic : `<span class="lkb-ph" aria-hidden="true"${want}>${LWR()?.icon ? LWR().icon(h, ico || 'hanger') : h.icon(ico || 'hanger')}</span>`;   // (2026-12-23: the boxes' drawn icons too: brow, nose, tooth)
  }
  // only what can be seen gets its own picture (one model a second at most, and none for the cards further down): the shelf's scroll asks again
  function inView(el) {
    const shelf = el.closest?.('.lkb-shelf'); if (!shelf?.getBoundingClientRect || !el.getBoundingClientRect) return true;
    const b = (el.closest('.lkb-tile') || el).getBoundingClientRect(), a = shelf.getBoundingClientRect(), H = window.innerHeight || 1e6;
    return b.bottom > Math.max(a.top, 0) && b.top < Math.min(a.bottom, H);
  }
  function thumbs(root, h) {
    if (S.t3busy || !on3dNow() || typeof window.Stage3D?.thumb !== 'function') return;
    const who = WHO_KEY[S.n], all = sel => [...(root.querySelectorAll?.(sel) || [])];   // (2.2.0: the boxes and Your look too, and first)
    const el = [...all('#lkb-app .lkg [data-t3]'), ...all('#lkb-app .lkb-build [data-t3]'), ...all('#lkb-app [data-t3]')].find(x=>!S.thumbs.has(who + ':' + x.dataset.t3) && inView(x));
    if (!el) return;
    const id = el.dataset.t3, k = who + ':' + id;
    S.thumbs.set(k, ''); S.t3busy = true;
    window.Stage3D.thumb(who, id, 192, {alive:()=>!!S.h && onPage(S.h)}).then(url=>{ S.thumbs.set(k, url || 'x'); }, ()=>{ S.thumbs.set(k, 'x'); })
      .finally(()=>{ S.t3busy = false; const H = S.h; if (!H || !onPage(H)) return; const u = S.thumbs.get(k);
        for (let i = 0; i < 9 && u && u !== 'x'; i++) { const ph = H.find(`#lkb-app [data-t3="${id}"]`); if (!ph) break; ph.outerHTML = window.Stage3D.thumbImg(u, 'lkb-t3'); }
        thumbs(root, H); });
  }

  // ---- the draft -----------------------------------------------------------------------------------------------------------------
  function step(fn) {   // one change of the draft, with its Undo
    const n = S.n, before = JSON.stringify(S.look[n]);
    fn(S.look[n]);
    if (JSON.stringify(S.look[n]) === before) return false;
    window.PartWear?.settle(API, S.h, n, JSON.parse(before), S.look[n]);   // 2026-12-24 (one piece a place, whoever picked it; the look of before a whole body)
    if (JSON.stringify(S.look[n]) === before) return false;
    S.hist[n].push(before); if (S.hist[n].length > HIST) S.hist[n].shift(); S.redo[n] = []; S.msg = null; mark(n);
    return true;
  }
  // 2026-12-24 the 18+ switch goes off: its pieces leave both drafts and the steps behind them, so none is worn, named or written without being seen
  function drop18(h = S.h) {
    const L = listNow(), is = (n, [id, st]) => !!(S.extra[n].get(id)?.adult || (L?.at(id, st)?.card.flags & 1));
    for (const n of [0, 1]) {
      const strip = l => { let hit = false; for (const x of [l, l.kept]) if (x?.wear?.some(k=>is(n, k))) { x.wear = x.wear.filter(k=>!is(n, k)); hit = true; }
        if (hit && l.stack) { l.stack = l.stack.filter(id=>l.wear.some(k=>k[0] === id)); if (!l.stack.length) delete l.stack; } return hit; };
      const was = JSON.stringify(S.look[n]), bare = !!window.PartWear?.stripped?.(API, h, n); if (bare) window.PartWear.dressAgain(API, h, n, S.look[n]);   // (Clothes off is a card of the switch, too)
      if (strip(S.look[n]) || bare) { window.PartWear?.settle(API, h, n, JSON.parse(was), S.look[n]); mark(n); }
      for (const H of [S.hist[n], S.redo[n]]) for (let i = 0; i < H.length; i++) { const l = JSON.parse(H[i]); if (strip(l)) H[i] = JSON.stringify(l); }
      for (const [id, x] of [...S.extra[n]]) if (x.adult) S.extra[n].delete(id);
    }
  }
  // a piece on: what sits at its wardrobe place (or one the game never wears with it) goes; at most MAX_LOOK pieces.
  // 2.1.4 (the owner's screenshot: Lucia's Cuban Shirt and a crop top, both ticked): two pieces stay together only at two different
  // wardrobe places, which the game layers (a crop top at upper layer 2 under a shirt at upper layer 3: Save Garage's item data, the
  // hash database's slot names; Lucia's story look Heavy Lifting holds such a pair). A second piece at the SAME place replaces the
  // first: {off: [{id, why: 'same' | 'colour' | 'never', name}], unknown} tells the line. Tights and underwear may share their place
  // (the Outfit editor's TIGHTS UNDER UNDERWEAR: lay). A piece whose place is not known replaces nothing (never guessed; unknown)
  // 2026-12-24: the rule itself is ui/look-wear.js hits, the same for the figure, the save and this; o.stack: beside what sits at its place (Stack on top)
  function wearOn(h, n, look, id, state, o = {}) {
    if (skinKit(n, look, id, state)) return {off:[], unknown:false, name:npSay(h, 'csSkinMatch')};
    const X = C(h, n), x = X?.map.get(id), p = {...seat(h, n, id, state), stack:!!o.stack}, off = [];
    look.wear = look.wear.filter(([k, st])=>{
      const y = X?.map.get(k), s = seat(h, n, k, st), hit = LWR()?.hits(s, p, X?.fit) || '';
      const why = k === id ? 'again' : o.one && (look.person?.ids.includes(k) || o.suit?.includes(k)) ? '' : (x && y && y.t === x.t && !o.stack) || (s.card && s.card === p.card) ? 'colour' : hit === 'same' && x && y && y.t.name && y.t.name === x.t.name ? 'colour' : hit;   // (2026-12-23 the owner's PC: "Ankle Strap Stilettos took the place of Ankle Strap Stilettos": a colour of the same piece says nothing)
      if (why && why !== 'again') off.push({id:k, why, name:y?.t.name || k});
      return !why; });
    look.off = (look.off || []).filter(k=>k !== id);
    const pile = (look.stack || []).filter(k=>k !== id && look.wear.some(y=>y[0] === k)); if (o.stack) pile.push(id); if (pile.length) look.stack = pile; else delete look.stack;
    // 2.2.0: worn now in the same way already, with nothing in its place: it is no pick (unless only the picks stay on)
    const same = !look.bare && base(h, n).some(y=>y.id === id && y.state === state);
    if (!same && look.wear.length < MAX_LOOK) look.wear.push([id, state]);
    return {off, unknown:!p.slot && !p.place, name:about(h, n, id, state).name, ...(!same && !look.wear.some(k=>k[0] === id) ? {full:true} : {})};
  }
  // 2.1.4: what "Put in my save" sends: one piece a wardrobe place, the one picked last (a draft from before, My looks); a piece whose
  // place is not known stays (never guessed). {kits, off: [names]}
  function oneEach(h, n, wear) {
    const X = C(h, n), on = [], off = [], pile = new Set(S.look[n].stack || []);     // (2026-12-24: by the one rule, from the last pick back)
    for (const [id, state] of [...wear].reverse()) {
      const p = {...seat(h, n, id, state), ...(together(n, id) ? {one:true} : {})}, y = on.find(z=>['same', 'body'].includes(LWR()?.hits(p, z.p, X?.fit) || ''));
      if (y) off.unshift(X?.map.get(id)?.t.name || id); else on.unshift({k:[id, state], p:{...p, stack:pile.has(id)}});
    }
    const keep = new Set(on.map(z=>z.k[0])); return {kits:wear.filter(k=>keep.has(k[0])), off};
  }
  const wornOf = (h, n, t) => S.look[n].wear.find(([id])=>t.v.some(v=>v.id === id)) || null;
  const tileOf = (h, n, id) => { const x = C(h, n)?.map.get(id); return x && canV(x.v) ? x : null; };
  // a face: 2.2.0 the hair, tattoos and skin of others picked before stay on over it; a whole character takes none, and a ready look (fresh:
  // a number, an idea, a person or a code from elsewhere, an NPC from IDs) comes as it is
  const faceOn = (l, id, fresh = false) => { const n = S.look.indexOf(l) < 0 ? S.n : S.look.indexOf(l);
    if (id && fresh && S.h) { l.wear = l.wear.filter(k=>!LWR()?.SEATS?.heads.has(listAt(S.h, k[0], k[1], true)?.card.cat)); delete l.kept; }   // (2026-12-24: a ready person comes with their own head)
    if (l.face !== id || fresh) { l.take = null; l.skin = null; delete l.skinKits; }   // (2026-12-23 Take from this NPC: the parts a pasted code brings, for this face only; 2026-12-24 every new face brings its body colour)
    l.face = id; if (id && (fresh || lookOf(S.h, n, id)?.whole)) { l.hair = {}; l.parts = {}; l.sets = {tattoos:[], skin:[], nails:[]}; } if (id !== 'npc') l.npc = null; };   // ('npc': an NPC from IDs, its pieces in l.npc)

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
      why_unknown:'Not known here: it stays out', why_other:'Made for {other}', why_item:'Not a body or clothes piece',why_animal:'An animal piece: it can’t go on', why_shop:'Sold in shops: use the Tattoo editor', why_state:'A state no look uses',
      why_child:'Not offered', why_private:'Not offered', why_deco:'Part of the piece before it', why_many:'Too many pieces', why_whole:'Only as its own card in Character Swap',
      match:'This is {name}.', near:'Closest look: {name} ({p}% of its pieces).', useCard:'Use {name}', useNpc:'Use as my NPC', npcName:'NPC name', npcDefault:'My NPC',
      p_no_head:'Add a head (Face) to make an NPC.', p_own_head:'This is {who}’s own face. Add another character’s head.', p_two_heads:'Two heads: keep one.', p_two_eyes:'Two pairs of eyes: keep one.',
      p_two_hair:'Two hairstyles: keep one.', p_half_body:'Hands and feet go together.', p_many:'Too many pieces.',
      npcRow:'NPC from IDs', npcTag:'{n} pieces · goes in your save', putNpc:'the NPC {name}', npcFig:'The figure shows {who} with the NPC’s clothes. Face, hair and body show only in the game.',
      npcWarn:'Nobody has tried this NPC in the game yet. Keep a backup of your save.', myNpcs:'My NPCs', npcSave:'Save in My NPCs', npcSaved:'Saved in My NPCs (on this PC only).',
      npcNone:'No NPCs yet. Build one from IDs.', npcCopy:'Copy code', npcCopied:'Code copied. Share it with friends.', npcAdd:'Add a code', npcCodePh:'Paste an NPC code (XONPC1-…)',
      kerNote:'Saved NPCs from Kerosene (PC) or an NPC dump (PS5 menus) work too: paste the whole file.', kerOne:'Saved NPC: {name}', kerMany:'{n} saved NPCs here. Pick one:', npcCodeBad:'This is not an NPC code.', npcCodeTypo:'This code has a typo.', npcAdded:'Added to My NPCs.', npcFor:'For {who}', trial:'Trial',
      r_head:'Head', r_eyes:'Eyes', r_eyecaps:'Eye caps', r_teeth:'Teeth', r_brows:'Brows', r_lashes:'Lashes', r_hair:'Hairstyle', r_haircolour:'Hair colour', r_hands:'Hands', r_feet:'Feet', r_build:'Build', r_shape:'Body shape', r_complexion:'Skin tone', r_overlay:'Skin detail', r_decal:'Make-up or mark', r_skinset:'Skin', r_bodydecal:'Body mark', r_tattoo:'Tattoo', r_garment:'Clothes'},
    zh:{ids:'用 ID 制作', idsNote:'粘贴一个角色的部件 ID，就像玩家分享的那样（整条消息也可以）。每个 ID 会放进它的部分：脸、头发、身体、皮肤、纹身或衣服。',
      idsFind:'去哪里找 ID：', idsPaste:'在这里粘贴 ID，例如 0x9E2DD625', idsRead:'读取 ID', idsReading:'正在读取…', idsNone:'没有找到 ID。ID 有 8 个字母和数字，例如 0x9E2DD625。',
      idsFailed:'无法读取这些 ID。', idsSum:'{all} 个 ID 中有 {ok} 个可以用在 {who} 身上。', c_face:'脸', c_hair:'头发', c_body:'身体', c_skin:'皮肤', c_tattoos:'纹身', c_clothes:'衣服', c_out:'不能用',
      known:'已知：{list}', own:'{who} 自己的', game:'在游戏数据里', never:'没有在任何外观里见过', wear:'衣服',
      why_unknown:'这里不认识：不放进去', why_other:'为 {other} 制作', why_item:'不是身体或衣服部件',why_animal:'动物部件：不能穿上', why_shop:'商店有卖：请用纹身编辑器', why_state:'没有外观用这个状态',
      why_child:'不提供', why_private:'不提供', why_deco:'属于前一个部件', why_many:'部件太多', why_whole:'只能用角色互换里它自己的卡片',
      match:'这就是 {name}。', near:'最接近的外观：{name}（有它 {p}% 的部件）。', useCard:'使用 {name}', useNpc:'作为我的 NPC 使用', npcName:'NPC 名字', npcDefault:'我的 NPC',
      p_no_head:'加一个头（脸）才能做 NPC。', p_own_head:'这是 {who} 自己的脸。请加入其他角色的头。', p_two_heads:'有两个头：留一个。', p_two_eyes:'有两双眼睛：留一双。',
      p_two_hair:'有两个发型：留一个。', p_half_body:'手和脚要一起。', p_many:'部件太多。',
      npcRow:'用 ID 制作的 NPC', npcTag:'{n} 个部件 · 放进你的存档', putNpc:'NPC {name}', npcFig:'人物显示 {who} 穿着 NPC 的衣服。脸、头发和身体只在游戏里显示。',
      npcWarn:'还没有人在游戏里试过这个 NPC。请保留存档备份。', myNpcs:'我的 NPC', npcSave:'保存到我的 NPC', npcSaved:'已保存到我的 NPC（只在这台电脑上）。',
      npcNone:'还没有 NPC。用 ID 制作一个。', npcCopy:'复制代码', npcCopied:'代码已复制。分享给朋友吧。', npcAdd:'添加代码', npcCodePh:'粘贴 NPC 代码（XONPC1-…）',
      kerNote:'Kerosene（PC）保存的 NPC 或 NPC 导出文件（PS5 菜单）也可以：粘贴整个文件。', kerOne:'保存的 NPC：{name}', kerMany:'这里有 {n} 个保存的 NPC。选一个：', npcCodeBad:'这不是 NPC 代码。', npcCodeTypo:'这个代码有错字。', npcAdded:'已添加到我的 NPC。', npcFor:'给 {who}', trial:'试用',
      r_head:'头部', r_eyes:'眼睛', r_eyecaps:'眼部', r_teeth:'牙齿', r_brows:'眉毛', r_lashes:'睫毛', r_hair:'发型', r_haircolour:'发色', r_hands:'手', r_feet:'脚', r_build:'体格', r_shape:'身体形状', r_complexion:'肤色', r_overlay:'皮肤细节', r_decal:'妆容或痕迹', r_skinset:'皮肤', r_bodydecal:'身体痕迹', r_tattoo:'纹身', r_garment:'衣服'},
    'zh-TW':{ids:'用 ID 製作', idsNote:'貼上一個角色的部件 ID，就像玩家分享的那樣（整則訊息也可以）。每個 ID 會放進它的部分：臉、頭髮、身體、皮膚、刺青或衣服。',
      idsFind:'去哪裡找 ID：', idsPaste:'在這裡貼上 ID，例如 0x9E2DD625', idsRead:'讀取 ID', idsReading:'正在讀取…', idsNone:'沒有找到 ID。ID 有 8 個字母和數字，例如 0x9E2DD625。',
      idsFailed:'無法讀取這些 ID。', idsSum:'{all} 個 ID 中有 {ok} 個可以用在 {who} 身上。', c_face:'臉', c_hair:'頭髮', c_body:'身體', c_skin:'皮膚', c_tattoos:'刺青', c_clothes:'衣服', c_out:'不能用',
      known:'已知：{list}', own:'{who} 自己的', game:'在遊戲資料裡', never:'沒有在任何外觀裡見過', wear:'衣服',
      why_unknown:'這裡不認識：不放進去', why_other:'為 {other} 製作', why_item:'不是身體或衣服部件',why_animal:'動物部件：不能穿上', why_shop:'商店有賣：請用刺青編輯器', why_state:'沒有外觀用這個狀態',
      why_child:'不提供', why_private:'不提供', why_deco:'屬於前一個部件', why_many:'部件太多', why_whole:'只能用角色互換裡它自己的卡片',
      match:'這就是 {name}。', near:'最接近的外觀：{name}（有它 {p}% 的部件）。', useCard:'使用 {name}', useNpc:'作為我的 NPC 使用', npcName:'NPC 名字', npcDefault:'我的 NPC',
      p_no_head:'加一個頭（臉）才能做 NPC。', p_own_head:'這是 {who} 自己的臉。請加入其他角色的頭。', p_two_heads:'有兩個頭：留一個。', p_two_eyes:'有兩雙眼睛：留一雙。',
      p_two_hair:'有兩個髮型：留一個。', p_half_body:'手和腳要一起。', p_many:'部件太多。',
      npcRow:'用 ID 製作的 NPC', npcTag:'{n} 個部件 · 放進你的存檔', putNpc:'NPC {name}', npcFig:'人物顯示 {who} 穿著 NPC 的衣服。臉、頭髮和身體只在遊戲裡顯示。',
      npcWarn:'還沒有人在遊戲裡試過這個 NPC。請保留存檔備份。', myNpcs:'我的 NPC', npcSave:'儲存到我的 NPC', npcSaved:'已儲存到我的 NPC（只在這台電腦上）。',
      npcNone:'還沒有 NPC。用 ID 製作一個。', npcCopy:'複製代碼', npcCopied:'代碼已複製。分享給朋友吧。', npcAdd:'加入代碼', npcCodePh:'貼上 NPC 代碼（XONPC1-…）',
      kerNote:'Kerosene（PC）儲存的 NPC 或 NPC 匯出檔（PS5 選單）也可以：貼上整個檔案。', kerOne:'儲存的 NPC：{name}', kerMany:'這裡有 {n} 個儲存的 NPC。選一個：', npcCodeBad:'這不是 NPC 代碼。', npcCodeTypo:'這個代碼有錯字。', npcAdded:'已加入我的 NPC。', npcFor:'給 {who}', trial:'試用',
      r_head:'頭部', r_eyes:'眼睛', r_eyecaps:'眼部', r_teeth:'牙齒', r_brows:'眉毛', r_lashes:'睫毛', r_hair:'髮型', r_haircolour:'髮色', r_hands:'手', r_feet:'腳', r_build:'體格', r_shape:'身體形狀', r_complexion:'膚色', r_overlay:'皮膚細節', r_decal:'妝容或痕跡', r_skinset:'皮膚', r_bodydecal:'身體痕跡', r_tattoo:'刺青', r_garment:'衣服'},
    ja:{ids:'ID から作る', idsNote:'キャラクターのパーツ ID を貼り付けます。プレイヤーが共有する形のままで大丈夫です（メッセージ全体も OK）。各 ID は顔、髪、体、肌、タトゥー、服に分けられます。',
      idsFind:'ID の探し方：', idsPaste:'ここに ID を貼り付け（例：0x9E2DD625）', idsRead:'ID を読む', idsReading:'読み込み中…', idsNone:'ID が見つかりません。ID は 0x9E2DD625 のような 8 文字の英数字です。',
      idsFailed:'ID を読めませんでした。', idsSum:'{all} 個の ID のうち {ok} 個を {who} に使えます。', c_face:'顔', c_hair:'髪', c_body:'体', c_skin:'肌', c_tattoos:'タトゥー', c_clothes:'服', c_out:'使えない',
      known:'既知：{list}', own:'{who} 自身のもの', game:'ゲームのデータにある', never:'どのルックにもない', wear:'服',
      why_unknown:'ここでは不明：入れません', why_other:'{other} 用', why_item:'体や服のパーツではありません',why_animal:'動物のパーツです：着けられません', why_shop:'店で売っています：タトゥーエディターで', why_state:'どのルックも使わない状態',
      why_child:'対象外', why_private:'対象外', why_deco:'前のパーツの一部', why_many:'パーツが多すぎます', why_whole:'キャラクター入れ替えの自分のカードでのみ使えます',
      match:'これは {name} です。', near:'いちばん近いルック：{name}（パーツの {p}%）。', useCard:'{name} を使う', useNpc:'自分の NPC として使う', npcName:'NPC の名前', npcDefault:'自分の NPC',
      p_no_head:'NPC にするには頭（顔）を入れてください。', p_own_head:'これは {who} 自身の顔です。ほかのキャラクターの頭を入れてください。', p_two_heads:'頭が 2 つあります：1 つにしてください。', p_two_eyes:'目が 2 組あります：1 組にしてください。',
      p_two_hair:'髪型が 2 つあります：1 つにしてください。', p_half_body:'手と足はセットです。', p_many:'パーツが多すぎます。',
      npcRow:'ID から作った NPC', npcTag:'パーツ {n} 個 · セーブに入ります', putNpc:'NPC {name}', npcFig:'人形は NPC の服を着た {who} を表示します。顔、髪、体はゲームの中でだけ表示されます。',
      npcWarn:'この NPC はまだ誰もゲームで試していません。セーブのバックアップを残してください。', myNpcs:'自分の NPC', npcSave:'自分の NPC に保存', npcSaved:'自分の NPC に保存しました（この PC だけ）。',
      npcNone:'NPC はまだありません。ID から作ってください。', npcCopy:'コードをコピー', npcCopied:'コードをコピーしました。友だちと共有できます。', npcAdd:'コードを追加', npcCodePh:'NPC コードを貼り付け（XONPC1-…）',
      kerNote:'Kerosene（PC）の保存 NPC や NPC ダンプ（PS5 メニュー）も使えます：ファイルごと貼り付けてください。', kerOne:'保存された NPC：{name}', kerMany:'保存された NPC が {n} 人います。1 人選んでください：', npcCodeBad:'NPC コードではありません。', npcCodeTypo:'このコードには打ち間違いがあります。', npcAdded:'自分の NPC に追加しました。', npcFor:'{who} 用', trial:'お試し',
      r_head:'頭', r_eyes:'目', r_eyecaps:'目のパーツ', r_teeth:'歯', r_brows:'眉', r_lashes:'まつげ', r_hair:'髪型', r_haircolour:'髪の色', r_hands:'手', r_feet:'足', r_build:'体格', r_shape:'体の形', r_complexion:'肌の色', r_overlay:'肌の細部', r_decal:'メイクや跡', r_skinset:'肌', r_bodydecal:'体の跡', r_tattoo:'タトゥー', r_garment:'服'},
    ko:{ids:'ID로 만들기', idsNote:'캐릭터의 부품 ID를 붙여 넣으세요. 플레이어가 공유한 그대로 괜찮아요(메시지 전체도 돼요). 각 ID는 얼굴, 머리, 몸, 피부, 문신, 옷으로 나뉘어요.',
      idsFind:'ID 찾는 곳:', idsPaste:'여기에 ID를 붙여 넣으세요 (예: 0x9E2DD625)', idsRead:'ID 읽기', idsReading:'읽는 중…', idsNone:'ID를 찾지 못했어요. ID는 0x9E2DD625처럼 글자와 숫자 8개예요.',
      idsFailed:'ID를 읽을 수 없어요.', idsSum:'ID {all}개 중 {ok}개를 {who}에게 쓸 수 있어요.', c_face:'얼굴', c_hair:'머리', c_body:'몸', c_skin:'피부', c_tattoos:'문신', c_clothes:'옷', c_out:'쓸 수 없음',
      known:'알려짐: {list}', own:'{who} 본인 것', game:'게임 데이터에 있음', never:'어떤 룩에도 없음', wear:'옷',
      why_unknown:'여기서 모름: 넣지 않아요', why_other:'{other}용', why_item:'몸이나 옷 부품이 아니에요',why_animal:'동물 부품이에요: 입힐 수 없어요', why_shop:'상점에서 팔아요: 문신 편집기를 쓰세요', why_state:'어떤 룩도 쓰지 않는 상태',
      why_child:'제공 안 함', why_private:'제공 안 함', why_deco:'앞 부품의 일부', why_many:'부품이 너무 많아요', why_whole:'캐릭터 교체의 자기 카드로만 쓸 수 있어요',
      match:'이건 {name}예요.', near:'가장 가까운 룩: {name} (부품의 {p}%).', useCard:'{name} 사용', useNpc:'내 NPC로 사용', npcName:'NPC 이름', npcDefault:'내 NPC',
      p_no_head:'NPC를 만들려면 머리(얼굴)를 넣으세요.', p_own_head:'{who} 본인의 얼굴이에요. 다른 캐릭터의 머리를 넣으세요.', p_two_heads:'머리가 두 개예요: 하나만 남기세요.', p_two_eyes:'눈이 두 쌍이에요: 한 쌍만 남기세요.',
      p_two_hair:'헤어스타일이 두 개예요: 하나만 남기세요.', p_half_body:'손과 발은 함께 가요.', p_many:'부품이 너무 많아요.',
      npcRow:'ID로 만든 NPC', npcTag:'부품 {n}개 · 세이브에 들어가요', putNpc:'NPC {name}', npcFig:'인형은 NPC의 옷을 입은 {who}를 보여 줘요. 얼굴, 머리, 몸은 게임에서만 보여요.',
      npcWarn:'아직 아무도 이 NPC를 게임에서 해 보지 않았어요. 세이브 백업을 남겨 두세요.', myNpcs:'내 NPC', npcSave:'내 NPC에 저장', npcSaved:'내 NPC에 저장했어요 (이 PC에만).',
      npcNone:'아직 NPC가 없어요. ID로 하나 만들어 보세요.', npcCopy:'코드 복사', npcCopied:'코드를 복사했어요. 친구와 공유하세요.', npcAdd:'코드 추가', npcCodePh:'NPC 코드를 붙여 넣으세요 (XONPC1-…)',
      kerNote:'Kerosene(PC)의 저장된 NPC나 NPC 덤프(PS5 메뉴)도 돼요: 파일 전체를 붙여 넣으세요.', kerOne:'저장된 NPC: {name}', kerMany:'저장된 NPC가 {n}명 있어요. 한 명을 고르세요:', npcCodeBad:'NPC 코드가 아니에요.', npcCodeTypo:'이 코드에 오타가 있어요.', npcAdded:'내 NPC에 추가했어요.', npcFor:'{who}용', trial:'시험판',
      r_head:'머리', r_eyes:'눈', r_eyecaps:'눈 부품', r_teeth:'치아', r_brows:'눈썹', r_lashes:'속눈썹', r_hair:'헤어스타일', r_haircolour:'머리 색', r_hands:'손', r_feet:'발', r_build:'체격', r_shape:'몸 모양', r_complexion:'피부색', r_overlay:'피부 디테일', r_decal:'메이크업이나 자국', r_skinset:'피부', r_bodydecal:'몸 자국', r_tattoo:'문신', r_garment:'옷'},
    es:{ids:'Crear con IDs', idsNote:'Pega los IDs de las piezas de un personaje, tal como los comparten los jugadores (un mensaje entero vale). Cada ID va a su parte: Cara, Pelo, Cuerpo, Piel, Tatuajes o Ropa.',
      idsFind:'Dónde encontrar IDs:', idsPaste:'Pega aquí los IDs, como 0x9E2DD625', idsRead:'Leer los IDs', idsReading:'Leyendo…', idsNone:'No hay ningún ID. Un ID tiene 8 letras y números, como 0x9E2DD625.',
      idsFailed:'No se pudieron leer los IDs.', idsSum:'{ok} de {all} IDs pueden ir en {who}.', c_face:'Cara', c_hair:'Pelo', c_body:'Cuerpo', c_skin:'Piel', c_tattoos:'Tatuajes', c_clothes:'Ropa', c_out:'No se puede usar',
      known:'Conocido: {list}', own:'Propio de {who}', game:'En los datos del juego', never:'No visto en ningún look', wear:'Ropa',
      why_unknown:'No se conoce aquí: se queda fuera', why_other:'Hecho para {other}', why_item:'No es una pieza de cuerpo ni de ropa',why_animal:'Pieza de animal: no se puede poner', why_shop:'Se vende en tiendas: usa el editor de tatuajes', why_state:'Un estado que ningún look usa',
      why_child:'No disponible', why_private:'No disponible', why_deco:'Parte de la pieza anterior', why_many:'Demasiadas piezas', why_whole:'Solo con su propia tarjeta en Cambio de personaje',
      match:'Es {name}.', near:'Look más parecido: {name} ({p}% de sus piezas).', useCard:'Usar {name}', useNpc:'Usar como mi NPC', npcName:'Nombre del NPC', npcDefault:'Mi NPC',
      p_no_head:'Añade una cabeza (Cara) para hacer un NPC.', p_own_head:'Es la cara de {who}. Añade la cabeza de otro personaje.', p_two_heads:'Dos cabezas: deja una.', p_two_eyes:'Dos pares de ojos: deja uno.',
      p_two_hair:'Dos peinados: deja uno.', p_half_body:'Manos y pies van juntos.', p_many:'Demasiadas piezas.',
      npcRow:'NPC hecho con IDs', npcTag:'{n} piezas · va en tu partida', putNpc:'el NPC {name}', npcFig:'La figura muestra a {who} con la ropa del NPC. La cara, el pelo y el cuerpo solo se ven en el juego.',
      npcWarn:'Nadie ha probado aún este NPC en el juego. Guarda una copia de tu partida.', myNpcs:'Mis NPC', npcSave:'Guardar en Mis NPC', npcSaved:'Guardado en Mis NPC (solo en este PC).',
      npcNone:'Aún no hay NPC. Crea uno con IDs.', npcCopy:'Copiar código', npcCopied:'Código copiado. Compártelo con tus amigos.', npcAdd:'Añadir un código', npcCodePh:'Pega un código de NPC (XONPC1-…)',
      kerNote:'También sirven los NPC guardados de Kerosene (PC) o un volcado de NPC (menús de PS5): pega el archivo entero.', kerOne:'NPC guardado: {name}', kerMany:'Hay {n} NPC guardados. Elige uno:', npcCodeBad:'No es un código de NPC.', npcCodeTypo:'Este código tiene un error.', npcAdded:'Añadido a Mis NPC.', npcFor:'Para {who}', trial:'Prueba',
      r_head:'Cabeza', r_eyes:'Ojos', r_eyecaps:'Párpados', r_teeth:'Dientes', r_brows:'Cejas', r_lashes:'Pestañas', r_hair:'Peinado', r_haircolour:'Color de pelo', r_hands:'Manos', r_feet:'Pies', r_build:'Complexión', r_shape:'Forma del cuerpo', r_complexion:'Tono de piel', r_overlay:'Detalle de piel', r_decal:'Maquillaje o marca', r_skinset:'Piel', r_bodydecal:'Marca del cuerpo', r_tattoo:'Tatuaje', r_garment:'Ropa'},
    'pt-BR':{ids:'Criar com IDs', idsNote:'Cole os IDs das peças de um personagem, do jeito que os jogadores compartilham (uma mensagem inteira serve). Cada ID vai para a sua parte: Rosto, Cabelo, Corpo, Pele, Tatuagens ou Roupas.',
      idsFind:'Onde achar IDs:', idsPaste:'Cole os IDs aqui, como 0x9E2DD625', idsRead:'Ler os IDs', idsReading:'Lendo…', idsNone:'Nenhum ID encontrado. Um ID tem 8 letras e números, como 0x9E2DD625.',
      idsFailed:'Não deu para ler os IDs.', idsSum:'{ok} de {all} IDs podem ir em {who}.', c_face:'Rosto', c_hair:'Cabelo', c_body:'Corpo', c_skin:'Pele', c_tattoos:'Tatuagens', c_clothes:'Roupas', c_out:'Não dá para usar',
      known:'Conhecido: {list}', own:'Da própria {who}', game:'Nos dados do jogo', never:'Nunca visto em um visual', wear:'Roupas',
      why_unknown:'Não é conhecido aqui: fica de fora', why_other:'Feito para {other}', why_item:'Não é peça de corpo nem de roupa',why_animal:'Peça de animal: não dá para colocar', why_shop:'Vendido em lojas: use o editor de tatuagens', why_state:'Um estado que nenhum visual usa',
      why_child:'Não oferecido', why_private:'Não oferecido', why_deco:'Parte da peça anterior', why_many:'Peças demais', why_whole:'Só com o próprio cartão em Troca de personagem',
      match:'É {name}.', near:'Visual mais parecido: {name} ({p}% das peças).', useCard:'Usar {name}', useNpc:'Usar como meu NPC', npcName:'Nome do NPC', npcDefault:'Meu NPC',
      p_no_head:'Adicione uma cabeça (Rosto) para fazer um NPC.', p_own_head:'É o rosto de {who}. Adicione a cabeça de outro personagem.', p_two_heads:'Duas cabeças: deixe uma.', p_two_eyes:'Dois pares de olhos: deixe um.',
      p_two_hair:'Dois penteados: deixe um.', p_half_body:'Mãos e pés vão juntos.', p_many:'Peças demais.',
      npcRow:'NPC feito com IDs', npcTag:'{n} peças · vai no seu save', putNpc:'o NPC {name}', npcFig:'A figura mostra {who} com as roupas do NPC. Rosto, cabelo e corpo só aparecem no jogo.',
      npcWarn:'Ninguém testou este NPC no jogo ainda. Guarde um backup do seu save.', myNpcs:'Meus NPCs', npcSave:'Salvar em Meus NPCs', npcSaved:'Salvo em Meus NPCs (só neste PC).',
      npcNone:'Ainda não há NPCs. Crie um com IDs.', npcCopy:'Copiar código', npcCopied:'Código copiado. Compartilhe com os amigos.', npcAdd:'Adicionar um código', npcCodePh:'Cole um código de NPC (XONPC1-…)',
      kerNote:'NPCs salvos do Kerosene (PC) ou um dump de NPC (menus de PS5) também servem: cole o arquivo inteiro.', kerOne:'NPC salvo: {name}', kerMany:'Há {n} NPCs salvos aqui. Escolha um:', npcCodeBad:'Isto não é um código de NPC.', npcCodeTypo:'Este código tem um erro de digitação.', npcAdded:'Adicionado a Meus NPCs.', npcFor:'Para {who}', trial:'Teste',
      r_head:'Cabeça', r_eyes:'Olhos', r_eyecaps:'Pálpebras', r_teeth:'Dentes', r_brows:'Sobrancelhas', r_lashes:'Cílios', r_hair:'Penteado', r_haircolour:'Cor do cabelo', r_hands:'Mãos', r_feet:'Pés', r_build:'Porte', r_shape:'Forma do corpo', r_complexion:'Tom de pele', r_overlay:'Detalhe da pele', r_decal:'Maquiagem ou marca', r_skinset:'Pele', r_bodydecal:'Marca no corpo', r_tattoo:'Tatuagem', r_garment:'Roupas'},
    de:{ids:'Aus IDs bauen', idsNote:'Füge die Teile-IDs eines Charakters ein, so wie Spieler sie teilen (eine ganze Nachricht geht auch). Jede ID kommt in ihren Teil: Gesicht, Haare, Körper, Haut, Tattoos oder Kleidung.',
      idsFind:'Wo es IDs gibt:', idsPaste:'IDs hier einfügen, z. B. 0x9E2DD625', idsRead:'IDs lesen', idsReading:'Wird gelesen…', idsNone:'Keine ID gefunden. Eine ID hat 8 Buchstaben und Ziffern, z. B. 0x9E2DD625.',
      idsFailed:'Die IDs konnten nicht gelesen werden.', idsSum:'{ok} von {all} IDs passen zu {who}.', c_face:'Gesicht', c_hair:'Haare', c_body:'Körper', c_skin:'Haut', c_tattoos:'Tattoos', c_clothes:'Kleidung', c_out:'Nicht nutzbar',
      known:'Bekannt: {list}', own:'Von {who} selbst', game:'In den Daten des Spiels', never:'In keinem Look gesehen', wear:'Kleidung',
      why_unknown:'Hier unbekannt: bleibt draußen', why_other:'Für {other} gemacht', why_item:'Kein Körper- oder Kleidungsteil',why_animal:'Tierteil: kann nicht angezogen werden', why_shop:'Im Laden zu kaufen: nimm den Tattoo-Editor', why_state:'Ein Zustand, den kein Look nutzt',
      why_child:'Nicht angeboten', why_private:'Nicht angeboten', why_deco:'Teil des Teils davor', why_many:'Zu viele Teile', why_whole:'Nur mit seiner eigenen Karte unter Charaktertausch',
      match:'Das ist {name}.', near:'Ähnlichster Look: {name} ({p} % seiner Teile).', useCard:'{name} nehmen', useNpc:'Als meinen NPC nehmen', npcName:'Name des NPC', npcDefault:'Mein NPC',
      p_no_head:'Füge einen Kopf (Gesicht) hinzu, um einen NPC zu bauen.', p_own_head:'Das ist das eigene Gesicht von {who}. Füge den Kopf eines anderen Charakters hinzu.', p_two_heads:'Zwei Köpfe: behalte einen.', p_two_eyes:'Zwei Paar Augen: behalte eins.',
      p_two_hair:'Zwei Frisuren: behalte eine.', p_half_body:'Hände und Füße gehören zusammen.', p_many:'Zu viele Teile.',
      npcRow:'NPC aus IDs', npcTag:'{n} Teile · kommt in deinen Spielstand', putNpc:'den NPC {name}', npcFig:'Die Figur zeigt {who} mit der Kleidung des NPC. Gesicht, Haare und Körper zeigen sich nur im Spiel.',
      npcWarn:'Diesen NPC hat noch niemand im Spiel probiert. Behalte eine Sicherung deines Spielstands.', myNpcs:'Meine NPCs', npcSave:'In Meine NPCs speichern', npcSaved:'In Meine NPCs gespeichert (nur auf diesem PC).',
      npcNone:'Noch keine NPCs. Bau einen aus IDs.', npcCopy:'Code kopieren', npcCopied:'Code kopiert. Teile ihn mit Freunden.', npcAdd:'Code hinzufügen', npcCodePh:'NPC-Code einfügen (XONPC1-…)',
      kerNote:'Gespeicherte NPCs aus Kerosene (PC) oder ein NPC-Dump (PS5-Menüs) gehen auch: füge die ganze Datei ein.', kerOne:'Gespeicherter NPC: {name}', kerMany:'Hier sind {n} gespeicherte NPCs. Wähle einen:', npcCodeBad:'Das ist kein NPC-Code.', npcCodeTypo:'Dieser Code hat einen Tippfehler.', npcAdded:'Zu Meine NPCs hinzugefügt.', npcFor:'Für {who}', trial:'Test',
      r_head:'Kopf', r_eyes:'Augen', r_eyecaps:'Augenlider', r_teeth:'Zähne', r_brows:'Augenbrauen', r_lashes:'Wimpern', r_hair:'Frisur', r_haircolour:'Haarfarbe', r_hands:'Hände', r_feet:'Füße', r_build:'Statur', r_shape:'Körperform', r_complexion:'Hautton', r_overlay:'Hautdetail', r_decal:'Make-up oder Mal', r_skinset:'Haut', r_bodydecal:'Körpermal', r_tattoo:'Tätowierung', r_garment:'Kleidung'},
    fr:{ids:'Créer avec des ID', idsNote:'Collez les ID des pièces d’un personnage, tels que les joueurs les partagent (un message entier convient). Chaque ID va dans sa partie : Visage, Cheveux, Corps, Peau, Tatouages ou Vêtements.',
      idsFind:'Où trouver des ID :', idsPaste:'Collez les ID ici, comme 0x9E2DD625', idsRead:'Lire les ID', idsReading:'Lecture…', idsNone:'Aucun ID trouvé. Un ID a 8 lettres et chiffres, comme 0x9E2DD625.',
      idsFailed:'Les ID n’ont pas pu être lus.', idsSum:'{ok} ID sur {all} peuvent aller sur {who}.', c_face:'Visage', c_hair:'Cheveux', c_body:'Corps', c_skin:'Peau', c_tattoos:'Tatouages', c_clothes:'Vêtements', c_out:'Inutilisable',
      known:'Connu : {list}', own:'À {who}', game:'Dans les données du jeu', never:'Jamais vu dans un look', wear:'Vêtements',
      why_unknown:'Inconnu ici : reste dehors', why_other:'Fait pour {other}', why_item:'Pas une pièce de corps ni de vêtement',why_animal:'Pièce d’animal : impossible de la mettre', why_shop:'Vendu en boutique : utilisez l’éditeur de tatouages', why_state:'Un état qu’aucun look n’utilise',
      why_child:'Non proposé', why_private:'Non proposé', why_deco:'Partie de la pièce d’avant', why_many:'Trop de pièces', why_whole:'Seulement avec sa propre carte dans Échange de personnage',
      match:'C’est {name}.', near:'Look le plus proche : {name} ({p} % de ses pièces).', useCard:'Prendre {name}', useNpc:'Prendre comme mon PNJ', npcName:'Nom du PNJ', npcDefault:'Mon PNJ',
      p_no_head:'Ajoutez une tête (Visage) pour faire un PNJ.', p_own_head:'C’est le visage de {who}. Ajoutez la tête d’un autre personnage.', p_two_heads:'Deux têtes : gardez-en une.', p_two_eyes:'Deux paires d’yeux : gardez-en une.',
      p_two_hair:'Deux coiffures : gardez-en une.', p_half_body:'Les mains et les pieds vont ensemble.', p_many:'Trop de pièces.',
      npcRow:'PNJ fait d’ID', npcTag:'{n} pièces · va dans votre sauvegarde', putNpc:'le PNJ {name}', npcFig:'La figurine montre {who} avec les vêtements du PNJ. Le visage, les cheveux et le corps ne se voient qu’en jeu.',
      npcWarn:'Personne n’a encore essayé ce PNJ en jeu. Gardez une copie de votre sauvegarde.', myNpcs:'Mes PNJ', npcSave:'Enregistrer dans Mes PNJ', npcSaved:'Enregistré dans Mes PNJ (sur ce PC seulement).',
      npcNone:'Pas encore de PNJ. Créez-en un avec des ID.', npcCopy:'Copier le code', npcCopied:'Code copié. Partagez-le avec vos amis.', npcAdd:'Ajouter un code', npcCodePh:'Collez un code de PNJ (XONPC1-…)',
      kerNote:'Les PNJ enregistrés de Kerosene (PC) ou un dump de PNJ (menus PS5) marchent aussi : collez le fichier entier.', kerOne:'PNJ enregistré : {name}', kerMany:'{n} PNJ enregistrés ici. Choisissez-en un :', npcCodeBad:'Ce n’est pas un code de PNJ.', npcCodeTypo:'Ce code contient une faute.', npcAdded:'Ajouté à Mes PNJ.', npcFor:'Pour {who}', trial:'Essai',
      r_head:'Tête', r_eyes:'Yeux', r_eyecaps:'Paupières', r_teeth:'Dents', r_brows:'Sourcils', r_lashes:'Cils', r_hair:'Coiffure', r_haircolour:'Couleur des cheveux', r_hands:'Mains', r_feet:'Pieds', r_build:'Carrure', r_shape:'Forme du corps', r_complexion:'Teint', r_overlay:'Détail de peau', r_decal:'Maquillage ou marque', r_skinset:'Peau', r_bodydecal:'Marque du corps', r_tattoo:'Tatouage', r_garment:'Vêtements'},
    ru:{ids:'Собрать из ID', idsNote:'Вставьте ID деталей персонажа так, как ими делятся игроки (можно целое сообщение). Каждый ID попадёт в свою часть: лицо, волосы, тело, кожа, тату или одежда.',
      idsFind:'Где найти ID:', idsPaste:'Вставьте ID сюда, например 0x9E2DD625', idsRead:'Прочитать ID', idsReading:'Читаем…', idsNone:'ID не найдено. ID — это 8 букв и цифр, например 0x9E2DD625.',
      idsFailed:'Не удалось прочитать ID.', idsSum:'Для {who} подходит {ok} из {all} ID.', c_face:'Лицо', c_hair:'Волосы', c_body:'Тело', c_skin:'Кожа', c_tattoos:'Тату', c_clothes:'Одежда', c_out:'Нельзя использовать',
      known:'Известно: {list}', own:'Своё у {who}', game:'Есть в данных игры', never:'Не встречалось ни в одном образе', wear:'Одежда',
      why_unknown:'Здесь неизвестно: не добавляется', why_other:'Сделано для {other}', why_item:'Не деталь тела или одежды',why_animal:'Деталь животного: её нельзя надеть', why_shop:'Продаётся в магазинах: используйте редактор тату', why_state:'Состояние, которое не использует ни один образ',
      why_child:'Не предлагается', why_private:'Не предлагается', why_deco:'Часть предыдущей детали', why_many:'Слишком много деталей', why_whole:'Только своей карточкой в разделе «Смена персонажа»',
      match:'Это {name}.', near:'Самый похожий образ: {name} ({p}% его деталей).', useCard:'Взять {name}', useNpc:'Сделать моим NPC', npcName:'Имя NPC', npcDefault:'Мой NPC',
      p_no_head:'Добавьте голову (лицо), чтобы сделать NPC.', p_own_head:'Это собственное лицо {who}. Добавьте голову другого персонажа.', p_two_heads:'Две головы: оставьте одну.', p_two_eyes:'Две пары глаз: оставьте одну.',
      p_two_hair:'Две причёски: оставьте одну.', p_half_body:'Руки и ноги идут вместе.', p_many:'Слишком много деталей.',
      npcRow:'NPC из ID', npcTag:'Деталей: {n} · попадёт в сохранение', putNpc:'NPC {name}', npcFig:'Фигура показывает {who} в одежде NPC. Лицо, волосы и тело видны только в игре.',
      npcWarn:'Этот NPC ещё никто не пробовал в игре. Сохраните копию своего сохранения.', myNpcs:'Мои NPC', npcSave:'Сохранить в «Мои NPC»', npcSaved:'Сохранено в «Мои NPC» (только на этом ПК).',
      npcNone:'Пока нет NPC. Соберите его из ID.', npcCopy:'Копировать код', npcCopied:'Код скопирован. Поделитесь им с друзьями.', npcAdd:'Добавить код', npcCodePh:'Вставьте код NPC (XONPC1-…)',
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
    en:{applyNext:'Then press {button} and upload.', keep:'Keep in My looks', keepNote:'For later, on this PC. It does not change your save.',
      dressWith:'With {name}’s clothes', dressWithBody:'With {name}’s own body', dressBodyHe:'His own clothes, made for his body.', dressBodyShe:'Her own clothes, made for her body.',
      dressOwnHe:'His own body, without your clothes.', dressOwnShe:'Her own body, without your clothes.', dressFaceHe:'His own clothes go on too.', dressFaceShe:'Her own clothes go on too.',
      dressKeepBody:'Your clothes stay. They may not fit this body.', dressKeepFace:'Only face and hair. Your clothes stay.',
      dressFitAll:'Their clothes: all can show ({m}).', dressFitSome:'Their clothes: {n} of {m} can show. No drawing data for the rest ({left}), so your own clothes stay there.', dressFitNone:'Their clothes: none can show ({m} without drawing data), so you keep your own clothes.',
      aLock:'Lock', aLocked:'Locked', aRemove:'Remove', aFav:'Favourite', foldN:'{n} parts', foldHits:'{n} found'},
    zh:{applyNext:'然后按“{button}”，再传回。', keep:'保存到我的造型', keepNote:'留着以后用，只在这台电脑上。不会改变你的存档。',
      dressWith:'穿{name}的衣服', dressWithBody:'用{name}自己的身体', dressBodyHe:'他自己的衣服，为他的身体做的。', dressBodyShe:'她自己的衣服，为她的身体做的。',
      dressOwnHe:'他自己的身体，不穿你的衣服。', dressOwnShe:'她自己的身体，不穿你的衣服。', dressFaceHe:'他自己的衣服也一起穿上。', dressFaceShe:'她自己的衣服也一起穿上。',
      dressKeepBody:'你的衣服保留。可能不合这个身体。', dressKeepFace:'只换脸和头发。你的衣服保留。',
      dressFitAll:'他们的衣服：{m} 件都能显示。', dressFitSome:'他们的衣服：{m} 件中有 {n} 件能显示。另外 {left} 件没有绘制数据，那里会保留你自己的衣服。', dressFitNone:'他们的衣服：{m} 件都不能显示（没有绘制数据），所以你保留自己的衣服。',
      aLock:'锁定', aLocked:'已锁定', aRemove:'移除', aFav:'收藏', foldN:'{n} 个部件', foldHits:'找到 {n} 个'},
    'zh-TW':{applyNext:'然後按「{button}」，再傳回。', keep:'儲存到我的造型', keepNote:'留著以後用，只在這台電腦上。不會改變你的存檔。',
      dressWith:'穿{name}的衣服', dressWithBody:'用{name}自己的身體', dressBodyHe:'他自己的衣服，為他的身體做的。', dressBodyShe:'她自己的衣服，為她的身體做的。',
      dressOwnHe:'他自己的身體，不穿你的衣服。', dressOwnShe:'她自己的身體，不穿你的衣服。', dressFaceHe:'他自己的衣服也一起穿上。', dressFaceShe:'她自己的衣服也一起穿上。',
      dressKeepBody:'你的衣服保留。可能不合這個身體。', dressKeepFace:'只換臉和頭髮。你的衣服保留。',
      dressFitAll:'他們的衣服：{m} 件都能顯示。', dressFitSome:'他們的衣服：{m} 件中有 {n} 件能顯示。另外 {left} 件沒有繪製資料，那裡會保留你自己的衣服。', dressFitNone:'他們的衣服：{m} 件都不能顯示（沒有繪製資料），所以你保留自己的衣服。',
      aLock:'鎖定', aLocked:'已鎖定', aRemove:'移除', aFav:'收藏', foldN:'{n} 個部件', foldHits:'找到 {n} 個'},
    ja:{applyNext:'そのあと「{button}」を押して転送してください。', keep:'マイルックに保存', keepNote:'あとで使うために、この PC だけに残します。セーブは変わりません。',
      dressWith:'{name}の服を着る', dressWithBody:'{name}専用の体にする', dressBodyHe:'この体に合わせて作られた、彼自身の服です。', dressBodyShe:'この体に合わせて作られた、彼女自身の服です。',
      dressOwnHe:'彼自身の体です。あなたの服は脱ぎます。', dressOwnShe:'彼女自身の体です。あなたの服は脱ぎます。', dressFaceHe:'彼自身の服も一緒に着ます。', dressFaceShe:'彼女自身の服も一緒に着ます。',
      dressKeepBody:'あなたの服のままです。この体に合わないかもしれません。', dressKeepFace:'顔と髪だけです。服はあなたのままです。',
      dressFitAll:'このキャラクターの服：{m} 点すべて表示できます。', dressFitSome:'このキャラクターの服：{m} 点中 {n} 点が表示できます。残りの {left} 点は描画データがないので、そこはあなたの服のままです。', dressFitNone:'このキャラクターの服：{m} 点とも表示できません（描画データがありません）。服はあなたのままです。',
      aLock:'ロック', aLocked:'ロック中', aRemove:'外す', aFav:'お気に入り', foldN:'{n} 個のパーツ', foldHits:'{n} 件ヒット'},
    ko:{applyNext:'그다음 ‘{button}’ 버튼을 누르고 전송하세요.', keep:'내 룩에 보관', keepNote:'나중을 위해 이 PC에만 둬요. 세이브는 바뀌지 않아요.',
      dressWith:'{name}의 옷 입기', dressWithBody:'{name}의 몸 그대로', dressBodyHe:'그의 몸에 맞게 만든 그 자신의 옷이에요.', dressBodyShe:'그녀의 몸에 맞게 만든 그녀 자신의 옷이에요.',
      dressOwnHe:'그 자신의 몸이에요. 지금 입은 옷은 벗어요.', dressOwnShe:'그녀 자신의 몸이에요. 지금 입은 옷은 벗어요.', dressFaceHe:'그 자신의 옷도 함께 입어요.', dressFaceShe:'그녀 자신의 옷도 함께 입어요.',
      dressKeepBody:'지금 입은 옷은 그대로예요. 이 몸에 맞지 않을 수 있어요.', dressKeepFace:'얼굴과 머리만 바뀌어요. 옷은 그대로예요.',
      dressFitAll:'그 캐릭터의 옷: {m}개 모두 보일 수 있어요.', dressFitSome:'그 캐릭터의 옷: {m}개 중 {n}개가 보일 수 있어요. 나머지 {left}개는 그리기 데이터가 없어서 그 자리에는 내 옷이 그대로 남아요.', dressFitNone:'그 캐릭터의 옷: {m}개 모두 보일 수 없어요(그리기 데이터 없음). 내 옷이 그대로예요.',
      aLock:'잠금', aLocked:'잠김', aRemove:'빼기', aFav:'즐겨찾기', foldN:'파츠 {n}개', foldHits:'{n}개 찾음'},
    es:{applyNext:'Después pulsa «{button}» y envía.', keep:'Guardar en Mis looks', keepNote:'Para más tarde, en este PC. No cambia tu partida.',
      dressWith:'Con la ropa de {name}', dressWithBody:'Con el cuerpo de {name}', dressBodyHe:'Su propia ropa, hecha para su cuerpo.', dressBodyShe:'Su propia ropa, hecha para su cuerpo.',
      dressOwnHe:'Su propio cuerpo, sin tu ropa.', dressOwnShe:'Su propio cuerpo, sin tu ropa.', dressFaceHe:'También se pone su propia ropa.', dressFaceShe:'También se pone su propia ropa.',
      dressKeepBody:'Tu ropa se queda. Puede que no le quede bien a este cuerpo.', dressKeepFace:'Solo cara y pelo. Tu ropa se queda.',
      dressFitAll:'Su ropa: se ve toda ({m}).', dressFitSome:'Su ropa: se puede ver una parte ({n} de {m}). Sin datos de dibujo para el resto ({left}), así que ahí se queda tu propia ropa.', dressFitNone:'Su ropa: no se puede ver nada ({m} sin datos de dibujo), así que te quedas con tu propia ropa.',
      aLock:'Bloquear', aLocked:'Bloqueado', aRemove:'Quitar', aFav:'Favorito', foldN:'{n} piezas', foldHits:'{n} encontradas'},
    'pt-BR':{applyNext:'Depois aperte “{button}” e envie.', keep:'Guardar em Meus visuais', keepNote:'Para depois, neste PC. Não muda o seu save.',
      dressWith:'Com as roupas de {name}', dressWithBody:'Com o corpo de {name}', dressBodyHe:'As roupas dele, feitas para o corpo dele.', dressBodyShe:'As roupas dela, feitas para o corpo dela.',
      dressOwnHe:'O próprio corpo dele, sem as suas roupas.', dressOwnShe:'O próprio corpo dela, sem as suas roupas.', dressFaceHe:'As roupas dele também vão junto.', dressFaceShe:'As roupas dela também vão junto.',
      dressKeepBody:'Suas roupas ficam. Elas podem não servir neste corpo.', dressKeepFace:'Só rosto e cabelo. Suas roupas ficam.',
      dressFitAll:'As roupas: tudo pode aparecer ({m}).', dressFitSome:'As roupas: uma parte pode aparecer ({n} de {m}). Sem dados de desenho para o resto ({left}), então ali ficam as suas roupas.', dressFitNone:'As roupas: nada pode aparecer ({m} sem dados de desenho), então você fica com as suas roupas.',
      aLock:'Travar', aLocked:'Travado', aRemove:'Remover', aFav:'Favorito', foldN:'{n} peças', foldHits:'{n} encontradas'},
    de:{applyNext:'Dann „{button}“ drücken und senden.', keep:'In Meine Looks legen', keepNote:'Für später, auf diesem PC. Dein Spielstand ändert sich nicht.',
      dressWith:'Mit der Kleidung von {name}', dressWithBody:'Mit dem eigenen Körper von {name}', dressBodyHe:'Seine eigene Kleidung, für seinen Körper gemacht.', dressBodyShe:'Ihre eigene Kleidung, für ihren Körper gemacht.',
      dressOwnHe:'Sein eigener Körper, ohne deine Kleidung.', dressOwnShe:'Ihr eigener Körper, ohne deine Kleidung.', dressFaceHe:'Seine eigene Kleidung kommt mit.', dressFaceShe:'Ihre eigene Kleidung kommt mit.',
      dressKeepBody:'Deine Kleidung bleibt. Sie passt vielleicht nicht zu diesem Körper.', dressKeepFace:'Nur Gesicht und Haare. Deine Kleidung bleibt.',
      dressFitAll:'Die Kleidung: Alles kann zu sehen sein ({m}).', dressFitSome:'Die Kleidung: Teilweise zu sehen ({n} von {m}). Für den Rest ({left}) gibt es keine Zeichendaten, dort bleibt deine eigene Kleidung.', dressFitNone:'Die Kleidung: Nichts davon kann zu sehen sein ({m} ohne Zeichendaten), deine eigene Kleidung bleibt.',
      aLock:'Fixieren', aLocked:'Fixiert', aRemove:'Entfernen', aFav:'Favorit', foldN:'{n} Teile', foldHits:'{n} gefunden'},
    fr:{applyNext:'Puis appuyez sur « {button} » et envoyez.', keep:'Garder dans Mes looks', keepNote:'Pour plus tard, sur ce PC. Votre sauvegarde ne change pas.',
      dressWith:'Avec les vêtements de {name}', dressWithBody:'Avec le corps de {name}', dressBodyHe:'Ses propres vêtements, faits pour son corps.', dressBodyShe:'Ses propres vêtements, faits pour son corps.',
      dressOwnHe:'Son propre corps, sans vos vêtements.', dressOwnShe:'Son propre corps, sans vos vêtements.', dressFaceHe:'Ses propres vêtements viennent aussi.', dressFaceShe:'Ses propres vêtements viennent aussi.',
      dressKeepBody:'Vos vêtements restent. Ils peuvent ne pas aller à ce corps.', dressKeepFace:'Seulement le visage et les cheveux. Vos vêtements restent.',
      dressFitAll:'Ses vêtements : tout peut s’afficher ({m}).', dressFitSome:'Ses vêtements : une partie peut s’afficher ({n} sur {m}). Pas de données d’affichage pour le reste ({left}), donc vos vêtements restent à leur place.', dressFitNone:'Ses vêtements : rien ne peut s’afficher ({m} sans données d’affichage), vous gardez donc vos vêtements.',
      aLock:'Bloquer', aLocked:'Bloqué', aRemove:'Retirer', aFav:'Favori', foldN:'{n} pièces', foldHits:'{n} trouvées'},
    ru:{applyNext:'Затем нажмите «{button}» и отправьте.', keep:'Оставить в «Мои образы»', keepNote:'На потом, на этом ПК. Ваше сохранение не меняется.',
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
  // 2026-12-23 SHARE: a whole-look code (XO2) pasted here: its clothes go in as IDs; what else it holds goes on in the Character Studio with one press
  const XO_COPY = {en:{idsXo:'This code holds more than clothes (hair, tattoos, body …). Put all of it on in the Character Studio.', idsXoGo:'Open with everything'},
    zh:{idsXo:'这个代码不只有衣服（头发、纹身、身体…）。在角色工作室里全部穿上。', idsXoGo:'全部打开'}, 'zh-TW':{idsXo:'這個代碼不只有衣服（頭髮、刺青、身體…）。在角色工作室裡全部穿上。', idsXoGo:'全部開啟'},
    ja:{idsXo:'このコードには服以外も入っています（髪、タトゥー、体…）。キャラクタースタジオで全部着せます。', idsXoGo:'全部まとめて開く'}, ko:{idsXo:'이 코드에는 옷 말고도 있어요(머리, 문신, 몸…). 캐릭터 스튜디오에서 전부 입히세요.', idsXoGo:'전부 열기'},
    es:{idsXo:'Este código trae más que ropa (pelo, tatuajes, cuerpo…). Póntelo todo en el Estudio de personaje.', idsXoGo:'Abrir con todo'}, 'pt-BR':{idsXo:'Este código tem mais que roupas (cabelo, tatuagens, corpo…). Vista tudo no Estúdio de personagem.', idsXoGo:'Abrir com tudo'},
    de:{idsXo:'Dieser Code enthält mehr als Kleidung (Haare, Tattoos, Körper …). Zieh alles im Charakter-Studio an.', idsXoGo:'Mit allem öffnen'}, fr:{idsXo:'Ce code contient plus que des vêtements (cheveux, tatouages, corps…). Mettez tout dans le Studio de personnage.', idsXoGo:'Ouvrir avec tout'},
    ru:{idsXo:'В этом коде не только одежда (волосы, татуировки, тело…). Наденьте всё в Студии персонажа.', idsXoGo:'Открыть со всем'}};
  for (const [k, v] of Object.entries(XO_COPY)) Object.assign(NPC_COPY[k], v);
  const nw = (h, k, o) => fill((NPC_COPY[h?.lang?.()] || NPC_COPY.en)[k] ?? NPC_COPY.en[k] ?? k, o || {});
  // what a pasted code holds besides clothes (the engine's xoMore), with the press that opens all of it in the studio: Build from IDs, and the
  // Outfit editor's code box (ui/outfit-studio.js, window.LookBuilder.xoRow)
  function xoRow(h, more, off, id = 'lkb-ids-xo') {
    const xo = (Array.isArray(more) ? more : []).find(x=>x && typeof x.code === 'string' && /^XO\d-[LJ]-/.test(x.code)), e = h.esc;
    return xo && h.tipPaste ? `<div class="lkb-warn lkb-ids-xo" id="${id}"><p role="note">${h.icon('info')}<span>${e(nw(h, 'idsXo'))}</span></p><button type="button" class="lkb-btn small" id="${id}-go" data-action="lkbXoOpen" data-code="${e(xo.code)}"${off ? ' disabled' : ''}>${e(nw(h, 'idsXoGo'))}</button></div>` : '';
  }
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
    if (typeof v.skinTone === 'string' && /^#[0-9a-f]{6}$/i.test(v.skinTone)) out.skinTone = v.skinTone;   // 2026-12-23 Match body to face: the engine's colour for this face
    return out.face.length ? out : null;
  }
  const npcCount = v => v ? v.face.length + v.hair.length + v.body.length + v.outfit.length : 0;
  const npcs = () => S.npcs || (S.npcs = (store.get(NPC_KEY, []) || []).map(x=>x && (x.who === 0 || x.who === 1) ? {...x, npc:cleanNpc(x.npc)} : null).filter(x=>x && x.npc).slice(0, NPC_MOST));
  function npcKeep(n, v, dressed) {                 // into My NPCs, the newest first; the same NPC twice is kept once
    const same = (a, b) => JSON.stringify([a.name, ...NPC_GROUPS.map(g=>a[g])]) === JSON.stringify([b.name, ...NPC_GROUPS.map(g=>b[g])]);   // (names of clothes aside)
    const at = Date.now(), M = npcs().filter(x=>!(x.who === n && same(x.npc, v)));
    M.unshift({who:n, at, dressed:!!dressed, npc:v}); S.npcs = M.slice(0, NPC_MOST); store.set(NPC_KEY, S.npcs);
  }

  // XONPC1 (AXNPC1 until 2.2.1, the very same letters behind it, read as before): an NPC as one line of text, made and read here (as the
  // XOBODY1 body codes of ui/body-code.js). After the prefix: bits,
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
    return 'XONPC1-' + t.match(/.{1,4}/g).join('-');
  }
  function npcRead(text) {                          // {who, dressed, npc} or {error: 'none' | 'typo' | 'bad'}
    const m = /(?:AX|X[O0])NPC(\d{1,3})-([0-9A-Za-z-]+)/i.exec(String(text ?? '').slice(0, CODE_MAX));
    if (!m) return {error:/(?:AX|X[O0])NPC/i.test(String(text ?? '')) ? 'bad' : 'none'};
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
    out += xoRow(h, R.xoMore, off);   // 2026-12-23 SHARE: what else the code holds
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
      : x.why ? nw(h, 'why_' + x.why, {other}) : x.seen === 'looks' && x.by?.length ? nw(h, 'known', {list:x.by.join(', ') + (x.more ? ' ' + w('andMore', {n:x.more}) : '')})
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


  // ---- 2026-12-22 CHARACTER STUDIO: eyes, teeth, nails, make-up, piercings; the groups of the rail; the boxes of hair, beard, eyes, teeth,
  // tattoos and the body (the owner: "teeth, earpods, eyeballs ... like sections next to the character?"; "tattoos: is there a section?"; "categories so organized, very
  // professionally, people know exactly how to navigate"). Eyes are parts of other characters (engine/look_parts.py kind 'eyes': Prepare's
  // 'parts', "Mine" takes the worn ones off); teeth (the shops' grillz), nails, toenails, make-up and piercings are the shops' (POST
  // /api/cosmetics, engine/cosmetics.py: Prepare's 'cosmetics' {who: {on: [id], off: [id]}}). A list the engine can't give hides its
  // section and box (no error). Their picks live in the draft (look.eyes: '' none, 'own', or a part id; look.cos {on, off}) with Undo,
  // Clear, Lock, My looks, Surprise me and Your look, as hair and tattoos do. Words: ui/look-builder.locales.js (lbx*)
  const lx = (h, k, o) => h.tv ? h.tv('lbx' + k, o || {}) : k;
  const COS_KINDS = ['teeth', 'makeup', 'nails', 'toenails', 'piercings'], COS_SEC = {teeth:'head', makeup:'head', nails:'hands', toenails:'hands', piercings:'hands'};
  const COS_VIEW = {teeth:'teeth', makeup:'face', nails:'hands', toenails:'feet', piercings:'face'}, COS_ICON = {teeth:'tooth', makeup:'lips', nails:'nail', toenails:'nail', piercings:'earring'};
  const DOT_KINDS = new Set(['tone', 'eyes']), DOT_COS = new Set(['nails', 'toenails']), PIERCE_MOST = 3;   // (piercings: the game was seen to wear three together)
  const SEC_VIEW = {head:'face', body:'top', hands:'top', gear:'full', skin:'top', npc:'full', bodies:'full'};
  // the order of the rail, from the head down: a slot key (or its start) and its rank in its group
  const RAIL = ['face', 'faces', 'hair', 'haircolour', 'beard', 'brows', 'eyes', 'lashes', 'cos:makeup', 'cos:teeth', 'w:masks:', 'w:hats:', 'w:glasses:',
    'w:tops:', 'w:jackets:', 'w:full:', 'w:under:', 'w:bottoms:', 'w:shoes:',
    'w:jewellery:neck', 'w:jewellery:earrings', 'w:jewellery:earbuds', 'w:jewellery:watches', 'w:jewellery:bracelets', 'w:jewellery:wrist', 'w:jewellery:rings', 'w:jewellery:', 'w:gloves:', 'nails', 'cos:nails', 'cos:toenails', 'cos:piercings',
    'tt:', 'tattoos', 'skin', 'animals', 'monster'];
  RAIL.splice(RAIL.indexOf('cos:makeup') + 1, 0, 'lpmakeup');
  const railRank = s => { const i = RAIL.indexOf(s.key); if (i >= 0) return i; const j = RAIL.findIndex(k=>k.endsWith(':') && s.key.startsWith(k)); return j >= 0 ? j : RAIL.length; };
  // the clothes' slots in the rail: one a kind of clothes (its kinds as filters on the shelf), the jewellery by the game's places
  const WHOLE_CAT = new Set(['hats', 'masks', 'glasses', 'tops', 'jackets', 'full', 'bottoms', 'shoes', 'gloves']);
  const JEWEL_AT = {'1078a25f':'earbuds', '259c49af':'rings', '01add2ee':'watches', '0c065c44':'bracelets', '5f8d7725':'earrings'};
  function kindOf(t, p) {
    if (JEWEL_AT[t.slot]) return {cat:'jewellery', sub:JEWEL_AT[t.slot]};
    if (p.cat === 'jewellery') return {cat:'jewellery', sub:p.sub === 'ears' ? 'earrings' : p.sub === 'neckwear' ? 'neck' : p.sub || ''};
    if (WHOLE_CAT.has(p.cat)) return {cat:p.cat, sub:''};                        // (2026-12-23 the owner: "We put the masks in faces": a kind of their own, no more among the hats)
    return {cat:p.cat, sub:p.sub || ''};
  }
  const kindLabel = (h, k) => ({hats:lx(h, 'S_hats'), masks:lx(h, 'S_masks'), glasses:lx(h, 'S_glasses'), tops:lx(h, 'S_tops'), jackets:lx(h, 'S_jackets'), full:lx(h, 'S_full'), bottoms:lx(h, 'S_bottoms'), shoes:lx(h, 'S_shoes'), gloves:lx(h, 'S_gloves')})[k.cat]
    || (k.cat === 'jewellery' && ['neck', 'earrings', 'earbuds', 'watches', 'bracelets', 'rings'].includes(k.sub) ? lx(h, 'S_' + k.sub) : '')
    || (k.cat === 'under' && ['bras', 'swim', 'under', 'socks', 'tights'].includes(k.sub) ? (t=>t && t !== 'oes_' + k.sub ? t : '')(h.t?.('oes_' + k.sub)) : '');   // (2026-12-24: Bras & bikini tops, Swimsuits, Underwear)
  // the colour of an eye dot, in words (for the search: "blue eyes")
  // 2026-12-23 (ROUND5 H1: eyes were named only by the person): the colour word of an eye's iris colour (engine look_parts EYE_COLOUR, read
  // from the eye pictures), one list for every page: window.EyeColourKey(hex) -> 'blue' | 'green' | ... | '' (the words: lbxCol_<key>)
  const eyeKey = hex => colourWords(null, hex).split(' ')[0] || '';
  window.EyeColourKey = eyeKey;
  function colourWords(h, hex) {
    const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex || ''); if (!m) return '';
    const [r, g, b] = m.slice(1).map(x=>parseInt(x, 16) / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
    let k = '';
    if (d < .08) k = l < .2 ? 'black' : l > .8 ? 'white' : 'grey';
    else { const hue = (mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60;
      k = hue < 15 || hue >= 330 ? 'red' : hue < 45 ? (l < .45 ? 'brown' : 'amber') : hue < 70 ? (l < .4 ? 'hazel' : 'gold') : hue < 165 ? 'green' : hue < 260 ? 'blue' : 'violet'; }
    return h ? [k, lx(h, 'Col_' + k)].join(' ') : k;
  }
  // the eyes of others (look_parts kind 'eyes'): [{id, name, colour, e}], and the ones worn now, for character n
  function eyeOffer(h, n) {
    const L = h.MOCK ? window.SaveDemoEyes?.(n) || [] : lpOffer(h, n, 'eyes');
    return L.filter(e=>e && typeof e.id === 'string').map(e=>{ const colour = /^#[0-9a-f]{6}$/i.test(e.colour || '') ? e.colour : '', k = eyeKey(colour), who = lx(h, 'EyesOf', {name:e.eyeOf || e.names?.[0] || '?'});
      return {id:e.id, name:k ? `${who} · ${lx(h, 'Col_' + k)}` : who, colour, e}; });
  }
  const eyesWorn = (h, n) => { if (h.MOCK) return ''; const c = (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n]); return (c?.on || []).map(x=>x.id).find(id=>lpById(h, n, id)?.kind === 'eyes') || ''; };
  const eyeById = (h, n, id) => eyeOffer(h, n).find(x=>x.id === id) || null;
  // 2026-12-23 (EYE3D) the eyes on the figure: the draft's pick, else (no other face picked) the ones the save wears; "Mine", another face (its
  // own eyes) or a whole look: none. {id, name, eye3d} (eye3d null: the 3D files have no picture of them) or null
  function eyesFig(h, n) {
    const look = S.look[n], F = figWho(h, n); if (wholeOf(h, n) || look.eyes === 'own' || F.body || F.places.has(window.PartWear?.EYES)) return null;
    const id = look.eyes || (look.face || F.code ? '' : eyesWorn(h, n)), x = id ? eyeById(h, n, id) : null;
    return x ? {id:x.id, name:x.name, eye3d:x.e?.eye3d?.look && x.e.eye3d.drawing ? {look:x.e.eye3d.look, drawing:x.e.eye3d.drawing} : null} : null;
  }
  // 2026-12-23 (COSFIG) the shops' cosmetics worn after the picks, for the figure (ui/stage3d-cosmetics.js; a whole look: none)
  const beardRow = (h, n) => { const F = figWho(h, n); if (n !== 1 || wholeOf(h, n) || S.look[n].hair.beard?.src === 'lp' || holds(F, 'beard') || (F.code && F.npc && !S.look[n].hair.beard)) return []; const b = barber(h), id = S.look[n].hair.beard?.id || bbNow(b, n, 'beard'), o = id && bbOffer(b, n, 'beard').find(x=>x.id === id);
    return o && window.Stage3DCos?.beardSource?.(o.id) ? [{id:o.id, kind:'beard', name:o.name || '', group:'', colour:''}] : []; };   // (2026-12-23 #26: its shape)
  const cosFig = (h, n) => [...beardRow(h, n), ...(!cosOk(h, n) || wholeOf(h, n) || figWho(h, n).body ? [] : COS_KINDS.flatMap(k=>cosAfter(h, n, k).filter(x=>x.r && !x.gone && !(x.src === 'now' && figWho(h, n).places.has(window.PartWear?.cosAt(API, h, n, x.r.id)))).map(({r})=>({id:r.id, kind:r.kind, name:r.name || '', group:r.group || '', colour:r.colour || ''}))))];
  const eyeTile = x => (x?.e?.eye3d && on3dNow() && window.Stage3D?.eyePic?.(x.e.eye3d)) || '';   // the iris from the figure's own picture, once it is here
  // the shops' cosmetics, read once for this save
  function cosData(h) {
    const sel = h.selected(); if (S.cos && S.cos.for === sel) return S.cos.d;
    if (S.cosWait !== sel) {
      S.cosWait = sel;
      S.cosGo = (async ()=>{
        let d = null;
        try { d = h.MOCK ? window.SaveDemoCosmetics?.() || null : await h.request('cosmetics', {slot:sel}); } catch { d = null; }   // no such route (yet): no section, no error
        if (h.selected() !== sel) return;
        S.cos = {for:sel, d:d && d.offer && d.characters ? d : null}; S.cosWait = null; if (S.h && onPage(S.h)) arrived(S.h);
      })();
    }
    return null;
  }
  const cosMade = new WeakMap();      // (2026-12-27 SMOOTH: one list a kind, made once for the answer it comes from and the 18+ switch)
  const cosRows = (h, n, kind) => { const L = cosData(h)?.offer?.[WHO_KEY[n]]; if (!L) return []; let M = cosMade.get(L); if (!M) cosMade.set(L, M = new Map()); const key = (kind || '*') + (adultOn() ? '+' : '') + L.length;
    let got = M.get(key); if (!got) M.set(key, got = L.filter(r=>r && HEX8.test(r.id || '') && (!kind || r.kind === kind) && !ADULT.test(r.name || ''))); return got.slice(); };
  const cosById = (h, n, id) => cosRows(h, n).find(r=>r.id === id) || null;
  const cosHave = (h, n, id) => cosData(h)?.characters?.[WHO_KEY[n]]?.have?.[id] || null;
  const cosWorn = (h, n, id) => !!cosHave(h, n, id)?.worn;
  const cosOk = (h, n) => !!cosData(h) && !cosData(h).characters?.[WHO_KEY[n]]?.problem;
  const cosDot = r => /^#[0-9a-f]{6}$/i.test(r?.colour || '') ? r.colour : '';
  // 2026-12-23 SEARCH2 (a new user saw nine nail polishes named only 007D4C62 ...): a piece with no name says what it is, "Nails, no name yet", its code after it
  const cosName = (h, r) => r?.name || (r ? (h?.tv && h.t('swNoName') ? h.tv('swNoName', {kind:lx(h, 'S_' + r.kind) || r.kind}) + ` (${r.id.toUpperCase()})` : r.id.toUpperCase()) : '');
  // 2026-12-23 (#27, small-11: the Earrings box listed nose piercings with no word): a piercing says its place ("Piercing: nose")
  const pierceAt = (h, r) => r?.kind === 'piercings' && /^(nose|browL|browR|lips|earL|earR)$/.test(r.group || '') ? lx(h, 'PierceAt', {place:lx(h, 'Pz_' + r.group)}) : '';
  // 2026-12-23 SEARCH2 (CODES-2: vehicles/save02, Lucia wears an old make-up the game's reader doesn't know; it failed only at Prepare): the
  // answer's characters[who].blocked {kind: {id, name, why}}: no new piece of that kind can go on now. -> the reason in plain words, or ''
  function cosBlock(h, n, r) {
    const b = r && cosData(h)?.characters?.[WHO_KEY[n]]?.blocked?.[r.kind];
    if (!b || b.why !== 'worn_unknown' || b.id === r.id) return '';
    const name = cosName(h, r), old = b.name || lx(h, 'S_' + r.kind);
    return h.t?.('fxWhyCosOld') ? h.tv('fxWhyCosOld', {who:w(WHO_KEY[n]), old, name}) : lx(h, 'Why', {why:h.t('lbxWhy_other') || ''});
  }
  // the draft's cosmetics that change something: put on and not worn, taken off and worn (not one its kind can't take now: cosBlock)
  function cosPicks(h, n, look = S.look[n]) {
    const c = look.cos || {on:[], off:[]};
    return {on:(c.on || []).filter(id=>{ const r = cosById(h, n, id); return r && r.ok !== false && !cosWorn(h, n, id) && !cosBlock(h, n, r); }), off:(c.off || []).filter(id=>cosWorn(h, n, id))};
  }
  // what is worn of a kind after the picks: [{r, src: 'now' | 'pick', gone: replaced by a pick of its kind}]
  function cosAfter(h, n, kind) {
    const P = cosPicks(h, n), rows = cosRows(h, n, kind), out = [];
    const picked = P.on.filter(id=>cosById(h, n, id)?.kind === kind);
    for (const r of rows) if (cosWorn(h, n, r.id)) out.push({r, src:'now', gone:P.off.includes(r.id) || (kind !== 'piercings' ? picked.length > 0 : pierceTaken(h, n, P.on, r))});
    for (const id of picked) out.push({r:cosById(h, n, id), src:'pick', gone:false});
    return out;
  }
  // 2026-12-23: a worn piercing whose place (the row's group, engine cosmetics._zone) a pick takes: the game wears one a place (cosmetics.py
  // refuses two picks of one place, and takes the worn one of the place off itself)
  const PIERCE_ICON = {nose:'nose', browL:'brow', browR:'brow', lips:'lips', earL:'earring', earR:'earring'};   // (2026-12-23 #35: a piercing card draws its place)
  const pierceTaken = (h, n, on, r) => !!r.group && on.some(x=>{ const o = cosById(h, n, x); return o && o.id !== r.id && o.kind === 'piercings' && o.group === r.group; });
  // a click on a cosmetic: worn ones come off (and on again), others go on; one a kind, piercings one a place (three at most) -> the names it replaced
  function cosClick(h, n, l, id) {
    const r = cosById(h, n, id); if (!r || r.ok === false) return;
    const c = l.cos = {on:[...(l.cos?.on || [])], off:[...(l.cos?.off || [])]};
    if (cosWorn(h, n, id)) {
      if (r.kind === 'piercings' && pierceTaken(h, n, c.on, r)) { c.on = c.on.filter(x=>cosById(h, n, x)?.group !== r.group || cosById(h, n, x)?.kind !== 'piercings'); c.off = c.off.filter(x=>x !== id); return null; }   // its own again
      const mine = c.on.filter(x=>cosById(h, n, x)?.kind === r.kind);
      if (mine.length && r.kind !== 'piercings') { c.on = c.on.filter(x=>!mine.includes(x)); c.off = c.off.filter(x=>x !== id); return; }   // its own again: the pick goes
      c.off = c.off.includes(id) ? c.off.filter(x=>x !== id) : [...c.off, id]; return;
    }
    if (c.on.includes(id)) { c.on = c.on.filter(x=>x !== id); return null; }
    if (r.kind !== 'piercings') { c.on = c.on.filter(x=>cosById(h, n, x)?.kind !== r.kind); c.on.push(id); const same = [];   // (2026-12-23 COSFIG: a polish takes the long nails out of the draft, and worn ones off)
      if (r.kind === 'nails') { for (const x of l.sets?.nails || []) same.push(lpTitle(h, lpById(h, n, x)) || x); if (l.sets?.nails?.length) l.sets.nails = [];
        for (const x of lpWorn(h, n)) if (lpById(h, n, x)?.kind === 'nails' && !(l.nailsOff || []).includes(x)) { l.nailsOff = [...(l.nailsOff || []), x]; same.push(lpTitle(h, lpById(h, n, x)) || x); } }
      return same.length ? {same} : null; }   // (2026-12-23 COSFIG: a polish takes the long nails out of the draft)
    const P = cosRows(h, n, 'piercings'), same = x => x.id !== id && !!r.group && x.group === r.group, was = [...c.on];
    const gone = P.filter(x=>same(x) && (c.on.includes(x.id) || (cosWorn(h, n, x.id) && !c.off.includes(x.id)))).map(x=>cosName(h, x));
    c.on = c.on.filter(x=>!same(cosById(h, n, x) || {})); c.on.push(id);
    const worn = () => P.filter(x=>cosWorn(h, n, x.id) && !c.off.includes(x.id) && !pierceTaken(h, n, c.on, x)).length, mine = c.on.filter(x=>x !== id && cosById(h, n, x)?.kind === 'piercings'), most = [];
    while (mine.length && worn() + mine.length + 1 > PIERCE_MOST) { const o = mine.shift(); c.on = c.on.filter(x=>x !== o); most.push(cosName(h, cosById(h, n, o))); }
    if (worn() + mine.length + 1 > PIERCE_MOST) { c.on = was; return {full:true}; }   // three worn already: never a fourth (the user takes one off first)
    return {same:gone, most};
  }
  // 2026-12-23 (COSFIG #26) the barber's beard on the figure whose model is plainly not the game's shape: one line says so
  const beardUnlike = (h, n) => { if (n !== 1 || wholeOf(h, n) || S.look[n].hair.beard?.src === 'lp') return ''; const b = barber(h), id = S.look[n].hair.beard?.id || bbNow(b, n, 'beard'), o = id && bbOffer(b, n, 'beard').find(x=>x.id === id);
    return o && window.Stage3DCos?.beardUnlike?.(o.id, !S.look[n].face) ? lx(h, 'BeardUnlike', {name:o.name}) : ''; };
  // 2026-12-23 (COSFIG) long nails picked: the shop's polish comes off (a pick goes, a worn one is taken off: Your look says so)
  function nailsOnly(h, n, l) {
    const c = l.cos = {on:[...(l.cos?.on || [])], off:[...(l.cos?.off || [])]}, pol = id => cosById(h, n, id)?.kind === 'nails';
    if (l.partsOff?.length) l.partsOff = l.partsOff.filter(x=>lpById(h, n, x)?.kind !== 'nails');
    if (l.nailsOff?.length) l.nailsOff = [];   // (the long nails worn come back off-list: the pick takes their place anyway)
    const gone = c.on.filter(pol).map(id=>cosName(h, cosById(h, n, id)));
    c.on = c.on.filter(id=>!pol(id)); for (const r of cosRows(h, n, 'nails')) if (cosWorn(h, n, r.id) && !c.off.includes(r.id)) { c.off.push(r.id); gone.push(cosName(h, r)); }
    return gone;
  }
  // the slots of eyes, hair colour and cosmetics, put into the rail by slots()
  function moreSlots(h, n, out, whole) {
    const b = barber(h), add = s => out.push({...s, locked:false});
    if (!whole && b?.data && !bbChar(b, n)?.problem && bbOffer(b, n, 'colour').length) add({key:'haircolour', sec:'head', label:lx(h, 'S_haircolour'), kind:'tone', view:'face'});
    if (!whole && eyeOffer(h, n).length) add({key:'eyes', sec:'head', label:lx(h, 'S_eyes'), kind:'eyes', view:'eyes'});   // (2026-12-23: close to the eyes)
    if (cosOk(h, n)) for (const k of COS_KINDS) if (cosRows(h, n, k).length) add({key:'cos:' + k, sec:COS_SEC[k], label:lx(h, 'S_' + k), kind:'cos', ck:k, view:COS_VIEW[k]});
    if (aniRows(h, n).length) add({key:'animals', sec:'bodies', label:lx(h, 'S_animals'), kind:'ani', view:'full'});   // monsters and animals (only when there is content)
  }
  // their cards: {key, name, find, on, act, data, fav, dot, group, grey, now}
  function moreCards(h, n, s) {
    const L0 = S.look[n], e = h.esc, b = barber(h), sec = w2(h, s.sec);
    if (s.kind === 'tone') {
      const one = (tone, group) => [{key:'tone:mine:' + tone, name:w('minec'), find:`${w('minec')} ${group}`, on:!L0.hair[tone], act:'lkbColour', data:`data-kind="${tone}" data-id=""`, fav:'', dot:'', mine:true, group},
        ...bbOffer(b, n, tone).map(o=>{ const sw = (b.data.swatches?.[o.id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || ''));
          return {key:'tone:' + o.id, name:o.name, find:`${o.name} ${group} ${s.label} ${sec}`, on:L0.hair[tone] === o.id, act:'lkbColour', data:`data-kind="${tone}" data-id="${e(o.id)}"`, fav:'tone:' + o.id,
            dot:sw.length > 1 ? `linear-gradient(135deg,${sw[0]} 50%,${sw[1]} 50%)` : sw[0] || '#777', group}; })];
      // (2026-12-23, ATONCE: four looks take no hair colour alone; as the Hair editor, the colours wait for a hairstyle)
      if (hcWait(h, n)) return [...one('colour', w('hairColour')).map(c=>c.mine ? c : {...c, grey:h.t('bbColourWait')}), ...(n === 1 && bbOffer(b, n, 'beardColour').length ? one('beardColour', w('beardColour')) : [])];
      return [...one('colour', w('hairColour')), ...(n === 1 && bbOffer(b, n, 'beardColour').length ? one('beardColour', w('beardColour')) : [])];
    }
    if (s.kind === 'eyes') {
      const worn = eyesWorn(h, n), mine = L0.eyes === 'own' || (!L0.eyes && !worn);
      return [{key:'eye:mine', name:lx(h, 'EyesMine', {who:w(WHO_KEY[n])}), find:`${lx(h, 'EyesMine', {who:w(WHO_KEY[n])})} ${s.label}`, on:mine, act:'lkbEyes', data:`data-id="${worn ? 'own' : ''}"`, fav:'', dot:'', mine:true, group:''},
        ...eyeOffer(h, n).map(x=>({key:'eye:' + x.id, name:x.name, find:`${x.name} ${colourWords(h, x.colour)} ${s.label} ${sec}`, on:L0.eyes === x.id || (!L0.eyes && worn === x.id), now:worn === x.id,
          act:'lkbEyes', data:`data-id="${e(x.id)}"`, fav:'eye:' + x.id, dot:x.colour || '#777', eye:eyeTile(x), group:''}))];
    }
    if (s.kind === 'cos') {
      const P = cosPicks(h, n);
      return cosRows(h, n, s.ck).map(r=>{ const worn = cosWorn(h, n, r.id), on = worn ? !P.off.includes(r.id) && !(s.ck !== 'piercings' ? P.on.some(x=>cosById(h, n, x)?.kind === s.ck) : pierceTaken(h, n, P.on, r)) : P.on.includes(r.id);
        return {key:'cos:' + r.id, name:cosName(h, r), noName:!r.name, code:r.id, find:`${cosName(h, r)} ${r.group || ''} ${s.label} ${sec} ${lx(h, 'Find_' + s.ck)}`, on, now:worn, act:'lkbCos', data:`data-id="${e(r.id)}"`, fav:'cos:' + r.id,
          dot:DOT_COS.has(s.ck) ? cosDot(r) || '#777' : undefined, ico:s.ck === 'piercings' ? PIERCE_ICON[r.group] || COS_ICON[s.ck] : COS_ICON[s.ck], group:DOT_COS.has(s.ck) ? r.group || '' : '', grey:r.ok === false ? lx(h, 'Why', {why:h.t('lbxWhy_' + r.why) || h.t('lbxWhy_other') || ''}) : cosBlock(h, n, r), seen:r.seen || '', tag:pierceAt(h, r) ? lx(h, 'Pz_' + r.group) : ''}; });
    }
    return [];
  }
  const w2 = (h, sec) => lx(h, 'Sec_' + sec);
  // the picture of one of them: a round dot of its colour, else its icon
  const dotArt = (h, c) => c.dot !== undefined ? `<span class="lkb-cdot${c.mine ? ' mine' : ''}" aria-hidden="true"${c.dot ? ` style="--c:${String(c.dot).replace(/[^#(),.%\w\s-]/g, '')}"` : ''}>${c.mine ? h.esc(w('minec')) : ''}`
    + `${/^blob:/.test(c.eye || '') ? `<svg viewBox="0 0 64 64" style="width:100%;height:100%;border-radius:50%;display:block"><image href="${h.esc(c.eye)}" width="64" height="64"/></svg>` : ''}</span>`   // (2026-12-23 the eyes' iris)
    : `<span class="lkb-ph" aria-hidden="true">${LWR()?.icon ? LWR().icon(h, c.ico || 'gem') : h.icon('gem')}</span>`;
  // the shelf of a dot kind (eyes, hair colour, nails): round dots by their group, each with its name; a pick turns the camera to it
  function dotShelf(h, n, list) {
    const e = h.esc, groups = new Map(), off = h.blocked();
    for (const c of list) { const g = c.group || ''; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(c); }
    return `<div class="lkb-dotshelf" id="lkb-dots">${[...groups].map(([g, L])=>`${g ? `<h4 class="lkb-dotgroup">${e(g)}</h4>` : ''}<div class="lkb-dotgrid" role="group"${g ? ` aria-label="${e(g)}"` : ''}>`
      + L.map(c=>`<div class="lkb-dotcell"><button type="button" class="lkb-dotpick${c.on ? ' on' : ''}${c.now ? ' now' : ''}" id="lkb-c-${e(c.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="${c.act}" ${c.data} aria-pressed="${!!c.on}" title="${e(c.name)}"${off || c.grey ? ' disabled' : ''}>`
        + `${dotArt(h, c)}<small>${e(c.name)}</small>${c.now ? `<i class="lkb-dotnow-tag">${e(h.t('wnWorn'))}</i>` : ''}</button>${starBtn(h, WHO_KEY[n] + ':' + c.fav, c.name)}</div>`).join('') + '</div>').join('')}</div>`;
  }
  // a merged slot's kinds (T-shirts, Tank tops ... in Tops) as filters on the shelf
  function subsOf(h, n, s) {
    if (S.filt === 'lp') return lpHairSlots(h, n).map(x=>[x.s.key, x.list.length, x.s.label]);   // 2026-12-23 others' hair, beards, brows, lashes
    if (s?.kind === 'set') {   // 2026-12-23: the body parts (tattoos) or kinds (make-up); a picked set "one by one": just its pieces
      const C0 = cards(h, n, s), m = new Map(); for (const c of C0) if (c.sub) m.set(c.sub, (m.get(c.sub) || 0) + 1);
      const sets = C0.filter(c=>c.lp.kits.length > 1 && lpPicked(S.look[n], c.lp)).map(c=>['set:' + c.lp.id, C0.filter(y=>y.of.includes(c.lp.id)).length, lx(h, 'LpOneByOne', {name:c.name})]).filter(x=>x[1]);
      return [...(m.size > 1 ? [...m] : []), ...sets];
    }
    if (s?.kind !== 'wear' || !s.merged) return [];
    const m = new Map(); for (const t of s.tiles) { const k = subName(h, n, t); m.set(k, (m.get(k) || 0) + 1); }
    return m.size > 1 ? [...m] : [];
  }
  // the search's hits by slot: "In Eyes (3), Hair (2)": a click goes there
  function jumps(h, n, list, qIn = '') {
    const m = new Map(); for (const c of list) { const k = c.slot.key; if (!m.has(k)) m.set(k, {s:c.slot, k:0}); m.get(k).k++; }
    const all = [...m.values()].sort((a, b)=>b.k - a.k).slice(0, 8), e = h.esc;
    return all.length > 1 || qIn || (all.length === 1 && all[0].s.key !== S.slot) ? `<div class="lkb-jumps" role="group" aria-label="${e(lx(h, 'JumpHead'))}"><span>${e(lx(h, 'JumpHead'))}</span>${all.map(x=>`<button type="button" class="lkb-chip lkb-jump${x.s.key === qIn ? ' on' : ''}" data-action="lkbJump" data-slot="${e(x.s.key)}" aria-pressed="${x.s.key === qIn}">${e(x.s.label)} <b>${x.k}</b></button>`).join('')}</div>` : '';
  }
  // the rows of Your look for them
  function moreRows(h, n) {
    const look = S.look[n], out = [], e = h.esc;
    if (look.eyes) { const x = look.eyes === 'own' ? null : eyeById(h, n, look.eyes);
      out.push({lock:'eyes', slot:lx(h, 'S_eyes'), name:x ? x.name : lx(h, 'EyesMine', {who:w(WHO_KEY[n])}), pic:dotArt(h, {dot:x?.colour || '', mine:!x, eye:eyeTile(x)}), act:'lkbEyes', data:'data-id=""',
        tag:(x ? x.e?.eye3d && S.eyeMiss !== x.id : true) && use3d(h) && !wholeOf(h, n) ? h.t('wnYourPick') : lx(h, 'TagNoFig'), fav:x ? 'eye:' + x.id : ''}); }   // (2026-12-23: most are on the figure now)
    // 2026-12-23 BOXES: a worn part of another person taken off with the x of its box: its row puts it back on
    for (const id of partsGone(h, n, look).filter(id=>(look.partsOff || []).includes(id))) { const x = lpById(h, n, id); if (['tattoos', 'skin'].includes(x.kind) && lpSort(x) !== 'makeup') continue;   // (2026-12-24: a tattoo taken off leaves the list; Undo brings it back)
      out.push({lock:'lpoff:' + id, slot:x.kind === 'nails' ? w('s_nails') : lpSort(x) === 'makeup' ? lx(h, 'S_lpmakeup') : w('s_tattoos'), name:lpName(x) || id, pic:'', act:'lkbPartOff', data:`data-id="${e(id)}"`, tag:h.t('wnTaken'), fav:''}); }
    const P = cosPicks(h, n, look);
    for (const [way, ids] of [['on', P.on], ['off', P.off]]) for (const id of ids) { const r = cosById(h, n, id); if (!r) continue;
      out.push({lock:'cos:' + id, slot:pierceAt(h, r) || lx(h, 'S_' + r.kind), name:cosName(h, r), pic:dotArt(h, {dot:DOT_COS.has(r.kind) ? cosDot(r) : undefined, ico:COS_ICON[r.kind]}), act:'lkbCosDrop', data:`data-id="${e(id)}"`,
        tag:way === 'off' ? h.t('wnTaken') : S.cosOn?.has(id) && use3d(h) ? h.t('wnYourPick') : lx(h, 'TagNoFig'), fav:'cos:' + id}); }   // (2026-12-23 COSFIG: on the figure)
    // (CODES-2) a make-up picked or pasted that can't go on now: its row says why, and it is not in the changes (cosPicks)
    for (const id of look.cos?.on || []) { const r = cosById(h, n, id), why = cosBlock(h, n, r); if (!why) continue;
      out.push({lock:'cos:' + id, slot:lx(h, 'S_' + r.kind), name:cosName(h, r), pic:dotArt(h, {dot:DOT_COS.has(r.kind) ? cosDot(r) : undefined, ico:COS_ICON[r.kind]}), act:'lkbCosDrop', data:`data-id="${e(id)}"`, tag:why, fav:'cos:' + id, grey:why}); }
    return out;
  }
  // "Body sliders" under the figure: whether the shape is changed (Body Sliders, not in the save yet) or the save's own differs from the game's
  function bodyState(h, n) {
    const B = h.ch?.()?.body; if (!B) return null;
    try {
      const v = typeof B.values === 'function' ? B.values(n) : null;   // (C3, ui/characters.js: the save's and the picks')
      const snap = B.snap?.(n), pending = !!snap && (snap.reset || Object.keys(snap.picks || {}).length > 0);
      const saved = B.saved?.(n) || {}, base = B.base?.(n) || {}, own = Object.keys({...saved, ...base}).some(k=>(saved[k] || '') !== (base[k] || ''));
      return {pending, own:own || (!!v && Object.values(v).some(x=>Math.abs(Number(x) || 0) > .001))};
    } catch { return null; }
  }
  // 2026-12-23 who is on beside the own character: the person picked ('pick'; an NPC from IDs: npc), or the one the save has on ('now'; also one who
  // is no card of ours, or parts of a person), null: nobody. off: the x can take them off, only: just their face, face: their face is on (not only their
  // body or hair: the figure has the own face then), part: which parts, in words ('' for the whole person), back: Character Swap's way back
  function personOn(h, n) {
    const look = S.look[n], f = look.face, own = p => !p?.length ? {face:true, part:''} : {only:justFace(p), face:p.includes('face'), part:justFace(p) ? npSay(h, 'faceOnly') : ['face', 'hair', 'body', 'clothes'].filter(k=>p.includes(k)).map(k=>npSay(h, 't_' + k)).filter(Boolean).join(', ')};
    if (look.person) { const l = lookOf(h, n, look.person.look || ''); return {src:'pick', l:look.person.own ? l : null, of:l, person:true, pic:look.person.kind === 'npc' && window.NpcData?.person?.(h, look.person.id, '', true) || '', name:look.person.name, off:true, face:true, part:''}; }   // 2026-12-24 a person of the big list
    if (f === 'npc') return look.npc ? {src:'pick', l:null, npc:true, name:look.npc.name || nw(h, 'npcDefault'), off:true, face:true, part:''} : null;
    if (f) { const l = lookOf(h, n, f); return l ? {src:'pick', l, name:l.name, off:true, ...own(onlyFace(h, n, l) ? ['face'] : h.ch?.()?.pick?.(n) === l.id ? takeOf(h, n, l, true) : look.take)} : null; }
    if (look.own) return null;
    const back = h.ch?.()?.back?.(n), Q = !back?.on && back?.person;
    if (Q) { const l = lookOf(h, n, Q.look || ''); return {src:'now', l:Q.own ? l : null, of:l, person:true, id:Q.id, pic:window.NpcData?.person?.(h, Q.id, '', true) || '', name:Q.name, off:!!back.can, back, ...own(Q.parts)}; }   // 2026-12-24 one of the game's people, on in the save
    const l = lookOf(h, n, faceNow(h, n)), name = l ? l.name : back?.npc && !back.on ? back.name || '' : '', t = h.took?.(n);
    return name ? {src:'now', l, of:l || lookOf(h, n, t?.look), name, off:!!back?.can && !back.on, back, ...own(l ? takeOf(h, n, l, false) : t?.parts)} : null;
  }
  const facePicOf = (h, n, x) => x.pic ? `<span class="lkb-face lkb-personface">${x.pic}</span>` : x.l || x.of ? facePic(h, n, x.l || x.of) : `<span class="lkb-face lkb-npcface"><b>${h.esc(letters(x.name || 'NPC'))}</b></span>`;
  // the boxes' items of no wardrobe place: the person (2026-12-23), hair, beard, eyes, teeth (and piercings with the earrings), tattoos
  function partItems(h, n) {
    const out = [], look = S.look[n], b = barber(h), whole = !!wholeOf(h, n), e = h.esc, who = personOn(h, n);
    const held = new Set([...picks(h, n).map(p=>p.place), ...(look.empty || [])]), F = figWho(h, n);      // 2026-12-24 (what a piece of the list stands at, or where the person on has nothing: nothing of the own there)
    if (who?.face) out.push({id:'face', name:who.name, box:'face', src:who.src, tag:[who.part, h.t(who.src === 'pick' ? 'wnYourPick' : 'ostOnNow')].filter(Boolean).join(' · '), pic:facePicOf(h, n, who), take:['lkbPersonOff', ''], keep:!who.off});
    // (2026-12-23, seen live: braids on the figure and the photo of a wavy look-alike in the box: a style without a photo of its own is drawn from its 3D model)
    const hairArt = (o, kind) => { const like = o && h.hairPic && (o.pic || o.alike?.length) ? h.hairPic(o, kind) : ''; return !o || o.pic || !HEX8.test(o.model || '') || !['style', 'beard'].includes(kind) ? like : exact(h, n, shaped(kind, o) ? '' : o.model, like, kind === 'beard' ? 'beard' : 'hair'); };
    const hd = headOn(h, n), hdAt = new Set(hd.map(x=>x.place));      // 2026-12-24 somebody's hair, brows, teeth ... on in the save
    if (look.hair.before === true) out.push({id:'hair-before', name:h.t('bbBefore'), box:'hair', src:'pick', tag:h.t('wnYourPick'), pic:'', take:['lkbHairBefore', '']});   // 2026-12-23 HOOK (ATONCE)
    for (const [slot, kind] of [['hair', 'style'], ['beard', 'beard'], ['brows', 'brows'], ['lashes', 'lashes']]) {
      if (look.hair.before === true) break;
      if (slot === 'beard' && n !== 1) continue;
      const cur = look.hair[slot], box = slot === 'brows' || slot === 'lashes' ? 'hair' : slot;   // (2026-12-23 FRAME-1: brows and lashes picked: in the Hair box)
      if (box !== slot && !cur) continue;
      if (!cur && held.has(HAIR_AT[slot])) continue;
      if (cur?.src === 'bb') { const o = bbOffer(b, n, kind).find(x=>x.id === cur.id); out.push({id:'hair-' + slot, name:o?.name || cur.id, box, src:'pick', tag:h.t('wnYourPick'), pic:hairArt(o, kind), take:['lkbOffHair', `data-slot="${slot}"`]}); }
      else if (cur?.src === 'lp') { const x = lpById(h, n, cur.id), l = [partOf(n, x), ...(x?.looks || [])].map(i=>lookOf(h, n, i)).find(Boolean);
        out.push({id:'hair-' + slot, name:lpName(x) || cur.id, box, src:'pick', tag:h.t('wnYourPick'), pic:l ? facePic(h, n, l) : '', take:['lkbOffHair', `data-slot="${slot}"`]}); }
      else if (lpHair(h, n, slot)) { const x = lpHair(h, n, slot).x, l = [partOf(n, x), ...(x.looks || [])].map(i=>lookOf(h, n, i)).find(Boolean);
        out.push({id:'hair-' + slot, name:lpName(x) || x.id, box, src:'now', tag:h.t('wnWorn'), pic:l ? facePic(h, n, l) : '', ...(bbBefore(h, n) ? {take:['lkbHairBefore', '']} : {keep:true})}); }   // (2026-12-23 BOXES: the x brings the own hair back, where this PC has it)
      else if (bbMine(h, n) && !whole && !hdAt.has(HAIR_AT[slot])) { const id = bbNow(b, n, kind), o = id && bbOffer(b, n, kind).find(x=>x.id === id);
        if (o) out.push({id:'hair-' + slot, name:o.name, box, src:'now', tag:h.t('wnWorn'), pic:hairArt(o, kind), keep:true}); }
    }
    if (!whole && (eyeOffer(h, n).length || look.eyes) && (look.eyes || !(F.code || held.has('ea24b45e')))) {
      const worn = eyesWorn(h, n), id = look.eyes && look.eyes !== 'own' ? look.eyes : look.eyes === 'own' ? '' : worn, x = id ? eyeById(h, n, id) : null;
      out.push({id:'eyes', name:x ? x.name : lx(h, 'EyesMine', {who:w(WHO_KEY[n])}), box:'eyes', src:look.eyes ? 'pick' : 'now', tag:look.eyes ? h.t('wnYourPick') : h.t('wnWorn'),
        pic:dotArt(h, {dot:x?.colour || '', mine:!x, eye:eyeTile(x)}), take:look.eyes ? ['lkbEyes', 'data-id=""'] : ['lkbEyes', 'data-id="own"'], keep:!look.eyes && !worn}); }
    const COS_BOX = {teeth:'teeth', piercings:'earrings', makeup:'makeup', nails:'hands', toenails:'hands'};   // (2026-12-23 FRAME-1: every worn thing in a box)
    if (cosOk(h, n)) for (const kind of ['teeth', 'makeup', 'piercings', 'nails', 'toenails']) for (const y of cosAfter(h, n, kind)) {
      if (y.gone || (y.src !== 'pick' && kind === 'teeth' && held.has('96edae5c'))) continue;
      out.push({id:'cos-' + y.r.id, name:cosName(h, y.r), box:COS_BOX[kind], src:y.src, tag:[pierceAt(h, y.r), y.src === 'pick' ? h.t('wnYourPick') : h.t('wnWorn')].filter(Boolean).join(' · '), pic:dotArt(h, {dot:DOT_COS.has(kind) ? cosDot(y.r) || '#777' : undefined, ico:COS_ICON[kind]}),
        take:[y.src === 'pick' ? 'lkbCosDrop' : 'lkbCos', `data-id="${e(y.r.id)}"`]}); }
    // (2026-12-23: the parts of others picked: a tattoo or skin mark in the Tattoos box, make-up in the Make-up box)
    for (const kind of SET_KINDS) for (const id of look.sets[kind]) { const x = lpById(h, n, id); if (!x) continue;
      out.push({id:'lp-' + id, name:kind === 'nails' ? `${w('s_nails')}: ${lpName(x)}` : lpName(x), box:kind === 'nails' ? 'hands' : lpSort(x) === 'makeup' ? 'makeup' : 'tattoos', src:'pick', tag:h.t('wnYourPick'), pic:partPic(x), take:['lkbOffSet', `data-slot="${e(kind)}" data-id="${e(id)}"`]}); }
    { const gone = new Set(partsGone(h, n)), on = (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n])?.on || [], id = !look.face && !look.sets.nails?.length ? on.find(y=>lpById(h, n, y.id)?.kind === 'nails')?.id || '' : '', x = id && lpById(h, n, id);   // 2026-12-23 (COSFIG) the long nails worn
      if (x && !whole && !gone.has(x.id)) out.push({id:'lp-' + x.id, name:`${w('s_nails')}: ${lpName(x)}`, box:'hands', src:'now', tag:h.t('wnWorn'), pic:'', take:['lkbPartOff', `data-id="${e(x.id)}"`]});
      // (2026-12-23, seen live: another person's tattoos are on in the save and the box said "+"): worn ones that came apart from the person on now;
      // they come off with the x of the box (2026-12-23 BOXES), or in the tattoos' "In your save"
      // 2026-12-24 (the owner: "Even when you choose them from outfits already made tattoos, you can remove them"): also the tattoos of the person on in the
      // save (look: true); the engine takes them off alone and the person stays (engine/look_parts.py _take_off, test_tattoo_stick.py "off")
      if (!whole) for (const y of on) { const z = y?.look === true && lpById(h, n, y?.id)?.kind !== 'tattoos' ? null : lpById(h, n, y?.id); if (z && ['tattoos', 'skin'].includes(z.kind) && !look.sets[z.kind].includes(z.id) && !gone.has(z.id))
        out.push({id:'lp-' + z.id, name:lpName(z), box:lpSort(z) === 'makeup' ? 'makeup' : 'tattoos', src:'now', tag:h.t('wnWorn'), pic:partPic(z), take:['lkbPartOff', `data-id="${e(z.id)}"`]}); } }
    for (const x of hd) { if (x.why) continue; const a = about(h, n, x.id, x.state), box = LWR().boxOf({place:x.place});
      out.push({id:'hd-' + x.id, name:full(a), box, src:'now', tag:h.t('wnWorn'), pic:wornArt(h, n, x.id, x.state), ...(x.keep ? {keep:true} : {take:['lkbTakeOff', `data-id="${e(x.id)}"`]})}); }
    const ink = tatList(h, n);
    for (const x of ink) { const off = look.ink.off.includes(x.o.id), add = look.ink.add.includes(x.o.id);
      if ((x.worn && !off) || (!x.worn && add)) out.push({id:'tt-' + x.o.id, name:x.name, box:'tattoos', src:add ? 'pick' : 'now', tag:`${h.t('ttZ' + (x.zone || 'none'))} · ${add ? h.t('wnYourPick') : h.t('wnWorn')}`, pic:tatPic(h, x.o), take:['lkbTat', `data-id="${e(x.o.id)}"`]}); }
    return out;
  }
  // which of the boxes of no wardrobe place this character has, and the slot a plus opens
  const PART_SLOT = {face:'faces', hair:'hair', beard:'beard', eyes:'eyes', teeth:'cos:teeth', makeup:'cos:makeup', tattoos:'tt:'};
  const partSlot = (all, g) => PART_SLOT[g] ? all.find(s=>s.key === PART_SLOT[g] || (PART_SLOT[g].endsWith(':') && s.key.startsWith(PART_SLOT[g]))) || (g === 'makeup' && all.find(s=>s.key === 'lpmakeup')) || null : null;
  const partHide = (h, n, all) => [...(!looks(h, n).length ? ['face'] : []), ...(n !== 1 ? ['beard'] : []), ...(!partSlot(all, 'eyes') && !S.look[n].eyes && !window.NpcPlaces?.forBox?.(API, h, n, 'eyes') ? ['eyes'] : []), ...(!cosOk(h, n) || !cosRows(h, n, 'teeth').length ? ['teeth'] : []), ...((!cosOk(h, n) || !cosRows(h, n, 'makeup').length) && !lpInk(h, n, 'makeup').length ? ['makeup'] : [])];
  // "Put in my save": the eyes (LookParts: one of others on, or the worn ones off for "Mine") and the cosmetics (S.cosPut, Prepare's
  // 'cosmetics'); only what this page set before is taken back. -> the lines said, and an error word or ''
  const eyesWant = (h, n, look) => wholeOf(h, n) ? {on:'', off:''} : look.eyes === 'own' ? {on:'', off:eyesWorn(h, n)} : look.eyes && look.eyes !== eyesWorn(h, n) && eyeById(h, n, look.eyes) ? {on:look.eyes, off:''} : {on:'', off:''};
  function morePlan(h, n) {
    const look = S.look[n], E = eyesWant(h, n, look), P = cosPicks(h, n, look), out = [];
    if (E.on) out.push(lx(h, 'PutEyes', {name:eyeById(h, n, E.on)?.name || E.on}));
    if (E.off) out.push(lx(h, 'PutEyes', {name:lx(h, 'EyesMine', {who:w(WHO_KEY[n])})}));
    const all = [...P.on.map(id=>cosName(h, cosById(h, n, id))), ...P.off.map(id=>lx(h, 'Off', {name:cosName(h, cosById(h, n, id))}))];
    if (all.length) out.push(lx(h, 'PutCos', {list:names(all)}));
    const A = aniPicks(h, n); if (A.length) out.push(lx(h, 'PutAni', {list:names(A.map(r=>r.name))}));
    return out;
  }
  async function morePut(h, n, look, P) {
    const done = [], E = eyesWant(h, n, look), LP = h.lp?.(), was = P.eyes || {on:'', off:''};
    if (h.MOCK && (E.on || E.off)) { P.eyes = {...E}; done.push(lx(h, 'PutEyes', {name:E.on ? eyeById(h, n, E.on)?.name || E.on : lx(h, 'EyesMine', {who:w(WHO_KEY[n])})})); }   // (the demo has no parts of others to hand them to)
    else if ((E.on || E.off || was.on || was.off) && LP?.set) {
      if (E.on || E.off) { const r = await LP.ensure(h.lpHost()); if (!r?.data) return {done, bad:w('partsNo')}; }
      if (was.on && was.on !== E.on) LP.set(n, was.on, false);
      if (was.off && was.off !== E.off) LP.off?.(n, was.off, false);
      if (E.on && LP.set(n, E.on, true)) done.push(lx(h, 'PutEyes', {name:eyeById(h, n, E.on)?.name || E.on}));
      if (E.off && LP.off?.(n, E.off, true)) done.push(lx(h, 'PutEyes', {name:lx(h, 'EyesMine', {who:w(WHO_KEY[n])})}));
      P.eyes = {...E}; h.synced?.();
    }
    const C2 = cosPicks(h, n, look), had = cosCount(n);
    S.cosPut[n] = C2.on.length + C2.off.length ? {on:[...C2.on], off:[...C2.off]} : null;
    if (C2.on.length + C2.off.length) done.push(lx(h, 'PutCos', {list:names([...C2.on.map(id=>cosName(h, cosById(h, n, id))), ...C2.off.map(id=>lx(h, 'Off', {name:cosName(h, cosById(h, n, id))}))])}));
    const A = aniPicks(h, n, look), hadA = aniCount(n); S.aniPut[n] = A.length ? A : null;
    if (A.length) done.push(lx(h, 'PutAni', {list:names(A.map(r=>r.name))}));
    if (had || S.cosPut[n] || hadA || S.aniPut[n]) h.synced?.();
    return {done, bad:''};
  }
  // the Body Sliders: the app's own way to them (ui/body-page.js), else its menu button
  function openBody(h, n) {
    if (typeof h.openBody === 'function') { h.openBody(n); return; }
    try { (h.find?.('[data-action="edCat"][data-cat="bodyed"]') || document.querySelector('[data-action="edCat"][data-cat="bodyed"]'))?.click(); } catch { /* not on this page */ }
  }
  // what Prepare gets of the cosmetics Applied here (S.cosPut), as /api/patch's 'cosmetics' (C2), its count and its line in the Review
  const cosBody = () => { const out = {}; S.cosPut.forEach((c, n)=>{ if (c && c.on.length + c.off.length) out[WHO_KEY[n]] = {on:[...c.on], off:[...c.off]}; }); return Object.keys(out).length ? out : null; };
  const cosCount = n => (n === 0 || n === 1 ? [S.cosPut[n]] : S.cosPut).reduce((a, c)=>a + (c ? c.on.length + c.off.length : 0), 0);
  function cosReview(h, n) {
    const c = S.cosPut[n === 1 ? 1 : 0]; if (!c || !(c.on.length + c.off.length)) return '';
    const name = id => cosName(h, cosById(h, n, id)) || id.toUpperCase(), e = h.esc;
    const said = [...c.on.map(id=>'+ ' + name(id)), ...c.off.map(id=>'− ' + name(id))].join(', ');
    return `<li class="basket-cosmetics"><span>${e(lx(h, 'Review', {who:w(WHO_KEY[n])}))} <small>· ${e(said)} <span class="trial">${e(h.t('reviewTrial'))}</span></small></span><span class="mono"><b>${c.on.length + c.off.length}</b></span></li>`;
  }

  // ---- 2026-12-22 MONSTERS AND ANIMALS (engine/animals.py, POST /api/animals; Trial): first what can go on, each by its own way, sent as
  // the engine gives it (row.how): a monster look is the face card it is (Characters); Lucia's onesie a piece Worn now (Wear it now); a
  // mascot head on Jason's item wheel ('maskWheel') and the game's Mascot outfit ('changes', the Outfits list) are picks of the draft
  // (look.ani) that Apply hands to Prepare. Then, folded and greyed, what the game has no drawing data for, with why: never clickable
  function aniData(h) {
    const sel = h.selected(); if (S.ani && S.ani.for === sel) return S.ani.d;
    if (S.aniWait !== sel) {
      S.aniWait = sel;
      S.aniGo = (async ()=>{
        let d = null;
        try { d = h.MOCK ? window.SaveDemoAnimals?.() || null : await h.request('animals', {slot:sel}); } catch { d = null; }   // no such route: no section
        if (h.selected() !== sel) return;
        S.ani = {for:sel, d:d && Array.isArray(d.rows) ? d : null}; S.aniWait = null; if (S.h && onPage(S.h)) arrived(S.h);
      })();
    }
    return null;
  }
  const aniRows = (h, n) => (aniData(h)?.rows || []).filter(r=>r && typeof r.id === 'string' && (r.who === WHO_KEY[n] || r.who === 'both') && !ADULT.test(r.name || ''));
  const aniById = (h, n, id) => aniRows(h, n).find(r=>r.id === id) || null;
  const ANI_WRITERS = ['maskWheel', 'named'];                      // the picks of the draft; a look and a piece go their own way
  const aniWhy = (h, r) => h.t('lbxAniWhy_' + r.why) || (String(r.why || '').startsWith('save_') ? h.t('lbxAniWhy_save') : '') || h.t('lbxAniWhy_other') || '';
  const aniPic = (h, n, r) => { const l = r.kind === 'look' ? lookOf(h, n, r.how?.change?.look || r.id.replace(/^look-/, '')) : null;
    return l ? facePic(h, n, l) : r.pic && /^[a-z0-9_]{1,48}$/.test(r.pic) ? h.picBox('g', {pic:r.pic, credit:CREDIT, icon:'shirt', sg:''}, '', '', true) : ''; };
  function aniCards(h, n, s) {
    const L0 = S.look[n], best = aniData(h)?.best || [], e = h.esc, rank = r => { const i = best.indexOf(r.id); return i < 0 ? 99 : i; };
    return aniRows(h, n).filter(r=>r.state !== 'no').sort((a, b)=>rank(a) - rank(b)).map(r=>{
      const look = r.kind === 'look' ? r.how?.change?.look || r.id.replace(/^look-/, '') : '', kit = r.how?.writer === 'wearNow' ? r.how.want?.on?.[0] : null;
      const on = look ? L0.face === look : kit ? L0.wear.some(k=>k[0] === kit[0]) : (L0.ani || []).includes(r.id);
      const seen = r.seen ? lx(h, 'AniSeen_' + r.seen) : '', drops = (r.drops || []).length ? lx(h, 'AniDrops', {n:r.drops.length}) : '';
      return {key:'ani:' + r.id, name:r.name, find:`${r.name} ${r.kind} ${s.label} ${lx(h, 'Find_animals')}`, on:on || !!r.on, now:!!r.on, act:look ? 'lkbLook' : 'lkbAni', data:look ? `data-id="${e(look)}"` : `data-id="${e(r.id)}"`,
        fav:'ani:' + r.id, pic:aniPic(h, n, r), atag:[h.t('trialTag') || 'Trial', seen].filter(Boolean).join(' · '), grey:!r.how && !r.on ? aniWhy(h, r) : '', drops, ani:r};
    });
  }
  // the folded list of what can't go on, greyed, each with why
  // 2026-12-23 SHELF (EVERYTHING-1/14, #35): one way for all: what can't go on, folded under the shelf, greyed, each with why in words
  // (clothes: the colours of the slot with a reason, engine outfit_builder's 'why'; the shops' items: the rows the engine can't offer)
  const OW = ['unknown_state', 'untested_state', 'unverified_garment', 'unowned_garment', 'story_garment', 'hideout_watch', 'hides_outfit', 'not_compatible', 'garment_dropped', 'stall_locked'];
  function othersFold(h, n, s, cos) {
    const e = h.esc, rows = s?.kind === 'wear' ? (s.no || []).map(({t, v})=>({name:t.name + (v.tone && !t.name.includes(v.tone) ? ` (${v.tone})` : ''), why:lx(h, 'Ow_' + (OW.includes(v.why) ? v.why : 'other'))}))
      : (cos || []).map(c=>({name:c.name, why:c.grey}));
    const un = s?.kind === 'wear' ? unseenFold(h, n, s) : '';
    if (!rows.length && !un) return '';
    rows.sort((a, b)=>a.why.localeCompare(b.why) || a.name.localeCompare(b.name));
    const open = S.othersOpen === WHO_KEY[n] + s?.key ? ' open' : '';   // (kept open over a new drawing: lkbOthers)
    return `<details class="lkb-anino lkb-others" id="lkb-others"${open}><summary data-action="lkbOthers" data-key="${e(s?.key || '')}">${e(lx(h, 'Others', {n:rows.length}))}</summary>${rows.length ? `<p class="lkb-note">${e(lx(h, 'OthersNote'))}</p>` : ''}<ul>${rows.slice(0, 600).map(r=>`<li class="lkb-anino-row"><b>${e(r.name)}</b><small>${e(r.why)}</small></li>`).join('')}</ul>${un}</details>`;
  }
  // 2026-12-23 (the owner: "I'm clicking on them, but no hair is coming"): the hairstyles the figure has no 3D model of, in one closed group at the end of
  // the shelf (kept open while the user picks in it); each card says "no 3D yet" and still goes into the save
  function noFigFold(h, n, list) {
    if (!list.length) return '';
    const e = h.esc, open = S.noFigOpen === WHO_KEY[n];
    return `<details class="lkb-anino lkb-nofig" id="lkb-nofig"${open ? ' open' : ''}><summary data-action="lkbNoFig">${e(w('noFigHair', {n:list.length}))}</summary>${open ? `<p class="lkb-note">${e(w('noModel'))}</p><div class="lkb-grid">${list.map(c=>tile(h, n, c, c.slot)).join('')}</div>` : ''}</details>`;
  }
  // 2026-12-23 SHELF (the owner's wish EVERYTHING-17): under it, the pieces of this kind we know only by name and code (engine anypiece.unseen:
  // the site's list, no drawing data), read only when that fold is opened, never pickable; the first slot of a kind has its kind's ones
  const UNSEEN_CAT = {headwear:'hats', glasses:'glasses', onepiece:'full', tops:'tops', outerwear:'jackets', bottoms:'bottoms', shoes:'shoes', jewellery:'jewellery', gloves:'gloves', armour:'gear', other:'gear'};
  function unseenFold(h, n, s) {
    if (h.MOCK && !S.unseen?.[n]) return '';
    const first = slots(h, n).find(x=>x.kind === 'wear' && !x.key.startsWith('n:') && x.cat === s.cat);
    if (!first || first.key !== s.key) return '';
    const e = h.esc, U = S.unseen?.[n], open = S.unseenOpen === WHO_KEY[n] + s.key;
    const got = U && U !== 'wait' ? Object.entries(U).filter(([c])=>UNSEEN_CAT[c] === s.cat).flatMap(([, v])=>v.list.map(x=>({id:x[0], name:x[1]})).map(x=>({...x, all:v.n}))) : null;
    const all = got ? Object.entries(U).filter(([c])=>UNSEEN_CAT[c] === s.cat).reduce((a, [, v])=>a + (v.n || 0), 0) : 0;
    const body = !open ? '' : U === 'wait' || !U ? `<p class="lkb-note" role="status">${e(w('loading'))}</p>` : !got.length ? `<p class="lkb-note">${e(lx(h, 'UnseenNone'))}</p>`
      : `<p class="lkb-note">${e(lx(h, 'UnseenWhy'))}${all > got.length ? ' ' + e(lx(h, 'UnseenMore', {n:all})) : ''}</p><ul>${got.filter(x=>!ADULT.test(x.name)).map(x=>{ const raw = '0x' + x.id.toUpperCase();
        return `<li class="lkb-anino-row lkb-unseen-row"><b>${e(x.name)}</b><span class="lkg-raw"><code>${e(raw)}</code><button type="button" class="lkg-rawcopy" data-action="lkbCopyId" data-id="${e(raw)}" title="${e(h.t('wnCopyId'))}" aria-label="${e(`${h.t('wnCopyId')}: ${x.name}`)}">${h.icon('copy')}</button></span></li>`; }).join('')}</ul>`;
    return `<details class="lkb-anino lkb-unseen" id="lkb-unseen"${open ? ' open' : ''}><summary data-action="lkbUnseen" data-key="${e(s.key)}">${e(lx(h, 'Unseen'))}</summary>${body}</details>`;
  }
  // 2026-12-23 SHELF round 5: the search finds them too (name or code typed): one folded line at the end of the hits, never pickable
  function unseenFind(h, n, q) {
    if (h.MOCK && !S.unseenQ) return '';
    const key = WHO_KEY[n] + '|' + q.toLowerCase();
    if (!S.unseenQ || S.unseenQ.key !== key) { if (q.trim().length < 3) return ''; S.unseenQ = {key, r:null}; const sel = h.selected();
      void (async ()=>{ let r = null; try { r = await h.request('any_piece', {text:q, who:n, slot:'unseen'}); } catch { r = null; }
        if (h.selected() !== sel || S.unseenQ?.key !== key) return; S.unseenQ = {key, r:r?.found || {n:0, list:[]}}; if (onPage(h)) paint(h); })(); return ''; }
    const R = S.unseenQ.r; if (!R || !R.n) return '';
    const e = h.esc, open = S.unseenOpen === key, rows = R.list.filter(x=>Array.isArray(x) && HEX8.test(x[0] || '') && !ADULT.test(x[1] || ''));
    return `<details class="lkb-anino lkb-unseen" id="lkb-unseenq"${open ? ' open' : ''}><summary data-action="lkbUnseenQ" data-key="${e(key)}">${e(lx(h, 'UnseenFound', {n:R.n}))}</summary>`
      + (open ? `<p class="lkb-note">${e(lx(h, 'UnseenWhy'))}</p><ul>${rows.map(x=>{ const raw = '0x' + x[0].toUpperCase();
        return `<li class="lkb-anino-row lkb-unseen-row"><b>${e(x[1])}</b><span class="lkg-raw"><code>${e(raw)}</code><button type="button" class="lkg-rawcopy" data-action="lkbCopyId" data-id="${e(raw)}" title="${e(h.t('wnCopyId'))}" aria-label="${e(`${h.t('wnCopyId')}: ${x[1]}`)}">${h.icon('copy')}</button></span></li>`; }).join('')}</ul>` : '') + `</details>`;
  }
  async function unseenLoad(h, n) {
    if (S.unseen?.[n]) return;
    S.unseen = S.unseen || [null, null]; S.unseen[n] = 'wait'; const sel = h.selected();
    let r = null; try { r = await h.request('any_piece', {text:null, who:n, slot:'unseen'}); } catch { r = null; }
    if (h.selected() !== sel) return;
    S.unseen[n] = r?.unseen && typeof r.unseen === 'object' ? r.unseen : {}; if (onPage(h)) paint(h);
  }
  function aniNo(h, n) {
    const L = aniRows(h, n).filter(r=>r.state === 'no'), e = h.esc; if (!L.length) return '';
    return `<details class="lkb-anino" id="lkb-anino"><summary>${e(lx(h, 'AniNo', {n:L.length}))}</summary><ul>${L.slice(0, 400).map(r=>`<li class="lkb-anino-row"><b>${e(r.name)}</b><small>${e(aniWhy(h, r))}</small></li>`).join('')}</ul></details>`;
  }
  const aniPicks = (h, n, look = S.look[n]) => (look.ani || []).map(id=>aniById(h, n, id)).filter(r=>r && r.how && ANI_WRITERS.includes(r.how.writer) && !r.on);
  const aniCount = n => (n === 0 || n === 1 ? [S.aniPut[n]] : S.aniPut).reduce((a, c)=>a + (c ? c.length : 0), 0);
  // what Prepare gets of them: the rows' own 'how', unchanged, into 'maskWheel' and 'changes'
  function aniMerge(b) {
    const all = S.aniPut.flatMap(c=>c || []), GO = window.NpcWardrobe?.game?.body?.() || null; if ((!all.length && !GO) || !b) return b;
    const out = {...b};
    if (GO) out.gameOutfits = GO;   // 2026-12-24 HOOK (Trial): the game's own outfits, gym, sleepwear ... (ui/npc-wardrobe.js game)
    for (const r of all) { const x = r.how; if (x.writer === 'maskWheel') out.maskWheel = [...(out.maskWheel || []), x.want]; else if (x.writer === 'named') out.changes = [...(out.changes || []), x.change]; }
    return out;
  }
  function aniReview(h, n) {
    const c = S.aniPut[n === 1 ? 1 : 0], go = window.NpcWardrobe?.game?.review?.(h, n === 1 ? 1 : 0) || '';   // 2026-12-24 HOOK: and the game's own outfits
    if (!c || !c.length) return go;
    return go + `<li class="basket-animals"><span>${h.esc(lx(h, 'AniReview', {who:w(WHO_KEY[n])}))} <small>· ${h.esc(c.map(r=>'+ ' + r.name).join(', '))} <span class="trial">${h.esc(h.t('reviewTrial'))}</span></small></span><span class="mono"><b>${c.length}</b></span></li>`;
  }

  // ---- drawing ---------------------------------------------------------------------------------------------------------------
  function pane(h) {
    S.h = h; pull(h); const was = memo; memo = new Map();
    try { return draw(h); } catch (err) { return broken(h, err); } finally { memo = was; }
  }
  // 2026-12-25 (the owner: "It's not registering my clicks at all"): a fault while this page is drawn stopped the drawing of the WHOLE page, so no button of the
  // editor did anything any more. Now it stays in here: one line, the other character, and once more
  function broken(h, err) {
    try { console.error(err); } catch { /* no console */ }
    const e = h.esc, n = S.n, L = h.lang?.() || 'en', said = window.UI_COPY?.[L]?.errors?.internal || window.UI_COPY?.en?.errors?.internal || 'Something went wrong.';
    S.broke = String(err?.stack || err).slice(0, 800);
    return `<div class="lkb" id="lkb-app" data-who="${WHO_KEY[n]}"><div class="lkb-warn" id="lkb-broken" role="alert"><p>${e(said)}</p><button type="button" class="lkb-btn small" id="lkb-br-other" data-action="lkbWho" data-who="${1 - n}">${e(w(WHO_KEY[1 - n]))}</button> <button type="button" class="lkb-btn small" id="lkb-br-again" data-action="lkbWho" data-who="${n}">${e(h.t('ostRetry'))}</button></div></div>`;
  }
  function draw(h) {
    const n = S.n, all = slots(h, n), e = h.esc;
    if (all.length && !all.some(s=>s.key === S.slot)) S.slot = all.find(s=>s.key === 'hair')?.key || all[0].key;   // (2026-12-25: with no list yet the wanted one is kept; it was forgotten, and Custom Build opened with Aliens & monsters)
    const s = all.find(x=>x.key === S.slot);
    return `<div class="lkb" id="lkb-app" data-who="${WHO_KEY[n]}"><div class="lkb-keeps" id="lkb-keeps">${keptLine(h)}${carryLine(h)}${S.msg?.top ? msgBox(h, n) : ''}</div>${bar(h, n)}<div class="lkb-warn lkb-trialnote"><p role="note">${h.icon('alert')}<span>${e(w('trial'))}</span></p>`
      + `<button type="button" class="lkb-btn small" id="lkb-help" data-action="lkbHelp"><b class="lkb-q-mark" aria-hidden="true">?</b><span>${e(w('help'))}</span></button></div>${h.pasteBar?.() || ''}`   // 2.2.0 Paste anything (ui/any-piece.js)
      + `<div class="lkb-main"><nav class="lkb-rail${window.NpcPlaces?._state?.rail ? ' open' : ''}" id="lkb-rail" aria-label="${e(w('name'))}">${rail(h, n, all)}</nav>`
      + `<section class="lkb-shelf" id="lkb-shelf" aria-label="${e(s?.label || w('name'))}">${shelf(h, n, s)}</section>`
      + `<section class="lkb-stagebox" id="lkb-stagebox" aria-label="${e(w('cam_full'))}">${stage(h, n)}${gear(h, n, all)}</section>`
      + `<aside class="lkb-build" id="lkb-build" aria-label="${e(w('yours'))}">${build(h, n)}</aside></div>${pop(h, n)}</div>`;
  }
  const sexOf = (h, k) => { const x = h.t?.(k ? 'nlMale' : 'nlFemale'); return x && !/^nl[A-Z]/.test(x) ? x : w(WHO_KEY[k]); };
  function bar(h, n) {
    const e = h.esc, off = h.blocked(), b = (id, act, label, ic, cls = '', more = '') => `<button type="button" class="lkb-btn${cls}" id="${id}" data-action="${act}"${more}>${ic ? h.icon(ic) : ''}<span>${e(label)}</span></button>`;
    const who = k => `<button type="button" class="lkb-seg${k === n ? ' on' : ''}" id="lkb-who-${k}" data-action="lkbWho" data-who="${k}" aria-pressed="${k === n}" title="${e(w(WHO_KEY[k]))}">${h.face(k)}<span>${e(sexOf(h, k))}</span></button>`;   // 2026-12-24 (the owner: "Lucia and Jason like female and male"): Female | Male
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
      + `<button type="button" class="btn primary lkb-make" id="lkb-make" data-action="lkbReview"${off ? ' disabled' : ''}>${h.icon('check')}<span>${e(h.t('barReview'))}</span></button></header>`;
  }
  // 2.1.11 (the owner: "drop downs, like an arrow for everyone. Like everything is closed ... People can close it and open it ... very very
  // professional, very nice with the frames"): each section is a framed fold-out with its arrow and its count (the parts in it), closed at
  // first but the one holding the open slot, which opens again whenever the slot changes (the user never loses the place). A click, Enter
  // or Space opens or closes one (the closed lists are inert: no Tab stops in them), kept for this session; the arrow keys, Home and End go
  // from section to section. A search opens the sections with hits (their counts are the hits then) and closes the others while it lasts,
  // without changing what is kept; a closed section with a pick in it has a dot
  function rail(h, n, all) {
    const X = window.NpcPlaces?.rail?.(API, h, n, all); if (typeof X === 'string') return X;   // 2026-12-23 Custom Build
    const e = h.esc, L0 = S.look[n], at = L0.face ? lookOf(h, n, L0.face) : null, only = onlyFace(h, n, at), picked = s => s.kind === 'look' ? !!L0.face && (s.key === 'faces' ? only : !only && (s.key === 'monster') === isMonster(at))
      : s.kind === 'hair' ? !!L0.hair[s.key] : s.kind === 'set' ? lpCards(h, n, s).some(c=>c.on) : s.kind === 'tat' ? s.tats.some(x=>L0.ink.add.includes(x.o.id) || L0.ink.off.includes(x.o.id))
      : s.kind === 'ani' ? (L0.ani || []).length > 0 : s.kind === 'tone' ? !!(L0.hair.colour || L0.hair.beardColour) : s.kind === 'eyes' ? !!L0.eyes : s.kind === 'cos' ? [...(L0.cos?.on || []), ...(L0.cos?.off || [])].some(id=>cosById(h, n, id)?.kind === s.ck)   // 2026-12-22
      : (s.tiles || []).some(t=>wornOf(h, n, t));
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
        + `<span class="lkb-secico" aria-hidden="true">${ico(h, SEC_ICON[sec] || 'grid')}</span><span class="lkb-sec">${e(w2(h, sec))}</span>${!open && dots.some(Boolean) ? '<i class="lkb-fold-dot" aria-hidden="true"></i>' : ''}`
        + `<span class="lkb-fold-n${hits && sum ? ' hit' : ''}" title="${e(nw(h, hits ? 'foldHits' : 'foldN', {n:sum}))}">${sum}</span>${h.icon('chevron', 'lkb-chev')}</button></h3>`
        + `<div class="lkb-fold-b" id="lkb-gb-${sec}" role="group" aria-labelledby="lkb-gh-${sec}"${open ? '' : ' inert'}><div class="lkb-fold-in">`;
      list.forEach((s, i)=>{
        const on = s.key === S.slot && !S.q && S.filt !== 'fav';
        out += `<button type="button" class="lkb-slot${on ? ' on' : ''}${s.locked ? ' locked' : ''}${hits && !ks[i] ? ' nohit' : ''}" id="lkb-s-${e(s.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="lkbSlot" data-slot="${e(s.key)}" aria-current="${on}">`
          + `<span class="lkb-ico${dots[i] ? ' dot' : ''}">${ico(h, slotIcon(s))}</span>`
          + `<span class="lkb-sl">${e(s.label)}</span><span class="lkb-n">${ks[i]}</span></button>`;
      });
      out += `</div></div></div>`;
    }
    return out;
  }
  // 2026-12-24 (the owner: "when we press on necklace ... there is a search bar, so we can search, or search by code ... too many items"): the open
  // section's own search field, always on top of its cards while they move: a name, a colour, a style, an 8-digit code (its first four signs are
  // enough) or a whole share code (ours, or one of the others' that can only be pasted). The words belong to this section: another one starts empty
  const inText = (n, s) => s && S.inAt === n + ':' + s.key ? String(S.inq || '').trim() : '';
  const inHex = t => { const m = /^(0x)?([0-9a-f]{4,16})$/i.exec(t); return m && (m[1] || /\d/.test(m[2]) || m[2].length >= 8) ? m[2].toLowerCase().slice(0, 8) : ''; };
  const inWhole = t => { const x = inHex(t); return x.length === 8 || !!window.XOCodes?.any?.(t) || /^\s*SG[A-Z]{0,4}\d{1,3}-/i.test(t); };      // a whole code: the engine is asked whose it is
  const inCodes = c => [...(c.t ? c.t.v.map(v=>v.id) : []), ...(c.x ? c.x.codes.flatMap(x=>[x.id, x.ref]) : []), ...(c.xk ? c.xk.codes.map(x=>x.id) : []), ...(c.lp?.kits || []), c.code, c.v?.id, c.o?.id, c.tat?.o?.id, c.look, c.l?.id, String(c.key || '').split(':').pop()].filter(Boolean).map(x=>String(x).toLowerCase());
  function inFilter(h, n, list, t) {
    const x = inHex(t), a = inWhole(t) && S.inAsk?.text === t && S.inAsk.n === n ? S.inAsk : null;
    if (x || inWhole(t)) { const hits = list.filter(c=>{ const ids = inCodes(c); return (x && ids.some(id=>id.startsWith(x))) || (a?.ids && ids.some(id=>a.ids.has(id))); }); if (hits.length || inWhole(t) || /^0x/i.test(t)) return hits; }
    const SW = window.SearchWords; return SW ? SW.rank(list, t, SW_HOW(h)) : list.filter(c=>hit(c.find, t));
  }
  // a whole code no card of the section has by itself: what the engine says is in it (its pieces, what stands for them, the person of a face code)
  function inAsk(h, n, t) {
    if (!inWhole(t) || (S.inAsk?.text === t && S.inAsk.n === n)) return;
    const A = S.inAsk = {text:t, n, ids:null}, body = {text:t, who:n, limit:4, save:h.selected?.() || ''};
    void Promise.resolve(h.MOCK ? window.SaveDemoAnyPiece?.(body) : h.request?.('any_piece', body)).then(r=>{
      const ids = new Set(), add = x=>{ if (x && typeof x === 'string') ids.add(x.toLowerCase()); }, piece = it=>{ add(it?.id); add(it?.use?.id); add(it?.ref); };
      for (const it of [...(r?.items || []), ...(r?.listed || [])]) piece(it);
      for (const o of r?.outfits || []) { (o.items || []).forEach(piece); add(o.look?.id || o.look); }
      for (const p of r?.parts || []) for (const y of p.rows || []) { add(y.id); add(y.look); }
      for (const y of r?.person?.rows || []) add(y.look || y.id);
      A.no = !ids.size && !!(r?.unknown || []).length;
      A.ids = ids; if (S.inAsk === A && S.h) paint(S.h);
    }, ()=>{ A.ids = new Set(); });
  }
  const inBar = (h, n, s, t) => { const e = h.esc, name = e(h.tv('nlpInFind', {place:s.label}));
    return `<div class="lkb-inrow"><button type="button" class="nlp-open" id="nlp-open" data-action="nlpRail" aria-expanded="${!!window.NpcPlaces?._state?.rail}" aria-controls="lkb-rail" title="${e(h.t('nlpInPlaces'))}">${ico(h, slotIcon(s))}<span>${e(s.label)}</span>${h.icon('chevron', 'nlp-chev')}</button>`
      + `<div class="lkb-in${t ? ' on' : ''}" role="search">${h.icon('search')}<input type="search" id="lkb-in" value="${e(t ? S.inq : '')}" placeholder="${e(h.t('nlpInShort'))}" title="${name}" aria-label="${name}" autocomplete="off" spellcheck="false" maxlength="2000">`
      + `<button type="button" class="lkb-inx" id="lkb-inx" data-action="lkbInClear" aria-label="${e(h.t('csClear'))}" title="${e(h.t('csClear'))}"${t ? '' : ' hidden'}>×</button></div></div>`; };
  // nothing in this section: why, and the two ways on (every section at once; a code goes on)
  const inNone = (h, s, t) => { const e = h.esc, wait = inWhole(t) && !(S.inAsk?.text === t && S.inAsk.ids), no = inWhole(t) && !wait && S.inAsk.no;
    return `<div class="lkb-innone" id="lkb-innone" role="status"><p${no ? ' class="bad"' : ''}>${e(no ? h.t('apCheck') : wait ? h.t('apChecking') : h.tv('nlpInNone', {place:s.label, q:t.length > 26 ? t.slice(0, 24) + '…' : t}))}</p>${wait ? '' : `<div>${inWhole(t) && !no ? `<button type="button" class="lkb-btn small" id="lkb-input" data-action="lkbInPut">${h.icon('plus')}<span>${e(h.t('csPutOn'))}</span></button>` : ''}`
      + `<button type="button" class="lkb-btn small" id="lkb-inall" data-action="lkbInAll">${h.icon('search')}<span>${e(h.t('nlpInAll'))}</span></button></div>`}</div>`; };
  const star = on => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"${on ? ' fill="currentColor"' : ''}/></svg>`;
  // 2026-12-24 (the owner: "Why I can't favorite anything? ... Everything have to be favored"): the star of a card, always to be seen, on everything that
  // can be picked: this page's cards and colours, the NPCs, outfits, faces, ideas, tattoos and kept looks of its windows. key: '<who>:<kind>:<what>'
  // (without a <what> there is nothing to keep: no star); act: a window's own action, which hands the key to lkbFav
  function starBtn(h, key, name, {cls = '', act = 'lkbFav', id = ''} = {}) {
    if (!key || /^\w+:$/.test(key)) return '';
    const e = h.esc, on = favs().has(key), say = w(on ? 'favDel' : 'favAdd');
    return `<button type="button" class="lkb-heart${cls ? ' ' + cls : ''}${on ? ' on' : ''}"${id ? ` id="${e(id)}"` : ''} data-action="${act}" data-key="${e(key)}" aria-pressed="${on}" title="${e(say)}" aria-label="${e(say + ': ' + name)}">${star(on)}</button>`;
  }
  const ownAny = (h, n) => !!C(h, n)?.order?.some(t=>t.v.some(v=>v.owned && canV(v)));
  // 2026-12-24 Custom Build (the owner: "exactly like him"): with the big list the shelf is his (ui/npc-places.js: one search, his chips, his cards; our own
  // places' cards drawn here by tile() and dotShelf()); without it (the demo has none) the Look builder's own shelf below
  const DRAW = {dotKind:s=>DOT_KINDS.has(s.kind) || (s.kind === 'cos' && DOT_COS.has(s.ck))};
  function shelf(h, n, s) {
    const X = window.NpcPlaces?.shelf?.(API, h, n, s, {...DRAW, tile:(c, sl)=>tile(h, n, c, sl), dots:list=>dotShelf(h, n, list)}); if (typeof X === 'string') return X;
    const e = h.esc, chip = (id, label) => `<button type="button" class="lkb-chip${S.filt === id ? ' on' : ''}" id="lkb-f-${id}" data-action="lkbFilt" data-filt="${id}" aria-pressed="${S.filt === id}">${e(label)}</button>`;
    const q = S.q.trim(), co = cosApplies(h, n, s);
    let note = '', more = '';
    const title = q ? w('results') + (q && S.qIn ? ` · ${slots(h, n).find(x=>x.key === S.qIn)?.label || ''}` : '') : S.filt === 'fav' ? w('favs') : S.filt === 'lp' ? h.t('lpTitle') : s?.label || '';
    if (s?.kind === 'wear' || q) { const x = wearData(h, n); if (x.loading) note = w('loading'); else if (x.error && s?.kind === 'wear') note = w('failed'); }
    if (!q && s?.locked) note = h.tv('wnWhole', {name:wholeOf(h, n)?.name || ''});
    else if (!q && s?.kind === 'hair' && !lpData(h) && (S.filt === 'lp' || !barber(h)?.data)) note = w('loading');
    else if (!q && s?.kind === 'hair' && bbChar(barber(h), n)?.problem) note = w('noHair');
    // 2026-12-23 SHELF (#15): a FOUND IN chip keeps the words and shows only that slot's hits (S.qIn); its chip again, or new words, show all
    const inq = q || S.filt === 'fav' || S.filt === 'lp' ? '' : inText(n, s), found0 = shelfList(h, n, s), found = inq ? inFilter(h, n, found0, inq) : found0, qIn = q && S.qIn && found.some(c=>c.slot.key === S.qIn) ? S.qIn : '', list0 = qIn ? found.filter(c=>c.slot.key === qIn) : found;
    const ownQ = c => !!q && (norm(c.name) === norm(q) || (!!c.code && c.code === String(q).trim().toLowerCase().replace(/^0x/, '')));   // (2026-12-23 SEARCH2: in a search too; the one whose own name or code was typed stays)
    const others = (s?.kind === 'cos' || q) && !inq && S.filt !== 'fav' ? list0.filter(c=>c.grey && !ownQ(c)) : [], list1 = others.length ? list0.filter(c=>!others.includes(c)) : list0;   // (the usable ones first, the rest folded below)
    const noFig0 = !q && !inq && s?.key === 'hair' && !['fav', 'lp'].includes(S.filt) ? list1.filter(c=>c.noFigure) : [], list2 = noFig0.length ? list1.filter(c=>!c.noFigure) : list1;   // 2026-12-23 hairstyles the figure can't show: their own closed group
    const list = list2, noFig = noFig0;
    const shown = list.slice(0, SHOW + S.more), left = list.length - shown.length;
    if (inq && !found.length && inWhole(inq)) inAsk(h, n, inq);
    if (!list.length && !noFig.length && !note && !inq) note = others.length ? lx(h, 'OthersAll') : S.filt === 'fav' ? w('noneFav') : co && found.length === 0 && !q ? w('costumeNone') : q ? w('noneQ', {q}) : w('nothingHere', {who:w(WHO_KEY[n])});
    const swNone = q && !list.length && window.SearchWords ? window.SearchWords.none(q, window.SearchWords.near(allCards(h, n), q, {name:c=>c.name}), e, h.t, h.find?.('#cs-q') ? 'cs-q' : 'lkb-q') : '';   // 2026-12-22 HOOK (SEARCH): the nearest names (2026-12-23 SEARCH2, OLD-3: into the studio's bar where it is, the shelf's own box is hidden there)
    const jason = !q && n === 0 && s?.key === 'monster' && looks(h, 1).some(isMonster)
      ? `<div class="lkb-morejason" id="lkb-morejason"><span>${e(w('moreJason'))}</span><button type="button" class="lkb-btn small" id="lkb-tojason" data-action="lkbWho" data-who="1">${h.face(1)}<span>${e(w('toJason'))}</span></button></div>` : '';
    if (left > 0) more = `<button type="button" class="lkb-btn lkb-more" id="lkb-more" data-action="lkbMore">${e(w('more', {n:left}))}</button>`;
    const inkNote = shown.some(c=>c.tat) ? `<p class="lkb-note">${s?.kind === 'tat' && !q && !listNow()?.inks?.shop.size ? e(window.BodyPage?.words?.(h, 'btSpot') || '') + ' ' : ''}${tatLink(h)}</p>` : '';
    // 2026-12-22 the kinds of a slot as filters, the search's hits by slot, the dot kinds as round dots, what can't be offered (greyed, with why)
    const subs = !q && S.filt !== 'fav' ? subsOf(h, n, s) : [], sub = id => `<button type="button" class="lkb-chip lkb-sub${S.sub === id ? ' on' : ''}" data-action="lkbSub" data-sub="${e(id)}" aria-pressed="${S.sub === id}">`;
    const kinds = subs.length ? `<div class="lkb-chips lkb-subs" role="group" aria-label="${e(lx(h, 'Kinds'))}">${sub('')}${e(w('all'))}</button>${subs.map(([k, c, lab])=>`${sub(k)}${e(lab || k)} <b>${c}</b></button>`).join('')}</div>` : '';
    const dots = !q && S.filt !== 'fav' && (DOT_KINDS.has(s?.kind) || (s?.kind === 'cos' && DOT_COS.has(s.ck)));
    const aniNote = !q && s?.kind === 'ani' ? `<p class="lkb-note">${e(lx(h, 'AniNote'))}</p>` : '';
    const coNote = aniNote || (!q && s?.kind === 'cos' ? `<p class="lkb-note">${e(lx(h, s.ck === 'makeup' ? 'MakeupNote' : s.ck === 'toenails' ? 'CosNote' : 'CosNoteFig'))}</p>` : !q && s?.kind === 'eyes' ? `<p class="lkb-note">${e(lx(h, 'EyesNote'))}</p>` : !q && s?.kind === 'tone' && hcWait(h, n) ? `<p class="lkb-note" id="lkb-hcwait">${e(h.t('bbColourWait'))}</p>` : '');
    return `<input type="search" id="lkb-q" class="lkb-q" value="${e(S.q)}" placeholder="${e(w('search'))}" aria-label="${e(w('search'))}" autocomplete="off">`
      + (s && !q && S.filt !== 'fav' && S.filt !== 'lp' ? inBar(h, n, s, inq) : '')
      + `<div class="lkb-chips" role="group">${chip('all', w('all'))}${chip('fav', w('favs'))}${on3dNow() ? chip('fig', w('fig')) : ''}${S.filt === 'own' || (q ? ownAny(h, n) : s?.kind === 'wear' && cards(h, n, s).some(ownCard)) ? chip('own', lx(h, 'Owned')) : ''}`
      + `<button type="button" class="lkb-chip lkb-cos${co ? ' on' : ''}" id="lkb-f-cos" data-action="lkbCostume" aria-pressed="${co}" title="${e(cosWhy(h))}">✦ ${e(w('costume'))}</button></div>`
      + (co ? `<p class="lkb-note" id="lkb-cos-why">${e(cosWhy(h))}</p>` : '')
      + `<h3 class="lkb-shelf-h">${e(title)} <small>(${list.length})</small></h3>${q ? jumps(h, n, found, qIn) : ''}${!q && s?.key === 'faces' && S.filt !== 'fav' ? `<p class="lkb-note" id="lkb-facesnote">${e(w('facesNote'))}</p>` : ''}${!q && s?.kind === 'look' && s.key !== 'monster' ? skinRow(h, n) : ''}${kinds}${jason}${note ? `<p class="lkb-note" role="status">${e(note)}</p>` : ''}${inq && !list.length ? inNone(h, s, inq) : ''}${swNone}${inkNote}${coNote}`
      + (dots ? dotShelf(h, n, list) : `<div class="lkb-grid" id="lkb-grid">${shown.map(c=>tile(h, n, c, c.slot)).join('')}</div>${more}`) + (!q && s?.kind === 'ani' ? aniNo(h, n) : '') + noFigFold(h, n, noFig)
      + (S.filt !== 'fav' && !co && (!q || others.length) ? othersFold(h, n, q ? null : s, others) : '') + (q && S.filt !== 'fav' ? unseenFind(h, n, q) : '');
  }
  // 2026-12-23 SHELF (round 5; at 1536 the NPC badge and the tick lay over a two-line name; the owner's wish #5, one true mark a card):
  // the picture (the tick in its corner), the name in two lines of its own, then ONE line: the one mark the user needs (can't go on >
  // costume piece > NPC piece > no 3D yet > what it is > worn now > styles) and the picked card's code; the other marks go into its title
  function tile(h, n, c, s) {
    const e = h.esc, fk = WHO_KEY[n] + ':' + c.fav, dis = h.blocked() || (s.locked && !c.on) || !!c.grey;   // (2026-12-22 grey: can't be offered, says why)
    const ico = slotIcon(s);
    const M = [c.grey && ['lkb-grey', c.grey, c.grey], c.costume && ['lkb-costume', '✦', w('tagCostume')], c.npcw && ['lkb-npcmark', 'NPC', c.npcw], c.no3d && ['lkb-no3d', w('no3dTag'), w('noModel')],
      c.tag && (c.tag === '?' ? ['lkb-seen lkb-raw', '?', h.t('csP_raw')] : ['lkb-seen', c.tag, c.tag]), c.ani && c.drops && ['lkb-anitag', c.drops, [c.atag, c.drops].filter(Boolean).join(' · ')], c.now && c.ico && ['lkb-seen', h.t('wnWorn'), h.t('wnWorn')],
      c.badge && ['lkb-versions', c.badge, c.badge]].filter(Boolean);
    const say = [c.name, ...M.slice(1).map(m=>m[2]), c.ani && !c.drops ? c.atag : ''].filter(Boolean).join(' · ');
    const foot = (M[0] ? `<span class="${M[0][0]} lkb-mark" title="${e(M[0][2])}">${e(M[0][1])}</span>` : '') + (c.on ? rawOf(h, c) : '');
    return `<div class="lkb-tile${c.on ? ' chosen' : ''}${c.now ? ' now' : ''}${c.grey ? ' grey' : ''}"><button type="button" class="lkb-pick" id="lkb-c-${e(c.key.replace(/[^a-z0-9_-]/gi, '-'))}" data-action="${c.act}" ${c.data} aria-pressed="${!!(c.on || c.press)}"${dis ? ' disabled' : ''} title="${e(say)}">`
      + `<span class="lkb-art">${art(h, n, c, ico)}</span><small>${e(c.name)}</small></button>`
      + starBtn(h, fk, c.name)
      + (foot ? `<span class="lkb-cfoot">${foot}</span>` : '') + `</div>`;
  }
  // 2026-12-23 SHELF (EVERYTHING-12, the owner to a player: "the tool shows you the hash codes, everything"): the picked card shows the
  // piece's own code (the picked style or colour) under its name, with SHARE's copy button (lkbCopyId); quiet, a line of its own
  const cardCode = c => { const id = String(c.v?.id || c.tat?.o?.id || c.o?.id || (c.lp?.kits?.length === 1 ? c.lp.kits[0] : '') || (String(c.key || '').startsWith('cos:') ? c.key.slice(4) : '')).toLowerCase();
    return HEX8.test(id) ? '0x' + id.toUpperCase() : ''; };
  const rawOf = (h, c) => { const raw = cardCode(c), e = h.esc; return raw ? `<span class="lkg-raw lkb-raw"><code>${e(raw)}</code><button type="button" class="lkg-rawcopy" data-action="lkbCopyId" data-id="${e(raw)}" title="${e(h.t('wnCopyId'))}" aria-label="${e(`${h.t('wnCopyId')}: ${c.name}`)}">${h.icon('copy')}</button></span>` : ''; };

  // 2026-12-24 Custom Build: the pieces "Not checked yet" of the draft (look.raw [[id, state, name, place, model]], ui/npc-places.js press): in Your look,
  // in the boxes, on the figure when a model of it is there; never written (put() and the codes never read look.raw). Off with the 18+ switch
  // when its name is one of those
  function rawList(h, n) {
    const NP = window.NpcPlaces, tag = h.t('nlpRawTag') !== 'nlpRawTag' ? h.t('nlpRawTag') : w('other');
    const P = window.NpcData?.parts?.(h), ok = id => !P || P.byCode.has(id) && (adultOn() || !(P.byCode.get(id).flags & 1));   // (18+ off: its pieces are not in the list, so not on the page either)
    return (S.look[n].raw || []).filter(r=>Array.isArray(r) && HEX8.test(r[0]) && ok(r[0]) && !ADULT.test(String(r[2] || ''))).map(([id, state, name, place, model])=>{
      const sl = slots(h, n).find(x=>x.key === place);
      return {id, state:HEX8.test(state || '') ? state : BASE, name:String(name || '0x' + id.toUpperCase()), place:NP?.placeName?.(h, place) || sl?.label || w('other'), key:String(place || ''), model:String(model || ''),
        pic:window.NpcData?.art?.(h, id, model) || '', box:LWR()?.boxOf?.({cat:sl?.cat || '', sub:'', name:String(name || '')}) || 'gear', tag};
    });
  }
  // ---- Your look ---------------------------------------------------------------------------------------------------------------
  const personFav = (h, n, look, ch) => (look.pfav?.look === look.face && look.pfav.key) || window.NpcPeople?.favOf?.(h, n, look.face) || ch + look.face;   // (2026-12-24 the star of their card in the window NPCs)
  // 2026-12-24 every one of the game's people names the same clear covers over the eyes: they go into the save, but they are no piece anybody sees: no box, no row
  const coverEye = (h, n, id, state) => seat(h, n, id, state).place === 'f87ba513';
  function rows(h, n) {
    const look = S.look[n], X = C(h, n), b = barber(h), out = [];
    if (look.face === 'npc' && look.npc) out.push({lock:'face', slot:nw(h, 'npcRow'), name:look.npc.name || nw(h, 'npcDefault'), pic:`<span class="lkb-face lkb-npcface"><b>${h.esc(letters(look.npc.name || 'NPC'))}</b></span>`, act:'lkbOffLook', data:'',
      tag:nw(h, 'npcTag', {n:npcCount(look.npc)}), dress:look.npc.outfit.length > 0, body:look.npc.body?.length ? 'body' : 'face', fav:'npc:' + (look.npc.name || '')});   // 2.1.3 an NPC from IDs
    else if (look.face && onlyFace(h, n, lookOf(h, n, look.face))) { const l = lookOf(h, n, look.face); out.push({lock:'face', slot:w('s_faces'), name:l.name, pic:facePic(h, n, l), act:'lkbOffLook', data:'', tag:npSay(h, 'faceOnly'), dress:false, body:'face', fav:personFav(h, n, look, 'fo:')}); }   // 2026-12-23
    else if (look.face) { const l = lookOf(h, n, look.face); out.push({lock:'face', slot:isMonster(l) ? w('s_monster') : w('s_face'), name:l?.name || look.face, pic:l ? facePic(h, n, l) : '', act:'lkbOffLook', data:'', tag:w(lookBody(l) === 'face' ? 'tagFaceOnly' : 'tagFace'), dress:!!l?.clothes, body:lookBody(l), fav:personFav(h, n, look, 'ch:')}); }
    for (const [slot, kind] of HAIR_PARTS) {
      const cur = look.hair[slot]; if (!cur) continue;
      if (cur.src === 'bb') { const o = bbOffer(b, n, kind).find(x=>x.id === cur.id); out.push({lock:slot, slot:w('s_' + slot), name:o?.name || cur.id, pic:o && h.hairPic && (o.pic || o.alike?.length) ? h.hairPic(o, kind) : '', t3:o?.model || '', act:'lkbOffHair', data:`data-slot="${slot}"`, tag:w('tagSave'), fav:`bb:${kind}:${cur.id}`}); }
      else { const x = lpById(h, n, cur.id), fig = partOf(n, x), l = [fig, ...(x?.looks || [])].map(i=>lookOf(h, n, i)).find(Boolean);
        out.push({lock:slot, slot:w('s_' + slot), name:lpName(x) || cur.id, pic:l ? facePic(h, n, l) : '', act:'lkbOffHair', data:`data-slot="${slot}"`, tag:w(fig ? 'tagSave' : 'tagNoFig'), fav:'lp:' + cur.id}); }
    }
    const tats = look.ink.add.length + look.ink.off.length ? new Map(tatList(h, n).map(x=>[x.o.id, x])) : null;
    for (const id of look.ink.add) { const x = tats.get(id); if (x?.worn) continue;   // 2026-12-24 a tattoo taken off leaves the list at once (no row whose x brings it back)
      out.push({lock:'tt:' + id, slot:w('s_tat', {place:h.t('ttZ' + (x?.zone || 'none'))}), name:x?.name || id, pic:x ? tatPic(h, x.o) : '', act:'lkbOffTat', data:`data-id="${h.esc(id)}"`, tag:w(x?.fig ? 'tagSave' : 'tagNoFig'), fav:'tt:' + id}); }
    for (const kind of SET_KINDS) for (const id of look.sets[kind]) { const x = lpById(h, n, id); out.push({lock:'set:' + id, slot:kind === 'nails' ? w('s_nails') : x && lpSort(x) === 'makeup' ? lx(h, 'S_lpmakeup') : w('s_tattoos'), name:lpName(x) || id, pic:partPic(x), act:'lkbOffSet', data:`data-slot="${kind}" data-id="${h.esc(id)}"`, tag:w(kind !== 'nails' && partSeen(h, n, x) ? 'tagSave' : 'tagNoFig'), fav:'lp:' + id}); }
    for (const [id, st0] of look.wear) {
      if (coverEye(h, n, id, st0)) continue;
      const x = X?.map.get(id), vs = x ? x.t.v.filter(canV) : [], k = vs.findIndex(v=>v.id === id);
      out.push({lock:'w:' + (x?.t.k || id), slot:x ? (costumeT(x.t) ? catName(h, n, X.place(x.t).cat) : kindLabel(h, kindOf(x.t, X.place(x.t))) || subName(h, n, x.t)) : w('other'),   /* 2026-12-23 (LIVE: earbuds read "Bags & gear: Other"): the rail's name of its kind */ name:about(h, n, id).name, pic:x ? wearPic(h, n, x.t, x.v) : '', t3:x?.v.item3d || id, tone:x?.v.tone || '',
        act:'lkbOffWear', data:`data-id="${h.esc(id)}"`, tag:x?.v.allow ? w('tagCostume') : w('tagSave'), fav:'w:' + (x?.t.k || x?.t.name || id),
        step:vs.length > 1 ? {k, total:vs.length, act:'lkbStyle', data:`data-id="${h.esc(id)}"`} : null, sw:vs.length > 1 ? vs : null, id, same3d:vs.length > 1 && sameOnFigure(n, vs)});
    }
    out.push(...moreRows(h, n));   // 2026-12-22 eyes and the shops' cosmetics
    if (!window.NpcLook?.build) for (const r of rawList(h, n)) out.push({lock:'raw:' + r.id, slot:r.place, name:r.name, pic:r.pic, act:'nlpRawOff', data:`data-id="${h.esc(r.id)}"`, tag:r.tag, fav:'', raw:true, id:r.id, state:r.state});   // 2026-12-24 Custom Build: shown, never written (ui/npc-look.js draws its own rows of them)
    for (const r of aniPicks(h, n)) out.push({lock:'ani:' + r.id, slot:lx(h, 'S_animals'), name:r.name, pic:aniPic(h, n, r), act:'lkbAni', data:`data-id="${h.esc(r.id)}"`, tag:lx(h, 'TagNoFig'), fav:'ani:' + r.id});
    return out;
  }
  // 2.2.0 a small picture of a worn piece: while 3D is on, drawn from the very model the figure wears, in its own colour (a style's
  // picture shows one colour for all); until it is there, or without a model, the picture of its style, else the icon of its box; none
  // of an 18+ name
  function smallPic(h, n, a, ico) {
    if (ADULT.test(a.name)) return `<span class="lkb-ph" aria-hidden="true">${h.icon(ico)}</span>`;
    const own = a.slot === RING ? '' : fitsArt(h, a.id, a.state); if (own) return own;
    const pic = a.x ? wearPic(h, n, a.x.t, a.x.v) : a.slot === RING ? (ringArt(a.id) ? h.picBox('g', {pic:'', uiPic:ringArt(a.id), credit:CREDIT, icon:'gem', sg:''}, '', '', true) : '') : a.pic && /^[a-z0-9_]{1,48}$/.test(a.pic) ? h.picBox('g', {pic:a.pic, credit:CREDIT, icon:'shirt', sg:''}, '', '', true) : '';
    return exact(h, n, a.item3d, pic, ico, a.tone);
  }
  // 2026-12-24 (the owner: "exactly the same in the photo"; seen live: a black cap worn, a white one in the box): the picture of a worn piece of the big list is in
  // the colour that is worn: the card's photo where it is of this very version (or one that looks the same), else drawn by our own figure, the photo until then
  const NO_THUMB = new Set(['a997270c', 'b26e035d', '768bc00a', '1fa32872', '908852af', '34596ce1', '3817131d', '44925bfd', '96b79275']);      // (bras, underwear, bare parts: their photo)
  function wornArt(h, n, id, state, cls = '') {
    const g = listAt(h, id, state, true), c = g?.card; if (!c || ADULT.test(c.label || '')) return '';
    const pic = window.NpcData.art(h, id, c.model, cls, state), code = c.own || c.pic, v = g.v, p = v.key === code ? v : c.codes.find(x=>x.key === code);
    return p && (p === v || p.a === v.a && p.cs === v.cs && p.col === v.col) || NO_THUMB.has(c.cat) || window.NpcData.photo(id, c.model, state)?.exact ? pic : exact(h, n, id, pic, 'hanger');   // (exact: 2026-12-27, a photo of this very colour)
  }
  // where a piece worn comes from, in words
  function tagOf(h, x) {
    if (x.why) return h.t(x.why === 'off' ? 'wnTaken' : x.why === 'only' ? 'wnOnlyList' : 'wnPlace');
    if (x.src === 'pick') return h.t('wnYourPick');
    if (x.src !== 'look') return h.t('wnWorn');
    return x.how === 'same' ? h.t('wnSame') : x.how === 'near' ? h.tv('wnNear', {name:x.of?.name || '?'}) : h.t('wnFromLook');
  }
  // the boxes beside the figure (ui/look-wear.js): every piece worn with its picture; a click opens the box, the x takes the piece off,
  // the plus opens the section of the shelf that has the most pieces for it
  const boxOf = (h, n, a) => LWR().boxOf({place:a.id ? seat(h, n, a.id, a.state).place : '', slot:a.slot, cat:a.x ? C(h, n).place(a.x.t).cat : a.cat, sub:a.x ? C(h, n).place(a.x.t).sub : a.sub, name:a.name});
  function gearSlots(h, n, all) {
    const out = {}, X = C(h, n), most = {};
    for (const g of Object.keys(PART_SLOT)) { const s = partSlot(all, g); if (s) out[g] = s; }   // 2026-12-22 hair, beard, eyes, teeth, tattoos
    for (const s of all) if (s.kind === 'cos' && s.ck === 'piercings' && !out.earrings) out.earrings = s;
    if (LWR() && X) for (const s of all) if (s.kind === 'wear' && !s.key.startsWith('n:')) {
      const k = {}; for (const t of s.tiles) { const p = X.place(t), b = LWR().boxOf({slot:t.slot, cat:p.cat, sub:p.sub}); k[b] = (k[b] || 0) + 1; }
      const own = LWR().boxOf({cat:s.cat, sub:s.key.split(':')[2] || ''});   // 2026-12-22: a slot of the box's own kind first (Jackets for the jacket box, not Tops with its hoodies)
      for (const b in k) if (k[b] + (b === own ? .5 : 0) > (most[b] || 0)) { most[b] = k[b] + (b === own ? .5 : 0); out[b] = s; }
    }
    return out;
  }
  // (LIVE F3, 2026-12-22: Lucia's Gear has costume pieces only: its plus and Pick another open them, with the Costume pieces chip on)
  function gearAny(h, n, all) {
    const a = gearSlots(h, n, all); if (S.costume) return a;
    S.costume = true; try { const b = gearSlots(h, n, slots(h, n)); for (const k in b) if (!a[k]) a[k] = {...b[k], costume:true}; } finally { S.costume = false; }
    return a;
  }
  // 2026-12-23 SHELF (the owner's wish FRAME-2): a picked piece's box card has its colours and Lock, as in Your look
  function boxMore(h, n, id, name) {
    const X = C(h, n), x = X?.map.get(id); if (!x) return {};
    const e = h.esc, off = h.blocked(), vs = x.t.v.filter(canV), key = 'w:' + (x.t.k || id), locked = S.locks[n].has(key);
    const sw = vs.length > 1 ? `<div class="lkb-swatches lkg-sw" role="group" aria-label="${e(h.t('apColours') || '')}: ${e(name)}">${vs.slice(0, 24).map((v, i)=>`<button type="button" class="lkb-sw${v.id === id ? ' on' : ''}" data-action="lkbTone" data-id="${e(id)}" data-to="${e(v.id)}" aria-pressed="${v.id === id}" title="${e(v.tone || w('colour', {k:i + 1, n:vs.length}))}" aria-label="${e(v.tone || w('colour', {k:i + 1, n:vs.length}))}" style="--sw:${swatch(v)}"${off ? ' disabled' : ''}></button>`).join('')}</div>` : '';
    return {extra:sw, lock:`<button type="button" class="lkb-btn small lkg-lock${locked ? ' on' : ''}" data-action="lkbLock" data-key="${e(key)}" aria-pressed="${locked}" title="${e(w(locked ? 'unlock' : 'lock'))}" aria-label="${e(nw(h, locked ? 'aLocked' : 'aLock') + ': ' + name)}">${h.icon('lock')}<span>${e(nw(h, locked ? 'aLocked' : 'aLock'))}</span></button>`};
  }
  // 2026-12-24 Custom Build (the boxes: "a press on a box opens the place of its piece in the new list"): the place on the left that holds what the box shows
  function boxPlace(h, n, g) {
    const W = worn(h, n).all, at = x => { const a = about(h, n, x.id); return boxOf(h, n, {...a, slot:x.slot || a.slot}); };
    const x = [...W].reverse().find(y=>at(y) === g);
    // 2026-12-24 (L) the big list: its place for the box (2026-12-25: of the piece the box shows, the last one in it)
    { const X = window.NpcPlaces?.forBox?.(API, h, n, g, rawList(h, n).filter(y=>y.box === g).pop()?.id || x?.id); if (X !== undefined) return X; }
    if (!window.NpcPlaces?.step?.()) return null;
    const all = slots(h, n);
    if (x) { const s = all.find(y=>y.tiles?.some(t=>t.v.some(v=>v.id === x.id))); if (s) return s; }
    const r = rawList(h, n).find(y=>y.box === g); return r ? all.find(y=>y.key === r.key) || null : null;
  }
  // 2026-12-23 the box whose shelf is open (a click on it, or on that piece of the figure): its ring, and where a pasted code goes
  const boxSel = () => S.gear || (S.box && S.boxAt === S.slot && !S.q.trim() ? S.box : '');
  function gear(h, n, all) {
    const LW = LWR(); if (!LW?.boxes) return '';
    const W = worn(h, n), at = gearAny(h, n, all), ico = new Map(LW.GEAR.map(g=>[g.id, g.icon]));
    const exactPic = a => ADULT.test(a.name || '') ? '' : wornArt(h, n, a.id, a.state);   // 2026-12-24 the exact photo with its small credit
    const item = x => { const a = about(h, n, x.id), box = boxOf(h, n, {...a, slot:x.slot || a.slot}); return {id:x.id, name:full(a), box, src:x.src, tag:tagOf(h, x), pic:exactPic(a) || smallPic(h, n, a, ico.get(box) || 'hanger'), back:!!x.why, share:!x.why && canShare(a), ...(x.src === 'pick' && !x.why ? boxMore(h, n, x.id, full(a)) : {}), raw:!x.why && canShare(a) ? '0x' + x.id.toUpperCase() : ''}; };
    const SP = shareParts(h, n).parts, mine = p => { const x = window.XOCodes ? partShare(h, n, p.id, SP) : null; return x ? {...p, share:true, raw:x.raw} : p; };   // 2026-12-23 hair, tattoos ...: Copy code too
    const raws = rawList(h, n).map(r=>({id:r.id, name:r.name, box:r.box, src:'raw', tag:r.tag, pic:r.pic || `<span class="lkb-ph">${ico.get(r.box) ? LW.icon?.(h, ico.get(r.box)) || '' : ''}</span>`, back:false, share:false, take:['nlpRawOff', `data-id="${h.esc(r.id)}"`]}));   // 2026-12-24 Custom Build
    const parts = partItems(h, n), faced = parts.some(p=>p.id === 'face');               // (2026-12-24 the person's name stands for their face)
    return LW.boxes({esc:h.esc, icon:h.icon, t:h.t, tv:h.tv}, [...W.all.filter(x=>!coverEye(h, n, x.id, x.state)).map(item).filter(x=>!(faced && x.box === 'face')), ...raws, ...parts.map(mine)], {open:S.gear, sel:boxSel(), off:h.blocked(), gone:W.gone.map(item), add:b=>!!at[b] || !!window.NpcPlaces?.boxHas?.(h, n, b, all) || !!S.wear[n]?.loading,   // (2026-12-25: the big list's places too: 19 of the 21 boxes opened their card and never their list)
      who:w(WHO_KEY[n]), made:S.made,
      field:h.tipField ? (g, full) => h.tipField(g, full) : '', tip:h.tip?.() || null, hide:partHide(h, n, all)});   // (2026-12-22: the boxes of no wardrobe place too)
  }
  // ---- 2.2.0 sharing (the owner, 2026-12-22: "where did you get this necklace? ... he can copy the code for him and he will share it
  // straight away ... or he can give him the full outfit"): our own code (ui/xo-codes.js) of one piece worn (lkbCopyOne), or of everything
  // worn with the character (lkbShare: the share window, ui/sharehub.js wearShare). A pasted one comes in through take()
  const canShare = a => HEX8.test(a.id) && clean18(a);
  // 2026-12-23 (the owner: "where did you get this necklace? he can copy the code for him"; CODES-11: tattoos matter): a part worn has its code
  // too. key: a box card's ('hair-hair', 'hair-beard', 'eyes', 'cos-<id>', 'tt-<id>', 'body') or a row's of Your look ('hair', 'cos:<id>', 'tt:<id>',
  // 'set:<id>' ...) -> {parts (what of shareParts it is: a hairstyle with its colour), name, raw: its own 8-digit ID when it has one}
  const PART_OF = {hair:['style', 'colour'], beard:['beard', 'beardColour'], brows:['brows'], lashes:['lashes']};
  function partShare(h, n, key, P = shareParts(h, n).parts) {
    const k = String(key || '').replace(/^hair-/, ''), m = /^(cos|tt|set)[:-](.+)$/.exec(k), slot = PART_OF[k];
    const got = slot ? P.filter(x=>(x.how === 'bb' && slot.includes(x.kind)) || (x.how === 'lp' && x.kind === k)) : k === 'eyes' ? P.filter(x=>x.how === 'lp' && x.kind === 'eyes') : k === 'body' ? P.filter(x=>x.how === 'body')
      : m ? P.filter(x=>x.id === m[2] && (m[1] === 'cos' ? x.how === 'cos' : m[1] === 'tt' ? x.how === 'ink' : x.how === 'lp')) : [];
    if (!got.length) return null;
    const tail = String(got[0].id || '').split('-').pop();
    return {parts:got.map(({how, kind, id, kits, whole})=>({how, kind, id, ...(how === 'body' ? {kits, whole} : {})})), name:got[0].name, raw:got[0].how !== 'body' && HEX8.test(tail) ? '0x' + tail.toUpperCase() : ''};
  }
  async function copyOne(h, n, id) {
    const x = worn(h, n).all.find(y=>y.id === id), a = x && about(h, n, id), p = x ? null : partShare(h, n, id);
    const code = a && canShare(a) ? window.XOCodes?.make(n, [[id, x.state]]) || '' : p ? window.XOCodes?.make(n, [], {parts:p.parts}) || '' : '';
    if (!code) return;
    S.made = {id, code}; paint(h);                     // the code stands in the card too: a browser that does not let us copy leaves it to mark
    try { await h.copy(code); h.toast?.(h.tv('wnCopied', {name:a ? full(a) : p.name})); } catch { h.toast?.(h.t('wnCopyNo'), 'error'); }
    h.find('#lkg-c-' + String(id).replace(/[^a-z0-9_-]/gi, '-'))?.focus?.({preventScroll:true});
  }
  // ... a piece by its 8-digit ID (the number stands beside it as text). 2026-12-24 (the owner, rule 14: "Only they can copy XO codes"): what
  // lands in the clipboard is OUR code of that piece (XOCodes.make), never the bare number
  async function copyId(h, raw) {
    if (!/^0x[0-9A-F]{8}$/.test(raw)) return;
    const n = S.n, id = raw.slice(2).toLowerCase(), x = worn(h, n).all.find(y=>y.id === id) || (S.look[n].raw || []).map(r=>({id:r[0], state:r[1]})).find(y=>y.id === id);
    const st = x?.state || C(h, n)?.map.get(id)?.v?.state || BASE, a = about(h, n, id);
    const code = window.XOCodes?.make?.(n, [[id, HEX8.test(st) ? st : BASE]]) || '';
    if (!code) { h.toast?.(h.t('wnCopyNo'), 'error'); return; }
    try { await h.copy(code); h.toast?.(h.tv('wnCopied', {name:a?.name ? full(a) : raw})); } catch { h.toast?.(h.t('wnCopyNo'), 'error'); }
  }
  // what the share window gets: {who, pieces: [{id, state, name, pic (HTML)}], look: the character on the figure (or the one the
  // save has on already) {id, name}, left: the names of what no code of ours can hold}; null: nothing is worn and nobody else is on.
  // 2026-12-23 the whole look (XO2; the owner: "he will get everything, he will wear everything"): parts [{how, kind, id | kits, whole,
  // name, pic}] (hair and its colour, beard, brows, lashes, eyes, the shop's cosmetics, tattoos, other characters' parts, the body sliders),
  // npc: an NPC from IDs (its pieces, with its clothes or not) - each as it is on the figure after the picks
  // 2026-12-23 Take from this NPC (ui/npc-parts.js): the parts of look l that come, picked in this edit (its ticks) or on now in the save (the row's
  // 'took'); null: the whole person. Its name in the share window: "Mandy: face, hair"
  const WITHOUT = ['face', 'hair', 'body'];
  function takeOf(h, n, l, picked) {
    const NP = window.NpcParts; if (!NP || !l) return null;
    if (picked) { const v = NP.value?.(n, l); return Array.isArray(v) ? v : null; }
    const t = h.took?.(n); return t && t.look === l.id && Array.isArray(t.parts) ? t.parts.filter(p=>typeof p === 'string') : null;
  }
  const takeName = (h, l, keep) => { const NP = window.NpcParts, say = k => NP?.say?.({lang:()=>LANG}, k) || k; return `${l.name}: ${(NP?.PARTS || keep).filter(p=>keep.includes(p)).map(p=>say('p_' + p)).join(', ')}`; };
  const lpTitle = (h, x) => { try { return window.LookParts?.title?.(h, x) || lpName(x); } catch { return lpName(x); } };   // (its name in the ten languages: "Bones's tattoo: upper body")
  function shareParts(h, n) {
    const look = S.look[n], out = [], left = [], b = barber(h), e = h.esc, whole = !!wholeOf(h, n), put = (x, name, pic = '') => { if (!out.some(y=>y.how === x.how && y.id === x.id)) out.push({...x, name, pic}); };
    if (whole) return {parts:[], left:[]};                // (a whole character comes as it is: its look is in the code)
    const lpOn = (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n])?.on || [];
    for (const [slot, kind, tone] of HAIR_PARTS) {
      if (slot === 'beard' && n !== 1) continue;
      const cur = look.hair[slot], picked = cur?.src === 'bb' || cur?.src === 'lp';
      const lpNow = !picked ? lpHair(h, n, slot)?.x || null : null;
      if (cur?.src === 'lp' || lpNow) { const x = lpById(h, n, cur?.src === 'lp' ? cur.id : lpNow.id); if (x) put({how:'lp', kind:slot, id:x.id}, lpTitle(h, x)); continue; }
      const id = cur?.src === 'bb' ? cur.id : bbMine(h, n) ? bbNow(b, n, kind) : '', o = id && bbOffer(b, n, kind).find(x=>x.id === id);
      if (o) put({how:'bb', kind, id:o.id}, o.name);   // (no picture in the share window: a hair picture's credit has no place there, 2026-12-23 live)
      if (tone && (o || cur?.src === 'bb')) { const c = look.hair[tone] || (bbMine(h, n) ? bbNow(b, n, tone) : ''), t = c && bbOffer(b, n, tone).find(x=>x.id === c); if (t) put({how:'bb', kind:tone, id:t.id}, t.name); }
    }
    const eye = look.eyes === 'own' ? '' : look.eyes || (!look.face ? eyesWorn(h, n) : '');
    if (eye) { const x = eyeById(h, n, eye) || lpById(h, n, eye); if (x) put({how:'lp', kind:'eyes', id:x.id}, x.name || lpName(x), dotArt(h, {dot:x.colour || '', eye:eyeTile(x)})); }
    for (const kind of SET_KINDS) { const ids = [...new Set([...look.sets[kind], ...(!look.face ? lpOn.filter(y=>lpById(h, n, y.id)?.kind === kind).map(y=>y.id) : [])])];
      // 2026-12-23 a set and one of its pieces (look_parts offers each piece alone too): each kit once, the set holds it
      const inSets = new Set(ids.map(id=>lpById(h, n, id)).filter(x=>x?.kits?.length > 1).flatMap(x=>x.kits));
      for (const id of ids) { const x = lpById(h, n, id); if (x && !(x.kits?.length === 1 && inSets.has(x.kits[0]))) put({how:'lp', kind, id}, lpTitle(h, x)); } }
    if (cosOk(h, n)) for (const kind of COS_KINDS) for (const y of cosAfter(h, n, kind)) if (!y.gone && y.r) put({how:'cos', kind, id:y.r.id}, cosName(h, y.r), dotArt(h, {dot:DOT_COS.has(kind) ? cosDot(y.r) : undefined, ico:COS_ICON[kind]}));
    for (const x of tatList(h, n)) { const off = look.ink.off.includes(x.o.id), add = look.ink.add.includes(x.o.id);
      if ((x.worn && !off) || (!x.worn && add)) put({how:'ink', id:x.o.id}, x.name); }
    const B = h.ch?.()?.body, st = bodyState(h, n);
    if (B?.table && st && (st.own || st.pending)) { try { const kits = B.table().map(s=>B.kit(n, s.id)).filter(k=>HEX8.test(k || ''));
      if (kits.length) put({how:'body', kits, whole:true, id:'body'}, lx(h, 'BodyShape')); } catch { /* no body here */ } }
    for (const r of aniPicks(h, n)) left.push(r.name);      // (monsters' and animals' pieces go their own ways: no code holds them)
    try { const a = skinOf(h, n); if (a?.can && a.on) out.push({how:'skin', id:'skin', name:npSay(h, 'csSkinMatch') || 'Match body to face', pic:''}); } catch { /* no Characters here */ }   // 2026-12-23 Match body to face
    return {parts:out.slice(0, 160), left};
  }
  function shareSpec(h, n) {
    const all = [...worn(h, n).all, ...headOn(h, n, true).filter(x=>!x.why)].map(x=>({id:x.id, state:x.state, a:about(h, n, x.id, x.state)})), can = all.filter(x=>canShare(x.a)), most = 24;      // (what a share code holds: ui/xo-codes.js MOST)
    const F = S.look[n].face, l = lookOf(h, n, F === 'npc' ? '' : F || h.lookNow?.(n) || ''), pieces = can.slice(0, most).map(x=>({id:x.id, state:x.state, name:full(x.a), pic:smallPic(h, n, x.a, 'hanger')}));
    const P = shareParts(h, n), v = F === 'npc' ? S.look[n].npc : null;
    if (!l && !v) P.parts = P.parts.filter(p=>p.how !== 'skin');   // (Match body to face goes only with a face)
    const keep = l ? takeOf(h, n, l, F === l.id) : null, gone = keep ? WITHOUT.filter(p=>(window.NpcParts?.has?.(l) || []).includes(p) && !keep.includes(p)) : [];
    if (gone.length && gone.length < WITHOUT.length) P.parts.push(...gone.map(id=>({how:'without', id, name:''})));   // 2026-12-23 Take from this NPC: what of the person does not come
    const npc = v ? {face:v.face, hair:v.hair, body:v.body, outfit:v.outfit, dressed:!!S.look[n].dressed, ...(typeof v.crowd === 'string' ? {crowd:v.crowd} : {}), name:v.name || nw(h, 'npcDefault')} : null;
    const left = [...can.slice(most).map(x=>full(x.a)), ...P.left, ...(S.look[n].hair.before === true ? [h.t('bbBefore')] : [])];   // (2026-12-23: kept on this PC only: it can't be shared)
    return pieces.length || l || P.parts.length || npc ? {who:n, pieces, look:l ? {id:l.id, name:gone.length ? takeName(h, l, keep) : l.name} : null, left, parts:P.parts, npc} : null;
  }
  const shareBtn = (h, id) => typeof h.share === 'function' && window.XOCodes ? `<button type="button" class="lkb-btn small lkb-share" id="${id}" data-action="lkbShare" title="${h.esc(h.tv('wnShareTip', {who:w(WHO_KEY[S.n])}))}">${h.icon('share')}<span>${h.esc(h.t('wnShare'))}</span></button>` : '';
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
    const X = window.NpcLook?.build?.(API, h, n); if (typeof X === 'string') return X;   // 2026-12-23 Custom Build
    const e = h.esc, R = rows(h, n), off = h.blocked(), look = S.look[n], SP = window.XOCodes ? shareParts(h, n).parts : [];
    // 2026-12-23 each row has the code of what it is: a piece of clothing worn, or hair, eyes, a tattoo, a shop item (partShare)
    const copyKey = r => r.id && HEX8.test(r.id) ? (worn(h, n).all.some(y=>y.id === r.id) && canShare(about(h, n, r.id)) ? r.id : '') : r.lock && partShare(h, n, r.lock, SP) ? r.lock : '';
    const row = r => {
      const locked = S.locks[n].has(r.lock), fk = WHO_KEY[n] + ':' + r.fav, fav = favs().has(fk), ck = window.XOCodes ? copyKey(r) : '';
      const stepper = r.step ? `<div class="lkb-step"><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="-1" ${r.step.data} aria-label="${e(w('prev'))}"${off ? ' disabled' : ''}>‹</button><span>${e(w('style', {k:r.step.k + 1, n:r.step.total}))}</span><button type="button" class="lkb-arrow" data-action="${r.step.act}" data-dir="1" ${r.step.data} aria-label="${e(w('next'))}"${off ? ' disabled' : ''}>›</button></div>` : '';
      const sw = r.sw ? `<div class="lkb-swatches" role="group" aria-label="${e(r.name)}">${r.sw.slice(0, 24).map((v, i)=>`<button type="button" class="lkb-sw${v.id === r.id ? ' on' : ''}" data-action="lkbTone" data-id="${e(r.id)}" data-to="${e(v.id)}" aria-pressed="${v.id === r.id}" title="${e(v.tone || w('colour', {k:i + 1, n:r.sw.length}))}" aria-label="${e(v.tone || w('colour', {k:i + 1, n:r.sw.length}))}" style="--sw:${swatch(v)}"${off ? ' disabled' : ''}></button>`).join('')}</div>` : '';
      // 2.1.11 the box named with the look, and what it does as it is now: a body of its own (body kits, a monster: 'body'; Characters'
      // own-body looks: 'own') or a face with hair only ('face'); her or his by the side the look is on
      const rf = r.dress ? faceFit(h, n) : null, T = r.dress && tried(h, n) ? lookWears(h, n, true) : null, none = r.dress && !dressable(h, n), on = look.dressed && !none;   // 2.1.17: none can show: the box stays off
      const say = !r.dress ? '' : on ? nw(h, (r.body === 'own' ? 'dressOwn' : r.body === 'face' ? 'dressFace' : 'dressBody') + (n === 0 ? 'She' : 'He')) : nw(h, r.body === 'face' ? 'dressKeepFace' : 'dressKeepBody');
      // 2.1.17 LOOK CLOTHES THAT SHOW: how many of its clothes can show (engine 'fit', or the IDs' 'shows'), and what stays where they can't
      const m = Number(rf?.of) || 0, k = Math.min(m, Number(rf?.show) || 0);
      const fit = T ? ' ' + fitWords(h, T) : r.dress && m > 0 ? ' ' + nw(h, k >= m ? 'dressFitAll' : k > 0 ? 'dressFitSome' : 'dressFitNone', {n:k, m, left:m - k}) : '';
      const dress = r.dress ? dressBox(h, n, r) : '';
      const same = r.same3d ? `<span class="lkb-tag lkb-same3d">${e(w('sameColours'))}</span>` : '';
      return `<li class="lkb-row"><span class="lkb-rart">${r.id ? fitsArt(h, r.id, r.state) || exact(h, n, r.t3, r.pic, 'hanger', r.tone) : r.pic || exact(h, n, r.t3, '', 'hanger')}</span><div class="lkb-rtext"><div class="lkb-rslot">${e(r.slot)}</div><div class="lkb-rname">${e(r.name)}</div>${stepper}${sw}${same}<span class="lkb-tag">${e(r.tag)}</span>${dress}</div>`
        + `<div class="lkb-acts">${ck ? `<button type="button" class="lkb-act lkb-copy" data-action="lkbCopyOne" data-id="${e(ck)}" title="${e(h.t('wnCopy'))}" aria-label="${e(h.t('wnCopy') + ': ' + r.name)}">${h.icon('copy')}<span>${e(h.t('wnCopy'))}</span></button>` : ''}<button type="button" class="lkb-act lkb-lock${locked ? ' on' : ''}" data-action="lkbLock" data-key="${e(r.lock)}" aria-pressed="${locked}" title="${e(w(locked ? 'unlock' : 'lock'))}" aria-label="${e(nw(h, locked ? 'aLocked' : 'aLock') + ': ' + r.name)}">${h.icon('lock')}<span>${e(nw(h, locked ? 'aLocked' : 'aLock'))}</span></button>`
        + `<button type="button" class="lkb-act lkb-x" data-action="${r.act}" ${r.data} title="${e(w('take'))}" aria-label="${e(nw(h, 'aRemove') + ': ' + r.name)}"${off ? ' disabled' : ''}>${h.icon('x')}<span>${e(nw(h, 'aRemove'))}</span></button>`
        + (r.fav ? `<button type="button" class="lkb-act lkb-heart small${fav ? ' on' : ''}" data-action="lkbFav" data-key="${e(fk)}" aria-pressed="${fav}" title="${e(w(fav ? 'favDel' : 'favAdd'))}" aria-label="${e(nw(h, 'aFav') + ': ' + r.name)}">${star(fav)}<span>${e(nw(h, 'aFav'))}</span></button>` : '') + `</div></li>`;
    };
    const any = R.length || look.off?.length;
    return `<div class="lkb-buildhead"><h3>${e(w('yours'))}</h3><div class="lkb-headacts"><button type="button" class="lkb-btn small" id="lkb-undo" data-action="lkbUndo"${off || !S.hist[n].length ? ' disabled' : ''}>${e(w('undo'))}</button>`
      + `<button type="button" class="lkb-btn small" id="lkb-redo" data-action="lkbRedo"${off || !S.redo[n].length ? ' disabled' : ''}>${e(w('redo'))}</button><button type="button" class="lkb-btn small" id="lkb-clear" data-action="lkbClear"${off || !any ? ' disabled' : ''}>${e(w('clear'))}</button></div></div>`
      + `<p class="lkb-count">${e(R.length ? (R.length === 1 ? w('countOne') : w('count', {n:R.length})) : w('empty'))}</p>${inkLine(h, n)}${colours(h, n)}<ul class="lkb-picks" id="lkb-picks">${R.map(row).join('')}</ul>${wearing(h, n)}${oneToneNote(h, n)}`
      + `<div class="lkb-foot" id="lkb-foot">${foot(h, n, any, off)}</div>`;
  }
  // under the look (2026-12-23, every pick counts at once): how it stands with the changes, the way on (the Review, then Prepare changes), what is
  // good to know before the game, folded; the outfit for the wardrobe and Keep in My looks are the small ones
  function foot(h, n, any, off) {
    const e = h.esc, X = stand(h, n), warn = X.kind === 'none' ? [] : warnings(h, n), kits = outfitOf(h, n).kits.length > 0;
    const twice = X.kind === 'bad' && S.msg?.n === n && S.msg.kind === 'bad' && S.msg.text.startsWith(X.text);      // (said above, with its button)
    // 2026-12-23 BRIDGE: the engine's quiet check a moment after the last pick (app.js PC.tick): what can't go together, with Fix it for me
    const cl = X.kind !== 'wait' && X.kind !== 'none' ? h.clash?.(n) : null;
    // (ROUND5 B2: never green while the Review has something to fix: how many, and the press that shows them)
    const fix = X.kind === 'ok' ? h.fixes?.() || 0 : 0; if (fix) Object.assign(X, {kind:'bad', text:h.tv('brgFix', {n:fix})});
    return (twice ? '' : `<p class="lkb-state ${X.kind}" id="lkb-state" role="${X.kind === 'bad' ? 'alert' : 'status'}">${X.kind === 'ok' ? h.icon('check') : X.kind === 'none' ? '' : h.icon(X.kind === 'wait' ? 'refresh' : 'alert')}<span>${e(X.text)}</span></p>`)
      + (fix ? `<button type="button" class="lkb-btn small" id="lkb-fixgo" data-action="lkbReview">${e(h.t('pcShow'))}</button>` : '')
      + (cl ? `<div class="lkb-state bad lkb-clash" id="lkb-clash" role="alert">${h.icon('alert')}<span>${e(h.tv('brgClash', {why:cl.text}))}</span>${cl.fix || ''}</div>` : '')
      + (X.kind !== 'wait' ? (h.late?.(n) || []).map(x=>`<div class="lkb-state part lkb-late" role="note">${x}</div>`).join('') : '')
      + `<button type="button" class="btn primary lkb-apply" id="lkb-apply" data-action="lkbReview"${off ? ' disabled' : ''}>${h.icon('check')}<span>${e(h.t('barReview'))}</span></button>`
      + `<p class="lkb-next" id="lkb-next">${e(nw(h, 'applyNext', {button:h.t('generate')}))}</p>`
      + (warn.length ? `<button type="button" class="lkb-btn small lkb-goodbtn" id="lkb-good" data-action="lkbGood" aria-expanded="${S.good}" aria-controls="lkb-goodlist">${h.icon('info')}<span>${e(w('putWarn'))}</span>${h.icon('chevron', 'lkb-chev')}</button>`
        + `<ul class="lkb-warnlist lkb-goodlist" id="lkb-goodlist"${S.good ? '' : ' hidden'}>${warn.map(x=>`<li>${e(x)}</li>`).join('')}</ul>` : '')
      + `<div class="lkb-footrow">` + (kits ? `<button type="button" class="lkb-btn small" id="lkb-outfit" data-action="lkbOutfit"${off || S.busy ? ' disabled' : ''}>${h.icon('shirt')}<span>${e(h.t('wnOutfit'))}</span></button>`
        + (window.NpcWardrobe?.game?.foot?.(h, n, off || S.busy) || '') : '')   // 2026-12-24 HOOK (Trial): "Use as gym outfit / sleepwear ..." (ui/npc-wardrobe.js)
      + `<button type="button" class="lkb-btn small lkb-keep" id="lkb-save" data-action="lkbSave"${!any ? ' disabled' : ''}>${h.icon('folder')}<span>${e(nw(h, 'keep'))}</span></button></div>`
      + `<small class="lkb-keepnote" id="lkb-keepnote">${e(nw(h, 'keepNote'))}</small>`;
  }
  // 2026-12-24 (a cap of ten colours had ten green dots): a colour known by its letter only (A, B ...) has the big list's own colour
  const listTone = v => { if (!v || v.c || !/^[A-Z]?$/.test(String(v.tone || '')) || !S.h) return ''; const t = window.NpcData?.parts?.(S.h)?.at(v.id, v.state)?.v.tone; return /^[0-9a-f]{6}$/i.test(t || '') ? '#' + t : ''; };
  const swatch = v => listTone(v) || String(OC()?.colour ? OC().colour(v) : '#888').replace(/[^#(),.%\w\s-]/g, '');
  // 2.2.0 the pieces worn that the figure shows in one colour (their model has none of its own), so nobody takes that for the game's colours
  // 2026-12-24 (for ui/npc-look.js): the "with its clothes" tick of a row and its words, as build() draws it
  function dressBox(h, n, r) {
    if (!r?.dress) return '';
    const e = h.esc, look = S.look[n], off = h.blocked(), rf = faceFit(h, n), T = tried(h, n) ? lookWears(h, n, true) : null, none = !dressable(h, n), his = hisOn(n), on = (look.dressed && !none) || his;   // (his: that person's clothes were put on with them, piece by piece)
    const say = on ? nw(h, (r.body === 'own' ? 'dressOwn' : r.body === 'face' ? 'dressFace' : 'dressBody') + (n === 0 ? 'She' : 'He')) : nw(h, r.body === 'face' ? 'dressKeepFace' : 'dressKeepBody');
    const m = Number(rf?.of) || 0, k = Math.min(m, Number(rf?.show) || 0);
    const fit = T ? ' ' + fitWords(h, T) : m > 0 ? ' ' + nw(h, k >= m ? 'dressFitAll' : k > 0 ? 'dressFitSome' : 'dressFitNone', {n:k, m, left:m - k}) : '';
    return `<label class="lkb-dress"><input type="checkbox" id="lkb-dress" data-action="lkbDress" aria-describedby="lkb-dress-say"${on ? ' checked' : ''}${off || (none && !his) ? ' disabled' : ''}><span>${e(nw(h, r.body === 'own' ? 'dressWithBody' : 'dressWith', {name:r.name}))}</span></label>`
      + `<small class="lkb-dress-say" id="lkb-dress-say">${e(say + (his && !look.dressed ? '' : fit))}</small>`;
  }
  const hisOn = n => { const l = S.look[n]; return !!l.srcBy && l.srcBy === l.face && !!l.src && l.wear.some(k=>l.src[k[0]]); };
  const inkLine = (h, n) => (window.BodyTattoos?.ink(inkHost(h, n), n)?.length ? `<p class="lkb-note">${tatLink(h)}</p>` : '') + tatAllBtn(h, n);   // (the tattoos' credit line)
  // 2026-12-24 (the owner: "You can press X and remove them all and add new ones"): every tattoo on now: the save's own still on, the ones picked, the sets of
  // others picked, and others' tattoos worn in the save; one press takes them all off (one step: Undo brings them back), new ones can be picked after it
  function tatsOn(h, n) {
    const look = S.look[n], list = tatList(h, n), own = list.filter(x=>x.worn && !look.ink.off.includes(x.o.id)).map(x=>x.o.id), add = look.ink.add.filter(id=>list.some(x=>x.o.id === id && !x.worn));
    const gone = new Set(partsGone(h, n)), on = wholeOf(h, n) ? [] : (lpData(h)?.d?.characters || []).find(c=>c.who === WHO_KEY[n])?.on || [];
    const parts = on.filter(Boolean).map(y=>lpById(h, n, y.id)).filter(z=>z?.kind === 'tattoos' && !look.sets.tattoos.includes(z.id) && !gone.has(z.id)).map(z=>z.id);
    return {own, add, sets:[...look.sets.tattoos], parts, any:own.length + add.length + look.sets.tattoos.length + parts.length > 0};
  }
  const tatAllBtn = (h, n) => tatsOn(h, n).any ? `<button type="button" class="lkb-textbtn lkb-tatall" id="lkb-tat-all" data-action="lkbTatAll"${h.blocked() ? ' disabled' : ''}>${h.esc(w('tatAllOff'))}</button>` : '';
  function oneToneNote(h, n) {
    if (!on3dNow()) return '';
    const list = [...new Set(worn(h, n).all.map(x=>about(h, n, x.id)).filter(a=>!ADULT.test(a.name) && a.tone && oneTone(n, a.item3d, a.tone)).map(a=>a.name))];
    return list.length ? `<p class="lkb-onetone" id="lkb-onetone">${h.esc(h.tv('wnOneTone', {list:andMore(list, 3)}))}</p>` : '';
  }
  // 2.2.0 the numbers of a look's clothes: how many go on, their own, in the same style, a close match; and what nothing here is like
  function fitWords(h, T) {
    if (T.wait) return h.t('wnFitWait');
    const k = how => T.list.filter(x=>x.how === how).length, said = [['own', 'wnFitOwn'], ['same', 'wnFitSame'], ['near', 'wnFitNear']].filter(([how])=>k(how)).map(([how, word])=>h.tv(word, {n:k(how)}));
    const miss = [...new Set(T.miss.map(r=>r.name).filter(Boolean))];
    return [said.length ? h.tv('wnFit', {n:T.list.length, m:T.of, list:said.join(', ')}) : '', miss.length ? h.tv('wnMissing', {list:andMore(miss, 5)}) : ''].filter(Boolean).join(' ');
  }
  // 2.2.0 under the picks: what the character wears besides (the save's clothes, the look's), one row each with its colours and Take off;
  // what was taken off by name, with Put back on
  function wearing(h, n) {
    const e = h.esc, look = S.look[n], W = worn(h, n), off = h.blocked(), HO = headOn(h, n), list = [...W.stay.filter(x=>x.src === 'look'), ...W.stay.filter(x=>x.src !== 'look'), ...HO.filter(x=>!x.why).reverse(), ...W.gone.filter(x=>x.why === 'off'), ...HO.filter(x=>x.why)];
    const mixed = look.face && S.wear[n]?.d?.wear?.look ? `<p class="lkb-note">${e(h.tv('wnMixed', {who:w(WHO_KEY[n])}))}</p>` : '';
    const bare = isBare(h, n) ? `<li class="lkb-nowrow bare" id="lkb-bare"><span class="lkb-nowt"><b>${e(h.t('wnOnlyList'))}</b></span><button type="button" class="lkb-btn small" id="lkb-unbare" data-action="lkbBare"${off ? ' disabled' : ''}>${e(h.t('wnBack'))}</button></li>` : '';
    if (!list.length && !bare) return mixed;
    const row = (x, i) => {
      const a = about(h, n, x.id), vs = a.x && !x.why ? a.x.t.v.filter(v=>v.id === x.id || canV(v)) : [], ver = x.why ? '' : window.NpcLook?.verMenu?.(h, n, x.id, x.state, i) || '';   // 2026-12-24 its versions (ui/npc-look.js), as in Your look
      const sw = vs.length > 1 && !ADULT.test(a.name) ? `<div class="lkb-swatches" role="group" aria-label="${e(a.name)}">${vs.slice(0, 24).map((v, i)=>{ const say = v.tone || w('colour', {k:i + 1, n:vs.length});
        return `<button type="button" class="lkb-sw${v.id === x.id ? ' on' : ''}" data-action="lkbTone" data-id="${e(x.id)}" data-to="${e(v.id)}" aria-pressed="${v.id === x.id}" title="${e(say)}" aria-label="${e(say)}" style="--sw:${swatch(v)}"${off ? ' disabled' : ''}></button>`; }).join('')}</div>` : '';
      return `<li class="lkb-nowrow${x.why ? ' gone' : ''}" id="lkb-now-${e(x.id)}"><span class="lkb-rart">${wornArt(h, n, x.id, x.state) || smallPic(h, n, a, 'hanger')}</span><span class="lkb-nowt"><b>${e(full(a))}</b><small>${e(tagOf(h, x))}</small>${ver}${sw}</span>`
        + (x.keep && !x.why ? '' : `<button type="button" class="lkb-btn small" data-action="${x.why ? 'lkbPutBack' : 'lkbTakeOff'}" data-id="${e(x.id)}"${off ? ' disabled' : ''}>${e(h.t(x.why ? 'wnBack' : 'wnTake'))}</button>`) + '</li>';
    };
    return `${mixed}<div class="lkb-nowhead"><h4 class="lkb-nowh" id="lkb-nowh">${e(h.tv('wnWearing', {who:w(WHO_KEY[n])}))}</h4>${shareBtn(h, 'lkb-share')}</div><ul class="lkb-now" id="lkb-now">${bare}${list.map(row).join('')}</ul>`;
  }
  // 2.2.0 one box for what happened: words, the page's own late note (Review) and at most two buttons
  function msgBox(h, n) {
    const M = S.msg, e = h.esc; if (!M || M.n !== n) return '';
    return `<p class="lkb-msg ${M.kind}" id="lkb-msg" role="${M.kind === 'bad' ? 'alert' : 'status'}">${e(M.text)}</p>${M.late || ''}`
      + (M.act?.length ? `<div class="lkb-cardrow lkb-msgact">${M.act.map(([id, action, label])=>`<button type="button" class="lkb-btn small" id="${id}" data-action="${action}"${h.blocked() || S.busy ? ' disabled' : ''}>${e(label)}</button>`).join('')}</div>` : '');
  }
  // 2026-12-23 (lead, seen live: these words stood under the figure, behind the page's bottom bar, so nobody read them): on the figure, over the view
  // buttons, with an x; the next press takes them away too
  function sayBox(h, n) {
    const m = S.msg?.top ? '' : msgBox(h, n);
    return m ? `<div class="lkb-say ${S.msg.kind}" id="lkb-say">${m}<button type="button" class="lkb-say-x" id="lkb-say-x" data-action="lkbSayX" aria-label="${h.esc(h.t('close'))}">${h.icon('x')}</button></div>` : '';
  }
  // the hair colour rows (the barber's colours; "Mine" keeps the save's own): with barber hair or none picked, and no whole character
  function colours(h, n) {
    const look = S.look[n], b = barber(h), e = h.esc, off = h.blocked();
    if (wholeOf(h, n) || !b?.data || bbChar(b, n)?.problem) return '';
    return HAIR_PARTS.filter(([slot, , tone])=>tone && (slot !== 'beard' || n === 1) && look.hair[slot]?.src !== 'lp' && (look.hair[slot] || slot === 'hair')).map(([slot, , tone])=>{
      const list = bbOffer(b, n, tone); if (!list.length) return '';
      const cur = look.hair[tone] || '', dot = o => { const s = (b.data.swatches?.[o.id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')); return s.length > 1 ? `linear-gradient(135deg,${s[0]} 50%,${s[1]} 50%)` : s[0] || '#777'; };
      const word = w(slot === 'beard' ? 'beardColour' : 'hairColour'), now = list.find(o=>o.id === cur);
      // 2.2.0: folded to one line with the colour picked, open while the hair is chosen (some 50 dots pushed the look out of sight)
      const open = S.tones ?? HAIR_PARTS.some(([k])=>k === S.slot);
      return `<div class="lkb-hairrow${open ? '' : ' shut'}" id="lkb-hc-${tone}" role="group" aria-label="${e(word)}"><button type="button" class="lkb-hairrow-h" id="lkb-hch-${tone}" data-action="lkbTones" aria-expanded="${open}"><span>${e(word)}</span>`
        + (open ? '' : now ? `<i class="lkb-dotnow" style="--c:${dot(now)}" title="${e(now.name)}"></i>` : `<em>${e(w('minec'))}</em>`) + `${h.icon('chevron', 'lkb-chev')}</button>`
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
  // (2026-12-23: only while that shelf is on show: in the Clothes shop, Outfits and NPC clothes beside the figure the clothes are back on)
  const atParlour = h => S.slot.startsWith('tt:') && !S.q && S.filt !== 'fav' && h?.shown?.() !== false && !h?.stay;
  // 2026-12-24 who stands there with the head pieces of the big list: a face of it that one of our looks has is that person's file (as "only the face"),
  // another face is its own piece; a whole body or a full animal stands for head, hair and body. {code: the face that is on, npc: whose file the
  // stage takes, person: who is on, places: what the pieces hold, body, more: head pieces the save has on that no older way draws}
  const figWho = (h, n) => once('figWho|' + n, ()=>{
    const F = window.PartWear?.figure?.(API, h, n) || {code:null, npc:'', places:new Set(), body:null, more:[]}, f = faceNow(h, n), person = f && npcHas(n, f) ? f : '';
    return {...F, person, npc:F.body ? '' : F.npc || (F.code ? '' : person)}; });
  const holds = (F, slot) => !!F.body || (window.PartWear?.AT[slot] || []).some(p=>F.places.has(p));
  const bodily = p => !!p.place && (!!p.animal || p.full || p.place === LWR()?.WHOLE || !!LWR()?.SEATS?.takes.has(p.place));      // (a head, a body: on at the tattoo parlour, too)
  function pieces(h, n, bare = false) {
    const b = barber(h), look = S.look[n], out = [], F = figWho(h, n);
    for (const p of worn(h, n).all) { if ((bare && !bodily(p)) || (F.npc && F.code?.id === p.id)) continue; const a = about(h, n, p.id, p.state); if (a.card?.ink) continue; if (clean18(a)) out.push({item:a.item3d, code:a.code, slot:p.slot || a.slot, name:full(a), state:p.state}); }   // 2.2.0: all it wears
    for (const p of F.more) if (!out.some(y=>y.item === p.id) && !listAt(h, p.id, p.state)?.card.ink) out.push({item:p.id, code:null, slot:null, name:about(h, n, p.id, p.state).name, state:p.state});
    // (without this save's clothes, or with "Save as an outfit": an NPC from IDs in its own, as before)
    if (!bare) for (const r of rawList(h, n)) if (!out.some(y=>y.item === r.id) && window.Stage3D?.hasModel?.(WHO_KEY[n], r.id) === true) out.push({item:r.id, code:null, slot:null, name:r.name, state:r.state});   // 2026-12-24 raw: on the figure only
    if (!bare && look.face === 'npc' && look.dressed && look.npc && !tried(h, n)) for (const [id, state] of look.npc.outfit) { const a = about(h, n, id); if (!out.some(y=>y.item === a.item3d) && !ADULT.test(a.name)) out.push({item:a.item3d, code:a.code, slot:a.slot, name:a.name, state}); }   // 2.1.3
    if (!wholeOf(h, n)) for (const [slot, kind] of HAIR_PARTS) {   // (2.2.0: over another face too, only what is picked: bbNow is '' then)
      const cur = look.hair[slot]; if (cur?.src === 'lp' || holds(F, slot) || (!cur && F.code && F.npc && slot !== 'hair')) continue;   // (2026-12-24: a code sits there; a face of the list has its own beard)
      const id = cur?.id || bbNow(b, n, kind), o = id && bbOffer(b, n, kind).find(x=>x.id === id), src = kind === 'beard' && o && window.Stage3DCos?.beardSource?.(o.id);
      const m = src || (o?.wears && o.wears !== o.model && window.Stage3D?.hasModel?.(WHO_KEY[n], o.wears) === true ? o.wears : o?.model) || null;   // (2026-12-23 COSFIG #26: a barber beard in its own shape, cut from the full beard)   // (2026-12-23 COSFIG #26: a barber stubble that wears a story kit draws that kit, as the game does)
      if (m && HEX8.test(m) && (cur || kind === 'style' || kind === 'beard')) out.push({item:m, code:null, slot:null, name:o.name, state:BASE});
    }
    return out.slice(0, MAX_LOOK);
  }
  // 2.1.3 (the owner: "I'm changing colors. Nothing is working"): the hair and beard colour picked here, on the figure's hair (Stage3D
  // setLook's tones): the barber's swatch of that colour, a root tone and a tip tone (the same colours as the dots). None picked:
  // the one in the save (2.2.0: Lucia dyed platinum is platinum here), or with a face the hair as that person has it (stage3d.js)
  // 2026-12-24 the hair colour of a person of the big list: {code, tone [root, tip] or null, name, now (it is in the save, not just picked)} | null (nobody
  // on, their colour not known, or "Mine" pressed: the own one)
  function hueOn(h, n) {
    const l = S.look[n], P = l.person, T = window.NpcData?.parts?.(h)?.hues || {}, at = k => ({code:k[0], tone:T[k[0]] || null});
    if (P) { const k = !P.mine && (P.cols || []).find(x=>x[2] === HUE_AT[0]); return k ? {...at(k), name:P.name, now:false} : null; }
    if (l.face || l.own || l.wear.some(k=>seat(h, n, k[0], k[1]).place === FACE_AT)) return null;
    const c = headNow(h, n)?.codes?.[HUE_AT[0]]; return c && T[c[0]] ? {...at(c), name:'', now:true} : null;
  }
  function tones(h, n) {
    const look = S.look[n], b = barber(h);
    const sw = id => { const s = (b?.data?.swatches?.[id] || []).filter(c=>/^#[0-9a-f]{6}$/i.test(c || '')); return s.length ? [s[0], s[1] || null] : null; };
    const P = hueOn(h, n), of = kind => { const id = look.hair[kind]; return id ? sw(id) : P ? P.tone : bbNow(b, n, kind) ? sw(bbNow(b, n, kind)) : null; };      // (2026-12-24 hueOn: a person's own hair colour)
    if (!b?.data || wholeOf(h, n)) return P && !wholeOf(h, n) ? {hair:P.tone, beard:n === 1 ? P.tone : null} : {hair:null, beard:null};
    const its = slot => !look.hair[slot] && lpHair(h, n, slot)?.colour === 'its' && !look.hair[HAIR_PARTS.find(x=>x[0] === slot)[2]];
    return {hair:look.hair.hair?.src === 'lp' || its('hair') ? null : of('colour'), beard:n === 1 && !its('beard') ? of('beardColour') : null};   // (2.2.0: other people's hair comes in its colour)
  }
  // the hair pieces() puts on the figure: the one picked at the barber's, or the one the save has, when a model of it is known
  const hairDrawn = (h, n) => { const b = barber(h), c = S.look[n].hair.hair; if (c?.src === 'lp') return true; const id = c?.id || bbNow(b, n, 'style'); return !!id && !!bbOffer(b, n, 'style').find(o=>o.id === id && (o.model || o.wears)); };
  // 2.2.0 the hair, beard, brows and lashes of other people on the figure: {hair: look id, ...} (Stage3D setLook's hair)
  function theirs3d(h, n) {
    const out = {}, F = figWho(h, n); if (wholeOf(h, n) || F.body) return out;
    const X = S.look[n], H = X.face || X.own || F.code && X.wear.some(k=>k[0] === F.code.id) ? null : headNow(h, n), gone = new Set([...(X.empty || []), ...(H?.empty || [])]), has = new Set(picks(h, n).map(p=>p.place));
    for (const [slot, p] of Object.entries(HAIR_AT)) if (gone.has(p) && !has.has(p) && !X.hair[slot]) out[slot] = 'none';      // 2026-12-24 a bald head, no beard (a person of the list: now, or on in the save)
    for (const [slot] of HAIR_PARTS) { if (out[slot] || holds(F, slot)) continue; const c = S.look[n].hair[slot], z = c ? null : lpHair(h, n, slot), i = c?.src === 'lp' ? partOf(n, lpById(h, n, c.id)) : z ? partOf(n, z.x) : '';
      if (i && !(z && z.x.looks?.includes(faceNow(h, n)) && !F.code)) out[slot] = i; }   // (worn now: the person on now has it on the figure already when it is theirs)
    // 2026-12-24 a face of the list on somebody who is on: that person's hair stays
    if (F.code && F.person && !out.hair && !holds(F, 'hair') && !S.look[n].hair.hair) { const l = lookOf(h, n, F.person), t = S.look[n].face ? takeOf(h, n, l, true) : null;
      if ((!t || t.includes('hair')) && window.Stage3D?.npcInfo?.(WHO_KEY[n], F.person)?.hair?.includes('hair')) out.hair = F.person; }
    // ... and the character's own hair stays with a face of the list, not that of the person whose face it is (pieces() draws the barber's)
    if (F.code && F.npc && !out.hair && !holds(F, 'hair') && !hairDrawn(h, n)) out.hair = 'own';
    return out;
  }
  const bodyIcon = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h9M17 7h3M4 12h3M11 12h9M4 17h11M19 17h1"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="17" r="2"/></svg>';
  function stage(h, n) {
    const e = h.esc, look = S.look[n], l = lookOf(h, n, look.face), on = use3d(h);
    const cams = CAMS.map(c=>`<button type="button" class="lkb-cam${S.cam === c ? ' on' : ''}" id="lkb-cam-${c}" data-action="lkbCam" data-cam="${c}" aria-pressed="${S.cam === c}"${on ? '' : ' disabled'}>${e(w('cam_' + c))}</button>`).join('')
      + `<button type="button" class="lkb-cam${S.spin ? ' on' : ''}" id="lkb-cam-spin" data-action="lkbSpin" aria-pressed="${S.spin}"${on ? '' : ' disabled'}>${e(w('cam_spin'))}</button>`
      + `<button type="button" class="lkb-cam lkb-cam-photo" id="lkb-cam-photo" data-action="lkbPhoto"${on && !noModel(n, S.look[n].face) ? '' : ' disabled'}>${e(w('photo'))}</button>`   // 2026-12-23 HOOKS by FRAME (wish LOOKBUILDER-7): Photo beside the cameras
      + `<button type="button" class="lkb-cam lkb-cam-lock${camLocked() ? ' on' : ''}" id="lkb-cam-lock" data-action="lkbCamLock" aria-pressed="${camLocked()}" title="${e(w('camLockTip'))}" aria-label="${e(w('camLock'))}"${on ? '' : ' disabled'}>${h.icon('lock')}<span>${e(w(camLocked() ? 'camLocked' : 'camLock'))}</span></button>`;
    // 2026-12-23 (the owner: "remove the body from the tabs ... Leave it body slider ... When you click it, it will take you to the body, our body
    // slider"): Body sliders low beside the figure, across from Share, with a dot while a change of the shape waits for Prepare
    const B = bodyState(h, n), body = B ? `<button type="button" class="lkb-btn small lkb-bodybtn${B.pending ? ' new' : ''}" id="lkb-body" data-action="lkbBody" title="${e(`${lx(h, 'BodyOpen')}: ${B.pending ? lx(h, 'BodyChanged') : B.own ? lx(h, 'BodyOwn') : lx(h, 'BodyGame')}`)}">${bodyIcon}<span>${e(h.t('mnBody'))}</span></button>` : '';
    const none = !!l && on && noModel(n, l.id), P = personOn(h, n), only = P?.part || '';
    // (2026-12-23 the owner: "Easy way to remove any NPC we switched": an x on the name, for whoever is on: just picked, from IDs, or on in the save, also
    // one who is no card of ours or only parts of a person)
    const offX = tip => `<button type="button" class="lkb-offx" id="lkb-person-off" data-action="lkbPersonOff" title="${e(tip)}" aria-label="${e(tip)}"${h.blocked() ? ' disabled' : ''}>×</button>`;
    const face = (cls, small, x) => `<div class="lkb-facechip${cls}${x ? ' hasx' : ''}"${P.src === 'now' ? ' id="lkb-nowchip"' : ''}>${facePicOf(h, n, P)}<span><strong>${e(P.name)}</strong>${small ? `<small>${e(small)}</small>` : ''}</span>${x}</div>`;
    const chip = P?.src === 'pick' && !none ? face('', P.npc ? nw(h, 'npcRow') : only, offX(`${h.t('wnTake')}: ${P.name}`)) : '';   // 2.1.3 (an NPC from IDs)
    // 2026-12-23 (whole rounds played live: the figure showed the person who is on in the save, and nothing said who): the chip names them
    const ow = look.face ? null : h.ch?.()?.back?.(n), nowName = P?.src === 'now' ? P.name : '', nowChip = nowName ? face(' now', [h.t('ostOnNow'), only].filter(Boolean).join(' · '), P.off ? offX(ow.text) : '') : '';
    // 2026-12-23 (the lead's live try: with Mandy on the save nothing in the studio brought Lucia back): the way back beside that chip, as the card
    // of Character Swap: a press picks it (the figure shows her), one more takes it out again
    const own = ow && (ow.on || (nowName && ow.can)) ? `<button type="button" class="lkb-skin lkb-own${ow.on ? ' on' : ''}" id="lkb-own" data-action="lkbOwn" aria-pressed="${ow.on}" title="${e(ow.help)}"${h.blocked() ? ' disabled' : ''}>${h.icon(ow.on ? 'check' : 'undo')}<span>${e(ow.text)}</span></button>` : '';
    const sk = skinBtn(h, n), bar = sk || own ? `<div class="lkb-facebar">${chip || nowChip}${sk}${own}</div>` : chip || nowChip;   // 2026-12-23 Match body to face, beside the face
    const noCard = none ? `<div class="lkb-nomodel" id="lkb-nomodel" role="status"><div class="lkb-nm-card"><span class="lkb-nm-pic">${facePic(h, n, l)}</span>`
      + `<strong class="lkb-nm-name">${e(l.name)}</strong><span class="lkb-nm-kind">${e(isMonster(l) ? w('s_monster') : w('s_face'))}</span><p>${e(w('noModel'))}</p>`
      + `<button type="button" class="lkb-btn small" id="lkb-person-off" data-action="lkbPersonOff"${h.blocked() ? ' disabled' : ''}>${h.icon('x')}<span>${e(h.t('wnTake'))}</span></button></div></div>` : '';
    const E3 = eyesFig(h, n), gone = [...S.miss3d, ...(E3 && (!E3.eye3d || S.eyeMiss === E3.id) ? [E3.name] : [])];   // (2026-12-23 eyes)
    const PI = partInk(h, n), inkMiss = S.missInk.filter(id=>!PI.has(id)).map(id=>window.BodyTattoos?.name(h, n, id) || id), placed = !!listNow()?.inks?.shop.size, room = placed ? [] : inkMiss;            // (2026-12-24: with the game's own places there is room for all; what is left has no picture)
    const unseen = [...(window.BodyTattoos?.unseen?.(inkHost(h, n), n) || []).map(x=>x.name), ...(placed ? inkMiss : []),   // (2026-12-23 TATTOO: why a tattoo is not on the figure)
      ...['tattoos', 'skin'].flatMap(k=>look.sets?.[k] || []).map(id=>lpById(h, n, id)).filter(x=>x && !partSeen(h, n, x)).map(lpName).filter(Boolean)];   // (2026-12-23: the figure stayed as it was without a word; 2026-12-25: nearly all of them are on it now)
    const under = !worn(h, n).all.length ? '' : atParlour(h) ? w('tatBare') : (look.ink.add.length || look.sets?.tattoos?.length) && figInk(h, n).length ? w('tatUnder') : '';   // (2.2.0: only about tattoos just picked)
    // (2026-12-23 the figure can't show who is on in the save: it shows Lucia or Jason, and says so; or it shows more of them than the save takes)
    const unseen1 = nowName && P.face && on && (P.l ? noModel(n, P.l.id) : !!npcMap(n)) ? w('noFig', {name:nowName, who:w(WHO_KEY[n])}) : '', more1 = P?.only && P.l && on && npcHas(n, P.l.id) && window.NpcParts.has(P.l).includes('body') ? w(skinOf(h, n)?.on ? 'facesBodySkin' : 'facesBody', {name:P.name}) : '';
    const lines = [unseen1, more1, under, look.face === 'npc' ? nw(h, 'npcFig', {who:w(WHO_KEY[n])}) : '', gone.length ? w('no3d', {list:andBare(h, gone, 5)}) : '', room.length ? w('inkNoRoom', {list:andMore(room, 5)}) : '', unseen.length ? w('inkNoPic', {list:andMore(unseen, 5)}) : '',
      S.untoned.length ? w('noTone', {list:S.untoned.slice(0, 3).join(', ')}) : '', S.heels && n === 0 ? lx(h, 'Heels') : '', beardUnlike(h, n)].filter(Boolean);   // (2026-12-23 COSFIG FIGURE-2: the heels stand)
    // 2026-12-25 (the owner: "why all these texts"): its x closes each of these lines for good (kept in this browser), it came back with every change; a line that says
    // something else (another piece) shows, alone
    const shut = S.missOff ||= new Set(store.get(MISS_OFF, [])), left = lines.filter(x=>!shut.has(n + '|' + x)); S.missNow = left.map(x=>n + '|' + x);
    const miss = on && !none && left.length ? `<p class="lkb-miss" id="lkb-miss" role="status">${left.map(e).join('<br>')}<button type="button" class="lkb-say-x" id="lkb-miss-x" data-action="lkbMissX" aria-label="${e(h.t('close'))}">${h.icon('x')}</button></p>` : '', said = sayBox(h, n),
      // 2026-12-24 a piece whose shape can't be loaded now (no internet, its site is down): said by name, it is worn and saved all the same, and asked for again
      // (2026-12-27: while the figure still asks by itself it says so; Try again only when that is over)
      away = on && !none && S.away3d.length ? `<div class="lkb-miss lkb-away${S.late3d ? ' is-late' : ''}" id="lkb-away" role="status">${S.late3d ? '<i aria-hidden="true"></i>' : ''}<span>${e(w(S.late3d ? 'late3d' : 'away3d', {list:andBare(h, S.away3d, 3)}))}</span>${S.late3d ? '' : `<button type="button" class="lkb-btn small" id="lkb-again3d" data-action="lkbAgain3d">${e(w('retry'))}</button>`}</div>` : '',
      words = said || miss || away ? `<div class="lkb-lines">${said}${miss}${away}</div>` : '';
    if (on) return `<div class="lkb-stage d3${none ? ' nomodel' : ''}"><div class="lkb-stage-host" id="lkb-stage-host" data-who="${WHO_KEY[n]}" title="${e(w('figHelp', {who:w(WHO_KEY[n])}))}"></div>${none ? '' : window.NpcEditor?.figTop?.(API, h, n) || ''}${none ? chip : bar}${shareBtn(h, 'lkb-share-fig')}${body}${noCard}`
      // 2026-12-24 (the owner: "this have to always show. If I scroll up, I don't want it to be hidden"): the view row and the notes over it stand in
      // one sticky foot (height 0, look-builder.css .lkb-figfoot): low in the stage as before, and over the page's bottom bar while the stage goes on below
      + `<div class="lkb-figfoot">${words}${none ? '' : `<div class="lkb-views" role="group" aria-label="${e(w('cam_full'))}">${window.NpcEditor?.figViews?.(API, h, n, cams) || cams}</div>`}</div></div>`;
    const W3 = window.Stage3D?.words?.() || {};
    const card = `<div class="lkb-3d-card">${window.LiteMode?.on?.() ? flatFig(h, n) : `<span class="lkb-3d-face">${h.face(n)}</span><strong>${e(w(WHO_KEY[n]))}</strong>`}${has3d() ? `<small>${e(S.failed3d ? W3.failed || w('failed3d') : W3.askNote ? fill(W3.askNote, {who:w(WHO_KEY[n])}) : w('ask3d'))}</small><button type="button" class="btn primary" id="lkb-3d-go" data-action="lkb3d">${e(S.failed3d ? w('retry') : w('show3d', {who:w(WHO_KEY[n])}))}</button>` : ''}</div>`;
    return `<div class="lkb-stage flat">${bar}${card}${shareBtn(h, 'lkb-share-fig')}${body}${words}<div class="lkb-views" role="group">${window.NpcEditor?.figViews?.(API, h, n, cams) || cams}</div></div>`;   // (2.2.0: the boxes beside it show the pieces)
  }
  // 2026-12-25 Lite mode (ui/lite.js) has no 3D figure: what is worn stands there as its pictures, one under the other. The same pictures as in the boxes
  const FLAT = ['hat', 'mask', 'glasses', 'jacket', 'top', 'legs', 'shoes'];
  function flatFig(h, n) {
    const got = {}, tile = (box, name, pic, more = '') => `<span class="lf lf-${box}" title="${h.esc(name)}">${pic}${more}</span>`;
    for (const x of worn(h, n).all) {
      if (x.why) continue;
      const a = about(h, n, x.id), box = boxOf(h, n, {...a, slot:x.slot || a.slot});
      if (FLAT.includes(box)) got[box] = [full(a), (ADULT.test(a.name || '') ? '' : wornArt(h, n, a.id, a.state)) || smallPic(h, n, a, 'hanger')];
    }
    const parts = partItems(h, n), part = box => parts.find(p=>p.box === box && p.pic), P = personOn(h, n), row = (cls, list) => list.length ? `<div class="lf-row ${cls}">${list.join('')}</div>` : '';
    const one = box => got[box] ? tile(box, ...got[box]) : '', hair = part('hair'), body = got.jacket || got.top;
    return `<div class="lite-fig" id="lite-fig">${row('lf-heads', [P ? tile('head', P.name, facePicOf(h, n, P)) : tile('head', w(WHO_KEY[n]), h.face(n)), hair ? tile('hair', hair.name, hair.pic) : '', one('hat'), one('mask'), one('glasses')].filter(Boolean))}`
      + `${body ? row('lf-body', [tile(got.jacket ? 'jacket' : 'top', ...body, got.jacket && got.top ? `<i class="lf-under" title="${h.esc(got.top[0])}">${got.top[1]}</i>` : '')]) : ''}${row('lf-low', [one('legs')].filter(Boolean))}${row('lf-foot', [one('shoes')].filter(Boolean))}</div>`;
  }
  // 2026-12-22: another page is open: the figure waits 3 minutes (the way back is at once), then it and its WebGL context go; on a small or weak
  // screen, or before its body is there, they go at once. 2026-12-23 ONEFIG: and at once when another figure or the car's 3D view starts
  // (Stage3D.create's owner/drop, free(): one live figure on the graphics card)
  function park3d() {
    stopSpin();
    const g = S.st?.stage;
    if (!g?.v?.base || g.slow) { drop3d(); return; }
    S.el3d?.remove?.();
    S.park = setTimeout(drop3d, 180000); S.park?.unref?.();
  }
  function drop3d() { stopSpin(); S.cam = 'full'; clearTimeout(S.park); S.park = 0; try { S.st?.dispose?.(); } catch { /* gone */ } S.st = null; S.el3d = null; S.key3d = S.keyInk = S.keyBody = S.hid3d = S.litBox = ''; S.missInk = []; S.lent = false; }
  // 2026-12-23 ONEFIG: the Body sliders page borrows this very figure (one figure for everything, and back to the studio at once, both ways):
  // lend() -> {st, el} (that page puts el into its own place; meanwhile no timer lets it go), giveBack() when that page is done with it
  function lend() {
    if (!S.st || !S.el3d || S.failed3d) return null;
    clearTimeout(S.park); S.park = 0; stopSpin(); S.lent = true; S.lentAt = camLocked() ? spotOf(S.st.stage) : null; S.el3d.remove?.();
    return {st:S.st, el:S.el3d};
  }
  // 2026-12-23 ONEFIG (FRAME-3, the owner's first idea of the page: boxes beside the figure): pointing at a box or its keyboard focus lights its
  // piece up on the figure, leaving it darkens it again; a click on a worn piece of the figure opens its box (the stage's own camera, a ray from
  // the pointer to the nearest drawn piece; the body in front of it: nothing)
  // what the figure draws, with the box each piece is in: [{item, box}] (the clothes worn, and the hair, beard, brows and lashes as pieces() draws them)
  function figItems(h, n) {
    if (!h || !wearData(h, n).d) return [];
    const out = [];
    for (const x of worn(h, n).all) { const a = about(h, n, x.id); if (a.item3d) out.push({item:a.item3d, box:a.x ? boxOf(h, n, a) : LWR()?.GEAR.find(y=>y.slots.includes(a.slot || x.slot))?.id || 'gear'}); }
    const b = barber(h), look = S.look[n];
    if (!wholeOf(h, n)) for (const [slot, kind] of HAIR_PARTS) {
      const cur = look.hair[slot]; if (cur?.src === 'lp') continue;
      const id = cur?.id || bbNow(b, n, kind), m = id && bbOffer(b, n, kind).find(x=>x.id === id)?.model;
      if (m && HEX8.test(m)) out.push({item:m, box:slot === 'beard' ? 'beard' : 'hair'});
    }
    return out;
  }
  const boxItems = (h, n, g) => [...new Set(figItems(h, n).filter(x=>x.box === g).map(x=>x.item))];
  function litBox(b) {
    const st = S.st, h = S.h; if (!st || !h || S.lent || S.pv) return;
    const g = b?.dataset?.g || '', ids = g ? boxItems(h, S.n, g) : [];
    if ((ids[0] || '') === (S.litBox || '')) return; S.litBox = ids[0] || '';
    try { st.glow?.(ids[0] || null); } catch { /* the stage's own problem */ }
  }
  function hitPiece(ev) {
    const g = S.st?.stage, v = g?.v, T = g?.THREE; if (!v?.camera || !v.renderer?.domElement || !T?.Raycaster) return '';
    const r = v.renderer.domElement.getBoundingClientRect(); if (!r.width || !r.height) return '';
    const ray = new T.Raycaster(); ray.setFromCamera(new T.Vector2((ev.clientX - r.left) / r.width * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1), v.camera);
    let best = null;
    for (const [k, sl] of v.slots || []) { if (sl.hidden || !sl.root || sl.root.visible === false) continue; const x = ray.intersectObject(sl.root, true)[0]; if (x && (!best || x.distance < best.d)) best = {k, d:x.distance}; }
    const body = v.base?.root ? ray.intersectObject(v.base.root, true)[0] : null;
    return best && !(body && body.distance < best.d - 0.02) ? best.k : '';
  }
  function figClick(el) {
    if (!el || el.__onefig) return; el.__onefig = true; let at = null;
    el.addEventListener('pointerdown', ev=>{ at = {x:ev.clientX, y:ev.clientY, t:Date.now()}; }, {passive:true});
    el.addEventListener('pointerup', ev=>{
      const a = at; at = null; const h = S.h;
      if (!a || !h || S.lent || S.pv || Math.hypot(ev.clientX - a.x, ev.clientY - a.y) > 6 || Date.now() - a.t > 450 || !onPage(h) || ev.target?.closest?.('button')) return;   // (a turn of the figure, or one of its own buttons)
      const k = hitPiece(ev); if (!k) return;
      const g = figItems(h, S.n).find(x=>x.item === k)?.box; if (!g) return;
      action('lkbGearGo', {dataset:{g}}, h);   // (2026-12-23: its shelf and its ring, no card over the figure)
    });
  }
  function giveBack(here = false) {   // (here: from this page's own after())
    if (!S.lent) return; S.lent = false; const at = S.lentAt; S.lentAt = null; S.key3d = S.keyInk = S.keyBody = S.hid3d = '';   // (that page drew its own body, look and view on it: all is sent again)
    if (!S.st) return;
    S.el3d?.remove?.(); try { if (camLocked() && at && S.st.stage?.go) { S.st.stage.go(at, 1, x=>x); S.st.stage.mine = true; } else S.st.view?.(S.cam || 'full'); } catch { /* the stage's own problem */ }   // (Lock view: where it was before that page had it)
    if (here) return; if (!S.root?.querySelector?.('#lkb-app')) park3d(); else if (S.h) after(S.root, S.h);
  }
  // 2026-12-23 ONEFIG: what Create your outfit shows on this figure while it is open in the studio: {pieces: [{item, code, slot, name, state}],
  // hide: [item]} for character n, or null (the draft again). Only the figure changes; true when it changed
  function preview(n, p) {
    const v = p && (n === 0 || n === 1) ? {n, pieces:(p.pieces || []).slice(0, MAX_LOOK), hide:[...(p.hide || [])].map(String)} : null, k = v ? JSON.stringify(v) : '';
    if (k === (S.pvKey || '')) return false;
    S.pv = v; S.pvKey = k;
    if (S.st && S.h && S.root?.querySelector?.('#lkb-app')) after(S.root, S.h);
    return true;
  }
  // 2026-12-22 (CONTRACTS C3) the body of character n as the figure takes it: the save's sliders with the Body Sliders page's picks (CH.body), or null
  // (the figure's own body) where that body can't be changed: another person's whole look, no save
  const bodyOf = (h, n) => { const B = h.ch?.()?.body; return !B?.values || ['own', 'none', 'layout'].includes(B.why?.(n) || '') ? null : B.values(n); };
  // 2026-12-23 HOOKS (BRIDGE): whom the figure shows: the draft's face, else the person the save has on now (h.lookNow), unless Character Swap
  // is set to the own look; with the clothes worn now (nowList), as the game shows the character when nothing is picked
  const faceNow = (h, n) => S.look[n].face || (S.look[n].own || h.ch?.()?.pick?.(n) === 'own' ? '' : h.lookNow?.(n) || '');
  // 2026-12-23 MATCH BODY TO FACE (Trial; the owner: "you put a face of a black dude, but the body stays white"): how it stands for the face on the
  // figure (Characters' skin(): {can, on, tone, own, like, now, was, name, fig} or null), the colour its body has on the figure (as the game has it),
  // and the button: beside the face chip on the figure and over the faces (ui/npc-parts.js draws the one over the faces)
  const npSay = (h, k, o) => { here(h); return window.NpcParts?.say?.({lang:()=>LANG}, k, o) || ''; };
  // 2026-12-24 (the owner: "when the face is black, the body has to be the same color ... Apply to all"): a FACE OF THE LIST brings the body's skin of its colour,
  // too: known for every one of them (NpcData skinFor). On by itself for a face just picked, as the save has it for one that is on already; the same button
  // switches it. look.skinKits {torso, legs, tone, by}: the very arms and legs of a person of the list (by: that person's face), or of a pasted code. put / off: what the
  // save gets: the skin, or the own one back (the face of the save went, another one has the own body's colour)
  const HUE_AT = ['83bc550a', 'bc5d1108'];              // 2026-12-24 the hair colour, the brow colour (engine/headcodes.py COLOURS)
  const BODY_HAIR = ['775184b7', 'a228cc57', '904bb7ce', '13cf4b00'], NAILS_AT = ['b7f3eca1', 'c9469a2b'], HAIR_AT = {hair:'864b03ae', beard:'44d2709f', brows:'7c50ad43', lashes:'83a664e7'};
  const SKIN_AT = ['3817131d', '44925bfd'], FACE_AT = '378ad10c', OWN_TONE = [{upper:'#9d7a63', lower:'#91705c'}, {upper:'#ad826e', lower:'#9b7361'}];
  function skinKit(n, look, id, state) {
    const P = listNow(), x = P?.skinAt?.(n, id); if (!x || !x.place) return false;
    if (x.own) { delete look.skinKits; look.skin = false; return true; }
    const K = look.skinKits, half = x.place === SKIN_AT[0] ? 'torso' : 'legs', pair = P.skinWith(n, x.tone);
    look.skinKits = {...(K && K.tone === x.tone ? K : pair || {torso:[id, state], legs:[id, state], tone:x.tone}), tone:x.tone, [half]:[id, state]}; look.skin = null; return true;
  }
  // (a kept look's person: only while their face is among its pieces: settle)
  const cleanPerson = (l, v) => { const P = v.person; delete l.person; delete l.empty; if (!P || typeof P.name !== 'string' || !Array.isArray(P.ids)) return;
    l.person = {key:String(P.key || '').slice(0, 160), kind:String(P.kind || 'npc').slice(0, 8), id:P.id, name:P.name.slice(0, 80), look:String(P.look || '').slice(0, 80), own:!!P.own, face:HEX8.test(P.face || '') ? P.face : '', how:String(P.how || 'all').slice(0, 8), ids:P.ids.filter(x=>HEX8.test(x)).slice(0, 60)};
    const c = (Array.isArray(P.cols) ? P.cols : []).filter(k=>Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]) && HUE_AT.includes(k[2])).slice(0, 2).map(k=>k.slice(0, 3)); if (c.length) l.person.cols = c; if (P.mine === true) l.person.mine = true;
    const e = (Array.isArray(v.empty) ? v.empty : []).filter(x=>HEX8.test(x)); if (e.length) l.empty = e; };
  const cleanSkin = v => { const ok = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]) ? [k[0], k[1]] : null, t = ok(v?.torso), l = ok(v?.legs); return t && l ? {torso:t, legs:l, tone:/^#[0-9a-f]{6}$/i.test(v.tone || '') ? v.tone : '', ...(HEX8.test(v.by || '') ? {by:v.by} : {})} : null; };
  function listSkin(h, n) {
    const P = listNow(), look = S.look[n]; if (!P?.skins || look.face) return null;
    const F = figWho(h, n); if (F.body) return null;
    const H = headNow(h, n), cur = SKIN_AT.map(p=>{ const c = H?.codes?.[p]?.[0]; return c && !P.skinAt(n, c)?.own ? c : ''; }), any = cur.filter(Boolean);
    const had = H?.codes?.[FACE_AT]?.[0] || '', face = F.code?.id || '', gone = !!had && !face && (look.off || []).includes(had), picked = !!face && look.wear.some(k=>k[0] === face);
    if (!face && !look.skinKits && !(gone && any.length)) return null;
    const t = look.skinKits || (face ? P.skinFor(n, face) : null), kits = t && !t.same ? [t.torso, t.legs] : null, now = !picked && !look.skinKits, is = !!kits && kits.every((k, i)=>cur[i] === k[0]);
    const was = now && any.length > 0, on = !!kits && (typeof look.skin === 'boolean' ? look.skin : now ? was : true), worn = any.length ? P.skinAt(n, cur[0] || cur[1])?.tone || '' : '';
    const out = on ? [] : now ? (look.skin === false || gone ? any : []) : any, own = OWN_TONE[n];
    return {can:!!kits, on, tone:t?.tone || '', own:own.upper, like:true, same:!!t?.same, now, was, name:F.code?.card ? window.NpcData.text(F.code.card) : '', list:true,
      put:on && !is && !(now && was && look.skin !== true) ? kits : [], off:out, fig:on ? (F.npc || !F.code ? (now && was && worn) || t.tone : null) : now && worn && !out.length ? worn : own};      // (fig null: the figure takes the colour of the face's own picture)
  }
  function skinOf(h, n) {
    const L = listSkin(h, n); if (L) return L;
    const ch = h.ch?.(), f = S.look[n].face; if (!ch?.skin || wholeOf(h, n)) return null;
    try { return ch.skin(n, f || (ch.pick?.(n) === 'own' ? 'own' : ''), S.look[n].skin ?? null); } catch { return null; }
  }
  const skinFig = (h, n, npc) => { const L = listSkin(h, n); if (L) return L.fig; if (!npc) return null; if (!figWho(h, n).code) return skinOf(h, n)?.fig || null; try { return h.ch?.()?.skin?.(n, npc, null)?.fig || null; } catch { return null; } };   // (2026-12-24: a face of the list: as that person's)
  function skinBtn(h, n) {
    const a = skinOf(h, n), e = h.esc; if (!a?.can) return '';
    const gap = a.on ? '' : window.NpcParts?.far?.(a.tone, a.own) || '', dot = c => /^#[0-9a-f]{6}$/i.test(c || '') ? `<i style="--c:${c}"></i>` : '', say = npSay(h, 'csSkinMatch');
    const tip = [a.on ? npSay(h, a.like ? 'csSkinLike' : 'csSkinOn') : gap ? npSay(h, gap === 'dark' ? 'csSkinDark' : 'csSkinLight') : npSay(h, 'csSkinMatchHelp'), npSay(h, 'trial')].join(' · ');
    return `<button type="button" class="lkb-skin${a.on ? ' on' : ''}${gap ? ' far' : ''}" id="lkb-skin" data-action="lkbSkin" aria-pressed="${a.on}" title="${e(tip)}" aria-label="${e(say)}"${h.blocked() ? ' disabled' : ''}><span class="np-tones" aria-hidden="true">${a.on ? '' : dot(a.own)}${dot(a.tone)}</span><span>${e(say)}</span>${a.on ? h.icon('check') : ''}</button>`;
  }
  // ... the same switch with its line over the faces of the shelf, as long as one of them is on
  function skinRow(h, n) {
    const a = skinOf(h, n); if (!a?.can || !window.NpcParts?.skinBox) return '';
    return `<div class="lkb-skinrow" id="lkb-skinrow">${window.NpcParts.skinBox({esc:h.esc, lang:()=>LANG}, n, a, {id:'lkb-skin2', action:'lkbSkin'})}</div>`;
  }
  // what this figure shows for character n (its draft, else the save): for the Body Sliders page's dressed figure
  function figure(h, n) {
    h ||= S.h; if (!h || (n !== 0 && n !== 1)) return null;   // (h: this page's host; the app draws this page's after() on every page, so S.h is known)
    pull(h);
    const F = figWho(h, n), npc = F.npc, list = pieces(h, n, false);
    return {pieces:list.map(({name, ...p})=>p), tones:tones(h, n), npc, hair:theirs3d(h, n), ink:F.body ? [] : figInk(h, n), body:bodyOf(h, n), eyes:eyesFig(h, n)?.eye3d || null, cos:cosFig(h, n), skin:skinFig(h, n, npc)};   // (2026-12-23 eyes, cosmetics, the body's skin colour)
  }
  function after(root, h) {
    S.h = h; S.root = root; again();
    if (!root?.querySelector?.('#lkb-app')) { stopNonstop(); if (S.st && !S.park && !S.lent) park3d(); return; }   // another page (ONEFIG: unless Body sliders has it)
    if (S.lent) giveBack(true);                                                                                      // (back from Body sliders: it is ours again)
    if (S.park) { clearTimeout(S.park); S.park = 0; if (S.st?.stage?.v?.lost) drop3d(); }                    // (the graphics card took it back meanwhile)
    keys();
    for (const X of [window.NpcPlaces, window.NpcLook, window.NpcEditor]) X?.after?.(root, h);   // 2026-12-23 Custom Build
    if (!use3d(h)) return;
    const host = root.querySelector('#lkb-stage-host'); if (!host) return;
    { const F = root.querySelector('.lkb-figfoot'), V = F?.querySelector?.('.lkb-views'), vh = V?.offsetHeight || 0; if (vh && F.style?.setProperty) F.style.setProperty('--vh', vh + 'px'); }   // 2026-12-24 the notes stand just over the view row, however many lines it has (look-builder.css .lkb-lines)
    try {
      if (!S.st) {
        if (window.Stage3D.choice?.() == null) window.Stage3D.setEnabled(true);   // on here as in the Fitting room: kept like a click
        S.st = window.Stage3D.create({owner:'look', drop:drop3d, tier:'face', notes:false, ink:{load:()=>import('./stage3d-ink.js'), url:id=>(S.h || h).tatUrl(id)}});
        S.st.on?.('failed', ()=>{ S.failed3d = true; drop3d(); (S.h || h).render(); });
        S.st.on?.('ready', d=>{ const H = S.h || h; { const far = m => m?.reason === 'offline', name = m => S.names.get(m?.item || m) || String(m?.item || m), M3 = d?.missing || []; S.miss3d = M3.filter(m=>!far(m)).map(name); S.away3d = M3.filter(far).map(name); S.late3d = !!d?.trying; }   // (2026-12-24: far: its shape can't be had now, asked for again; 2026-12-27 late3d: the stage asks again by itself)
         
          S.untoned = (d?.untoned || []).map(id=>S.names.get(id) || String(id)); S.eyeMiss = d?.eyes === false ? S.eyeAsk || '' : ''; S.cosOn = new Set(d?.cos?.shown || []); S.heels = !!d?.cos?.heels; if (onPage(H)) paint(H); });   // (2026-12-23 eyes that could not be had)
        // tattoos the figure has no room for (a body part holds a few); one without a picture says so in Your look
        S.st.on?.('ink', d=>{ const H = S.h || h, more = d?.who === WHO_KEY[S.n] ? d.more || [] : []; if (more.join() === S.missInk.join()) return; S.missInk = more; if (onPage(H)) paint(H); });
        S.el3d = document.createElement('div'); S.el3d.className = 'lkb-3d'; S.st.mount(S.el3d); figClick(S.el3d);
        S.el3d.insertAdjacentHTML?.('beforeend', '<div class="lkb-loading" role="status"><i></i><span></span></div>');   // 2026-12-24 a piece on its way (its shape comes from the internet once): the stage's own ring stood behind the bar on top
      }
      holdStage(S.st.stage);
      if (S.el3d && S.el3d.parentNode !== host) host.appendChild(S.el3d);
      { const T = S.el3d?.querySelector?.('.lkb-loading span'), l = w('loading'); if (T && T.textContent !== l) T.textContent = l; }
      // 2026-12-23 ONEFIG: Create your outfit inside the studio shows the outfit made there on this figure (preview(): a look only, never in the changes)
      const n = S.n, pv = S.pv?.n === n ? S.pv : null, list = pv ? [...pv.pieces, ...pieces(h, n, true)].slice(0, MAX_LOOK) : pieces(h, n, atParlour(h)), F = figWho(h, n), npc = F.npc, tone = tones(h, n), hair = theirs3d(h, n), E3 = eyesFig(h, n), eyes = E3?.eye3d || null, cos = cosFig(h, n), skin = skinFig(h, n, npc);
      const key = (pv ? 'pv|' : '') + WHO_KEY[n] + '|' + npc + '|' + list.map(p=>p.item + ':' + p.state).join(',') + '|' + JSON.stringify([tone, hair, eyes, cos.map(c=>c.id), skin]);
      if (key !== S.key3d) { S.key3d = key; S.names = new Map(list.map(p=>[p.item, p.name])); S.miss3d = []; S.away3d = []; S.untoned = []; S.eyeAsk = eyes ? E3.id : ''; S.eyeMiss = ''; void S.st.setLook(WHO_KEY[n], list.map(({name, ...p})=>p), {npc, tones:tone, hair, eyes, cos, skin}); }
      const hid = pv ? pv.hide.join() : ''; if (hid !== (S.hid3d || '')) { S.hid3d = hid; S.st.hide?.(pv ? pv.hide : []); }   // (its eye buttons: on this figure only)
      const body = bodyOf(h, n), bodyKey = WHO_KEY[n] + '|' + JSON.stringify(body);   // 2026-12-22 the body sliders' picks on the dressed figure (ui/stage3d-body.js)
      if (bodyKey !== S.keyBody) { S.keyBody = bodyKey; void S.st.setBody?.(WHO_KEY[n], body); }
      const ink = F.body ? [] : figInk(h, n), inkKey = WHO_KEY[n] + '|' + ink.map(x=>x.id).join();   // (2026-12-24: no tattoos on a dog)
      if (inkKey !== S.keyInk) { S.keyInk = inkKey; void S.st.setInk?.(WHO_KEY[n], ink); }
    } catch { S.failed3d = true; drop3d(); h.render(); return; }
    thumbs(root, h);
    // (LIVE F4, 2026-12-22) rows that get the focus or are scrolled to stay above the sticky Apply panel: its own height, measured
    const B = root.querySelector('#lkb-build'), F = root.querySelector('#lkb-foot'); if (B?.style && F) B.style.scrollPaddingBottom = (F.offsetHeight || 0) + 12 + 'px';
  }
  // 2026-12-23 LOCK VIEW (the owner: "How can I lock my view ... Whatever I click, it will always stay like stable"): on, nothing the page does
  // moves the camera (a box, a category, a pick); the view buttons, the mouse and the wheel still do. 2026-12-24 (the owner: "always on body and
  // lock if view locked. For the male and the female"): on at every start, nothing kept; a press switches it for this visit only
  const camLocked = () => (S.camLock ??= true);
  const spotOf = g => { try { const x = g?.here?.(); return x ? {target:x.target.clone(), radius:x.radius, phi:x.phi, theta:x.theta} : null; } catch { return null; } };
  // ... and the stage frames the figure again by itself when heels, another shape or another body come (stage3d.js frameAgain). Locked, the camera stands
  // just where it was before that is drawn. Only when a bigger body or a narrower window would cut what could be seen before (the head, the feet, the
  // sides), it steps back as much as the body is bigger; with the first body again it is where the user had it (base: that spot and that body)
  function holdStage(g) {
    if (!g || g.lkbHold || typeof g.frameAgain !== 'function') return; g.lkbHold = true;
    const again = g.frameAgain, homeAt = g.homeAt, copy = x => ({target:x.target.clone(), radius:x.radius, phi:x.phi, theta:x.theta}), same = (x, y) => !!x && !!y && x.target.distanceTo(y.target) + Math.abs(x.radius - y.radius) + Math.abs(x.phi - y.phi) + Math.abs(x.theta - y.theta) < 1e-3;
    const bodyAt = (v, c, s) => ({y:c.y, h:s.y, w:s.x, z:s.z, a:v.camera.aspect, t:Math.tan(v.camera.fov * Math.PI / 360)}), far = b => Math.max(b.h * .66 / b.t, b.w * .62 / (b.t * b.a)) + b.z / 2;
    const seen = (x, b) => { const H = (x.radius - b.z / 2) * b.t; return [b.y + b.h / 2 - x.target.y <= H, x.target.y - b.y + b.h / 2 <= H, b.w / 2 <= H * b.a]; };
    let body = null, base = null, last = null, before = null;
    try { const b = g.v?.base && g.shown && g.bodyBox?.(); if (b && !b.isEmpty()) body = bodyAt(g.v, b.getCenter(new g.THREE.Vector3()), b.getSize(new g.THREE.Vector3())); } catch { /* its first framing tells it */ }
    if (typeof homeAt === 'function') g.homeAt = function (c, s, ...more) { try { body = bodyAt(this.v, c, s); } catch { body = null; } return homeAt.call(this, c, s, ...more); };
    g.frameAgain = function (was, ...more) {
      if (more[0] === 'other') {                                                                           // 2026-12-24 a full animal comes (or the person again): framed new, and back to where the user had the person
        const here = spotOf(this); again.call(this, was, ...more); base = last = null; if (this.beast) { before ??= here; return; }
        const to = before; before = null; if (to && camLocked() && !S.lent) { const v = this.v; v.controls.target.copy(to.target); v.camera.position.copy(to.target).add(new this.THREE.Vector3().setFromSpherical(new this.THREE.Spherical(to.radius, to.phi, to.theta))); v.controls.update(); v.render(); } return;
      }
      if (S.fresh && was && !this.mine) { S.fresh = false; base = last = null; return again.call(this, was, ...more); }   // 2026-12-24 another person: Body, as the stage frames it
      const v = this.v, at = camLocked() && !S.lent && v?.home && this.shown ? spotOf(was ? {here:()=>was} : this) : null, had = body;
      if (at && had && !(base && same(at, last))) base = {at:copy(at), body:had};                          // (the user moved it since: from here on this is the view that stays)
      again.call(this, was, ...more); if (!at) { base = last = null; return; }
      let to = at;
      if (base && body && (was || Math.abs(body.a - base.body.a) > .002)) { to = copy(base.at); const a = seen(to, base.body), b = seen(to, body);
        if (a.some((x, i)=>x && !b[i])) { const k = body.h / base.body.h; to.radius *= Math.max(1, far(body) / far(base.body)); to.target.y = body.y + (to.target.y - base.body.y) * k; } }
      last = copy(to); v.controls.target.copy(to.target); v.camera.position.copy(to.target).add(new this.THREE.Vector3().setFromSpherical(new this.THREE.Spherical(to.radius, to.phi, to.theta))); v.controls.update(); v.render();
    };
  }
  function cam(name, how = 'page') { if (how === 'auto' && S.st?.stage?.mine) return; if (camLocked() && how !== 'user') return; S.cam = name; stopSpin(); try { S.st?.view?.(name, how); } catch { /* the stage's own problem */ } }   // (2026-12-23 how: stage3d.js view; FIGURE-9: every call after a pick says 'auto': it moves only while the user has not moved the figure himself)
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
    // 2026-12-23 ONEFIG (FRAME-3): a box pointed at or focused lights its piece on the figure
    const box = ev => ev.target?.closest?.('.lkg-b');
    // 2026-12-23 (the owner: "Maybe right click ... How can we make it like smooth?"): a right click on a box opens its card (Copy code, Take off,
    // colours, Lock, the paste field), a click anywhere else closes it again
    document.addEventListener('contextmenu', ev=>{ const b = ev.target?.closest?.('#lkb-app .lkg-box')?.querySelector('.lkg-b'), H = S.h; if (!b || b.disabled || !H || !onPage(H)) return;
      ev.preventDefault(); if (S.gear !== b.dataset.g) action('lkbGear', {dataset:{g:b.dataset.g}}, H); });
    // (a press that began in the card, marking its code with the mouse, is work in the card wherever it ends; the click's own action draws first)
    let inCard = false; const own = t => ['.lkg-card', '.lkg-m', '.ask-card', '.toast', '[role="dialog"]'].some(x=>t?.closest?.(x));
    document.addEventListener('pointerdown', ev=>{ inCard = own(ev.target); }, true);
    document.addEventListener('click', ev=>{ const from = inCard, H = S.h; inCard = false; if (!S.gear || !H || !onPage(H) || from || own(ev.target)) return;
      S.gear = ''; const shut = () => { if (!S.gear && S.h && onPage(S.h) && S.h.find('#lkg-card')) paint(S.h); }; if (typeof requestAnimationFrame === 'function') requestAnimationFrame(shut); else shut(); }, true);
    document.addEventListener('pointerover', ev=>{ const b = box(ev); if (b) litBox(b); });
    document.addEventListener('pointerout', ev=>{ const b = box(ev); if (b && ev.relatedTarget?.closest?.('.lkg-b') !== b) litBox(null); });
    document.addEventListener('focusin', ev=>{ const b = box(ev); if (b) litBox(b); });
    document.addEventListener('focusout', ev=>{ if (box(ev)) litBox(null); });
    window.addEventListener?.('stage3d-eyes', ()=>{ const H = S.h; if (H && onPage(H)) paint(H); });   // (2026-12-23 the eyes' iris pictures)
    // 2.2.0: the shelf (or the page) scrolled: the cards that came into view get their own pictures
    document.addEventListener('scroll', ()=>{ if (S.scroll || !S.root) return; S.scroll = true;
      requestAnimationFrame(()=>{ S.scroll = false; const H = S.h; if (H && onPage(H) && S.root) thumbs(S.root, H); }); }, {capture:true, passive:true});
    document.addEventListener('keydown', ev=>{
      const H = S.h; if (!H || !onPage(H) || (ev.key === 'Escape' && ev.defaultPrevented)) return;   // (a window over the page took it)
      if (ev.target?.id === 'lkb-ren' && (ev.key === 'Enter' || ev.key === 'Escape')) { ev.preventDefault?.(); action(ev.key === 'Enter' ? 'lkbRenOk' : 'lkbRenNo', ev.target, H); return; }   // 2026-12-23 My looks: rename
      if (ev.key === 'Escape' && S.pop) { S.pop = ''; paint(H); return; }
      if (window.NpcPlaces?.key?.(ev, H) || window.NpcLook?.key?.(ev, H)) return;   // 2026-12-23 Custom Build: the arrows try the next piece, Ctrl+Z
      if (H.tipKey?.(ev)) return;                                                       // 2.2.0 the tip of a pasted code, the paste field of a box
      if (ev.key === 'Escape' && S.gear) { const g = S.gear; S.gear = ''; paint(H); H.find('#lkg-b-' + g)?.focus?.(); return; }   // 2.2.0 the open box by the figure
      if (ev.key === 'Enter' && ev.target?.id === 'lkb-lookno') { ev.preventDefault?.(); S.lookNo = String(ev.target.value || '').replace(/\D/g, '').slice(0, 5); action('lkbLookNo', ev.target, H); return; }
      if (ev.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(ev.target?.tagName || '')) { ev.preventDefault?.(); (H.find('#cs-q') || H.find('#lkb-q'))?.focus?.(); }   // (2026-12-23 SEARCH2, OLD-3: the studio's bar first)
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
      // 2026-12-23 (SHARE) each kept look: Use, its code (Copy code), Rename (inline: Enter keeps the name, Escape leaves it), Delete
      body = head(w('mine')) + `<p class="lkb-popnote" id="lkb-mine-room">${mine().length} / ${MINE_MOST}</p>` + (M.length ? `<div class="lkb-cards">${M.map(x=>`<div class="lkb-card" id="lkb-mine-${x.at}">${minePicArt(x.at)}${S.ren === x.at ? `<label class="lkb-poplabel" for="lkb-ren">${e(w('mineNameLabel'))}</label><input type="text" id="lkb-ren" class="text-input lkb-ren" maxlength="40" autocomplete="off" spellcheck="false" data-at="${x.at}" value="${e(S.renText)}">` : `<strong>${e(x.name)}</strong>`}<small>${e(summary(x.look))}</small><div class="lkb-cardrow">`
        + (S.ren === x.at ? `<button type="button" class="lkb-btn small" id="lkb-ren-ok" data-action="lkbRenOk" data-at="${x.at}">${e(w('mineRenameOk'))}</button>`
          : `<button type="button" class="lkb-btn small" data-action="lkbUse" data-at="${x.at}"${h.blocked() ? ' disabled' : ''}>${e(w('use'))}</button>${mineCode(x) ? `<button type="button" class="lkb-btn small" id="lkb-mine-code-${x.at}" data-action="lkbMineCode" data-at="${x.at}" aria-label="${e(h.t('wnCopy') + ': ' + x.name)}">${e(h.t('wnCopy'))}</button>` : ''}<button type="button" class="lkb-btn small" id="lkb-mine-ren-${x.at}" data-action="lkbRen" data-at="${x.at}" aria-label="${e(w('mineRename') + ': ' + x.name)}">${e(w('mineRename'))}</button>`)
        + `<button type="button" class="lkb-btn small" data-action="lkbDel" data-at="${x.at}" aria-label="${e(w('del') + ': ' + x.name)}">${e(w('del'))}</button></div>`
        + `<button type="button" class="lkb-worked${x.worked ? ' on' : ''}" id="lkb-worked-${x.at}" data-action="lkbWorked" data-at="${x.at}" aria-pressed="${!!x.worked}" title="${e(w('workedTip'))}">${h.icon(x.worked ? 'check' : 'info')}<span>${e(w('worked'))}</span></button></div>`).join('')}</div>` : `<p class="lkb-popnote">${e(w('mineNone'))}</p>`)
        + npcsPop(h, n);   // 2.1.3 My NPCs
    } else if (S.pop === 'ids') {
      body = idsPop(h, n, head);
    } else if (S.pop === 'help') {
      body = head(w('helpHead')) + `<ol class="lkb-helplist">${['help1', 'help2', 'help3', 'help4', 'help5'].map(k=>`<li>${e(w(k))}</li>`).join('')}</ol>`
        + (window.HelpPage && typeof h.t?.('faqS_look') === 'string' ? `<p class="lkb-popnote"><button type="button" class="lkb-btn small" id="lkb-help-more" data-action="openView" data-view="faq" data-faq="look">${e(h.t('faqNav') + ': ' + h.t('faqS_look'))}</button></p>` : '');   // 2026-12-22 HELP: Help & errors, Characters and outfits
    }
    return `<div class="lkb-pop" id="lkb-pop" role="dialog" aria-modal="true" aria-labelledby="lkb-pop-h"><div class="lkb-popbox">${body.replace('<h3>', '<h3 id="lkb-pop-h">')}</div></div>`;
  }
  function ideas(h, n) {
    return IDEAS.map(([id, theme])=>({l:lookOf(h, n, id), theme})).filter(x=>x.l && (!x.theme || x.l.ownBody)).map(x=>({...x, name:x.theme ? `${x.l.name} ${w('th_' + x.theme)}` : x.l.name}));
  }
  function summary(look) {
    const k = (look.face ? 1 : 0) + HAIR_PARTS.filter(([slot])=>look.hair?.[slot]).length + (look.sets?.tattoos?.length || 0) + (look.sets?.skin?.length || 0) + (look.ink?.add?.length || 0) + (look.ink?.off?.length || 0) + (look.wear?.length || 0)
      + (look.eyes ? 1 : 0) + (look.cos?.on?.length || 0) + (look.cos?.off?.length || 0) + (look.ani?.length || 0) + (look.partsOff?.length || 0) + (look.raw?.length || 0);   // (2026-12-22; 2026-12-24 raw)
    return k === 1 ? w('countOne') : w('count', {n:k});
  }
  // 2.2.0 what Wear it now is asked for (LookWear's basket: ui/look-wear.js), and the picks it can't show (costume pieces without drawing
  // data: named, never sent). {want: {on: [[id, state, {name, slot, box, pic}]], off: [[id, {...}]], only} | null, left: [names]}
  function wants(h, n) {
    const look = S.look[n], X = C(h, n), on = [], left = [];
    if (wayOf(h, n) !== 'now') return {want:null, left};
    const W = worn(h, n), L = lookWears(h, n), theirs = L && !L.all, here = new Map((nowList(h, n) || []).map(x=>[x.id, x]));
    // 2026-12-23 (lead, seen live: a pasted whole outfit with costume jeans: "Something has to stay on. Keep one piece.", and nothing could be prepared):
    // a costume piece never goes in with Wear it now, so it covers nobody there. Where only such a pick covers the legs or the chest, what is worn
    // there now (or the look's own piece) stays on under it until the outfit is saved; a pick that never goes with that piece waits too (named);
    // when only the picks were to stay on, all the others come off by name
    const costly = x => { const y = X?.map.get(x.id); return x.src === 'pick' && !!y && !!(y.v.allow || y.v.why); }, bare = isBare(h, n), real = W.picks.filter(x=>!costly(x));
    const lack = l => !real.some(y=>l.includes(y.slot)) && W.picks.some(y=>costly(y) && l.includes(y.slot)), bareAt = [LEGS, CHEST].filter(lack);
    const need = W.base.filter(x=>!(look.off || []).includes(x.id) && bareAt.some(l=>l.includes(x.slot))), kept = new Set(need.map(x=>x.id));
    const waits = x => x.src === 'pick' && need.some(y=>LWR()?.hits(y, x, X?.fit)), only = (bare && (look.person?.how === 'all' || (!need.length && covers(n, real)))) || !!(theirs && L.only);
    const tell = x => { const a = about(h, n, x.id); return {name:full(a), slot:a.slot || x.slot || '', box:boxOf(h, n, {...a, slot:x.slot || a.slot}), pic:a.pic}; };
    // 2026-12-22 (2.1.4 here too): one pick a wardrobe place, the one picked last (a draft from before can hold two; the engine refuses them: slot_twice)
    const one = oneEach(h, n, W.picks.map(x=>[x.id, x.state])), keep = new Set(one.kits.map(k=>k[0]));
    for (const x of [...W.gone.filter(x=>kept.has(x.id)), ...W.all]) {
      if (x.src === 'pick' && !keep.has(x.id)) continue;
      if (x.src === 'now' ? !only || UNDER.includes(x.slot) : x.src === 'look' && !theirs) continue;          // stays on anyway; Characters puts it on
      if (x.src === 'pick' && (costly(x) || waits(x))) left.push(full(about(h, n, x.id))); else on.push([x.id, x.state, tell(x)]);
    }
    // 2026-12-24 head pieces the save has on that are not the character's own (a face picked here, or the way back to the own look, changes them all anyway),
    // and what a whole body or a full animal takes off: by name, too
    const swap = !!look.face || !!look.own || h.ch?.()?.pick?.(n) === 'own', H = swap ? null : headNow(h, n), body = figWho(h, n).body, put = new Set(W.picks.map(x=>x.place).filter(Boolean));
    const heads = H ? Object.entries(H.codes).filter(([p, c])=>c && !(H.own[p]?.[0] === c[0] && H.own[p]?.[1] === c[1])) : [], under = body ? [...W.gone.filter(x=>x.why === 'body' && (x.src === 'now' || L?.all)).map(x=>x.id), ...heads.filter(([p])=>!put.has(p) && (body.full || LWR().SEATS.takes.has(p))).map(([, c])=>c[0])] : [];
    const went = id => here.has(id) ? !only || UNDER.includes(here.get(id).slot) : (!!L?.all && L.list.some(y=>y.id === id)) || heads.some(([, c])=>c[0] === id);
    const gone = bare && !only ? W.gone.filter(x=>(x.src === 'now' || L?.all) && x.why === 'only' && x.slot && !kept.has(x.id)).map(x=>x.id) : [];
    const off = [...new Set([...(look.off || []), ...gone, ...under])].filter(id=>!on.some(k=>k[0] === id) && went(id)).map(id=>[id, tell(here.get(id) || {id})]);
    { const sk = listSkin(h, n), name = k => npSay(h, k, {who:''}).replace(/^[\s:：]+/, '');      // 2026-12-24 the body in the colour of a face of the list, or the own one again
      if (sk) { for (const k of sk.put) on.push([k[0], k[1], {name:name('csSkinRev'), slot:'', box:'', pic:'', skin:true}]); for (const id of sk.off) if (!off.some(k=>k[0] === id)) off.push([id, {name:name('csSkinRevOff'), slot:'', box:'', pic:'', skin:true}]); } }
    const stack = (look.stack || []).filter(id=>on.some(k=>k[0] === id)), suit = (look.suit || []).filter(id=>on.some(k=>k[0] === id));
    if (look.person && !look.person.mine && !look.hair.colour) for (const [id, st, p] of look.person.cols || []) on.push([id, st, {name:w(p === HUE_AT[0] ? 'hairColour' : 'r_brows'), colour:true}]);      // 2026-12-24 their hair colour
    const none = look.person ? (look.empty || []).filter(p=>!put.has(p)) : [];              // 2026-12-24 a whole person: the places where they have nothing
    return {want:on.length || off.length ? {on, off, only, ...(stack.length ? {stack} : {}), ...(suit.length > 1 ? {suit} : {}), ...(look.person ? {one:true, empty:none, name:look.person.name} : {})} : null, left, same:one.off};
  }
  const names = l => andMore(l, 6);
  // ... and what "Save as an outfit" keeps: everything the character wears then, but a look's own clothes and what an outfit can't hold
  function outfitOf(h, n) {
    const X = C(h, n), look = S.look[n], kits = [], left = []; let allow = false;
    if (!look.wear.length && !look.off?.length) return {kits, left, allow};
    for (const x of worn(h, n).all) {
      if (x.src === 'look') continue;
      const y = X?.map.get(x.id), v = y?.v;
      if (!v || v.o === 'no' || (v.why && !v.allow)) { left.push(full(about(h, n, x.id))); continue; }
      if (v.allow || v.o === 'allow') allow = true;
      kits.push([x.id, v.npcw ? v.os || x.state : x.state]);
    }
    return {kits, left, allow};
  }
  const wearPlan = (h, W) => !W ? [] : [W.on.length ? h.tv('wnOnList', {list:names([...new Set(W.on.map(k=>k[2].name))])}) : '', W.off.length ? h.tv('wnOffList', {list:names([...new Set(W.off.map(k=>k[1].name))])}) : '', W.only ? h.t('wnOnlyList') : ''].filter(Boolean);
  // 2.2.0 barber brows or lashes picked for a face whose own ones the barber doesn't know: the engine can't change those, they stay out
  const hairLeft = (h, n) => HAIR_PARTS.filter(([slot, kind])=>S.look[n].hair[slot]?.src === 'bb' && !!S.look[n].face && !bbHas(barber(h), n, kind)).map(([slot])=>w('s_' + slot));
  // what the barber puts on the head, by its own name (a beard is no "hair"): "Hair: Chapter 2 waves, Beards: Heavy Stubble"
  function hairNamed(h, n) {
    const b = barber(h), look = S.look[n], out = [], say = (key, kind, id) => { const o = bbOffer(b, n, kind).find(x=>x.id === id); if (o?.name) out.push(`${w(key)}: ${o.name}`); };
    for (const [slot, kind, tone] of HAIR_PARTS) {
      if (look.hair[slot]?.src === 'bb' && bbHas(b, n, kind)) say('s_' + slot, kind, look.hair[slot].id);
      if (tone && look.hair[tone]) say(tone === 'colour' ? 'hairColour' : tone, tone, look.hair[tone]);
    }
    return out.join(', ') || w('putHair');
  }
  // 2026-12-23 (#35: "tattoos changed: 3" said no name): the names of the tattoos and of the parts of others a change holds
  function tatNames(h, n, ink) { const m = new Map(tatList(h, n).map(x=>[x.o.id, x.name || x.o.id])); return [...ink.add.map(id=>m.get(id) || id), ...ink.off.map(id=>lx(h, 'Off', {name:m.get(id) || id}))]; }
  const partNames = (h, n, look = S.look[n]) => [...HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').map(([slot])=>lpName(lpById(h, n, look.hair[slot].id)) || look.hair[slot].id), ...[...look.sets.tattoos, ...look.sets.skin].map(id=>lpName(lpById(h, n, id)) || id)];
  // what "Put in my save" will hand on, in words, and what is good to know
  function plan(h, n) {
    const look = S.look[n], out = [], l = lookOf(h, n, look.face), dress = isDressed(h, n);
    if (l) out.push(w('putFace', {name:l.name}) + (dress && l.clothes ? ` (${w('putDress')})` : ''));   // (2.1.17: some can show)
    if (look.person) out.push(w('putFace', {name:look.person.name}));   // 2026-12-24 a person of the big list, by their codes
    if (look.face === 'npc' && look.npc) out.push(nw(h, 'putNpc', {name:look.npc.name || nw(h, 'npcDefault')}) + (dress && look.npc.outfit.length ? ` (${w('putDress')})` : ''));   // 2.1.3
    { const a = skinOf(h, n); if (a && a.can && !a.list && (a.now ? a.on !== a.was : a.on)) out.push(npSay(h, a.on ? 'csSkinRev' : 'csSkinRevOff', {who:w(WHO_KEY[n])})); }   // 2026-12-23 Match body to face
    if (!wholeOf(h, n)) {
      if (HAIR_PARTS.some(([slot, kind, tone])=>(look.hair[slot]?.src === 'bb' && bbHas(barber(h), n, kind)) || (tone && look.hair[tone]))) out.push(hairNamed(h, n));
      const parts = partNames(h, n);
      if (parts.length) out.push(w('putPartsL', {list:names(parts)}));
    }
    const ink = tatPicks(h, n), k = ink.add.length + ink.off.length;
    if (k) out.push(w('putTatL', {list:names(tatNames(h, n, ink))}));
    out.push(...morePlan(h, n));   // 2026-12-22 eyes, the shops' cosmetics
    if (wayOf(h, n) === 'now') out.push(...wearPlan(h, wants(h, n).want));
    else if (outfitOf(h, n).kits.length) out.push(w('putOutfit', {k:S.put[n].k || '…'}));
    return out;
  }
  function warnings(h, n) {
    const look = S.look[n], X = C(h, n), out = [w('w_trial')], stay = hairLeft(h, n);
    if (look.face) out.push(w('w_face'));
    if (stay.length) out.push(h.tv('wnHairLeft', {list:names(stay), name:lookOf(h, n, look.face)?.name || look.npc?.name || nw(h, 'npcDefault')}));
    if (look.dressed && lookOf(h, n, look.face)?.ownBody) out.push(w('w_body'));   // 2.1.11 (Characters says the same of it)
    if (look.face === 'npc') out[0] = nw(h, 'npcWarn');   // 2.1.3: the same note, said of the NPC
    { const R = rawList(h, n); if (R.length && h.tv) out.push(h.tv('nlpRawWarn', {list:names(R.map(r=>r.name))})); }   // 2026-12-24 Custom Build: shown, not written
    const most = Math.max(h.tats?.()?.data?.seenMost || 17, tatList(h, n).filter(x=>x.worn).length);
    if (tatPicks(h, n).add.length && window.BodyTattoos.after(inkHost(h, n), n).length > most) out.push(h.tv('ttMany', {most}));
    if (look.wear.length || look.off?.length) {
      const all = worn(h, n).all, cat = x => { const y = X?.map.get(x.id); return y ? X.place(y.t).cat : ''; }, has = P => all.some(x=>P.includes(x.slot));
      if (!has(LEGS.slice(0, 4)) && !all.some(x=>['bottoms', 'full'].includes(cat(x)))) out.push(w('w_legs'));
      if (n === 0 && !has(CHEST) && !all.some(x=>['tops', 'full'].includes(cat(x)))) out.push(w('w_top'));
      const left = wants(h, n).left, no = wayOf(h, n) === 'outfit' ? outfitOf(h, n).left : [];
      if (left.length) out.push(h.tv('wnLeftOut', {list:names(left)}));
      if (no.length) out.push(h.tv('wnNotInOutfit', {list:names(no)}));
      if (!left.length && look.wear.some(([id])=>X?.map.get(id)?.v.allow)) out.push(w('w_costume'));
      // 2026-12-22 (players: masks, helmets and vests vanish in the game): what the game does by itself, in the Outfit studio's own words
      // (/api/outfit_studio 'tips', Save Garage's PS5 facts: a mask comes off from Saved Outfits and stays from the car trunk)
      const tips = wearData(h, n).d?.tips || {}, mine = new Set(look.wear.map(([id])=>id)), has2 = k => (tips[k] || []).some(id=>mine.has(id));
      const at = s => all.some(x=>mine.has(x.id) && (x.slot || about(h, n, x.id).slot) === s);     // 2026-12-27 (R3X: a SWAT vest and a tactical mask no shop sells had no word): by their place too
      if (has2('mask') || at('31ef8d0c')) out.push(h.t('ostTipMask'));
      if (has2('vest')) out.push(h.t('ostTipVest')); else if (has2('armour') || at('9fd13851')) out.push(h.t('ostTipArmour'));
      if (has2('head')) out.push(h.t('ostTipHead'));
      // 2026-12-22 (players: "skin comes through the jeans"): long pants of an NPC (engine npc_cards 'slims') with another look on: Jason's
      // legs stay as they are (npcwear THE LEGS), so say it, in the NPC clothes tab's words (ui/npcwear.locales.js nwLegsStay)
      if (n === 1 && (look.face || wearData(h, n).d?.wear?.look) && look.wear.some(([id])=>X?.map.get(id)?.v.slims)) out.push(h.tv('nwLegsStay', {who:w(WHO_KEY[1])}));
    }
    return out;
  }

  // ---- Surprise me, Non-stop, Wild ideas, Look #, Start from now ---------------------------------------------------------------------
  const pick = a => a[Math.floor(Math.random() * a.length)];
  function surpriseClothes(h, n, lockIds, theme) {
    const X = C(h, n); if (!X || !OC()?.surprise) return null;
    const lock = [...lockIds];
    if (theme) { const t = X.order.filter(t=>!ADULT.test(t.name || '') && t.v.some(plainV) && (t.col || []).includes(theme)); if (t.length) { const x = pick(t), v = pick(x.v.filter(plainV)); if (v) lock.push(v.id); } }
    const keep = S.look[n].wear.filter(([id])=>lockIds.includes(id));
    return OC().surprise(X, {lock, keep}).filter(([id])=>{ const x = X.map.get(id); return x && (plainV(x.v) || lockIds.includes(id)) && !ADULT.test(x.t.name || ''); });
  }
  function surprise(h) {
    const n = S.n, locks = S.locks[n], b = barber(h);
    step(l=>{
      const X = C(h, n), wearLock = l.wear.filter(([id])=>locks.has('w:' + (X?.map.get(id)?.t.k || id))).map(([id])=>id);
      const clothes = surpriseClothes(h, n, wearLock, '');
      if (clothes) { const keep = l.wear.filter(([id])=>wearLock.includes(id)); l.wear = []; l.off = []; l.bare = true; for (const [id, st] of [...keep, ...clothes]) wearOn(h, n, l, id, st); }   // (2.2.0: a whole outfit: the clothes worn now come off)
      if (!l.face && b?.data && !bbChar(b, n)?.problem) for (const [slot, kind, tone] of HAIR_PARTS) {
        if (locks.has(slot) || (slot === 'beard' && n !== 1) || (kind !== 'style' && kind !== 'beard')) continue;
        const list = bbOffer(b, n, kind).filter(o=>o.model && window.Stage3D?.hasModel?.(WHO_KEY[n], o.model) !== false);
        if (list.length) { l.hair[slot] = {src:'bb', id:pick(list).id}; const tones = bbOffer(b, n, tone); if (tones.length) l.hair[tone] = pick(tones).id; }
      }
      // 2026-12-22 eyes of others and a nail colour, now and then (a third of the time each); what is locked stays
      const E = eyeOffer(h, n); if (!locks.has('eyes') && !wholeOf(h, n) && E.length) l.eyes = Math.random() < .34 ? pick(E).id : '';
      const nails = cosRows(h, n, 'nails').filter(r=>r.ok !== false && !cosWorn(h, n, r.id)), lockedNail = (l.cos?.on || []).some(id=>locks.has('cos:' + id) && cosById(h, n, id)?.kind === 'nails');
      if (cosOk(h, n) && nails.length && !lockedNail) { l.cos = {on:(l.cos?.on || []).filter(id=>cosById(h, n, id)?.kind !== 'nails'), off:[...(l.cos?.off || [])]}; if (Math.random() < .34) l.cos.on.push(pick(nails).id); }
    });
  }
  function stopNonstop() { if (S.nonstop) { clearInterval(S.nonstop); S.nonstop = 0; again(); } }
  function idea(h, i) {
    const n = S.n, x = ideas(h, n)[i]; if (!x) return;
    step(l=>{ faceOn(l, x.l.id, true); l.dressed = !x.theme && !!x.l.clothes;
      if (x.theme) { const c = surpriseClothes(h, n, [], x.theme); if (c) { l.wear = []; l.off = []; l.bare = true; for (const [id, st] of c) wearOn(h, n, l, id, st); } } });
  }
  function lookNumber(h) {
    const n = S.n, num = String(S.lookNo || '').trim(), id = /^\d{1,5}$/.test(num) ? window.LOOK_BUILDER_DATA?.numbers?.[WHO_KEY[n]]?.[num] : null, l = lookOf(h, n, id);
    if (!l) { S.msg = {n, kind:'bad', text:w('lookNoBad', {n:num || '?', who:w(WHO_KEY[n])})}; return; }
    step(x=>{ faceOn(x, l.id, true); x.dressed = dressFirst(h, n, l); });   // 2.1.11 the app decides, as for a card
    S.msg = {n, kind:'ok', text:w('lookNoOk', {n:num, name:l.name})};
  }
  function fromNow(h) {
    const n = S.n, d = wearData(h, n).d;
    step(l=>{ l.face = ''; l.skin = null; l.dressed = false; l.hair = {}; l.parts = {}; l.sets = {tattoos:[], skin:[], nails:[]}; l.ink = {add:[], off:[]}; l.wear = []; l.off = []; l.bare = false;
      if (!nowList(h, n)) for (const [id, st] of d?.now?.kits || []) { const x = C(h, n)?.map.get(id); if (x && plainV(x.v) && !ADULT.test(x.t.name || '')) wearOn(h, n, l, id, st); } });
  }

  // ---- 2026-12-23 EVERY PICK COUNTS AT ONCE (eight people used it for the first time: the extra "Apply" was the biggest trap, they thought
  // they were done) -----------------------------------------------------------------------------------------------------------------
  // A pick, a Remove or an Undo here goes into the save's changes a moment later by put(), quietly: the foot says how it stands (stand).
  // S.due[n]: the draft of n has something the changes don't have yet. S.run: the hand-over at work, one at a time (hand)
  function mark(n) {
    if (!S.h) return;
    S.due[n] = true; S.put[n].slot = ''; wc = null;         // (another look now: "Save as an outfit" takes a place of its own again; BRIDGE: what the figure wears is asked again)
    clearTimeout(S.dueT); S.dueT = setTimeout(()=>{ S.dueT = 0; void settle(); }, DUE_MS);
  }
  // ... the timer again when something waits still (the page was blocked, Non-stop has ended)
  function again() {
    if (!S.h || S.dueT || S.run || S.nonstop || !S.due.some(Boolean) || S.h.blocked()) return;
    S.dueT = setTimeout(()=>{ S.dueT = 0; void settle(); }, DUE_MS);
  }
  async function hand(h, n, quiet) {
    while (S.run) await S.run;
    S.due[n] = false; if (!S.due.some(Boolean)) { clearTimeout(S.dueT); S.dueT = 0; }
    const P = S.put[n], run = S.run = Promise.resolve().then(()=>put(h, {n, quiet}))
      .catch(e=>{ S.busy = false; if (S.put[n] === P) { S.trouble[n] = h.errorText?.(e) || String(e?.message || e); if (!quiet) S.msg = {n, kind:'bad', text:S.trouble[n]}; } })
      .then(()=>{ if (S.run === run) S.run = null; });
    await run;
    if (onPage(h)) paint(h);
    h.bar?.();
  }
  // everything that waits goes into the changes now (Prepare asks for this first)
  async function settle(h = S.h) {
    if (!h) return;
    for (let k = 0; k < 12; k++) {
      while (S.run) await S.run;
      const n = S.due[S.n] ? S.n : S.due.findIndex(Boolean);
      if (n < 0 || S.nonstop || h.blocked()) return;
      await hand(h, n, true);
    }
  }
  // WHAT OTHER PAGES CHANGE COMES BACK HERE (a row taken out in the Review, "Fix it for me", a look picked in Character Swap, the Hair and
  // Tattoo pages): held() reads what the changes hold for n; pull() compares it with what put() left there (P.snap) and brings only what is
  // different into the draft, as one step with its Undo
  const NONE = {face:'', npc:'', dress:false, take:null, hair:{}, parts:[], lpOff:[], ink:{add:[], off:[]}, on:[], off:[], only:false, cos:{on:[], off:[]}, ani:[], skin:null};
  function held(h, n) {
    const ch = h.ch?.(), face = ch?.pick?.(n) || '', c = face ? ch.change?.(n) || {} : {}, L = h.lp?.()?.body?.()?.[WHO_KEY[n]] || {};
    const tat = window.BodyTattoos?.ready?.(h) && h.tatSnap ? h.tatSnap(n) : NONE.ink, ask = h.wearNowAsked?.(n), cos = S.cosPut[n];
    return {face, npc:face === 'npc' ? JSON.stringify(ch.npcOf?.(n) || null) : '', dress:!!c.clothes, take:Array.isArray(c.take) ? [...c.take] : null,
      hair:Object.fromEntries(h.hair?.(n) || []), parts:(L.on || []).map(x=>x.id), lpOff:[...(L.off || [])], ink:{add:[...tat.add], off:[...tat.off]},
      on:(ask?.on || []).map(k=>[k[0], k[1]]), off:(ask?.off || []).map(k=>k[0]), only:!!ask?.only, cos:{on:[...(cos?.on || [])], off:[...(cos?.off || [])]}, ani:(S.aniPut[n] || []).map(r=>r.id), skin:ch?.skinWant?.(n) ?? null};
  }
  function pull(h) {
    if (S.run || S.busy || S.nonstop || S.due[0] || S.due[1] || h.blocked()) return;
    for (const n of [0, 1]) {
      const P = S.put[n], was = P.snap || NONE, now = held(h, n), same = k => JSON.stringify(was[k]) === JSON.stringify(now[k]);
      if (Object.keys(NONE).every(same)) continue;
      const parts = now.parts.filter(id=>!was.parts.includes(id)).concat(was.parts.filter(id=>!now.parts.includes(id)));
      if (parts.length && !lpData(h)?.d) continue;                                          // their list is still read: at the next drawing
      const before = JSON.stringify(S.look[n]);
      pullIn(h, n, S.look[n], P, was, now, same);
      window.PartWear?.settle(API, h, n, JSON.parse(before), S.look[n]);                       // (2026-12-24: one piece a place here too)
      P.snap = now; wc = null;
      if (JSON.stringify(S.look[n]) !== before) { S.hist[n].push(before); if (S.hist[n].length > HIST) S.hist[n].shift(); S.redo[n] = []; if (S.msg?.n === n) S.msg = null; }
    }
  }
  function pullIn(h, n, l, P, was, now, same) {
    const gone = (a, b) => a.filter(x=>!b.includes(x)), kind = id => lpById(h, n, id)?.kind || '';
    // the look of Character Swap (and an NPC from IDs): the draft wears it, and put() may take it back from now on. One of which only
    // some parts are taken, without the face, is no face of this figure
    if (!same('face') || !same('npc') || !same('take')) {
      const face = now.face === 'own' || (now.take && !now.take.includes('face')) ? '' : now.face, npc = face === 'npc' ? cleanNpc(JSON.parse(now.npc || 'null')) : null;
      if (l.face !== face || face === 'npc') { faceOn(l, face === 'npc' && !npc ? '' : face, true); l.npc = npc; }
      const take = l.face && l.face !== 'npc' && now.take ? [...now.take] : null; if (take || l.take) l.take = take; P.took = take ? l.face : '';   // (2026-12-23)
      if (now.face === 'own') l.own = true; else if (was.face === 'own' && !now.face) delete l.own; P.own = now.face === 'own';                      // (the way back to the own character)
      l.dressed = !!l.face && now.dress; P.look = l.face; P.fk = '';
      if (wholeOf(h, n)) { l.hair = {}; l.sets = {tattoos:[], skin:[], nails:[]}; l.eyes = ''; }
    } else if (!same('dress')) { l.dressed = !!l.face && now.dress; P.fk = ''; }
    if (!same('skin')) l.skin = now.skin;                                                  // 2026-12-23 Match body to face
    // the barber's hair and colours
    if (!same('hair')) for (const [slot, kd, tone] of HAIR_PARTS) for (const kk of [kd, tone]) {
      if (!kk || was.hair[kk] === now.hair[kk]) continue;
      const id = now.hair[kk] || '';
      if (kk === kd) { if (id) l.hair[slot] = {src:'bb', id}; else if (l.hair[slot]?.src === 'bb') delete l.hair[slot]; }
      else if (id) l.hair[tone] = id; else delete l.hair[tone];
      P.hair ||= {}; if (id) P.hair[kk] = id; else delete P.hair[kk];
    }
    // parts of others (hair, tattoos, skin details, eyes)
    for (const id of gone(was.parts, now.parts)) {
      const hp = HAIR_PARTS.find(([slot])=>l.hair[slot]?.src === 'lp' && l.hair[slot].id === id);
      if (hp) delete l.hair[hp[0]]; if (l.eyes === id) l.eyes = '';
      for (const k of SET_KINDS) l.sets[k] = l.sets[k].filter(x=>x !== id);
    }
    for (const id of gone(now.parts, was.parts)) {
      const k = kind(id), hp = HAIR_PARTS.find(x=>x[0] === k);
      if (hp) { l.hair[hp[0]] = {src:'lp', id}; if (hp[2]) delete l.hair[hp[2]]; }
      else if (SET_KINDS.includes(k)) { if (!l.sets[k].includes(id)) l.sets[k] = [...l.sets[k], id]; }
      else if (k === 'eyes') l.eyes = id;
    }
    if (!same('parts')) P.parts = now.parts.filter(id=>kind(id) !== 'eyes');
    if (!same('parts') || !same('lpOff')) { if (l.eyes === 'own' && gone(was.lpOff, now.lpOff).length) l.eyes = ''; P.eyes = {on:now.parts.find(id=>kind(id) === 'eyes') || '', off:now.lpOff.find(id=>kind(id) === 'eyes') || ''}; }
    // the parlours' tattoos
    if (!same('ink')) {
      for (const way of ['add', 'off']) l.ink[way] = [...new Set([...l.ink[way].filter(id=>!was.ink[way].includes(id) || now.ink[way].includes(id)), ...gone(now.ink[way], was.ink[way])])];
      P.ink = {add:[...now.ink.add], off:[...now.ink.off]};
    }
    // the clothes: all of them out, one piece out (a pick, or a piece of the look's own), one back (Undo of a repair)
    if (!same('on') || !same('off') || !same('only')) {
      const a = was.on.map(k=>k[0]), b = now.on.map(k=>k[0]);
      if (!b.length && !now.off.length) { l.wear = []; l.off = []; l.bare = false; if (tried(h, n)) l.dressed = false; }
      else {
        for (const id of gone(a, b)) { if (l.wear.some(k=>k[0] === id)) l.wear = l.wear.filter(k=>k[0] !== id); else l.off = [...new Set([...(l.off || []), id])]; }
        for (const [id, state] of now.on) { const i = l.wear.findIndex(k=>k[0] === id), old = was.on.find(k=>k[0] === id); if (old && old[1] === state) continue; if (i >= 0) l.wear[i] = [id, state]; else { l.off = (l.off || []).filter(k=>k !== id); l.wear.push([id, state]); } }
        l.off = [...new Set([...(l.off || []).filter(id=>!was.off.includes(id) || now.off.includes(id)), ...gone(now.off, was.off)])];
      }
      P.now = b.length + now.off.length > 0;
    }
    // the shops' cosmetics, the monsters and animals
    if (!same('cos')) l.cos = Object.fromEntries(['on', 'off'].map(way=>[way, [...new Set([...(l.cos?.[way] || []).filter(id=>!was.cos[way].includes(id) || now.cos[way].includes(id)), ...gone(now.cos[way], was.cos[way])])]]));
    if (!same('ani')) l.ani = [...new Set([...(l.ani || []).filter(id=>!was.ani.includes(id) || now.ani.includes(id)), ...gone(now.ani, was.ani)])];
  }
  // the lists the draft of n needs, read first (a look kept in My looks or a pasted one can be there before them), and the clothes its look brings
  async function ready(h, n) {
    const l = S.look[n], hair = HAIR_PARTS.map(([slot])=>l.hair[slot]).filter(Boolean), me = wearData(h, n);
    if (me.loading) await me.wait;
    if (l.wear.some(([id])=>!C(h, n)?.map.get(id))) await listWait(h);                       // (2026-12-24: a code no shop has: the big list first)
    if ((hair.some(x=>x.src === 'bb') || l.hair.colour || l.hair.beardColour) && !barber(h)?.data) await h.loadBarber?.();
    if ((hair.some(x=>x.src === 'lp') || l.eyes || SET_KINDS.some(k=>l.sets[k].length)) && !lpData(h) && S.lpWait) await S.lpWait;
    if (l.ink.add.length + l.ink.off.length && h.tats && !h.tats()?.data) await h.loadTats?.();
    if ((l.cos?.on?.length || l.cos?.off?.length) && !cosData(h)) await S.cosGo;
    if (l.ani?.length && !aniData(h)) await S.aniGo;
    const card = l.dressed && lookAsk(n) ? (lookRows(h, n), S.cards.get(WHO_KEY[n] + '/' + String(Array.isArray(lookAsk(n)) ? lookAsk(n).map(k=>[k[0], k[1]]) : lookAsk(n)))) : null;
    if (card && card.rows === undefined) await card.wait;
  }
  // 2026-12-23 BRIDGE: costume pieces (only other characters wear them, no drawing data) go in only as a saved outfit (the Outfit editor's
  // "allow"); Wear it now never takes them (engine/wear_now.py npc_only). The chip says so, and the foot names the ones picked with the button
  const cosWhy = h => [w('costumeHelp'), h.tv?.('brgCostumeWay', {button:h.t('wnOutfit')}) || ''].filter(Boolean).join(' ');
  // ... those not in a saved outfit yet ("Save as an outfit" pressed since the last change: S.put[n].slot), for the foot, the Review and Upload
  const cosLeft = (h, n) => wayOf(h, n) === 'now' && !S.put[n].slot ? cosPicked(h, n) : [];
  const cosPicked = (h, n) => S.look[n].wear.filter(([id])=>C(h, n)?.map.get(id)?.v.allow).map(([id])=>full(about(h, n, id)));
  // how the look of n stands with the changes: {kind: 'wait' | 'bad' | 'none' | 'ok' | 'part', text}
  function stand(h, n) {
    if (S.trouble[n]) return {kind:'bad', text:S.trouble[n]};
    if (S.due[n] || S.run) return {kind:'wait', text:w('stWait')};
    const cos = cosLeft(h, n);
    if (!plan(h, n).length && !cos.length) return {kind:'none', text:w('stIdle')};
    if (wayOf(h, n) === 'outfit' && outfitOf(h, n).kits.length) return {kind:'part', text:w('stOnly', {button:h.t('wnOutfit')})};
    // (2026-12-23, seen live: after "Save as an outfit" the foot still said "not this: Jeans": what the saved outfit holds is in the changes)
    const inOutfit = S.put[n].slot ? new Set(outfitOf(h, n).kits.map(k=>full(about(h, n, k[0])))) : null, X = wants(h, n);
    const left = [...X.left.filter(x=>!cos.includes(x) && !inOutfit?.has(x)), ...(X.same || []), ...hairLeft(h, n)];      // (same: another piece picked later sits at its place)
    if (cos.length) return {kind:'part', text:[h.tv('brgCostumeLeft', {list:names(cos), button:h.t('wnOutfit')}), left.length ? w('stPart', {list:names(left)}) : ''].filter(Boolean).join(' ')};
    return left.length ? {kind:'part', text:w('stPart', {list:names(left)})} : {kind:'ok', text:w('stOk')};
  }

  // ---- "Put in my save": each part to its own writer ---------------------------------------------------------------------------
  // quiet: after a pick, without a word when it went well (hand). Else with the words of what went in (a person, a hair or an NPC's clothes put on
  // from another page, "Leave it out and try again"), and the engine looks at the whole edit at once (the Review does that for the quiet ones)
  async function put(h, {n = S.n, quiet = false} = {}) {
    const sel = h.selected(), P = S.put[n], done = [], other = () => h.selected() !== sel || S.put[n] !== P;
    const say = (kind, text, more = {}) => {
      if (S.put[n] !== P) return;                              // another save, or everything undone, meanwhile: nothing of this one counts
      P.snap = held(h, n); S.busy = false; S.trouble[n] = kind === 'bad' ? text : '';
      if (!quiet) { S.msg = {n, kind, text, ...more}; if (onPage(h)) paint(h); }
    };
    if (h.blocked()) { S.due[n] = quiet; return quiet ? undefined : say('bad', w('wait')); }      // (a quiet one waits for its turn: again)
    if (!quiet) { S.stop = null; S.busy = true; S.msg = null; paint(h); }
    await ready(h, n);
    if (other()) return say('bad', w('wait'));
    if (h.blocked()) { S.due[n] = quiet; return quiet ? undefined : say('bad', w('wait')); }
    const look = JSON.parse(JSON.stringify(S.look[n])), b = barber(h), way = wayOf(h, n), W = wants(h, n), T = tried(h, n), theirs = isDressed(h, n);
    if (!quiet && !plan(h, n).length) return say('bad', W.left.length ? h.tv('wnLeftOut', {list:names(W.left)}) : w('nothing'));
    if (W.want && W.want.on.length > LWR().MOST) return say('bad', h.t('pcWhy_too_many'));
    const ch = h.ch?.(), tap = id => ch.click('chPick', {dataset:{who:String(n), look:id}});
    const npc = look.face === 'npc' ? cleanNpc(look.npc) : null;   // 2.1.3 an NPC from IDs: Characters' own pick of it (ch.npc)
    if (look.face && (!ch || (npc ? typeof ch.npc !== 'function' : !lookOf(h, n, look.face)))) return say('bad', w('faceNo'));
    // 1. a face, alien or monster: Characters' own pick (a click on its card) and its clothes switch; ours goes when the draft has none. Nothing
    // is clicked again for a pick that has nothing to do with it (P.fk; each click there draws the page)
    let bad = ''; const fk = JSON.stringify([look.face, !!look.dressed, T, theirs, npc, look.take || null]), again = !quiet || P.fk !== fk || (!!look.face && ch.pick(n) !== look.face);
    if (npc && again) {
      // (2.1.17, review of 69080f3: none of its clothes can show, as the IDs' reading says: no clothes, so Characters says so too)
      // (2.2.0: with Wear it now the NPC goes on without them, and step 5 puts them on: their own pieces and the closest ones)
      if (!ch.npc(n, {...npc, name:npc.name || nw(h, 'npcDefault'), dressed:theirs && !T})) bad = w('faceNo');
      else { P.look = 'npc'; done.push(nw(h, 'putNpc', {name:npc.name || nw(h, 'npcDefault')}) + (theirs && npc.outfit.length ? ` (${w('putDress')})` : '')); }
    } else if (look.face && !npc && again) {
      if (ch.pick(n) === 'npc') ch.npc(n, null);
      // 2.1.11 its switches first, as the draft has them (so a look the save has in other clothes can still be picked): a body of its
      // own is Characters' "show its own body"; other clothes its "With their clothes", with "Also clothes nobody has tried" for those
      const l = lookOf(h, n, look.face), sw = (k, on) => { try { ch.toggled({dataset:{[k]:String(n)}, checked:!!on}); } catch { /* the switch stays as it is */ } };
      if (l?.ownBody) sw('chBare', look.dressed);
      else if (l?.clothes) { const on = look.dressed && !T; if (on && l.try) sw('chTry', true); sw('chClothes', on); }   // (2.2.0: T: step 5 dresses it)
      if (ch.pick(n) !== look.face) tap(look.face);
      if (ch.pick(n) !== look.face) { if (h.lookNow?.(n) !== look.face) bad = w('faceNo'); }      // (2026-12-23: the save has it on already, in these clothes: nothing to do)
      else {
        P.look = look.face;
        ticks(h, n, look);                                    // 2026-12-23 Take from this NPC: the parts a pasted code brings, only the face (Faces), or all of the person again
        done.push(w('putFace', {name:l?.name || look.face}) + (theirs && l?.clothes ? ` (${w('putDress')})` : ''));
      }
    } else if (!look.face && ch && P.look && ch.pick(n) === P.look) { if (P.look === 'npc') ch.npc(n, null); else tap(P.look); P.look = ''; }
    P.fk = bad ? '' : fk;
    // 2026-12-23 the own character in place of whoever the save has on (own: the x on their name, or Character Swap's way back): it stays so when somebody
    // tried after it is taken off again, until Undo or Clear
    if (!bad && !look.face && ch) { const on = ch.pick(n) === 'own'; if (on !== !!look.own && (on ? P.own : ch.back?.(n)?.can)) { tap('own'); P.own = ch.pick(n) === 'own'; } }
    // 2026-12-23 MATCH BODY TO FACE: the switch goes with the face (Characters' own: ch.skinSet), also for the face that is on now
    if (!bad && ch?.skinSet && (ch.skinWant(n) ?? null) !== (look.skin ?? null)) { ch.skinSet(n, look.skin ?? null); if (ch.skin(n)?.on) done.push(npSay(h, 'csSkinMatch')); }
    // 2. the barber's hair (only the kinds this page set: a pick of the Hair editor stays) and the parts of others; 2.2.0: over another
    // face too (Prepare writes the look first), not over a whole character. "Worn already" counts for the look of the save alone
    if (!wholeOf(h, n)) {
      P.hair ||= {}; let k = 0; const over = !!look.face || !!ch?.pick(n), left = new Set(hairLeft(h, n));
      const lpHair = new Set(HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').map(([slot])=>slot));
      if (look.hair.before === true) {        // 2026-12-23 HOOK (ATONCE): alone: the page's other hair picks of this character go
        for (const [, kind, tone] of HAIR_PARTS) for (const kk of [kind, tone]) if (kk && h.hair(n)?.has(kk)) h.hairSet(n, kk, null);
        if (h.hair(n)?.get('before') !== true) { h.hairSet(n, 'before', true); k++; }
        P.hair = {before:true};
      } else if (P.hair.before && h.hair(n)?.get('before') === true) { h.hairSet(n, 'before', null); delete P.hair.before; }
      if (b?.data && look.hair.before !== true) for (const [slot, kind, tone] of HAIR_PARTS) {
        for (const [kk, id] of [[kind, look.hair[slot]?.src === 'bb' && !left.has(w('s_' + slot)) ? look.hair[slot].id : ''], [tone, tone && !lpHair.has(slot) ? look.hair[tone] || '' : '']]) {
          if (!kk) continue;
          if (id) { const now = over ? '' : bbNow(b, n, kk); h.hairSet(n, kk, id === now ? null : id); P.hair[kk] = id; if (id !== now) k++; }
          else if (P.hair[kk] && h.hair(n)?.get(kk) === P.hair[kk]) { h.hairSet(n, kk, null); delete P.hair[kk]; }
        }
      }
      if (k) done.push(hairNamed(h, n));
      const LP = h.lp?.();
      if (LP?.set) {
        const want = [...HAIR_PARTS.filter(([slot])=>look.hair[slot]?.src === 'lp').map(([slot])=>look.hair[slot].id), ...look.sets.tattoos, ...look.sets.skin, ...(look.sets.nails || [])];
        if (want.length) { const r = await LP.ensure(h.lpHost()); if (other()) return say('bad', w('wait')); if (!r?.data) bad = bad || w('partsNo'); }
        let j = 0;
        for (const id of P.parts || []) if (!want.includes(id)) LP.set(n, id, false);
        for (const id of want) if (LP.set(n, id, true, 'its')) j++;
        P.parts = want.slice();
        // 2026-12-23 (COSFIG) worn long nails a polish pick took off: in the draft (l.nailsOff), so one Undo puts them on again
        // ... and the parts of others the x of a box took off (l.partsOff)
        const offs = partsGone(h, n, look);
        if (offs.length && !want.length) { await LP.ensure(h.lpHost()); if (other()) return say('bad', w('wait')); }
        for (const id of P.nailsOff || []) if (!offs.includes(id)) LP.off?.(n, id, false);
        for (const id of offs) LP.off?.(n, id, true);
        P.nailsOff = offs;
        if (j) done.push(w('putPartsL', {list:names(partNames(h, n, look))}));
        h.synced?.();
      }
    } else {      // what this page set before for another face goes with it
      for (const [kk, id] of Object.entries(P.hair || {})) if (h.hair(n)?.get(kk) === id) h.hairSet(n, kk, null);
      for (const id of P.parts || []) h.lp?.()?.set?.(n, id, false);
      P.hair = {}; P.parts = [];
    }
    // 3. the tattoos, on the look worn after this: the Tattoo editor's own picks stay, only what this page set before goes
    const ink = tatPicks(h, n);
    if (window.BodyTattoos?.ready(h) && (ink.add.length || ink.off.length || P.ink)) {
      const was = P.ink || {add:[], off:[]}, snap = h.tatSnap(n), other = {add:'off', off:'add'};
      const next = way => [...new Set([...snap[way].filter(id=>!was[way].includes(id) && !ink[other[way]].includes(id)), ...ink[way]])];
      const ours = way => ink[way].filter(id=>was[way].includes(id) || !snap[way].includes(id));
      P.ink = {add:ours('add'), off:ours('off')};
      h.tatAll(n, {add:next('add'), off:next('off')});
      if (ink.add.length + ink.off.length) done.push(w('putTatL', {list:names(tatNames(h, n, ink))}));
    }
    // 4. 2026-12-22 the eyes (parts of others) and the shops' cosmetics (Trial)
    { const r = await morePut(h, n, look, P); if (other()) return say('bad', w('wait')); done.push(...r.done); bad = bad || r.bad; }
    // 5. 2.2.0 Wear it now (Trial): what goes on and what comes off, in one step (ui/look-wear.js, engine/wear_now.py), after the look. The
    // engine then looks at the whole edit and writes nothing; a refusal names the piece, and the clothes asked for before come back
    let late = '';
    if (!bad && (W.want || (P.now && way === 'now')) && typeof h.wearNow === 'function') {
      const was = h.wearNow(n, W.want); P.now = !!W.want;
      if (W.want && !quiet) {
        try { late = h.late?.(await h.check?.()) || ''; }
        catch (e) {
          if (other()) return say('bad', w('wait'));
          const x = h.refusal?.(e) || null, mine = x && x.kind === 'wearnow' && (x.who === undefined || x.who === null || x.who === n || x.who === WHO_KEY[n]);
          if (mine) {
            h.wearNow(n, was); P.now = !!was;
            const id = String(x.piece || '').toLowerCase(), known = HEX8.test(id) && (look.wear.some(k=>k[0] === id) || W.want.on.some(k=>k[0] === id));
            S.stop = known ? {n, id} : null;
            return say('bad', [known ? h.tv('wnNo', {name:full(about(h, n, id)), why:x.text}) : x.text, done.length ? w('ok', {list:done.join(', '), button:h.t('generate')}) : ''].filter(Boolean).join(' '),
              known ? {act:[['lkb-without', 'lkbWithout', h.t('wnTryWithout')]]} : {});
          }
          return say('bad', x ? `${h.t('wnSeeReview')} ${x.text || ''}`.trim() : h.errorText?.(e) || String(e?.detail || e?.code || e), x ? {act:[['lkb-review', 'lkbReview', h.t('barReview')]]} : {});
        }
        if (other()) return say('bad', w('wait'));
        done.push(...wearPlan(h, W.want));
      }
    }
    if (quiet || !done.length) return say(bad ? 'bad' : 'ok', bad || w('same'));
    say(bad ? 'bad' : 'ok', [bad, w('ok', {list:done.join(', '), button:h.t('generate')}), W.want ? `${h.t('wnTwice')} ${h.t('wnAuto')}` : '',
      W.left.length ? h.tv('wnLeftOut', {list:names(W.left)}) : '', W.same?.length ? w('putSame', {list:W.same.join(', ')}) : ''].filter(Boolean).join(' '), {late});
    h.render();
  }
  // "Save as an outfit", beside the changes above: everything worn then goes into a free outfit place (the same one again while nothing here
  // changed), checked by the Outfit editor's own check, put there by the Outfits page's rules for a place
  // (2026-12-23: every pick goes on right away since there is one studio: what a saved outfit can't hold is worn all the same, unless it can't go in at all)
  const notHeld = (h, n, left) => { const no = wayOf(h, n) === 'now' ? wants(h, n).left : left, on = left.filter(x=>!no.includes(x)), out = left.filter(x=>no.includes(x));
    return [on.length ? h.tv('wnNotInOutfitNow', {list:names(on)}) : '', out.length ? h.tv('wnNotInOutfit', {list:names(out)}) : '']; };
  async function saveOutfit(h) {
    const n = S.n, sel = h.selected(); if (h.blocked() || S.busy) return;
    await settle(h);
    const P = S.put[n], other = () => h.selected() !== sel || S.put[n] !== P;
    const say = (kind, text) => { if (S.put[n] !== P) return; S.busy = false; S.msg = {n, kind, text}; if (onPage(h)) paint(h); h.bar?.(); };
    S.busy = true; S.msg = null; S.stop = null; paint(h);
    await ready(h, n);
    if (other() || h.blocked()) return say('bad', w('wait'));
    const O = outfitOf(h, n), one = oneEach(h, n, O.kits), kits = one.kits;            // 2.1.4: one piece a wardrobe place goes to the save (the last picked)
    if (!kits.length) return say('bad', O.left.length ? h.tv('wnNotInOutfit', {list:names(O.left)}) : w('nothing'));
    await h.oeLoad();
    const a = h.oeState(), c = a?.data?.characters?.[n];
    if (other() || !a || a.loading || a.for !== sel) return say('bad', w('wait'));   // the list is still read (another page asked first)
    if (a.error || !c || c.problem) return say('bad', w('oeNo', {who:w(WHO_KEY[n])}));
    const list = c.slots || [], worn = c.current?.slot, allow = O.allow;
    const next = {kits:kits.map(k=>[String(k[0]), String(k[1])]), label:GENERIC, ...(allow ? {allow:true} : {})};
    let s = P.slot && h.oedit[n].has(P.slot) ? list.find(x=>x.slot === P.slot) : null;   // a second time: the same place again
    if (!s) {
      const at = await h.freePlace(n);
      if (other()) return say('bad', w('wait'));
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
    if (other() || h.blocked()) return say('bad', w('wait'));
    if (probs.length) return say('bad', w('checkNo', {why:[...new Set(probs.map(x=>{ const t = h.t('ostWhy_' + x); return t && t !== 'ostWhy_' + x ? fill(t, {who:w(WHO_KEY[n]), code:x}) : x; }))].join(' ').slice(0, 300)}));
    if (h.putOutfit(n, s, next)) return say('bad', w('full', {who:w(WHO_KEY[n])}));
    P.slot = s.slot; P.k = (list.filter(x=>x.listed !== false).indexOf(s) + 1) || '?';
    say('ok', [w('ok', {list:w('putOutfit', {k:P.k}), button:h.t('generate')}), w('okWear', {k:P.k}), ...notHeld(h, n, O.left), one.off.length ? w('putSame', {list:one.off.join(', ')}) : ''].filter(Boolean).join(' '));
    h.render();
  }

  // ---- 2.2.0 from another page ------------------------------------------------------------------------------------------------------
  // Paste anything (ui/any-piece.js: use {id, state, src, name, c}, item its card) and AI Detection (ui/ai-detect.js: 'piece' {id, state,
  // name, place, can}, 'clothes' {look, who, name, kits, pieces} ({rows} of a card when no look has them), 'hair' {look, who, name, ids},
  // 'person' {look, name, only}: takePerson; these three go into the changes at once: straightIn): the Look builder opens on that side and
  // the figure wears it. 'set': a pasted outfit (takeSet). 'parts' {rows}: pasted codes that are no clothes (takeParts).
  // {ok, step: false when that changed nothing} or {ok: false, why (words)}; the same words stand in Your look
  // 2026-12-23 BRIDGE (the Character Studio: every "Wear now" of its pages ends on the one figure and in the changes at once): h.stay, a page
  // beside the figure asks: the Look builder's own view stays as it is (its search, slot, panels). 'off' {id}: that piece comes off the figure.
  // 'outfit' {list, name, tag}: a ready outfit of the Outfits page (takeOutfit); 'untag' {tag}: it comes off again
  async function take(h, side, use, item) {
    const n = side === 1 ? 1 : 0, who = w(WHO_KEY[n]), sel = h.selected(), stay = !!h.stay;
    S.h = h;
    if (h.blocked()) return {ok:false, why:w('wait')};
    stopNonstop(); pull(h);
    if (S.n !== n) { S.n = n; S.key3d = ''; S.gear = ''; bodyView(); }
    if (!stay) { S.pop = ''; S.q = ''; S.more = 0; S.gear = ''; S.filt = 'all'; }
    S.msg = null; S.fromPage = !stay && !h.shown?.();   // (BRIDGE #34: from another page, AI Detection: its line stands on top, above the figure)
    if (!h.shown?.()) { h.open?.(); h.find?.('#lkb-app')?.scrollIntoView?.({block:'start'}); }      // (from another page: the figure is in view, not the page's head)
    const me = wearData(h, n); if (me.loading) await me.wait;
    const say = (ok, text, more) => { S.msg = {n, kind:ok ? 'ok' : 'bad', text}; if (onPage(h)) paint(h); else h.render?.(); return ok ? {ok:true, ...more} : {ok:false, why:text}; };
    if (h.selected() !== sel || h.blocked()) return say(false, w('wait'));
    if (use === 'hair') return takeHair(h, n, item || {}, say);
    if (use === 'parts') return takeParts(h, n, item || {}, say, ()=>h.selected() === sel && !h.blocked());
    if (!me.d) return say(false, w('failed'));
    if (use === 'set') return takeSet(h, n, item || {}, say, ()=>h.selected() === sel && !h.blocked());
    if (use === 'person') return takePerson(h, n, item || {}, say, ()=>h.selected() === sel && !h.blocked());
    if (use === 'npc') return takeNpc(h, n, item || {}, say, ()=>h.selected() === sel && !h.blocked());
    if (use === 'outfit') return takeOutfit(h, n, item || {}, say);
    if (use === 'untag') return untag(h, n, String(item?.tag || ''));
    if (use === 'off') {
      const ids = (Array.isArray(item?.ids) ? item.ids : [item?.id]).map(x=>String(x || '').toLowerCase()).filter(x=>HEX8.test(x)); if (!ids.length) return say(false, w('nothing'));
      const moved = step(l=>{ for (const id of ids) { if (l.wear.some(k=>k[0] === id)) l.wear = l.wear.filter(k=>k[0] !== id); else if (worn(h, n).all.some(x=>x.id === id)) takeOff(h, n, l, id); } });
      if (onPage(h)) paint(h); else h.render?.();
      return {ok:true, step:moved};
    }
    if (use === 'clothes') {
      const mine = Array.isArray(item?.rows) ? item.rows : null, rows = mine || lookCard(h, n, item?.look || ''); if (rows === undefined) await S.cards.get(WHO_KEY[n] + '/' + String(item?.look || ''))?.wait;
      const got = standIns(h, n, mine || lookCard(h, n, item?.look || '') || []);
      if (!got.list.length) return say(false, h.tv('wnTookNo', {name:item?.name || '?', who}));
      return straightIn(h, n, h.tv('wnOneClothes', {name:item?.name || '?', who, button:h.t('generate')}), ()=>{ cam('full', 'auto');
        step(l=>{ l.dressed = false; l.wear = []; l.off = []; l.bare = got.only; for (const x of [...got.keep, ...got.list]) wearOn(h, n, l, x.id, x.state); l.src = item?.name ? Object.fromEntries(got.list.map(x=>[x.id, String(item.name).slice(0, 40)])) : {}; }); });   // (src: whose clothes these are, for Your look)
    }
    const x = use === 'piece' ? item : use, id = String(x?.id || '').toLowerCase();
    if (!HEX8.test(id)) return say(false, w('nothing'));
    if (!C(h, n)?.map.get(id)) { await listWait(h); if (h.selected() !== sel || h.blocked()) return say(false, w('wait')); }      // (2026-12-24: a code no shop has)
    const e = C(h, n)?.map.get(id), g = listAt(h, id, HEX8.test(x.state || '') ? x.state : '', true), name = e ? full(about(h, n, id, g?.v.state)) : x?.name || item?.name || id.toUpperCase();
    const nowOn = (nowList(h, n) || []).some(y=>y.id === id);
    if (!nowOn && (!e || !canV(e.v))) {
      const why = e?.v.why ? h.t('ostWhy_' + e.v.why) : '';
      return say(false, why && why !== 'ostWhy_' + e?.v.why ? h.tv('wnNo', {name, why:fill(why, {who, code:e.v.why})}) : h.tv('wnNoData', {name, who}));
    }
    const st = e ? wayIn(h, n, e, x.state) : (nowList(h, n) || []).find(y=>y.id === id).state;
    S.extra[n].set(id, {name:x.name || item?.name || '', slot:null, pic:''});
    const moved = step(l=>{ if (g && g.v.state === st && window.PartWear) window.PartWear.put(API, h, n, l, g.card, g.v); else wearOn(h, n, l, id, st); }), at = slots(h, n).find(s=>g && s.xp ? s.xp === g.card.key : s.tiles?.some(t=>t === e?.t));
    if (at) { if (!stay) S.slot = at.key; if (at.view) cam(at.view, 'auto'); }
    return say(true, h.tv('wnTook', {name, who}), {step:moved, name});
  }
  // One click from AI Detection (the owner, 2026-12-22: "it detect the code of the NPC and everything ... we want to put it in game ... switch
  // it with Jason, or if it's a lady" with Lucia): the whole character goes on the figure (face, hair, body, and the clothes: Characters' own
  // for the look, else the ones its card names, 929 of the 936 street people, or the closest that can go on) and into the changes at once, by
  // put()'s own ways. What was picked here before gives way; its Undo (lkbTakeBack) brings back the draft and takes this out of the
  // changes. item {look, name, only: 'face' (the clothes worn now stay on)}
  async function takePerson(h, n, item, say, still) {
    const who = w(WHO_KEY[n]), l = lookOf(h, n, item.look || ''), ch = h.ch?.();
    if (!l || !ch) return say(false, h.tv('wnTookNo', {name:l?.name || item.name || '?', who}));
    lookCard(h, n, l.id); await S.cards.get(WHO_KEY[n] + '/' + l.id)?.wait; if (!still()) return say(false, w('wait'));
    S.way = 'now';
    // 2026-12-23 Custom Build (ui/npc-windows.js): item.rows = the clothes of an NPC of the big list, piece by piece (npcCard's rows), in place of the look's own;
    // item.take = only these parts of the person (['face'], ['face', 'hair']): what is picked here stays as it is; item.name = that NPC's name
    const has = window.NpcParts?.has?.(l) || [], T0 = l.only === 'face' ? ['face'] : Array.isArray(item.take) && faceCan(l) ? item.take.filter(p=>has.includes(p)) : null, own = Array.isArray(item.rows) && item.rows.length && !l.ownBody ? item.rows : null, name = item.name || l.name;
    const some = !!T0?.length && T0.length < has.length + (l.only === 'face' ? 1 : 0) && !own, all = item.only !== 'face' && !some, dress = all && !own && !!l.clothes && (!noFit(l.fit) || wayOf(h, n) === 'now');
    const got = own ? standIns(h, n, own) : all && !l.clothes && !l.ownBody ? standIns(h, n, lookCard(h, n, l.id) || []) : null, bare = all && !dress && !l.ownBody && !got?.list.length;
    // 2026-12-22 HOOKS (AI Detection): in plain words which parts the person brings (as the tag of the face row: face and hair, the body
    // unless lookBody says face), and of their clothes how many are their own, the closest ones, and what nothing here is like (the same
    // numbers as the box "with their clothes")
    const rows = dress ? lookCard(h, n, l.id) || [] : [], T = got?.of ? got : rows.length ? (l.try ? standIns(h, n, rows) : {list:rows.map(()=>({how:'own'})), miss:[], of:rows.length}) : null;
    const parts = [['face', true], ['hair', T0?.length ? T0.includes('hair') : true], ['body', T0?.length ? T0.includes('body') : lookBody(l) !== 'face'], ['clothes', !!(dress || got?.list.length)]].filter(([, on])=>on).map(([k])=>h.t('adBr_' + k)).filter(Boolean);
    const told = [bare ? h.tv('wnOwnStay', {name, who}) : '', h.t('adBrings') && parts.length ? h.tv('adBrings', {name, list:parts.join(', ')}) : '', T?.of ? fitWords(h, T) : ''].filter(Boolean).join(' ');
    return straightIn(h, n, h.tv('wnOnePut', {name, who, button:h.t('generate')}), ()=>{
      if (some) { cam('face', 'auto'); step(d=>{ faceOn(d, l.id); d.take = T0; d.dressed = false; if (item.fav) d.pfav = {look:l.id, key:String(item.fav).slice(0, 160)}; }); return; }   // (the clothes picked here stay)
      S.slot = l.kind === 'monster' ? 'monster' : 'face'; cam('full', 'auto');
      step(d=>{ Object.assign(d, blank()); faceOn(d, l.id); d.dressed = dress; if (l.only === 'face') d.take = ['face']; if (item.fav) d.pfav = {look:l.id, key:String(item.fav).slice(0, 160)};
        if (got?.list.length) { d.bare = got.only; for (const x of [...got.keep, ...got.list]) wearOn(h, n, d, x.id, x.state); d.src = Object.fromEntries(got.list.map(x=>[x.id, String(name).slice(0, 40)])); d.srcBy = l.id; } });
    }, told);
  }
  // 2026-12-24 ONE OF THE GAME'S PEOPLE, EXACTLY (Trial; the owner: "check if everything the correct codes and stuff, same look. This is very important for the
  // people"): item {key, kind, id, name, look (ours with that head, or ''), own (that look is this very person), exact (engine/allparts.py: put, body, empty ...),
  // how}: every piece by its own code and state, the arms and legs, and nothing of Lucia's or Jason's own where that person has nothing. how: 'all'; 'face';
  // 'hair' (face and hair); 'body' (all but the clothes); 'clothes' (only them: also an outfit of the list). Of our looks only the face is taken, where the list
  // has no code of it. What was on of somebody else before stays where this one brings nothing (their hair under another face)
  async function takeNpc(h, n, item, say, still) {
    const how = item.how || 'all', who = w(WHO_KEY[n]); await listWait(h); if (!still()) return say(false, w('wait'));
    const X = npcParts(h, n, item, how), {put, name} = X;
    if (!put.length || !(X.face || X.l || how === 'all' || how === 'clothes')) return say(false, h.tv('wnTookNo', {name:name || '?', who}));
    if (how === 'clothes') return straightIn(h, n, h.tv('wnOneClothes', {name, button:h.t('generate')}), ()=>{ cam('full', 'auto'); step(d=>npcClothes(h, n, d, X)); });
    return straightIn(h, n, h.tv('wnOnePut', {name, who, button:h.t('generate')}), ()=>{
      if (how === 'all') { S.slot = 'face'; cam('full', 'auto'); } else cam('face', 'auto');
      step(d=>npcInto(h, n, d, item, how, X)); npcShape(h, n, how === 'all' || how === 'body' ? item.exact.shape : null);
    });
  }
  // the form of a person's own body (the body sliders, Body Sliders' own picks): it comes with them and goes with them; a slider moved since then stays as it is
  function npcShape(h, n, shape) {
    const B = h.ch?.()?.body, was = S.shaped?.[n], all = () => Object.fromEntries((B?.table?.() || []).map(s=>[s.id, B.kit(n, s.id) || ''])); S.shaped ||= [null, null];
    if (was && B) { const mine = Object.fromEntries(Object.entries(all()).filter(([id, k])=>k !== was.put[id])); was.undo(); if (Object.keys(mine).length) B.set(n, mine); }
    S.shaped[n] = null; if (!B || !shape && shape !== undefined) return;
    // (somebody is on in the save with their own body: the next person without one we know goes over the own look, engine/app.py _person_base: its sliders)
    const own = !Object.keys(shape || {}).length, P = own && h.ch().back?.(n)?.person; if (own && !P) return;
    const kits = own ? h.ch().ownShape?.(n) || {} : shape, was0 = B.snap(n); if (B.set(n, kits, true)) S.shaped[n] = {undo:() => { B.restore(n, was0); S.msg = null; }, put:all()};
  }
  // what of them goes on for this 'how': {put, cols (hair and brow colour), face, empty, l (our look with that head), name, has (is this place asked for), skin}
  function npcParts(h, n, item, how) {
    const E = item.exact, F = window.PartWear.PART, part = {face:F.face, hair:[...F.face, ...F.hair, ...HUE_AT]}[how];
    const skin = p => LWR().SEATS.takes.has(p) || F.face.includes(p) || BODY_HAIR.includes(p) || NAILS_AT.includes(p) || HUE_AT.includes(p), has = p => part ? part.includes(p) : how === 'all' || (how === 'clothes' ? !skin(p) : skin(p));
    const all = (E?.put || []).filter(k=>HEX8.test(k[0]) && HEX8.test(k[1]) && has(k[2])), put = all.filter(k=>!HUE_AT.includes(k[2]));
    return {put, cols:all.filter(k=>HUE_AT.includes(k[2])), face:put.find(k=>k[2] === FACE_AT)?.[0] || '', empty:(E?.empty || []).filter(has), l:lookOf(h, n, item.look || ''), name:String(item.name || '').slice(0, 80), has, skin};
  }
  // ... the draft with it (the pictures of the people window too: tools/draw_people.mjs)
  function npcInto(h, n, d, item, how, {l, name, has, put, cols, face, empty}) {
    const E = item.exact, was = how === 'all' ? null : {P:d.person, empty:(d.empty || []).filter(p=>!has(p))};
    if (how === 'all') { Object.assign(d, blank()); for (const k of ['person', 'empty', 'skinKits', 'stack', 'suit', 'kept', 'strip', 'plain']) delete d[k]; }
    else for (const k of ['person', 'empty', 'skinKits']) delete d[k];
    if (!face && l) { faceOn(d, l.id, how === 'all'); d.take = ['face']; d.dressed = false; } else if (d.face) { faceOn(d, ''); d.dressed = false; }
    const by = face || l?.id || '';
    if (by) d.person = {key:String(item.key || '').slice(0, 160), kind:String(item.kind || 'npc'), id:item.id, name, look:l?.id || '', own:!!item.own, face, how, ids:put.map(k=>k[0]), ...(cols.length ? {cols} : was?.P?.cols ? {cols:was.P.cols, ...(was.P.mine ? {mine:true} : {})} : {})};
    if (cols.length) { delete d.hair.colour; delete d.hair.beardColour; }
    if (how !== 'all') for (const k of put) { const g = listAt(h, k[0], k[1]); if (g && g.v.state === k[1]) window.PartWear.put(API, h, n, d, g.card, g.v); }      // (what was picked at these places goes)
    for (const k of put) wearOn(h, n, d, k[0], k[1], {one:true});
    if (was?.P && d.person) d.person.ids = [...new Set([...d.person.ids, ...was.P.ids.filter(id=>d.wear.some(k=>k[0] === id))])];
    { const e = [...new Set([...(was?.empty || []), ...empty])]; if (e.length) d.empty = e; }
    if (how === 'all') { d.bare = true; d.src = Object.fromEntries(put.map(k=>[k[0], name.slice(0, 40)])); }
    if ((how === 'all' || how === 'body') && E.body?.length === 2) { d.skin = null; d.skinKits = {torso:E.body[0], legs:E.body[1], tone:E.tone || '', ...(by ? {by} : {})}; }
  }
  // ... only the clothes (of a person, or an outfit of the list): what is on of the head and the body stays; two pieces of one place, worn together in the game, both stay
  function npcClothes(h, n, d, {put, name, skin}) {
    const stay = d.wear.filter(k=>skin(seat(h, n, k[0], k[1]).place)), at = put.map(k=>({id:k[0], ...seat(h, n, k[0], k[1])})), here = id => stay.some(k=>k[0] === id);
    const fit = C(h, n)?.fit || S.wear[n]?.d?.wear?.fit, two = at.some((x, i)=>at.slice(0, i).some(y=>LWR().hits(y, x, fit) || LWR().hits(x, y, fit))), stack = (d.stack || []).filter(here), suit = put.map(k=>k[0]);
    Object.assign(d, {dressed:false, off:[], bare:true, wear:stay, src:Object.fromEntries(put.map(k=>[k[0], name.slice(0, 40)]))});
    if (d.person) d.person.ids = d.person.ids.filter(here);
    for (const k of put) wearOn(h, n, d, k[0], k[1], {one:true, suit});
    if (stack.length) d.stack = stack; else delete d.stack;
    if (two) d.suit = suit; else delete d.suit;
  }
  // go() changes the draft, put() hands it to the save's changes; the words then: text, what is good to know, Review changes and Undo
  async function straightIn(h, n, text, go, more = '', tag = null) {
    const back = {n, look:JSON.stringify(S.look[n]), was:h.ch?.()?.pick(n) || ''};
    S.way = 'now'; go(); const after = JSON.stringify(S.look[n]); await hand(h, n, false);
    const M = S.msg, ok = M?.n === n && M.kind === 'ok', left = wants(h, n).left;
    if (ok) {
      S.back = back; S.put[n].tag = tag ? {...tag, after} : null;      // (BRIDGE: which ready outfit this was, and the draft right after it)
      S.msg = {...M, top:!!S.fromPage, text:[text, wayOf(h, n) === 'now' ? h.t('wnTwice') : '', more, left.length ? h.tv('wnLeftOut', {list:names(left)}) : ''].filter(Boolean).join(' '),
        act:[['lkb-review', 'lkbReview', h.t('barReview')], ['lkb-takeback', 'lkbTakeBack', h.t('wnUndo')]]};
      if (onPage(h)) paint(h);
    }
    return ok ? {ok:true} : {ok:false, why:M?.text || w('faceNo')};
  }
  // ... and its Undo: the draft of before, and the changes as they were (a pick of Character Swap that the draft can't hold comes back too:
  // the way back to the own look)
  async function takeBack(h) {
    const b = S.back, ch = h.ch?.(); S.back = null; if (!b || h.blocked()) return;
    const n = b.n; S.put[n].tag = null;
    if (S.hist[n].at(-1) === b.look) S.hist[n].pop();
    S.redo[n].push(JSON.stringify(S.look[n])); if (S.look[n].person) npcShape(h, n, null); S.look[n] = JSON.parse(b.look); S.msg = null;
    mark(n); await settle(h);
    if (ch && b.was && b.was !== 'npc' && !S.look[n].face && ch.pick(n) !== b.was) { ch.click('chPick', {dataset:{who:String(n), look:b.was}}); S.put[n].snap = held(h, n); }
    S.msg = null; h.render();
  }
  // 2026-12-23 BRIDGE: a ready outfit of the Outfits page (first-time users wore one there, and the figure beside it showed nothing). item
  // {list: [{id, state, name}], left: [names], name, tag}. It takes the place of the clothes picked here before and of a look's own (one way
  // to wear a character), covers the character or goes on over what the save has on (covers: nothing undresses anybody by itself), and goes
  // into the changes at once, with one line and its Undo (straightIn). {ok: false, old: true}: not this way (what the figure can show of it
  // would not dress the character, or the clothes can't be worn at once on this save): the Outfits page's own way then; nothing here changed. Refused by
  // the engine: the draft goes back as it was, so draft and changes stay the same
  async function takeOutfit(h, n, item, say) {
    const who = w(WHO_KEY[n]), X = C(h, n), now = new Map((nowList(h, n) || []).map(x=>[x.id, x.state])), go = [], miss = [...(item.left || [])].map(String);
    if (wayOf(h, n) !== 'now' || wholeOf(h, n)) return {ok:false, old:true, miss};
    for (const x of item.list || []) {
      const id = String(x?.id || '').toLowerCase(), e = X?.map.get(id);
      if (!HEX8.test(id)) { miss.push(String(x?.name || '?')); continue; }
      if (go.some(y=>y.id === id)) continue;
      if (e && plainV(e.v)) go.push({id, state:wayIn(h, n, e, x.state), slot:e.t.slot || null});
      // (worn now and on no shelf: it stays as it is. Live, 2026-12-23: one worn now that the shelf has as "can't be picked" was on the figure
      // but never asked for, so "only these" took it off in the save: named as left out, the figure does not wear it either)
      else if (now.has(id) && !e) go.push({id, state:now.get(id), slot:about(h, n, id).slot});
      else miss.push(String(x?.name || (e ? full(about(h, n, id)) : '') || id.toUpperCase()));
    }
    // (live, 2026-12-23: nearly every ready outfit has a piece or two nothing can show, its underwear and the like: the figure's way when
    // what goes on dresses the character, the rest named; the old way only when it would not)
    const whole = covers(n, go);
    if (!go.length || (miss.length && !whole)) return {ok:false, old:true, miss};
    const name = item.name || h.tv('apSet', {who}), ids = new Set(go.map(x=>x.id)), before = JSON.stringify(S.look[n]), P0 = S.put[n];
    const loose = whole ? (nowList(h, n) || []).filter(x=>UNDER.includes(x.slot) && !ids.has(x.id)).filter(x=>{ const a = about(h, n, x.id); return a.x && X.place(a.x.t).cat !== 'under'; }).map(x=>x.id) : [];
    const r = await straightIn(h, n, h.tv('wnOneClothes', {name, who, button:h.t('generate')}), ()=>{ cam('full', 'auto');
      step(d=>{ d.dressed = false; d.wear = []; d.off = loose; d.bare = whole; for (const x of go) wearOn(h, n, d, x.id, x.state); }); }, miss.length ? h.tv('wnLeftOut', {list:names([...new Set(miss)])}) : '', {tag:String(item.tag || ''), ids:[...ids], loose});
    if (r.ok || S.put[n] !== P0) return r;                                    // (another save meanwhile: its draft is new)
    const M = S.msg;
    if (S.hist[n].at(-1) === before) S.hist[n].pop();
    S.look[n] = JSON.parse(before); S.stop = null; mark(n); await settle(h);
    S.msg = M?.n === n ? {n, kind:'bad', text:M.text} : null; if (onPage(h)) paint(h); else h.render?.();
    return r;
  }
  // ... and off again (its press on the Outfits page once more): the draft of before when nothing changed since, else only its pieces go
  async function untag(h, n, tag) {
    const P = S.put[n], T = P?.tag; if (!T || !tag || T.tag !== tag) return {ok:false, why:w('nothing')};
    if (S.back?.n === n && JSON.stringify(S.look[n]) === T.after) { await takeBack(h); return {ok:true}; }
    P.tag = null;
    step(l=>{ l.wear = l.wear.filter(k=>!T.ids.includes(k[0])); l.bare = false; l.off = (l.off || []).filter(id=>!(T.loose || []).includes(id)); });
    if (onPage(h)) paint(h); else h.render?.();
    return {ok:true};
  }
  // what the figure of n wears (the ids), for the pages beside it (their ticks and "On now"); once a moment, it is asked for every card
  let wc = null;
  function wornIds(h, n) {
    if (!h || (n !== 0 && n !== 1)) return new Set();
    if (wc?.h === h && wc.ids[n]) return wc.ids[n];
    pull(h);                                                       // (it may bring changes of other pages into the draft first)
    if (wc?.h !== h) { wc = {h, ids:[null, null]}; const me = wc; Promise.resolve().then(()=>{ if (wc === me) wc = null; }); }
    return (wc.ids[n] = new Set(wearData(h, n).d ? worn(h, n).all.map(x=>x.id) : []));
  }
  // the clothes a character comes in, when Characters writes them with it (lookWears' all: true): their ids; null: not so, or still read
  function ownIds(h, n, id) {
    const l = lookOf(h, n, id); if (!l || l.ownBody || l.puts || !(l.whole || (l.clothes && !l.try))) return null;      // (puts: his chain is a piece like any other)
    const rows = lookCard(h, n, l.id); return rows ? new Set(rows.map(r=>r.id)) : null;
  }
  // a pasted outfit (ui/any-piece.js wearSet; the owner: "he can paste it ... he will wear everything"): {list: [{id, state, name, from (the
  // code's own piece, for a closest one)}], left: [{id, name}] what can't go on, ids: every piece of the code, look, name}. Pieces that
  // cover the character take the place of all that is worn, else they go on over it; the character comes along (look), with its own clothes
  // when the code holds them all, or with its own body (nothing of the own clothes over it) when there is not enough to cover one
  // 2026-12-24 a code of somebody of the big list, whole (all their clothes, and their look or their face): that very person goes on, with their hair, hair colour, arms and
  // legs; the code itself stays as it always was, an older Astra XO reads it too. null: nobody, or something was changed
  async function personOf(h, n, item, l) {
    const D = window.NpcData, ids = item.codes?.length ? [...new Set(item.codes)] : [...(item.list || []), ...(item.left || [])].map(x=>String(x?.from || x?.id || '').toLowerCase()).filter(x=>HEX8.test(x)); if (!D?.find || ids.length < 2 || item.npc || (item.parts || []).length || (item.without || []).length) return null;
    if (!l && !(item.list || []).some(x=>seat(h, n, String(x?.id || '').toLowerCase(), x.state).place === FACE_AT)) return null;
    try {
      const has = new Set([...ids, ...(item.ids || []), ...(item.list || []).map(x=>String(x?.id || '').toLowerCase())]), P = D.people(h)?.people || [], f = await D.find(h, ids);
      for (const id of f.npc) {
        const p = P.find(x=>x.id === id); if (!p || p.who !== n || (l && lookOf(h, n, p.look)?.id !== l.id)) continue;
        const pk = await D.pick(h, 'npc', id); if (pk?.exact?.put?.length && pk.clothes?.length && pk.clothes.every(k=>has.has(k[0]))) return {key:'npc:n' + id, kind:'npc', id, name:item.name || pk.name, look:pk.look, own:!!(p.flags & 8), exact:pk.exact, how:'all'};
      }
    } catch { /* put on piece by piece then */ }
    return null;
  }
  async function takeSet(h, n, item, say, still) {
    const who = w(WHO_KEY[n]), l = lookOf(h, n, item.look || '');
    { const P = await personOf(h, n, item, l); if (!still()) return say(false, w('wait')); if (P) { const r = await takeNpc(h, n, P, say, still); return r?.ok ? {...r, person:P.name} : r; } }
    if (l) { lookCard(h, n, l.id); await S.cards.get(WHO_KEY[n] + '/' + l.id)?.wait; if (!still()) return say(false, w('wait')); }
    if ((item.list || []).some(x=>!C(h, n)?.map.get(String(x?.id || '').toLowerCase()))) { await listWait(h); if (!still()) return say(false, w('wait')); }     // (2026-12-24)
    const X = C(h, n), on = nowList(h, n) || [], now = new Map(on.map(x=>[x.id, x.state])), ids = new Set(item.ids || []), go = [], miss = [], costume = [];
    const own = l ? ownIds(h, n, l.id) : null, with_ = !!own?.size && [...own].every(k=>ids.has(k)), theirs = x => with_ && own.has(x.from || x.id);
    for (const x of item.list || []) {
      const id = String(x?.id || '').toLowerCase(), e = X?.map.get(id);
      if (!HEX8.test(id) || theirs(x) || go.some(y=>y.id === id)) continue;
      if (e && canV(e.v)) { const st = wayIn(h, n, e, x.state); go.push({id, state:st, slot:e.t.slot || null, ...seatOf(seat(h, n, id, st))}); if (costumeV(e.v)) costume.push(x.name || full(about(h, n, id)) || id.toUpperCase()); }   // (2026-12-23: the Costume pieces chip no longer turns on by itself: offerV shows a picked one; SHARE: a costume piece is counted apart)
      // (BRIDGE 2026-12-23, as in takeOutfit: one worn now that the shelf has as "can't be picked" would be on the figure, never asked for)
      else if (now.has(id) && !e) go.push({id, state:now.get(id), slot:about(h, n, id).slot});
      else miss.push(x.name || (e ? full(about(h, n, id)) : '') || id.toUpperCase());
    }
    // 2026-12-23 SHARE (S2: a shared Tactical gilet came back without a word): what the paste box can't put on by itself, but the studio's own
    // shelf has (a costume piece), goes on as that tile; a costume piece is named with the way it goes in ("Save as an outfit")
    for (const x of item.left || []) { if (theirs(x)) continue; const id = String(x.id || '').toLowerCase(), e = HEX8.test(id) ? X?.map.get(id) : null;
      if (e && canV(e.v) && !go.some(y=>y.id === id)) { go.push({id, state:wayIn(h, n, e, HEX8.test(String(x.state || '')) ? x.state : BASE), slot:e.t.slot || null}); if (costumeV(e.v)) { costume.push(x.name || e.t.name || id.toUpperCase()); } }
      else miss.push(x.name || String(x.id || '').toUpperCase()); }
    go.sort((a, b)=>(b.full || b.place === LWR()?.WHOLE ? 1 : 0) - (a.full || a.place === LWR()?.WHOLE ? 1 : 0));      // (2026-12-24: a whole body first, then what goes over it)
    const parts = (item.parts || []).slice(0, 160), ink = parts.filter(x=>x.how !== 'body'), bars = parts.filter(x=>x.how === 'body'); let k = 0, undo;
    const npc = !l && item.npc ? cleanNpc({...item.npc, name:item.name || ''}) : null;   // 2026-12-23 an NPC from IDs in a whole look (XO2)
    if (ink.length) { await partsReady(h, ink); if (!still()) return say(false, w('wait')); }
    const only = !l && go.length + parts.length === 1 ? (go.length ? about(h, n, go[0].id).name : AT.partName(h, n, parts[0])) : '';      // (one thing is no outfit: its own name)
    // (2026-12-23: a code with a whole person in it: "Mandy is on Lucia now.", no longer "Outfit for Lucia is on Lucia now.")
    const name = item.name || only || (l && !(Array.isArray(item.without) && item.without.length) ? l.name : h.tv('apSet', {who})), lost = () => miss.length ? ' ' + h.tv('wnLeftOut', {list:names(miss)}) : '';
    if (!go.length && !l && !parts.length && !npc) return say(false, h.tv('wnTookNo', {name, who}) + lost());
    // (tights, leggings and base tops share the underwear's places, which "only the picks" leaves on: worn ones that are not in the code come off by name)
    const whole = covers(n, go), loose = whole ? on.filter(x=>UNDER.includes(x.slot) && !ids.has(x.id)).filter(x=>{ const a = about(h, n, x.id); return a.x && X.place(a.x.t).cat !== 'under'; }).map(x=>x.id) : [];
    const moved = step(d=>{
      if (npc) { faceOn(d, 'npc', true); d.npc = npc; d.dressed = !!item.npc.dressed; k++; }
      if (l) { faceOn(d, l.id, true); d.dressed = with_ || (!go.length && dressFirst(h, n, l)) || (!!l.ownBody && go.length > 0 && !whole); }
      if (item.skin === true && (l || npc)) d.skin = true;   // 2026-12-23 Match body to face, as the sender had it
      if (l && Array.isArray(item.without) && item.without.length) d.take = (window.NpcParts?.has?.(l) || []).filter(p=>!item.without.includes(p));   // Take from this NPC: handed to its ticks with the face (hand)
      else if (whole) d.dressed = false;
      if (whole || (l && go.length && d.dressed) || with_) { d.wear = []; d.off = loose; d.bare = whole; }
      for (const x of go) wearOn(h, n, d, x.id, x.state);
      for (const x of ink) if (partInto(h, n, d, x)) miss.push(AT.partName(h, n, x)); else k++;
    });
    // 2026-12-23 Take from this NPC: only the parts of the person the code brings (its 'without'), as the ticks of Character Swap would
    // 2026-12-23 (the lead's live try): with "Back to Lucia" picked in Character Swap the body can't change, and the sliders of a friend's code stayed
    // out "because the game has no drawing data": the person of the code is handed over first; else the true reason is said
    let note = '';
    if (bars.length) { if (l && h.ch?.()?.body?.why?.(n) === 'own') await hand(h, n, true); undo = bodyInto(h, n, bars); if (undo) k++; else note = bodyNo(h, n) || bars.map(x=>h.tv('wnTookNo', {name:AT.partName(h, n, x), who})).join(' '); }
    if (!go.length && !l && !k) return say(false, (note || h.tv('wnTookNo', {name, who})) + lost());
    S.slot = go.length || !l ? S.slot : 'face'; cam('full', 'auto');
    return say(true, h.tv('wnTook', {name, who}) + lost() + costume.map(c=>' ' + h.tv('lbxCostumeOnly', {name:c, button:h.t('wnOutfit')})).join('') + (note ? ' ' + note : ''), {step:moved, n:go.length - costume.length + k, costume, miss:[...miss], ...(note ? {note} : {}), ...(undo ? {undo} : {})});
  }
  // 2.2.0 a pasted code that is no clothes (the owner: "everything, all the codes have to work"; ui/any-piece.js, engine/part_code.py's rows
  // {kind, who, how, id, name, from, shape}): hair, beard, brows, lashes and their colours (how 'bb': the barber's, 'lp': another
  // character's), a tattoo ('ink'), another character's tattoos or skin details ('lp') go into the draft like a piece; positions of the
  // body sliders ('body') are Body Sliders' own picks: in the changes at once, with an undo of their own
  const BB_OF = {hair:'style', beard:'beard', brows:'brows', lashes:'lashes', colour:'colour', beardColour:'beardColour'};
  // ... the lists they are looked up in, read first
  async function partsReady(h, rows) {
    if (rows.some(x=>x.how === 'lp') && !lpData(h) && S.lpWait) await S.lpWait;
    if (rows.some(x=>x.how === 'bb') && !barber(h)?.data) await h.loadBarber?.();
    if (rows.some(x=>x.how === 'ink') && !h.tats?.()?.data) await h.loadTats?.();
    if (rows.some(x=>x.how === 'cos') && !cosData(h) && S.cosGo) await S.cosGo;   // 2026-12-23 the shop's cosmetics of a whole look (XO2)
  }
  // ... one of them into the draft d (S.look[n]): '' when it is on, else why not
  function partInto(h, n, d, x) {
    const id = String(x.id || ''), hp = HAIR_PARTS.find(y=>y[0] === x.kind), tone = HAIR_PARTS.find(y=>y[2] && y[2] === x.kind), who = w(WHO_KEY[n]), whole = wholeOf(h, n);
    const no = () => h.tv('wnTookNo', {name:AT.partName(h, n, x) || id, who});
    if (whole) return h.tv('wnWhole', {name:whole.name});
    if (x.how === 'lp') {
      const e = lpOffer(h, n, x.kind).find(y=>y.id === id); if (!e) return no();
      if (hp) { d.hair[hp[0]] = {src:'lp', id}; if (hp[2]) delete d.hair[hp[2]]; }
      else if (x.kind === 'nails') { d.sets.nails = [id]; nailsOnly(h, n, d); }   // (one set of long nails, the shop's polish comes off: as a click on it)
      else if (SET_KINDS.includes(x.kind)) { if (!d.sets[x.kind].includes(id)) d.sets[x.kind] = [...d.sets[x.kind], id]; }
      else if (x.kind === 'eyes') d.eyes = id === eyesWorn(h, n) ? '' : id;
      else return no();
      return '';
    }
    if (x.how === 'cos') {                            // 2026-12-23 (XO2): one of a kind, as a click on it (piercings: up to three)
      const r = cosOk(h, n) ? cosById(h, n, id) : null; if (!r || r.ok === false) return no();
      if (cosWorn(h, n, id)) d.cos = {on:(d.cos?.on || []).filter(y=>cosById(h, n, y)?.kind !== r.kind || r.kind === 'piercings'), off:(d.cos?.off || []).filter(y=>y !== id)};
      else if (!d.cos?.on?.includes(id)) cosClick(h, n, d, id);
      return '';
    }
    if (x.how === 'ink') {
      const y = tatList(h, n).find(z=>z.o.id === id); if (!y) return no();
      if (y.worn) d.ink.off = d.ink.off.filter(k=>k !== id); else if (!d.ink.add.includes(id)) d.ink.add = [...d.ink.add, id];
      return '';
    }
    const b = barber(h), kind = x.how === 'bb' ? BB_OF[x.kind] : '';
    if (!kind || !b?.data || bbChar(b, n)?.problem || !bbOffer(b, n, kind).some(o=>o.id === id) || !bbHas(b, n, kind)) return no();
    if (hp) { d.hair[hp[0]] = {src:'bb', id}; return ''; }
    // a colour: over a hairstyle or beard of the barber (hair of other characters has a colour of its own)
    if (d.hair[tone[0]]?.src === 'lp' || (tone[0] === 'beard' && !d.hair.beard && !bbNow(b, n, 'beard'))) return h.t('apPartTone');
    d.hair[tone[2]] = id;
    return '';
  }
  // ... positions of the body sliders (a whole body from a code takes the place of the body, single positions go into it): () => takes them
  // back, or null when the body can't change now
  function bodyInto(h, n, rows) {
    const B = h.ch?.()?.body, was = B?.snap(n), kits = Object.assign({}, ...rows.map(x=>x.shape || {}));
    return B && Object.keys(kits).length && B.set(n, kits, rows.some(x=>x.whole)) ? () => { B.restore(n, was); S.msg = null; } : null;
  }
  // ... why the body can't change now, in the words of the Body page ("Back to Lucia" is picked, or an NPC from IDs: both bring their body); '' else
  const bodyNo = (h, n) => { const B = h.ch?.()?.body; return B?.why?.(n) === 'own' ? String((B.notes?.(n) || [])[0] || '') : ''; };
  async function takeParts(h, n, item, say, still) {
    const who = w(WHO_KEY[n]), rows = (item.rows || []).slice(0, 80), ink = rows.filter(x=>x.how !== 'body'), bars = rows.filter(x=>x.how === 'body'), miss = [];
    await partsReady(h, ink); if (!still()) return say(false, w('wait'));
    const name = names(rows.map(x=>AT.partName(h, n, x)).filter(Boolean)), undo = bars.length ? bodyInto(h, n, bars) : null; let k = undo ? 1 : 0;
    if (bars.length && !undo) miss.push(bodyNo(h, n) || h.tv('wnTookNo', {name:AT.partName(h, n, bars[0]), who}));
    const moved = ink.length ? step(d=>{ for (const x of ink) { const no = partInto(h, n, d, x); if (no) miss.push(no); else k++; } }) : false;
    if (!k) return say(false, miss[0] || h.tv('wnTookNo', {name:name || '?', who}));
    const x = ink.at(-1), hp = x && HAIR_PARTS.find(y=>y[0] === x.kind || y[2] === x.kind), z = x?.how === 'ink' ? tatList(h, n).find(y=>y.o.id === x.id)?.zone || 'none' : '';
    if (x) { S.slot = hp ? hp[0] : z ? 'tt:' + z : x.kind; cam(hp ? 'face' : x.kind === 'eyes' ? 'eyes' : TAT_VIEW[z] || VIEW[x.kind] || 'full', 'auto'); }
    return say(true, [ink.length || miss.length ? h.tv('wnTook', {name, who}) : '', undo ? h.tv('apPartBody', {who, button:h.t('generate')}) : '', ...miss].filter(Boolean).join(' '),
      {step:moved, ...(undo ? {undo, text:h.tv('apPartBody', {who, button:h.t('generate')})} : {})});
  }
  // the hair of a look: the piece of other characters' hair our list has it as, else the barber's cut with the same model
  function takeHair(h, n, item, say) {
    const who = w(WHO_KEY[n]), ids = new Set((item.ids || []).map(x=>String(x).toLowerCase()));
    const go = async () => {
      const L = h.lp?.(); if (L?.ensure && !lpData(h)) await S.lpWait;
      if (wholeOf(h, n)) return say(false, h.tv('wnWhole', {name:wholeOf(h, n).name}));
      const e = lpOffer(h, n, 'hair').find(x=>(x.kits || []).length && x.kits.every(k=>ids.has(String(k).toLowerCase()))) || lpOffer(h, n, 'hair').find(x=>(x.kits || []).some(k=>ids.has(String(k).toLowerCase())));
      const o = e ? null : bbOffer(barber(h), n, 'style').find(x=>ids.has(x.id) || ids.has(x.model));
      if (!e && !o) return say(false, h.tv('wnTookNo', {name:item.name || w('s_hair'), who}));
      return straightIn(h, n, h.tv('wnOneHair', {name:item.name || (e ? lpName(e) : o.name), who, button:h.t('generate')}), ()=>{ S.slot = 'hair'; cam('face', 'auto');
        step(l=>{ l.hair.hair = e ? {src:'lp', id:e.id} : {src:'bb', id:o.id}; if (e) delete l.hair.colour; }); });
    };
    return go();
  }

  // ---- clicks and typing ----------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    if (!/^lkb[A-Z0-9]/.test(name || '')) return false;
    S.h = h;
    const n = S.n, d = el?.dataset || {}, redraw = () => paint(h), blocked = h.blocked();
    if (name !== 'lkbNonstop') stopNonstop();
    if (!/^lkb(?:Cam|CamLock|Spin|Photo|Fold|More|NoFig|Fav|Lock|Tones|Filt|Slot|3d)$/.test(name)) h.tipClose?.();   // 2.2.0 another step: the tip of a pasted code is done (its Undo is for its own steps)
    switch (name) {
      case 'lkbWho': { const k = Number(d.who) === 1 ? 1 : 0; if (k !== S.n) { S.n = k; bodyView(); S.more = 0; S.msg = null; S.key3d = ''; S.gear = S.box = ''; S.sub = ''; S.costume = false; S.qIn = ''; } redraw(); return true; }
      // 2026-12-22 a kind of the slot as a filter; a slot the search found; the Body Sliders
      case 'lkbSub': S.sub = String(d.sub || ''); S.more = 0; redraw(); return true;
      case 'lkbJump': { const s = slots(h, n).find(x=>x.key === String(d.slot || '')); if (!s) return true; S.slot = s.key; S.more = 0; S.sub = ''; if (S.filt === 'fav' || S.filt === 'lp') S.filt = 'all';
        if (S.q.trim()) S.qIn = S.qIn === s.key ? '' : s.key; else S.q = '';   // 2026-12-23 (#15): the words stay, only that slot's hits
        folds()[s.sec] = true; keepFolds(); if (s.view) cam(s.view); redraw(); h.find('#lkb-shelf')?.scrollTo?.({top:0}); return true; }
      case 'lkbBody': S.gear = ''; openBody(h, n); return true;
      // 2.2.0 the boxes by the figure: a click opens one (its pieces, Take off, Put back on), the plus opens the shelf's section for it
      // (a box opens with the keyboard in its paste field: "he will just click on the shirt and paste it"; not on a touch screen, where a
      // keyboard would cover the figure). An empty box opens its section and stays open too
      case 'lkbGear': { const g = String(d.g || ''), was = S.gear; S.gear = was === g ? '' : g; if (S.gear) h.tipClose?.(); redraw(); if (S.gear) toField(h); else h.find('#lkg-b-' + g)?.focus?.({preventScroll:true}); return true; }
      // 2026-12-23 (the owner: no pop-up on every click): a box opens its shelf (Pick another in the card too), its ring says which; Ctrl+V then puts
      // a friend's code there (at.boxNow). Only a box without a shelf opens its card
      case 'lkbGearGo': case 'lkbGearAdd': { const g = String(d.g || ''); S.gear = '';
        const s = boxPlace(h, n, g) || gearAny(h, n, slots(h, n))[g];   // 2026-12-24 Custom Build: the place of the piece worn there first
        // (pressed in the first second, the shelves still being read: the ring at once, the shelf as soon as it is here, unless another one was opened)
        if (!s && S.wear[n]?.loading) { S.box = g; S.boxAt = S.slot; redraw(); void S.wear[n].wait?.then(()=>{ if (S.n === n && S.box === g && S.boxAt === S.slot && !S.gear && onPage(h)) action('lkbGearGo', {dataset:{g}}, h); }); return true; }
        if (!s) { S.gear = name === 'lkbGearGo' ? g : ''; redraw(); if (S.gear) toField(h); return true; }
        if (s.costume) S.costume = true; S.slot = s.key; S.box = g; S.boxAt = s.key; S.q = ''; S.more = 0; S.sub = ''; if (S.filt === 'fav' || S.filt === 'lp') S.filt = 'all'; folds()[s.sec] = true; keepFolds(); window.NpcPlaces?.openGroup?.(s.sec); if (s.view) cam(s.view);
        redraw(); toShelf(h); return true; }
      // 2026-12-23 BOXES: the x of a box with several pieces: all that can come off here, each its own way, as one step with one Undo
      case 'lkbGearOff': { const g = String(d.g || ''), was = JSON.stringify(S.look[n]), hist = [...S.hist[n]];
        { const R = rawList(h, n).filter(r=>r.box === g).map(r=>r.id); if (R.length) step(l=>{ l.raw = (l.raw || []).filter(r=>!R.includes(r[0])); }); }   // 2026-12-24 raw pieces of this box
        const at = x=>{ const a = about(h, n, x.id); return boxOf(h, n, {...a, slot:x.slot || a.slot}); }, off = [...worn(h, n).all.filter(x=>at(x) === g).map(x=>['lkbTakeOff', {id:x.id}]),
          ...partItems(h, n).filter(p=>p.box === g && !p.keep && p.take).map(p=>[p.take[0], Object.fromEntries([...String(p.take[1] || '').matchAll(/data-([a-z]+)="([^"]*)"/g)].map(m=>[m[1], m[2]]))])];
        for (const [act, ds] of off) action(act, {dataset:ds}, h);
        if (JSON.stringify(S.look[n]) !== was) { S.hist[n] = [...hist, was].slice(-HIST); S.redo[n] = []; }
        redraw(); return true; }
      case 'lkbCamLock': S.camLock = !camLocked(); if (S.camLock) stopSpin(); redraw(); return true;
      case 'lkbNoFig': S.noFigOpen = S.noFigOpen === WHO_KEY[n] ? '' : WHO_KEY[n]; redraw(); foldIs(h, 'lkb-nofig', !!S.noFigOpen); return true;
      case 'lkbCopyOne': void copyOne(h, n, String(d.id || '')); return true;
      case 'lkbCopyId': void copyId(h, String(d.id || '')); return true;
      case 'lkbOthers': { const k = WHO_KEY[n] + String(d.key || ''); S.othersOpen = S.othersOpen === k ? '' : k; redraw(); foldIs(h, 'lkb-others', !!S.othersOpen); return true; }
      case 'lkbUnseenQ': { const k = String(d.key || ''); S.unseenOpen = S.unseenOpen === k ? '' : k; redraw(); foldIs(h, 'lkb-unseenq', !!S.unseenOpen); return true; }
      case 'lkbUnseen': { const k = WHO_KEY[n] + String(d.key || ''); S.unseenOpen = S.unseenOpen === k ? '' : k; if (S.unseenOpen) void unseenLoad(h, n); redraw(); foldIs(h, 'lkb-unseen', !!S.unseenOpen); return true; }
      case 'lkbShare': { const go = () => { const v = shareSpec(h, n);   // 2026-12-23 (#42): never silent: what the share window can't take (no piece with its code, no look) says so
        const can = v && window.XOCodes && ((v.pieces || []).some(p=>HEX8.test(String(p?.id || '')) && HEX8.test(String(p?.state || ''))) || v.look?.id || v.parts?.length || v.npc);
        if (can) { h.share?.(v, el); carryKeep(h, v); } else h.toast?.(h.tv('wnShareNone', {who:w(WHO_KEY[n])}), 'error'); };
        // 2026-12-23 the whole look: the lists of hair, parts, tattoos and shop items are read first, so nothing is left out because it was not here yet
        const all = [{how:'lp'}, {how:'bb'}, {how:'ink'}, {how:'cos'}]; tatList(h, n); cosData(h); lpData(h); barber(h);
        if (!h.MOCK && (!lpData(h) && S.lpWait || !barber(h)?.data || (window.BodyTattoos && h.tats && !h.tats()?.data) || (!cosData(h) && S.cosGo))) void partsReady(h, all).then(go, go); else go();
        return true; }
      case 'lkbReview': S.pop = ''; redraw(); if (!S.run && !S.due.some(Boolean)) h.review?.(); else void settle(h).then(()=>h.review?.()); return true;   // (what waits goes in first)
      case 'lkbGood': S.good = !S.good; redraw(); return true;
      case 'lkbSlot': { S.slot = String(d.slot || ''); S.q = ''; if (window.NpcPlaces?._state) window.NpcPlaces._state.rail = false; S.more = 0; S.sub = ''; if (S.filt === 'fav' || S.filt === 'lp') S.filt = 'all'; const s = slots(h, n).find(x=>x.key === S.slot); if (s?.view) cam(s.view); redraw(); return true; }
      case 'lkbFilt': { const f = ['all', 'fav', 'fig', 'own', 'lp'].includes(d.filt) ? d.filt : 'all'; if ((f === 'lp') !== (S.filt === 'lp')) S.sub = ''; S.filt = f; S.more = 0; if (f === 'all') { S.costume = false; window.NpcPlaces?.showAll?.(); } redraw(); return true; }   // (2026-12-24: All is all: the filters of the other chips go off with it)
      case 'lkbTones': S.tones = !(S.tones ?? HAIR_PARTS.some(([k])=>k === S.slot)); return redraw(), true;
      case 'lkbFold': { const sec = String(d.sec || ''); if (!SECTIONS.includes(sec)) return true;   // 2.1.11 a section of the rail opens or closes
        const open = el?.getAttribute?.('aria-expanded') !== 'true';
        if (open && SEC_VIEW[sec] && SEC_VIEW[sec] !== S.cam && use3d(h)) cam(SEC_VIEW[sec]);   // 2026-12-22 the camera turns to that part of the figure
        if (S.q.trim()) S.foldQ.m[sec] = open; else { folds()[sec] = open; keepFolds(); }
        redraw(); return true; }
      case 'lkbCostume': { S.costume = !cosApplies(h, n, slots(h, n).find(x=>x.key === S.slot));   // (2026-12-23: on a shelf without them it goes to the first that has some)
        S.more = 0; if (!S.costume && S.slot.startsWith('n:')) S.slot = 'hair';
        // (on: the open slot has none: the first slot that has them opens)
        if (S.costume && !S.q.trim()) { const all = slots(h, n), cur = all.find(x=>x.key === S.slot); if (!cur || !cards(h, n, cur).some(cosCard)) { const to = all.find(x=>x.tiles && cards(h, n, x).some(cosCard)); if (to) { S.slot = to.key; S.sub = ''; folds()[to.sec] = true; keepFolds(); } } }
        redraw(); return true; }
      // 2026-12-24 the open section's own search: empty it; the same words in every section; a code that belongs elsewhere goes on
      case 'lkbInClear': S.inq = ''; S.more = 0; redraw(); h.find('#lkb-in')?.focus?.({preventScroll:true}); return true;
      case 'lkbInAll': { const t = String(S.inq || '').trim(); S.inq = ''; if (window.Studio?.search?.(t)) return true; S.q = t.slice(0, 60); S.more = 0; redraw(); return true; }
      case 'lkbInPut': { const t = String(S.inq || '').trim(); if (t) h.tipPaste?.(t); return true; }
      case 'lkbMore': S.more += window.NpcPlaces?.step?.() || SHOW * 2; redraw(); return true;
      case 'lkbFav': { const k = String(d.key || ''); if (k && !/^\w+:$/.test(k)) { const f = favs(); if (f.has(k)) f.delete(k); else f.add(k); keepFavs(); } redraw(); return true; }
      case 'lkbLock': { const k = String(d.key || ''); if (k) { if (S.locks[n].has(k)) S.locks[n].delete(k); else S.locks[n].add(k); } redraw(); return true; }
      case 'lkb3d': window.Stage3D?.setEnabled?.(true); S.failed3d = false; h.render(); return true;
      case 'lkbCam': if (CAMS.includes(d.cam) && !(d.by === 'page' && camLocked())) { S.fresh = false; cam(d.cam, 'user'); } redraw(); return true;   // (by: the studio's own move for a category or box; Lock view keeps it still)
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
        const yes = () => { S.ids.anyway = {...(S.ids.anyway || {}), [id]:part}; void idsRead(h); };   // 2026-12-23 HOOK (APPTEXT #41): the page's own window
        if (window.AskBox) window.AskBox.ask({text:nw(h, 'anyWarn')}, yes); else if (window.confirm(nw(h, 'anyWarn'))) yes();
        return true; }
      case 'lkbNpcCode': { const x = npcs().find(y=>String(y.at) === String(d.at)); if (!x) return true; S.npcShow = x.at;
        try { void navigator.clipboard?.writeText?.(npcMake(x.who, x.npc, x.dressed))?.catch?.(()=>{}); } catch { /* the box shows it */ }
        S.npcMsg = {n, kind:'ok', text:nw(h, 'npcCopied')}; redraw(); return true; }
      case 'lkbNpcDel': S.npcs = npcs().filter(y=>String(y.at) !== String(d.at)); store.set(NPC_KEY, S.npcs); S.npcMsg = null; redraw(); return true;
      case 'lkbNpcAdd': { const r = npcRead(S.npcCode);
        if (r.error) S.npcMsg = {n, kind:'bad', text:nw(h, r.error === 'typo' ? 'npcCodeTypo' : 'npcCodeBad')};
        else { npcKeep(r.who, r.npc, r.dressed); S.npcCode = ''; S.npcMsg = {n, kind:'ok', text:nw(h, 'npcAdded') + (r.who !== n ? ' ' + nw(h, 'npcFor', {who:w(WHO_KEY[r.who])}) : '')}; }
        redraw(); return true; }
      case 'lkbHelp': S.pop = 'help'; redraw(); return true;
      case 'lkbClose': S.pop = ''; redraw(); return true;
      case 'lkbKeptNo': store.set(KEPT, null); S.kept = null; redraw(); return true;
      case 'lkbCarryNo': store.set(CARRY, null); redraw(); return true;
      case 'lkbXoOpen': { const c = String(d.code || ''); if (/^XO\d-[LJ]-[0-9A-Z-]{3,2100}$/.test(c) && h.tipPaste) { S.pop = ''; redraw(); h.tipPaste(c); } return true; }
      case 'lkbCarry': { const c = store.get(CARRY, null); store.set(CARRY, null); if (c?.code && h.tipPaste) h.tipPaste(c.code); redraw(); return true; }
      case 'lkbDel': S.mine = mine().filter(y=>String(y.at) !== String(d.at)); store.set(MINE, S.mine); { const P = {...minePics()}; delete P[d.at]; S.minePics = P; store.set(MINE_PICS, P); } redraw(); return true;
      case 'lkbRen': { const x = mine().find(y=>String(y.at) === String(d.at)); if (!x) return true; S.ren = x.at; S.renText = x.name; redraw(); h.find('#lkb-ren')?.focus?.(); h.find('#lkb-ren')?.select?.(); return true; }
      case 'lkbRenOk': { const x = mine().find(y=>String(y.at) === String(d.at)), v = String(h.find('#lkb-ren')?.value ?? S.renText).replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 40);
        if (x && v) { x.name = v; store.set(MINE, S.mine); }
        S.ren = null; S.renText = ''; redraw(); h.find('#lkb-mine-ren-' + d.at)?.focus?.(); return true; }
      case 'lkbRenNo': S.ren = null; S.renText = ''; redraw(); return true;
      case 'lkbWorked': { const x = mine().find(y=>String(y.at) === String(d.at)); if (!x) return true; x.worked = !x.worked; store.set(MINE, S.mine); redraw(); h.find('#lkb-worked-' + x.at)?.focus?.(); return true; }
      case 'lkbMineCode': { const x = mine().find(y=>String(y.at) === String(d.at)), code = x ? mineCode(x) : ''; if (!code) return true;
        void (async ()=>{ try { await h.copy(code); h.toast?.(h.tv('wnCopied', {name:x.name})); } catch { h.toast?.(h.t('wnCopyNo'), 'error'); } })(); return true; }
      case 'lkbSave': { if (!rows(h, n).length && !S.look[n].off?.length) return true;
        // 2026-12-27 (room for 100; the owner: "You do some testing before we add"): a full list took the oldest look out without a word
        if (mine().length >= MINE_MOST) { S.msg = {n, kind:'bad', text:w('mineFull', {n:MINE_MOST})}; redraw(); return true; }
        const M = mine(), at = Date.now(), k = M.filter(x=>x.who === n).length + 1, look = JSON.parse(JSON.stringify(S.look[n]));
        // 2.2.0 what is kept is what the figure wears (the clothes of the save under the picks too), unless the look brings its own (Kodak brings only a chain)
        const lw = lookWears(h, n); if (nowList(h, n) && (!lw || lw.over)) { look.wear = worn(h, n).all.filter(x=>canV(C(h, n)?.map.get(x.id)?.v)).map(x=>[x.id, x.state]); look.off = []; look.bare = look.wear.length > 0; }
        // 2026-12-23 its name says Character Studio; what its code holds is kept with it (shareSpec: the whole look as the figure wears it)
        const sp = shareSpec(h, n), share = sp ? {kits:sp.pieces.map(p=>[p.id, p.state]), look:sp.look?.id || '', parts:sp.parts.map(({how, kind, id, kits, whole})=>({how, kind, id, ...(how === 'body' ? {kits, whole} : {})})), npc:sp.npc} : null;
        M.unshift({who:n, at, name:`${w(WHO_KEY[n])} · ${w('mineDefault')} ${k}`, look, ...(share ? {share} : {})});
        if (!store.set(MINE, M)) { M.shift(); S.msg = {n, kind:'bad', text:w('mineStore')}; redraw(); return true; }   // (no room left in the page's own store: never "saved" for a look that is not)
        void minePic(h, n, at);
        S.msg = {n, kind:'ok', text:w('saved')}; redraw(); return true; }
    }
    if (blocked) return true;
    switch (name) {
      case 'lkbNonstop': if (S.nonstop) stopNonstop(); else { surprise(h); S.nonstop = setInterval(()=>{ const H = S.h; if (!H || !onPage(H) || H.blocked()) { stopNonstop(); return; } surprise(H); paint(H); }, 3500); } redraw(); return true;
      case 'lkbSurprise': surprise(h); cam('full'); redraw(); return true;
      case 'lkbFromNow': fromNow(h); redraw(); return true;
      case 'lkbIdea': idea(h, Number(d.i)); S.pop = ''; cam('full'); redraw(); return true;
      case 'lkbLookNo': lookNumber(h); cam('full'); redraw(); return true;
      case 'lkbKeptBack': void keptBack(h); return true;
      case 'lkbUse': { const x = mine().find(y=>String(y.at) === String(d.at) && y.who === n);
        if (x) step(l=>{ const v = x.look, ok = k => Array.isArray(k) && HEX8.test(k[0]) && HEX8.test(k[1]);
          l.face = typeof v.face === 'string' ? v.face : ''; l.dressed = !!v.dressed; l.npc = l.face === 'npc' ? cleanNpc(v.npc) : null; if (l.face === 'npc' && !l.npc) l.face = ''; l.hair = v.hair && typeof v.hair === 'object' ? JSON.parse(JSON.stringify(v.hair)) : {}; l.parts = {};
          l.sets = {tattoos:(v.sets?.tattoos || []).filter(x=>typeof x === 'string'), skin:(v.sets?.skin || []).filter(x=>typeof x === 'string'), nails:(v.sets?.nails || []).filter(x=>typeof x === 'string').slice(0, 1)};
          l.ink = {add:(v.ink?.add || []).filter(x=>HEX8.test(x)), off:(v.ink?.off || []).filter(x=>HEX8.test(x))}; l.wear = (v.wear || []).filter(ok).slice(0, MAX_LOOK);
          l.off = (v.off || []).filter(x=>HEX8.test(x)); l.bare = 'bare' in v ? !!v.bare : l.wear.length > 0;
          { const st = (Array.isArray(v.stack) ? v.stack : []).filter(id=>l.wear.some(k=>k[0] === id)); if (st.length) l.stack = st; else delete l.stack; const su = (Array.isArray(v.suit) ? v.suit : []).filter(id=>l.wear.some(k=>k[0] === id)); if (su.length > 1) l.suit = su; else delete l.suit; delete l.kept; delete l.strip; }   // (2026-12-24 Stack on top; the pieces of one outfit)
          l.eyes = typeof v.eyes === 'string' && /^(own|[a-z]-eyes-[0-9a-f]{8}|[\w-]{1,40})$/.test(v.eyes) ? v.eyes : ''; l.cos = {on:(v.cos?.on || []).filter(x=>HEX8.test(x)), off:(v.cos?.off || []).filter(x=>HEX8.test(x))}; l.ani = (v.ani || []).filter(x=>typeof x === 'string' && x.length < 80); l.skin = typeof v.skin === 'boolean' ? v.skin : null; { const K = cleanSkin(v.skinKits); if (K) l.skinKits = K; else delete l.skinKits; } cleanPerson(l, v);
          l.raw = []; for (const r of Array.isArray(v.raw) ? v.raw : []) if (Array.isArray(r) && HEX8.test(r[0]) && l.wear.length < MAX_LOOK && !l.wear.some(k=>k[0] === r[0])) l.wear.push([r[0], HEX8.test(r[1] || '') ? r[1] : BASE]);   // 2026-12-24 (they were on the figure only)
          if (!adultOn()) l.wear = l.wear.filter(k=>!grown(k[0], k[1]));      // (kept with the 18+ switch on)
          l.take = l.face && l.face !== 'npc' && Array.isArray(v.take) && v.take.length ? v.take.filter(p=>['face', 'hair', 'body', 'clothes'].includes(p)) : null; });   // (2.2.0; one from before held a whole outfit; 2026-12-22 eyes, cos; 2026-12-23 only the face)
        ticks(h, n); S.pop = ''; redraw(); return true; }
      case 'lkbIdsCard': { const m = S.ids.res?.match, l = m && S.ids.n === n ? lookOf(h, n, m.id) : null; if (!l) return true;   // 2.1.3 the list is a card's
        step(x=>{ faceOn(x, l.id, true); x.dressed = !!m.clothes && !!l.clothes && (!noFit(l.fit) || wayOf(h, n) === 'now'); }); S.pop = ''; cam('full', 'auto'); redraw(); return true; }   // (2.1.17: none can show: off)
      case 'lkbIdsNpc': { const R = S.ids.res, names = Object.fromEntries((R?.pieces || []).filter(x=>x.ok && x.cat === 'clothes' && x.name).map(x=>[x.id, ADULT.test(x.name) ? nw(h, 'r_garment') : x.name]));
        const v = R && S.ids.n === n && !(R.problems || []).length ? cleanNpc({...R.npc, names, skinTone:R.skinTone, name:S.ids.name.trim() || nw(h, 'npcDefault')}) : null; if (!v) return true;
        const dz = v.outfit.length > 0 && (!noFit(npcFit(n, v)) || wayOf(h, n) === 'now');   // (2.1.17: with its clothes only where some of them can show)
        step(x=>{ faceOn(x, 'npc', true); x.npc = v; x.dressed = dz; }); npcKeep(n, v, dz);
        S.pop = ''; S.msg = {n, kind:'ok', text:nw(h, 'npcSaved')}; cam('full', 'auto'); redraw(); return true; }
      case 'lkbNpcUse': { const x = npcs().find(y=>String(y.at) === String(d.at) && y.who === n); if (!x) return true;
        step(l=>{ faceOn(l, 'npc', true); l.npc = JSON.parse(JSON.stringify(x.npc)); l.dressed = !!x.dressed; }); S.pop = ''; cam('full', 'auto'); redraw(); return true; }
      // (2026-12-23 FACES: a press in Faces takes only the face, one in Characters on somebody whose face is on makes it the whole person)
      case 'lkbFaceOnly': case 'lkbLook': { const id = String(d.id || ''), l = lookOf(h, n, id), fo = name === 'lkbFaceOnly'; if (!l || fo && !faceCan(l)) return true; const was = S.look[n].face && S.look[n].face !== id ? personOn(h, n)?.name || '' : '', on = S.look[n].face === id && onlyFace(h, n, l) === fo;
        step(x=>{ faceOn(x, on ? '' : id); x.take = fo && !on ? ['face'] : null; x.dressed = !fo && !on && dressFirst(h, n, l); }); ticks(h, n); if (fo && !on) cam('face', 'auto');
        // 2.2.0 the hair picked before stays on over the new face: say so, with a way to that person's own hair
        if (S.look[n].face === id && Object.keys(S.look[n].hair).length) S.msg = {n, kind:'ok', text:h.tv('wnHairStays', {name:l.name}), act:[['lkb-ownhair', 'lkbOwnHair', h.tv('wnOwnHair', {name:l.name})]]};
        else if (S.look[n].face === id && was) S.msg = {n, kind:'ok', text:lx(h, 'LookPlace', {name:l.name, old:was})};   // 2026-12-23 (#36, messy-17: Lord Demon replaced Cal without a word)
        redraw(); return true; }
      case 'lkbOwnHair': step(x=>{ x.hair = {}; }); redraw(); return true;
      case 'lkbOffLook': step(x=>{ if (x.person) { const P = x.person; npcShape(h, n, null); x.wear = x.wear.filter(k=>!P.ids.includes(k[0])); delete x.person; delete x.empty; delete x.skinKits; x.bare = false; x.src = {}; } x.face = ''; x.skin = null; x.dressed = false; x.npc = null; x.take = null; }); redraw(); return true;
      // 2026-12-23 (the owner: "easy way to remove any NPC we switched"): the x on the name beside the figure: a person just picked goes out again; the
      // one who is on in the save goes back to Lucia or Jason (Character Swap's own "Back to")
      case 'lkbPersonOff': { const P = personOn(h, n); if (!P?.off) return true; if (P.src === 'pick') action('lkbOffLook', {dataset:{}}, h);
        else { step(x=>{ x.own = true; }); h.ch().click('chPick', {dataset:{who:String(n), look:'own'}}); S.put[n].own = h.ch().pick(n) === 'own'; }
        S.msg = {n, kind:'ok', text:personOn(h, n) ? w('personOut', {name:P.name}) : w('personBack', {who:w(WHO_KEY[n])})}; redraw(); h.bar?.(); return true; }   // (somebody is on in the save under the pick: they stay)
      case 'lkbOwn': { const b = S.look[n].face ? null : h.ch?.()?.back?.(n); if (!b || !(b.on || b.can)) return true;   // 2026-12-23 "Back to Lucia" beside the figure: Character Swap's own pick
        h.ch().click('chPick', {dataset:{who:String(n), look:'own'}}); redraw(); h.bar?.(); return true; }
      case 'lkbSkin': { const a = skinOf(h, n); if (!a?.can) return true;   // 2026-12-23 Match body to face: on, or the own body colour again
        const want = !a.on; step(x=>{ x.skin = want === (a.now ? a.was || !!a.auto : true) ? null : want; }); redraw(); return true; }
      case 'lkbDress': { const his = !el.checked && hisOn(n);      // (unticked: the pieces that came with the person go, the own clothes are back)
        step(x=>{ x.dressed = !!el.checked; if (his) { x.wear = x.wear.filter(k=>!x.src[k[0]]); x.src = {}; x.srcBy = ''; x.bare = false; } }); redraw(); return true; }
      case 'lkbHair': { const slot = String(d.slot || ''), src = d.src === 'lp' ? 'lp' : 'bb', id = String(d.id || ''), hp = HAIR_PARTS.find(x=>x[0] === slot);
        if (!hp || wholeOf(h, n) || (src === 'bb' && !HEX8.test(id))) return true;
        step(l=>{ delete l.hair.before; const cur = l.hair[slot]; if (cur && cur.src === src && cur.id === id) { delete l.hair[slot]; if (hp[2]) delete l.hair[hp[2]]; } else { l.hair[slot] = {src, id}; if (src === 'lp' && hp[2]) delete l.hair[hp[2]]; } });
        redraw(); return true; }
      case 'lkbHairBefore': { if (wholeOf(h, n)) return true;   // 2026-12-23 HOOK (ATONCE): "Your hair before" goes back alone: it takes the other hair picks away
        step(l=>{ if (l.hair.before === true) delete l.hair.before; else l.hair = {before:true}; }); redraw(); return true; }
      case 'lkbOffHair': { const hp = HAIR_PARTS.find(x=>x[0] === d.slot); step(l=>{ delete l.hair[d.slot]; if (hp?.[2]) delete l.hair[hp[2]]; }); redraw(); return true; }
      case 'lkbColour': { const kind = String(d.kind || ''), id = String(d.id || ''); if (!['colour', 'beardColour'].includes(kind) || wholeOf(h, n) || (kind === 'colour' && id && hcWait(h, n))) return true;
        step(l=>{ delete l.hair.before; if (id && HEX8.test(id)) l.hair[kind] = id; else delete l.hair[kind]; if (l.person?.cols && kind === 'colour') { if (d.who === 'person') delete l.person.mine; else l.person.mine = true; } }); redraw(); return true; }      // (2026-12-24 a person's own colour: their dot; "Mine": Lucia's or Jason's)
      case 'lkbSet': { const kind = String(d.slot || ''), id = String(d.id || ''); if (!SET_KINDS.includes(kind) || wholeOf(h, n)) return true;
        const x = lpOffer(h, n, kind).find(y=>y.id === id) || {id, kind, kits:[]};
        let gone = []; step(l=>{ if (kind === 'nails' && !(l.sets.nails || []).includes(id)) l.sets.nails = []; lpToggle(h, n, l, x); if (kind === 'nails' && l.sets.nails?.length) gone = nailsOnly(h, n, l); });
        if (gone.length) S.msg = {n, kind:'ok', text:w('samePlace', {name:lpTitle(h, x), list:gone.join(', ')})};   // (COSFIG: long nails took the place of the polish)
        redraw(); return true; }   // (COSFIG: one long nails at a time, never with the shop's polish by chance)
      case 'lkbTat': { const id = String(d.id || ''), x = tatList(h, n).find(y=>y.o.id === id); if (!x) return true;
        step(l=>{ const way = x.worn ? 'off' : 'add', a = l.ink[way]; l.ink[way] = a.includes(id) ? a.filter(y=>y !== id) : [...a, id]; });
        if (S.q && TAT_VIEW[x.zone]) cam(TAT_VIEW[x.zone], 'auto');
        redraw(); return true; }
      // 2026-12-24 (the owner: "Some tattoos you press X on them, remove, and they go back to the body"): the x always takes it off: a picked one goes
      // out of the picks, one of the save's own goes into "off"; it was never taken out of "off" again (Undo is the way back)
      case 'lkbOffTat': { const id = String(d.id || ''), x = tatList(h, n).find(y=>y.o.id === id);
        step(l=>{ l.ink = {add:l.ink.add.filter(y=>y !== id), off:x?.worn && !l.ink.off.includes(id) ? [...l.ink.off, id] : l.ink.off}; }); redraw(); return true; }
      case 'lkbTatAll': { const T = tatsOn(h, n); if (!T.any) return true;
        step(l=>{ l.ink = {add:[], off:[...new Set([...l.ink.off, ...T.own])]}; l.sets.tattoos = []; if (T.parts.length) l.partsOff = [...new Set([...(l.partsOff || []), ...T.parts])]; });
        S.msg = {n, kind:'ok', text:w('tatAllDone')}; redraw(); return true; }
      // 2026-12-23 BOXES: a worn part of another person (their tattoos, skin marks, make-up, long nails): off, and back on
      case 'lkbPartOff': { const id = String(d.id || ''); if (wholeOf(h, n) || !lpById(h, n, id) || !lpWorn(h, n).has(id)) return true;
        step(l=>{ const a = l.partsOff || []; if (a.includes(id)) { l.partsOff = a.filter(x=>x !== id); if (!l.partsOff.length) delete l.partsOff; } else l.partsOff = [...a, id]; }); redraw(); return true; }
      case 'lkbOffSet': step(l=>{ if (SET_KINDS.includes(d.slot)) l.sets[d.slot] = l.sets[d.slot].filter(x=>x !== d.id); }); redraw(); return true;
      case 'lkbWear': { const id = String(d.id || ''), any = C(h, n)?.map.get(id) || null, W = worn(h, n), now = any && !wornOf(h, n, any.t) ? W.stay.find(y=>any.t.v.some(v=>v.id === y.id)) : null;
        // 2.2.0 a card of a piece worn now: a click takes it off, another one puts it back on
        if (now) { step(l=>takeOff(h, n, l, now.id)); redraw(); return true; }
        if (S.look[n].off?.includes(id) && W.base.some(y=>y.id === id)) { step(l=>putBack(h, n, l, id)); redraw(); return true; }
        const x = tileOf(h, n, id); if (!x) return true;
        let r = null; const on = wornOf(h, n, x.t); step(l=>{ if (on) l.wear = l.wear.filter(k=>k[0] !== on[0]); else r = wearOn(h, n, l, id, x.v.state); });
        const same = (r?.off || []).filter(o=>o.why === 'same');   // 2.1.4: a second piece at one place replaced the first: say so
        if (same.length) S.msg = {n, kind:'ok', text:w('samePlace', {name:r.name, list:same.map(o=>o.name).join(', ')})};
        else if (r?.unknown && S.look[n].wear.length > 1) S.msg = {n, kind:'ok', text:w('placeUnknown', {name:r.name})};
        // 2026-12-23 (#35, messy-11: a costume piece was drawn, then left out on Apply without a word before): say it when it is picked
        if (!on && costumeV(x.v) && wayOf(h, n) === 'now') S.msg = {n, kind:'ok', text:[S.msg?.text || '', lx(h, 'CostumeOnly', {name:x.t.name || '', button:h.t('wnOutfit')})].filter(Boolean).join(' ')};
        const over = on ? null : overIt(h, n, id);
        if (over) S.msg = {n, kind:'ok', text:[S.msg?.text || '', lx(h, 'OverIt', {over:over.name})].filter(Boolean).join(' '), act:[['lkb-overoff', 'lkbOverOff', lx(h, 'OverOff', {over:over.name})]], over:over.id};
        if (!on && !S.q) { const v = VIEW[C(h, n)?.place(x.t).cat]; if (v && v !== S.cam) cam(v, 'auto'); }
        redraw(); return true; }
      case 'lkbSayX': S.msg = null; redraw(); return true;
      case 'lkbMissX': for (const x of S.missNow || []) S.missOff.add(x); store.set(MISS_OFF, [...S.missOff].slice(-80)); redraw(); return true;
      case 'lkbAgain3d': S.away3d = []; void Promise.resolve(window.Stage3DMore?.again?.()).then(()=>{ S.key3d = ''; redraw(); }); redraw(); return true;
      case 'lkbOverOff': { const id = S.msg?.n === n ? S.msg.over || '' : ''; if (id) step(l=>takeOff(h, n, l, id)); redraw(); return true; }
      case 'lkbOffWear': step(l=>{ l.wear = l.wear.filter(k=>k[0] !== d.id); }); redraw(); return true;
      // 2026-12-22 eyes: one of others ('' back to no change, 'own' the own ones again); the shops' cosmetics: on, off, out of the draft
      case 'lkbEyes': { const id = String(d.id || ''); if (wholeOf(h, n) || (id && id !== 'own' && !eyeById(h, n, id))) return true;
        step(l=>{ l.eyes = id === 'own' ? (eyesWorn(h, n) ? 'own' : '') : l.eyes === id || id === eyesWorn(h, n) ? '' : id; }); if (S.cam !== 'eyes' && use3d(h)) cam('eyes', 'auto'); redraw(); return true; }
      case 'lkbCos': { const id = String(d.id || ''), r = cosById(h, n, id); if (!r) return true; let g = null; step(l=>{ g = cosClick(h, n, l, id); });
        const said = [g?.same?.length ? w('samePlace', {name:cosName(h, r), list:g.same.join(', ')}) : '', g?.most?.length ? w('pierceMost', {name:cosName(h, r), list:g.most.join(', '), n:PIERCE_MOST}) : '', g?.full ? w('pierceFull', {n:PIERCE_MOST}) : ''].filter(Boolean);
        if (said.length) S.msg = {n, kind:'ok', text:said.join(' ')};   // 2026-12-23: a piercing took the place of another: say so
        if (S.q && COS_VIEW[r.kind] && use3d(h)) cam(COS_VIEW[r.kind], 'auto'); redraw(); return true; }
      case 'lkbAni': { const id = String(d.id || ''), r = aniById(h, n, id); if (!r || !r.how || r.on) return true;
        const kit = r.how.writer === 'wearNow' ? r.how.want?.on?.[0] : null;   // Lucia's onesie: a piece worn now
        if (kit) { step(l=>{ if (l.wear.some(k=>k[0] === kit[0])) l.wear = l.wear.filter(k=>k[0] !== kit[0]); else { S.extra[n].set(kit[0], {name:r.name, pic:r.pic || ''}); wearOn(h, n, l, kit[0], kit[1]); } }); redraw(); return true; }
        if (!ANI_WRITERS.includes(r.how.writer)) return true;
        step(l=>{ const a = l.ani || []; l.ani = a.includes(id) ? a.filter(x=>x !== id) : [...a, id]; }); redraw(); return true; }
      case 'lkbCosDrop': { const id = String(d.id || ''); step(l=>{ l.cos = {on:(l.cos?.on || []).filter(x=>x !== id), off:(l.cos?.off || []).filter(x=>x !== id)}; }); redraw(); return true; }
      // 2.2.0 take a piece off, put it back on, all of them back on; leave the piece the engine refused out and try again
      case 'lkbTakeOff': { const id = String(d.id || ''); step(l=>takeOff(h, n, l, id)); redraw(); return true; }
      case 'lkbPutBack': { const id = String(d.id || ''); step(l=>putBack(h, n, l, id)); redraw(); return true; }
      case 'lkbBare': step(l=>{ l.bare = false; }); redraw(); return true;
      case 'lkbWithout': { const x = S.stop; if (!x || x.n !== n || S.busy) return true; step(l=>{ l.wear = l.wear.filter(k=>k[0] !== x.id); if (worn(h, n).base.some(y=>y.id === x.id && y.src === 'look')) l.off = [...new Set([...(l.off || []), x.id])]; }); S.stop = null; void hand(h, n, false); return true; }
      case 'lkbStyle': { const id = String(d.id || ''), x = tileOf(h, n, id); if (!x) return true;
        const vs = x.t.v.filter(canV), k = vs.findIndex(v=>v.id === id), v = vs[(k + (Number(d.dir) < 0 ? vs.length - 1 : 1)) % vs.length];
        if (v && v.id !== id) step(l=>{ const i = l.wear.findIndex(q=>q[0] === id); if (i >= 0) l.wear[i] = [v.id, v.state]; });
        redraw(); return true; }
      case 'lkbTone': { const id = String(d.id || ''), to = String(d.to || ''), x = C(h, n)?.map.get(id), v = x?.t.v.find(y=>y.id === to), under = worn(h, n).base.find(y=>y.id === to);
        if (!v || (!canV(v) && !under)) return true;
        step(l=>{ const i = l.wear.findIndex(q=>q[0] === id);
          if (under && !l.bare) { l.wear = l.wear.filter(q=>q[0] !== id); l.off = (l.off || []).filter(q=>q !== to); }   // 2.2.0: the colour worn now again: no pick
          else if (i >= 0) l.wear[i] = [v.id, v.state]; else wearOn(h, n, l, v.id, v.state); });
        redraw(); return true; }
      case 'lkbTakeBack': void takeBack(h); return true;
      case 'lkbUndo': if (S.hist[n].length) { S.redo[n].push(JSON.stringify(S.look[n])); S.look[n] = JSON.parse(S.hist[n].pop()); S.msg = null; ticks(h, n); mark(n); } redraw(); return true;
      case 'lkbRedo': if (S.redo[n].length) { S.hist[n].push(JSON.stringify(S.look[n])); S.look[n] = JSON.parse(S.redo[n].pop()); S.msg = null; ticks(h, n); mark(n); } redraw(); return true;
      case 'lkbClear': { const lk = S.locks[n]; step(l=>{ const X = C(h, n);
        if (!lk.has('face')) { l.face = ''; l.skin = null; l.dressed = false; l.npc = null; l.take = null; }
        for (const [slot, , tone] of HAIR_PARTS) if (!lk.has(slot)) { delete l.hair[slot]; if (tone) delete l.hair[tone]; }
        for (const kind of SET_KINDS) l.sets[kind] = l.sets[kind].filter(id=>lk.has('set:' + id));
        l.ink = {add:l.ink.add.filter(id=>lk.has('tt:' + id)), off:l.ink.off.filter(id=>lk.has('tt:' + id))};
        l.wear = l.wear.filter(([id])=>lk.has('w:' + (X?.map.get(id)?.t.k || id))); l.off = []; l.bare = false; delete l.partsOff; if (!(l.cos?.on || []).some(id=>lk.has('cos:' + id))) delete l.nailsOff;
        if (!lk.has('eyes')) l.eyes = ''; l.ani = (l.ani || []).filter(id=>lk.has('ani:' + id)); l.cos = {on:(l.cos?.on || []).filter(id=>lk.has('cos:' + id)), off:(l.cos?.off || []).filter(id=>lk.has('cos:' + id))}; }); redraw(); return true; }   // (2026-12-22)
      case 'lkbOutfit': void saveOutfit(h); return true;
    }
    return false;
  }
  // 2026-12-23 (seen live: the first press on "The others" drew its list and left it closed) the browser turns a <details> round by itself after the click
  // that has just drawn it: once the click is over it stands as it was meant
  const foldIs = (h, id, open) => { if (typeof requestAnimationFrame === 'function') requestAnimationFrame(()=>{ const x = h.find('#' + id); if (x && x.open !== open) x.open = open; }); };
  // 2026-12-23 a box was pressed: its shelf is on show with its first cards, the figure stays in the picture. In the studio one of its other pages may
  // stand there (Outfits, the shop): back to the shelf. Beside the figure: up to the shelf's head when the page was scrolled down the old list; under
  // the figure (one column, a phone): down until the first cards are seen
  function toShelf(h) {
    window.Studio?.shelf?.(); h.find('#lkb-shelf')?.scrollTo?.({top:0});
    if (typeof requestAnimationFrame !== 'function') return;
    // 2026-12-24 (the owner: "only this section to scroll down, not all my page"): the shelf is a column of its own beside (a phone: under) the figure: the
    // page only moves when the shelf is not on the screen
    if (h.find('.sto.nle')) { requestAnimationFrame(()=>window.Studio?.toView?.('#lkb-shelf')); return; }
    requestAnimationFrame(()=>{
      const a = h.find('#sto-khead') || h.find('#lkb-shelf'), b = h.find('#lkb-stagebox'); if (!a?.getBoundingClientRect || !b?.getBoundingClientRect) return;
      const top = a.getBoundingClientRect().top, fig = b.getBoundingClientRect(), low = Math.max(72, (window.innerHeight || 0) - 380), by = top >= fig.bottom - 8 ? Math.max(0, top - low) : top < 60 ? top - 72 : 0;
      if (Math.abs(by) > 4) window.scrollBy?.({top:by, behavior:window.LiteMode?.on?.() || window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches ? 'auto' : 'smooth'});
    });
  }
  const toField = h => { if (!window.matchMedia?.('(pointer: coarse)')?.matches) h.find('#xt-in')?.focus?.({preventScroll:true}); };
  function input(el, h) {
    if (el?.id === 'lkb-q') { S.q = String(el.value || '').slice(0, 60); S.more = 0; S.qIn = ''; paint(h); return true; }
    if (el?.id === 'lkb-in') { S.inq = String(el.value || '').slice(0, 2000); S.inAt = S.n + ':' + S.slot; S.more = 0; S.sub = ''; paint(h); h.find('#lkb-shelf')?.scrollTo?.({top:0}); return true; }   // 2026-12-24 the open section's own field
    if (el?.id === 'lkb-lookno') { S.lookNo = String(el.value || '').replace(/\D/g, '').slice(0, 5); return true; }
    if (el?.id === 'lkb-ids-text') { const had = !!S.ids.text.trim(); S.ids.text = String(el.value || '').slice(0, 64000); S.ids.pick = null; S.ids.eyes = null; S.ids.autoName = true; if (had !== !!S.ids.text.trim()) paint(h); return true; }   // 2.1.10: a whole Kerosene file; a new paste: the name follows its person, their own eyes again (2.1.17)   // 2.1.3
    if (el?.id === 'lkb-ids-name') { S.ids.name = String(el.value || '').slice(0, 40); S.ids.autoName = false; return true; }
    if (el?.id === 'lkb-npc-code') { S.npcCode = String(el.value || '').slice(0, 4000); return true; }
    if (el?.id === 'lkb-ren') { S.renText = String(el.value || '').slice(0, 40); return true; }
    return false;
  }
  // what the paste box asks of the figure (app.js AP and XT): whether a character is here and the clothes it comes in, a piece's and a face's
  // picture, the box a piece belongs to, the box that is open, and its own steps taken back
  const BOX_OF = {headwear:'hat', glasses:'glasses', headphones:'ears', onepiece:'top', tops:'top', outerwear:'jacket', bottoms:'legs', socks:'under', underwear:'under', shoes:'shoes', jewellery:'neck', gloves:'hands'};
  const AT = Object.freeze({hasLook:(h, n, id)=>!!lookOf(h, n, id), own:ownIds,
    // a part's name and picture (engine/part_code.py's row): the barber's cut, a parlour's tattoo, "Vicki's hair", a slider's own name
    partName:(h, n, x)=>{
      const k = (x.from || []).length - 1 + (x.more || 0);
      if (x.how === 'lp' && lpById(h, n, x.id) && window.LookParts?.title) return lpTitle(h, lpById(h, n, x.id));   // 2026-12-23 its own name in the ten languages
      if (x.how === 'lp' && x.from?.length) { const what = h.tv('lpOf' + x.kind, {name:x.from[0]}); return k > 1 ? h.tv('lpOthers', {what, n:k}) : k === 1 ? h.tv('lpOther1', {what}) : what; }
      if (x.how === 'ink') return tatList(h, n).find(y=>y.o.id === x.id)?.name || x.name || '';
      if (x.kind === 'sliders' && x.n > 1) return [x.name, h.tv('apPartBars', {n:x.n})].filter(Boolean).join(' · ');
      if (x.kind === 'slider' || x.kind === 'sliders') { const id = x.kind === 'slider' ? x.id : Object.keys(x.shape || {}).length === 1 ? Object.keys(x.shape)[0] : ''; return (id && h.ch?.()?.body?.table().find(s=>s.id === id)?.label) || x.name || ''; }
      return x.name || '';
    },
    partPic:(h, n, x, ico)=>{
      if (x.how === 'ink' && !h.tats?.()?.data) void h.loadTats?.();                 // (their lists are read once; the page draws again when they are there)
      if (x.how === 'bb' && !barber(h)?.data) void h.loadBarber?.();
      if (x.how === 'lp') { const y = lpById(h, n, x.id), own = partPic(y); if (own) return own;      // (2026-12-25: a tattoo of theirs: its drawing, not a letter)
        const l = (y?.looks || []).map(i=>lookOf(h, n, i)).find(Boolean); return l ? facePic(h, n, l) : ''; }
      if (x.how === 'bb') {                                                           // its picture, its colour, else its 3D model as on the shelf (drawn for the character that is open)
        const b = barber(h), kind = BB_OF[x.kind], o = kind && bbOffer(b, n, kind).find(y=>y.id === x.id);
        if (!o) return '';
        return h.hairPic && (o.pic || o.alike?.length || Array.isArray(b?.data?.swatches?.[o.id])) ? h.hairPic(o, kind) : n === S.n ? exact(h, n, o.model, '', ico) : '';
      }
      if (x.how === 'ink') { const y = tatList(h, n).find(z=>z.o.id === x.id); return y ? tatPic(h, y.o) : ''; }
      const l = x.kind === 'body' && x.look ? lookOf(h, n, x.look) : null; return l ? facePic(h, n, l) : '';
    },
    pic:(h, n, id, ico)=>{ const a = about(h, n, id); return a.x || a.pic || fitsArt(h, id) ? smallPic(h, n, a, ico) : ''; }, facePic:(h, n, id)=>{ const l = lookOf(h, n, id); return l ? facePic(h, n, l) : ''; },
    boxOf:(h, n, id, item)=>{ const a = about(h, n, id), slot = a.slot || item?.slot; return a.x ? boxOf(h, n, a) : LWR()?.GEAR.find(g=>g.slots.includes(slot))?.id || BOX_OF[item?.cat] || 'gear'; },
    worked:(h, code, set)=>worked(code, set), keep:h=>keepPicks(h),
    hidden:(h, name)=>ADULT.test(name),
    // 2026-12-24 a pasted code changed one piece (ui/any-piece.js slim): the line at the figure's feet, with Undo; the keyboard goes back to the box
    done:(h, {n, step:moved, box = '', text = ''})=>{ if (n !== S.n) return; S.gear = ''; S.msg = {n, kind:'ok', text, act:moved ? [['lkb-pasteundo', 'lkbUndo', h.t('apUndo')]] : []}; if (onPage(h)) paint(h); else h.render?.();
      h.find?.('#lkg-b-' + box)?.focus?.({preventScroll:true}); window.Studio?.toView?.('#lkb-say'); },
    openCard:(h, g)=>{ S.gear = String(g || ''); S.msg = null; if (onPage(h)) paint(h); else h.render?.(); },      // (a wrong code pasted on a pressed box: its card says so)
    // 2026-12-23 SHARE: the paste box's three groups and its way out
    costume:(h, n, id)=>{ const x = C(h, n === 1 ? 1 : 0)?.map.get(String(id || '').toLowerCase()); return !!x && costumeV(x.v); }, saveOutfit:h=>saveOutfit(h), boxNow:()=>boxSel(),
    // 2026-12-24 HOOK (ui/npc-wardrobe.js, the game's own outfits): what Save as an outfit would keep of the figure now, one piece a place: {kits, left, off}
    outfitNow:async (h, n)=>{ const k = n === 1 ? 1 : 0; await settle(h); await ready(h, k); const O = outfitOf(h, k), one = oneEach(h, k, O.kits); return {kits:one.kits, left:O.left, off:one.off}; }, undo:(k, who)=>{ const n = who === 0 || who === 1 ? who : S.n; for (let i = 0; i < k && S.hist[n].length; i++) { S.redo[n].push(JSON.stringify(S.look[n])); S.look[n] = JSON.parse(S.hist[n].pop()); mark(n); } if (S.h) ticks(S.h, n); S.msg = null; }});
  // 2026-12-23 HOOK (APPTEXT, #37 / CODES-9 "one piece has 3 names"): the studio's own name of a piece (its name and colour, as the cards and
  // the share window say it), for the Share codes card and the paste window; '' when the studio does not know the id (or was not opened yet)
  const pieceName = (n, id) => { try { const k = String(id || '').toLowerCase(), h = S.h; return h && /^[0-9a-f]{8}$/.test(k) && C(h, n === 1 ? 1 : 0)?.map.get(k) ? full(about(h, n === 1 ? 1 : 0, k)) : ''; } catch { return ''; } };
  // 2026-12-23 Custom Build: what ui/npc-places.js, npc-look.js, npc-windows.js and npc-editor.js use of this file (one draft, one way to put things on: they keep
  // no picks and write nothing themselves). run(h, fn): fn with this drawing's answers kept, as in a draw
  const API = Object.freeze({S, WHO_KEY, ADULT, HAIR_PARTS, SET_KINDS, SECTIONS, SHOW, w, w2, nw, lx, fill, ico, slotIcon, star, starBtn, keepFavs, blank, store, favs, mine, MINE_MOST, minePicArt, wearData, C, lookOf, looks, isMonster, lookBody, partOf, wholeOf, noFit, npcHas, noModel, LWR,
    about, full, lookCard, canNow, wayOf, nowList, standIns, base, picks, worn, takeOff, putBack, plainV, canV, offerV, tileOk, costumeV, costumeT, subName, catName, slots0:(h, n)=>slots0(h, n), slots:(h, n)=>slots(h, n), cards:(h, n, s)=>cards(h, n, s), faceCan, onlyFace, justFace, ticks, twins, shelfList, norm, hit,
    theirs:n=>{ const l = S.look[n]; return !l?.face || !!l.dressed || hisOn(n); },   // (2026-12-24 the clothes on the figure are those of the person on it)
    colourWords, hasCode:(h, n, id)=>{ const k = String(id || '').toLowerCase(); return allCards(h, n).some(c=>inCodes(c).includes(k)); },   // (2026-12-24)
    letters, lookFace, facePic, wearPic, cardPic, art, exact, inView, step, wearOn, wornOf, tileOf, faceOn, idsRead, kindOf, kindLabel, eyeOffer, dotArt, rows, smallPic, tagOf, boxOf, copyOne, copyId, shareBtn, foot:(h, n, any, off)=>foot(h, n, any, off), swatch, wearing, msgBox, sayBox, colours, has3d, on3dNow, use3d, tones, skinRow, skinBtn, tile, cardCode, rawOf,
    rawList, boxPlace, sexOf, partShare:(h, n, key)=>partShare(h, n, key), dressBox, oneToneNote, inkLine,   // (2026-12-24 for ui/npc-look.js)   // 2026-12-24 Custom Build: the pieces "Not checked yet", the place of a box's piece, Female | Male
    // 2026-12-24 the core of Custom Build (ui/part-wear.js): what is on by the places of the big list, a card on, a card off
    onNow:(h, n)=>once('onNow|' + n, ()=>window.PartWear?.onNow(API, h, n) || new Map()), putCard:async (h, n, card, k, o)=>window.PartWear ? window.PartWear.putCard(API, h, n, card, k, o) : {ok:false, why:w('failed')}, offCard:(h, n, card)=>window.PartWear ? window.PartWear.offCard(API, h, n, card) : {ok:false, why:w('failed')},
    listNow, listAt, listWait, drop18, seat, animalOf, headNow, faceNow, figWho, takeOf, lpById, lpWorn, cosById, cosAfter, cosClick, clean18, bbOf:(h, n, slot, id)=>bbOffer(barber(h), n, HAIR_PARTS.find(x=>x[0] === slot)?.[1]).find(o=>o.id === id) || null,
    drawn:(h, n, slot)=>{ const kind = HAIR_PARTS.find(x=>x[0] === slot)?.[1], id = bbNow(barber(h), n, kind); return !!lpHair(h, n, slot) || (!!id && bbOffer(barber(h), n, kind).some(o=>o.id === id)); }, eyesWorn,
    skinOf, listSkin, cleanSkin, cleanPerson, hueOn, npcParts, npcInto, npcShape, headOn, personOn, wornArt, blank, figure, preview, cam, photo, ideas, summary, warnings, wants, names, surprise, stopNonstop, lookNumber, fromNow, mark, settle, take, takeBack, straightIn, action, input, redraw:()=>redrawNow(), run:(h, fn)=>{ S.h = h; if (memo) return fn(); memo = new Map(); try { return fn(); } finally { memo = null; } }});
  const redrawNow = () => { const h = S.h; if (!h) return; if (onPage(h)) paint(h); else h.render?.(); };
  window.LookBuilder = Object.freeze({api:API, pieceName, xoRow, settle:()=>{ stopNonstop(); return settle(); }, waits:()=>S.due.some(Boolean) || !!S.run, touch:n=>mark(n === 1 ? 1 : 0),   // (2026-12-23)
    cosmetics:cosBody, cosCount, cosReview, cosDrop:n=>{ S.cosPut[n === 1 ? 1 : 0] = null; }, cosGet:()=>S.cosPut.map(c=>c && {on:[...c.on], off:[...c.off]}), cosSet:v=>{ [0, 1].forEach(n=>{ const c = v?.[n]; S.cosPut[n] = c ? {...(S.cosPut[n] || {}), on:[...c.on], off:[...c.off]} : null; }); }, cosOut:(n, id)=>{ const c = S.cosPut[n === 1 ? 1 : 0]; if (!c) return false; const had = c.on.includes(id) || c.off.includes(id); c.on = c.on.filter(x=>x !== id); c.off = c.off.filter(x=>x !== id); if (!c.on.length && !c.off.length) S.cosPut[n === 1 ? 1 : 0] = null; return had; }, cosName:(n, id)=>S.h ? cosName(S.h, cosById(S.h, n, id)) || '' : '', aniMerge, aniCount, aniReview, aniDrop:n=>{ S.aniPut[n === 1 ? 1 : 0] = null; window.NpcWardrobe?.game?.drop?.(n === 1 ? 1 : 0); }, extraCount:n=>cosCount(n) + aniCount(n) + (window.NpcWardrobe?.game?.count?.(n) || 0), pane:h=>pane(here(h)), after:(root, h)=>after(root, here(h)), action:(name, el, h)=>action(name, el, here(h)), input:(el, h)=>input(el, here(h)), reset, take:(h, ...a)=>take(here(h), ...a), figure, preview, fig:()=>S.st, lend, giveBack:()=>giveBack(),
    // 2026-12-23 BRIDGE: the pages beside the figure in the Character Studio: on the figure now, can go on it, the ready outfit (tag) still on
    wears:(h, n, id)=>{ S.h ||= h; return wornIds(here(h), n).has(String(id || '').toLowerCase()); }, can:(h, n, id)=>{ S.h ||= h; h = here(h); const k = String(id || '').toLowerCase(), x = wearData(h, n).d ? C(h, n)?.map.get(k) : null; return !!(x && canV(x.v)) || (nowList(h, n) || []).some(y=>y.id === k); },
    ownHair:n=>ownNow(S.h, n === 1 ? 1 : 0, true)?.barber || null,   // (2026-12-23: the own hair while another person is on, for a pick that leaves it out; null until the engine has answered)
    costumeLeft:(h, n)=>{ S.h ||= h; return cosLeft(here(h), n === 1 ? 1 : 0); },   // 2026-12-23 BRIDGE (ROUND5 B1): costume pieces left out, by name
    undoable:(what, n)=>{ const k = n === 1 ? 1 : 0; return what === 'redo' ? S.redo[k].length > 0 : what === 'undo' ? S.hist[k].length > 0 : false; },   // 2026-12-23 BRIDGE: the studio's Undo / Redo
    tagged:(h, n, tag)=>{ const T = S.put[n === 1 ? 1 : 0]?.tag; return !!T && !!tag && T.tag === tag && T.ids.every(id=>wornIds(here(h), n).has(id)); }, side:n=>{ if ((n === 0 || n === 1) && n !== S.n) { S.n = n; bodyView(); S.key3d = ''; S.gear = ''; S.more = 0; S.msg = null; S.sub = ''; S.costume = false; S.qIn = ''; S.h?.tipClose?.(); } }   /* 2026-12-23 (#36: the studio's Lucia/Jason kept the other one's message and code card) */, words:lang=>lang && lang !== 'en' ? {...EN, ...(window.LookBuilderWords?.[lang] || {})} : EN, npcWords:()=>NPC_COPY, npcCode:Object.freeze({make:npcMake, read:npcRead}), at:AT, _state:S});
  // 2026-12-22 HOOK for Character Studio (ui/studio.js): the slots of the open character, as the rail lists them, so the studio's categories hold them all
  window.LookBuilderSlots = h => { S.h = h; const was = memo; memo = new Map(); try { return slots(h, S.n).map(s=>({key:s.key, sec:s.sec, cat:s.cat || '', kind:s.kind, ck:s.ck || '', label:s.label, view:s.view || '', n:s.tiles ? s.tiles.length : s.tats ? s.tats.length : 0})); } catch { return []; } finally { memo = was; } };
})();
