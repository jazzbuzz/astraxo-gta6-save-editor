'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-22 Paste anything (Trial; the owner: "they click, it shows in the website, like it comes straight to our tool", "with the
// picture", "always credit him"). ONE box in the Look builder: whatever a user copies of a piece of clothing (a code, an ID, a number,
// a model's name, a link or a picture of six.mics.dev, a whole Discord message, a mod menu's look line) is shown as cards: the
// picture, the name, the colours (a click on another colour is that colour's ID), for whom and where it goes, and one plain line
// whether the game can show it, with the closest piece that can, and one click to put it on. The engine reads the text
// (POST /api/any_piece {text, who, limit, save}, engine/anypiece.py; read only; save: the open save, so its own pieces count); putting on is the Look builder's own (ctx.wear). NOTHING
// HERE WRITES A SAVE. Pictures and data: six.mics.dev, with permission (the credit is in NOTICE.md).
//   "Catch what I copy" (off until switched on, remembered in localStorage): when the page gets the focus back, the clipboard is
//   read ONCE with navigator.clipboard.readText() (the browser asks the user the first time) and shown only when it holds a clothes
//   code or link; never kept (only a short fingerprint, so the same text is not shown twice), never sent anywhere but our own engine,
//   never read while the switch is off. A picture or link dragged from the site onto the box or the figure is read the same way.
// 2.2.0 (the owner: "he can give him the full outfit, what he's wearing, copy, and he can paste it ... he will wear everything"): an
//   outfit's code, ours (XO1-) or SG1-/SG2-, is ONE card: its pieces with their pictures, the character it was made on (a tick box)
//   and "Put everything on".
//   An NPC's hash code (0x0036FEBB, the long one, the model's name, their face or a whole list of their pieces): the person ('person', engine/
//   npc_code.py) with the one click of AI Detection, Put this NPC on Lucia / Jason (ctx.person). The words are AI Detection's (ui/ai-detect.locales.js).
//   A code that is no clothes ("everything, all the codes have to work": 'parts', engine/part_code.py): hair, beard, brows, lashes and their
//   colours, tattoos, skin details, positions of the body sliders go on the same way (ctx.parts); eyes, hands and the like say whose they are
//   and offer that whole character; a place's number says that it is none.
// THE TIP ("he will just click on the shirt and paste it. It will pop up for him straight away, like a tip, and he will wear it"): a
//   second one of these, made with ctx.tip, has no bar. The Look builder shows its tip() by the box of the figure the piece belongs to:
//     field() a small paste box for the card of an open box     paste(text, {box, ask}) reads a text into the tip; one piece the game
//     shows, for the character open, goes on at once (ask: never without a click); one for the other character, a closest piece and an
//     outfit ask first     pasted(event) Ctrl+V anywhere on the Look builder with no text field in use     key(event) Escape and Enter
//     isOpen(), close(), tip()
//   2026-12-24 "Replace with a code" (the owner: "you press this 3 dots ... you will see like replace, put a code ... automatically it will
//   switch to the code. If the code is not correct ... in red, like please check the code ... so nothing will happen ... all the codes we have to
//   have them, I mean, registered ... it have to show on the woman or the man ... straight away"): what goes into the field of a box goes on at
//   once, also as the closest piece that can show, and a code only the big list has (ctx.card, ctx.press: "Not checked yet", on the figure only).
//   What can't be read or can't go on says why in red under the field: the card stays open, the text stays, nothing changes
// window.AnyPiece(ctx) -> {bar(), click(action, el), input(el), tick(), reset(), ...the tip's}; ids start 'ap-' (the tip's 'xt-'),
//   actions 'ap'. ctx (app.js AP, XT): esc, icon, t, tv, render, request, blocked, toast, MOCK, lang, who, face, errorText, file, find,
//   picBox, credit, open, shown, side, wear(n, use, item), wearSet(n, {list, left, ids, look, name}), hasLook(n, id), lookOwn(n, id) (the ids of
//   the clothes a character comes in), pic(n, id), facePic(n, look), keep() (the name of the button that keeps it), why(code) (a broken code's
//   reason), card(n, id) (the big list's card of a code: {name, who, how} or null), press(n, id) (puts it on as that card does), noFig(n, id) (the
//   figure has no 3D model of it), person(n, look, {name}), parts(n, rows) ({ok, why, step, text, undo}), partName(n, row), partPic(n, row), toTip(text, ask), toHub(text) (the window of "Paste a code"); the tip's: boxOf(n, id, item), boxNow(), undo(steps). wear and wearSet answer {ok, why, step (false: nothing changed)}.
//   Demo (MOCK): window.SaveDemoAnyPiece(body), fixed answers below, never a request.
window.AnyPiece = ctx => {
  const {esc, t, tv} = ctx, TIP = !!ctx.tip, P = TIP ? 'xt' : 'ap', QUIET = !!ctx.quiet;   // (2026-12-24 quiet: a second reader in a window of the NPC Editor, ui/npc-tools.js: no clipboard watch, no drops)
  const SITE = 'https://six.mics.dev/clothes', KEY = 'axo.anyPiece.catch.v1', MAX_TEXT = 64000, HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90';
  const WAYS = new Set(['shop', 'npc', 'owned', 'same', 'near', 'none', 'other']), CAN = new Set(['shop', 'npc']);
  // what a copied text must look like before it is read at all (Catch what I copy): a clothes code or link, never plain words
  const CLOTHES = /six\.mics\.dev\/|(?:^|[^0-9A-Za-z])(?:0[xX])?(?:[0-9a-fA-F]{16}|[0-9a-fA-F]{8})(?![0-9A-Za-z])|[a-z0-9]_(?:fr1|mr1|fb1|mb1|fo1|mo1)_\d{3}|^\s*npc\s*\.\s*\d+\s*=|(?:^|\s)-?\d{6,10}(?:\s|$)|(?:^|[^A-Za-z0-9/-])SG[ \t]?\d{1,3}[ \t]?[-\u2010-\u2015\u2212][ \t]?[A-Za-z0-9]|(?:^|[^0-9A-Za-z_])(?:cs|hc)_[a-z0-9_]{2,}|(?:^|[^0-9A-Za-z_])[a-z]_[a-z]_[a-z]_[a-z0-9_]{4,}/m;
  // (2026-12-23 LIVE F14: a body code, SGBODY1- or our AXBODY1-, is ours too: Ctrl+V on the studio put it in the Paste a code window, which only opens the Body editor)
  const isCode = v => CLOTHES.test(v) || /(?:^|[^0-9A-Za-z])(?:SGBODY|AX[A-Z]{2,8})\d{1,3}-[A-Za-z0-9]/.test(v) || !!(window.XOCodes?.any || window.XOCodes?.looks)?.(v);   // (2026-12-24 any code of ours: XOCAR1, XOPARTS1, XOFIT1, XOBODY1 too)       // (an NPC's name in the game too: cs_dook, s_f_y_aa_dancernine1nine_00)
  const ICON = {headwear:'cap', glasses:'glasses', headphones:'headphones', onepiece:'onepiece', tops:'shirt', outerwear:'jacket', bottoms:'trousers', socks:'sock', shoes:'shoe', underwear:'shirt', jewellery:'gem', gloves:'glove', armour:'shield', other:'hanger'};
  let S = fresh();
  let catching = false;
  try { catching = window.localStorage?.getItem(KEY) === '1'; } catch { catching = false; }
  let catchNo = false, armed = true, lastSeen = '', clipBusy = false;
  function fresh() { return {text:'', busy:false, error:'', res:null, run:0, ask:null, said:new Map(), all:'', file:'', plain:new Set(), tip:null, typed:null, on:new Map(), list:new Map()}; }   // (on: a whole body's card, on whom it is now; list: its list open or closed)   // plain: the outfits put on without their character
  const w = k => { const v = t(k); return typeof v === 'string' ? v : ''; };
  const W = (k, v) => esc(v ? tv(k, v) : w(k));
  const whoName = n => (ctx.who || ['Lucia', 'Jason'])[n === 1 ? 1 : 0];
  const trial = () => `<em class="trial-chip ap-trial">${esc(w('trialTag'))}</em>`;
  const gen = () => ctx.keep?.() || w('generate') || 'Send to PS5';
  const hex = id => '0x' + String(id || '').toUpperCase();
  const fp = s => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; return s.length + ':' + h; };   // a fingerprint, not the text
  const later = fn => { Promise.resolve().then(fn); };
  const sync = () => { const f = ctx.file ? ctx.file() : ''; if (S.file !== f) { S = {...fresh(), file:f, text:S.text, run:S.run + 1}; } };

  // ---- the engine's answer, as this page uses it (anything else is dropped; every text is drawn with esc())
  const str = (v, n = 120) => typeof v === 'string' ? v.slice(0, n) : '';
  const hx = v => HEX8.test(String(v || '')) ? String(v) : null;
  const cols = v => (Array.isArray(v) ? v : []).filter(c=>/^#[0-9a-f]{6}$/i.test(String(c))).slice(0, 2);
  const useOf = u => u && hx(u.id) ? {id:u.id, state:hx(u.state) || BASE, src:u.src === 'npc' ? 'npc' : 'shop', name:str(u.name), c:cols(u.c)} : null;
  function clean(it) {
    const way = WAYS.has(it?.way) ? it.way : 'none';
    return {in:str(it.in, 80), as:str(it.as, 12), id:hx(it.id), state:hx(it.state), model:str(it.model), style:str(it.style, 60), name:str(it.name, 80),
      body:['lucia', 'jason'].includes(it.body) ? it.body : 'other', who:it.who === 0 || it.who === 1 ? it.who : null, here:it.here === 0 || it.here === 1 ? it.here : null,      // (here: a piece of the other one that goes on this one too)
      cat:/^[a-z]{1,12}$/.test(String(it.place?.cat || '')) ? it.place.cat : 'other', key:/^x:[a-z0-9-]{1,40}$/.test(String(it.place?.cat || '')) ? it.place.cat : '', slot:hx(it.place?.slot) || '', colour:it.colour && typeof it.colour === 'object' ? {name:str(it.colour.name, 24), c:cols(it.colour.c)} : null,
      template:!!it.template, pic:/^[a-z0-9_]{1,48}$/.test(String(it.pic || '')) ? it.pic : '', credit:str(it.credit, 60), url:/^https:\/\/six\.mics\.dev\/[^\s"'<>]{0,300}$/.test(String(it.url || '')) ? it.url : '',
      way, why:/^[a-z_]{1,32}$/.test(String(it.why || '')) ? it.why : '', use:useOf(it.use), adult:it.adult === true,
      colours:(Array.isArray(it.colours) ? it.colours : []).filter(c=>hx(c?.id)).slice(0, 40).map(c=>({id:c.id, state:hx(c.state) || BASE, name:str(c.name, 24), c:cols(c.c), way:WAYS.has(c.way) ? c.way : 'none'})),
      like:(Array.isArray(it.like) ? it.like : []).filter(c=>hx(c?.id)).slice(0, 6).map(c=>({id:c.id, state:hx(c.state) || BASE, name:str(c.name, 80), pic:/^[a-z0-9_]{1,48}$/.test(String(c.pic || '')) ? c.pic : '', way:CAN.has(c.way) ? c.way : 'none'}))};
  }
  // an outfit's code: whose it is, its name, the character it was made on, its pieces as cards; left: how many things in it are no clothes
  // we know; problem: why it can't be read
  const cleanSet = o => ({code:str(o.code, 4000), who:o.who === 0 || o.who === 1 ? o.who : null, name:str(o.name, 60), look:/^[a-z0-9_]{1,64}$/.test(String(o.look?.id || '')) ? {id:o.look.id, name:str(o.look.name, 60) || o.look.id} : null,
    lookGone:!!o.lookGone, items:(Array.isArray(o.items) ? o.items : []).filter(x=>x && typeof x === 'object').slice(0, 40).map(clean), left:Math.max(0, Math.floor(Number(o.left) || 0)), problem:/^[a-z_]{1,40}$/.test(String(o.problem || '')) ? o.problem : '',
    parts:(Array.isArray(o.parts) ? o.parts : []).slice(0, 160).map(cleanPart).filter(p=>p.rows.length), npc:cleanNpc(o.npc), skin:o.skin === true, without:(Array.isArray(o.without) ? o.without : []).filter(x=>['face', 'hair', 'body'].includes(x)), leftNames:(Array.isArray(o.leftNames) ? o.leftNames : []).filter(x=>x && typeof x === 'object').slice(0, 40).map(goneName).filter(Boolean)});   // 2026-12-23 XO2, the whole look
  // an NPC from IDs in a code (engine/xo_codes.py): its pieces by group, 8 hex each; anything else: none
  const NPC_G = {face:64, hair:64, body:64, outfit:24};
  const cleanNpc = v => { if (!v || typeof v !== 'object') return null; const out = {dressed:!!v.dressed, name:'', crowd:typeof v.crowd === 'string' && /^x_[0-9a-f]{8,16}_\d{1,3}$/.test(v.crowd) ? v.crowd : ''};
    for (const [g, most] of Object.entries(NPC_G)) { const l = Array.isArray(v[g]) ? v[g] : []; if (l.length > most || !l.every(k=>Array.isArray(k) && k.length === 2 && hx(k[0]) && hx(k[1]))) return null; out[g] = l.map(k=>[k[0], k[1]]); }
    return out.face.length ? out : null; };
  // what of a code this version can't put on, by name (its own, else the words of its kind)
  const GONE_KIND = {bb:k=>PKIND[{style:'hair'}[k] || k] || 'bbKstyle', lp:k=>PKIND[k] || 'lpKtattoos', ink:()=>'lpKtattoos', cos:k=>'lbxS_' + (COS_K.has(k) ? k : 'teeth'), body:()=>'lbxBodyShape'};
  const goneName = x => { const f = GONE_KIND[x.how]; if (!f) return ''; const id = String(x.id || '').split('-').pop(); return str(x.name, 60) || [w(f(String(x.kind || ''))), /^[0-9a-f]{8,10}$/.test(id) ? '0x' + id.toUpperCase() : ''].filter(Boolean).join(' '); };
  const KINDS = new Set(['npc', 'face', 'list', 'player', 'known', 'left']);
  const cleanPerson = p => !p || typeof p !== 'object' || !KINDS.has(p.kind) ? null : {kind:p.kind, model:str(p.model, 80), name:str(p.name, 60), same:!!p.same, total:Math.max(0, Math.floor(Number(p.total) || 0)),
    rows:(Array.isArray(p.rows) ? p.rows : []).filter(r=>r && ['lucia', 'jason'].includes(r.who) && /^[a-z0-9_]{1,64}$/.test(String(r.look || ''))).slice(0, 8).map(r=>({n:r.who === 'jason' ? 1 : 0, look:r.look, name:str(r.name, 60) || r.look}))};
  // a code that is no clothes: what it is ('kind'), whose, and the way it goes on ('how', '' none), the best one first
  const COS_K = new Set(['teeth', 'makeup', 'nails', 'toenails', 'piercings']);   // 2026-12-23 the shop's cosmetics in a whole look (XO2): their names are the Studio's
  const PKIND = {teeth:'lbxS_teeth', makeup:'lbxS_makeup', nails:'lbxS_nails', toenails:'lbxS_toenails', piercings:'lbxS_piercings', hair:'bbKstyle', colour:'bbKcolour', beard:'bbKbeard', beardColour:'bbKbeardColour', brows:'bbKbrows', lashes:'bbKlashes', tattoo:'lpKtattoos', tattoos:'lpKtattoos', skin:'lpKskin', eyes:'apPartEyes', slider:'apPartBar', sliders:'apPartBar', body:'', layer:''};
  const PICON = {teeth:'gem', makeup:'gem', nails:'gem', toenails:'gem', piercings:'gem', hair:'hair', colour:'hair', beard:'beard', beardColour:'beard', brows:'brow', lashes:'lash', slider:'user', sliders:'user', body:'user', layer:'info'};
  const HOWS = new Set(['bb', 'lp', 'ink', 'body', 'cos']);
  const kitsOf = s => Object.fromEntries(Object.entries(s && typeof s === 'object' ? s : {}).filter(([k, v])=>hx(k) && hx(v)).slice(0, 60));
  const cleanRow = x => ({kind:x.kind, who:x.who === 0 || x.who === 1 ? x.who : null, how:HOWS.has(x.how) ? x.how : '', id:/^[a-z0-9-]{1,48}$/.test(String(x.id || '')) ? x.id : '', name:str(x.name, 80), from:(Array.isArray(x.from) ? x.from : []).map(y=>str(y, 60)).filter(Boolean).slice(0, 3),
    more:Math.max(0, Math.floor(Number(x.more) || 0)), look:/^[a-z0-9_]{1,64}$/.test(String(x.look || '')) ? x.look : '', shape:x.kind === 'sliders' ? kitsOf(x.shape) : null, n:Math.max(0, Math.floor(Number(x.n) || 0)), whole:x.whole === true,
    what:['tattoo', 'makeup'].includes(x.what) ? x.what : '', part:/^[a-z]+$/.test(String(x.part || '')) ? x.part : '',   // (2026-12-23 part_code.py: what a tattoo or skin piece is, and where)
    why:x.whole === true && WHYS.has(x.why) && (x.who === 0 || x.who === 1) ? x.why : '', known:x.whole === true ? str(x.known, 60) : ''});   // (2026-12-24 a whole body: why it is for that one, and the body we know)
  // a body as one line of text (ui/body-code.js reads ours and Save Garage's): its sliders are the whole body, its hair and tattoos go with it.
  // -> [the parts of every code read, the codes that stay with "Paste a code" (a car, a look, a body code with a mistake: it says which)]
  // 2026-12-24 (the owner: "it depends if it's for male or female. It will tell us something smart"): ours (XOBODY1) too, and for whom it is
  // (ctx.bodyWhose, ui/body-code.js whose: the code, the words of the message, a body we know; never a guess from the numbers)
  const BODY = /^(?:AX|X[O0]|SG)BODY\d/i, HAIR_OF = {style:'hair', colour:'colour', beard:'beard', beardColour:'beardColour', brows:'brows', lashes:'lashes'};
  const WHYS = new Set(['code', 'text', 'game', 'players', 'near', 'with']);
  function whoseBody(r, text, c) {
    let v = null;
    try { v = ctx.bodyWhose ? ctx.bodyWhose(r, text, c) : null; } catch { v = null; }
    if (!v || typeof v !== 'object') { const w = r.who === 0 || r.who === 1 ? r.who : window.BodyCode?.whom?.(text, c) ?? null; v = {who:w, why:r.who === 0 || r.who === 1 ? 'code' : w === null ? '' : 'text', name:''}; }
    const who = v.who === 0 || v.who === 1 ? v.who : null;
    return {who, why:who === null || !WHYS.has(v.why) ? '' : v.why, known:str(v.name, 60)};
  }
  function bodyParts(text, said) {
    const parts = [], rest = [];
    for (const [k, c] of said.entries()) {
      const r = BODY.test(c) && ctx.parts && ctx.bodyCode ? ctx.bodyCode(c) || (parts.length ? null : ctx.bodyCode(text)) : null;
      if (!r) { rest.push(c); continue; }
      const v = whoseBody(r, text, c), src = 'b' + k;
      const put = (kind, how, id, more = {}) => parts.push({code:id ? '0x' + id.toUpperCase() : '', src, rows:[cleanRow({kind, who:v.who, how, id, ...more})]});
      if (r.n) put('sliders', 'body', '', {name:r.name, shape:r.shape, n:r.n, whole:true, why:v.why, known:v.known});
      for (const [k, id] of Object.entries(r.hair || {})) if (HAIR_OF[k] && hx(id)) put(HAIR_OF[k], 'bb', id);
      for (const id of r.tattoos || []) if (hx(id)) put('tattoo', 'ink', id);
    }
    return [parts, rest];
  }
  // ... a body nothing else names, in a text with other things that are all for one of them (an outfit for Jason): for that one too
  function withOthers(R) {
    const open = R.parts.filter(p=>p.src && p.rows[0]?.whole && p.rows[0].who === null); if (!open.length) return;
    const of = new Set([...R.items.map(target), ...R.sets.filter(o=>!o.problem).map(o=>o.who), ...(R.person?.rows || []).map(r=>r.n), ...R.parts.filter(p=>!p.src).flatMap(p=>p.rows.map(x=>x.who))].filter(x=>x === 0 || x === 1));
    if (of.size !== 1) return;
    const n = [...of][0];
    for (const p of R.parts) if (open.some(q=>q.src === p.src)) p.rows = p.rows.map(x=>({...x, who:n, ...(x.whole ? {why:'with'} : {})}));
  }
  const cleanPart = p => ({code:/^0x[0-9A-F]{8}$/.test(String(p?.code || '')) ? p.code : '', rows:(Array.isArray(p?.rows) ? p.rows : []).filter(x=>x && Object.hasOwn(PKIND, x.kind)).slice(0, 4).map(cleanRow)});
  const sideNow = () => ctx.side ? (ctx.side() === 1 ? 1 : 0) : 0;
  const partRow = p => p.rows.find(x=>x.how && (x.who === null || x.who === sideNow())) || p.rows.find(x=>x.how) || p.rows.find(x=>x.who === sideNow()) || p.rows[0];
  const partSide = x => x.who === null ? sideNow() : x.who;
  // whom a piece goes on: its own character; a piece of another body: the character its closest piece is for (its style's body)
  // (2026-12-25 a card of the big list that fits both of them, a fox's head: whoever is open. Its code was read, and there was no button to put it on)
  const forAny = it => it.who === null && !!it.key && !!it.use;
  const target = it => it.who !== null ? it.who : /_(?:mr1|mb1|mo1)_/.test(it.style) ? 1 : /_(?:fr1|fb1|fo1)_/.test(it.style) ? 0 : forAny(it) ? sideNow() : null;
  // what goes on: the piece itself where the game shows it (in the way the engine says it is worn), else its closest piece that does
  const locked = it => !!ctx.locked?.(it);                 // 2026-12-24 an 18+ piece while the 18+ switch is off: it says so, without its name, and stays off
  const wearable = it => locked(it) ? null : CAN.has(it.way) && it.id ? {id:it.id, state:(it.use?.id === it.id && it.use.state) || it.state || BASE, src:it.way, name:it.name, c:it.colour?.c || []} : it.use;

  // 2026-12-24 a piece the shops do not have, but the big list has: its card puts it on
  const onList = it => { if (!it?.id || wearable(it) || !ctx.card || !ctx.press) return null; const n = target(it) ?? sideNow(), c = ctx.card(n, it.id, it.state); return c ? {...c, n:c.who ?? n} : null; };
  const cleanListed = x => ({in:str(x.code, 80), as:'item', id:hx(x.id), state:hx(x.state) || BASE, model:'', style:'', name:str(x.name, 80), body:x.who === 0 ? 'lucia' : x.who === 1 ? 'jason' : 'other', who:x.who === 0 || x.who === 1 ? x.who : null,
    cat:'other', slot:'', colour:null, template:false, pic:'', credit:'', url:'', way:'none', why:'', use:null, colours:[], like:[], listed:true, adult:x.adult === true, body_:x.how === 'b'});      // (body_: a part of an NPC's own body)

  // ---- reading
  const found = r => r.items.length || r.sets.length || r.person?.rows.length || r.parts.some(p=>partRow(p).how);      // something that can go on
  async function read(text, from = 'box') {
    sync();
    const run = ++S.run;
    text = String(text || '').slice(0, MAX_TEXT);
    if (!text.trim()) { S.res = null; S.error = ''; ctx.render(); return null; }
    S.busy = true; S.error = ''; S.ask = null; S.said.clear(); S.on.clear(); S.list.clear(); S.all = ''; ctx.render();
    let r = null, err = '';
    const body = {text, who:ctx.side ? ctx.side() : null, limit:60, save:ctx.file ? ctx.file() : ''};
    try { r = ctx.MOCK ? (window.SaveDemoAnyPiece ? window.SaveDemoAnyPiece(body) : null) : await ctx.request('any_piece', body); }
    catch (e) { err = ctx.errorText ? ctx.errorText(e) : String(e?.code || 'failed'); }
    if (run !== S.run) return null;                // a newer read, or another save
    S.busy = false;
    if (err || !r || !Array.isArray(r.items)) { S.error = err || w('apNothing'); S.res = null; ctx.render(); return null; }
    S.plain.clear();
    const [bodies, said] = bodyParts(text, (Array.isArray(r.said) ? r.said : []).filter(x=>typeof x === 'string').slice(0, 8));
    S.res = {items:[...r.items.filter(x=>x && typeof x === 'object').map(clean), ...(Array.isArray(r.listed) ? r.listed : []).filter(x=>x && typeof x === 'object' && hx(x.id)).map(cleanListed)].slice(0, 60), sets:(Array.isArray(r.outfits) ? r.outfits : []).filter(x=>x && typeof x === 'object').slice(0, 8).map(cleanSet), more:Math.max(0, Math.floor(Number(r.more) || 0)),
      said, unknown:(Array.isArray(r.unknown) ? r.unknown : []).filter(x=>/^0x[0-9A-F]{8}$/.test(String(x))).slice(0, 12),
      heard:(Array.isArray(r.heard) ? r.heard : []).filter(x=>x && /^0x[0-9A-F]{8}$/.test(String(x.code)) && ['norecord', 'typo', 'misread'].includes(x.why)).slice(0, 12).map(x=>({code:x.code, said:str(x.said, 80), why:x.why, like:/^0x[0-9A-F]{8}$/.test(String(x.like)) ? x.like : ''})),
      person:cleanPerson(r.person), parts:[...bodies, ...(Array.isArray(r.parts) ? r.parts : []).slice(0, 24).map(cleanPart).filter(p=>p.rows.length)], npc:(Array.isArray(r.npc) ? r.npc : []).filter(x=>x && typeof x.model === 'string').slice(0, 6).map(x=>({model:str(x.model, 64), label:str(x.label, 40), outfit:Number.isInteger(x.outfit) ? x.outfit : null})), from};
    withOthers(S.res);
    if (from === 'catch' && !found(S.res)) { S.res = null; ctx.render(); return null; }   // what was copied was no piece: nothing shows
    ctx.render();
    return S.res;
  }
  // a colour or a look-alike picked: that ID read again (in the demo the card changes here)
  async function pick(i, id, state) {
    const it = S.res?.items?.[i], on = TIP && S.said.get(i)?.kind === 'ok';      // (the tip: another colour of a piece that is on goes on too)
    if (!it || !hx(id)) return;
    if (ctx.MOCK) {
      const c = it.colours.find(x=>x.id === id);
      if (c) { S.res.items[i] = {...it, id, state:c.state, colour:{name:c.name, c:c.c}, way:c.way === 'same' ? 'same' : c.way, use:CAN.has(c.way) ? null : it.use}; S.said.delete(i); ctx.render(); if (on && CAN.has(c.way)) await wear(i, true); return; }
    }
    const run = ++S.run, body = {text:hex(id) + (state && state !== BASE ? '.' + hex(state) : ''), who:ctx.side ? ctx.side() : null, limit:1, save:ctx.file ? ctx.file() : ''};
    let r = null;
    try { r = ctx.MOCK ? window.SaveDemoAnyPiece?.(body) : await ctx.request('any_piece', body); } catch (e) { r = null; }
    if (run !== S.run || !S.res || S.res.items[i] !== it) return;
    const got = Array.isArray(r?.items) && r.items[0] ? clean(r.items[0]) : null;
    if (got) { S.res.items[i] = {...got, in:it.in}; S.said.delete(i); }
    ctx.render();
    if (got && on && CAN.has(got.way)) await wear(i, true);
  }

  // ---- putting on (the Look builder's own way: ctx.wear)
  async function wear(i, sure = false) {
    const it = S.res?.items?.[i], use = it && wearable(it), list = it && !use ? onList(it) : null, n = it && (list ? list.n : target(it));
    if (!use && !list || n === null) return;
    if (ctx.blocked?.()) { S.said.set(i, {kind:'bad', text:w('apBusy')}); ctx.render(); return; }
    const open = ctx.side ? ctx.side() : n;
    if (!sure && n !== open) { S.ask = {i}; ctx.render(); later(() => ctx.find?.(`#${P}-yes`)?.focus?.({preventScroll:true})); return; }
    S.ask = null;
    let r;
    try { r = use ? await ctx.wear(n, use, it) : await ctx.press(n, it.id, it.state); } catch (e) { r = {ok:false, why:ctx.errorText ? ctx.errorText(e) : ''}; }
    if (S.res?.items?.[i] !== it) return;                    // (another text was read meanwhile)
    went(i, n, r);
    const noFig = ctx.noFig?.(n, use ? use.id : it.id) ? w('apNoFig') : '', text = [r?.text || tv('apDone', {who:whoName(n), button:gen()}), noFig].filter(Boolean).join(' ');
    const line = [r?.text || (use && !CAN.has(it.way) ? tv('nlpClosest', {name:r?.name || use.name || hex(use.id)}) : tv('wnTook', {name:r?.name || it.name || hex(it.id), who:whoName(n)})), noFig];
    S.said.set(i, r?.ok ? {kind:'ok', text} : {kind:'bad', text:String(r?.why || w('apFail'))});
    if (r?.ok && slim(line)) return;
    ctx.render();
  }
  // 2026-12-24 (the owner: "when it replace it have to show on the woman or the man ... straight away"): one pasted piece is on: its card goes away,
  // so nothing stands before the figure; one line at the figure's feet says it, with Undo (ctx.done, ui/look-builder.js)
  function slim(line) {
    const T = S.tip, did = T?.did.at(-1); if (!T?.slim || !ctx.done || !did || did.body) return false;
    const moved = T.moved ? tv('apMoved', {name:S.res?.items?.[0]?.name || '', to:w('wnG_' + T.moved.to), from:w('wnG_' + T.moved.from)}) : '';
    S = {...fresh(), file:S.file, run:S.run + 1};
    ctx.done({n:did.n, step:did.step, box:T.box, text:[...line, moved].filter(Boolean).join(' ')});
    return true;
  }
  // the tip: what each of its cards put on, for that card's own Undo. {key: the card, n: on whom, step: a step of the look, body: () => the
  // body's sliders back}
  function went(key, n, r) { if (S.tip && r?.ok) S.tip.did.push({key:String(key), n, step:r.step !== false, body:typeof r.undo === 'function' ? r.undo : null}); }
  // ... take a card's things back, with all that went on the same character after them (steps come off in their order): the cards that are open again
  function takeBack(u) {
    const did = S.tip?.did || [], key = u ?? did.at(-1)?.key, at = did.findIndex(x=>x.key === key), n = did[at]?.n, back = at < 0 ? [] : did.filter((x, j)=>j >= at && x.n === n);
    const steps = back.filter(x=>x.step).length, keys = new Set(back.map(x=>x.key));
    if (S.tip) S.tip.did = did.filter(x=>!back.includes(x));
    for (const k of [...S.said.keys()]) if (keys.has(String(k))) { S.said.delete(k); S.on.delete(String(k)); }
    return {n, steps, bodies:back.map(x=>x.body).filter(Boolean).reverse()};
  }
  // the cards of the tip that still wait for something (an answer, Keep it)
  const cardKeys = R => !R ? [] : [...(R.person ? ['p'] : []), ...R.sets.map((x, k)=>'s' + k), ...R.items.slice(0, 4).map((x, i)=>String(i)), ...R.parts.slice(0, R.sets.length ? 2 : 4).map((x, i)=>'q' + i)].filter(k=>!S.tip?.gone.has(k));
  // 2.2.0 an outfit: its pieces that go on its character, each as itself where the game shows it, else its closest; the real ones last, so
  // that a close one never takes a real one's place. {list, left ({id, name}), near (how many are the closest), own (the clothes the character
  // comes in: they come with the character, also those no shop has)}
  const lookFor = o => o.look && (!ctx.hasLook || ctx.hasLook(o.who === 1 ? 1 : 0, o.look.id)) ? o.look : null;
  function setOf(o, k) {
    const n = o.who === 1 ? 1 : 0, look = S.plain.has(k) ? null : lookFor(o), has = new Set(o.items.map(it=>it.id)), all = look ? ctx.lookOwn?.(n, look.id) : null, own = all?.size && [...all].every(id=>has.has(id)) ? all : new Set();
    const rows = o.items.filter(it=>!own.has(it.id)).map(it=>({it, use:wearable(it)})), ok = rows.filter(x=>x.use && (target(x.it) === n || x.it.here === n)), real = x => CAN.has(x.it.way) && x.it.id === x.use.id;
    const seen = new Set(ok.filter(real).map(x=>x.use.id)), near = ok.filter(x=>!real(x) && !seen.has(x.use.id) && !!seen.add(x.use.id));
    // 2026-12-23 (XO2, the whole look): its parts and its NPC from IDs too, unless only the clothes are wanted (S.plain); what this version
    // can't put on (leftNames) is named with the rest that stays out
    const plain = S.plain.has(k), parts = ctx.parts && !plain ? (o.parts || []).map(partRow).filter(x=>x.how) : [], npc = !plain && o.npc && ctx.wearSet ? o.npc : null;
    return {n, own, parts, npc, skin:!plain && o.skin === true, without:!plain ? o.without || [] : [], list:[...near, ...ok.filter(real)].map(x=>({id:x.use.id, state:x.use.state, name:x.use.name || x.it.name, from:x.it.id})), near:near.length,
      left:[...rows.filter(x=>!ok.includes(x)).map(x=>({id:x.it.id, state:x.it.state || '', name:x.it.name || hex(x.it.id)})), ...(plain ? [] : (o.leftNames || []).map(name=>({id:'', name})))]};
  }
  // ... the three groups of a set by name: how many go on now, costume pieces, what stays out (2026-12-23)
  function groups(v, o) {
    const isCos = id => !!ctx.costume?.(v.n, id), cos = [...v.list.filter(x=>isCos(x.id)).map(x=>x.name || hex(x.id)), ...v.left.filter(x=>x.id && isCos(x.id)).map(x=>x.name || hex(x.id))];
    const out = [...v.left.filter(x=>!(x.id && isCos(x.id))).map(x=>x.name || hex(x.id)), ...(o.left ? [o.left === 1 ? w('apUnknown1') : tv('apUnknownN', {n:o.left})] : [])];
    return {cos, out, now:v.list.filter(x=>!isCos(x.id)).length + v.parts.length + (v.npc ? 1 : 0)};
  }
  // ... is there more in it than clothes (the choice "Everything" / "Only the clothes")
  const setMore = o => !!(o.npc || (o.without || []).length || (ctx.parts && (o.parts || []).some(p=>partRow(p).how)));      // (a character alone keeps its tick box)
  const setNow = k => S.res?.sets?.[k] || null;
  async function wearSet(k) {
    const o = setNow(k), key = 's' + k;
    if (!o || o.problem || !ctx.wearSet) return;
    if (ctx.blocked?.()) { S.said.set(key, {kind:'bad', text:w('apBusy')}); ctx.render(); return; }
    const v = setOf(o, k), look = !S.plain.has(k) || !(v.list.length + v.parts.length) ? lookFor(o) : null;
    let r;
    try { r = await ctx.wearSet(v.n, {list:v.list, left:v.left, ids:o.items.map(it=>it.id).filter(Boolean), codes:o.items.map(it=>String(it.in || '').toLowerCase().replace(/^0x/, '')).filter(c=>/^[0-9a-f]{8}$/.test(c)), look:look ? look.id : '', name:o.name, ...(v.parts.length ? {parts:v.parts} : {}), ...(v.npc ? {npc:v.npc} : {}), ...(v.skin ? {skin:true} : {}), ...(v.without.length ? {without:v.without} : {})}); } catch (e) { r = {ok:false, why:ctx.errorText ? ctx.errorText(e) : ''}; }
    if (setNow(k) !== o) return;
    went(key, v.n, r);
    const many = Number.isFinite(Number(r?.n)) && r?.n !== undefined ? Number(r.n) : v.list.length + v.parts.length;
    const G = groups(v, o), cos = (Array.isArray(r?.costume) ? r.costume : G.cos).map(String), out = (Array.isArray(r?.miss) ? r.miss : G.out).map(String);   // (what the studio really put on: the same groups)
    const all = many + (look ? v.own.size : 0), isNow = look && !(o.without || []).length ? tv('apIsNow', {who:whoName(v.n), name:look.name}) : '';   // (2026-12-23: the person, and the clothes that came with them)
    const done = r?.person ? tv('wnOnePut', {name:r.person, button:gen()}) : [isNow, all > 1 ? tv('apAllDone', {n:all, button:gen()}) : tv('apDone', {who:whoName(v.n), button:gen()})].filter(Boolean).join(' ');
    S.said.set(key, r?.ok ? {kind:'ok', costume:cos.length > 0, text:[done, cos.length ? tv('apCostume', {list:cos.join(', '), button:w('wnOutfit')}) : '', out.length ? tv('apStaysOut', {list:out.join(', ')}) : '', String(r?.note || '')].filter(Boolean).join(' ')}
      : {kind:'bad', text:String(r?.why || w('apFail'))});
    ctx.render();
  }
  // the NPC a code names: the whole person goes on (the Look builder's takePerson, into the changes at once; its own line there has Undo)
  async function wearPerson(k) {
    const p = S.res?.person, r = p?.rows[k];
    if (!r || !ctx.person) return;
    if (ctx.blocked?.()) { S.said.set('p', {kind:'bad', text:w('apBusy')}); ctx.render(); return; }
    let a;
    try { a = await ctx.person(r.n, r.look, {name:r.name}); } catch (e) { a = {ok:false, why:ctx.errorText ? ctx.errorText(e) : ''}; }
    if (S.res?.person !== p) return;
    if (a?.ok && TIP) { close(); ctx.render(); return; }
    S.said.set('p', a?.ok ? {kind:'ok', text:tv('apDone', {who:whoName(r.n), button:gen()})} : {kind:'bad', text:String(a?.why || w('apFail'))});
    ctx.render();
  }
  // hair, a beard, a tattoo, the body's sliders: into the look like a piece (the Look builder's takeParts); 'body': its whole character
  async function wearPart(i, sure = false, to = null) {
    const p = S.res?.parts?.[i], x = p && partRow(p), key = 'q' + i;
    if (!x || !(x.how ? ctx.parts : x.look && ctx.person)) return;
    if (ctx.blocked?.()) { S.said.set(key, {kind:'bad', text:w('apBusy')}); ctx.render(); return; }
    const n = to === 0 || to === 1 ? to : partSide(x);
    if (x.how && !sure && n !== sideNow() && !x.why) { S.ask = {part:i}; ctx.render(); later(() => ctx.find?.(`#${P}-yes`)?.focus?.({preventScroll:true})); return; }   // (a body we know is for that one: no question)
    S.ask = null;
    let r;
    try { r = x.how ? await ctx.parts(n, [x]) : await ctx.person(n, x.look, {name:x.from[0] || ''}); } catch (e) { r = {ok:false, why:ctx.errorText ? ctx.errorText(e) : ''}; }
    if (S.res?.parts?.[i] !== p) return;
    if (r?.ok && !x.how && TIP) { close(); ctx.render(); return; }
    tell(key, n, r);
    if (x.whole) { if (r?.ok) S.on.set(key, n); else S.on.delete(key); }      // (a whole body: on whom it is now, for its card)
    if (r?.ok && slim([r.text || tv('wnTook', {name:partName(x), who:whoName(n)})])) return;
    ctx.render();
  }
  // 2026-12-24 "Put it on Lucia instead": the body comes off here (exactly what was there comes back) and goes on the other one; the studio turns.
  // Its Undo then gives the other one's body back too
  async function moveBody(i) {
    const key = 'q' + i, p = S.res?.parts?.[i], x = p && partRow(p), on = S.on.get(key);
    if (!TIP || !x?.whole || on === undefined || !S.tip?.did.some(d=>d.key === key && d.body)) return;
    if (ctx.blocked?.()) { S.said.set(key, {kind:'bad', text:w('apBusy')}); ctx.render(); return; }
    const b = takeBack(key);
    if (b.steps) ctx.undo?.(b.steps, b.n);
    for (const body of b.bodies) body();
    await wearPart(i, true, 1 - on);
    if (S.res?.parts?.[i] === p) first();
  }
  function tell(key, n, r) {      // what happened with a part, in its card; the tip keeps what its Undo needs
    went(key, n, r);
    S.said.set(key, r?.ok ? {kind:'ok', text:r.text || tv('apPartDone', {who:whoName(n), button:gen()})} : {kind:'bad', text:String(r?.why || w('apFail'))});
  }
  async function wearAll(sure = false) {
    const list = (S.res?.items || []).map((it, i)=>[i, it, wearable(it), target(it)]).filter(([, , u, n])=>u && n !== null);
    const parts = ctx.parts ? (S.res?.parts || []).map((p, i)=>[i, partRow(p), partSide(partRow(p))]).filter(([, x])=>x.how) : [];
    if (!list.length && !parts.length) return;
    if (ctx.blocked?.()) { S.all = w('apBusy'); ctx.render(); return; }
    const open = ctx.side ? ctx.side() : 0, other = list.find(([, , , n])=>n !== open) || parts.map(x=>[0, 0, 0, x[2]]).find(x=>x[3] !== open);
    if (!sure && other) { S.ask = {all:true, n:other[3]}; ctx.render(); later(() => ctx.find?.(`#${P}-yes`)?.focus?.({preventScroll:true})); return; }
    S.ask = null;
    let ok = 0;
    for (const [i, it, use, n] of list) {
      let r;
      try { r = await ctx.wear(n, use, it); } catch (e) { r = {ok:false, why:''}; }
      if (r?.ok) ok++;
      S.said.set(i, r?.ok ? {kind:'ok', text:tv('apDone', {who:whoName(n), button:gen()})} : {kind:'bad', text:String(r?.why || w('apFail'))});
    }
    for (const [i, x, n] of parts) {
      let r;
      try { r = await ctx.parts(n, [x]); } catch (e) { r = {ok:false, why:''}; }
      if (r?.ok) ok++;
      tell('q' + i, n, r);
    }
    S.all = tv('apAllDone', {n:ok, button:gen()});
    ctx.render();
  }
  // 2026-12-24 (the owner: "Only they can copy XO codes ... So people will always come to us"): Copy code gives OUR code of the piece or part
  // (ui/xo-codes.js), never the game's number or another tool's code; the number stays readable beside it as text
  const BB_OF = {hair:'style', colour:'colour', beard:'beard', beardColour:'beardColour', brows:'brows', lashes:'lashes'};
  function xoItem(it) { const X = window.XOCodes, n = it ? target(it) ?? sideNow() : null; return X?.make && it?.id ? X.make(n, [[it.id, it.state || BASE]], {name:it.name || ''}) || '' : ''; }
  function xoPart(p) {
    const X = window.XOCodes, r = p && partRow(p); if (!X?.make || !r?.how) return '';
    const n = partSide(r), q = r.how === 'bb' && BB_OF[r.kind] ? {how:'bb', kind:BB_OF[r.kind], id:r.id} : r.how === 'ink' || r.how === 'cos' ? {how:r.how, id:r.id} : r.how === 'lp' ? {how:'lp', kind:r.kind, id:r.id}
      : r.how === 'body' && r.shape && Object.keys(r.shape).length ? {how:'body', kits:Object.values(r.shape), whole:!!r.whole} : null;
    try { return q ? X.make(n, [], {parts:[q]}) || '' : ''; } catch { return ''; }
  }
  const copyBtn = (id, data, code, label) => code ? `<span class="ap-hex"><code>${esc(label)}</code></span><button type="button" class="ap-btn ap-copy" id="${id}" data-action="apCopy" ${data} title="${W('apCopy')}" aria-label="${W('apCopy')}: ${esc(label)}">${ctx.icon('copy')}<span>${W('apCopy')}</span></button>` : label ? `<span class="ap-hex"><code>${esc(label)}</code></span>` : '';
  async function copy(code) {
    if (!code || !/^XO\d-/.test(code)) return;
    try { await navigator.clipboard.writeText(code); ctx.toast?.(tv('apCopied', {code})); }
    catch { ctx.toast?.(w('apCopyNo'), 'error'); }
  }

  // ---- Catch what I copy: the clipboard read once when the page gets the focus back (never while the switch is off)
  async function tick() {
    if (!catching || clipBusy || !armed) return;
    if (ctx.file && !ctx.file()) return;           // no save open: nothing to put it on
    armed = false;
    const clip = typeof navigator === 'object' ? navigator.clipboard : null;
    if (!clip || typeof clip.readText !== 'function') { catchNo = true; ctx.render(); return; }
    clipBusy = true;
    let text = '';
    try { text = String(await clip.readText() ?? ''); catchNo = false; } catch { catchNo = true; text = ''; }
    clipBusy = false;
    const f = text ? fp(text) : '';
    if (!text.trim() || text.length > MAX_TEXT || f === lastSeen || !isCode(text)) { ctx.render(); return; }
    lastSeen = f;
    if (ctx.toTip && (!ctx.shown || ctx.shown())) { ctx.toTip(text, true); return; }      // by the figure, as a question (nobody pasted it)
    const got = await read(text, 'catch');
    if (got && found(got)) { S.text = text.slice(0, 2000); if (ctx.shown && !ctx.shown()) ctx.open?.(); ctx.render(); }
  }
  if (!TIP && !QUIET && typeof window.addEventListener === 'function') {
    window.addEventListener('focus', () => { void tick(); });
    window.addEventListener('blur', () => { armed = true; });
  }
  if (!TIP && !QUIET && typeof document === 'object' && typeof document.addEventListener === 'function') {
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') armed = true; });
    // a picture or link dragged from the site onto the box or the figure: read like a paste
    const spot = e => e?.target?.closest?.('#ap-bar, [data-ap-drop], .lkb-stage, .lkb-stagebox');
    document.addEventListener('dragover', e => { if (spot(e) && e.dataTransfer) { e.preventDefault?.(); e.dataTransfer.dropEffect = 'copy'; } });
    document.addEventListener('drop', e => { if (!spot(e) || !e.dataTransfer) return; const text = dropped(e.dataTransfer); if (!text) return; e.preventDefault?.();
      if (ctx.toTip && e.target.closest('.lkb-stagebox')?.id) { ctx.toTip(text); return; }      // onto the figure: the tip
      S.text = text.slice(0, 2000); void read(text, 'drop'); });
  }
  // what a drop carries: the site's link or picture address first (text/uri-list), else the addresses in its html, else the text
  function dropped(dt) {
    const get = k => { try { return String(dt.getData(k) || ''); } catch { return ''; } };
    const uri = get('text/uri-list').split(/\r?\n/).filter(x=>x && !x.startsWith('#')).join('\n');
    const html = get('text/html'), refs = [...html.matchAll(/\b(?:href|src)\s*=\s*["']([^"'<>]{1,600})["']/gi)].map(m=>m[1].replace(/&amp;/g, '&')).filter(x=>/six\.mics\.dev|^\/(?:clothes|customize|img)(?:[/?]|$)/.test(x)).map(x=>x.startsWith('/') ? 'https://six.mics.dev' + x : x);
    return (uri || refs.join('\n') || get('text/plain')).slice(0, MAX_TEXT).trim();
  }

  // ---- the bar
  function line(it) {
    const u = it.use, n = target(it), c = onList(it);
    if (c) return ['warn', w(c.how === 'u' ? 'apListed' : 'apListedNear')];
    if (locked(it) || it.listed && it.adult) return ['bad', w('apAdult')];
    if (it.listed) return ['bad', w(it.body_ ? 'apPartWhole' : 'apNoWay')];
    switch (it.way) {
      case 'shop': return ['ok', w('apShop')];
      case 'npc': return ['ok', w('apNpc')];
      case 'owned': return ['warn', [w('apOwned'), u ? tv('apNear', {name:u.name || hex(u.id)}) : ''].filter(Boolean).join(' ')];
      case 'same': return ['warn', u ? tv('apSame', {name:u.name || hex(u.id)}) : w('apNoWay')];
      case 'near': return ['warn', u ? tv('apNear', {name:u.name || hex(u.id)}) : w('apNoWay')];
      case 'other': return ['warn', u && n !== null ? tv('apOther', {who:whoName(n), name:u.name || hex(u.id)}) : w('apOtherNo')];
      default: return ['bad', w('apNoWay')];
    }
  }
  const dots = c => cols(c).map(v=>`<i class="ap-dot" style="background:${v}"></i>`).join('');
  function card(it, i) {
    const list = onList(it), n = list ? list.n : target(it), use = wearable(it), off = !!ctx.blocked?.() || S.busy, said = S.said.get(i), [kind, text] = line(it);
    const pic = locked(it) ? '' : (it.id && (it.body !== 'other' || forAny(it)) ? ctx.pic?.(forAny(it) ? n : it.who, it.id, ICON[it.cat] || 'hanger') : '') || (ctx.picBox ? ctx.picBox('g', {code:it.id, pic:it.pic, credit:it.credit || ctx.credit, icon:ICON[it.cat] || 'hanger', square:true}) : '');
    const place = it.key && ctx.placeName?.(it.key) || (t('wardGroup') || {})[it.cat] || (t('wardGroup') || {}).other || '';
    // 2026-12-23 (#36, first-time users: "For Lucia" beside "can't show this one"): a piece that can't go on says only why
    const who = kind === 'bad' || (list || forAny(it)) && it.who === null ? '' : it.body === 'other' ? w('apOtherBody') : tv('apFor', {who:whoName(it.who)});
    const colours = it.colours.length > 1 ? `<div class="ap-cols" role="group" aria-label="${W('apColours')}"><small class="ap-colsh">${W('apColours')}</small>${it.colours.slice(0, 24).map((c, k)=>`<button type="button" class="ap-col${c.id === it.id ? ' on' : ''}${CAN.has(c.way) ? ' shows' : ''}" id="${P}-col-${i}-${k}" data-action="apColour" data-i="${i}" data-k="${k}" aria-pressed="${c.id === it.id}" title="${esc((c.name || hex(c.id)) + (CAN.has(c.way) ? ' · ' + w('apShop') : ''))}" ${off ? 'disabled' : ''}>${dots(c.c) || '<i class="ap-dot"></i>'}</button>`).join('')}</div>` : '';
    const like = it.like.length && !CAN.has(it.way) ? `<div class="ap-like"><small>${W('apLike')}</small>${it.like.slice(0, 4).map((c, k)=>`<button type="button" class="ap-lk" id="${P}-lk-${i}-${k}" data-action="apLike" data-i="${i}" data-k="${k}" ${off ? 'disabled' : ''}>${esc(c.name || hex(c.id))}</button>`).join('')}</div>` : '';
    const ask = S.ask && S.ask.i === i ? `<div class="ap-ask" role="alertdialog" aria-label="${W('apAsk', {who:whoName(n)})}"><p>${W('apAsk', {who:whoName(n)})}</p><button type="button" class="ap-btn main" id="${P}-yes" data-action="apYes" data-i="${i}">${ctx.icon('check')}<span>${W('apYes')}</span></button><button type="button" class="ap-btn" id="${P}-no" data-action="${TIP ? 'apClose' : 'apNo'}" data-u="${i}">${W('apNo')}</button></div>` : '';
    const btns = TIP && (ask || said?.kind === 'ok') ? '' : [use && n !== null ? `<button type="button" class="ap-btn main" id="${P}-wear-${i}" data-action="apWear" data-i="${i}" ${off ? 'disabled' : ''}>${ctx.icon('plus')}<span>${W(CAN.has(it.way) ? 'apWear' : 'apWearUse', {who:whoName(n)})}</span></button>` : list ? `<button type="button" class="ap-btn main" id="${P}-wear-${i}" data-action="apWear" data-i="${i}" ${off ? 'disabled' : ''}>${ctx.icon('plus')}<span>${W(list.how === 'u' ? 'apOnFig' : 'apWear', {who:whoName(n)})}</span></button>` : '',
      it.use && !CAN.has(it.way) ? `<button type="button" class="ap-btn" id="${P}-use-${i}" data-action="apUse" data-i="${i}" ${off ? 'disabled' : ''}>${W('apUse')}</button>` : '',
      it.id && (CAN.has(it.way) || locked(it) || !TIP && kind !== 'bad') ? copyBtn(`${P}-copy-${i}`, `data-i="${i}"`, xoItem(it), hex(it.id)) : ''].join('');      // (2026-12-25: no code to copy of a piece that can't go on: pasted, it led to this very card again; the tip was given it a moment ago)
    const msg = said ? saidLine(said, i) : '';
    return `<article class="ap-card ap-w-${it.way}${said?.kind === 'ok' ? ' done' : ''}" id="${P}-c-${i}" data-way="${it.way}">${pic ? `<div class="ap-pic">${pic}</div>` : ''}<div class="ap-body">`
      + `<b class="ap-name">${esc(locked(it) ? hex(it.id) : it.name || hex(it.id) || it.model)}</b><small class="ap-sub">${esc([who, place, it.colour?.name].filter(Boolean).join(' · '))}</small>`
      + `${i === 0 && S.tip?.moved && !ask ? `<p class="ap-note ap-moved" id="${P}-moved" role="status">${ctx.icon('info')}<span>${W('apMoved', {name:it.name || hex(it.id), to:w('wnG_' + S.tip.moved.to), from:w('wnG_' + S.tip.moved.from)})}</span></p>` : ''}${it.template ? `<p class="ap-note">${W('apTemplate')}</p>` : ''}<p class="ap-way ${kind}">${ctx.icon(kind === 'ok' ? 'check' : kind === 'warn' ? 'info' : 'alert')}<span>${esc(text)}</span></p>`
      + `${colours}${like}<div class="ap-acts">${btns}</div>${ask}${msg}</div></article>`;
  }
  // what happened, and in the tip its two buttons: take it back, or fine
  // (u: the card. Two cards of the tip can both be on: each has its own two, the newest one the ids the keyboard goes to)
  const saidLine = (x, u) => { const more = S.tip && S.tip.did.at(-1)?.key !== String(u) ? '-' + u : '';
    return `<p class="ap-said ${x.kind}" role="status">${ctx.icon(x.kind === 'ok' ? 'check' : 'alert')}<span>${esc(x.text)}</span></p>`
      + (TIP && x.kind === 'ok' ? `<div class="ap-acts"><button type="button" class="ap-btn main" id="xt-ok${more}" data-action="apClose" data-u="${u}">${W('apOk')}</button><button type="button" class="ap-btn" id="xt-undo${more}" data-action="apUndo" data-u="${u}">${ctx.icon('undo')}<span>${W('apUndo')}</span></button></div>` : ''); };
  // 2.2.0 an outfit's card: its pieces, the character it was made on, one button
  function setCard(o, k) {
    if (o.problem) return `<article class="ap-set bad" id="${P}-s-${k}"><p class="ap-said bad" role="alert">${ctx.icon('alert')}<span><b class="ap-name">${esc(o.code.length > 24 ? o.code.slice(0, 22) + '…' : o.code)}</b> ${esc(ctx.why?.(o.problem) || w('apNothing'))}</span></p></article>`;
    const v = setOf(o, k), said = S.said.get('s' + k), look = lookFor(o), off = !!ctx.blocked?.() || S.busy, who = whoName(v.n), rows = [...o.items, ...v.parts], onIds = new Set(v.list.map(x=>x.id));
    const tile = it => { if (it.kind) { const name = partName(it); return `<li class="ap-tile ok" title="${esc(name)}"><span class="ap-tpic" aria-hidden="true">${partPic(it)}</span><small>${esc(name)}</small></li>`; }
      const own = v.own.has(it.id), u = own ? {id:it.id, name:it.name} : wearable(it), on = own || (u && (target(it) === v.n || it.here === v.n) && onIds.has(u.id)), kind = !on ? 'no' : own || (u.id === it.id && CAN.has(it.way)) ? 'ok' : 'near', id = on ? u.id : it.id, name = (on ? u.name : '') || it.name || hex(it.id);
      return `<li class="ap-tile ${kind}" title="${esc(name)}"><span class="ap-tpic" aria-hidden="true">${ctx.pic?.(v.n, id, ICON[it.cat] || 'hanger') || (ctx.picBox ? ctx.picBox('g', {code:kind === 'near' ? '' : id, pic:kind === 'near' ? '' : it.pic, credit:it.credit || ctx.credit, icon:ICON[it.cat] || 'hanger', square:true}) : '')}</span><small>${esc(name)}</small></li>`; };
    const only = rows.length === 1 && !look ? rows[0] : null;                           // (one thing for this character is no outfit: its own name)
    // 2026-12-23 (the lead's live try: a friend's code with Mandy in it said "Outfit for Lucia", and nothing said that Lucia becomes Mandy):
    // the person's own name and face are the head of the card, and a line says so where there is no tick box for it
    const person = look && !S.plain.has(k) && !(o.without || []).length ? look : null;
    const title = o.name || (only && ((only.kind ? partName(only) : only.name) || '')) || (person || (!rows.length && look) ? look.name : tv('apSet', {who})), left = [...v.left.slice(0, 5).map(x=>x.name), ...(v.left.length > 5 || o.left ? ['+' + (Math.max(0, v.left.length - 5) + o.left)] : [])];
    const face = look ? ctx.facePic?.(v.n, look.id) || '' : '';
    // 2026-12-23 more than clothes in it (a character, hair, tattoos ...): "Everything" / "Only the clothes"
    const choice = setMore(o) && o.items.length ? `<div class="ap-acts ap-segs" role="group" aria-label="${W('apEvery')}">${[[false, 'apEvery'], [true, 'apOnlyWear']].map(([p, key])=>`<button type="button" class="ap-btn ap-seg${S.plain.has(k) === p ? ' main on' : ''}" id="${P}-plain-${k}-${p ? 1 : 0}" data-action="apWith" data-k="${k}" data-plain="${p ? 1 : 0}" aria-pressed="${S.plain.has(k) === p}"${off || said?.kind === 'ok' ? ' disabled' : ''}>${W(key)}</button>`).join('')}</div>` : '';
    const tick = choice || !(look && rows.length) ? '' : `<label class="ap-with" for="${P}-with-${k}"><input type="checkbox" id="${P}-with-${k}" data-action="apWith" data-k="${k}"${S.plain.has(k) ? '' : ' checked'}${off || said?.kind === 'ok' ? ' disabled' : ''}>${face ? `<span class="ap-wface" aria-hidden="true">${face}</span>` : ''}<span>${esc(tv('apWithLook', {name:look.name}))}</span></label>`;
    // 2026-12-23 SHARE (the lead's live try): three groups by name, the same before and after the press: goes on now / costume pieces (on the
    // figure, in the save only with "Save as an outfit") / stays out (no drawing data); every name, no "+2"
    const G = groups(v, o);
    const put = said?.kind === 'ok';                                                    // (2026-12-23: the answer names the groups again: before the press only)
    const NP = window.NpcParts, keepParts = look && (o.without || []).length ? (NP?.PARTS || ['face', 'hair', 'body', 'clothes']).filter(p=>p !== 'clothes' && !o.without.includes(p)) : null;   // 2026-12-23 Take from this NPC
    const takeLine = keepParts && NP?.say ? NP.say({lang:()=>ctx.lang?.() || 'en'}, 'get', {name:look.name, parts:keepParts.map(p=>NP.say({lang:()=>ctx.lang?.() || 'en'}, 'p_' + p)).join(', ')}) : '';
    const also = person && choice ? `<p class="ap-with ap-also" id="${P}-also-${k}">${face ? `<span class="ap-wface" aria-hidden="true">${face}</span>` : ''}<span>${esc(tv('apWithLook', {name:look.name}))}</span></p>` : '';
    const notes = [takeLine, v.near ? tv('apSetNear', {n:v.near}) : '', !put && (G.cos.length || G.out.length) ? tv('apGoNow', {n:G.now}) : '', !put && G.cos.length ? tv('apCostume', {list:G.cos.join(', '), button:w('wnOutfit')}) : '',
      !put && G.out.length ? tv('apStaysOut', {list:G.out.join(', ')}) : '', o.lookGone || (o.look && !look) ? w('apLookGone') : ''].filter(Boolean);
    const can = v.list.length || v.parts.length || look || v.npc;
    return `<article class="ap-set${said?.kind === 'ok' ? ' done' : ''}" id="${P}-s-${k}" data-who="${v.n}"><header class="ap-seth"><span class="ap-setf" aria-hidden="true">${(person || !rows.length) && face ? face : ctx.face?.(v.n) || ''}</span><span class="ap-sett"><b class="ap-name">${esc(title)}</b>`
      + `<small class="ap-sub">${esc([tv('apFor', {who}), rows.length > 1 ? tv('apSetN', {n:rows.length}) : ''].filter(Boolean).join(' · '))}</small></span></header>`
      + `${rows.length || v.npc ? `<ul class="ap-tiles">${v.npc ? `<li class="ap-tile ok"><span class="ap-tpic" aria-hidden="true"><span class="ap-ico">${ctx.icon('user')}</span></span><small>${W('apNpcTile')}</small></li>` : ''}${v.skin ? `<li class="ap-tile ok ap-skin"><span class="ap-tpic" aria-hidden="true"><span class="ap-ico">${ctx.icon('user')}</span></span><small>${esc(window.NpcParts?.say?.({lang:()=>ctx.lang?.() || 'en'}, 'csSkinMatch') || '')}</small></li>` : ''}${rows.map(tile).join('')}</ul>` : ''}${tick}${choice}${put ? '' : also}${notes.map(x=>`<p class="ap-note">${ctx.icon('info')}<span>${esc(x)}</span></p>`).join('')}`
      + (said ? saidLine(said, 's' + k) : '') + (said?.kind === 'ok' && said.costume && ctx.saveOutfit ? `<div class="ap-acts"><button type="button" class="ap-btn main" id="${P}-outfit-${k}" data-action="apOutfit" data-k="${k}"${off ? ' disabled' : ''}>${ctx.icon('shirt')}<span>${esc(w('wnOutfit'))}</span></button></div>` : '') + (said?.kind === 'ok' && ctx.worked && /^XO\d-/.test(o.code) ? (on => `<button type="button" class="ap-btn ap-worked${on ? ' on' : ''}" id="${P}-worked-${k}" data-action="apWorked" data-k="${k}" aria-pressed="${on}" title="${W('apWorkedTip')}">${ctx.icon(on ? 'check' : 'info')}<span>${W('apWorked')}</span></button>`)(!!ctx.worked(o.code)) : '')   // 2026-12-23 the user's own mark, on this PC only
      + (TIP && said?.kind === 'ok' ? '' : `<div class="ap-acts">${can ? `<button type="button" class="ap-btn main" id="${P}-set-${k}" data-action="apSet" data-k="${k}"${off ? ' disabled' : ''}>${ctx.icon('check')}<span>${esc(tv(rows.length ? 'apWearSet' : 'apWear', {who}))}</span></button>` : `<p class="ap-said bad">${ctx.icon('alert')}<span>${W('apNoWay')}</span></p>`}`
        + `${TIP ? `<button type="button" class="ap-btn" id="xt-no${k ? '-s' + k : ''}" data-action="apClose" data-u="s${k}">${W('apNo')}</button>` : ''}</div>`) + `</article>`;
  }

  function personCard(p) {
    if (!p) return '';
    const one = p.rows[0], npc = p.name || p.model, said = S.said.get('p'), off = !!ctx.blocked?.() || S.busy;
    const say = p.kind === 'npc' ? (p.total > 1 ? tv('adCodeSome', {n:p.total}) : p.same && npc && npc !== one?.name ? tv('adCodeSame', {npc, name:one?.name || ''}) : one ? tv('adCodeNpc', {name:one.name}) : w('adCodeKnown'))
      : p.kind === 'player' ? tv('adCodePlayer', {who:npc}) : w({face:'adCodeFace', list:'adCodeList', left:'adCodeLeft'}[p.kind] || 'adCodeKnown');
    const rows = p.rows.map((r, k)=>{ const face = ctx.facePic?.(r.n, r.look) || ctx.face?.(r.n) || '', put = tv('adPut', {who:whoName(r.n)});
      return `<div class="ap-prow"><span class="ap-setf" aria-hidden="true">${face}</span><b class="ap-name">${esc(r.name)}</b><button type="button" class="ap-btn main" id="${P}-npc-${k}" data-action="apNpc" data-k="${k}" aria-label="${esc(put + ': ' + r.name)}"${off ? ' disabled' : ''}>${ctx.icon('swap')}<span>${esc(put)}</span></button></div>`; }).join('');
    return `<article class="ap-set ap-person${said?.kind === 'ok' ? ' done' : ''}" id="${P}-person" data-kind="${p.kind}"><p class="ap-way ${p.rows.length ? 'ok' : 'warn'}" role="status">${ctx.icon(p.rows.length ? 'user' : 'info')}<span>${esc(say)}</span></p>${rows ? `<div class="ap-prows">${rows}</div>` : ''}${said ? `<p class="ap-said ${said.kind}" role="status">${ctx.icon(said.kind === 'ok' ? 'check' : 'alert')}<span>${esc(said.text)}</span></p>` : ''}</article>`;
  }
  // a code that is no clothes: what it is, whose, one button
  const bars = x => [x.name, tv('apPartBars', {n:x.n})].filter(Boolean).join(' · ');
  // 2026-12-23: "Tattoo: right forearm", "Lipstick" (look_parts / tattoo_places), not "Tattoos and skin marks"
  const pw = p => { const v = p ? w('lpP_' + p) : ''; return v && v !== 'lpP_' + p ? v : ''; };
  const kindOf_ = x => (x.kind === 'tattoos' || x.kind === 'skin') && (x.what || x.part) ? (x.what === 'makeup' ? (pw(x.part) ? cap(pw(x.part)) : w('lpKmakeup') || w(PKIND[x.kind]))
    : pw(x.part) ? tv('apPartTat', {part:pw(x.part)}) : w(PKIND[x.kind])) : PKIND[x.kind] ? w(PKIND[x.kind]) : '';
  const cap = v => String(v || '').charAt(0).toUpperCase() + String(v || '').slice(1);
  const partName = x => x.kind === 'sliders' && x.n > 1 ? bars(x) : ctx.partName?.(partSide(x), x) || x.name || (x.from.length ? x.from.join(', ') : '') || kindOf_(x);
  const partPic = x => { const ico = PICON[x.kind] || 'edit'; return (['slider', 'sliders', 'layer'].includes(x.kind) ? '' : ctx.partPic?.(partSide(x), x, ico)) || `<span class="ap-ico">${ctx.icon(ico)}</span>`; };
  // 2026-12-24 A WHOLE BODY's card (the owner: "It will read everything ... It will show what it has ... it depends if it's for male or female"):
  // its name (a body we know, the code's own, else how many sliders), ONE line for whom and why, a few plain words, every slider with its amount
  // as on the Body Sliders page (ctx.bodyList: {groups: [{g, name, rows: [{id, name, a, kind}]}], all: {muscle, weight}}; without it, no list),
  // and in the tip OK, Undo and "Put it on the other one instead" (apMove)
  const narrow = () => { try { return !!window.matchMedia?.('(max-width: 620px)')?.matches || (window.innerWidth > 0 && window.innerWidth <= 620); } catch { return false; } };
  function bodyLine(x, on) {
    const n = on ?? partSide(x), who = whoName(n), k = x.known;
    if (on !== undefined && x.why && on !== x.who) return tv('apBodyOn', {who});
    switch (x.why) {
      case 'code': return tv('apBodyCode', {who});
      case 'text': return tv('apBodyText', {who});
      case 'players': return k ? tv('apBodyPlayers', {name:k, who}) : tv('apBodyCode', {who});
      case 'game': return k ? tv('apBodyGame', {name:k}) : tv('apBodyCode', {who});
      case 'near': return k ? tv('apBodyNear', {name:k, who}) : tv('apBodyCode', {who});
      case 'with': return tv('apBodyWith', {who});
      default: return on !== undefined ? tv('apBodyNoneOn', {who}) : w('apBodyNone');
    }
  }
  const amt = a => { const v = Math.round(Number(a) * 100); return !Number.isFinite(v) || v === 0 ? '0' : (v > 0 ? '+' : '\u2212') + Math.abs(v); };   // (the game's 1.0 is 100, as on the Body Sliders page)
  function bodyList(x) {
    let L = null;
    try { L = ctx.bodyList ? ctx.bodyList(x.shape || {}) : null; } catch { L = null; }
    const groups = (Array.isArray(L?.groups) ? L.groups : []).slice(0, 12).map(g=>({g:str(g.g, 16), name:str(g.name, 40), rows:(Array.isArray(g.rows) ? g.rows : []).slice(0, 40).filter(r=>r && Number.isFinite(Number(r.a))).map(r=>({id:str(r.id, 8), name:str(r.name, 40), a:Math.max(-1, Math.min(1, Number(r.a))), kind:['muscle', 'weight'].includes(r.kind) ? r.kind : ''}))})).filter(g=>g.rows.length);
    return {groups, all:{muscle:Math.floor(Number(L?.all?.muscle) || 0), weight:Math.floor(Number(L?.all?.weight) || 0)}};
  }
  function bodyCard(p, i) {
    const x = partRow(p), key = 'q' + i, said = S.said.get(key), on = S.on.get(key), n = on ?? partSide(x), off = !!ctx.blocked?.() || S.busy, id = `data-q="${i}"`;
    const bars_ = tv('apPartBars', {n:x.n}), title = x.known || x.name || bars_, L = bodyList(x), rows = L.groups.flatMap(g=>g.rows);
    // a few plain words: muscles and weight on average (only the sliders the code sets)
    const avg = kind => { const r = rows.filter(y=>y.kind === kind); return r.length ? r.reduce((s, y)=>s + y.a, 0) / r.length : null; }, m = avg('muscle'), wt = avg('weight');
    const looks = [m === null ? '' : m >= 0.6 ? w('apBodyVMuscle') : m >= 0.3 ? w('apBodyMuscle') : '', wt === null ? '' : wt <= -0.6 ? w('apBodyVSlim') : wt <= -0.3 ? w('apBodySlim') : wt >= 0.7 ? w('apBodyVHeavy') : wt >= 0.4 ? w('apBodyHeavy') : ''].filter(Boolean);
    const plain = looks.length ? tv('apBodyLooks', {list:looks.join(', ')}) : m !== null || wt !== null ? w('apBodyMid') : '';
    // the list: a kind with one amount on every one of its sliders is one line ("Muscles +80 everywhere"); the rest by part of the body
    const one = kind => { const r = rows.filter(y=>y.kind === kind); return r.length > 1 && r.length === L.all[kind] && r.every(y=>y.a === r[0].a) ? r[0].a : null; };
    const flat = {muscle:one('muscle'), weight:one('weight')}, bar = a => `<span class="ap-bbar" aria-hidden="true"><i style="left:${a < 0 ? 50 + a * 50 : 50}%;width:${Math.abs(a) * 50}%"></i></span>`;
    const li = (name, a) => `<li><span>${esc(name)}</span><b>${esc(amt(a))}</b>${bar(a)}</li>`;
    const open = S.list.has(key) ? S.list.get(key) : !narrow();
    const list = rows.length ? `<button type="button" class="ap-btn ghost ap-blist" id="${P}-list-${i}" data-action="apList" ${id} aria-expanded="${open}" aria-controls="${P}-bl-${i}">${W(open ? 'apBodyHide' : 'apBodyShow', {n:x.n})}</button>`
      + (open ? `<div class="ap-bl" id="${P}-bl-${i}">${[['muscle', 'apBodyAllM'], ['weight', 'apBodyAllW']].filter(([k])=>flat[k] !== null).map(([k, word])=>`<ul class="ap-bg"><li class="ap-ball"><span>${esc(tv(word, {v:amt(flat[k])}))}</span>${bar(flat[k])}</li></ul>`).join('')}`
        + L.groups.map(g=>{ const r = g.rows.filter(y=>!(y.kind && flat[y.kind] !== null)); return r.length ? `<section class="ap-bgrp"><small>${esc(g.name)}</small><ul class="ap-bg">${r.map(y=>li(y.name, y.a)).join('')}</ul></section>` : ''; }).join('') + `</div>` : '') : '';
    const ask = S.ask?.part === i ? `<div class="ap-ask" role="alertdialog" aria-label="${W('apPartAsk', {who:whoName(n)})}"><p>${W('apPartAsk', {who:whoName(n)})}</p><button type="button" class="ap-btn main" id="${P}-yes" data-action="apYes" ${id}>${ctx.icon('check')}<span>${W('apYes')}</span></button><button type="button" class="ap-btn" id="${P}-no" data-action="${TIP ? 'apClose' : 'apNo'}" data-u="q${i}">${W('apNo')}</button></div>` : '';
    const put = TIP && (ask || said?.kind === 'ok') ? '' : `<div class="ap-acts"><button type="button" class="ap-btn main" id="${P}-part-${i}" data-action="apWear" ${id}${off ? ' disabled' : ''}>${ctx.icon('plus')}<span>${W('apPartPut', {who:whoName(n)})}</span></button></div>`;
    const other = TIP && said?.kind === 'ok' && on !== undefined && S.tip?.did.some(d=>d.key === key && d.body) ? `<div class="ap-acts"><button type="button" class="ap-btn" id="${P}-other${S.tip.did.at(-1)?.key !== key ? '-' + i : ''}" data-action="apMove" ${id}${off ? ' disabled' : ''}>${ctx.icon('swap')}<span>${W('apBodyOther', {who:whoName(1 - on)})}</span></button></div>` : '';
    return `<article class="ap-card ap-part ap-bodyc ap-w-shop${said?.kind === 'ok' ? ' done' : ''}" id="${P}-q-${i}" data-kind="sliders" data-who="${n}"><div class="ap-pic">${partPic(x)}</div><div class="ap-body"><b class="ap-name">${esc(title)}</b>`
      + `${title === bars_ ? '' : `<small class="ap-sub">${esc(bars_)}</small>`}<p class="ap-way ${x.why ? 'ok' : 'warn'} ap-bwho" role="status">${ctx.icon(x.why ? 'user' : 'info')}<span>${esc(bodyLine(x, on))}</span></p>`
      + `${plain ? `<p class="ap-note ap-blooks">${esc(plain)}</p>` : ''}${put}${ask}${said ? saidLine(said, key) : ''}${other}${list}</div></article>`;   // (the buttons first: the list may be long
  }
  function partCard(p, i) {
    if (partRow(p).kind === 'sliders' && partRow(p).whole) return bodyCard(p, i);
    const x = partRow(p), n = partSide(x), off = !!ctx.blocked?.() || S.busy, said = S.said.get('q' + i), none = !x.how, id = `data-q="${i}"`, name = partName(x);
    const names = x.from.join(', ') + (x.more ? ' +' + x.more : ''), text = !none ? '' : x.kind === 'layer' ? w('apPartPlace') : x.kind === 'body' ? (names ? tv('apPartOf', {name:names}) : w('apPartWhole')) : tv('apPartNum', {name});
    const ask = S.ask?.part === i ? `<div class="ap-ask" role="alertdialog" aria-label="${W('apPartAsk', {who:whoName(n)})}"><p>${W('apPartAsk', {who:whoName(n)})}</p><button type="button" class="ap-btn main" id="${P}-yes" data-action="apYes" ${id}>${ctx.icon('check')}<span>${W('apYes')}</span></button><button type="button" class="ap-btn" id="${P}-no" data-action="${TIP ? 'apClose' : 'apNo'}" data-u="q${i}">${W('apNo')}</button></div>` : '';
    const main = TIP && (ask || said?.kind === 'ok') ? '' : x.how ? `<button type="button" class="ap-btn main" id="${P}-part-${i}" data-action="apWear" ${id}${off ? ' disabled' : ''}>${ctx.icon('plus')}<span>${W('apPartPut', {who:whoName(n)})}</span></button>`
      : x.kind === 'body' && x.look && ctx.person ? `<button type="button" class="ap-btn main" id="${P}-part-${i}" data-action="apWear" ${id}${off ? ' disabled' : ''}>${ctx.icon('swap')}<span>${esc(tv('adPut', {who:whoName(n)}))}</span></button>` : '';
    const code = p.code && !(TIP && (ask || said?.kind === 'ok')) ? copyBtn(`${P}-copyq-${i}`, id, xoPart(p), p.code) : '';
    const title = none ? p.code || name : name;
    return `<article class="ap-card ap-part${none ? '' : ' ap-w-shop'}${said?.kind === 'ok' ? ' done' : ''}" id="${P}-q-${i}" data-kind="${x.kind}"><div class="ap-pic">${partPic(x)}</div><div class="ap-body"><b class="ap-name">${esc(title)}</b>`
      + `<small class="ap-sub">${esc([x.who === null ? '' : tv('apFor', {who:whoName(n)}), !none ? kindOf_(x) : ''].filter(Boolean).join(' · '))}</small>${text ? `<p class="ap-way warn">${ctx.icon('info')}<span>${esc(text)}</span></p>` : ''}`
      + `<div class="ap-acts">${main}${code}</div>${ask}${said ? saidLine(said, 'q' + i) : ''}</div></article>`;
  }
  const others = R => R ? R.npc.filter(x=>x.outfit !== null || !R.person || x.model !== R.person.model) : [];       // (what the person's card does not say yet)
  const npcNote = R => others(R).map(x=>`<p class="ap-note">${ctx.icon('users')}<span>${esc(x.outfit !== null ? tv('apNpcOutfit', {name:x.label || x.model, n:x.outfit}) : tv('apNpcRef', {name:x.label || x.model}))} · ${W('apNpcHelp')}</span></p>`).join('');

  // ---- the tip by the figure -----------------------------------------------------------------------------------------------
  const isOpen = () => TIP && !!S.tip;
  // box: whose field it is, full: something is on there now. Its text and its red line stay until the box closes or another text is typed
  const field = (box = '', full = false) => {
    if (S.typed && S.typed.box !== box) S.typed = null;
    const T = S.typed, wait = S.busy && !!S.tip?.field, bad = !wait && T?.why ? T.why : '';
    return `<div class="ap-mini${bad ? ' bad' : ''}" data-ap-tip><label class="ap-label" for="xt-in">${W(full ? 'wnReplaceCode' : 'wnPutCode')}</label>`
      + `<input type="text" id="xt-in" class="text-input" maxlength="4000" spellcheck="false" autocomplete="off" placeholder="${W('apPh')}" value="${esc(T?.text || '')}"${bad ? ' aria-invalid="true" aria-describedby="xt-bad"' : ''}${wait ? ' disabled' : ''}>`
      + `<button type="button" class="ap-btn main" id="xt-paste" data-action="apPaste"${wait ? ' disabled' : ''}>${ctx.icon(full ? 'swap' : 'plus')}<span>${W(full ? 'wnReplaceGo' : 'wnPutGo')}</span></button>`
      + (wait ? `<p class="ap-note" role="status">${W('apChecking')}</p>` : bad ? `<p class="ap-said bad" id="xt-bad" role="alert">${ctx.icon('alert')}<span>${esc(bad)}</span></p>` : '') + `</div>`;
  };
  const first = () => later(() => { const b = ctx.find?.('#xt-yes') || ctx.find?.('#xt-ok') || ctx.find?.('#xt-tip .ap-btn.main:not(.ap-seg):not(:disabled)') || ctx.find?.('#xt-x'); b?.focus?.({preventScroll:true}); clear(b); });   // Enter is the main button
  // 2026-12-23 (seen live in a window 864 high): the main button never hides behind the command bar at the foot of the window
  const clear = b => { const r = b?.getBoundingClientRect?.(), bar = ctx.find?.('.action-bar')?.getBoundingClientRect?.(), foot = (bar?.height && bar.top) || window.innerHeight; if (r?.height && foot && r.bottom > foot - 8) window.scrollBy?.(0, Math.ceil(r.bottom - foot + 20)); };
  function close() { const had = !!S.tip; if (!had && !S.typed) return false; S = {...fresh(), file:S.file, run:S.run + 1}; return had; }      // (the field's text and red line go too)
  async function paste(text, {box = '', ask = false, stay = false, field:mine = false} = {}) {
    if (!TIP) return null;
    sync();
    const me = S.tip = {box, did:[], gone:new Set(), field:mine};
    S.typed = mine ? {box, text:String(text || '').slice(0, 4000), why:''} : null;
    // (a box's field) it can't be read or can't go on: why, in red under the field, and nothing has changed
    const no = (why, check = true) => { S.tip = null; S.res = null; S.error = ''; S.ask = null; S.said.clear(); if (S.typed) S.typed.why = [why, check || !why ? w('apCheck') : ''].filter(Boolean).join(' '); ctx.render();
      if (box && !ctx.cardOpen?.()) ctx.openCard?.(box);      // (pasted on a pressed box: its card opens with the red line)
      later(() => { const f = ctx.find?.('#xt-in'); f?.focus?.({preventScroll:true}); f?.select?.(); }); return null; };
    const r = await read(String(text || '').trim() || ' ', 'tip');
    if (S.tip !== me) return r;
    if (!r) { if (mine) return no(S.error && S.error !== w('apNothing') ? S.error : ''); if (!S.error) S.error = w('apNothing'); ctx.render(); first(); return null; }
    // nothing to wear in it but something the page knows (a car, a look), or a character's whole list of IDs with no box open (a face or a
    // piece of a body in it, or more codes nobody knows than clothes): the window of "Paste a code" takes the same text
    // 2026-12-24 a code with one piece in it (other tools make "an outfit" of a single piece): that piece, no card with one tile
    const solo = r.sets.length === 1 && !r.items.length && !r.parts.length && !r.person?.rows.length ? r.sets[0] : null;
    if (solo && ctx.done && !solo.problem && !solo.look && !solo.lookGone && !solo.npc && !solo.left && !solo.without.length && solo.items.length + solo.parts.length === 1) {
      if (solo.items.length) r.items = [solo.items[0].who === null && solo.who !== null ? {...solo.items[0], who:solo.who} : solo.items[0]]; else r.parts = [solo.parts[0]];
      r.sets = [];
    }
    const can = r.parts.filter(p=>partRow(p).how), body = r.parts.filter(p=>partRow(p).kind === 'body').length;
    if (mine) {
      const lone = !r.items.length && !r.sets.length && !can.length ? /^\s*(?:0x)?([0-9a-f]{8})(?:\s*[.:\/+]\s*(?:0x)?[0-9a-f]{8})?\s*$/i.exec(String(text || ''))?.[1]?.toLowerCase() : '';
      const face = lone && ctx.press ? ctx.card?.(ctx.side ? ctx.side() : 0, lone) : null;      // a face of the big list: only the face goes on, as its card does it
      if (face) { r.person = null; r.parts = []; r.items = [{...cleanListed({code:'0x' + lone.toUpperCase(), id:lone, name:face.name, who:face.who}), face:true}]; }
      else if (!r.items.length && !can.length && !r.person?.rows.length && !r.parts.some(p=>partRow(p).look) && r.sets.every(o=>o.problem))
        return no(r.sets.length ? ctx.why?.(r.sets[0].problem) || '' : r.unknown.length ? unknownText(r) : r.said.length ? w('apCodes') : '', !r.said.length);
      else if (r.items.length > 1 && !isCode(text) && r.items.every(it=>it.as === 'name')) return no('');      // (a word is no code: names are for the search)
    }
    if (ctx.toHub && !ask && !stay && !mine && (!r.person || r.person.kind === 'list') && (!r.items.length && !r.sets.length && !can.length ? r.said.length || r.unknown.length || body > 1 : r.items.length && !box && !r.sets.length && (body || r.unknown.length > Math.max(2, r.items.length)))) { close(); ctx.render(); ctx.toHub(String(text)); return r; }
    const side = ctx.side ? ctx.side() : 0, alone = !r.sets.length && !r.more && !r.person?.rows.length, one = r.items.length === 1 && alone && !can.length ? r.items[0] : null;
    me.slim = !stay && (!!one || !r.items.length && !r.sets.length && r.parts.length < 2);
    if (one) {
      const use = wearable(one), list = use ? null : onList(one), n = list ? list.n : target(one);
      if (mine && !use && !list) return no(line(one)[1], !locked(one) && !one.listed);
      me.box = list ? box : ctx.boxOf?.(n === null ? side : n, CAN.has(one.way) || !use ? one.id : use.id, one) || me.box;
      if (box && me.box && me.box !== box && w('wnG_' + box) && w('wnG_' + me.box)) me.moved = {from:box, to:me.box};      // 2026-12-23 pasted into another box: it says where it went
      if ((use || list) && n !== null && n !== side) S.ask = {i:0};                   // "This piece is for Jason. Put it on Jason?"
      else if ((use && (CAN.has(one.way) || mine) || list && mine) && n !== null && !ask) { await wear(0, true); if (S.tip !== me) return r; if (mine && S.said.get(0)?.kind === 'bad') return no(S.said.get(0).text); }
    } else if (!r.items.length && !r.sets.length && r.parts.length < 2 && !r.person?.rows.length) {      // one hairstyle, beard, tattoo ...
      me.box = '';
      if (can.length) { if (partSide(partRow(can[0])) !== side && !(partRow(can[0]).why && !ask)) S.ask = {part:0}; else if (!ask) { await wearPart(0, true); if (S.tip !== me) return r; if (mine && S.said.get('q0')?.kind === 'bad') return no(S.said.get('q0').text); } }
    } else if (r.items.length + can.length === 1 && !r.sets.length && r.person) me.box = '';      // an NPC and one piece: both cards, each waits for its click
    else {                                         // a list of pieces: one card a character, like an outfit's (a body's sliders with the rest)
      // 2026-12-24 a body alone in its code (no hair, no tattoos of it) stays a card of its own beside an outfit's
      const lone = p => partRow(p).whole && !r.parts.some(q=>q !== p && q.src && q.src === p.src), mix = can.filter(p=>!lone(p));
      const of = p => { const x = partRow(p); return x.who ?? (r.items.length && !r.items.some(it=>target(it) === side) && r.items.some(it=>target(it) === 1 - side) ? 1 - side : side); };
      if (r.items.length + mix.length) for (const n of [side, 1 - side]) { const items = r.items.filter(it=>target(it) === n), parts = mix.filter(p=>of(p) === n); if (items.length + parts.length) r.sets.push({code:'', who:n, name:'', look:null, lookGone:false, items, parts, left:0, problem:''}); }
      const none = r.items.filter(it=>target(it) === null).length;
      if (none && r.sets.length) r.sets[r.sets.length - 1].left += none;
      if (r.sets.length) r.parts = r.parts.filter(p=>!mix.includes(p));
      r.items = r.sets.length ? [] : r.items; me.box = '';
    }
    ctx.render(); first();
    return r;
  }
  // 2026-12-23 "Wear now" in the window of "Paste a code" (ui/sharehub.js): the same text, all of it on at once. The click there was the yes: its
  // card said whom it is for, so nothing asks again. What went on, what stays off and Undo stand in the tip
  async function take(text) {
    const r = await paste(text, {stay:true}), me = S.tip;      // (stay: it came from that window, so it never goes back there)
    if (!r || !me) return r;
    if (S.ask && S.ask.i === 0) { if (CAN.has(r.items[0]?.way)) await wear(0, true); } else if (S.ask && S.ask.part === 0) await wearPart(0, true);
    for (let k = 0; k < r.sets.length && S.tip === me; k++) if (!S.said.has('s' + k)) await wearSet(k);
    return r;
  }
  // -> {box: the box it stands by ('' in the middle), html, name}, or null
  function tip() {
    sync();
    if (!isOpen() || S.busy && S.tip.field) return null;            // (a box's own field: its card stays while the code is read)
    const R = S.res, items = R?.items || [], sets = R?.sets || [], miss = R?.unknown || [];   // (codes nobody knows, next to what went on: named, never lost without a word)
    const open = new Set(cardKeys(R)), of = (list, key, one, n = 9) => list.slice(0, n).map((x, i)=>open.has(key + i) ? one(x, i) : '').join('');
    const out = S.busy ? `<div class="ap-wait" role="status"><i></i><i></i><i></i><span>${W('apChecking')}</span></div>`
      : S.error ? `<p class="ap-said bad" role="alert">${ctx.icon('alert')}<span>${esc(S.error)}</span></p>`
      : sets.length || items.length || R?.person || R?.parts.length ? (open.has('p') ? personCard(R.person) + npcNote(R) : '') + of(sets, 's', setCard) + of(items, '', card, 4) + of(R.parts, 'q', partCard, sets.length ? 2 : 4)
      : R?.npc.length ? npcNote(R) : R?.said.length ? `<p class="ap-said warn" role="status">${ctx.icon('info')}<span>${W('apCodes')}</span></p>`
      : `<p class="ap-said bad" role="alert">${ctx.icon('alert')}<span>${W('apNothing')} ${W('apCheck')}</span></p>`;
    const left = !S.busy && !S.error && miss.length ? unknownLines(R, 4) : '';
    return {box:S.tip.box, name:w('apTitle'), html:`<button type="button" class="lkg-close ap-x" id="xt-x" data-action="apClose" aria-label="${W('apNo')}">×</button>${out}${left}`};
  }
  const unknownText = R => { const x = (R.heard || [])[0]; return [tv('apNoSuch', {ids:R.unknown.slice(0, 3).join(', ') + (R.unknown.length > 3 ? ' …' : '')}), x ? tv({norecord:'apHeardNo', typo:'apHeardTypo', misread:'apHeardPhoto'}[x.why], {like:x.like}) : ''].filter(Boolean).join(' '); };
  // 2026-12-23 codes nobody has a record of: the ones players have a word for say it, and why they can't go on yet (engine PLAYERS_SAID); the rest
  // as before: "Codes we do not know"
  function unknownLines(R, most) {
    const heard = new Map((R.heard || []).map(x=>[x.code, x])), rest = R.unknown.filter(c=>!heard.has(c));
    return [...R.unknown.filter(c=>heard.has(c)).slice(0, most).map(c=>{ const x = heard.get(c);
      return `<p class="ap-note ap-heard">${ctx.icon('help')}<span>${esc([x.said ? tv('apHeard', {code:c, said:x.said}) : c, tv({norecord:'apHeardNo', typo:'apHeardTypo', misread:'apHeardPhoto'}[x.why], {like:x.like})].join(' '))}</span></p>`; }),
      rest.length ? `<p class="ap-note">${ctx.icon('help')}<span>${esc(tv('apUnknown', {ids:rest.slice(0, most).join(', ') + (rest.length > most ? ' …' : '')}))}</span></p>` : ''].join('');
  }
  // Ctrl+V on the Look builder: into the open box's paste field, or anywhere with no text field in use when it holds clothes codes
  function pasted(e, box = '') {
    if (!TIP || e?.type !== 'paste' || (ctx.shown && !ctx.shown())) return false;
    const el = e.target, field_ = !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(String(el.tagName || '')) || !!el.isContentEditable);
    const text = String(e.clipboardData?.getData?.('text/plain') || e.clipboardData?.getData?.('text') || '').slice(0, MAX_TEXT);
    // 2026-12-24 (the owner: "you can press on necklace and paste the code, it will replace it straight away"): a pressed box takes a code like the
    // field of its card does (its card open: whatever was copied)
    const mine = el?.id === 'xt-in' || !!box && !field_ && !!ctx.done && !ctx.find?.('[aria-modal="true"]') && (!!ctx.cardOpen?.() || isCode(text));
    if (!text.trim() || (!mine && (field_ || !isCode(text) || ctx.find?.('[aria-modal="true"]')))) return false;
    e.preventDefault?.();
    void paste(text, {box, field:mine});
    return true;
  }

  // the keyboard: Escape closes the tip (back to its box), Enter reads what is in the small paste box
  function key(e) {
    if (!TIP || !e) return false;
    if (e.key === 'Escape' && isOpen()) { e.preventDefault?.(); return click('apClose'); }
    if (e.key !== 'Enter' || e.target?.id !== 'xt-in') return false;
    e.preventDefault?.();
    if (String(e.target.value || '').trim()) void paste(e.target.value, {box:ctx.boxNow?.() || '', field:true});
    return true;
  }

  // what was read, as cards (the bar's lower part; 2026-12-24 also for the windows Import code / Import XML of ui/npc-tools.js)
  function results() {
    const R = S.res, items = R?.items || [], sets = R?.sets || [], parts = R?.parts || [], wears = [...items.filter(it=>wearable(it) && target(it) !== null), ...parts.filter(p=>partRow(p).how)];
    const allAsk = S.ask?.all ? `<div class="ap-ask" role="alertdialog" aria-label="${W('apAskAll', {who:whoName(S.ask.n)})}"><p>${W('apAskAll', {who:whoName(S.ask.n)})}</p><button type="button" class="ap-btn main" id="ap-yes" data-action="apYes" data-all="1">${ctx.icon('check')}<span>${W('apYes')}</span></button><button type="button" class="ap-btn" id="ap-no" data-action="apNo">${W('apNo')}</button></div>` : '';
    const extra = R ? [npcNote(R),
      R.said.length ? `<p class="ap-note">${ctx.icon('info')}<span>${W('apCodes')}</span></p>` : '',
      R.unknown.length ? unknownLines(R, 12) : ''].join('') : '';
    const out = S.busy ? `<div class="ap-wait" role="status"><i></i><i></i><i></i><span>${W('apChecking')}</span></div>`
      : S.error ? `<p class="ap-said bad" role="alert">${ctx.icon('alert')}<span>${esc(S.error)}</span></p>`
      : R ? `${personCard(R.person)}${extra}${sets.length ? `<div class="ap-sets">${sets.map(setCard).join('')}</div>` : ''}${items.length || parts.length ? `${wears.length > 1 ? `<div class="ap-allrow"><button type="button" class="ap-btn main" id="ap-all" data-action="apAll" ${ctx.blocked?.() ? 'disabled' : ''}>${ctx.icon('plus')}<span>${W('apAll')}</span></button>${S.all ? `<small role="status">${esc(S.all)}</small>` : ''}</div>${allAsk}` : ''}<div class="ap-cards">${items.map(card).join('')}${parts.map(partCard).join('')}</div>`
        : !extra && !sets.length && !R.person ? `<p class="ap-said warn" role="status">${ctx.icon('info')}<span>${W('apNothing')}</span></p>` : ''}${R.more ? `<p class="ap-more">${W('apMore', {n:R.more})}</p>` : ''}` : '';
    return out;
  }
  function bar() {
    sync();
    const R = S.res, out = results();
    return `<section class="ap-bar" id="ap-bar" data-ap-drop aria-labelledby="ap-title">`
      + `<header class="ap-head"><span class="ap-badge" aria-hidden="true">${ctx.icon('sparkle')}</span><div class="ap-head-t"><h3 id="ap-title">${W('apTitle')} ${trial()}</h3><p>${W('apSub')}</p></div>`
      + `<a class="ap-site" id="ap-site" href="${SITE}" target="_blank" rel="noopener noreferrer">${ctx.icon('share')}<span>${W('apSite')}</span><small>six.mics.dev</small></a></header>`
      + `<div class="ap-box"><label class="ap-label" for="ap-text">${W('apBoxLabel')}</label><textarea id="ap-text" class="text-input ap-text" rows="2" maxlength="${MAX_TEXT}" spellcheck="false" autocomplete="off" placeholder="${W('apPh')}">${esc(S.text)}</textarea>`
      + `<div class="ap-acts"><button type="button" class="ap-btn main" id="ap-read" data-action="apRead" ${S.busy || !S.text.trim() ? 'disabled' : ''}>${ctx.icon('search')}<span>${W(S.busy ? 'apChecking' : 'apRead')}</span></button>`
      + `<button type="button" class="ap-btn" id="ap-paste" data-action="apPaste" ${S.busy ? 'disabled' : ''}>${ctx.icon('download')}<span>${W('apPaste')}</span></button>`
      + `${S.text || R || S.error ? `<button type="button" class="ap-btn ghost" id="ap-clear" data-action="apClear">${W('apClear')}</button>` : ''}`
      + `<label class="ap-catch" for="ap-catch" title="${W('apCatchTip')}"><input type="checkbox" id="ap-catch" data-action="apCatch" ${catching ? 'checked' : ''}><span>${W('apCatch')}</span></label></div>`
      + `${catchNo && catching ? `<p class="ap-said warn" role="status">${ctx.icon('alert')}<span>${W('apCatchNo')}</span></p>` : ''}<p class="ap-hint">${W('apDrop')}</p></div>`
      + `${out}</section>`;
  }

  // ---- events
  function click(action, el) {
    if (!/^ap[A-Z]/.test(action || '')) return false;
    const i = Number(el?.dataset?.i), k = Number(el?.dataset?.k), it = Number.isInteger(i) ? S.res?.items?.[i] : null, q = el?.dataset?.q === undefined ? null : Number(el.dataset.q);   // q: a part's card
    switch (action) {
      case 'apRead': void read(S.text); return true;
      case 'apPaste': void pasteNow(); return true;
      case 'apClear': S = {...fresh(), file:S.file}; S.run++; ctx.render(); later(() => ctx.find?.('#ap-text')?.focus?.({preventScroll:true})); return true;
      case 'apCatch': catching = !catching; catchNo = false; armed = true; try { window.localStorage?.setItem(KEY, catching ? '1' : '0'); } catch { /* this page only */ } ctx.render(); return true;
      case 'apColour': { const c = it?.colours?.[k]; if (c && c.id !== it.id) void pick(i, c.id, c.state); return true; }
      case 'apLike': { const c = it?.like?.[k]; if (c) void pick(i, c.id, c.state); return true; }
      case 'apUse': if (it?.use) void pick(i, it.use.id, it.use.state); return true;
      case 'apWear': if (q !== null) void wearPart(q); else if (it) void wear(i); return true;
      case 'apAll': void wearAll(); return true;
      case 'apYes': if (el?.dataset?.all) void wearAll(true); else if (q !== null) void wearPart(q, true); else if (it) void wear(i, true); return true;
      case 'apNo': S.ask = null; ctx.render(); return true;
      case 'apCopy': void copy(q !== null ? xoPart(S.res?.parts?.[q]) : xoItem(it)); return true;
      case 'apSet': if (setNow(k)) void wearSet(k); return true;
      case 'apNpc': if (Number.isInteger(k)) void wearPerson(k); return true;
      case 'apOutfit': if (ctx.saveOutfit) { ctx.saveOutfit(); close(); ctx.render(); } return true;   // 2026-12-23 SHARE: the studio's own "Save as an outfit" (BRIDGE's saveOutfit)
      case 'apWorked': { const o = setNow(k); if (o && ctx.worked) { ctx.worked(o.code, !ctx.worked(o.code)); ctx.render(); } return true; }
      case 'apWith': if (setNow(k)) { const p = el?.dataset?.plain; if (p === '1' || (p !== '0' && !S.plain.has(k))) S.plain.add(k); else S.plain.delete(k); ctx.render(); } return true;
      case 'apClose': { const at = S.tip?.box || '', u = el?.dataset?.u;                                    // (with another card waiting only this one goes away; the x closes all)
        if (S.tip && u !== undefined && cardKeys(S.res).some(x=>x !== u)) { S.tip.gone.add(u); S.ask = null; ctx.render(); first(); return true; }
        close(); ctx.render(); if (at) later(() => ctx.find?.('#lkg-b-' + at)?.focus?.({preventScroll:true})); return true; }
      case 'apList': if (q !== null) { const key = 'q' + q; S.list.set(key, !(S.list.has(key) ? S.list.get(key) : !narrow())); ctx.render(); later(() => ctx.find?.(`#${P}-list-${q}`)?.focus?.({preventScroll:true})); } return true;
      case 'apMove': if (q !== null) void moveBody(q); return true;
      case 'apUndo': { const b = takeBack(el?.dataset?.u); if (cardKeys(S.res).length < 2) close(); if (b.steps) ctx.undo?.(b.steps, b.n); for (const body of b.bodies) body(); ctx.render(); if (isOpen()) first(); return true; }
      default: return false;
    }
  }
  async function pasteNow() {
    const clip = typeof navigator === 'object' ? navigator.clipboard : null, box = TIP ? ctx.boxNow?.() || '' : '';
    const typed = TIP ? String(ctx.find?.('#xt-in')?.value || '').trim() : '';           // 2026-12-24 (Replace) what stands in the field, else what was copied
    if (typed && !(S.typed?.why && typed === S.typed.text.trim())) { await paste(typed, {box, field:true}); return; }
    let text = '';
    try { text = String(await clip.readText() ?? ''); }
    catch {                                        // a browser that refuses leaves the box to paste into
      if (TIP) ctx.toast?.(w('apCatchNo'), 'error'); else { catchNo = true; S.error = w('apCatchNo'); ctx.render(); }
      later(() => ctx.find?.(TIP ? '#xt-in' : '#ap-text')?.focus?.());
      return;
    }
    if (TIP) { await paste(text, {box, field:true}); return; }
    S.text = text.slice(0, 2000);
    await read(text);
  }
  // typing changes no markup (the box keeps its focus); a paste (many letters at once) is read at once
  function input(el) {
    if (TIP && el?.id === 'xt-in') { const v = String(el.value || ''), B = ctx.boxNow?.() || '';
      if (S.typed?.why) { el.closest?.('.ap-mini')?.classList?.remove('bad'); el.removeAttribute?.('aria-invalid'); ctx.find?.('#xt-bad')?.remove?.(); }      // (typed again: the red line goes, the field keeps the cursor)
      S.typed = {box:B, text:v.slice(0, 4000), why:''};
      if (v.trim().length > 6 && isCode(v) && !S.busy && !(/(?:X[O0]|SG)[ \t]?\d/i.test(v) && v.length < 18)) void paste(v, {box:B, field:true}); return true; }   // (typed codes are read once whole; Enter reads anything)
    if (TIP || el?.id !== 'ap-text') return false;
    const old = S.text;
    S.text = String(el.value || '').slice(0, MAX_TEXT);
    const b = ctx.find?.('#ap-read');
    if (b) b.disabled = S.busy || !S.text.trim();
    if (S.text.length - old.length > 6 && S.text.trim()) void read(S.text);
    return true;
  }
  function reset() { S = {...fresh(), run:S.run + 1}; }
  return {bar, click, input, tick, reset, paste, take, pasted, key, field, tip, isOpen, close, results, read:(text, from)=>{ S.text = String(text || '').slice(0, 2000); return read(text, from || 'box'); }, busy:()=>S.busy, _state:()=>S};
};

