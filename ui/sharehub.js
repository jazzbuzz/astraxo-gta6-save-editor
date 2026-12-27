'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2.1.8 Trial, "Paste a code" and "Share" (the owner, 2026-12-18: sharing codes must be easy and premium, ONE paste box from
// everywhere; "everything easy to use, very user friendly, no complications"). Three things, all on the edit page:
//   the top bar   a glowing "Paste a code" and "Share", always in view (they float at the top right once the page scrolls),
//                 and a first-time hint that shows once and can be closed (localStorage HINT)
//   Paste a code  one window: paste anything (our codes, Save Garage's, six.mics.dev's item ids, a whole Discord message), the
//                 engine says what it is (POST /api/share_detect, engine/share_route.py) and each thing gets a card with ONE
//                 main button that puts it where it belongs, and a second one only where there are two good places
//                 (outfits and clothes: Add / Wear now). Ctrl+V anywhere on the edit page (no text field has the keyboard) opens
//                 it with the text read.
//   Share         a window for a look of the Characters page and for the car open in the Car Editor: the code, Copy code,
//                 Copy for Discord (a ready text, copied only: nothing is posted), and every piece or part with its own code,
//                 and Copy all. Outfits and the cars of Vehicles and Garage keep their own Share (ui/outfits.js, ui/share.js);
//                 this file adds the pieces' codes, Copy all and Copy for Discord there through small hooks.
//                 2026-12-24 (the owner: "Only they can paste, but people they can't copy. Only they can copy XO codes. ... So people
//                 will always come to us"): every code given out here is one of ours, never another tool's and never a bare number of
//                 the game; pasting takes them all as before.
// NOTHING HERE WRITES A SAVE. Every button hands the thing to the writer that takes it today, through app.js's hubHost(): Share
// codes' own Add (an outfit into a free outfit place, a car onto the Scooter Bros list), "Wear it now" (the Clothes page's own
// path), the Clothes page's pick, Characters' pick, the Body Editor's code box, Create's ID box, Build from IDs. Each says what
// it did, and Undo takes exactly that back. Everything from the engine, a code or the clipboard is shown through esc().
// The clipboard is read only on a click on "Paste" or in a paste event. No network of its own, no timers.
//   window.ShareHub: bar(h) html(h) opened() action(name, el, h) input(el, h) key(event, h) pasted(event, h) reset()
//     lookBar(h) the Characters page's "Share a look"     carBtn(h, id, own) the Car Editor's Share
//     piece(h, n, id, name) / pieces(h, n, list) / post(h, spec) the outfit card's hooks     carParts(h, k) the car window's hook
//     words(lang) its words (ui/sharehub.locales.js)      text(spec, lang) the Discord text, a pure function
//     outfitsBar(h, n, list) Share codes' My outfits: Copy all my outfits and Pick outfits (2.1.19)   outfitsText(spec, lang)
//     wearShare(h, spec, el) the Look builder's "Share outfit" (2.2.0): one code with everything worn    take(h, text) Paste a code with
//     this text read     why(h, code) a refused code's reason in words
(() => {
  const MAX_TEXT = 32000, HEX8 = /^[0-9a-f]{8}$/, WHO_KEY = ['lucia', 'jason'], HINT = 'axo.shareHub.hint.v1';
  // a text worth reading at once on Ctrl+V: a code head of ours or of Save Garage, or an id of 8 hex digits; 2026-12-22 Paste
  // anything (engine/anypiece.py): also a six.mics.dev link, a clothes model's name (<type>_<body>_<3 digits>) and 16 hex digits
  const LOOKS = /(?:^|[^A-Za-z0-9_/-])(?:SG(?:V|P)?\s?\d{1,3}\s?[-‐-―−]|SGBODY\d[-‐-―−])|(?:^|[^0-9A-Za-z])(?:0[xX])?(?:[0-9a-fA-F]{16}|[0-9a-fA-F]{8})(?![0-9A-Za-z])|six\.mics\.dev\/|[a-z0-9]_(?:fr1|mr1|fb1|mb1|fo1|mo1)_\d{3}(?![0-9])|(?:^|[^0-9A-Za-z_])(?:cs|hc)_[a-z0-9_]{2,}|(?:^|[^0-9A-Za-z_])[a-z]_[a-z]_[a-z]_[a-z0-9_]{4,}|(?:^|[^0-9A-Za-z])XOMOD1-[0-9A-Za-z]/;   // (2026-12-27: XOMOD1-, a modkit car's look)
  // win: 'paste' | 'share' | ''. run: the number of the read on screen (a key of share.js's Add carries it). msgs: card -> what
  // its button did {kind, text, undo, go}. sh: the share window {kind, who, name, what, code, pieces, parts, all, busy, error}
  const S = {win:'', text:'', reading:false, res:null, err:'', clip:'', run:0, msgs:new Map(), busy:-1, sh:null, back:'', forSave:null, hint:null, made:new Map(), parts:new Map(), oc:new Map()};
  const later = fn => { Promise.resolve().then(fn); };

  // ---- words (ui/sharehub.locales.js; English for a word a language does not have) --------------------------------------
  const langOf = h => { try { return String((typeof h?.lang === 'function' ? h.lang() : h?.lang) || 'en'); } catch { return 'en'; } };
  let wordsOf = null, wordsFor = [];      // (put together once for a language, not for each word: 2026-12-27 SMOOTH)
  function words(l) { const C = window.SHARE_HUB_COPY || {}; if (!wordsOf || wordsFor[0] !== C || wordsFor[1] !== l) { wordsOf = {...(C.en || {}), ...(C[l] || {})}; wordsFor = [C, l]; } return wordsOf; }
  const fill = (s, v = {}) => String(s ?? '').replace(/\{(\w+)\}/g, (m, k) => Object.hasOwn(v, k) ? String(v[k]) : m);
  const say = (h, k, v) => fill(words(langOf(h))[k] ?? k, v);
  const x = (h, k, v) => h.esc(say(h, k, v));
  const whoName = (h, n) => (h.who || ['Lucia', 'Jason'])[n === 1 ? 1 : 0];
  const trial = h => `<em class="trial-chip shx-trial">${h.esc(h.t ? h.t('trialTag') : 'Trial')}</em>`;
  const gen = h => h.t ? h.t('generate') : 'Send to PS5';

  // another save (or this one read again): what was read and what the buttons did belong to the save before
  function sync(h) {
    const now = (h.selected ? h.selected() : '') + '|' + (h.rev ? h.rev() : '');
    if (S.forSave === null) { S.forSave = now; return; }
    if (S.forSave !== now) { S.forSave = now; S.msgs.clear(); S.made.clear(); S.parts.clear(); S.oc.clear(); S.busy = -1; if (S.win === 'share') S.win = ''; S.sh = null; }
  }
  const hintOn = () => { if (S.hint === null) { try { S.hint = localStorage.getItem(HINT) !== '1'; } catch { S.hint = true; } } return S.hint; };
  function hintOff() { S.hint = false; try { localStorage.setItem(HINT, '1'); } catch { /* this page only */ } }

  // ---- the top bar ---------------------------------------------------------------------------------------------------------
  function bar(h) {
    if (!h.here?.()) return '';
    sync(h);
    const btns = f => `<div class="shx-btns">`
      + `<button type="button" class="shx-go shx-paste" id="shx-paste${f}" data-action="shxOpen" title="${x(h, 'pasteTip')}">${h.icon('download')}<span>${x(h, 'paste')}</span></button>`
      + `<button type="button" class="shx-go shx-share" id="shx-share${f}" data-action="shxShareAll" title="${x(h, 'shareTip')}">${h.icon('share')}<span>${x(h, 'share')}</span></button></div>`;
    const hint = hintOn() ? `<div class="shx-hint" id="shx-hint" role="note"><span class="shx-hint-ico" aria-hidden="true">${h.icon('sparkle')}</span><p>${x(h, 'hint')}</p>`
      + `<button type="button" class="shx-hint-ok" id="shx-hint-ok" data-action="shxHintOk">${x(h, 'hintOk')}</button></div>` : '';
    return `<section class="shx-top${hint ? ' with-hint' : ''}" id="shx-top" aria-label="${x(h, 'region')}"><p class="shx-top-t"><b>${x(h, 'region')}</b>${trial(h)}</p>${btns('')}${hint}</section>`
      + `<div class="shx-float" id="shx-float">${btns('-f')}</div>`;
  }

  // ---- the paste window ------------------------------------------------------------------------------------------------------
  const opened = () => !!S.win;
  function open(h, text = '', el = null) {
    sync(h);
    S.back = el?.id || S.back || 'shx-paste';
    S.win = 'paste';
    if (hintOn()) hintOff();
    if (text) { S.text = String(text).slice(0, MAX_TEXT); void read(h); }
    h.render();
    later(() => h.find('#shx-text')?.focus?.({preventScroll:true}));
  }
  function close(h) {
    if (!S.win) return;
    const back = S.back; S.win = ''; S.sh = null; h.render();
    (h.find('#' + back) || (back ? document.getElementById(back) : null) || h.find('#shx-paste'))?.focus?.({preventScroll:true});   // (the Car Editor's own button stands outside the page)
  }
  async function read(h) {
    const text = S.text;
    if (!text.trim() || S.reading) { if (!text.trim()) { S.err = 'share_empty'; S.res = null; h.render(); } return; }
    if (text.length > MAX_TEXT) { S.err = 'share_too_long'; S.res = null; h.render(); return; }
    const run = ++S.run;
    S.reading = true; S.err = ''; S.clip = ''; S.res = null; S.msgs.clear(); S.busy = -1; h.render();
    let r = null, err = '';
    try {
      r = h.MOCK ? (window.SaveDemoShareHub ? window.SaveDemoShareHub.detect(text, h.whoNow?.()) : null)
        : await h.request('share_detect', {slot:h.selected?.() || '', text, who:h.whoNow?.() ?? null});
      if (!r || !Array.isArray(r.items)) err = 'share_bad_code';
    } catch (e) { err = String(e?.code || 'failed').slice(0, 60); }
    if (run !== S.run) return;                     // a newer read, or the window was closed meanwhile
    S.reading = false;
    if (err) S.err = err; else S.res = {...r, items:r.items.filter(it=>it && typeof it === 'object').slice(0, 12).map(clean)};
    if (S.res?.items.some(it=>it.kind === 'car')) later(() => h.loadCars?.());   // the car's picture is on the car list
    h.render();
  }
  // an item of the engine's answer, as this page uses it (anything else is dropped; texts are drawn with esc())
  const KINDS = new Set(['outfit', 'pieces', 'piece', 'car', 'parts', 'look', 'body', 'item', 'unknown', 'choose', 'bad', 'whole']);   // (2026-12-23 whole: our XO2 look with hair, tattoos ...)
  function clean(it) {
    const s = (v, n = 200) => typeof v === 'string' ? v.slice(0, n) : '';
    return {kind:KINDS.has(it.kind) ? it.kind : 'bad', who:it.who === 0 || it.who === 1 ? it.who : null, name:s(it.name, 80), n:Number.isFinite(Number(it.n)) ? Math.max(0, Math.floor(Number(it.n))) : 0,
      go:s(it.go, 20), also:s(it.also, 20), code:s(it.code, 6000), read:it.read && typeof it.read === 'object' ? it.read : null, problem:s(it.problem, 60), detail:s(it.detail, 120)};
  }
  async function pasteNow(h) {
    if (S.reading) return;
    let text;
    try { text = String(await h.readClip() ?? ''); } catch { S.clip = 'no'; h.render(); h.find('#shx-text')?.focus?.(); return; }
    if (!text.trim()) { S.clip = 'empty'; h.render(); return; }
    S.text = text.slice(0, MAX_TEXT); S.clip = '';
    if (text.length > MAX_TEXT) { S.err = 'share_too_long'; S.res = null; h.render(); return; }
    await read(h);
  }

  // ---- one card --------------------------------------------------------------------------------------------------------------
  const errText = (h, code, v = {}) => { const w = words(langOf(h)); return w['e_' + code] ? fill(w['e_' + code], v) : (h.t && h.t('shcWhy_' + code)) || (h.t && h.t('shcErr_' + code)) || w.e_other; };
  function title(h, it) {
    const who = whoName(h, it.who), r = it.read || {};
    switch (it.kind) {
      case 'outfit': return [it.name || say(h, 'kOutfit', {who}), it.name ? say(h, 'kOutfit', {who}) : '', say(h, 'nPieces', {n:it.n})];
      case 'pieces': return [it.name || say(h, 'kPieces', {who}), it.name ? say(h, 'kPieces', {who}) : '', say(h, 'nPieces', {n:it.n})];
      case 'piece': return [it.name || it.code, say(h, 'kPiece', {who}), it.code];
      case 'car': return r.look ? [say(h, 'lkOf', {name:r.look.name || it.name}), say(h, 'kModkit'), say(h, 'lkAs', {car:r.game || r.name || r.id})]   // 2026-12-27 a modkit car's look
        : [it.name || say(h, 'kCar'), say(h, 'kCar'), say(h, 'nParts', {n:it.n})];
      case 'parts': return [it.name || say(h, 'kParts'), say(h, 'kParts'), [say(h, 'nParts', {n:it.n}), r.car ? say(h, 'madeOn', {car:r.car}) : ''].filter(Boolean).join(' · ')];
      case 'look': return [it.name || say(h, 'kLook', {who}), say(h, 'kLook', {who}), r.card ? say(h, 'fromCard') : say(h, 'nPieces', {n:it.n})];
      case 'body': return [it.name || say(h, 'kBody'), say(h, 'kBody'), ''];
      case 'item': return [it.name || it.code, words(langOf(h))['w_' + it.detail] ? say(h, 'w_' + it.detail) : say(h, 'kItem'), it.code];
      case 'unknown': return [say(h, 'kUnknown'), it.n > 1 ? say(h, 'nPieces', {n:it.n}) : it.code, ''];
      case 'choose': return [it.name || it.code, say(h, 'kChoose'), say(h, 'nColours', {n:it.n})];
      case 'whole': return [it.name || say(h, 'kWhole', {who}), it.name ? say(h, 'kWhole', {who}) : '', wholeIn(h, r)];
      default: return [say(h, 'kBad'), '', ''];
    }
  }
  // 2026-12-23 what a whole look holds, in the share window's own words ("3 clothes, hair, eyes, 1 tattoos ...")
  function wholeIn(h, r) {
    const k = r.kinds || {}, out = [];
    if (k.wear) out.push(say(h, 'sInWear', {n:k.wear})); if (k.look) out.push(String(k.look).slice(0, 60)); if (k.npc) out.push(say(h, 'sInNpc', {name:''}).replace(/[:：]\s*$/, ''));
    if (k.skin) out.push(window.NpcParts?.say?.({lang:()=>langOf(h)}, 'csSkinMatch') || '');
    if (k.hair) out.push(say(h, 'sInHair')); if (k.eyes) out.push(say(h, 'sInEyes')); if (k.cos) out.push(say(h, 'sInCos', {n:k.cos})); if (k.ink) out.push(say(h, 'sInInk', {n:k.ink})); if (k.body) out.push(say(h, 'sInBody'));
    return out.join(', ');
  }
  const ICON = {whole:'users', outfit:'hanger', pieces:'hanger', piece:'shirt', car:'car', parts:'car', look:'users', body:'user', item:'search', unknown:'help', choose:'shirt', bad:'alert'};
  function pic(h, it) {
    const r = it.read || {}, face = it.who !== null && ['outfit', 'pieces', 'piece', 'look'].includes(it.kind) && h.face ? h.face(it.who) : '';
    if (it.kind === 'car' && r.id && h.carPic) { const p = h.carPic(r.id, true); if (p) return `<div class="shx-pic shx-pic-car">${p}</div>`; }
    if ((it.kind === 'outfit' || it.kind === 'pieces') && Array.isArray(r.kits) && h.piecePic) {
      const strip = r.kits.slice(0, 4).map(k=>h.piecePic(it.who, {item:String(k.item || ''), pic:k.pic})).filter(Boolean);
      // 2026-12-23 APPTEXT (fault 37, a first-time user: "7 pieces, only 4 small pictures and no +3"): how many more the code holds
      const more = r.kits.length - Math.min(4, r.kits.length), plus = more > 0 ? `<span class="shx-mini more" aria-label="+${more}">+${more}</span>` : '';
      if (strip.length) return `<div class="shx-pic shx-strip">${face ? `<span class="shx-face">${face}</span>` : ''}${strip.map(p=>`<span class="shx-mini">${p}</span>`).join('')}${plus}</div>`;
    }
    if (it.kind === 'piece' && h.piecePic && r.id) { const p = h.piecePic(it.who, {item:String(r.id), pic:r.pic}); if (p) return `<div class="shx-pic shx-one">${p}</div>`; }
    if (it.kind === 'choose' && h.piecePic && /^[a-z0-9_]{1,48}$/.test(String(r.pic || ''))) { const p = h.piecePic(it.who === 1 ? 1 : 0, {item:String(r.choices?.[0]?.id || ''), pic:r.pic}); if (p) return `<div class="shx-pic shx-one">${p}</div>`; }
    return `<div class="shx-pic shx-ico">${face || h.icon(ICON[it.kind] || 'help')}</div>`;
  }
  // the main button (and the second one) of a card: [label, action] each; null where nothing can be done here
  function buttons(h, it) {
    if (it.kind === 'bad' || it.kind === 'choose') return [];   // (choose: its colours are its buttons, chips())
    if (it.problem && it.kind === 'look' && it.go === 'lookbuilder') return [['bBuilder', 'shxIds']];
    if (it.problem && it.kind === 'piece' && it.go === 'create') return [['bCreate', 'shxCreate']];
    if (it.problem && !['item', 'unknown'].includes(it.kind)) return [];
    switch (it.kind) {
      case 'outfit': case 'pieces': return [['bOutfits', 'shxAdd'], ['bWear', 'shxWear']];
      case 'whole': return [['bWear', 'shxWear']];
      case 'piece': return it.read?.npc ? [['bWear', 'shxWear']] : [['bWardrobe', 'shxWard'], ['bWear', 'shxWear']];   // 2026-12-23: a wardrobe row of NPC clothes would draw nothing
      case 'car': return [['bCars', 'shxAdd']];
      case 'parts': { const ed = h.carEd?.(); return ed ? [['bPartsHere', 'shxPartsHere', {name:ed.name || say(h, 'kCar')}]] : [['bParts', 'shxParts']]; }
      case 'look': return [['bLook', 'shxLook']];
      case 'body': return [['bBody', 'shxBody']];
      case 'item': return it.go === 'lookbuilder' ? [['bBuilder', 'shxIds']] : ({weapons:[['bWeapons', 'shxGo']], vehicles:[['bVehicles', 'shxGo']], styles:[['bStyles', 'shxGo']], tattoos:[['bTattoos', 'shxGo']]})[it.go] || [];
      case 'unknown': return it.go === 'lookbuilder' ? [['bBuilder', 'shxIds']] : [['bCreate', 'shxCreate']];
      default: return [];
    }
  }
  const keyOf = i => `hub:${S.run}:${i}`;
  function msgOf(h, i, it) {
    const own = S.msgs.get(i);
    if (own) return own;
    const said = h.said ? h.said(keyOf(i)) : null;   // what Share codes' own Add said (an outfit, a car)
    if (!said) return null;
    const go = said.go, n = it.who === 1 ? 1 : 0;
    const undo = said.added ? (it.kind === 'car' ? 'car' : go && typeof go === 'object' && go.slot ? 'outfit' : '') : '';   // only what this paste added ("already there" is not)
    return {kind:said.kind === 'ok' ? 'ok' : said.kind === 'warn' ? 'warn' : 'bad', text:String(said.text || ''), undo, go:go === 'cars' ? 'cars' : go && typeof go === 'object' ? {who:n, slot:String(go.slot || '')} : null, from:'share', done:said.kind === 'ok' || !!said.added};
  }
  function card(h, it, i) {
    const [t, kind, sub] = title(h, it), m = msgOf(h, i, it), busy = S.busy === i || !!(h.addBusy && h.addBusy(keyOf(i)));
    const off = h.blocked?.() || busy || (m && m.kind === 'ok' && m.undo !== undefined && m.done), list = buttons(h, it);
    // 2026-12-23 (SHARE, CODES-6) a code players named: their word for it and why it can't go on yet, the paste box's own words (engine PLAYERS_SAID)
    const H = h.tv && it.kind === 'unknown' && it.read?.heard && ['norecord', 'typo', 'misread'].includes(it.read.heard.why) ? it.read.heard : null;
    const heard = H ? [typeof H.said === 'string' && H.said ? h.tv('apHeard', {code:it.code, said:H.said.slice(0, 80)}) : '', h.tv({norecord:'apHeardNo', typo:'apHeardTypo', misread:'apHeardPhoto'}[H.why], {like:/^0x[0-9A-F]{8}$/.test(H.like || '') ? H.like : ''})].filter(Boolean).join(' ') : '';
    const wl = it.kind === 'whole' && Array.isArray(it.read?.left) && it.read.left.length ? `<p class="shx-why" role="note">${h.icon('info')}<span>${h.esc(say(h, 'sLeft', {list:it.read.left.slice(0, 6).map(v=>String(v).slice(0, 60)).join(', ')}))}</span></p>` : '';
    const why = wl ? wl : heard ? `<p class="shx-why shx-heard" role="note">${h.icon('help')}<span>${h.esc(heard)}</span></p>` : it.problem ? `<p class="shx-why" role="note">${h.icon('alert')}<span>${h.esc(errText(h, it.problem, {other:whoName(h, it.who === 1 ? 0 : 1)}))}</span></p>` : '';
    const acts = list.map(([w, a, v], k) => `<button type="button" class="shx-btn${k ? ' second' : ' main'}" id="shx-${a}-${i}" data-action="${a}" data-i="${i}" ${off || (m && m.done) ? 'disabled' : ''}>${h.icon(k ? 'user' : a === 'shxAdd' || a === 'shxWard' ? 'plus' : a === 'shxLook' ? 'users' : 'check')}<span>${h.esc(busy && !k ? say(h, 'adding') : say(h, w, v))}</span></button>`).join('');
    const said = m ? `<div class="shx-said ${m.kind}" role="status">${h.icon(m.kind === 'ok' ? 'check' : 'alert')}<span>${h.esc(m.text)}</span>`
      + `${m.undo && m.kind !== 'bad' && !m.undone ? `<button type="button" class="shx-link" id="shx-undo-${i}" data-action="shxUndo" data-i="${i}">${h.icon('undo')}<span>${x(h, 'undo')}</span></button>` : ''}`
      + `${m.go && !m.undone ? `<button type="button" class="shx-link" id="shx-show-${i}" data-action="shxShow" data-i="${i}">${x(h, 'show')}</button>` : ''}</div>` : '';
    return `<article class="shx-card shx-k-${it.kind}${it.problem ? ' has-why' : ''}" id="shx-card-${i}" data-kind="${it.kind}">${pic(h, it)}`
      + `<div class="shx-card-t"><small class="shx-kind">${h.esc(kind)}</small><b>${h.esc(t)}</b>${sub ? `<small class="shx-sub">${h.esc(sub)}</small>` : ''}</div>`
      + `${['outfit', 'pieces', 'piece', 'car', 'look', 'parts', 'choose'].includes(it.kind) && !it.problem ? trial(h) : ''}`
      + `${why}${it.kind === 'choose' ? chips(h, it, i, off) : ''}${it.kind === 'car' && it.read?.look ? lookBox(h, it, i, off || !!m?.done) : ''}${acts ? `<div class="shx-acts">${acts}</div>` : ''}${said}</article>`;
  }
  // 2026-12-22 a piece named without its colour (a model's name, a picture or a link of six.mics.dev): one button a colour, its
  // colour dots and its name; a pick reads its id again (then it is a piece like any other). A colour that shows in the game as it
  // is (our shops' piece, an NPC piece with its drawing data) has a tick
  function chips(h, it, i, off) {
    const list = (Array.isArray(it.read?.choices) ? it.read.choices : []).filter(c=>HEX8.test(String(c?.id || ''))).slice(0, 24);
    const dot = c => (Array.isArray(c.c) ? c.c : []).filter(v=>/^#[0-9a-f]{6}$/i.test(String(v))).slice(0, 2).map(v=>`<i class="shx-dot" style="background:${v}"></i>`).join('');
    return list.length ? `<div class="shx-chips" role="group" aria-label="${x(h, 'kChoose')}">${list.map((c, k)=>`<button type="button" class="shx-chip${c.way === 'shop' || c.way === 'npc' ? ' shows' : ''}" id="shx-pick-${i}-${k}" data-action="shxPick" data-i="${i}" data-k="${k}" ${off ? 'disabled' : ''} title="${x(h, 'pickColour', {name:String(c.name || '0x' + String(c.id).toUpperCase())})}">`
      + `${dot(c)}<span>${h.esc(String(c.name || '0x' + String(c.id).toUpperCase()).slice(0, 24))}</span>${c.way === 'shop' || c.way === 'npc' ? h.icon('check') : ''}</button>`).join('')}</div>` : '';
  }
  // ---- 2026-12-27 Trial: the look of a modkit car (XOMOD1-, engine/modkitlook.py). The closest real car with that look; a select of the 8
  // closest (each with its own pick, read already: no new request), what came along and what could not, in plain words
  const HEX6 = /^#[0-9a-f]{6}$/i, dotOf = c => HEX6.test(String(c || '')) ? `<i class="shx-dot" style="background:${c}"></i>` : '';
  function lookLine(h, y, left = false) {   // left: in the list of what could not come
    const n = Math.abs(Math.round(Number(y.cm) || 0)), name = String(y.name || '').slice(0, 40), text = String(y.text || '').slice(0, 12);
    if (y.off) return say(h, 'lkOff', {what:lookLine(h, {...y, off:false})});
    switch (y.k) {
      case 'colour': return say(h, y.near ? 'lkColour' : 'lkColourFar', {name:name || say(h, 'lkColourAny')});
      case 'finish': return say(h, 'lkFinish', {name});
      case 'rims': return say(h, 'lkRims', {name});
      case 'height': return say(h, Number(y.cm) < 0 ? 'lkLower' : 'lkHigher', {n});
      case 'size': return say(h, Number(y.cm) < 0 ? 'lkSmaller' : 'lkBigger', {n});
      case 'poke': return say(h, 'lkPoke', {n});
      case 'plate': return say(h, left ? 'lkPlateNo' : 'lkPlate', {text});
      case 'rimsOwn': return say(h, 'lkRimsOwn');
      case 'heightHeld': return say(h, 'lkHeld', {n:(Number(y.got) < 0 ? '−' : '') + Math.abs(Number(y.got) || 0)});
      default: return '';
    }
  }
  function lookBox(h, it, i, off) {
    const L = it.read.look, list = (Array.isArray(L.choices) ? L.choices : []).slice(0, 8), at = Number.isInteger(L.at) ? L.at : 0, c = list[at] || {};
    const li = (y, ok) => { const t = lookLine(h, y, !ok); return t ? `<li class="${ok ? 'came' : 'left'}">${h.icon(ok ? 'check' : 'info')}${y.k === 'colour' && !y.off ? dotOf(y.mine) + dotOf(y.hex) : ''}<span>${h.esc(t)}</span></li>` : ''; };
    return `<div class="shx-look"><label class="shx-label" for="shx-base-${i}">${x(h, 'lkPick')}</label>`
      + `<select id="shx-base-${i}" class="text-input shx-base" title="${x(h, 'lkPickTip')}" ${off ? 'disabled' : ''}>${list.map((y, k)=>`<option value="${k}"${k === at ? ' selected' : ''}${y.pick ? '' : ' disabled'}>${h.esc(String(y.game || y.name || y.id).slice(0, 60))}</option>`).join('')}</select>`
      + `<ul class="shx-came">${(c.came || []).map(y=>li(y, true)).join('')}${(c.left || []).map(y=>li(y, false)).join('')}</ul>`
      + `<p class="shx-stays">${h.icon('info')}<span>${x(h, 'lkStays')}</span></p></div>`;
  }
  // another of the closest cars picked in the select: the card is that car, with its own pick
  function setBase(h, i, k) {
    const it = S.res?.items?.[i], L = it?.read?.look, c = L?.choices?.[k];
    if (!c || it.kind !== 'car' || !c.pick) return;
    it.read = {...it.read, id:String(c.id || ''), name:String(c.name || ''), game:String(c.game || ''), class:String(c.class || ''), model:String(c.model || ''), pick:String(c.pick), look:{...L, at:k}};
    S.msgs.delete(i); h.render();
  }
  // the Car Studio choices of a look's pick (app.js shareAddCar puts them on the car list as they are): {id, studio} or null
  function studioOf(pick) {
    for (const it of S.res?.items || []) for (const c of it?.read?.look?.choices || []) if (c?.pick && c.pick === pick && c.studio && typeof c.studio === 'object') return {id:String(c.id), studio:c.studio};
    return null;
  }
  function pasteWin(h) {
    const R = S.res, items = R?.items || [], more = Number(R?.more) > 0 ? Math.floor(Number(R.more)) : 0;
    const clip = S.clip ? `<p class="shx-said warn" role="status">${h.icon('alert')}<span>${x(h, S.clip === 'empty' ? 'clipEmpty' : 'clipNo')}</span></p>` : '';
    const err = S.err ? `<p class="shx-said bad" role="alert">${h.icon('alert')}<span>${h.esc(errText(h, S.err))}</span></p>` : '';
    const out = S.reading ? `<div class="shx-wait" role="status"><i></i><i></i><i></i><span>${x(h, 'checking')}</span></div>`
      : items.length ? `<div class="shx-cards">${items.map((it, i) => card(h, it, i)).join('')}</div>${more ? `<p class="shx-more">${x(h, 'more', {n:more})} <button type="button" class="shx-link" data-action="shxAll">${x(h, 'openAll')}</button></p>` : ''}` : '';
    return `<div class="shx-layer"><div class="shx-scrim" data-action="shxClose"></div>`
      + `<section class="shx-dlg" id="shx-dlg" role="dialog" aria-modal="true" aria-labelledby="shx-title" tabindex="-1">`
      + `<header class="shx-head"><span class="shx-badge" aria-hidden="true">${h.icon('download')}</span><div class="shx-head-t"><h2 id="shx-title">${x(h, 'title')} ${trial(h)}</h2><p>${x(h, 'sub')}</p></div>`
      + `<button type="button" class="shx-x" id="shx-x" data-action="shxClose" aria-label="${x(h, 'close')}" title="${x(h, 'close')}">${h.icon('x')}</button></header>`
      + `<div class="shx-box"><label class="shx-label" for="shx-text">${x(h, 'label')}</label><textarea id="shx-text" class="text-input shx-text" rows="3" maxlength="${MAX_TEXT}" spellcheck="false" autocomplete="off" placeholder="${x(h, 'ph')}">${h.esc(S.text)}</textarea>`
      + `<div class="shx-acts"><button type="button" class="shx-btn main" id="shx-paste-now" data-action="shxPasteNow" ${S.reading ? 'disabled' : ''}>${h.icon('download')}<span>${x(h, 'pasteNow')}</span></button>`
      + `<button type="button" class="shx-btn" id="shx-read" data-action="shxRead" ${S.reading || !S.text.trim() ? 'disabled' : ''}>${h.icon('search')}<span>${x(h, S.reading ? 'checking' : 'check')}</span></button>`
      + `${S.text || R || S.err ? `<button type="button" class="shx-btn ghost" id="shx-clear" data-action="shxClear">${x(h, 'clear')}</button>` : ''}</div>${clip}${err}</div>`
      + `${out}<p class="shx-safe">${h.icon('info')}<span>${x(h, 'safe', {button:gen(h)})}</span></p></section></div>`;
  }

  // ---- what the buttons do ---------------------------------------------------------------------------------------------------
  const itemAt = el => { const i = Number(el?.dataset?.i); return Number.isInteger(i) && S.res?.items?.[i] ? [i, S.res.items[i]] : [-1, null]; };
  const said = (h, i, kind, text, more = {}) => { S.msgs.set(i, {kind, text, ...more}); S.busy = -1; h.render(); };
  async function doAdd(h, i, it) {                 // an outfit or a list of clothes, a car: Share codes' own Add
    const r = it.read;
    if (!r || !h.add) return said(h, i, 'bad', say(h, 'e_failed'));
    S.msgs.delete(i);
    await h.add(keyOf(i), it.kind === 'car' ? r : {...r, code:r.code || it.code});
  }
  async function doWear(h, i, it) {
    const n = it.who === 1 ? 1 : 0, r = it.read || {};
    if (it.kind === 'whole') {                    // 2026-12-23 the whole look goes on in the Character Studio, as pasted there (its tip: what went on, what stays off, Undo)
      if (h.blocked?.()) return said(h, i, 'bad', say(h, 'wait'));
      if (!h.wearHere || !it.code) return said(h, i, 'bad', say(h, 'wearNo'));
      S.win = ''; h.render(); return void h.wearHere(it.code);
    }
    const ids = it.kind === 'piece' ? [String(r.id || '').toLowerCase()] : (Array.isArray(r.kits) ? r.kits.map(k=>String(k.item || '')) : []).filter(y=>HEX8.test(y));
    if (!ids.length) return said(h, i, 'bad', say(h, 'wearNo'));
    if (h.blocked?.()) return said(h, i, 'bad', say(h, 'wait'));
    if (h.wearHere) {                             // 2026-12-23: the Character Studio puts it on (all of it, NPC pieces too), on its figure
      const own = k => '0x' + String(k.item || k.id || '').toUpperCase() + (HEX8.test(String(k.state || '')) && k.state !== '44e21c90' ? '.0x' + String(k.state).toUpperCase() : '');
      const text = it.kind === 'outfit' && (r.code || it.code) ? String(r.code || it.code) : it.kind === 'piece' ? own(r) : r.kits.filter(k=>HEX8.test(String(k.item || ''))).map(own).join('\n');
      S.win = ''; h.render();
      return void h.wearHere(text);
    }
    S.busy = i; h.render();
    let got;
    try { got = await h.wearNow(n, ids); } catch (e) { return said(h, i, 'bad', String(e?.detail || say(h, 'wearNo'))); }
    if (!got?.added) return said(h, i, 'bad', say(h, 'wearNo'));
    // 2026-12-22 (players: "the code drops pieces"): the pieces the Clothes list can't put on this way are named, never dropped without a word
    const on = new Set((got.ids || ids).map(y=>String(y).toLowerCase())), left = ids.filter(y=>!on.has(y)), nameOf = y => window.LookBuilder?.pieceName?.(n, y) || (Array.isArray(r.kits) ? r.kits.find(k=>String(k.item || '') === y)?.name : r.name) || y.toUpperCase();
    const more = left.length ? ' ' + say(h, 'wearLeft', {n:left.length, list:left.slice(0, 8).map(nameOf).join(', ') + (left.length > 8 ? ', …' : '')}) : '';
    said(h, i, left.length ? 'warn' : 'ok', say(h, 'okWear', {who:whoName(h, n), button:gen(h)}) + more, {undo:got.undo, go:'wear', done:true});
  }
  async function doWard(h, i, it) {
    const n = it.who === 1 ? 1 : 0, id = String(it.read?.id || '').toLowerCase();
    if (!HEX8.test(id)) return said(h, i, 'bad', say(h, 'wardNo'));
    S.busy = i; h.render();
    let got;
    try { got = await h.wardAdd(n, id); } catch { got = {why:'none'}; }
    if (got?.ok) return said(h, i, 'ok', say(h, 'okWard', {who:whoName(h, n), button:gen(h)}), {undo:got.undo, go:'wardrobe', done:true});
    said(h, i, got?.why === 'owned' ? 'warn' : 'bad', say(h, {owned:'wardOwned', blocked:'wait', lib:'libNo'}[got?.why] || 'wardNo', {who:whoName(h, n)}));
  }
  function doLook(h, i, it) {
    const n = it.who === 1 ? 1 : 0, r = it.read || {};
    const got = h.useLook ? h.useLook(n, {card:r.card || null, npc:r.npc || null, dressed:!!r.dressed, name:it.name}) : null;
    if (got?.ok) return said(h, i, 'ok', say(h, 'okLook', {who:whoName(h, n), button:gen(h)}), {undo:got.undo, go:'characters', done:true});
    said(h, i, 'bad', say(h, got?.why === 'blocked' ? 'wait' : got?.why === 'off' ? 'e_looks_off' : 'lookNo'));
  }
  function undo(h, i) {
    const m = msgOf(h, i, S.res?.items?.[i] || {}), it = S.res?.items?.[i];
    if (!m || !it) return;
    if (typeof m.undo === 'function') m.undo();
    else if (m.undo === 'car' && it.read?.pick) h.carUndo?.(it.read.pick);
    else if (m.undo === 'outfit' && m.go?.slot) h.outfitUndo?.(m.go.who, m.go.slot);
    S.msgs.set(i, {kind:'ok', text:say(h, 'undone'), undone:true});
    h.render();
  }
  function show(h, i) {
    const m = msgOf(h, i, S.res?.items?.[i] || {}), it = S.res?.items?.[i];
    if (!m || !it) return;
    S.win = ''; h.render();
    if (m.go === 'cars') h.goCars?.();
    else if (m.go && typeof m.go === 'object') h.goOutfits?.(m.go.who, m.go.slot);
    else if (m.go === 'wear' || m.go === 'wardrobe') h.openCat?.(it.kind === 'piece' && m.go === 'wardrobe' ? 'clothing' : 'outfits');
    else if (m.go === 'characters') h.openCat?.('characters');
  }

  // ---- the share window: a look of the Characters page, the car in the Car Editor ------------------------------------------
  // spec: {kind: 'look' | 'car' | 'outfit', who, name, code, pieces: [{id, name, group, code}], all, busy, error, tag}
  // 2.2.0 worn (wearShare): kits, look {id, name}, withLook
  const TAG = {outfit:'tagOutfit', look:'tagLook', car:'tagCar'}, BASE = '44e21c90';
  // our code of one piece of clothes (XO1, ui/xo-codes.js); '' where it can't be made
  const one = (n, id, state) => window.XOCodes?.make(n === 1 ? 1 : 0, [[id, HEX8.test(String(state || '')) ? state : BASE]]) || '';
  function text(spec, lang = 'en') {               // the Discord text: pure, the name in bold, the code in a code box, how to use it
    const w = words(lang), what = spec.kind === 'car' ? w.sCar : fill(spec.kind === 'look' ? w.sLook : w.sOutfit, {who:spec.whoName || ''});
    const name = String(spec.name || '').replace(/[*_`~|>\r\n]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60);
    return `**${name || what}**${name ? ' · ' + what : ''}\n\`${String(spec.code || '')}\`\n${w.dHow}`;
  }
  // ---- 2.2.0 "Share outfit" in the Look builder (the owner: "he can give him the full outfit, what he's wearing, copy ... the other guy will
  // get everything"): one code with every piece worn and the character it is worn on: ours (XO1, ui/xo-codes.js), made here and copied at
  // once with the click. The name typed goes into it
  // 2026-12-23 the whole look (XO2): hair, eyes, tattoos, the shop's items, the body and an NPC from IDs come along (s.parts, s.npc)
  const wornKits = s => s.pieces.filter(p=>!p.part).map(p=>[p.id, p.state]);
  const wornParts = s => [...s.pieces.filter(p=>p.part && (p.part.how !== 'skin' || (s.withLook && s.look) || s.npc)).map(p=>p.part), ...(s.withLook && s.look ? s.without || [] : []).map(id=>({how:'without', id}))];   // (Take from this NPC: only with the look)   // (Match body to face only with a face)
  const wornCode = s => window.XOCodes?.make(s.who, wornKits(s), {name:s.name, look:s.withLook && s.look ? s.look.id : '', parts:wornParts(s), npc:s.npc}) || '';
  function wornPieces(s) { for (const p of s.pieces) p.code = p.part ? window.XOCodes?.make(s.who, [], {parts:[p.part]}) || '' : one(s.who, p.id, p.state); }
  // ... in plain words: what is in the code, and by name what is not
  function wornIn(h, s) {
    const P = wornParts(s), k = f => P.filter(f).length, out = [];
    if (wornKits(s).length) out.push(x(h, 'sInWear', {n:wornKits(s).length}));
    if (s.withLook && s.look) out.push(s.look.name || s.look.id);
    if (s.npc) out.push(x(h, 'sInNpc', {name:s.npc.name || ''}));
    if (k(p=>p.how === 'bb' || (p.how === 'lp' && ['hair', 'beard', 'brows', 'lashes'].includes(p.kind)))) out.push(x(h, 'sInHair'));
    if (k(p=>p.how === 'lp' && p.kind === 'eyes')) out.push(x(h, 'sInEyes'));
    if (k(p=>p.how === 'cos')) out.push(x(h, 'sInCos', {n:k(p=>p.how === 'cos')}));
    if (k(p=>p.how === 'lp' && p.kind === 'nails')) out.push(h.t?.('lpKnails') || 'Long nails');   // (another character's long nails: no shop item)
    if (k(p=>p.how === 'ink' || (p.how === 'lp' && ['tattoos', 'skin'].includes(p.kind)))) out.push(x(h, 'sInInk', {n:k(p=>p.how === 'ink' || (p.how === 'lp' && ['tattoos', 'skin'].includes(p.kind)))}));
    if (k(p=>p.how === 'body')) out.push(x(h, 'sInBody'));
    if (k(p=>p.how === 'skin')) out.push(window.NpcParts?.say?.({lang:()=>langOf(h)}, 'csSkinMatch') || '');   // 2026-12-23 Match body to face
    return out.filter(Boolean);
  }
  function wearShare(h, spec, el) {
    const n = spec?.who === 1 ? 1 : 0, ok = p => HEX8.test(String(p?.id || '')) && HEX8.test(String(p?.state || ''));
    const pieces = (Array.isArray(spec?.pieces) ? spec.pieces : []).filter(ok).slice(0, 24).map(p=>({id:p.id, state:p.state, name:String(p.name || ''), pic:String(p.pic || ''), group:'', label:''})), look = spec?.look?.id ? {id:String(spec.look.id), name:String(spec.look.name || '')} : null;
    const parts = (Array.isArray(spec?.parts) ? spec.parts : []).filter(p=>p && typeof p.how === 'string' && (p.how === 'skin' || p.how === 'without' || window.XOCodes?.make(n, [], {parts:[p]}))).slice(0, 160)
      .map((p, i)=>({id:'part-' + i, state:'', name:String(p.name || ''), pic:String(p.pic || ''), group:'', label:'', part:{how:p.how, kind:p.kind, id:p.id, ...(p.how === 'body' ? {kits:p.kits, whole:!!p.whole} : {})}}));
    const npc = spec?.npc && typeof spec.npc === 'object' && window.XOCodes?.make(n, [], {npc:spec.npc}) ? spec.npc : null;
    const without = parts.filter(p=>p.part.how === 'without').map(p=>p.part.id);   // 2026-12-23 Take from this NPC: no row of its own (the look's name says it)
    pieces.push(...parts.filter(p=>p.part.how !== 'without'));
    if ((!pieces.length && !look && !npc) || !window.XOCodes) return;
    S.back = el?.id || ''; S.win = 'share'; later(() => h.find('#shx-dlg')?.focus?.({preventScroll:true}));
    const s = S.sh = {kind:'outfit', worn:true, who:n, name:'', pieces, look, withLook:!!look, left:(spec.left || []).map(String).slice(0, 40), npc, without};
    wornPieces(s); s.code = wornCode(s);
    if (s.code) void copy(h, s.code, say(h, 'sWorn'));
    h.render();
  }
  function wornBox(h, s) {
    const strip = s.pieces.slice(0, 6).map(p=>p.pic).filter(Boolean), more = s.pieces.length - strip.length;
    return `<div class="shx-worn"><span class="shx-face">${h.face ? h.face(s.who) : ''}</span>${strip.map(p=>`<span class="shx-mini">${p}</span>`).join('')}${strip.length && more > 0 ? `<span class="shx-mini more">+${more}</span>` : ''}</div>`
      + `<p class="shx-ours">${h.icon('check')}<span>${x(h, 'sXoSay')}</span></p>`
      + `<label class="shx-label" for="shx-name">${x(h, 'sName')}</label><input type="text" id="shx-name" class="text-input" maxlength="32" autocomplete="off" spellcheck="false" placeholder="${x(h, 'sNamePh')}" value="${h.esc(s.name)}">`
      + (s.look ? `<label class="shx-tick" for="shx-with"><input type="checkbox" id="shx-with" data-action="shxWith"${s.withLook ? ' checked' : ''}${s.pieces.length || s.npc ? '' : ' disabled'}><span>${x(h, 'sWith', {name:s.look.name || s.look.id})}</span></label>` : '');
  }
  function wornChange(h, s) { s.code = wornCode(s); h.render(); }
  function shareWin(h) {
    const s = S.sh || {}, busy = !!s.busy, code = s.code || '', what = s.kind === 'car' ? say(h, 'sCar') : say(h, s.kind === 'look' ? 'sLook' : 'sOutfit', {who:whoName(h, s.who)});
    const head = `<header class="shx-head"><span class="shx-badge share" aria-hidden="true">${h.icon('share')}</span><div class="shx-head-t"><h2 id="shx-title">${x(h, 'sTitle')} ${trial(h)}</h2><p>${h.esc([s.name, what].filter(Boolean).join(' · '))}</p></div>`
      + `<button type="button" class="shx-x" id="shx-x" data-action="shxClose" aria-label="${x(h, 'close')}" title="${x(h, 'close')}">${h.icon('x')}</button></header>`;
    const body = (s.worn ? wornBox(h, s) : '') + (busy ? `<div class="shx-wait" role="status"><i></i><i></i><i></i><span>${x(h, 'sMaking')}</span></div>`
      : s.error ? `<p class="shx-said bad" role="alert">${h.icon('alert')}<span>${h.esc(errText(h, s.error))}</span></p>`
      : `<label class="shx-label" for="shx-code">${x(h, 'label')}</label><textarea id="shx-code" class="text-input shx-code" rows="3" readonly spellcheck="false">${h.esc(code)}</textarea>`
        + `<div class="shx-acts"><button type="button" class="shx-btn main glow" id="shx-copy" data-action="shxCopy">${h.icon('check')}<span>${x(h, 'sCopy')}</span></button>`
        + `<button type="button" class="shx-btn discord" id="shx-discord" data-action="shxDiscord">${h.icon('discord')}<span>${x(h, 'sDiscord')}</span></button></div>`
        + `<p class="shx-tag">${h.icon('info')}<span>${x(h, 'sTag', {tag:say(h, TAG[s.kind] || 'tagOutfit')})}</span></p>${s.note ? `<p class="shx-said warn">${h.icon('alert')}<span>${h.esc(s.note)}</span></p>` : ''}${s.worn && wornIn(h, s).length ? `<p class="shx-said ok" id="shx-in">${h.icon('check')}<span>${x(h, 'sIn', {list:wornIn(h, s).join(' · ')})}</span></p>` : ''}${(L => L.length ? `<p class="shx-said warn" id="shx-left">${h.icon('info')}<span>${x(h, 'sLeft', {list:L.slice(0, 6).join(', ') + (L.length > 6 ? ` +${L.length - 6}` : '')})}</span></p>` : '')(s.left || [])}`);
    const list = !busy && !s.error && Array.isArray(s.pieces) && s.pieces.length ? `<div class="shx-pieces-h"><b>${x(h, s.kind === 'car' ? 'sParts' : 'sPieces')}</b><button type="button" class="shx-link" id="shx-all" data-action="shxCopyAll">${h.icon('check')}<span>${x(h, 'sAll')}</span></button></div>`
      + `<ul class="shx-pieces${s.worn ? ' pics' : ''}">${s.pieces.map((p, i)=>`<li>${s.worn ? `<span class="shx-mini">${p.pic || ''}</span>` : `<span class="shx-pg">${h.esc(p.group ? say(h, 'g_' + p.group) : p.label || '')}</span>`}<span class="shx-pn">${h.esc(p.name || '')}</span>`
        + (p.code ? `<code class="shx-pc">${h.esc(p.code.length > 26 ? p.code.slice(0, 24) + '…' : p.code)}</code><button type="button" class="shx-link" id="shx-one-${i}" data-action="shxCopyOne" data-i="${i}" aria-label="${x(h, 'copyPiece', {name:p.name || p.code})}">${x(h, 'sCopyOne')}</button>` : '') + `</li>`).join('')}</ul>` : '';
    return `<div class="shx-layer"><div class="shx-scrim" data-action="shxClose"></div><section class="shx-dlg shx-sharewin" id="shx-dlg" role="dialog" aria-modal="true" aria-labelledby="shx-title" tabindex="-1">${head}<div class="shx-box">${body}</div>${list}</section></div>`;
  }
  async function shareLook(h, n, el) {
    const ch = h.ch?.(), pick = ch?.pick?.(n), row = h.lookRow?.(n), look = pick && pick !== 'own' ? pick : row?.now && row.now !== 'own' && row.now !== 'mixed' ? row.now : '';
    if (!look) return;
    S.back = el?.id || ''; S.win = 'share'; later(() => h.find('#shx-dlg')?.focus?.({preventScroll:true}));
    if (look === 'npc') {                          // a look from ids: our code is made here (the Look builder's own writer)
      const v = ch.npcOf(n), make = window.LookBuilder?.npcCode?.make;
      const pieces = v ? ['face', 'hair', 'body', 'outfit'].flatMap(g=>(v[g] || []).map(([id, state])=>({id, group:g, name:'', code:g === 'outfit' ? one(n, id, state) : ''}))) : [];
      S.sh = v && make ? {kind:'look', who:n, name:v.name, code:make(n, v, !!v.dressed), pieces} : {kind:'look', who:n, error:'share_bad_code'};
      h.render(); return;
    }
    const name = (h.chLooks?.() || []).find(l=>l.id === look && l.inv === n)?.name || '';
    S.sh = {kind:'look', who:n, name, busy:true}; h.render();
    let s;
    try {
      const r = h.MOCK ? window.SaveDemoShareHub?.card(WHO_KEY[n], look) : await h.request('share_card_code', {who:WHO_KEY[n], look});
      s = {kind:'look', who:n, name:r.name || name, code:String(r.code || ''), pieces:(Array.isArray(r.pieces) ? r.pieces : []).filter(p=>HEX8.test(String(p?.id))).map(p=>({id:p.id, group:String(p.group || ''), name:String(p.name || ''), code:p.group === 'outfit' ? one(n, p.id, p.state) : ''}))};
      if (!s.code) s = {kind:'look', who:n, name, error:'share_bad_code'};
    } catch (e) { s = {kind:'look', who:n, name, error:String(e?.code || 'failed')}; }
    if (S.win === 'share' && S.sh?.busy) { S.sh = s; h.render(); }
  }
  async function shareCar(h, id, own, el) {
    if (!id && !own) return;
    S.back = el?.id || ''; S.win = 'share'; later(() => h.find('#shx-dlg')?.focus?.({preventScroll:true}));
    const name = h.carName?.(id, own) || '';
    S.sh = {kind:'car', who:null, name, busy:true}; h.render();
    const slot = h.selected?.(), pick = h.carPick?.(id, own) || '';
    let s = {kind:'car', who:null, name};
    try {
      const ask = (route, body) => h.MOCK ? Promise.resolve().then(() => window.SaveDemoShareHub?.[route]?.(body)) : h.request(route, body);
      const parts = await ask('share_car_parts', own && (!pick || pick === own) ? {slot, key:own} : {slot, pick: pick || id}).catch(e=>({error:e?.code || 'failed'}));
      const car = own ? await ask('share_car_code', {slot, key:own}).catch(()=>null) : null;
      const list = Array.isArray(parts?.parts) ? parts.parts.filter(p=>typeof p?.code === 'string').map(p=>({label:String(p.label || ''), name:String(p.name || ''), code:p.code})) : [];
      s.code = car?.code || parts?.code || '';
      s.pieces = list; s.all = parts?.code || '';
      if (car?.code && own && h.carWaits?.(own)) s.note = say(h, 'sOld');
      if (!s.code) s.error = parts?.error || 'share_no_parts';
    } catch (e) { s.error = String(e?.code || 'failed'); }
    if (S.win === 'share' && S.sh?.busy) { S.sh = s; h.render(); }
  }
  async function copy(h, textOut, ok) { try { await h.copy(textOut); h.toast(ok); } catch { h.toast(h.t ? h.t('shcCopyFail') : 'Could not copy.', 'error'); } }

  // ---- the hooks other pages call ----------------------------------------------------------------------------------------------
  // Characters: "Share a look" for each character, the look picked or on now (app.js draws it above the Characters page)
  function lookBar(h) {
    const ch = h.ch?.();
    if (!ch) return '';
    const row = n => { const pick = ch.pick(n), r = h.lookRow?.(n), look = pick && pick !== 'own' ? pick : r?.now && !['own', 'mixed'].includes(r.now) ? r.now : '';
      const name = look === 'npc' ? ch.npcOf(n)?.name || '' : (h.chLooks?.() || []).find(l=>l.id === look && l.inv === n)?.name || '';
      return look ? `<button type="button" class="shx-go shx-share small" id="shx-look-${n}" data-action="shxShareLook" data-who="${n}">${h.icon('share')}<span>${x(h, 'lkShare', {name:name || whoName(h, n)})}</span></button>`
        : `<span class="shx-lk-none">${x(h, 'lkOwn', {who:whoName(h, n)})}</span>`; };
    return `<section class="shx-lookbar" id="shx-lookbar"><p><b>${h.icon('share')}${x(h, 'lkTitle')}</b><small>${x(h, 'lkNone')}</small></p><div class="shx-lk">${row(0)}${row(1)}</div></section>`;
  }
  // the Car Editor's Share (it stands in its own window, outside the page: the click comes through data-shx-car)
  function carBtn(h, id, own) {
    if (!id && !own) return '';
    return `<button type="button" class="ce-btn shx-go shx-paste small" id="shx-car-paste" data-shx-paste="1">${h.icon ? h.icon('download') : ''}<span>${x(h, 'paste')}</span></button>`
      + `<button type="button" class="ce-btn shx-go shx-share small" id="shx-car" data-shx-car="${h.esc(own || '')}" data-shx-id="${h.esc(id || '')}">${h.icon ? h.icon('share') : ''}<span>${x(h, 'carShare')}</span></button>`;
  }
  // the outfit card (ui/outfits.js): each piece's code, Copy all, Copy for Discord
  function piece(h, n, id, name, state) {
    const code = HEX8.test(String(id || '')) ? one(n, id, state) : '';
    if (!code) return '';
    return `<button type="button" class="shx-pcode" data-action="shxPiece" data-code="${code}" data-name="${h.esc(String(name || '').slice(0, 80))}" title="${x(h, 'copyPiece', {name:name || code})}" aria-label="${x(h, 'copyPiece', {name:name || code})}"><code>${code}</code>${h.icon('check')}</button>`;
  }
  function pieces(h, n, list) {
    const codes = (Array.isArray(list) ? list : []).filter(y=>HEX8.test(String(y?.[0] || ''))).map(y=>one(n, y[0], y[1])).filter(Boolean);
    return codes.length > 1 ? `<button type="button" class="shx-link shx-all-pieces" data-action="shxPieces" data-codes="${codes.join(',')}">${h.icon('check')}<span>${x(h, 'copyAll')}</span></button>` : '';
  }
  function post(h, spec) {
    if (!spec?.code) return '';
    S.made.set('post', {kind:spec.kind || 'outfit', who:spec.who, name:String(spec.name || '').slice(0, 60), code:spec.code});
    return `<button type="button" class="oz-btn shx-discord-btn" data-action="shxPost">${h.icon('discord')}<span>${x(h, 'sDiscord')}</span></button>`;
  }
  // the small window of one car's code (ui/share.js dialog): each of its parts with its own code (asked once a car and save)
  function carParts(h, k) {
    if (!HEX8.test(String(k || ''))) return '';
    sync(h);
    const key = (h.selected ? h.selected() : '') + ':' + k, P = S.parts.get(key);
    if (!P) { S.parts.set(key, {busy:true}); later(async () => {
      let r;
      try { r = h.MOCK ? window.SaveDemoShareHub?.share_car_parts({key:k}) : await h.request('share_car_parts', {slot:h.selected(), key:k}); } catch (e) { r = {error:e?.code || 'failed'}; }
      S.parts.set(key, {list:Array.isArray(r?.parts) ? r.parts.filter(p=>typeof p?.code === 'string').map(p=>({label:String(p.label || ''), name:String(p.name || ''), code:p.code})) : [], error:r?.error || ''});
      h.render();
    }); return ''; }
    if (P.busy || !P.list?.length) return '';
    return `<div class="shx-carparts"><div class="shx-pieces-h"><b>${x(h, 'sParts')}</b></div><ul class="shx-pieces">${P.list.map((p, i)=>`<li><span class="shx-pg">${h.esc(p.label)}</span><span class="shx-pn">${h.esc(p.name)}</span>`
      + `<button type="button" class="shx-link" id="shx-part-${i}" data-action="shxPart" data-k="${k}" data-i="${i}" aria-label="${x(h, 'copyPiece', {name:p.label || p.name})}">${x(h, 'sCopyOne')}</button></li>`).join('')}</ul></div>`;
  }

  // ---- 2.1.19 Trial, Copy all my outfits (a user: "copy multiple outfit codes at once") ---------------------------------------
  // In Share codes' My outfits (ui/share.js draws it in each character's box): ONE button copies the code of every saved outfit,
  // and "Pick outfits" shows a tick box for each, to copy only those. Each code is the one the row's own Copy code makes (POST
  // /api/share_outfit_codes, engine/sharecodes.py outfit_codes: outfit_code for each, in one answer; engine/xo_more.py: as our
  // code). The text has one line per outfit, its number, its name and its code, ready for
  // Discord; pasted back (Paste a code, or Share codes' own box) each outfit is a card of its own. Copies only: nothing is
  // written or posted. S.oc: n -> {open, picked (slots), busy, made: {key, text, n, left, old}, error, list (as drawn)}
  const GENERIC = 'cbe62f7c';   // the game's own name "Outfit": in the text such an outfit is called by its line's number
  const ocOf = n => { let st = S.oc.get(n); if (!st) S.oc.set(n, st = {open:false, picked:new Set(), busy:false, made:null, error:'', list:[]}); return st; };
  const plain = s => String(s ?? '').replace(/[*_`~|>\r\n]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60);
  const ocName = (w, o, i) => (o.label === GENERIC || o.name === 'Outfit' ? '' : plain(o.name)) || fill(w.ocName, {n:i + 1});
  // the Discord text: pure. spec {whoName, outfits: [{name, label, code}]}: a bold title, one line per outfit (its number, its
  // name, else "Outfit <its number>", its code in a code box), how to use it
  function outfitsText(spec, lang = 'en') {
    const w = words(lang), list = (Array.isArray(spec?.outfits) ? spec.outfits : []).filter(o=>o && typeof o.code === 'string' && o.code);
    return `**${plain(fill(w.ocHead, {who:spec.whoName || '', n:list.length}))}**\n${list.map((o, i)=>`${i + 1}. ${ocName(w, o, i)}: \`${o.code}\``).join('\n')}\n${w.ocHow}`;
  }
  // list: the saved outfits as Share codes' rows show them [{slot, name, label, n, title (the row's own words)}]
  function outfitsBar(h, n, list) {
    sync(h);
    const L = (Array.isArray(list) ? list : []).filter(o=>HEX8.test(String(o?.slot || ''))).slice(0, 32).map(o=>({slot:o.slot, name:String(o.name || ''), label:String(o.label || ''), n:Math.max(0, Math.floor(Number(o.n) || 0)), title:String(o.title || '')}));
    if (L.length < 2) return '';
    const st = ocOf(n), w = words(langOf(h)), off = st.busy || !!h.blocked?.();
    st.list = L;
    for (const s of [...st.picked]) if (!L.some(o=>o.slot === s)) st.picked.delete(s);   // a place that has no outfit any more
    const got = st.picked.size, all = got === L.length;
    const pick = st.open ? `<ul class="shx-oc-list" id="shx-oc-list-${n}" aria-label="${x(h, 'ocPick')}">${L.map((o, i)=>`<li><label class="shx-oc-row" for="shx-oc-${n}-${o.slot}">`
        + `<input type="checkbox" id="shx-oc-${n}-${o.slot}" data-action="shxOcTick" data-who="${n}" data-slot="${o.slot}" ${st.picked.has(o.slot) ? 'checked' : ''} ${off ? 'disabled' : ''}>`
        + `<span class="shx-oc-nm">${h.esc(o.title || ocName(w, o, i))}</span><small>${x(h, 'nPieces', {n:o.n})}</small></label></li>`).join('')}</ul>`
      + `<div class="shx-acts"><button type="button" class="shx-btn main" id="shx-oc-copy-${n}" data-action="shxOcCopy" data-who="${n}" ${got && !off ? '' : 'disabled'}>${h.icon('check')}<span>${x(h, 'ocCopy', {n:got})}</span></button>`
      + `<button type="button" class="shx-link" id="shx-oc-every-${n}" data-action="shxOcEvery" data-who="${n}" ${off ? 'disabled' : ''}>${x(h, all ? 'ocPickNone' : 'ocPickAll')}</button></div>` : '';
    const m = st.made, err = st.error ? `<p class="shx-said bad" role="alert">${h.icon('alert')}<span>${h.esc(errText(h, st.error))}</span></p>` : '';
    const made = m ? `${m.left ? `<p class="shx-said warn">${h.icon('alert')}<span>${x(h, 'ocLeft', {n:m.left})}</span></p>` : ''}${m.old ? `<p class="shx-said warn">${h.icon('alert')}<span>${x(h, 'ocOld')}</span></p>` : ''}`
      + `<label class="shx-label" for="shx-oc-text-${n}">${x(h, 'ocLabel', {n:m.n})}</label><textarea id="shx-oc-text-${n}" class="text-input shx-code shx-oc-text" rows="4" readonly spellcheck="false">${h.esc(m.text)}</textarea>` : '';
    return `<div class="shx-oc" id="shx-oc-${n}" role="group" aria-label="${x(h, 'ocAll', {n:L.length})}"><div class="shx-acts">`
      + `<button type="button" class="shx-btn main" id="shx-oc-all-${n}" data-action="shxOcAll" data-who="${n}" ${off ? 'disabled' : ''}>${h.icon('check')}<span>${st.busy ? x(h, 'ocMaking') : x(h, 'ocAll', {n:L.length})}</span></button>`
      + `<button type="button" class="shx-btn second" id="shx-oc-pick-${n}" data-action="shxOcPick" data-who="${n}" aria-expanded="${st.open}"${st.open ? ` aria-controls="shx-oc-list-${n}"` : ''}>${h.icon('list')}<span>${x(h, 'ocPick')}</span></button>${trial(h)}</div>`
      + `<p class="shx-oc-sub">${x(h, 'ocSub')}</p>${pick}${err}${made}</div>`;
  }
  // the codes made and copied: all (slots null) or the ones ticked. The same choice again is copied at once (a browser that lets a
  // page copy only right on a click takes it then)
  async function ocMake(h, n, slots) {
    sync(h);
    const st = ocOf(n), lang = langOf(h);
    if (st.busy || h.blocked?.()) return;
    const list = slots ? st.list.filter(o=>slots.includes(o.slot)) : st.list;
    if (!list.length) return;
    const key = lang + '|' + (slots ? list.map(o=>o.slot).join(',') : '*');
    if (st.made?.key === key) { await copy(h, st.made.text, say(h, 'ocDone', {n:st.made.n})); return; }
    st.busy = true; st.error = ''; st.made = null; h.render();
    const at = S.forSave, body = {slot:h.selected?.() || '', who:WHO_KEY[n], outfits:slots ? list.map(o=>o.slot) : null};
    let r = null, err = '';
    try { r = h.MOCK ? window.SaveDemoShareHub?.share_outfit_codes?.(body) : await h.request('share_outfit_codes', body); }
    catch (e) { err = String(e?.code || 'failed').slice(0, 60); }
    if (S.forSave !== at || S.oc.get(n) !== st) return;   // another save, or this one read again: nothing of the one before
    st.busy = false;
    const got = new Map((Array.isArray(r?.outfits) ? r.outfits : []).filter(o=>o && HEX8.test(String(o.slot || '')) && typeof o.code === 'string' && /^XO/.test(o.code)).map(o=>[o.slot, o]));
    const rows = list.filter(o=>got.has(o.slot)).map(o=>({...o, code:got.get(o.slot).code}));
    if (!rows.length) { st.error = err || 'share_empty_outfit'; h.render(); return; }
    const text = outfitsText({whoName:whoName(h, n), outfits:rows}, lang);
    st.made = {key, text, n:rows.length, left:list.length - rows.length, old:list.some(o=>!!h.outfitWaits?.(n, o.slot))};
    h.render();
    await copy(h, text, say(h, 'ocDone', {n:rows.length}));
  }
  function ocAction(name, el, h) {
    const n = Number(el?.dataset?.who) === 1 ? 1 : 0, st = ocOf(n), slot = String(el?.dataset?.slot || '');
    if (name === 'shxOcAll') void ocMake(h, n, null);
    else if (name === 'shxOcCopy') { if (st.picked.size) void ocMake(h, n, st.list.filter(o=>st.picked.has(o.slot)).map(o=>o.slot)); }
    else if (name === 'shxOcPick') { st.open = !st.open; h.render(); if (st.open) later(() => h.find?.(`#shx-oc-list-${n} input`)?.focus?.({preventScroll:true})); }
    else if (name === 'shxOcTick') { if (HEX8.test(slot) && st.list.some(o=>o.slot === slot) && !st.busy) { if (st.picked.has(slot)) st.picked.delete(slot); else st.picked.add(slot); } h.render(); }
    else if (name === 'shxOcEvery') { if (!st.busy) { if (st.picked.size === st.list.length) st.picked.clear(); else st.list.forEach(o=>st.picked.add(o.slot)); } h.render(); }
    else return false;
    return true;
  }

  // ---- events --------------------------------------------------------------------------------------------------------------
  function action(name, el, h) {
    if (!/^shx[A-Z]/.test(name || '')) return false;
    const [i, it] = itemAt(el);
    switch (name) {
      case 'shxOpen': open(h, '', el); return true;
      case 'shxShareAll': if (hintOn()) hintOff(); S.win = ''; h.render(); h.shareAll?.(); return true;
      case 'shxHintOk': hintOff(); h.render(); h.find('#shx-paste')?.focus?.({preventScroll:true}); return true;
      case 'shxClose': close(h); return true;
      case 'shxPasteNow': void pasteNow(h); return true;
      case 'shxRead': void read(h); return true;
      case 'shxClear': S.run++; S.text = ''; S.res = null; S.err = ''; S.clip = ''; S.msgs.clear(); S.busy = -1; S.reading = false; h.render(); h.find('#shx-text')?.focus?.(); return true;
      case 'shxAll': { const t = S.text; S.win = ''; h.render(); h.partsTake?.(t); return true; }
      case 'shxAdd': if (it) void doAdd(h, i, it); return true;
      case 'shxPick': { const c = it?.read?.choices?.[Number(el?.dataset?.k)], id = String(c?.id || ''), st = String(c?.state || '');   // 2026-12-22: the colour picked, read again
        if (HEX8.test(id)) { S.text = '0x' + id.toUpperCase() + (HEX8.test(st) && st !== '44e21c90' ? '.0x' + st.toUpperCase() : ''); void read(h); } return true; }
      case 'shxWear': if (it) void doWear(h, i, it); return true;
      case 'shxWard': if (it) void doWard(h, i, it); return true;
      case 'shxLook': if (it) doLook(h, i, it); return true;
      case 'shxUndo': if (it) undo(h, i); return true;
      case 'shxShow': if (it) show(h, i); return true;
      case 'shxParts': if (it) { S.win = ''; h.render(); h.partsTake?.(it.code); } return true;
      case 'shxPartsHere': if (it) { S.win = ''; h.render(); void h.partsHere?.(it.code); } return true;   // the Car Editor puts them on and says what went on
      case 'shxBody': if (it) { S.win = ''; h.render(); h.bodyCode?.(it.code); } return true;
      case 'shxCreate': if (it) { S.win = ''; h.render(); h.openPiece?.(it.code); } return true;
      case 'shxIds': if (it) { S.win = ''; h.render(); h.openIds?.(it.who === 1 ? 1 : 0, it.code || S.text); } return true;
      case 'shxGo': if (it) { S.win = ''; h.render(); if (it.go === 'vehicles') h.findCar?.(it.name); else h.openCat?.(it.go === 'styles' ? 'styles' : it.go); } return true;
      case 'shxShareLook': void shareLook(h, Number(el?.dataset?.who) === 1 ? 1 : 0, el); return true;
      case 'shxCopy': if (S.sh?.code) void copy(h, S.sh.code, say(h, 'sCopied')); return true;
      case 'shxDiscord': if (S.sh?.code) void copy(h, text({...S.sh, whoName:whoName(h, S.sh.who)}, langOf(h)), say(h, 'sDiscordOk')); return true;
      case 'shxWith': { const s = S.sh; if (s?.worn && s.pieces.length) { s.withLook = !s.withLook; wornChange(h, s); } return true; }
      case 'shxCopyAll': if (S.sh) void copy(h, S.sh.kind === 'car' ? S.sh.all || S.sh.code : (S.sh.pieces || []).filter(p=>p.code).map(p=>p.code + (p.name ? ' · ' + p.name : '')).join('\n'), say(h, 'sAllOk')); return true;
      case 'shxCopyOne': { const p = S.sh?.pieces?.[Number(el?.dataset?.i)]; if (p?.code) void copy(h, p.code, say(h, 'sOneOk', {name:p.name || p.label || p.code})); return true; }
      case 'shxPiece': { const code = String(el?.dataset?.code || ''); if (/^XO1-/.test(code)) void copy(h, code, say(h, 'sOneOk', {name:el.dataset.name || code})); return true; }
      case 'shxPieces': { const codes = String(el?.dataset?.codes || '').split(',').filter(y=>/^XO1-/.test(y)); if (codes.length) void copy(h, codes.join('\n'), say(h, 'sAllOk')); return true; }
      case 'shxPost': { const m = S.made.get('post'); if (m?.code) void copy(h, text({...m, whoName:whoName(h, m.who)}, langOf(h)), say(h, 'sDiscordOk')); return true; }
      case 'shxOcAll': case 'shxOcCopy': case 'shxOcPick': case 'shxOcTick': case 'shxOcEvery': return ocAction(name, el, h);   // 2.1.19 Copy all my outfits
      case 'shxPart': { sync(h); const P = S.parts.get((h.selected ? h.selected() : '') + ':' + String(el?.dataset?.k || '')), p = P?.list?.[Number(el?.dataset?.i)]; if (p) void copy(h, p.code, say(h, 'sOneOk', {name:p.label || p.name})); return true; }
      default: return false;
    }
  }
  // the Car Editor's Share stands outside the page (ui/careditor.js draws its own window): app.js hands its click here
  function carClick(el, h) {
    const p = el?.closest?.('[data-shx-paste]');
    if (p) { open(h, '', p); return true; }
    const b = el?.closest?.('[data-shx-car]');
    if (!b) return false;
    void shareCar(h, b.getAttribute('data-shx-id') || '', b.getAttribute('data-shx-car') || '', b);
    return true;
  }
  // typing changes no markup: only the Check button's state (the box keeps its focus and caret)
  function input(el, h) {
    if (el?.id === 'shx-name' && S.sh?.worn) {      // 2.2.0 the name in our code: the code in the box follows, the field keeps its caret
      S.sh.name = String(el.value || '').slice(0, 32); S.sh.code = wornCode(S.sh);
      const c = h.find('#shx-code'); if (c) { c.value = S.sh.code; c.textContent = S.sh.code; }
      return true;
    }
    const base = /^shx-base-(\d+)$/.exec(el?.id || '');
    if (base) { setBase(h, Number(base[1]), Number(el.value)); return true; }   // 2026-12-27 a modkit car's look: another car
    if (el?.id !== 'shx-text') return false;
    S.text = String(el.value || '').slice(0, MAX_TEXT);
    const b = h.find('#shx-read');
    if (b) b.disabled = S.reading || !S.text.trim();
    return true;
  }
  function key(event, h) {
    if (!S.win) return false;
    if (event?.key === 'Escape') { event.preventDefault?.(); close(h); return true; }
    if (event?.key === 'Enter' && (event.ctrlKey || event.metaKey) && event.target?.id === 'shx-text') { event.preventDefault?.(); void read(h); return true; }
    return false;
  }
  // Ctrl+V anywhere on the edit page with no text field in use, or in the window's own box: the window, with the text read.
  // A picture, a text field of the page, another window open: not here (Share codes' own paste still reads a picture's QR code)
  const field = t => !!t && (/^(INPUT|TEXTAREA|SELECT)$/.test(String(t.tagName || '')) || !!t.isContentEditable);
  function pasted(event, h) {
    if (event?.type !== 'paste' || !h.here?.()) return false;
    const t = event.target, cd = event.clipboardData, mine = t?.id === 'shx-text' || (S.win === 'paste' && !field(t));   // the window's box, or the window open
    const txt = String(cd?.getData?.('text/plain') || cd?.getData?.('text') || '');
    if (!mine && (field(t) || S.win || h.find('[aria-modal="true"]'))) return false;
    if (!mine && !LOOKS.test(txt) && !window.XOCodes?.any(txt)) return false;
    if (!txt.trim()) return false;
    event.preventDefault?.();
    S.text = txt.slice(0, MAX_TEXT);
    if (!S.win) open(h, '', null); else h.render();
    if (txt.length > MAX_TEXT) { S.err = 'share_too_long'; S.res = null; h.render(); return true; }
    void read(h);
    return true;
  }
  function html(h) {
    if (!S.win) return '';
    if (h.here && !h.here()) { S.win = ''; S.sh = null; return ''; }   // another screen: the window goes (as Share codes' does)
    sync(h);
    if (!S.win) return '';
    return S.win === 'share' ? shareWin(h) : pasteWin(h);
  }
  function reset() { Object.assign(S, {win:'', text:'', reading:false, res:null, err:'', clip:'', busy:-1, sh:null, back:''}); S.run++; S.msgs.clear(); S.made.clear(); S.parts.clear(); S.oc.clear(); }
  window.ShareHub = Object.freeze({bar, html, opened, action, carClick, input, key, pasted, reset, lookBar, carBtn, piece, pieces, post, carParts, outfitsBar, outfitsText, text, words, wearShare, studioOf, take:(h, text)=>open(h, text), why:(h, code)=>errText(h, code), _state:S});
})();
