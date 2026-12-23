'use strict';
// 2026-12-11 Community cars (the owner: "we need community made cars, since i'll be bringing them in with codes and we can
// add them ... we build the tab for now for it"): the second tab of Vehicles. Every car here is a share code with a name,
// a note and, when there is one, a photo (engine/rims/shared_builds.json; tools/add_community.py adds one). A click opens
// the car's own card on the spot (ui/popcard.js): the whole photo, what is fitted, what does not come along, Add, Share code.
// The same card opens for a car code somebody pastes, and "Paste a code" itself is a card too: one place for outfit codes
// and car codes, from Outfits and from here. Formats: Save Garage's own (by NotHGM, GPL-3.0), so codes work in both tools.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
//
// Nothing here writes a save: a car goes into the phone list basket through app.js's own rules (h.addCar) and up with
// Prepare changes. All text from a code, the engine or the list goes through esc().
(() => {
  const MAX_TEXT = 32000;
  const S = {};
  function reset() { Object.assign(S, {list:null, q:'', cls:'', mode:'', id:'', text:'', reading:null, err:'', read:null, run:null, msg:null, shown:'', order:[], forSave:null, pop:'', at:''}); }
  reset();

  const items = () => S.list?.items || [];
  const named = r => String(r?.game || r?.name || r?.id || '');
  // a car of the list, or the one somebody just pasted
  const find = id => id === 'code' ? (S.read ? {id:'code', name:named(S.read) || '?', note:'', trial:true, pic:null, code:S.read.code, read:S.read, problem:null} : null) : items().find(x=>x.id === id) || null;
  const clsOf = v => v.read?.class ? String(v.read.class) : '';

  async function load(h, again = false) {
    if (S.list && !again) return;
    S.list = {loading:true};
    await null;   // asked while the page draws: the answer is drawn after that
    try {
      const r = await h.ask('share_picks', {});
      const list = (Array.isArray(r?.picks) ? r.picks : []).filter(p=>p && typeof p === 'object' && p.kind === 'vehicle' && /^[a-z0-9_]{1,64}$/.test(String(p.id || '')));
      S.list = {items:list.map(p=>({id:String(p.id), name:String(p.name || named(p.read) || '?'), note:typeof p.note === 'string' ? p.note : '', trial:p.trial !== false, pic:h.okStem(p.pic) ? p.pic : null, code:typeof p.code === 'string' ? p.code : '', read:p.read?.kind === 'vehicle' ? p.read : null, problem:p.problem ? String(p.problem) : null}))};
    } catch (e) { S.list = {error:h.codeError(String(e?.code || 'request_failed'))}; }
    h.render();
  }

  // ---- the tab -------------------------------------------------------------------------------------------------------------
  function card(h, v) {
    const r = v.read, added = !!r?.pick && h.carIn(r.pick), cls = clsOf(v);
    const sub = [named(r) !== v.name ? named(r) : '', cls ? h.clsWord(cls) : ''].filter(Boolean).join(' · ');
    return `<li class="bx-card cc-card${added ? ' on' : ''}${S.pop === v.id ? ' pop' : ''}" id="cc-c-${h.esc(v.id)}"><button type="button" class="bx-hit" id="cc-h-${h.esc(v.id)}" data-action="ccOpen" data-id="${h.esc(v.id)}" aria-haspopup="dialog" aria-label="${h.esc([v.name, sub, added ? h.t('ozAdded') : ''].filter(Boolean).join(', '))}"></button><span class="bx-pic">${h.picBox('share', {pic:v.pic, credit:'own', cls, card:true})}</span>${added ? `<span class="bx-mark ok">${h.icon('check')}</span>` : ''}<b class="bx-name">${h.esc(v.name)}</b><small class="bx-note">${h.esc(sub)}</small></li>`;
  }
  function listPart(h) {
    const L = S.list;
    if (!L || L.loading) return `<div role="status">${h.skeleton(2)}</div>`;
    if (L.error) return `<p class="inline-error cat-state" role="alert">${h.esc(L.error)} <button type="button" class="oz-btn" data-action="ccRetry"><span>${h.esc(h.t('shcRetry'))}</span></button></p>`;
    const q = S.q.trim(), list = L.items.filter(v=>(!S.cls || clsOf(v) === S.cls) && (!q || h.matches(' ' + h.normText([v.name, named(v.read), clsOf(v) ? h.clsWord(clsOf(v)) : '', v.note].join(' ')) + ' ', q)));
    S.order = list.map(v=>v.id);
    if (!list.length) return `<div class="bx-none">${h.icon(L.items.length ? 'search' : 'car')}<b>${h.esc(h.t(L.items.length ? 'ozNone' : 'ccNone'))}</b><span>${h.esc(h.t(L.items.length ? 'ozNoneSub' : 'ccNoneSub'))}</span></div>`;
    return `<ul class="bx-grid cc-grid">${list.map(v=>card(h, v)).join('')}</ul>`;
  }
  function page(h) {
    if (S.forSave !== h.save()) { S.forSave = h.save(); S.run = null; S.msg = null; }
    if (!S.list) void load(h);
    const kinds = [...new Set(items().map(clsOf).filter(Boolean))], chip = (c, name) => `<button type="button" class="bx-chip${S.cls === c ? ' on' : ''}" data-action="ccClass" data-c="${h.esc(c)}" aria-pressed="${S.cls === c}"><span>${h.esc(name)}</span></button>`;
    const chips = kinds.length > 1 ? chip('', h.t('ccAll')) + kinds.map(c=>chip(c, h.clsWord(c))).join('') : '';
    return `<div class="cc" id="cc-page"><div class="cc-head"><div><h3>${h.icon('sparkle')}${h.esc(h.t('ccName'))}</h3><p>${h.esc(h.t('ccSub'))}</p></div><button type="button" class="oz-paste" id="cc-paste" data-action="ccPaste">${h.icon('plus')}<span>${h.esc(h.t('ozPaste'))}</span></button></div>`
      + `<div class="bx-top cc-top"><div class="bx-search">${h.icon('search')}<input id="cc-q" type="search" placeholder="${h.esc(h.t('ccSearch'))}" aria-label="${h.esc(h.t('ccSearch'))}" autocomplete="off" spellcheck="false" maxlength="60" value="${h.esc(S.q)}"></div>${chips}</div><div id="cc-list">${listPart(h)}</div></div>`;
  }
  const isOpen = () => window.PopCard?.by() === api;
  const repop = h => { if (isOpen()) window.PopCard.draw(h); };
  function redraw(h, id) {
    const v = find(id);
    if (v && h.find('#cc-c-' + id)) h.paint('cc-c-' + id, card(h, v), true);
    else if (h.find('#cc-list')) h.paint('cc-list', listPart(h));   // a pasted code has no card here, but the same car may stand in the list
    repop(h);
  }

  // ---- the cards that pop out ----------------------------------------------------------------------------------------------
  const line = (h, kind, ic, text, role = 'status') => `<p class="oz-state ${kind}" role="${role}">${h.icon(ic)}<span>${h.esc(text)}</span></p>`;
  function carCard(h, v) {
    const r = v.read, off = h.blocked() || S.run ? 'disabled' : '', cls = clsOf(v), mine = v.id !== 'code', at = mine ? S.order.indexOf(v.id) : -1;
    const lost = r?.notCarried && typeof r.notCarried === 'object' ? r.notCarried : {}, plate = String(r?.plate || '').trim(), rows = Number(lost.rows) > 0 ? Math.floor(Number(lost.rows)) : 0;
    const gone = [rows ? h.tv('shcLostRows', {n:rows}) : '', lost.plate ? (plate && !(Number(lost.plateWords) > 0) ? h.tv('shcLostPlate', {plate}) : h.t('shcLostPlateAny')) : '', lost.name ? h.t('shcLostName') : '', lost.preset ? h.t('shcLostPreset') : '', lost.boost ? h.t('shcLostBoost') : ''].filter(Boolean);   // 2026-12-18 boost: engine sharecodes BOOST CRASH
    const sub = r ? [named(r) !== v.name ? named(r) : '', cls ? h.clsWord(cls) : '', Number.isFinite(Number(r.n)) ? h.tv('shcParts', {n:Number(r.n)}) : '', plate && !lost.plate ? h.tv('shcPlate', {plate}) : ''].filter(Boolean).join(' · ') : '';
    const added = !!r?.pick && h.carIn(r.pick), msg = S.msg && S.msg.id === v.id ? line(h, S.msg.kind, S.msg.kind === 'ok' ? 'check' : 'alert', S.msg.text) : '';
    const act = !r ? line(h, 'bad', 'alert', h.codeError(v.problem || 'share_bad_code'), 'alert')
      : !r.pick ? line(h, 'warn', 'alert', h.t('shcWhy_' + String(r.pickWhy || '')) || h.tv('shcWhyOther', {code:String(r.pickWhy || '?')}))
      : added ? `${line(h, 'new', 'check', h.tv('shcCarAdded', {name:v.name, button:h.t('generate')}))}<div class="oz-acts"><button type="button" class="oz-act main done" data-action="ccOut" data-id="${h.esc(v.id)}" ${off}>${h.icon('check')}<span><b>${h.esc(h.t('ozAdded'))}</b><small>${h.esc(h.t('ozUndo'))}</small></span></button></div>`
      : `<div class="oz-acts"><button type="button" class="oz-act main" data-action="ccAdd" data-id="${h.esc(v.id)}" ${off}>${h.icon(S.run ? 'clock' : 'plus')}<span><b>${h.esc(h.t(S.run ? 'shcChecking' : 'shcAddCar'))}</b><small>${h.esc(h.t('ozAddSub'))}</small></span></button></div>`;
    // Save Garage's own verdict on this car, when it refuses what this page still adds (the engine's saveGarage)
    const sg = r?.pick && typeof r.saveGarage?.refused === 'string' ? r.saveGarage.refused.slice(0, 40) : '';
    const share = v.code ? `<div class="oz-acts small"><button type="button" class="oz-act ghost" data-action="ccShare" data-id="${h.esc(v.id)}">${h.icon('share')}<span><b>${h.esc(h.t('ozShare'))}</b></span></button></div>${S.shown === v.id ? `<div class="oz-made"><label for="cc-code">${h.esc(h.t('ozCode'))}</label><textarea id="cc-code" class="mono" rows="3" readonly spellcheck="false">${h.esc(v.code)}</textarea></div>` : ''}` : '';
    return {id:v.id, label:v.name, cls:'cc-pop', pic:`<div class="cc-full">${h.picBox('share', {pic:v.pic, credit:'own', cls}, '', '', true)}</div>`, prev:at > 0 ? S.order[at - 1] : '', next:at >= 0 && at < S.order.length - 1 ? S.order[at + 1] : '',
      body:`<p class="oz-eyebrow">${h.icon('car')}<span>${h.esc(h.t(mine ? 'ccName' : 'ozFromCode'))}</span></p><h3>${h.esc(v.name)}</h3>${sub ? `<p class="oz-sub">${h.esc(sub)}</p>` : ''}${v.trial ? `<div class="oz-tags">${h.trialTag('shared')}</div>` : ''}${v.note ? `<p class="oz-note">${h.esc(v.note)}</p>` : ''}${act}${msg}${share}`
        + (!r ? '' : gone.length ? `<div class="cc-lost"><b>${h.esc(h.t('shcLostTitle'))}</b><ul>${gone.map(x=>`<li>${h.esc(x)}</li>`).join('')}</ul></div>` : `<p class="cc-all">${h.icon('check')}<span>${h.esc(h.t('ozAllParts'))}</span></p>`)
        + (sg ? `<ul class="oz-lines"><li class="info">${h.icon('info')}<span>${h.esc(h.t('shcSg_' + sg) || h.tv('shcSgOther', {code:sg}))}</span></li></ul>` : '')};
  }
  function pasteCard(h) {
    return {id:'paste', label:h.t('ozPaste'), cls:'cc-pop cc-paste', pic:'', prev:'', next:'',
      body:`<p class="oz-eyebrow">${h.icon('share')}<span>${h.esc(h.t('shcName'))}</span></p><h3>${h.esc(h.t('ozPaste'))}</h3><p class="oz-note">${h.esc(h.t('ozPasteSub'))}</p><label class="cc-label" for="cc-text">${h.esc(h.t('shcPasteLabel'))}</label><textarea id="cc-text" class="cc-text mono" rows="5" maxlength="${MAX_TEXT}" spellcheck="false" autocomplete="off" placeholder="SG1-… / SGV1-…">${h.esc(S.text)}</textarea>`
        + `${S.err ? line(h, 'bad', 'alert', S.err, 'alert') : ''}<div class="oz-acts"><button type="button" class="oz-act main" id="cc-read" data-action="ccRead" ${S.reading || !S.text.trim() ? 'disabled' : ''}>${h.icon(S.reading ? 'clock' : 'search')}<span><b>${h.esc(h.t(S.reading ? 'shcReading' : 'ozPasteShow'))}</b><small>${h.esc(h.t('ozPasteSafe'))}</small></span></button></div>`};
  }
  function pop(h) {
    if (S.mode === 'paste') return pasteCard(h);
    const v = S.id ? find(S.id) : null;
    return v ? carCard(h, v) : null;
  }
  const go = id => { S.mode = 'car'; S.id = id; S.msg = null; S.shown = ''; };
  const closed = () => { S.mode = ''; S.id = ''; S.msg = null; S.shown = ''; S.err = ''; S.reading = null; S.text = ''; S.read = null; S.at = ''; };
  // at: the place of the wardrobe an outfit code is meant for (ui/outfits.js), or ''
  function openPaste(h, el, at = '') { closed(); S.mode = 'paste'; S.at = at; window.PopCard?.open(api, h, el); document.getElementById('cc-text')?.focus?.(); }

  // ---- work ----------------------------------------------------------------------------------------------------------------
  const PIECE = /^\s*0x[0-9a-f]{8}\s*$/i;   // the number of one piece of clothing: the Outfit editor puts it on (Outfits, Create)
  async function read(h) {
    const text = S.text;
    if (!text.trim() || S.reading) return;
    if (PIECE.test(text) && h.canMake()) { window.PopCard?.close(h); h.openPiece(text.trim()); return; }
    const run = S.reading = {}; S.err = ''; repop(h);
    let r = null, err = '';
    try { r = await h.ask('share_read', {text}); } catch (e) { err = h.codeError(String(e?.code || 'request_failed')); }
    const still = () => S.reading === run && isOpen();
    if (!still()) return;   // closed meanwhile, or another code was read
    if (r?.kind === 'outfit') { if (await h.openOutfit(r, S.at, still)) return; if (!still()) return; err = h.t('ozNoOutfits'); }
    S.reading = null;
    if (r?.kind === 'vehicle') { S.read = r; go('code'); window.PopCard.draw(h); document.getElementById('pop-card')?.focus?.({preventScroll:true}); return; }
    S.err = err || h.codeError('share_bad_code'); repop(h);
  }
  // into the phone list basket, the way a saved look gets there (app.js shareAddCar)
  async function add(h, v) {
    const r = v?.read;
    if (!r?.pick || S.run) return;
    const run = S.run = {}, save = h.save(); S.msg = null; repop(h);
    try { await h.loadCars(); } catch { /* its reason shows below */ }
    if (S.run !== run) return;
    S.run = null;
    const why = h.save() !== save ? 'wait' : h.addCar(r.pick);
    if (why) S.msg = {id:v.id, kind:why === 'already' ? 'ok' : 'bad', text:why === 'wait' ? h.t('shcWait') : h.t('shcCarWhy_' + why) || h.tv('shcWhyOther', {code:why})};
    else { S.pop = v.id; h.done(); }
    redraw(h, v.id); S.pop = '';
  }
  async function share(h, v) {
    S.shown = v.id; repop(h);
    try { await h.copy(v.code); h.toast(h.t('shcCopied')); } catch { h.toast(h.t('shcCopyFail'), 'error'); }
  }

  function action(name, el, h) {
    if (!name || !/^cc[A-Z]/.test(name)) return false;
    const v = find(String(el.dataset.id || ''));
    switch (name) {
      case 'ccPaste': openPaste(h, el); return true;
      case 'ccRead': void read(h); return true;
      case 'ccRetry': void load(h, true); h.render(); return true;
      case 'ccClass': S.cls = String(el.dataset.c || ''); h.paint('cc-page', page(h), true); return true;
      case 'ccOpen': if (v) { go(v.id); window.PopCard?.open(api, h, el); } return true;
      case 'ccAdd': if (v && !h.blocked()) void add(h, v); return true;
      case 'ccOut': if (v?.read?.pick && !h.blocked()) { h.carOut(v.read.pick); S.msg = null; h.done(); redraw(h, v.id); } return true;
      case 'ccShare': if (v?.code) void share(h, v); return true;
      default: return false;
    }
  }
  // typing draws the list (or the button) only: the boxes are never drawn again under the cursor
  function input(el, h) {
    if (el?.id === 'cc-q') { S.q = String(el.value || '').slice(0, 60); h.paint('cc-list', listPart(h)); return true; }
    if (el?.id === 'cc-text') { S.text = String(el.value || '').slice(0, MAX_TEXT); const b = h.find('#cc-read'); if (b) b.disabled = !!S.reading || !S.text.trim(); return true; }
    return false;
  }
  const count = () => items().length;
  const api = Object.freeze({page, action, input, reset, pop, go, closed, count, openPaste, load, _state:S});
  window.CommunityCars = api;
})();
