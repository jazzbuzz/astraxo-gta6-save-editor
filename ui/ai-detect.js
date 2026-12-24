// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// AI Detection (Trial, 2026-12-22; the owner: "a separate section ... they can upload the photo and it will give them exactly the code of
// the NPC", "all details about the NPC, the name, ... the storyline ... and her codes, everything"). Astra XO by JazzBuzz.
// A user drops, picks, pastes or takes a game photo. The face and clothes finder (window.DetectCore, ui/detect: it runs on this PC only;
// the demo and the tests use window.SaveDemoDetect, ui/ai-detect.demo.js, with the same shape) marks what it finds with boxes; a click
// on a box, or a box the user draws, gives the closest looks or pieces. A look opens its card (POST /api/npc_card {who, id}, engine/
// npc_card.py): name, story, where, missions behind a spoiler button, face, eyes, hair, every piece with picture, place and code,
// the NPC code, and Put this NPC on Jason / Lucia, Only the face and body / hair / clothes, Wear. A piece's card: POST /api/npc_card {piece}.
// ONE CLICK INTO THE GAME (the owner, 2026-12-22: "it detect the code of the NPC and everything ... we want to put it in game"): every
// person shown here has the button Put this NPC on Jason (a woman: on Lucia): ctx.npc.use, the Look builder's 'person': the figure
// wears the whole NPC and it is in the changes. WITHOUT A PHOTO (the owner: "all the NPCs, whatever you see"): Find an NPC by name,
// under the drop box and behind "Not the right one?" (POST /api/npc_card {find, part, who, start}, engine/npc_find.py: everybody we
// know). Of a few people only the clothes are known ('only': 'clothes'): their card says so and puts on the clothes.
// BY THEIR HASH CODE (a player: "an option to type hash codes for npc"; the owner: "he will put the hash and it will detect the NPC, or it
// will let him load it"): the same box takes a code (0x0036FEBB, the long one, the model's name, a mod menu's line, the code of a face or a
// piece): the answer then has 'code' (engine/npc_code.py): one plain line what it is, and the person with the one click. Each card tells
// the NPC's own codes ('hashes'), each with Copy.
// The photo never leaves the PC: it is drawn from a blob: address in an SVG <image> (never an img element), cut the same way, and
// handed to the finder as an ImageBitmap. Words: ui/ai-detect.locales.js. Looks: ui/ai-detect.css.
// app.js gives ctx {esc, icon, t, tv, render, request, blocked, toast, MOCK, lang, core, face(hash, who, look), picBox, npc:{use(who, look,
// {name, only}), copy}, faces:{on, show}, wear, open, who},
// draws page() as the section, hands clicks on data-action="ad..." to click(action, el) and input events to input(el). The photo
// itself (file box change, drop, paste with Ctrl+V, drawing a box) is wired here on the document, only while this page is shown.
// 2026-12-22 THE PICTURE OF THE PERSON YOU REALLY GET, one helper for this page and the Look builder: the 3D face when there and made of
// the head the look writes (no3d: engine look_proof_data.NO_3D via npc_card), else the story picture of our Characters page with its
// credit line (window.CharactersTab.credit; a picture without one is not shown, but the owner's own photos of Mandy and Hulk; never one
// that shows somebody else: the engine leaves those out), else nothing: the caller shows the initials. p {hash, pic, no3d}, face(hash) -> the 3D face's address or ''.
// -> {url, credit, kind: '3d' | 'story' | ''}
window.AIDetectPic = (p, face) => {
  const url = p?.hash && !p.no3d && typeof face === 'function' ? String(face(p.hash) || '') : '';
  if (/^blob:/.test(url)) return {url, credit:'', kind:'3d'};
  // 2026-12-23 (the lead saw "JH" for the JOH Hostess though Character Swap shows her picture): every picture of our own folder that the
  // engine gives a card (it gives only files of this build that show the person: npc_card.story_pic, look_proof BAD_PICS out) is shown,
  // with its credit line when one is known (Lord Demon, Demon, JOH Hostess and one more had none, so they showed letters only)
  const pic = String(p?.pic || ''), credit = typeof window.CharactersTab?.credit === 'function' ? window.CharactersTab.credit : null;
  if (/^(?:playas-mandy|characters\/[a-z0-9_]{2,24})\.webp$/.test(pic)) return {url:pic, credit:credit ? String(credit(pic) || '') : '', kind:'story'};
  return {url:'', credit:'', kind:''};
};
window.AIDetect = ctx => {
  const {esc, t, tv} = ctx;
  const WHO = ['lucia', 'jason'], WHO_NAME = ['Lucia', 'Jason'];
  // 2026-12-24 Custom Build (the owner: "name Lucia and Jason like female and male"): Female / Male on the chips and tags; a sentence keeps the name
  const SEX = n => { const v = t(n ? 'nlMale' : 'nlFemale'); return typeof v === 'string' && v && !/^nl(?:Fe)?[Mm]ale$/.test(v) ? v : WHO_NAME[n]; };
  const MAX_BYTES = 25 * 1024 * 1024, MIN_SIDE = 64, TOP = 8, MINI = 7, OTHER_GAP = 0.05;
  const PART_KINDS = ['head', 'eyewear', 'mask', 'ears', 'neck', 'top', 'outer', 'hands', 'wrist', 'bottom', 'shoes', 'bag', 'car', 'weapon', 'whole'];
  const PARTS = ['story', 'mission', 'monster', 'police', 'gang', 'club', 'shop', 'street'];
  const PLACES = ['top', 'jacket', 'bottoms', 'shoes', 'hat', 'glasses', 'necklace', 'watch', 'bracelet', 'rings', 'piercing', 'socks', 'headphones', 'gloves', 'swim', 'onepiece', 'armour', 'acc'];
  const MORE_SETS = ['weapons', 'cars', 'wheels', 'tattoos'];
  // picBox shows a clothes picture only when it is told it may (its 'credit'); 2026-12-22, the owner: the makers of the pictures are named
  // on GitHub only (NOTICE.md), never on the page, so no label here
  const PIC_OK = 'notice';
  // how often the face finder was right in our own tests (the lead fills these in from the newest measured run; null: the page says nothing)
  const RIGHT_IN_OUR_TESTS = {first:64, five:84, pictures:70};   // final half, corrected labels, SFace, hand box (BRAIN 2026-12-23)
  // two pictures of one person together (2026-12-23, DETECT2, SP helpers/detect2/two): final half, 26 people with two pictures, 80.8 / 88.5
  const RIGHT_WITH_TWO = {first:81, five:88, people:26};
  const MAX_FIND = 8000;                                 // letters the box takes (a mod menu's whole line)
  const S = {photo:null, busy:'', pct:null, err:'', boxes:[], sel:-1, tab:'who', sets:null, res:new Map(), card:null, spoil:false, draw:null, ver:0, seq:0, sure:null};
  const F = {q:'', part:'', who:'', list:[], total:0, parts:{}, code:null, all:0, have:null, busy:false, err:false, open:false};   // Find an NPC by name or hash code
  const cards = new Map(), pieces = new Map();
  let job = null;

  const x = (k, v) => esc(v ? tv(k, v) : t(k));
  const trial = () => `<em class="trial-chip">${esc(t('trialTag'))}</em>`;
  const ic = name => ctx.icon ? ctx.icon(name) : '';
  const whoNow = () => { const w = typeof ctx.who === 'function' ? ctx.who() : ctx.who; return w === 1 ? 1 : 0; };
  const blockedNow = () => !!(typeof ctx.blocked === 'function' && ctx.blocked());
  const core = () => ctx.MOCK ? window.SaveDemoDetect : (typeof ctx.core === 'function' ? ctx.core() : null);
  const shown = () => typeof document !== 'undefined' && !!document.getElementById?.('ad-page');
  const hex8 = s => /^[0-9a-f]{8}$/.test(String(s || ''));
  // (2026-12-23) a hat or glasses place the finder only measured from the face (maybe): "Look for a hat here", never "Hat" as if found
  const kindWord = b => b.own ? t('adBoxOwn') : b.face ? tv('adBoxFace', {n:b.n}) : b.maybe && (b.kind === 'head' || b.kind === 'eyewear') ? t('adLook_' + b.kind) : PART_KINDS.includes(b.kind) ? t('adK_' + b.kind) : b.kind;
  const placeWord = p => PLACES.includes(p) ? t('adPlace_' + p) : '';
  const letters = name => String(name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map(w=>w[0]).join('').toUpperCase();
  // a game file's name where no list has a plain one ('garment_s01_fullbodyromper_fr1_001_003'): its kind word, readable ('Romper')
  // 2026-12-23 (first-time users: "Jacketcardigan", "Shirtcrop"): the game's glued kind word made readable, kind last ("Cardigan jacket",
  // "Crop shirt"); a word that is a whole piece alone stays alone ("Sneakers"); an unknown rest stays as it is
  const KIND_W = [['basetops', 'top'], ['basebottoms', 'bottoms'], ['sweatshirt', 'sweatshirt'], ['tshirt', 'T-shirt'], ['tanktop', 'tank top'], ['shirt', 'shirt'],
    ['jacket', 'jacket'], ['hoodie', 'hoodie'], ['coat', 'coat'], ['gilet', 'gilet'], ['pants', 'pants'], ['shorts', 'shorts'], ['skirt', 'skirt'], ['dress', 'dress'],
    ['shoes', 'shoes'], ['boots', 'boots'], ['hat', 'hat'], ['helmet', 'helmet'], ['shades', 'sunglasses'], ['specs', 'glasses'], ['goggles', 'goggles'], ['masks', 'mask'],
    ['necklace', 'necklace'], ['bracelet', 'bracelet'], ['watch', 'watch'], ['gloves', 'gloves'], ['swimsuit', 'swimsuit'], ['fullbody', ''], ['socks', 'socks'], ['backpack', 'backpack']];
  const ALONE = {jeans:'Jeans', leggings:'Leggings', chinos:'Chinos', sneakers:'Sneakers', flipflops:'Flip-flops', brogues:'Brogues', loafers:'Loafers', sandals:'Sandals',
    romper:'Romper', bangle:'Bangle', blazer:'Blazer', polo:'Polo shirt', capcasual:'Casual cap', cap:'Cap', beanie:'Beanie', bandana:'Bandana'};
  const DESC = {crewneck:'crew neck', aviators:'aviator', courts:'court', sports:'sports', zip:'zip-up'};
  function readable(w) {
    const low = String(w || '').toLowerCase();
    if (!/^[a-z]{4,}$/.test(low)) return w;
    const k = KIND_W.find(([c])=>low.startsWith(c));
    if (!k) return w;
    const rest = low.slice(k[0].length), out = !rest ? k[1] : ALONE[rest] || (k[1] ? (DESC[rest] || rest) + ' ' + k[1] : DESC[rest] || rest);
    return out ? out[0].toUpperCase() + out.slice(1) : w;
  }
  const plain = n => { const m = /^(?:garment|bodypart|groom|stock)_s\d+_([a-z]+)_/.exec(String(n || '')); return m ? readable(m[1]) : /^[A-Za-z][a-z]{7,}$/.test(String(n || '')) ? readable(n) : n; };
  const fmtBox = b => b.map(v=>Math.round(v)).join(' ');

  // ---- requests: the engine, or the demo's stand-in (no request in demo mode) ----------------------------------------------
  function ask(body) {
    if (ctx.MOCK) return Promise.resolve().then(()=>{ const r = window.SaveDemoDetect?.card?.(body); if (!r || r.error) throw {code:r?.error || 'not_in_catalog'}; return r; });
    return ctx.request('npc_card', body);
  }
  function cardOf(who, id) {
    const key = who + '/' + id;
    let c = cards.get(key);
    if (!c) {
      c = {loading:true, data:null, err:''};
      cards.set(key, c);
      c.wait = ask({who, id}).then(r=>{ c.data = r.card; c.loading = false; ctx.render(); }, e=>{ c.err = e?.code || 'card'; c.loading = false; ctx.render(); });
    }
    return c;
  }
  function pieceOf(id, who) {
    let c = pieces.get(id);
    if (!c) {
      c = {loading:true, data:null, err:''};
      pieces.set(id, c);
      ask({piece:id, ...(who === 0 || who === 1 ? {who:WHO[who]} : {})}).then(r=>{ c.data = r.piece; c.loading = false; ctx.render(); }, e=>{ c.err = e?.code || 'card'; c.loading = false; ctx.render(); });
    }
    return c;
  }

  // ---- every NPC by name -----------------------------------------------------------------------------------------------------------
  // One question at a time: what is typed while an answer is on its way is asked when that answer is here (the newest text only)
  const wish = () => JSON.stringify([F.q.trim(), F.part, F.who]);
  function seek(more = false) {
    const key = wish(), start = more && F.have === key ? F.list.length : 0;
    if (F.busy || (!more && F.have === key)) return;
    F.busy = true; F.err = false;
    ask({find:F.q.trim(), part:F.part, who:F.who, start}).then(r=>{
      F.busy = false;
      if (key !== wish()) { seek(); return; }
      const f = r?.found || {}, list = Array.isArray(f.list) ? f.list : [];
      Object.assign(F, {list:start ? [...F.list, ...list] : list, total:Number(f.total) || 0, parts:f.parts || {}, code:f.code && typeof f.code === 'object' ? f.code : null, have:key});
      if (!F.q.trim() && !F.who && !F.part) F.all = F.total;
      ctx.render();
    }, ()=>{ F.busy = false; if (key !== wish()) { seek(); return; } Object.assign(F, {err:true, have:key, list:start ? F.list : [], code:start ? F.code : null}); ctx.render(); });
  }

  // ---- the photo --------------------------------------------------------------------------------------------------------------
  function stop() { if (job) { try { job.abort(); } catch { /* gone */ } job = null; } }
  function fresh() { stop(); job = typeof AbortController === 'function' ? new AbortController() : {signal:undefined, abort(){}}; return job; }
  function forget() {
    stop();
    if (S.photo?.url && typeof URL !== 'undefined' && URL.revokeObjectURL) { try { URL.revokeObjectURL(S.photo.url); } catch { /* not ours */ } }
    try { S.photo?.src?.close?.(); } catch { /* already closed */ }
    dropMore();
    Object.assign(S, {photo:null, busy:'', pct:null, err:'', boxes:[], sel:-1, tab:'who', res:new Map(), card:null, spoil:false, draw:null, alt:{}, anyway:-1, side:undefined, moreErr:''});
  }
  async function take(file) {
    if (!file) return false;
    forget();
    S.ver++;
    const v = S.ver;
    const type = String(file.type || '');
    if (type && !/^image\//.test(type)) { S.err = 'not_picture'; ctx.render(); return true; }
    if (Number(file.size) > MAX_BYTES) { S.err = 'too_big'; ctx.render(); return true; }
    let src = null;
    try {
      if (typeof createImageBitmap !== 'function') throw new Error('no decoder');
      src = await createImageBitmap(file);
    } catch { if (v === S.ver) { S.err = 'not_picture'; ctx.render(); } return true; }
    if (v !== S.ver) { try { src.close?.(); } catch { /* gone */ } return true; }
    const w = Number(src.width) || 0, h = Number(src.height) || 0;
    if (Math.min(w, h) < MIN_SIDE) { try { src.close?.(); } catch { /* gone */ } S.err = 'too_small'; ctx.render(); return true; }
    let url = '';
    try { url = URL.createObjectURL(file); } catch { url = ''; }
    S.photo = {src, w, h, url, name:String(file.name || '')};
    ctx.render();
    await scan(v);
    return true;
  }
  // ---- a second picture of the same person (2026-12-23): its face joins the first one's; nothing leaves the PC either -----------------
  function dropMore() {
    const m = S.more; S.more = null;
    if (!m) return;
    if (m.url && typeof URL !== 'undefined' && URL.revokeObjectURL) { try { URL.revokeObjectURL(m.url); } catch { /* not ours */ } }
    try { m.src?.close?.(); } catch { /* already closed */ }
  }
  const canMore = () => typeof core()?.matchMany === 'function';
  async function takeMore(file) {
    if (!file || !S.photo) return false;
    const v = S.ver, type = String(file.type || '');
    S.moreErr = '';
    if ((type && !/^image\//.test(type)) || Number(file.size) > MAX_BYTES) { S.moreErr = 'adErr_' + (Number(file.size) > MAX_BYTES ? 'too_big' : 'not_picture'); ctx.render(); return true; }
    let src = null;
    try { src = await createImageBitmap(file); } catch { if (v === S.ver) { S.moreErr = 'adErr_not_picture'; ctx.render(); } return true; }
    if (v !== S.ver) { try { src.close?.(); } catch { /* gone */ } return true; }
    let faces = [];
    S.busy = 'scanning'; ctx.render();
    try { faces = ((await core().scan(src))?.faces || []).filter(f=>okBox(f.box)).sort((a, b)=>(Number(b.score) || 0) - (Number(a.score) || 0)); } catch { faces = []; }
    S.busy = '';
    if (v !== S.ver) { try { src.close?.(); } catch { /* gone */ } return true; }
    if (!faces.length) { try { src.close?.(); } catch { /* gone */ } S.moreErr = 'adMoreNoFace'; ctx.render(); return true; }
    let url = '';
    try { url = URL.createObjectURL(file); } catch { url = ''; }
    dropMore();
    S.more = {src, w:Number(src.width) || 0, h:Number(src.height) || 0, url, box:faces[0].box.map(Number)};
    S.res = new Map([...S.res].filter(([k])=>!k.endsWith(':faces')));
    match();
    return true;
  }
  async function scan(v) {
    const c = core(), j = fresh();
    if (!c || typeof c.ready !== 'function') { S.err = 'detect_load'; S.busy = ''; ctx.render(); return; }
    S.busy = 'loading'; S.pct = null; S.err = ''; ctx.render();
    try {
      const r = await c.ready(p=>{ if (v !== S.ver) return; const pct = progress(p); if (pct !== S.pct) { S.pct = pct; ctx.render(); } });
      if (v !== S.ver) return;
      S.sets = r?.sets || {};
    } catch (e) { if (v === S.ver) { S.busy = ''; S.err = 'detect_load'; ctx.render(); } return; }
    S.busy = 'scanning'; ctx.render();
    let found;
    try { found = await c.scan(S.photo.src, {signal:j.signal}); } catch (e) { if (v === S.ver && e?.name !== 'AbortError') { S.busy = ''; S.err = 'scan'; ctx.render(); } return; }
    if (v !== S.ver) return;
    S.busy = '';
    const faces = (found?.faces || []).filter(f=>okBox(f.box)).map((f, i)=>({face:true, kind:'face', n:i + 1, box:f.box.map(Number), score:Number(f.score) || 0}));
    const parts = (found?.parts || []).filter(p=>okBox(p.box) && typeof p.kind === 'string').map(p=>({face:false, kind:p.kind, box:p.box.map(Number), score:Number(p.score) || 0, ...(faces[p.of] ? {of:p.of} : {}), ...(p.maybe ? {maybe:true} : {})}));
    S.boxes = [...faces, ...parts]; S.person = 0;
    if (faces.length && has('faces')) { S.tab = 'who'; pick(0); }
    else if (parts.length) { S.tab = has('clothes') ? 'clothes' : firstTab(); if (!faces.length && has('faces')) S.err = 'no_face'; pick(faces.length); }
    else { S.err = has('faces') ? 'no_face' : ''; S.tab = firstTab(); ctx.render(); }
  }
  // the finder's progress, as it gives it: a share (0..1), a percent, {pct} or {loaded, total}; null when it says none
  const progress = p => {
    const n = typeof p === 'number' ? (p <= 1 ? p * 100 : p) : p && Number.isFinite(Number(p.pct)) ? Number(p.pct) : p?.total > 0 ? p.loaded / p.total * 100 : NaN;
    return Number.isFinite(n) ? Math.max(0, Math.min(100, Math.round(n))) : null;
  };
  const okBox = b => Array.isArray(b) && b.length === 4 && b.every(Number.isFinite) && b[2] > 0 && b[3] > 0;
  const has = set => Number(S.sets?.[set]) > 0;
  const tabs = () => [['who', has('faces')], ['clothes', has('clothes')], ['hair', has('hair')], ['more', MORE_SETS.some(has)]].filter(([, on])=>on).map(([id])=>id);
  const firstTab = () => tabs()[0] || 'who';

  // ---- boxes and matches ------------------------------------------------------------------------------------------------------
  function setsFor(b, tab) {
    if (tab === 'who') return has('faces') ? ['faces'] : [];
    if (tab === 'clothes') return has('clothes') ? ['clothes'] : [];
    if (tab === 'hair') return has('hair') ? ['hair'] : [];
    const want = b.kind === 'car' ? ['cars', 'wheels'] : b.kind === 'weapon' ? ['weapons'] : b.own ? MORE_SETS : ['tattoos'];
    return want.filter(has);
  }
  function boxFor(b, set) {       // hair: the face's box, grown up and to the sides (the hair sits around the face)
    if (set !== 'hair' || !b.face) return b.box;
    const [bx, by, bw, bh] = b.box, W = S.photo.w, H = S.photo.h;
    const nx = Math.max(0, bx - bw * .35), ny = Math.max(0, by - bh * .6);
    return [nx, ny, Math.min(W - nx, bw * 1.7), Math.min(H - ny, bh * 1.5)];
  }
  function pick(i) {
    if (!S.photo || !S.boxes[i]) return;
    S.sel = i; S.card = null; S.spoil = false;
    const b = S.boxes[i];
    if (b.face && !b.own) S.person = i; else if (b.of !== undefined) S.person = b.of;
    if (b.face && S.tab === 'clothes') S.tab = 'who';
    if (!b.face && S.tab === 'who') S.tab = has('clothes') && b.kind !== 'car' && b.kind !== 'weapon' ? 'clothes' : MORE_SETS.some(has) ? 'more' : S.tab;
    match();
  }
  async function match() {
    const b = S.boxes[S.sel];
    if (!b || !S.photo) { ctx.render(); return; }
    const sets = setsFor(b, S.tab), c = core();
    const todo = sets.filter(set=>!S.res.has(key(S.sel, set)));
    if (!todo.length || !c) { ctx.render(); return; }
    const v = S.ver, j = fresh(), sel = S.sel;
    S.busy = 'matching'; ctx.render();
    for (const set of todo) {
      let r;
      const w = set === 'clothes' && (S.side === 0 || S.side === 1) ? S.side : set === 'clothes' || set === 'hair' ? personWho() : undefined;
      const mix = set === 'faces' && S.more && b.face && typeof c.matchMany === 'function';
      try { r = mix ? await c.matchMany([{source:S.photo.src, box:b.box}, {source:S.more.src, box:S.more.box}], {top:TOP, signal:j.signal})
        : await c.match(S.photo.src, {set, box:boxFor(b, set), kind:b.face || b.own ? undefined : b.kind, ...(w === 0 || w === 1 ? {who:w} : {}), top:set === 'clothes' ? 2 * TOP : TOP, signal:j.signal}); }
      catch (e) { if (e?.name === 'AbortError' || v !== S.ver) return; r = {list:[], err:true}; }
      if (v !== S.ver) return;
      const got = (r?.list || []).filter(m=>m && m.id).slice(0, set === 'clothes' ? 2 * TOP : TOP);     // (clothes: twice as many, sorted below)
      if (WHO.includes(r?.player)) got.player = r.player;        // the face is Lucia's or Jason's own: said so, never named as an NPC
      if (set === 'faces' && r?.face === false) got.noFace = true;
      if (mix) got.mix = true;
      if (set === 'clothes' && r?.seen === true && b.maybe) b.maybe = false;   // (2026-12-23) the hat place's match passed the measured limit: "Hat"   // (2026-12-23) the finder saw no face in the box (a wall, a hoodie)
      S.res.set(key(sel, set), got);
    }
    S.busy = '';
    ctx.render();
  }
  const key = (i, set) => i + ':' + set;
  // whose clothes to look among: Lucia's or Jason's own when the face is theirs, else the side of a face the finder is not unsure of
  // (2026-12-22, live: a photo of Jason gave Lucia's jackets first); unknown: both
  function personWho() {
    const L = S.res.get(key(S.person ?? 0, 'faces'));
    if (L?.player) return WHO.indexOf(L.player);
    return L?.[0] && L[0].sure !== 'low' && (L[0].who === 0 || L[0].who === 1) ? L[0].who : undefined;
  }

  // ---- what the page shows -----------------------------------------------------------------------------------------------------
  function page() {
    const p = S.photo, card = !p && S.card;       // (a card opened from the list by name stands alone, its Back shows the list again)
    return `<section class="ad" id="ad-page" aria-labelledby="ad-title" data-who="${S.card ? S.card.who : WHO[whoNow()]}">
      <header class="ad-bar"><h2 class="ad-title" id="ad-title">${ic('sparkle')}<span>${x('adName')}</span></h2>${trial()}${p || card ? '' : howTabs()}<span class="ad-grow"></span>
        ${p || S.err ? `<button type="button" class="ad-btn" data-action="adReset" id="ad-reset">${ic('refresh')}${x('adStart')}</button>` : ''}</header>
      ${p || card ? '' : dropBox()}
      ${status()}
      ${err()}
      ${p ? work() : card ? cardView() : findBox()}
    </section>`;
  }
  // 2026-12-23 SMALL TABS (the owner: "why I have to get all these texts ... Why don't you make them like very like in a small tabs? We can click
  // them, they will show"): ui/info-tabs.js, all closed. The photo box and the list of people come first
  const steps = () => `<ol id="ad-steps">${[t('adStep1'), tv('adStep2', {put:tv('adPut', {who:WHO_NAME[1]})}), tv('adStep3', {button:t('generate')})].map(s=>`<li>${esc(s)}</li>`).join('')}</ol>`;
  function howTabs() {
    const list = [{k:'how', icon:ic('info'), title:t('ostHow'), body:`<p>${x('adIntro')}</p>${steps()}${F.all ? `<p>${x('adFindLead', {n:F.all})}</p>` : ''}`},
      {k:'photo', icon:ic('shield'), title:t('adYourPhoto'), body:`<p>${x('adPrivate')}</p><p class="ad-small ad-paste">${x('adPasteHint')}</p>`}];
    return window.InfoTabs ? window.InfoTabs.html('ai', list, {label:t('ostHow')}) : list.map(y=>y.body).join('');
  }
  function dropBox() {
    return `<div class="ad-drop${S.over ? ' over' : ''}" id="ad-drop" role="group" aria-labelledby="ad-drop-t">
      <span class="ad-drop-ico" aria-hidden="true">${ic('upload')}</span>
      <p class="ad-drop-t" id="ad-drop-t">${x('adDrop')}</p>
      <div class="ad-drop-btns">
        <label class="ad-btn main" for="ad-file">${ic('folder')}${x('adChoose')}</label>
        <input class="ad-file" type="file" id="ad-file" accept="image/png,image/jpeg,image/webp,image/*" aria-label="${x('adChoose')}">
        <label class="ad-btn ad-cam" for="ad-cam">${ic('phone')}${x('adCamera')}</label>
        <input class="ad-file" type="file" id="ad-cam" accept="image/*" capture="environment" aria-label="${x('adCamera')}">
      </div>
    </div>`;
  }
  function status() {
    // (2026-12-23, measured live: the files are in at 0.4 s, then the PC's own test takes about 3 s, which showed as "100 %" standing still)
    const say = S.busy === 'loading' ? (S.pct === null ? t('adLoading') : S.pct >= 100 ? t('adLoadingCheck') : tv('adLoadingPct', {pct:S.pct})) : S.busy === 'scanning' ? t('adScanning') : S.busy === 'matching' ? t('adMatching') : '';
    return `<p class="ad-status${say ? ' on' : ''}" id="ad-status" role="status" aria-live="polite">${say ? `<span class="ad-spin" aria-hidden="true"></span>${esc(say)}` : ''}</p>`;
  }
  function err() {
    if (!S.err) return '';
    const tips = S.err === 'no_face' ? `<p class="ad-tips">${x('adTips')}</p>` : '';
    const again = S.err === 'detect_load' || S.err === 'scan' ? `<button type="button" class="ad-btn small" data-action="adRetry" id="ad-retry">${x('adRetry')}</button>` : '';
    return `<div class="ad-err${S.err === 'no_face' ? ' soft' : ''}" id="ad-err" role="alert" data-err="${esc(S.err)}">${ic('alert')}<div><p>${x('adErr_' + S.err)}</p>${tips}</div>${again}</div>`;
  }
  const mine = b => b.of === undefined || b.of === S.person;        // the clothes of the person looked at (the finder may find several)
  const boxShown = (b, i) => i === S.sel || b.face || b.own || (mine(b) && (b.of === undefined || S.tab === 'clothes'));
  function work() {
    const p = S.photo, sel = S.boxes[S.sel];
    const rects = S.boxes.map((b, i)=>!boxShown(b, i) ? '' : `<rect class="ad-box${b.face ? ' face' : ''}${b.own ? ' own' : ''}${b.maybe ? ' maybe' : ''}${i === S.sel ? ' on' : ''}" x="${b.box[0]}" y="${b.box[1]}" width="${b.box[2]}" height="${b.box[3]}" data-action="adBox" data-i="${i}"><title>${esc(kindWord(b))}</title></rect>`).join('');
    const chips = S.boxes.map((b, i)=>!mine(b) ? '' : `<button type="button" class="ad-chip${b.face ? ' face' : ''}${b.maybe ? ' maybe' : ''}${i === S.sel ? ' on' : ''}" data-action="adBox" data-i="${i}" id="ad-chip-${i}" aria-pressed="${i === S.sel}" aria-label="${esc(tv('adBoxPick', {what:kindWord(b)}))}">${ic(b.face ? 'user' : b.kind === 'car' ? 'car' : b.kind === 'weapon' ? 'weapon' : 'shirt')}${esc(kindWord(b))}</button>`).join('');
    return `<div class="ad-work">
      <div class="ad-left">
        <div class="ad-stage-wrap"><svg class="ad-stage" id="ad-stage" viewBox="0 0 ${p.w} ${p.h}" role="img" aria-label="${x('adPhotoLabel')}">${p.url ? `<image href="${esc(p.url)}" width="${p.w}" height="${p.h}"/>` : ''}${rects}<rect class="ad-box drawing" id="ad-draw" x="0" y="0" width="0" height="0" visibility="hidden"/></svg></div>
        <div class="ad-found"><h3 class="ad-h3">${x('adFound')}</h3>${chips ? `<div class="ad-chips">${chips}</div><p class="ad-small">${x('adDrawHint')}</p>` : `<p class="ad-small">${x('adNoBoxes')}</p>`}</div>
      </div>
      <div class="ad-right">${S.card ? cardView() : results(sel) + orFind()}</div>
    </div>`;
  }
  function tabBar() {
    const list = tabs();
    if (list.length < 2) return '';
    const name = {who:'adTabWho', clothes:'adTabClothes', hair:'adTabHair', more:'adTabMore'};
    return `<div class="ad-tabs" role="tablist" aria-label="${x('adTabsLabel')}">${list.map(id=>`<button type="button" role="tab" class="ad-tab${S.tab === id ? ' on' : ''}" id="ad-tab-${id}" data-action="adTab" data-tab="${id}" aria-selected="${S.tab === id}" aria-controls="ad-res">${x(name[id])}</button>`).join('')}</div>`;
  }
  function results(b) {
    let body = '';
    if (!b) body = '';
    else {
      const sets = setsFor(b, S.tab);
      if (!sets.length) body = `<p class="ad-small">${x('adNoSet')}</p>`;
      else if (sets.some(set=>!S.res.has(key(S.sel, set)))) body = '';
      else if (S.tab === 'who') body = whoView(b, S.res.get(key(S.sel, 'faces')));
      else body = sets.map(set=>itemsView(b, set, S.res.get(key(S.sel, set)))).join('');
    }
    return `${tabBar()}<div class="ad-res" id="ad-res" role="tabpanel" aria-labelledby="ad-tab-${S.tab}">${body}</div>`;
  }
  function crop(b, cls = 'ad-crop') {
    const p = S.photo, m = .15, [bx, by, bw, bh] = b.box, side = Math.max(bw, bh) * (1 + 2 * m), cx = bx + bw / 2, cy = by + bh / 2;
    return `<svg class="${cls}" viewBox="${fmtBox([cx - side / 2, cy - side / 2, side, side])}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${p.url ? `<image href="${esc(p.url)}" width="${p.w}" height="${p.h}"/>` : ''}</svg>`;
  }
  const picOf = c => window.AIDetectPic(c || {}, h=>typeof ctx.face === 'function' ? ctx.face(h, c.who, c.look || c.id) : '');
  const picCredit = c => { const P = picOf(c); return P.credit ? `<small class="ad-pic-credit">${esc(P.credit)}</small>` : ''; };
  function facePic(c, name, cls = 'ad-face', credit = true) {
    const P = picOf(c);
    return `<span class="${cls}" data-pic="${P.kind || 'none'}"><b>${esc(letters(name))}</b>${P.url ? `<svg viewBox="0 0 64 64" aria-hidden="true"><image href="${esc(P.url)}" width="64" height="64" preserveAspectRatio="xMidYMid slice"/></svg>` : ''}</span>${credit && P.credit ? `<small class="ad-pic-credit">${esc(P.credit)}</small>` : ''}`;
  }
  const meter = m => `<span class="ad-meter ${esc(m.sure || 'low')}" role="img" aria-label="${esc(t('adSureWord'))}"><i style="width:${Math.round(Math.max(.06, Math.min(.96, Number(m.score) || 0)) * 100)}%"></i></span>`;
  const lookWho = m => m.who === 0 || m.who === 1 ? WHO[m.who] : WHO[whoNow()];
  // 2026-12-22 one face, several looks (the finder's groups: the same head under more names, their scores the same) and the same card
  // twice (a look whose head a story look has now): shown as one, with "Also as close" and the names, and the user picks which one
  function grouped(list) {
    const out = [], seen = new Set();
    for (const m of list) {
      const w = lookWho(m), at = cards.get(w + '/' + m.id)?.data, key = w + '/' + (at?.id || m.id);
      if (seen.has(key)) continue;
      seen.add(key);
      const g = out.at(-1);
      if (g && g.score === m.score && g.sure === m.sure && lookWho(g.list[0]) === w && !m.known === !g.list[0].known) g.list.push(m);
      else out.push({score:m.score, sure:m.sure, list:[m]});
    }
    return out;
  }
  const altOf = g => g.list[Math.min(g.list.length - 1, Math.max(0, Number(S.alt?.[S.sel + ':' + g.list[0].id]) || 0))];
  function alsoChips(g, id) {
    if (g.list.length < 2) return '';
    const on = altOf(g);
    return `<div class="ad-also" id="${esc(id)}" role="group" aria-label="${x('adAlsoClose')}"><small>${x('adAlsoClose')}</small>${g.list.map((m, i)=>{ const nm = cardOf(lookWho(m), m.id).data?.name || m.id;
      return `<button type="button" class="ad-chip${m === on ? ' on' : ''}" data-action="adAlt" data-k="${esc(S.sel + ':' + g.list[0].id)}" data-i="${i}" id="${esc(id)}-${i}" aria-pressed="${m === on}">${esc(nm)}</button>`; }).join('')}</div>`;
  }
  // "Compare the two pictures yourself" only with a picture to compare; else how to get one (the face pictures are off)
  const compareLine = c => picOf(c).kind ? `<p class="ad-small">${x('adCompare')}</p>` : ctx.faces?.on?.() === false ? `<p class="ad-small" id="ad-compare-off">${x('adCompareOff', {button:t('adFacesOn')})}</p>` : '';
  // 2026-12-23 one name on both sides (a man and a woman of the same street look, "Tattoo Patron KL" twice): told apart
  function twoSides(rows) {
    const seen = new Map();
    for (const r of rows) { const nm = String(r.name || ''), w = r.who; if (!seen.has(nm)) seen.set(nm, new Set()); seen.get(nm).add(w); }
    return new Set([...seen].filter(([, ws])=>ws.size > 1).map(([nm])=>nm));
  }
  const sided = (r, two) => two.has(String(r.name || '')) ? tv(r.who === 'jason' ? 'adMan' : 'adWoman', {name:r.name}) : r.name;
  const rateLine = (two = false) => { if (two) { const T = RIGHT_WITH_TWO; return `<p class="ad-small ad-rate" id="ad-rate">${x('adRate2', {first:T.first, five:T.five, n:T.people})}</p>`; } const R = RIGHT_IN_OUR_TESTS; return R && R.first > 0 && R.five > 0 ? `<p class="ad-small ad-rate" id="ad-rate">${x('adRate', {first:R.first, five:R.five, n:R.pictures || 0})}</p>` : ''; };
  // 2026-12-23 (first-time users: a box on a plain wall or a hoodie listed "closest faces" with Put this NPC on): the user's own box
  // with no face in it says so, and offers the clothes of that box; the closest faces stay one quiet click away (nothing is cut)
  const noFaceHere = (b, list) => b.own && list?.noFace && !list.player && !list.some(m=>m.known) && S.anyway !== S.sel;
  function noFaceView(b) {
    return `<div class="ad-who"><p class="ad-say low" id="ad-say" data-noface="1">${x('adNoFaceBox')}</p><div class="ad-best low"><figure class="ad-cmp">${crop(b)}<figcaption>${x('adYourPhoto')}</figcaption></figure></div>
      <p class="ad-small">${x('adNoFaceBoxSay')}</p><div class="ad-acts">${has('clothes') ? `<button type="button" class="ad-btn main" data-action="adOwnClothes" id="ad-own-clothes">${ic('shirt')}${x('adLookClothes')}</button>` : ''}
      <button type="button" class="ad-btn small" data-action="adAnyway" id="ad-anyway">${ic('user')}${x('adFacesAnyway')}</button></div></div>`;
  }
  // 2026-12-23 (first-time users saw 'ped_ba4b05ee' first, the names seconds later): a calm "Comparing…" until every name is here
  const waitNames = list => list.slice(0, TOP).map(m=>cardOf(lookWho(m), m.id)).some(c=>c.loading);
  const waiting = () => `<p class="ad-status on" role="status" id="ad-names-wait"><span class="ad-spin" aria-hidden="true"></span>${x('adMatching')}</p>`;
  // not "very likely": one quiet line and a button for a second picture of the same person; with it, both pictures as chips (x: out)
  function moreBox(sure, list) {
    if ((list.player && !S.more) || !canMore()) return '';     // (with a second picture its chips stay, so it can always be taken out)
    const err = S.moreErr ? `<p class="ad-small ad-more-err" id="ad-more-err" role="alert">${x(S.moreErr)}</p>` : '';
    if (S.more) {
      const pic = (url, w, h, box) => { const [bx, by, bw, bh] = box, sd = Math.max(bw, bh) * 1.3; return `<svg class="ad-more-pic" viewBox="${fmtBox([bx + bw / 2 - sd / 2, by + bh / 2 - sd / 2, sd, sd])}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${url ? `<image href="${esc(url)}" width="${w}" height="${h}"/>` : ''}</svg>`; };
      const b = S.boxes[S.sel];
      return `<div class="ad-more" id="ad-more" role="group" aria-label="${x('adMorePics')}"><small>${x('adMorePics')}</small>
        <span class="ad-more-chip">${b ? pic(S.photo.url, S.photo.w, S.photo.h, b.box) : ''}</span>
        <span class="ad-more-chip">${pic(S.more.url, S.more.w, S.more.h, S.more.box)}<button type="button" class="ad-more-x" data-action="adMoreOff" id="ad-more-off" aria-label="${x('adMoreOff')}" title="${x('adMoreOff')}">×</button></span></div>${err}`;
    }
    if (sure === 'high') return err;
    return `<div class="ad-more" id="ad-more"><p class="ad-small">${x('adMoreLine')}</p><label class="ad-btn small" for="ad-file2" id="ad-more-add">${ic('upload')}${x('adMoreAdd')}</label>
      <input class="ad-file" type="file" id="ad-file2" accept="image/png,image/jpeg,image/webp,image/*" aria-label="${x('adMoreAdd')}"></div>${err}`;
  }
  function whoView(b, list) {
    if (noFaceHere(b, list)) return noFaceView(b);
    if (!list?.length) return `<p class="ad-none">${x('adNothing')}</p>`;
    if (!list.player && waitNames(list)) return waiting();
    const G = grouped(list), g0 = G[0], best = altOf(g0), sure = ['high', 'mid', 'low'].includes(g0.sure) ? g0.sure : 'low';
    const c = cardOf(lookWho(best), best.id), name = c.data?.name || best.id;
    const head = list.player ? tv('adPlayer', {who:WHO_NAME[WHO.indexOf(list.player)]}) : sure === 'high' ? tv('adSureHigh', {name}) : sure === 'mid' ? tv('adSureMid', {name}) : t('adSureLow');
    // 2026-12-23 (first-time users: a clear man got a woman first, the right one only a small row): when no answer is "very likely",
    // the best one of the other side, if its score is close (0.05), as a full card with its picture and the one click. (A man / woman
    // tie-break from the face numbers was measured and left out: where it is really sure it moved 0 of 150 answers; SP detect2/two/sex.py)
    const side0 = lookWho(best), oi = sure === 'high' || list.player ? -1 : G.findIndex((g, i)=>i > 0 && lookWho(altOf(g)) !== side0 && Number(g.score) >= Number(g0.score) - OTHER_GAP);
    const rest = (sure === 'low' ? G : G.slice(1)).filter(g=>g !== G[oi]).slice(0, sure === 'low' ? MINI + 1 : MINI);
    const otherBox = oi < 0 ? '' : (() => { const m = altOf(G[oi]), w = lookWho(m), oc = cardOf(w, m.id), r = oc.data || {who:w, id:m.id, name:m.id};
      return `<div class="ad-best ad-other" id="ad-other"><p class="ad-small ad-other-h">${x(w === 'jason' ? 'adOtherMan' : 'adOtherWoman')}</p>
        <figure class="ad-cmp">${facePic(r, r.name, 'ad-face big')}<figcaption>${esc(r.name)}</figcaption></figure>
        <div class="ad-best-info"><b class="ad-name">${esc(r.name)}</b>${oc.data ? partChip(oc.data) : ''}${meter(m)}
          <div class="ad-acts">${oc.data ? useBtn(oc.data, 'ad-use-other', 'main') : ''}<button type="button" class="ad-btn" data-action="adOpen" data-who="${esc(w)}" data-id="${esc(m.id)}" id="ad-open-other">${ic('list')}${x('adOpenCard')}</button></div></div></div>`; })();
    const bestBox = sure === 'low' ? '' : `<div class="ad-best">
        <figure class="ad-cmp">${crop(b)}<figcaption>${x('adYourPhoto')}</figcaption></figure>
        <figure class="ad-cmp">${facePic(c.data || {who:lookWho(best), id:best.id}, name, 'ad-face big')}<figcaption>${esc(name)}</figcaption></figure>
        <div class="ad-best-info">
          <b class="ad-name">${esc(name)}</b>${c.data ? partChip(c.data) : ''}
          ${meter(best)}
          ${alsoChips(g0, 'ad-also-best')}
          ${c.data?.story?.line ? `<p class="ad-line">${esc(c.data.story.line)}</p>` : ''}
          ${c.err ? `<p class="ad-small">${x('adErr_' + errKey(c.err))}</p>` : ''}
          <div class="ad-acts">${c.data ? useBtn(c.data, 'ad-use-best', 'main') : ''}
          <button type="button" class="ad-btn" data-action="adOpen" data-who="${esc(lookWho(best))}" data-id="${esc(best.id)}" id="ad-open-best">${ic('list')}${x('adOpenCard')}</button></div>
          ${c.data ? putSay(c.data) : ''}
        </div>
      </div>${compareLine(c.data || {who:lookWho(best), id:best.id})}`;
    const rows = rest.map(g=>{ const m = altOf(g), mc = cardOf(lookWho(m), m.id); return mc.data || {who:lookWho(m), id:m.id, name:m.id}; }), two = twoSides(rows);
    const minis = rest.map((g, i)=>tile({...rows[i], name:sided(rows[i], two)}, 'ad-m-' + i, meter(altOf(g)), alsoChips(g, 'ad-also-' + i))).join('');
    return `<div class="ad-who"><p class="ad-say ${sure}" id="ad-say">${esc(head)}</p>${rateLine(!!list.mix)}${moreBox(sure, list)}${facesAsk()}${bestBox}${otherBox}
      ${minis ? `${sure === 'low' ? `<div class="ad-best low">${`<figure class="ad-cmp">${crop(b)}<figcaption>${x('adYourPhoto')}</figcaption></figure>`}</div>` : `<h4 class="ad-h4">${x('adOthers')}</h4>`}<div class="ad-minis">${minis}</div>` : ''}</div>`;
  }
  // one person: the picture and the name open the card, the button under them puts the person on in one click
  function tile(r, id, more = '', under = '') {
    return `<div class="ad-mini"><button type="button" class="ad-mini-open" data-action="adOpen" data-who="${esc(r.who)}" data-id="${esc(r.id)}" id="${esc(id)}" aria-label="${esc(tv('adCodeOf', {name:r.name}) + '. ' + t('adOpenCard'))}">${facePic(r, r.name, 'ad-face', false)}<span class="ad-mini-t"><b>${esc(r.name)}</b>${more}${picCredit(r)}</span></button>${useBtn(r, id + '-use', 'small')}${under}</div>`;
  }
  function findBox() {
    seek();
    const pick = (kind, v, on, label, k) => `<button type="button" class="ad-chip${on ? ' on' : ''}" data-action="${kind}" data-v="${esc(v)}" id="ad-find-${kind === 'adFindWho' ? 'w' : 'p'}-${v || 'all'}" aria-pressed="${on}">${esc(label)}${k === undefined ? '' : ` <small>${k}</small>`}</button>`;
    const all = Object.values(F.parts).reduce((a, b)=>a + (Number(b) || 0), 0), left = F.total - F.list.length;
    const chips = [pick('adFindPart', '', !F.part, t('adFindAll'), all), ...PARTS.filter(p=>F.parts[p] || F.part === p).map(p=>pick('adFindPart', p, F.part === p, t('adPart_' + p), F.parts[p] || 0))].join('');
    const who = WHO.map((w, n)=>pick('adFindWho', w, F.who === w, SEX(n))).join('');
    const code = !F.err && F.have !== null ? F.code : null, short = F.q.trim().length > 60 ? F.q.trim().slice(0, 58) + '…' : F.q.trim();
    const two = twoSides(F.list);
    const list = F.list.length ? `<div class="ad-minis" id="ad-find-list">${F.list.map((r, i)=>tile({...r, name:sided(r, two)}, 'ad-f-' + i, partChip({story:{part:r.part}}))).join('')}</div>${left > 0 ? `<button type="button" class="ad-btn" data-action="adFindMore" id="ad-find-more">${x('adFindMore', {n:left})}</button>` : ''}` : '';
    const body = F.err ? `<div class="ad-err" role="alert">${ic('alert')}<div><p>${x('adFindErr')}</p></div><button type="button" class="ad-btn small" data-action="adFindAgain" id="ad-find-again">${x('adRetry')}</button></div>`
      : F.have === null ? `<p class="ad-status on"><span class="ad-spin" aria-hidden="true"></span>${x('adCardLoading')}</p>`
      : code ? codeView(code, list) : list || `<p class="ad-none" role="status">${x('adFindNone', {q:short})}</p>`;
    return `<section class="ad-find" id="ad-find" aria-labelledby="ad-find-h"><h3 class="ad-find-h" id="ad-find-h">${ic('search')}${x('adFindH')}</h3>
      <input type="search" class="ad-find-q" id="ad-find-q" value="${esc(F.q)}" maxlength="${MAX_FIND}" placeholder="${x('adFindPh')}" aria-label="${x('adFindH')}" autocomplete="off" spellcheck="false">
      ${code ? '' : `<div class="ad-find-chips"><div class="ad-chips">${chips}</div><div class="ad-chips">${who}</div></div>`}${F.list.length ? facesAsk() : ''}${body}</section>`;
  }
  // what a typed code is, in one line, and whom it leads to: one person large, with the one click; several as in the list
  const hx = h => h ? '0x' + String(h).toUpperCase() : '';
  const codeRows = (c, id) => [['adHash', hx(c?.h8)], ['adHashLong', hx(c?.h16)], ['adModel', c?.model || '']].filter(([, v])=>v).map(([k, v])=>`<div class="ad-row"><dt>${x(k)}</dt><dd><code>${esc(v)}</code>${copyBtn(v, id + '-' + k.slice(2).toLowerCase())}</dd></div>`).join('');
  // 2026-12-23 a street person players exported (engine/crowd.py: model + look = the whole set): the code's 'people'. Each one that can
  // go on gets the one click (app.js sends an 'x_' id to Character Swap's own card); one that can't says why and offers the look with
  // the same head ("Looks like")
  function crowdView(c) {
    const P = Array.isArray(c?.people) ? c.people.filter(p=>p && WHO.includes(p.who) && /^x_[0-9a-f]+_\d+$/.test(String(p.id || ''))) : [];
    if (!P.length) return '';
    return `<div class="ad-crowd" id="ad-crowd">${P.map((p, i)=>p.offer ? `<div class="ad-minis">${tile({who:p.who, id:p.id, name:p.name}, 'ad-cr-' + i, partChip({story:{part:'street'}}))}</div>`
      : `<p class="ad-small" id="ad-cr-no-${i}">${esc(tv('adCrowdNo', {name:p.name}))}</p>${p.shares ? `<p class="ad-small">${x('adLooksLike')}</p><div class="ad-minis">${tile({...(cardOf(p.who, p.shares).data || {}), who:p.who, id:p.shares, name:cardOf(p.who, p.shares).data?.name || p.shares}, 'ad-cr-like-' + i)}</div>` : ''}`).join('')}</div>`;
  }
  // (2026-12-23) a code of the other character than the chosen "For ..." chip: whose it is; the one click goes to that character
  function codeView(c, list) {
    const n = Number(c.total) || 0, one = n === 1 && F.list.length === 1 && c.kind !== 'known' ? F.list[0] : null, npc = c.name || c.model || '';
    const say = c.kind === 'npc' ? (n > 1 ? tv('adCodeSome', {n}) : c.same && npc && npc !== one?.name ? tv('adCodeSame', {npc, name:one?.name || ''}) : tv('adCodeNpc', {name:one?.name || npc}))
      : c.kind === 'face' ? t('adCodeFace') : c.kind === 'piece' ? (c.piece ? tv('adCodePiece', {piece:c.piece, n}) : tv('adCodePart', {n})) : c.kind === 'list' ? t('adCodeList')
      : c.kind === 'player' ? tv('adCodePlayer', {who:npc}) : c.kind === 'known' ? t('adCodeKnown') : c.kind === 'left' ? t('adCodeLeft') : t('adCodeNone');
    const rows = c.kind === 'npc' || c.kind === 'known' ? codeRows(c, 'ad-fc') : '', me = one ? cardOf(one.who, one.id).data : null;
    const big = !one ? '' : `<div class="ad-best one" id="ad-find-one"><figure class="ad-cmp">${facePic(one, one.name, 'ad-face big')}</figure><div class="ad-best-info"><b class="ad-name">${esc(one.name)}</b>${partChip({story:{part:one.part}})}
        ${F.who && WHO.includes(one.who) && one.who !== F.who ? `<p class="ad-small ad-side" id="ad-find-side">${x(one.who === 'jason' ? 'adSideMan' : 'adSideWoman')}</p>` : ''}
        ${me?.story?.line ? `<p class="ad-line">${esc(me.story.line)}</p>` : ''}<div class="ad-acts">${useBtn(one, 'ad-f-0-use', 'main')}<button type="button" class="ad-btn" data-action="adOpen" data-who="${esc(one.who)}" data-id="${esc(one.id)}" id="ad-f-0">${ic('list')}${x('adOpenCard')}</button></div>${putSay(one)}</div></div>`;
    return `<p class="ad-say ${['none', 'known', 'left'].includes(c.kind) ? 'mid' : 'high'}" id="ad-code-say" role="status" data-kind="${esc(c.kind)}">${esc(say)}</p>${big}${crowdView(c)}${rows ? `<dl class="ad-rows" id="ad-code-rows">${rows}</dl>` : ''}
      ${!big && list ? (c.kind === 'known' ? `<h4 class="ad-h4">${x('adCodeNear')}</h4>` : '') + list : ''}`;
  }
  const orFind = () => `<div class="ad-or"><button type="button" class="ad-btn" data-action="adFindOpen" id="ad-find-open" aria-expanded="${F.open}">${ic('search')}${x('adFindOr')}</button>${F.open ? '' : `<p class="ad-small">${x('adFindWhy')}</p>`}${F.open ? findBox() : ''}</div>`;
  // the pictures of the faces come from the internet (the same switch as the 3D figure): asked for where they help to compare
  const facesAsk = () => ctx.faces?.on?.() === false ? `<div class="ad-faces" id="ad-faces"><button type="button" class="ad-btn small" data-action="adFacesOn" id="ad-faces-on">${ic('user')}${x('adFacesOn')}</button><small>${x('adFacesSay')}</small></div>` : '';
  const errKey = c => ['npc_hidden', 'not_in_catalog', 'bad_request'].includes(c) ? c : 'card';
  // 2026-12-23 (first-time users: a hoodie gave only pieces Jason can't show, a man got only Lucia's): the pieces of the person's own
  // side first, then the ones that can be worn, those that can't at the end (nothing is cut); a calm "Comparing…" until every name is here
  const coded = m => m.style !== true && hex8(m.id);
  // whose side the face leans to when no answer is sure: 7 or more of the first 8 faces on one side (measured 2026-12-23 on BRAIN's
  // tune half: 49 of 50 such photos right; it only sorts, it never hides the other side's pieces)
  function personLean() {
    const w = personWho();
    if (w === 0 || w === 1) return w;
    const L = (S.res.get(key(S.person ?? 0, 'faces')) || []).slice(0, 8);
    if (L.length < 8) return undefined;
    const men = L.filter(m=>m.who === 1).length;
    return men >= 7 ? 1 : men <= 1 ? 0 : undefined;
  }
  function sortItems(list) {
    const me = S.side === 0 || S.side === 1 ? S.side : personLean();
    const rank = m => {
      if (!coded(m)) return 3;
      const d = pieces.get(m.id)?.data;
      if (!d) return 2;
      const n = m.who === 0 || m.who === 1 ? m.who : d.for === 'lucia' ? 0 : d.for === 'jason' ? 1 : whoNow();
      return ((me === 0 || me === 1) && d.for && d.for !== WHO[me] ? 1 : 0) + (d.can?.[WHO[n]] === 'no' ? 1 : 0);
    };
    return list.map((m, i)=>[rank(m), i, m]).sort((a, b)=>a[0] - b[0] || a[1] - b[1]).map(r=>r[2]);
  }
  function itemsView(b, set, all) {
    if (!all?.length) return `<p class="ad-none">${x('adNothing')}</p>`;
    if (all.filter(coded).map(m=>pieceOf(m.id, m.who === 0 || m.who === 1 ? m.who : null)).some(c=>c.loading)) return `<p class="ad-status on" role="status" id="ad-items-wait"><span class="ad-spin" aria-hidden="true"></span>${x('adMatching')}</p>`;
    const list = set === 'clothes' ? sortItems(all) : all;
    const sure = list[0] === all[0] && ['high', 'mid', 'low'].includes(list[0].sure) ? list[0].sure : 'low';    // (only the finder's own first answer can be sure)
    const head = sure === 'high' ? t('adSureHighItem') : sure === 'mid' ? t('adSureMidItem') : t('adSureLowItem');
    const rows = list.slice(0, TOP).map((m, i)=>itemRow(m, set, i)).filter(Boolean).join('');
    // (2026-12-23) whose clothes: the user can choose (both sides are shown while the face does not tell)
    const sides = set !== 'clothes' ? '' : `<div class="ad-chips ad-sides" role="group" aria-label="${x('adTabClothes')}">${WHO.map((w, n)=>`<button type="button" class="ad-chip${S.side === n ? ' on' : ''}" data-action="adSide" data-v="${n}" id="ad-side-${w}" aria-pressed="${S.side === n}">${esc(SEX(n))}</button>`).join('')}</div>`;
    return `<div class="ad-items" data-set="${esc(set)}"><p class="ad-say ${sure}" id="ad-say-${esc(set)}">${esc(head)}</p>${sides}${sure === 'low' ? `<p class="ad-small">${x('adDrawItem')}</p>` : ''}<div class="ad-best low"><figure class="ad-cmp">${crop(b)}<figcaption>${x('adYourPhoto')}</figcaption></figure></div><div class="ad-grid">${rows}</div></div>`;
  }
  function itemRow(m, set, i) {
    const n = m.who === 0 || m.who === 1 ? m.who : null;
    // (the real finder names every hit's style too, as text beside its code: only a hit without a code is a style alone; 2026-12-22)
    if (m.style === true || !hex8(m.id)) return `<div class="ad-item style" id="ad-i-${esc(set)}-${i}">${ic('shirt')}<p>${esc(tv('adStyle', {name:m.name || String(m.id).replace(/^style:/, '')}))}</p>${meter(m)}</div>`;
    if (set !== 'clothes' && set !== 'hair') {
      return `<div class="ad-item" id="ad-i-${esc(set)}-${i}"><span class="ad-item-t"><b>${esc(m.name || m.id)}</b><code>${esc(m.id.toUpperCase())}</code></span>${meter(m)}${copyBtn(m.id, `ad-c-${set}-${i}`)}</div>`;
    }
    const pc = pieceOf(m.id, n), d = pc.data;
    if (pc.err === 'npc_hidden') return '';
    const who = n ?? (d?.for === 'lucia' ? 0 : d?.for === 'jason' ? 1 : whoNow());
    const pic = ctx.picBox ? ctx.picBox('g', {pic:d?.pic || '', credit:PIC_OK, sg:`${WHO[who]}/${m.id}`, square:true, icon:set === 'hair' ? 'user' : 'shirt'}) : '';
    const can = d?.can?.[WHO[who]];
    const forLine = d ? (d.for ? tv('adFor', {who:WHO_NAME[WHO.indexOf(d.for)]}) : t('adForNone')) : '';
    const worn = d?.wearers?.length ? tv('adWornBy', {names:d.wearers.join(', ')}) + (d.more ? ' ' + tv('adMore', {n:d.more}) : '') : '';
    return `<div class="ad-item" id="ad-i-${esc(set)}-${i}">${pic}<span class="ad-item-t"><b>${esc(plain(d?.name) || (pc.loading ? '…' : t('adNotKnown')))}</b>
      <small>${esc([placeWord(d?.place), forLine].filter(Boolean).join(' · '))}</small><code title="${x('adItemCode')}">${esc(m.id.toUpperCase())}</code>
      ${worn ? `<small class="ad-worn">${esc(worn)}</small>` : ''}${can ? `<small class="ad-can ${esc(can)}">${esc(tv('adCan_' + can, {who:WHO_NAME[who]}))}</small>` : ''}</span>
      ${meter(m)}<span class="ad-acts">${copyBtn(m.id, `ad-c-${set}-${i}`)}${set === 'clothes' ? wearBtn({id:m.id, state:m.state || '', name:d?.name || '', place:d?.place || '', can:can || 'no'}, who, `ad-w-${i}`) : ''}</span></div>`;
  }
  function partChip(c) {
    const part = c.story?.part || 'unknown';
    return `<span class="ad-part ${esc(part)}">${x('adPart_' + (['story', 'mission', 'street', 'club', 'shop', 'gang', 'police', 'monster'].includes(part) ? part : 'unknown'))}</span>`;
  }
  const copyBtn = (code, id, label) => `<button type="button" class="ad-btn small" data-action="adCopy" data-code="${esc(code)}" id="${esc(id)}" aria-label="${esc(label || t('adCopy') + ' ' + code)}">${ic('share')}${x('adCopy')}</button>`;
  function wearBtn(p, n, id) {
    const no = p.can === 'no', bl = blockedNow();
    const why = no ? tv('adCan_no', {who:WHO_NAME[n]}) : '';
    return `<button type="button" class="ad-btn small${no ? ' no' : ''}" data-action="adWear" data-n="${n}" data-id="${esc(p.id)}" data-state="${esc(p.state || '')}" id="${esc(id)}"${no || bl ? ' disabled' : ''}${why ? ` title="${esc(why)}"` : ''} aria-label="${esc(tv('adWearOn', {who:WHO_NAME[n]}) + (p.name ? ': ' + p.name : ''))}">${ic('shirt')}${x('adWear')}</button>`;
  }
  // Put this NPC on Jason (a woman: on Lucia); of people whose clothes alone are known: the clothes. What it does, and what comes after
  const useBtn = (c, id, cls = '') => { const text = tv(c.only === 'clothes' ? 'adWearAll' : 'adPut', {who:WHO_NAME[WHO.indexOf(c.who)]});
    return `<button type="button" class="ad-btn ${cls}" data-action="adUse" data-who="${esc(c.who)}" data-id="${esc(c.id)}" id="${esc(id)}" aria-label="${esc(text + (c.name ? ': ' + c.name : ''))}"${blockedNow() ? ' disabled' : ''}>${ic(c.only === 'clothes' ? 'shirt' : 'swap')}<span>${esc(text)}</span></button>`; };
  const putSay = c => blockedNow() ? `<p class="ad-small ad-notnow">${ic('info')}${x('adNotNow')}</p>` : `<p class="ad-small">${x(c.only === 'clothes' ? 'adKnownClothes' : 'adPutSay', {who:WHO_NAME[WHO.indexOf(c.who)]})}</p>`;

  // ---- the card ---------------------------------------------------------------------------------------------------------------
  function cardView() {
    const {who, id} = S.card, c = cardOf(who, id);
    const back = `<button type="button" class="ad-btn" data-action="adBackRes" id="ad-back">${ic('back')}${x('adBack')}</button>`;
    if (c.loading) return `<div class="ad-card" id="ad-card">${back}<p class="ad-status on" role="status"><span class="ad-spin" aria-hidden="true"></span>${x('adCardLoading')}</p></div>`;
    if (!c.data) return `<div class="ad-card" id="ad-card">${back}<div class="ad-err" role="alert">${ic('alert')}<p>${x('adErr_' + errKey(c.err))}</p></div></div>`;
    const d = c.data, n = WHO.indexOf(d.who), st = d.story || {};
    const tested = d.tested === 'ps5' || d.tested === 'players' ? `<span class="ad-tested">${ic('check')}${x('adTested_' + d.tested)}</span>` : '';
    const missions = st.missions?.length ? (S.spoil
      ? `<button type="button" class="ad-btn small" data-action="adSpoil" id="ad-spoil" aria-expanded="true">${x('adMissionsHide')}</button><ol class="ad-missions" id="ad-missions">${st.missions.map(m=>`<li><b>${esc(m.name)}</b> <small>${esc(tv('adChapter', {n:m.chapter}))}</small></li>`).join('')}</ol>`
      : `<button type="button" class="ad-btn small" data-action="adSpoil" id="ad-spoil" aria-expanded="false">${ic('eyeoff')}${x('adMissions')}</button>`) : `<p class="ad-small">${x('adNoMissions')}</p>`;
    const row = (label, v, extra = '') => `<div class="ad-row"><dt>${esc(label)}</dt><dd>${v ? `<span>${v.name ? esc(v.name) : `<i>${x('adNotKnown')}</i>`}${extra}</span><code>${esc(String(v.id).toUpperCase())}</code>${copyBtn(v.id, 'ad-cp-' + v.id)}` : `<i>${x('adNone')}</i>`}</dd></div>`;
    // (2026-12-23) a tattoo's or make-up's place, as the game's drawing record names it (engine tattoo_places.part; words: look-parts.locales.js)
    const partWord = v => { const k = /^[a-z]+$/.test(String(v.part || '')) ? 'lpP_' + v.part : '', w = k ? t(k) : ''; return typeof w === 'string' && w && w !== k ? `<small class="ad-tp">${esc(w)}</small>` : ''; };
    const list = (label, arr) => `<div class="ad-row"><dt>${esc(label)}</dt><dd>${arr?.length ? `<span class="ad-ids">${arr.map(v=>`<span class="ad-idp"><code title="${esc(v.name || '')}">${esc(String(v.id).toUpperCase())}</code>${partWord(v)}</span>`).join(' ')}</span>${copyBtn(arr.map(v=>v.id).join(' '), 'ad-cp-' + label.length + '-' + arr[0].id)}` : `<i>${x('adNone')}</i>`}</dd></div>`;
    const hairExtra = d.hair ? (d.hair.colour ? ` · ${esc(tv('adHairColour', {c:d.hair.colour}))}` : '') + (d.hair.barber ? `<small class="ad-barber">${esc(tv('adBarber', {name:d.hair.barber}))}</small>` : '') : '';
    const beardExtra = d.beard?.barber ? `<small class="ad-barber">${esc(tv('adBarber', {name:d.beard.barber}))}</small>` : '';
    const wears = (d.wears || []).map((w, i)=>{
      const pic = ctx.picBox ? ctx.picBox('g', {pic:w.pic || '', credit:PIC_OK, sg:`${d.who}/${w.id}`, square:true, icon:'shirt'}) : '';
      return `<div class="ad-piece${w.can === 'no' ? ' no' : ''}" id="ad-p-${i}">${pic}<span class="ad-item-t"><b>${w.name ? esc(plain(w.name)) : `<i>${x('adNotKnown')}</i>`}</b><small>${esc(placeWord(w.place))}</small>
        <code>${esc(w.id.toUpperCase())}</code><small class="ad-can ${esc(w.can)}">${esc(tv('adCan_' + w.can, {who:WHO_NAME[n]}))}</small></span>
        <span class="ad-acts">${copyBtn(w.id, 'ad-pc-' + i)}${wearBtn(w, n, 'ad-pw-' + i)}</span></div>`; }).join('');
    const canClothes = (d.wears || []).some(w=>w.can !== 'no' || w.like?.length), bl = blockedNow(), alone = d.only === 'clothes', hashes = codeRows(d.hashes, 'ad-h');
    return `<article class="ad-card" id="ad-card" aria-labelledby="ad-card-name">
      ${back}
      <header class="ad-card-head">${facePic(d, d.name, 'ad-face big', false)}<div class="ad-card-t">
        <h3 class="ad-card-name" id="ad-card-name">${esc(d.name)} ${trial()}</h3>
        ${d.other?.length ? `<p class="ad-small">${esc(tv('adAlso', {names:d.other.join(', ')}))}</p>` : ''}
        ${d.same?.length ? `<p class="ad-small ad-same" id="ad-same">${x('adSameFace')} ${d.same.map((y, i)=>`<button type="button" class="ad-chip" data-action="adOpen" data-who="${esc(d.who)}" data-id="${esc(y.id)}" id="ad-same-${i}">${esc(y.name)}</button>`).join(' ')}</p>` : ''}
        <p class="ad-tags">${partChip(d)}<span class="ad-who-chip">${esc(SEX(n))}</span>${tested}</p>${picCredit(d)}</div></header>
      <section class="ad-sec ad-put" id="ad-put">
        <div class="ad-acts">${useBtn(d, 'ad-use', 'main')}${alone ? '' : `
          <button type="button" class="ad-btn" data-action="adOnly" data-only="face" id="ad-only-face"${bl ? ' disabled' : ''}>${ic('user')}${x('adOnlyFace')}</button>
          <button type="button" class="ad-btn" data-action="adOnly" data-only="hair" id="ad-only-hair"${bl || !d.codes?.hair?.length ? ' disabled' : ''}>${ic('hair')}${x('adOnlyHair')}</button>
          <button type="button" class="ad-btn" data-action="adOnly" data-only="clothes" id="ad-only-clothes"${bl || !canClothes ? ' disabled' : ''}>${ic('shirt')}${x('adOnlyClothes')}</button>`}</div>
        ${putSay(d)}${bl || alone ? '' : `<p class="ad-small">${x('adPutNext', {button:t('generate')})}</p>`}</section>
      <section class="ad-sec" aria-labelledby="ad-st-h"><h4 class="ad-h4" id="ad-st-h">${ic('info')}${x('adStoryH')}</h4>
        <p class="ad-line" id="ad-story">${st.line ? esc(st.line) : x('adStoryNone')}</p>
        ${st.where?.length ? `<p class="ad-small">${esc(tv('adWhere', {places:st.where.join(', ')}))}</p>` : ''}
        ${st.jobs?.length ? `<p class="ad-small">${esc(tv('adJobs', {jobs:st.jobs.join(', ')}))}</p>` : ''}
        ${missions}
        ${st.source ? `<p class="ad-src">${esc(tv('adSource', {src:st.source}))}</p>` : ''}</section>
      ${alone ? '' : `<section class="ad-sec ad-codes" aria-labelledby="ad-code-h"><h4 class="ad-h4" id="ad-code-h">${ic('key')}${x('adCodeLine')}</h4>
        <code class="ad-npc-code" id="ad-npc-code">${esc(d.codes?.npc || '')}</code>
        <div class="ad-acts">${copyBtn(d.codes?.npc || '', 'ad-copy-npc', t('adCopyCode'))}</div>${hashes ? `<dl class="ad-rows" id="ad-hashes">${hashes}</dl>` : ''}</section>
      <section class="ad-sec" aria-labelledby="ad-face-h"><h4 class="ad-h4" id="ad-face-h">${ic('user')}${x('adFace')}</h4><dl class="ad-rows">
        ${row(t('adHead'), d.face?.head)}${row(t('adEyes'), d.eyes)}${row(t('adHairRow'), d.hair, hairExtra)}${row(t('adBrows'), d.brows)}
        ${d.who === 'jason' || d.beard ? row(t('adBeard'), d.beard, beardExtra) : ''}${list(t('adMakeup'), d.makeup)}${list(t('adSkin'), d.skin)}${d.tattoos?.length ? list(t('adTattoos'), d.tattoos) : ''}</dl></section>`}
      ${alone && hashes ? `<section class="ad-sec ad-codes" aria-labelledby="ad-hash-h"><h4 class="ad-h4" id="ad-hash-h">${ic('key')}${x('adHash')}</h4><dl class="ad-rows" id="ad-hashes">${hashes}</dl></section>` : ''}
      <section class="ad-sec" aria-labelledby="ad-wear-h"><h4 class="ad-h4" id="ad-wear-h">${ic('shirt')}${esc(tv('adWears', {name:d.name}))}</h4>
        ${wears ? `<div class="ad-grid">${wears}</div>` : `<p class="ad-small">${x('adWearsNone')}</p>`}</section>
      ${d.credit?.length ? `<p class="ad-src" id="ad-credit">${esc(tv('adCredit', {src:d.credit.join(' · ')}))}</p>` : ''}
    </article>`;
  }

  // ---- actions ------------------------------------------------------------------------------------------------------------------
  // one click: the whole NPC on Jason or Lucia and in the changes (only 'face': without the clothes); what stops it is said
  async function put(who, id, only = '') {
    const n = WHO.indexOf(who), c = cards.get(who + '/' + id)?.data || F.list.find(r=>r.who === who && r.id === id) || {id, ...(/^npcwear_\d+$/.test(id) ? {only:'clothes'} : {})};
    if (n < 0 || blockedNow()) return;
    let r;
    if (c.only === 'clothes') {
      const me = cardOf(who, id); if (me.loading) await me.wait;
      if (blockedNow()) return;
      r = me.data ? await ctx.wear?.(n, 'clothes', {rows:me.data.wears, who, name:me.data.name}) : {ok:false, why:t('adErr_' + errKey(me.err))};
    } else r = await ctx.npc?.use?.(who, c.look || id, {name:c.name || '', ...(only ? {only} : {})});
    if (r?.ok === false && r.why && shown()) ctx.toast?.(r.why, 'error');
    // 2026-12-23 (first-time users: after "Put this NPC on Jason" the message was below the screen): the studio's message in view
    else if (r?.ok !== false && !shown() && typeof document !== 'undefined') { const go = () => document.getElementById?.('lkb-msg')?.scrollIntoView?.({block:'nearest', behavior:'smooth'}); if (typeof requestAnimationFrame === 'function') requestAnimationFrame(go); else go(); }
  }
  // a card opened from the list by name starts at its top; Back shows the list where it was
  function toTop() { const el = typeof document !== 'undefined' ? document.getElementById?.('ad-page') : null; if (el?.getBoundingClientRect && el.getBoundingClientRect().top < 0) el.scrollIntoView?.({block:'start'}); }
  async function copy(code) {
    if (!code) return;
    let ok = false;
    try {
      if (typeof ctx.npc?.copy === 'function') ok = (await ctx.npc.copy(code)) !== false;
      else if (navigator?.clipboard?.writeText) { await navigator.clipboard.writeText(code); ok = true; }
    } catch { ok = false; }
    ctx.toast?.(t(ok ? 'adCopied' : 'adCopyFail'), ok ? 'ok' : 'error');
  }
  function click(action, el) {
    if (typeof action !== 'string' || !action.startsWith('ad')) return false;
    const d = el?.dataset || {};
    switch (action) {
      case 'adBox': { const i = Number(d.i); if (Number.isInteger(i)) pick(i); return true; }
      case 'adTab': if (tabs().includes(d.tab)) { S.tab = d.tab; S.card = null; const b = S.boxes[S.sel], cloth = y=>!y.face && mine(y) && y.kind !== 'car' && y.kind !== 'weapon'; if (S.tab === 'clothes' && b?.face && !b.own) { const top = S.boxes.findIndex(y=>cloth(y) && y.kind === 'top'), j = top >= 0 ? top : S.boxes.findIndex(cloth); if (j >= 0) S.sel = j; } else if ((S.tab === 'who' || S.tab === 'hair') && b?.of !== undefined) S.sel = b.of; match(); } return true;
      case 'adOpen': if (WHO.includes(d.who) && d.id) { S.from = Number(window.scrollY) || 0; S.card = {who:d.who, id:d.id}; S.spoil = false; cardOf(d.who, d.id); ctx.render(); toTop(); } return true;
      case 'adBackRes': S.card = null; ctx.render(); if (S.from) window.scrollTo?.(0, S.from); S.from = 0; return true;
      case 'adFindOpen': F.open = !F.open; ctx.render(); return true;
      case 'adFindPart': if (d.v === '' || PARTS.includes(d.v)) { F.part = d.v; seek(); ctx.render(); } return true;
      case 'adFindWho': if (WHO.includes(d.v)) { F.who = F.who === d.v ? '' : d.v; seek(); ctx.render(); } return true;
      case 'adFindMore': seek(true); return true;
      case 'adFacesOn': ctx.faces?.show?.(); ctx.render(); return true;
      case 'adFindAgain': F.have = null; F.err = false; ctx.render(); return true;
      case 'adAlt': { const i = Number(d.i); if (d.k && Number.isInteger(i) && i >= 0) { S.alt = {...(S.alt || {}), [d.k]:i}; ctx.render(); } return true; }
      case 'adOwnClothes': { const b = S.boxes[S.sel]; if (b?.own && has('clothes')) { b.face = false; S.tab = 'clothes'; S.card = null; match(); } return true; }   // the drawn box stays chosen
      case 'adSide': { const n = Number(d.v); if (n === 0 || n === 1) { S.side = S.side === n ? undefined : n; S.res = new Map([...S.res].filter(([k])=>!k.endsWith(':clothes'))); match(); } return true; }
      case 'adMoreOff': dropMore(); S.moreErr = ''; S.res = new Map([...S.res].filter(([k])=>!k.endsWith(':faces'))); match(); return true;
      case 'adAnyway': S.anyway = S.sel; ctx.render(); return true;
      case 'adSpoil': S.spoil = !S.spoil; ctx.render(); return true;
      case 'adCopy': void copy(d.code || ''); return true;
      case 'adUse': if (WHO.includes(d.who) && d.id) void put(d.who, d.id); return true;
      case 'adOnly': {
        const c = S.card && cards.get(S.card.who + '/' + S.card.id)?.data;
        if (!c || blockedNow()) return true;
        const n = WHO.indexOf(c.who);
        if (d.only === 'face') void put(c.who, c.id, 'face');
        else if (d.only === 'hair') ctx.wear?.(n, 'hair', {look:c.look || c.id, who:c.who, name:c.name, ids:[...(c.codes?.hair || [])]});
        else ctx.wear?.(n, 'clothes', {look:c.look || c.id, who:c.who, name:c.name, kits:(c.wears || []).filter(w=>w.can !== 'no').map(w=>[w.id, w.state]),
          pieces:(c.wears || []).filter(w=>w.can !== 'no').map(w=>({id:w.id, state:w.state, name:w.name, place:w.place, can:w.can}))});
        return true; }
      case 'adWear': {
        const n = Number(d.n);
        if (blockedNow() || (n !== 0 && n !== 1) || !hex8(d.id)) return true;
        const c = S.card && cards.get(S.card.who + '/' + S.card.id)?.data, w = c?.wears?.find(y=>y.id === d.id) || null, p = pieces.get(d.id)?.data;
        const item = w ? {id:w.id, state:w.state, name:w.name, place:w.place, can:w.can} : {id:d.id, state:d.state || '', name:p?.name || '', place:p?.place || '', can:p?.can?.[WHO[n]] || 'no'};
        if (item.can !== 'no') ctx.wear?.(n, 'piece', item);
        return true; }
      case 'adReset': reset(); ctx.render(); return true;
      case 'adRetry': if (S.photo) { S.err = ''; void scan(S.ver); } else { S.err = ''; ctx.render(); } return true;
      default: return false;
    }
  }
  function input(el) {
    if (el?.id === 'ad-find-q') { F.q = String(el.value || '').slice(0, MAX_FIND); seek(); return true; }
    if (el?.id === 'ad-file2') { const f = el.files?.[0]; try { el.value = ''; } catch { /* some fake inputs */ } if (f) void takeMore(f); return true; }
    if (!el || (el.id !== 'ad-file' && el.id !== 'ad-cam')) return false;
    const f = el.files?.[0];
    if (!f) return true;
    try { el.value = ''; } catch { /* some fake inputs */ }
    void take(f);
    return true;
  }
  function drop(files) {
    const list = Array.from(files || []);
    const f = list.find(y=>/^image\//.test(String(y?.type || ''))) || list[0];
    if (!f) return false;
    void take(f);
    return true;
  }
  function paste(event) {
    const items = Array.from(event?.clipboardData?.items || []);
    const it = items.find(y=>y && y.kind === 'file' && /^image\//.test(String(y.type || '')));
    const f = it?.getAsFile?.() || Array.from(event?.clipboardData?.files || []).find(y=>/^image\//.test(String(y?.type || '')));
    if (!f) return false;
    event.preventDefault?.();
    void take(f);
    return true;
  }
  function reset() { forget(); S.ver++; S.sets = S.sets || null; F.open = false; cards.clear(); pieces.clear(); }
  function leave() { stop(); if (S.busy) { S.busy = ''; } S.draw = null; }

  // ---- drawing a box (mouse or finger), drop and paste: on the document, only while the page is shown ------------------------
  function svgPoint(svg, e) {
    const r = svg.getBoundingClientRect?.(), p = S.photo;
    if (!r || !r.width || !r.height || !p) return null;
    return [Math.max(0, Math.min(p.w, (e.clientX - r.left) / r.width * p.w)), Math.max(0, Math.min(p.h, (e.clientY - r.top) / r.height * p.h))];
  }
  function rectOf(a, b) { return [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])]; }
  function wire() {
    if (typeof document === 'undefined' || typeof document.addEventListener !== 'function' || window.__adWired) return;
    window.__adWired = true;
    window.addEventListener?.('stage3d-faces', ()=>{ if (shown()) ctx.render(); });      // the face pictures that came (ctx.face)
    document.addEventListener('change', e=>{ if (e.target?.id === 'ad-file' || e.target?.id === 'ad-cam' || e.target?.id === 'ad-file2') input(e.target); });
    document.addEventListener('paste', e=>{ if (shown()) paste(e); });
    document.addEventListener('dragover', e=>{ if (!shown()) return; e.preventDefault?.(); const on = !!e.target?.closest?.('#ad-page'); if (on !== !!S.over) { S.over = on; const z = document.getElementById('ad-drop'); z?.classList?.toggle('over', on); } });
    document.addEventListener('dragleave', e=>{ if (shown() && !e.relatedTarget) { S.over = false; document.getElementById('ad-drop')?.classList?.remove('over'); } });
    document.addEventListener('drop', e=>{ if (!shown() || !e.target?.closest?.('#ad-page')) return; e.preventDefault?.(); S.over = false; drop(e.dataTransfer?.files); });
    document.addEventListener('pointerdown', e=>{
      const svg = e.target?.closest?.('#ad-stage');
      if (!svg || !S.photo || e.button > 0) return;
      const at = svgPoint(svg, e);
      if (at) S.draw = {at, now:at, svg, id:e.pointerId, moved:false};
    });
    document.addEventListener('pointermove', e=>{
      const dr = S.draw;
      if (!dr || e.pointerId !== dr.id) return;
      const now = svgPoint(dr.svg, e);
      if (!now) return;
      dr.now = now;
      const r = rectOf(dr.at, now), px = dr.svg.getBoundingClientRect().width / S.photo.w;
      if (!dr.moved && Math.max(r[2], r[3]) * px < 8) return;
      if (!dr.moved) { dr.moved = true; try { dr.svg.setPointerCapture?.(e.pointerId); } catch { /* ok */ } }
      e.preventDefault?.();
      const el = document.getElementById('ad-draw');
      if (el) { el.setAttribute('x', r[0]); el.setAttribute('y', r[1]); el.setAttribute('width', r[2]); el.setAttribute('height', r[3]); el.setAttribute('visibility', 'visible'); }
    });
    const end = e=>{
      const dr = S.draw;
      if (!dr || e.pointerId !== dr.id) return;
      S.draw = null;
      if (!dr.moved) return;                 // a click: the box under it takes it (data-action adBox)
      ownBox(rectOf(dr.at, dr.now));
    };
    document.addEventListener('pointerup', end);
    document.addEventListener('pointercancel', e=>{ if (S.draw && e.pointerId === S.draw.id) { S.draw = null; ctx.render(); } });
  }
  // the user's own box (in the photo's pixels): it replaces an older own box, and is looked up for the tab open now
  function ownBox(r) {
    if (!S.photo || !okBox(r) || Math.min(r[2], r[3]) < 12) { ctx.render(); return false; }
    S.boxes = S.boxes.filter(b=>!b.own);
    S.boxes.push({face:false, own:true, kind:'own', box:r, score:1});
    S.res = new Map([...S.res].filter(([k])=>Number(k.split(':')[0]) < S.boxes.length - 1));
    const i = S.boxes.length - 1;
    if (S.tab === 'who' && has('faces')) S.boxes[i].face = true;     // a box drawn on "Who is it?" is a face to look up
    S.boxes[i].n = S.boxes.filter(b=>b.face).length;
    if (S.err === 'no_face') S.err = '';
    S.sel = i; S.card = null; S.anyway = -1;
    match();
    return true;
  }
  wire();

  return {page, click, input, drop, paste, reset, leave, words:()=>({name:t('adName'), hint:t('adHint')}),
    _state:S, _find:F, _own:ownBox, _take:take, _put:put};
};
