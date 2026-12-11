'use strict';
// 2026-12-11 Share codes (Trial; the owner, with three Save Garage codes and their pictures: "add it", then "we cant add
// code format codes like him? someone can share with others in our tool?"). Save Garage's own formats: SG1 for outfits,
// SGV1 for vehicles (Save Garage by NotHGM, GPL-3.0), so users of both tools can swap codes.
//
// Three parts in the "New features · Trial" group: Paste a code (POST /api/share_read), Ready builds (POST /api/share_picks,
// pictures /pic/share/<stem>.webp through the page's picBox) and Make a code (POST /api/share_outfit_code and
// /api/share_car_code for the open save). Nothing here writes a save: a car goes into the phone list basket the way a saved
// car look does (host.addCar: Car Studio's look 'x' and the phone basket, so Prepare sends '<id>|x=<parts>'); an outfit
// goes into the Outfit editor's basket only after the Outfit editor's own check (POST /api/outfit_editor_check, then
// host.oeSet, the editor's own setter). Everything from the engine or from a pasted text is shown through esc().
//
// app.js hands in a host object (shareHost there) and calls zone(h, where), action(name, el, h) and input(el, h).
// No timers, no network of its own, no pictures but the page's picBox.
(() => {
  const MAX_TEXT = 32000, WHO_KEY = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/;
  const GENERIC = 'cbe62f7c';   // the game's own "Outfit" name (the Outfit editor's generic), used when its answer gives none
  const S = {open:false, tab:'paste', text:'', reading:false, read:null, err:null, msgs:new Map(), busy:'', run:null, picks:null, who:0, made:new Map(), forSave:null};
  // an Add that waits (for the car list, for the Outfit editor's check) is one run. A save change ends it; Clear text and a
  // new Read end the Add of the pasted code. What comes back after that adds nothing, says nothing and leaves a newer Add's
  // button alone (second review 2026-12-11)
  const endRun = () => { S.busy = ''; S.run = null; };

  // ---- words ------------------------------------------------------------------------------------------------------------
  // an engine refusal as one short sentence (its code under it); a code the page has no words for still says it failed
  function errOf(h, e) {
    const code = String(e?.code || 'request_failed').slice(0, 60);
    const own = h.t('shcErr_' + code);
    return {text:typeof own === 'string' && own ? own : h.tv('shcErrOther', {code}), code};
  }
  const errHtml = (h, x) => `<p class="oe-check bad shc-err" role="alert">${h.icon('alert')}<span>${h.esc(x.text)}${x.code ? ` <small class="mono shc-code-id">${h.esc(x.code)}</small>` : ''}</span></p>`;
  const msgHtml = (h, key) => { const m = S.msgs.get(key); return m ? `<p class="oe-check ${m.kind} shc-msg" role="status">${h.icon(m.kind === 'ok' ? 'check' : 'alert')}<span>${h.esc(m.text)}</span></p>` : ''; };
  const trial = h => `<span class="tag trial">${h.esc(h.t('trialTag'))}</span>`;
  const whoName = (h, n) => h.who[n === 1 ? 1 : 0];

  // ---- result cards -----------------------------------------------------------------------------------------------------
  // tag: the card's own Trial tag (a ready build that carries the tag in its head passes false)
  function carCard(h, r, key, first = '', tag = true) {
    const lost = r.notCarried && typeof r.notCarried === 'object' ? r.notCarried : {};
    const rows = Number(lost.rows) > 0 ? Math.floor(Number(lost.rows)) : 0;
    // its own plate: by its text when the code carries one; a fixed plate (a plate part among the parts) has no text here
    const plate = String(r.plate || '').trim();
    const lines = [rows ? h.tv('shcLostRows', {n:rows}) : '', lost.plate ? (plate && !(Number(lost.plateWords) > 0) ? h.tv('shcLostPlate', {plate}) : h.t('shcLostPlateAny')) : '', lost.name ? h.t('shcLostName') : '', lost.preset ? h.t('shcLostPreset') : ''].filter(Boolean);
    const sub = [r.class ? h.clsWord(String(r.class)) : '', Number.isFinite(Number(r.n)) ? h.tv('shcParts', {n:Number(r.n)}) : '', r.plate && !lost.plate ? h.tv('shcPlate', {plate:String(r.plate).trim()}) : ''].filter(Boolean).join(' · ');
    const lostHtml = lines.length ? `<div class="shc-lost"><b>${h.esc(h.t('shcLostTitle'))}</b><ul>${lines.map(l=>`<li>${h.esc(l)}</li>`).join('')}</ul></div>` : `<p class="muted small shc-lost-none">${h.esc(h.t('shcLostNone'))}</p>`;
    const busy = S.busy === key, pick = typeof r.pick === 'string' && r.pick ? r.pick : '';
    // Save Garage's own verdict on this car (the engine's saveGarage; nothing when it is not known). A car it refuses and
    // this page still adds (a part of another car, a tracker or a foreign item under the car) says so above the button
    const sg = pick && r.saveGarage && typeof r.saveGarage === 'object' && typeof r.saveGarage.refused === 'string' ? r.saveGarage.refused.slice(0, 40) : '';
    const sgHtml = sg ? `<p class="oe-check warn shc-sg">${h.icon('alert')}<span>${h.esc(h.t('shcSg_' + sg) || h.tv('shcSgOther', {code:sg}))}</span></p>` : '';
    const act = pick ? h.button(busy ? h.t('shcChecking') : h.t('shcAddCar'), 'shcAddCar', 'primary small-btn', busy || h.blocked(), `data-key="${h.esc(key)}"`)
      : `<p class="oe-check warn shc-why">${h.icon('alert')}<span>${h.esc(h.t('shcWhy_' + String(r.pickWhy || '')) || h.tv('shcWhyOther', {code:String(r.pickWhy || '?')}))}</span></p>`;
    return `<article class="shc-res shc-car" data-kind="vehicle"><div class="shc-res-head"><span class="shc-res-ico" aria-hidden="true">${h.icon('car')}</span><div class="shc-res-t"><b>${h.esc(r.game || r.name || r.id || '?')}</b><small>${h.esc(sub)}</small></div>${tag ? trial(h) : ''}</div>`
      + `${lostHtml}${sgHtml}<div class="shc-acts">${first}${act}</div>${msgHtml(h, key)}</article>`;
  }
  function outfitCard(h, r, key, first = '', tag = true) {
    const n = r.nth === 1 || r.who === 'jason' ? 1 : 0, kits = Array.isArray(r.kits) ? r.kits : [];
    const unknown = Number(r.unknown) > 0 ? Math.floor(Number(r.unknown)) : 0, busy = S.busy === key;
    const pieces = kits.map(k=>`<li class="shc-piece${k.known ? '' : ' unknown'}"><span>${h.esc(k.name || h.tv('shcPieceUnknown', {id:String(k.item || '?')}))}</span>${k.known ? '' : `<span class="tag warn">${h.esc(h.t('shcNoList'))}</span>`}</li>`).join('');
    const name = r.labelName || h.t('shcOutfit');
    return `<article class="shc-res shc-outfit ${n ? 'who-j' : 'who-l'}" data-kind="outfit"><div class="shc-res-head"><span class="shc-res-ico" aria-hidden="true">${h.icon('hanger')}</span><div class="shc-res-t"><b>${h.esc(name)}</b><small>${h.esc(h.tv('shcOutfitOf', {who:whoName(h, n)}) + ' · ' + h.tv('shcPieces', {n:kits.length}))}</small></div>${tag ? trial(h) : ''}</div>`
      + `<ul class="shc-pieces">${pieces}</ul>${unknown ? `<p class="oe-check warn">${h.icon('alert')}<span>${h.esc(h.tv('shcUnknown', {n:unknown}))}</span></p>` : ''}${Number(r.flag) ? `<p class="muted small">${h.esc(h.t('shcFlag'))}</p>` : ''}`
      + `<div class="shc-acts">${first}${h.button(busy ? h.t('shcChecking') : h.t('shcAddOutfit'), 'shcAddOutfit', 'primary small-btn', busy || h.blocked() || !r.target, `data-key="${h.esc(key)}"`)}</div>${msgHtml(h, key)}</article>`;
  }

  // ---- the three parts --------------------------------------------------------------------------------------------------
  function pastePart(h) {
    const r = S.read;
    const box = `<label class="shc-label" for="shc-text">${h.esc(h.t('shcPasteLabel'))}</label><textarea id="shc-text" class="text-input shc-text" rows="4" maxlength="${MAX_TEXT}" spellcheck="false" autocomplete="off" placeholder="SG1-… / SGV1-…">${h.esc(S.text)}</textarea>`
      + `<div class="shc-acts">${h.button(S.reading ? h.t('shcReading') : h.t('shcRead'), 'shcRead', 'primary small-btn', S.reading || !S.text.trim())}${S.text || r || S.err ? h.button(h.t('shcClearText'), 'shcClearText', 'ghost small-btn') : ''}</div>`
      + `<p class="muted small shc-safe">${h.esc(h.tv('shcSafe', {button:h.t('generate')}))}</p>`;
    const res = S.err ? errHtml(h, S.err) : r?.kind === 'vehicle' ? carCard(h, r, 'paste') : r?.kind === 'outfit' ? outfitCard(h, r, 'paste') : '';
    return `<div class="shc-paste">${box}${res}</div>`;
  }
  function readyPart(h) {
    const P = S.picks;
    if (!P || P.loading) return `<div class="shc-ready" role="status">${h.skeleton(2)}<span class="muted small">${h.esc(h.t('shcLoading'))}</span></div>`;
    if (P.error) return `<div class="shc-ready">${errHtml(h, P.error)}${h.button(h.t('shcRetry'), 'shcPicksRetry', 'row-btn')}</div>`;
    const list = P.list;
    if (!list.length) return `<div class="shc-ready"><p class="muted small">${h.esc(h.t('shcNone'))}</p></div>`;
    const card = (p, i) => {
      const key = 'pick:' + i, r = p.read && typeof p.read === 'object' && (p.read.kind === 'vehicle' || p.read.kind === 'outfit') ? p.read : null;
      const pic = `<div class="shc-pick-pic">${h.picBox('share', {pic:p.pic, credit:'own', cls:r?.class})}</div>`;
      // one Trial tag per build: in its head, or (a build the data marks as tested) on the code's own card, as on a pasted code
      const tested = p.trial === false;
      const head = `<div class="shc-pick-t"><b>${h.esc(p.name || r?.game || '?')}</b>${tested ? '' : trial(h)}</div>${p.note ? `<p class="small shc-note">${h.esc(p.note)}</p>` : ''}`;
      const copy = typeof p.code === 'string' && p.code ? h.button(h.t('shcCopy'), 'shcCopyPick', 'ghost small-btn', false, `data-i="${i}"`) : '';
      const body = r?.kind === 'vehicle' ? carCard(h, r, key, copy, tested) : r ? outfitCard(h, r, key, copy, tested) : `${p.problem ? errHtml(h, errOf(h, {code:p.problem})) : ''}<div class="shc-acts">${copy}</div>`;
      return `<div class="shc-pick">${pic}${head}${body}</div>`;
    };
    return `<div class="shc-ready"><p class="muted small">${h.esc(h.t('shcReadyIntro'))}</p><div class="shc-picks">${list.map(card).join('')}</div></div>`;
  }
  function madeBox(h, key) {
    const m = S.made.get(key);
    if (!m) return '';
    if (m.busy) return `<p class="muted small" role="status">${h.esc(h.t('shcChecking'))}</p>`;
    if (m.error) return errHtml(h, m.error);
    return `<div class="shc-made"><label class="shc-label" for="shc-code-${m.id}">${h.esc(h.t('shcCodeLabel'))}</label><textarea id="shc-code-${m.id}" class="text-input mono shc-code" rows="2" readonly spellcheck="false">${h.esc(m.code)}</textarea>${h.button(h.t('shcCopy'), 'shcCopyMade', 'ghost small-btn', false, `data-key="${h.esc(key)}"`)}</div>`;
  }
  function makePart(h) {
    const n = S.who, who = whoName(h, n), a = h.oeState(), C = h.carsState();
    const seg = `<div class="segmented shc-who" role="group" aria-label="${h.esc(h.t('whoLabel'))}">${[0, 1].map(w=>`<button type="button" class="seg ${w === n ? 'on' : ''}" data-action="shcWho" data-who="${w}" aria-pressed="${w === n}">${h.esc(whoName(h, w))}</button>`).join('')}</div>`;
    let outfits;
    if (!a || a.for !== h.selected() || a.loading) outfits = h.skeleton(2);
    else if (a.error || !a.data) outfits = errHtml(h, {text:h.tv('shcOeRead', {who}), code:''});
    else {
      const c = (a.data.characters || [])[n];
      const slots = !c || c.problem ? null : (c.slots || []).map((s, k)=>({s, pos:k + 1})).filter(x=>HEX8.test(String(x.s.slot)) && (x.s.kits || []).length);
      outfits = !slots ? errHtml(h, {text:h.tv('shcOeRead', {who}), code:''}) : !slots.length ? `<p class="muted small">${h.esc(h.tv('shcNoOutfits', {who}))}</p>`
        : `<ul class="shc-list">${slots.map(({s, pos})=>{ const key = `o${n}:${s.slot}`;
          return `<li class="shc-row"><span class="shc-row-t"><b>${h.esc(h.tv('shcPlace', {n:pos}))} · ${h.esc(s.labelName || h.t('shcOutfit'))}</b><small>${h.esc(h.tv('shcPieces', {n:s.kits.length}))}</small></span>${h.button(h.t('shcCopy'), 'shcMakeOutfit', 'ghost small-btn', !!S.made.get(key)?.busy, `data-who="${n}" data-slot="${s.slot}"`)}${madeBox(h, key)}</li>`; }).join('')}</ul>`;
    }
    let cars;
    if (C.loading || (!C.data && !C.error)) cars = h.skeleton(2);
    else if (C.error || !C.data) cars = errHtml(h, errOf(h, {code:C.error || 'request_failed'}));
    else {
      const mine = (h.cars() || []).filter(c=>HEX8.test(String(c.k || '')));
      cars = !mine.length ? `<p class="muted small">${h.esc(h.t('shcNoCars'))}</p>`
        : `<ul class="shc-list">${mine.map(c=>{ const key = 'c' + c.k;
          return `<li class="shc-row"><span class="shc-row-t"><b>${h.esc(c.name || c.id || '?')}</b><small>${h.esc(String(c.plate || '').trim() || '—')}</small></span>${h.button(h.t('shcCopy'), 'shcMakeCar', 'ghost small-btn', !!S.made.get(key)?.busy, `data-k="${c.k}"`)}${madeBox(h, key)}</li>`; }).join('')}</ul><p class="muted small">${h.esc(h.t('shcCarDrop'))}</p>`;
    }
    return `<div class="shc-make"><p class="muted small">${h.esc(h.t('shcMakeIntro'))}</p><p class="muted small">${h.esc(h.t('shcMakeNow'))}</p>`
      + `<section class="shc-sec"><h5>${h.icon('hanger')}${h.esc(h.t('shcOutfits'))} ${trial(h)}</h5>${seg}${outfits}</section>`
      + `<section class="shc-sec"><h5>${h.icon('car')}${h.esc(h.t('shcCars'))} ${trial(h)}</h5>${cars}</section></div>`;
  }

  // ---- the group entry --------------------------------------------------------------------------------------------------
  // where: 'vehicles' or 'clothing'. In Clothing it follows the Outfit studio's card, under that group's own title.
  function zone(h, where) {
    if (S.forSave !== h.selected()) { S.forSave = h.selected(); S.msgs.clear(); S.made.clear(); endRun(); }
    const joined = where === 'clothing' && !!window.OutfitStudio;
    const title = joined ? '' : `<h3 class="veh-h">${h.icon('sparkle')}<span>${h.esc(h.t('shcZoneTitle'))}</span><small>${h.esc(h.t('shcZoneNote'))}</small></h3>`;
    const card = `<div class="shc-card"><span class="shc-art" aria-hidden="true">${h.icon('swap')}</span><div class="shc-card-t"><b>${h.esc(h.t('shcName'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></b><small>${h.esc(h.t('shcSub'))}</small></div>${S.open ? h.button(h.t('shcClose'), 'shcClose', 'ghost small-btn') : h.button(h.t('shcOpen'), 'shcOpen', 'primary small-btn shc-open')}</div>`;
    let body = '';
    if (S.open) {
      if (S.tab === 'ready' && !S.picks) void loadPicks(h);
      if (S.tab === 'make') later(()=>{ void h.oeLoad(); void h.loadCars(); });
      const tabs = [['paste', 'shcTabPaste'], ['ready', 'shcTabReady'], ['make', 'shcTabMake']];
      body = `<div class="shc-body"><div class="shc-tabs" role="tablist" aria-label="${h.esc(h.t('shcName'))}">${tabs.map(([k, w])=>`<button type="button" role="tab" class="car-chip shc-tab${S.tab === k ? ' on' : ''}" data-action="shcTab" data-tab="${k}" aria-selected="${S.tab === k}">${h.esc(h.t(w))}</button>`).join('')}</div>`
        + `<div class="shc-pane" role="tabpanel">${S.tab === 'ready' ? readyPart(h) : S.tab === 'make' ? makePart(h) : pastePart(h)}</div></div>`;
    }
    return `<section class="veh-more shc-zone${joined ? ' joined' : ''}" id="shc-zone">${title}${card}${body}</section>`;
  }

  // ---- work -------------------------------------------------------------------------------------------------------------
  const later = fn => { Promise.resolve().then(fn); };   // asked while the page draws: it runs after that draw
  const demo = () => window.SaveDemoShare;
  async function loadPicks(h) {
    S.picks = {loading:true};
    await null;
    try {
      const r = h.MOCK ? demo().picks() : await h.request('share_picks', {});
      S.picks = {list:(Array.isArray(r?.picks) ? r.picks : []).filter(p=>p && typeof p === 'object')};
    } catch (e) { S.picks = {error:errOf(h, e)}; }
    h.render();
  }
  async function read(h) {
    const text = S.text;
    if (!text.trim() || S.reading) return;
    if (S.busy === 'paste') endRun();   // an Add of the code that stood here is still waiting: it ends with that code
    S.reading = true; S.err = null; S.read = null; S.msgs.delete('paste'); h.render();
    try {
      const r = h.MOCK ? demo().read(text) : await h.request('share_read', {text});
      if (r?.kind === 'vehicle' || r?.kind === 'outfit') S.read = r; else S.err = errOf(h, {code:'share_bad_code'});
    } catch (e) { S.err = errOf(h, e); }
    S.reading = false; h.render();
  }
  // a car: into the phone list basket, the way a saved look gets there (app.js shareAddCar)
  async function addCar(h, key, r) {
    if (!r?.pick || S.busy) return;
    const run = S.run = {}; S.busy = key; S.msgs.delete(key); h.render();
    const sel = h.selected();   // the save this car goes to: another save picked while its car list loads gets nothing
    try { await h.loadCars(); } catch { /* its error shows as a why below */ }
    if (S.run !== run) return;   // ended while its car list loaded (endRun): it adds nothing and says nothing
    if (h.selected() !== sel) { S.msgs.set(key, {kind:'bad', text:h.t('shcWait')}); endRun(); h.render(); return; }
    const why = h.addCar(r.pick);
    S.msgs.set(key, why ? {kind:why === 'already' ? 'ok' : 'bad', text:h.t('shcCarWhy_' + why) || h.tv('shcWhyOther', {code:why})} : {kind:'ok', text:h.tv('shcCarAdded', {name:r.game || r.name || r.id, button:h.t('generate')})});
    endRun(); h.render();
  }
  // an outfit: a free outfit place of that character, the Outfit editor's own check, then its own basket (host.oeSet)
  function names(r, text) {
    const m = new Map((r.kits || []).filter(k=>k && k.name).map(k=>[String(k.item), String(k.name)]));
    return String(text).replace(/\b([0-9a-f]{8})\b/g, (x, id)=>m.has(id) ? `${m.get(id)} (${id})` : x);
  }
  async function addOutfit(h, key, r) {
    if (!r?.target || S.busy) return;
    const n = r.nth === 1 || r.who === 'jason' ? 1 : 0, who = WHO_KEY[n], name = whoName(h, n);
    const bad = text => { S.msgs.set(key, {kind:'bad', text}); endRun(); h.render(); };
    const kits = Array.isArray(r.target.kits) ? r.target.kits.map(k=>Array.isArray(k) ? [String(k[0]), String(k[1])] : []) : [];
    const given = String(r.target.label || '');
    if (!kits.length || !kits.every(k=>HEX8.test(k[0]) && HEX8.test(k[1])) || !HEX8.test(given)) return bad(h.tv('shcErrOther', {code:'share_bad_code'}));
    const run = S.run = {}; S.busy = key; S.msgs.delete(key); h.render();
    const sel = h.selected();   // the save this outfit goes to: another save picked while waiting gets nothing
    await h.oeLoad();
    if (S.run !== run) return;   // ended while the Outfit editor's list loaded (endRun): no check is asked for
    const a = h.oeState();
    if (!a || a.loading || a.for !== sel || h.selected() !== sel) return bad(h.t('shcWait'));
    const c = a.data?.characters?.[n];
    if (a.error || !c || c.problem) return bad(h.tv('shcOeRead', {who:name}));
    // the outfit's name: a code carries the name of the sharer's own outfit place. The Outfit editor's check refuses a name
    // this save does not use (bad_label), so such an outfit gets the game's own "Outfit" name, as Save Garage's fit does
    // (engine/sgx/outfitshare.py fit); the pieces and their states stay as they are, and the message says so
    const generic = HEX8.test(String(a.data?.generic || '')) ? String(a.data.generic) : GENERIC;
    const label = given === generic || (Array.isArray(c.labels) && c.labels.some(l=>l && l.hash === given)) ? given : generic;
    // that name as the Outfit editor on this page shows it (app.js oeLabelName), so the message and the editor's card agree
    const gname = String((Array.isArray(c.labels) && c.labels.find(l=>l && l.hash === generic)?.name) || 'Outfit');
    const same = x => x && x.label === label && x.kits.length === kits.length && x.kits.every((k, i)=>k[0] === kits[i][0] && k[1] === kits[i][1]);
    if ([...h.oedit[n].values()].some(same)) { S.msgs.set(key, {kind:'ok', text:h.t('shcOeSame')}); endRun(); h.render(); return; }
    const worn = c.current?.slot, list = c.slots || [];
    const k = list.findIndex(s=>s.slot !== worn && s.listed !== false && HEX8.test(String(s.slot)) && !h.oedit[n].has(s.slot) && !(s.kits || []).length);
    if (k < 0) return bad(h.tv('shcOeFull', {who:name}));
    const s = list[k], next = {kits, label};
    try {
      const res = h.MOCK ? demo().check(r, s.slot, next) : await h.request('outfit_editor_check', {slot:sel, edit:{[who]:{slots:{[s.slot]:next}}}});
      if (S.run !== run) return;   // ended while its check was open (endRun): nothing is added, nothing is said
      if (h.selected() !== sel || h.oeState() !== a) return bad(h.t('shcWait'));   // the place was free in that save, not in this one
      // a task that started meanwhile has read the changes as they were: an outfit added now would be gone after it, with no word
      if (h.blocked()) return bad(h.t('shcCarWhy_blocked'));
      if (h.oedit[n].has(s.slot)) return bad(h.t('shcOeMoved'));   // the user changed this very place in the Outfit editor meanwhile: that change stays
      const probs = res?.problems?.[who]?.[s.slot];
      if (Array.isArray(probs) && !probs.length) {
        h.oeSet(n, s, next);
        S.msgs.set(key, {kind:'ok', text:h.tv('shcOeAdded', {who:name, n:k + 1, button:h.t('generate')}) + (label !== given ? ' ' + h.tv('shcOeRenamed', {name:gname}) : '')});
      } else S.msgs.set(key, {kind:'bad', text:h.tv('shcOeNo', {why:Array.isArray(probs) ? [...new Set(probs.map(String))].join(', ').replace(/_/g, ' ') : '?'})});
    } catch (e) { if (S.run !== run) return; S.msgs.set(key, {kind:'bad', text:h.tv('shcOeNo', {why:names(r, e?.detail || e?.code || e)})}); }
    endRun(); h.render();
  }
  async function make(h, key, route, body) {
    if (S.made.get(key)?.busy) return;
    S.made.set(key, {busy:true}); h.render();
    const sel = h.selected();   // the save this code is made from
    let m;
    try {
      const r = h.MOCK ? demo()[route === 'share_car_code' ? 'carCode' : 'outfitCode'](body) : await h.request(route, body);
      const code = typeof r?.code === 'string' ? r.code : '';
      m = code ? {code, id:key.replace(/[^a-z0-9]/gi, '')} : {error:errOf(h, {code:'share_unsupported'})};
    } catch (e) { m = {error:errOf(h, e)}; }
    if (h.selected() !== sel) return;   // another save is open now: its card with the same key must not get this save's code
    S.made.set(key, m); h.render();
    if (m.code) await copy(h, m.code);
  }
  async function copy(h, text) {
    try { await h.copy(text); h.toast(h.t('shcCopied')); } catch { h.toast(h.t('shcCopyFail'), 'error'); }
  }

  // ---- events -----------------------------------------------------------------------------------------------------------
  // the read answer a button belongs to: the pasted code, or a ready build ('pick:<n>')
  function readOf(key) { const i = /^pick:(\d+)$/.exec(key); return key === 'paste' ? S.read : i ? S.picks?.list?.[Number(i[1])]?.read || null : null; }
  function action(name, el, h) {
    if (!name || !name.startsWith('shc')) return false;
    switch (name) {
      case 'shcOpen': S.open = true; h.render(); return true;
      case 'shcClose': S.open = false; h.render(); return true;
      case 'shcTab': S.tab = ['paste', 'ready', 'make'].includes(el.dataset.tab) ? el.dataset.tab : 'paste'; h.render(); return true;
      case 'shcRead': void read(h); return true;
      case 'shcClearText': S.text = ''; S.read = null; S.err = null; S.msgs.delete('paste'); if (S.busy === 'paste') endRun(); h.render(); return true;
      case 'shcPicksRetry': S.picks = null; void loadPicks(h); return true;
      case 'shcWho': S.who = Number(el.dataset.who) === 1 ? 1 : 0; h.render(); return true;
      case 'shcAddCar': case 'shcAddOutfit': {
        const key = String(el.dataset.key || ''), r = readOf(key), car = name === 'shcAddCar';
        if (r?.kind === (car ? 'vehicle' : 'outfit')) void (car ? addCar(h, key, r) : addOutfit(h, key, r));
        return true;
      }
      case 'shcCopyPick': { const p = S.picks?.list?.[Number(el.dataset.i)]; if (typeof p?.code === 'string' && p.code) void copy(h, p.code); return true; }
      case 'shcCopyMade': { const m = S.made.get(String(el.dataset.key || '')); if (m?.code) void copy(h, m.code); return true; }
      case 'shcMakeOutfit': {
        const n = Number(el.dataset.who) === 1 ? 1 : 0, slot = String(el.dataset.slot || '');
        if (HEX8.test(slot)) void make(h, `o${n}:${slot}`, 'share_outfit_code', {slot:h.selected(), who:WHO_KEY[n], outfit:slot});
        return true;
      }
      case 'shcMakeCar': { const k = String(el.dataset.k || ''); if (HEX8.test(k)) void make(h, 'c' + k, 'share_car_code', {slot:h.selected(), key:k}); return true; }
      default: return false;
    }
  }
  // typing changes no markup: only the Read button's state (the box keeps its focus and caret)
  function input(el, h) {
    if (el?.id !== 'shc-text') return false;
    S.text = String(el.value || '').slice(0, MAX_TEXT);
    const b = h.find('[data-action="shcRead"]');
    if (b) b.disabled = S.reading || !S.text.trim();
    return true;
  }
  function reset() { S.open = false; S.tab = 'paste'; S.text = ''; S.read = null; S.err = null; S.msgs.clear(); S.made.clear(); endRun(); S.picks = null; }
  window.ShareCodes = Object.freeze({zone, action, input, reset, _state:S});
})();