// Demo (index.html?mock=1): a few fixed answers of the engine (engine/anypiece.py read, trimmed), never a request. A text with
// one of their codes, model names or site links gives that card; anything else nothing.
window.SaveDemoAnyPiece = (() => {
  const CARDS = [   // DEMO: made by the engine (anypiece.read), trimmed
    {keys:["11fe2ca2", "shoescourts", "673861752", "282a5078"], item:{"in":"0x11FE2CA2","as":"item","id":"11fe2ca2","state":"44e21c90","model":"shoescourts_fr1_021_slider_sh_full","style":"shoescourts_fr1_021","name":"Court shoes","body":"lucia","who":0,"place":{"cat":"shoes","slot":"85fc2386"},"colour":{"n":1,"name":"black","c":["#0f0f0f","#141414"]},"template":false,"pic":"shoescourts_fr1_021","credit":"via six.mics.dev","url":"https://six.mics.dev/clothes?item=shoescourts_fr1_021_slider_sh_full","way":"near","use":{"id":"92d3d2bd","state":"44e21c90","src":"shop","name":"Ankle Strap Stilettos (Black Leather Studded)","c":["#151515","#b19984"]},"colours":[{"id":"11fe2ca2","state":"44e21c90","name":"black","c":["#0f0f0f","#141414"],"way":"none"},{"id":"1f5dc761","state":"44e21c90","name":"black","c":["#212121","#b1aeae"],"way":"none"},{"id":"acb855a7","state":"44e21c90","name":"white","c":["#2b2b2b","#212121"],"way":"none"},{"id":"d4216aac","state":"44e21c90","name":"white","c":["#bababa","#212121"],"way":"none"},{"id":"31a0aa03","state":"44e21c90","name":"red","c":["#7e1e1e","#94292e"],"way":"none"},{"id":"33960cbd","state":"44e21c90","name":"red","c":["#b00a15","#94292e"],"way":"none"}],"like":[{"id":"52763997","state":"44e21c90","name":"Pearl Block Heel Sandals (Almond)","pic":"shoescourts_fr1_020","way":"shop","use":null},{"id":"801094c7","state":"44e21c90","name":"Pearl Block Heel Sandals (Oyster)","pic":"shoescourts_fr1_020","way":"shop","use":null},{"id":"8fc8b43f","state":"44e21c90","name":"Pearl Block Heel Sandals (Black)","pic":"shoescourts_fr1_020","way":"shop","use":null}]}},
    {keys:["c3eec7e4", "jeans", "3287205860"], item:{"in":"0xC3EEC7E4","as":"item","id":"c3eec7e4","state":"44e21c90","model":"pantsjeans_mr1_006_loose_mw_long_full","style":"pantsjeans_mr1_006","name":"Chrome Hearts jeans (cross patches)","body":"jason","who":1,"place":{"cat":"bottoms","slot":"7b3af719"},"colour":{"n":31,"name":"blue","c":["#6e86b1","#bcbcbc"]},"template":false,"pic":"pantsjeans_mr1_006","credit":"via six.mics.dev","url":"https://six.mics.dev/clothes?item=pantsjeans_mr1_006_loose_mw_long_full","way":"npc","use":{"id":"c3eec7e4","state":"44e21c90","src":"npc","name":"Chrome Hearts jeans (cross patches)","c":["#6e86b1","#bcbcbc"]},"colours":[{"id":"b498a44a","state":"44e21c90","name":"black","c":["#241b1b","#bebebe"],"way":"same"},{"id":"addc063d","state":"44e21c90","name":"black","c":["#212121","#7a7a7a"],"way":"same"},{"id":"235e2574","state":"44e21c90","name":"black","c":["#212121","#bebebe"],"way":"same"},{"id":"3ada227d","state":"44e21c90","name":"black","c":["#212121","#bebebe"],"way":"same"},{"id":"8eac7a7d","state":"44e21c90","name":"grey","c":["#323232","#7a7a7a"],"way":"same"},{"id":"c3eec7e4","state":"44e21c90","name":"blue","c":["#6e86b1","#bcbcbc"],"way":"npc"}],"like":[{"id":"4928ba55","state":"44e21c90","name":"Jeans, dark blue","pic":"pantsjeans_mr1_006","way":"npc","use":null},{"id":"1b3b55d9","state":"44e21c90","name":"Distressed Leather Jeans (Black)","pic":"pantsjeans_mr1_007","way":"shop","use":null},{"id":"734b85f8","state":"44e21c90","name":"Worn Leather Jeans (Dark Brown)","pic":"pantsjeans_mr1_007","way":"shop","use":null}]}},
    {keys:["9d37f3ef", "cargo"], item:{"in":"0x9D37F3EF","as":"item","id":"9d37f3ef","state":"44e21c90","model":"pantscargo_fr1_000_regular_mw_long_full","style":"pantscargo_fr1_000","name":"Hunting Cargos (Forest Camo)","body":"lucia","who":0,"place":{"cat":"bottoms","slot":"7b3af719"},"colour":{"n":4,"name":"brown","c":["#3e3c2d","#909090"]},"template":false,"pic":"pantscargo_fr1_000","credit":"via six.mics.dev","url":"https://six.mics.dev/clothes?item=pantscargo_fr1_000_regular_mw_long_full","way":"shop","use":{"id":"9d37f3ef","state":"44e21c90","src":"shop","name":"Hunting Cargos (Forest Camo)","c":["#3e3c2d","#909090"]},"colours":[{"id":"0c33f511","state":"44e21c90","name":"black","c":["#212121","#bebebe"],"way":"same"},{"id":"e9de4ec7","state":"44e21c90","name":"black","c":["#26221f","#bebebe"],"way":"same"},{"id":"c837c261","state":"44e21c90","name":"grey","c":["#282f35","#bebebe"],"way":"same"},{"id":"9d37f3ef","state":"44e21c90","name":"brown","c":["#3e3c2d","#909090"],"way":"shop"},{"id":"9c9e8cb2","state":"44e21c90","name":"olive","c":["#3c3f36","#bebebe"],"way":"same"},{"id":"efa5c7bb","state":"44e21c90","name":"green","c":["#3b4c39","#bcbbbb"],"way":"same"}],"like":[{"id":"39e0fc2f","state":"44e21c90","name":"Cargo pants","pic":"pantscargo_fr1_006","way":"shop","use":null},{"id":"cf91278d","state":"44e21c90","name":"Terry Sweatpants (Baby Blue)","pic":"pantscargo_fr1_006","way":"shop","use":null},{"id":"3b3f74be","state":"44e21c90","name":"Pre-Loved Baggy Cargos (Earthy Green Peckerwood)","pic":"pantscargo_fr1_012","way":"shop","use":null}]}},
    {keys:["pantstactical_mb1_005"], item:{"in":"pantstactical_mb1_005_regular_mw_long_full","as":"model","id":"c0cd72c2","state":"44e21c90","model":"pantstactical_mb1_005_regular_mw_long_full","style":"pantstactical_mb1_005","name":"Pants Tactical","body":"other","who":null,"place":{"cat":"bottoms","slot":null},"colour":{"n":1,"name":null,"c":["#212121","#bebebe"]},"template":false,"pic":"pantstactical_mb1_005","credit":"via six.mics.dev","url":"https://six.mics.dev/clothes?item=pantstactical_mb1_005_regular_mw_long_full","way":"other","use":{"id":"8dd0177f","state":"44e21c90","src":"npc","name":"Tactical pants, style 1 (A)","c":["#212121","#4c4b4b"]},"colours":[{"id":"c0cd72c2","state":"44e21c90","name":null,"c":["#212121","#bebebe"],"way":"none"},{"id":"63774a00","state":"44e21c90","name":"grey","c":["#57585d","#bebebe"],"way":"none"}],"like":[{"id":"12c94970","state":"44e21c90","name":"Motocross Pants (Black, Lime & Blue)","pic":"pantstactical_mr1_002","way":"shop","use":null},{"id":"9e2ff786","state":"44e21c90","name":"Tactical Cargos (Muted Brown)","pic":"pantstactical_mr1_001_full","way":"shop","use":null},{"id":"fffc9516","state":"44e21c90","name":"SWAT trousers (likely)","pic":"pantstactical_mr1_001_full","way":"npc","use":null}]}}];
  // (2026-12-24 body and person codes as the engine finds them: CODE of engine/anypiece.py, each up to the next space)
  return body => {
    const text = String(body?.text || '').toLowerCase(), card = c => JSON.parse(JSON.stringify(c.item)), items = CARDS.filter(c=>c.keys.some(k=>text.includes(k))).map(card), outfits = [];
    // our own codes (XO1-): a short one is one piece, a long one an outfit with the character it was made on
    for (const [code, who] of text.matchAll(/xo1-([lj])(?:-[0-9a-z]{1,4})+/g)) { const n = who === 'j' ? 1 : 0, mine = CARDS.filter(c=>c.item.who === n).map(card);
      if (code.length < 24) items.push(mine.at(-1)); else outfits.push({code:code.toUpperCase(), who:n, name:'Beach night', look:{id:n ? 'dook' : 'mandy', name:n ? 'Dook' : 'Mandy'}, lookGone:false, items:mine, left:0, problem:null}); }
    // Dook's codes (engine/npc_code.py's answer): the short and the long hash code, the model's name
    const person = /fdadebbb|c2bdc94330ba6e27|cs_dook(?![0-9a-z_])/.test(text) ? {kind:'npc', code:'fdadebbb', h8:'fdadebbb', h16:'c2bdc94330ba6e27', model:'cs_dook', name:'Dook', same:false, total:1, rows:[{who:'jason', id:'dook', look:'dook', name:'Dook', hash:'fdadebbb', part:'story'}]} : null;
    // codes that are no clothes (engine/part_code.py's rows): a hairstyle, a beard, a colour, a tattoo, a slider, an NPC's eyes, a place's number
    const row = (kind, who, how, id, name, more = {}) => ({kind, who, how, id, name, from:[], more:0, at:null, look:'', ...more});
    const PARTS = {a187dec1:[row('hair', 0, 'bb', 'a187dec1', 'Chapter 2 waves')], '43987b75':[row('beard', 1, 'bb', '43987b75', 'Heavy Stubble')], b9691420:[row('colour', 0, 'bb', 'b9691420', 'Story dark')], '67a18b64':[row('tattoo', 0, 'ink', '67a18b64', 'A Call To Adventure')],
      e3a5b95a:[row('sliders', null, 'body', '', 'Butt: shape', {shape:{c3f0ff7d:'e3a5b95a'}, n:1})], '02396304':[row('body', 0, null, 'eyes', '', {from:['Vicki'], look:'vicki'})], ea24b45e:[row('layer', null, null, 'ea24b45e', '')]};
    const parts = Object.keys(PARTS).filter(k=>text.includes(k)).map(k=>({code:'0x' + k.toUpperCase(), rows:PARTS[k]}));
    return {ok:true, person, parts, items:items.slice(0, Math.max(1, Number(body?.limit) || 60)), outfits, more:0, said:[...String(body?.text || '').matchAll(/(?<![A-Za-z0-9_\/-])(?:(?:SG|AX|X[O0])BODY\d{1,2}-|(?:AX|X[O0])NPC\d{1,3}-)[^\s]{0,6000}/gi)].map(m=>m[0]).slice(0, 20).concat(/(?:^|\s)(?:sg\d|axnpc\d)-/.test(text) ? ['code'] : []), unknown:[], npc:/npc\.\d+=/.test(text) ? [{model:'cs_vicki', label:'Vicki', outfit:null}] : []};
  };
})();
