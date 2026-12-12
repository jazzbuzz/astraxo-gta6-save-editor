'use strict';
// 2026-12-11 Share codes (Trial; the owner, with three Save Garage codes and their pictures: "add it", then "we cant add
// code format codes like him? someone can share with others in our tool?", then "maybe we have to have its own tab and it
// works properly"). Save Garage's own formats (Save Garage by NotHGM, GPL-3.0), so users of both tools can swap codes: SG1
// and SG2 for outfits, SGV1 and SGV2 for vehicles (the 2s are the short codes of its 1.57.0).
//
// A category of its own (app.js CATS 'share'), page(h), four parts in this order: Paste a code (POST /api/share_read), My
// cars (POST /api/share_car_code), My outfits (POST /api/share_outfit_code) and Ready builds (POST /api/share_picks, pictures
// /pic/share/<stem>.webp through the page's picBox). Its old places, the bottom of Vehicles and of Clothing & Outfits, keep
// one line with a button that opens the tab: zone(h, where). A "Share" button on a car elsewhere on the page (shcShareCar: its
// row in Vehicles, its card in the Garage page) shows that car's code in a small window right there, made and copied as the
// tab's own Copy code does it: dialog(h), drawn by app.js outside the page (2026-12-12; before, it opened this tab). An outfit
// place has its own Share in Outfits, My wardrobe (ui/outfits.js). A code is made from the save as it was opened: a car or
// outfit with a change picked here says on its row and in the message of the copy that the code is without it (waits), and a
// code that some can't add says who (limits).
//
// Nothing here writes a save: a car goes into the phone list basket the way a saved car look does (host.addCar: Car Studio's
// look 'x' and the phone basket, so Prepare sends '<id>|x=<parts>'); an outfit goes into the Outfit editor's basket only
// after the Outfit editor's own check (POST /api/outfit_editor_check, then host.putOutfit: the Outfits page's rules for a
// free place and its Undo, and the editor's own setter). Everything
// from the engine or from a pasted text is shown through esc().
//
// app.js hands in a host object (shareHost there) and calls page(h), zone(h, where), action(name, el, h) and input(el, h), and
// for the small window opened(), dialog(h), key(event, h) and shut(); ui/share-parts.js asks dlgCar(), the car of that window.
// window.ShareParts (ui/share-parts.js: the car parts codes SGP1 to SGP3, files with several outfits or cars) is asked where
// it has a part: its file button, a text or file that is its own, the card of its answer, its button in a car's row. A page
// without that file works the same without them.
// No timers, no network of its own, no pictures but the page's picBox. The clipboard is read only on a click on "Paste".
(() => {
  const MAX_TEXT = 32000, FIRST = 8, WHO_KEY = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/;
  const WORN = 'worn';          // the "outfit place" of what a character has on (engine/sharecodes.py WORN)
  const GENERIC = 'cbe62f7c';   // the game's own "Outfit" name (the Outfit editor's generic), used when its answer gives none
  // dlg: the small window with one car's code, {k, key, name, el, pop} (dialog below), null when none is open
  const S = {text:'', clip:'', reading:false, read:null, err:null, msgs:new Map(), busy:'', run:null, picks:null, all:false, made:new Map(), forSave:null, lang:'', dlg:null};
  // an Add that waits (for the car list, for the Outfit editor's check) is one run. A save change ends it; Clear text and a
  // new Read end the Add of the pasted code. What comes back after that adds nothing, says nothing and leaves a newer Add's
  // button alone (second review 2026-12-11)
  const endRun = () => { S.busy = ''; S.run = null; };
  // another save (or this one read again) is open now: the messages and the codes made from the save before go, and so does
  // the small window with one of those codes
  function sync(h) {
    const now = h.selected() + '|' + (h.rev ? h.rev() : '');
    if (S.forSave !== now) { S.forSave = now; S.msgs.clear(); S.made.clear(); S.all = false; S.dlg = null; endRun(); }
    const lang = h.lang ? h.lang() : '';   // what an Add said is kept as words: another language takes it away
    if (S.lang !== lang) { S.lang = lang; S.msgs.clear(); }
  }

  // ---- words ------------------------------------------------------------------------------------------------------------
  // an engine refusal is kept as its code and put into words when it is drawn (so it follows the page's language): one short
  // sentence with the code under it; a code the page has no words for still says it failed. x.text: words of this page
  const errOf = e => ({code:String(e?.code || 'request_failed').slice(0, 60)});
  function errHtml(h, x) {
    const own = x.text || h.t('shcErr_' + x.code), text = typeof own === 'string' && own ? own : h.tv('shcErrOther', {code:x.code});
    return `<p class="oe-check bad shc-err" role="alert">${h.icon('alert')}<span>${h.esc(text)}${x.code ? ` <small class="mono shc-code-id">${h.esc(x.code)}</small>` : ''}</span></p>`;
  }
  // what an Add said, with the way there: go 'cars' (Vehicles), {who, slot} (that place in Outfits, My wardrobe) or {key} too
  // (the card of that code in Outfits, with the places it can go to)
  function msgHtml(h, key) {
    const m = S.msgs.get(key);
    if (!m) return '';
    const go = m.go === 'cars' ? h.button(h.tv('shcGo', {tab:h.t('tabVehicles')}), 'shcGoCars', 'row-btn shc-go')
      : m.go ? h.button(h.tv('shcGo', {tab:h.t('tabOutfits')}), 'shcGoOutfits', 'row-btn shc-go', false, `data-who="${m.go.who === 1 ? 1 : 0}" data-slot="${h.esc(m.go.slot || '')}"${m.go.key ? ` data-key="${h.esc(m.go.key)}"` : ''}`) : '';
    return `<div class="shc-said"><p class="oe-check ${m.kind} shc-msg" role="status">${h.icon(m.kind === 'ok' ? 'check' : 'alert')}<span>${h.esc(m.text)}</span></p>${go}</div>`;
  }
  const trial = h => `<span class="tag trial">${h.esc(h.t('trialTag'))}</span>`;
  const whoName = (h, n) => h.who[n === 1 ? 1 : 0];
  const gotHtml = (h, text) => `<p class="oe-check ok shc-got">${h.icon('check')}<span>${h.esc(text)}</span></p>`;
  const warnHtml = (h, text, cls) => `<p class="oe-check warn ${cls}">${h.icon('alert')}<span>${h.esc(text)}</span></p>`;
  // why this editor gives a code no car, and Save Garage's own refusal
  const whyText = (h, code) => h.t('shcWhy_' + code) || h.t('shcErr_' + code) || h.tv('shcWhyOther', {code:code || '?'});
  const sgText = (h, code) => h.t('shcSg_' + code) || h.tv('shcSgOther', {code});

  // ---- result cards -----------------------------------------------------------------------------------------------------
  // tag: the card's own Trial tag (a ready build that carries the tag in its head passes false). A pasted code has a picture
  // on its card: the car as this save's car list shows it, or the face of the character the outfit is for and each piece
  function carCard(h, r, key, first = '', tag = true) {
    const lost = r.notCarried && typeof r.notCarried === 'object' ? r.notCarried : {};
    const rows = Number(lost.rows) > 0 ? Math.floor(Number(lost.rows)) : 0;
    // its own plate: by its text when the code carries one; a fixed plate (a plate part among the parts) has no text here
    const plate = String(r.plate || '').trim(), plates = Number(lost.plateWords) > 0 ? Math.floor(Number(lost.plateWords)) : 0;
    const lines = [rows ? h.tv('shcLostRows', {n:rows}) : '', lost.plate ? (plate && !plates ? h.tv('shcLostPlate', {plate}) : h.t('shcLostPlateAny')) : '', lost.name ? h.t('shcLostName') : '', lost.preset ? h.t('shcLostPreset') : ''].filter(Boolean);
    const n = Number.isFinite(Number(r.n)) ? Number(r.n) : 0;
    const sub = [r.class ? h.clsWord(String(r.class)) : '', h.tv('shcParts', {n}), r.plate && !lost.plate ? h.tv('shcPlate', {plate:String(r.plate).trim()}) : ''].filter(Boolean).join(' · ');
    const busy = S.busy === key, pick = typeof r.pick === 'string' && r.pick ? r.pick : '';
    const lostHtml = lines.length ? `<div class="shc-lost"><b>${h.esc(h.t('shcLostTitle'))}</b><ul>${lines.map(l=>`<li>${h.esc(l)}</li>`).join('')}</ul></div>` : '';
    // Save Garage's own verdict on this car (the engine's saveGarage; nothing when it is not known). A car it refuses and
    // this page still adds (a part of another car, a tracker or a foreign item under the car) says so above the button
    const sg = pick && r.saveGarage && typeof r.saveGarage === 'object' && typeof r.saveGarage.refused === 'string' ? r.saveGarage.refused.slice(0, 40) : '';
    const sgHtml = sg ? warnHtml(h, sgText(h, sg), 'shc-sg') : '';
    const pic = key === 'paste' ? h.carPic(r.id, true) : '';
    const act = pick ? h.button(busy ? h.t('shcChecking') : h.t('shcAddCar'), 'shcAddCar', 'primary small-btn', busy || h.blocked(), `data-key="${h.esc(key)}"`)
      : warnHtml(h, whyText(h, String(r.pickWhy || '')), 'shc-why');
    return `<article class="shc-res shc-car" data-kind="vehicle">${pic ? `<div class="shc-res-pic">${pic}</div>` : ''}<div class="shc-res-head"><span class="shc-res-ico" aria-hidden="true">${h.icon('car')}</span><div class="shc-res-t"><b>${h.esc(r.game || r.name || r.id || '?')}</b><small>${h.esc(sub)}</small></div>${tag ? trial(h) : ''}</div>`
      + `${pick ? gotHtml(h, h.tv('shcGotCar', {n:Math.max(0, n - plates), all:n})) : ''}${lostHtml}${sgHtml}<div class="shc-acts">${first}${act}</div>${msgHtml(h, key)}</article>`;
  }
  function outfitCard(h, r, key, first = '', tag = true) {
    const n = r.nth === 1 || r.who === 'jason' ? 1 : 0, kits = Array.isArray(r.kits) ? r.kits : [];
    const unknown = Number(r.unknown) > 0 ? Math.floor(Number(r.unknown)) : 0, busy = S.busy === key;
    const pieces = kits.map(k=>`<li class="shc-piece${k.known ? '' : ' unknown'}"><span class="shc-piece-pic" aria-hidden="true">${h.piecePic(n, k) || h.icon('hanger')}</span><span class="shc-piece-t">${h.esc(k.name || h.tv('shcPieceUnknown', {id:String(k.item || '?')}))}</span>${k.known ? '' : `<span class="tag warn">${h.esc(h.t('shcNoList'))}</span>`}</li>`).join('');
    const name = r.labelName || h.t('shcOutfit');
    return `<article class="shc-res shc-outfit ${n ? 'who-j' : 'who-l'}" data-kind="outfit"><div class="shc-res-head"><span class="shc-res-ico" aria-hidden="true">${h.face(n) || h.icon('hanger')}</span><div class="shc-res-t"><b>${h.esc(name)}</b><small>${h.esc(h.tv('shcOutfitOf', {who:whoName(h, n)}) + ' · ' + h.tv('shcPieces', {n:kits.length}))}</small></div>${tag ? trial(h) : ''}</div>`
      + `<ul class="shc-pieces">${pieces}</ul>${gotHtml(h, h.tv('shcGotOutfit', {n:kits.length, who:whoName(h, n)}))}${unknown ? `<p class="oe-check warn">${h.icon('alert')}<span>${h.esc(h.tv('shcUnknown', {n:unknown}))}</span></p>` : ''}${Number(r.flag) ? `<p class="muted small">${h.esc(h.t('shcFlag'))}</p>` : ''}`
      + `<div class="shc-acts">${first}${h.button(busy ? h.t('shcChecking') : h.t('shcAddOutfit'), 'shcAddOutfit', 'primary small-btn', busy || h.blocked() || !r.target, `data-key="${h.esc(key)}"`)}</div>${msgHtml(h, key)}</article>`;
  }

  // ---- the four parts ---------------------------------------------------------------------------------------------------
  const part = (h, id, ico, title, body) => `<section class="shc-sec shc-sec-${id}" id="shc-sec-${id}"><h3>${h.icon(ico)}<span>${h.esc(h.t(title))}</span></h3>${body}</section>`;
  function pastePart(h) {
    const r = S.read, more = Number(r?.others) > 0 ? Math.floor(Number(r.others)) : 0;   // other codes in the same text (engine: sharecodes.read)
    const clip = S.clip ? `<p class="oe-check warn shc-clip" role="status">${h.icon('alert')}<span>${h.esc(S.clip === 'empty' ? h.t('shcClipEmpty') : h.tv('shcClipNo', {button:h.t('shcRead')}))}</span></p>` : '';
    const box = `<label class="shc-label" for="shc-text">${h.esc(h.t('shcPasteLabel'))}</label><textarea id="shc-text" class="text-input shc-text" rows="4" maxlength="${MAX_TEXT}" spellcheck="false" autocomplete="off" placeholder="SG2-… / SGV2-… / SG1-… / SGV1-… / SGP3-…">${h.esc(S.text)}</textarea>`
      + `<div class="shc-acts">${h.button(h.t('shcPaste'), 'shcPaste', 'primary small-btn', S.reading)}${h.button(S.reading ? h.t('shcReading') : h.t('shcRead'), 'shcRead', 'small-btn', S.reading || !S.text.trim())}${S.text || r || S.err || S.clip ? h.button(h.t('shcClearText'), 'shcClearText', 'ghost small-btn') : ''}${window.ShareParts?.fileBtn(h, {S, endRun, read}) || ''}</div>`
      + `${clip}${S.err ? errHtml(h, S.err) : ''}${more ? warnHtml(h, h.tv('shcMore', {n:more, button:h.t('shcRead')}), 'shc-more') : ''}<p class="muted small shc-safe">${h.esc(h.tv('shcSafe', {button:h.t('generate')}))}</p>`;
    const res = S.err ? '' : r?.kind === 'vehicle' ? carCard(h, r, 'paste') : r?.kind === 'outfit' ? outfitCard(h, r, 'paste') : window.ShareParts?.card(h, r, {carCard, outfitCard}) || '';
    return part(h, 'paste', 'download', 'shcTabPaste', `<p class="muted small">${h.esc(h.t('shcSub'))}</p><div class="shc-paste"><div class="shc-box">${box}</div>${res ? `<div class="shc-out">${res}</div>` : ''}</div>`);
  }
  function readyPart(h) {
    const P = S.picks, wrap = body => part(h, 'ready', 'star', 'shcTabReady', `<div class="shc-ready">${body}</div>`);
    if (!P || P.loading) return wrap(`<div role="status">${h.skeleton(2)}<span class="muted small">${h.esc(h.t('shcLoading'))}</span></div>`);
    if (P.error) return wrap(`${errHtml(h, P.error)}${h.button(h.t('shcRetry'), 'shcPicksRetry', 'row-btn')}`);
    const list = P.list;
    if (!list.length) return wrap(`<p class="muted small">${h.esc(h.t('shcNone'))}</p>`);
    const card = (p, i) => {
      const key = 'pick:' + i, r = p.read && typeof p.read === 'object' && (p.read.kind === 'vehicle' || p.read.kind === 'outfit') ? p.read : null;
      const pic = `<div class="shc-pick-pic">${h.picBox('share', {pic:p.pic, credit:'own', cls:r?.class})}</div>`;
      // one Trial tag per build: in its head, or (a build the data marks as tested) on the code's own card, as on a pasted code
      const tested = p.trial === false;
      const head = `<div class="shc-pick-t"><b>${h.esc(p.name || r?.game || '?')}</b>${tested ? '' : trial(h)}</div>${p.note ? `<p class="small shc-note">${h.esc(p.note)}</p>` : ''}`;
      const copy = typeof p.code === 'string' && p.code ? h.button(h.t('shcCopy'), 'shcCopyPick', 'ghost small-btn', false, `data-i="${i}"`) : '';
      const body = r?.kind === 'vehicle' ? carCard(h, r, key, copy, tested) : r ? outfitCard(h, r, key, copy, tested) : `${p.problem ? errHtml(h, errOf({code:p.problem})) : ''}<div class="shc-acts">${copy}</div>`;
      return `<div class="shc-pick">${pic}${head}${body}</div>`;
    };
    return wrap(`<p class="muted small">${h.esc(h.t('shcReadyIntro'))}</p><div class="shc-picks">${list.map(card).join('')}</div>`);
  }
  // a code made here, under its row: the long code (every version of both tools reads it), or the short one once it was
  // asked for, always the one that was copied last. The row's own "Copy code" copies the long one again
  const idOf = key => key.replace(/[^a-z0-9]/gi, '');
  // a change of this car or outfit is picked on this page and not in the save yet. Its code is the old version, which nobody
  // expects who has just changed the car (review 2026-12-11); its row says so for as long as the change waits
  const waits = (h, key) => { const o = /^o([01]):(.+)$/.exec(key); return !!(o ? h.outfitWaits?.(Number(o[1]), o[2]) : h.carWaits?.(key.slice(1))); };
  // why not everyone can add the car or outfit of a code made here: the engine says it with the code, '' when it knows of nothing
  const limits = (h, m) => m?.why ? whyText(h, m.why) : m?.sg ? sgText(h, m.sg)
    : m?.no?.length ? h.tv('shcMayRefuse', {list:[...new Set(m.no.map(x=>x?.name || h.tv('shcPieceUnknown', {id:String(x?.item || '?')})))].join(', ')}) : '';
  function madeBox(h, key) {
    const m = S.made.get(key);
    if (!m) return '';
    if (m.busy) return `<p class="muted small shc-made" role="status">${h.esc(h.t('shcChecking'))}</p>`;
    if (m.error) return `<div class="shc-made">${errHtml(h, m.error)}</div>`;
    const id = 'shc-code-' + idOf(key), short = m.view === 'short', limit = limits(h, m);
    return `<div class="shc-made">${limit ? warnHtml(h, limit, 'shc-limit') : ''}${!waits(h, key) && h.picksGone?.() ? warnHtml(h, h.t('shcMakeNow'), 'shc-gone') : ''}<label class="shc-label" for="${id}">${h.esc(h.t(short ? 'shcShortLabel' : 'shcCodeLabel'))}</label><textarea id="${id}" class="text-input mono shc-code" rows="2" readonly spellcheck="false">${h.esc(short ? m.short : m.code)}</textarea>`
      + (m.short ? `<div class="shc-acts">${h.button(h.t('shcCopyShort'), 'shcCopyShort', 'ghost small-btn', false, `data-key="${h.esc(key)}"`)}<small class="muted shc-short-note">${h.esc(h.t('shcShortNote'))}</small></div>` : '') + '</div>';
  }
  const row = (h, key, pic, name, sub, tag, btn) => `<li class="shc-row" id="shc-row-${idOf(key)}">${pic}<span class="shc-row-t"><b>${h.esc(name)}${tag ? ` <span class="tag wearing">${h.esc(tag)}</span>` : ''}</b><small>${sub}</small></span>${btn}${waits(h, key) ? warnHtml(h, h.t('shcOldCode'), 'shc-old') : ''}${madeBox(h, key)}</li>`;
  // the number of an outfit place, as Outfits, My wardrobe counts them: the one the game never lists has none (0)
  const posOf = (slots, s) => s.listed === false ? 0 : slots.filter(x=>x.listed !== false).indexOf(s) + 1;
  const ownCars = h => (h.cars() || []).filter(c=>HEX8.test(String(c.k || '')));
  function carsPart(h) {
    const C = h.carsState(), wrap = body => part(h, 'cars', 'car', 'shcCars', body);
    if (C.loading || (!C.data && !C.error)) return wrap(h.skeleton(2));
    // the page's own retry of a car list that did not load (app.js catRetry)
    if (C.error || !C.data) return wrap(errHtml(h, errOf({code:C.error || 'request_failed'})) + h.button(h.t('shcRetry'), 'catRetry', 'row-btn', false, 'data-kind="vehicles" data-inv="0"'));
    const mine = ownCars(h), out = (h.cars() || []).length - mine.length, list = S.all ? mine : mine.slice(0, FIRST);
    const car = c => { const key = 'c' + c.k, x = h.carText(c), plate = String(c.plate || '').trim();
      return row(h, key, `<span class="shc-row-pic" aria-hidden="true">${h.carPic(c.id)}</span>`, x.name, `${h.esc(x.sub)}${plate ? ` <span class="rp-plate">${h.esc(plate)}</span>` : ''}`, '',
        h.button(h.t('shcCopy'), 'shcMakeCar', 'row-btn', !!S.made.get(key)?.busy, `data-k="${c.k}"`) + (window.ShareParts?.own(h, c.k, 'row-btn') || '')); };
    return wrap((mine.length ? `<ul class="shc-list">${list.map(car).join('')}</ul>${list.length < mine.length ? h.button(h.tv('shcAll', {n:mine.length}), 'shcAll', 'ghost small-btn shc-all') : ''}<p class="muted small">${h.esc(h.t('shcCarDrop'))}</p>${out > 0 ? `<p class="muted small shc-cars-out">${h.esc(h.tv('shcCarsOut', {n:out}))}</p>` : ''}` : `<p class="muted small">${h.esc(h.t('shcNoCars'))}</p>`));
  }
  // both characters under each other. A worn look that is in no outfit place (most players: 12 of the 16 characters of 8 real
  // saves) comes first, as what she or he wears now; a worn outfit place says so on its own row
  function outfitsPart(h) {
    const a = h.oeState(), wrap = body => part(h, 'outfits', 'hanger', 'shcOutfits', body);
    if (!a || a.for !== h.selected() || a.loading) return wrap(h.skeleton(2));
    const some = kits => { const all = kits.map(k=>String(h.pieceName(k) || '').split(/,| \(/)[0].trim()).filter(Boolean), two = all.slice(0, 2); return two.length ? two.join(', ') + (kits.length > two.length ? '\u00a0+' + (kits.length - two.length) : '') : ''; };
    const one = n => {
      const who = whoName(h, n), c = a.error || !a.data ? null : (a.data.characters || [])[n];
      const box = body => `<div class="shc-whobox ${n ? 'who-j' : 'who-l'}"><h4>${h.face(n)}<span>${h.esc(who)}</span></h4>${body}</div>`;
      if (!c || c.problem) return box(errHtml(h, {text:h.tv('shcOeRead', {who}), code:''}));
      const worn = c.current && (c.current.kits || []).length ? c.current : null;
      const slots = (c.slots || []).map(s=>({s, pos:posOf(c.slots, s)})).filter(x=>HEX8.test(String(x.s.slot)) && (x.s.kits || []).length);
      const line = (slot, name, kits, tag = '') => { const key = `o${n}:${slot}`;
        return row(h, key, '', name, h.esc([h.tv('shcPieces', {n:kits.length}), some(kits)].filter(Boolean).join(' · ')), tag, h.button(h.t('shcCopy'), 'shcMakeOutfit', 'row-btn', !!S.made.get(key)?.busy, `data-who="${n}" data-slot="${slot}"`)); };
      const rows = slots.map(({s, pos})=>line(s.slot, `${pos ? h.tv('shcPlace', {n:pos}) : h.t('ozHidden')} · ${s.labelName || h.t('shcOutfit')}`, s.kits, worn && worn.slot === s.slot ? h.t('shcWornTag') : ''));
      if (worn && !slots.some(x=>x.s.slot === worn.slot)) rows.unshift(line(WORN, h.tv('shcWorn', {who}), worn.kits));
      return box(`${rows.length ? `<ul class="shc-list">${rows.join('')}</ul>` : ''}${slots.length ? '' : `<p class="muted small">${h.esc(h.tv('shcNoOutfits', {who}))}</p>`}`);
    };
    return wrap(one(0) + one(1) + (a.error ? h.button(h.t('shcRetry'), 'shcOeRetry', 'row-btn') : ''));
  }

  // ---- the tab and its old places ---------------------------------------------------------------------------------------
  function page(h) {
    sync(h);
    if (!S.picks) void loadPicks(h);
    later(()=>{ void h.loadCars(); void h.oeLoad(); });
    return `<div class="shc-page" id="shc-page"><p class="shc-trial">${trial(h)}<span class="muted small">${h.esc(h.t('shcZoneNote'))}</span></p>${pastePart(h)}<div class="shc-own" id="shc-own"><p class="muted small shc-own-note">${h.esc(h.t('shcMakeIntro'))} ${h.esc(h.t('shcMakeNow'))}</p><div class="shc-two">${carsPart(h)}${outfitsPart(h)}</div></div>${readyPart(h)}</div>`;
  }
  // where: 'vehicles' or 'clothing', the two places the codes sat in before they had a tab. One line, one button, in the two
  // colours of the tab's tile (.ecat-share)
  function zone(h, where) {
    sync(h);
    return `<section class="shc-line ecat-share" id="shc-zone" data-where="${where === 'clothing' ? 'clothing' : 'vehicles'}"><span class="shc-line-ico" aria-hidden="true">${h.icon('share')}</span><p><b>${h.esc(h.t('shcName'))} <em class="trial-chip">${h.esc(h.t('trialTag'))}</em></b><small>${h.esc(h.t('shcOldLine'))}</small></p>${h.button(h.t('shcOpen'), 'shcOpen', 'small-btn shc-open')}</section>`;
  }

  // ---- one car's code in a small window ---------------------------------------------------------------------------------
  // 2026-12-12 (the owner, about Share on a car: "should show at least the code of the item i press no need to send me to this
  // page!"): Share on a car outside this tab (its row in Vehicles, its card in the Garage page) no longer opens this tab and
  // its long list. A small window opens over the page, right where it was pressed: the car's name, its code made and copied
  // by this tab's own Copy code (makeCar, S.made: the same code, message, notes and refusals as its row here), Copy code again,
  // Copy short code and Copy parts where its row here offers them, and the way out: Close, Escape, a click beside it. The
  // keyboard goes into it and back to the Share button after. app.js draws it at every draw of the page, outside the page and
  // its windows (#shc-root), so a redraw keeps it; another save or another screen closes it (sync, shut). A code or parts
  // code that comes back after its window was closed is not copied (wanted, share-parts.js make), nor is the code of an
  // outfit place that comes back while a window is open (outfits.js share)
  const opened = () => !!S.dlg;
  function dialog(h) {
    if (!S.dlg) return '';
    sync(h);   // another save, or this one read again: the window goes with the codes of the save before
    const d = S.dlg;
    if (!d) return '';
    const m = S.made.get(d.key), busy = !m || !!m.busy, c = ownCars(h).find(x=>x.k === d.k), x = c ? h.carText(c) : null;
    const name = x?.name || d.name || d.k, sub = [x?.sub || '', String(c?.plate || '').trim()].filter(Boolean).join(' · ');
    const old = waits(h, d.key), short = !busy && m.view === 'short' && !!m.short, limit = !busy && m.code ? limits(h, m) : '';
    // while it is made, a refusal (the words its row here would show), or the code with the notes its row here has
    const body = busy ? `<p class="muted small" id="shc-dlg-wait" role="status">${h.esc(h.t('shcDlgMaking'))}</p>` : m.error ? errHtml(h, m.error)
      : `${limit ? warnHtml(h, limit, 'shc-limit') : ''}${!old && h.picksGone?.() ? warnHtml(h, h.t('shcMakeNow'), 'shc-gone') : ''}<label class="shc-label" for="shc-dlg-code">${h.esc(h.t(short ? 'shcShortLabel' : 'shcCodeLabel'))}</label>`
        + `<textarea id="shc-dlg-code" class="text-input mono shc-code" rows="3" readonly spellcheck="false">${h.esc(short ? m.short : m.code)}</textarea>`;
    const more = !busy && m.short ? h.button(h.t('shcCopyShort'), 'shcCopyShort', 'ghost small-btn', false, `id="shc-dlg-short" data-key="${h.esc(d.key)}"`) : '';
    const parts = window.ShareParts?.own(h, d.k, 'ghost small-btn') || '';   // its Copy parts, as in its row here
    return `<div class="shc-dlg-layer"><div class="shc-dlg-scrim" data-action="shcDlgClose"></div>`
      + `<section class="shc-dlg ecat-share" id="shc-dlg" role="dialog" aria-modal="true" aria-labelledby="shc-dlg-title" tabindex="-1">`
      + `<div class="shc-res-head shc-dlg-head"><span class="shc-res-ico" aria-hidden="true">${h.icon('car')}</span><div class="shc-res-t"><h2 id="shc-dlg-title">${h.esc(h.tv('shcDlgTitle', {name}))}</h2>${sub ? `<small>${h.esc(sub)}</small>` : ''}</div>${trial(h)}`
      + `<button type="button" class="shc-dlg-x" id="shc-dlg-x" data-action="shcDlgClose" aria-label="${h.esc(h.t('shcDlgClose'))}" title="${h.esc(h.t('shcDlgClose'))}">${h.icon('x')}</button></div>`
      + `<div class="shc-dlg-body">${old ? warnHtml(h, h.t('shcOldCode'), 'shc-old') : ''}${body}</div>`
      + `<div class="shc-acts shc-dlg-acts">${h.button(h.t('shcCopy'), 'shcDlgCopy', 'primary small-btn', busy, `id="shc-dlg-copy" data-k="${h.esc(d.k)}"`)}${more}</div>`
      + `${more ? `<p class="muted small shc-short-note">${h.esc(h.t('shcShortNote'))}</p>` : ''}${parts ? `<div class="shc-acts shc-dlg-parts">${parts}</div>` : ''}</section></div>`;
  }
  // el: the Share button that was pressed (the keyboard goes back to it); pop: it stands on a pop-out card (the Garage page's),
  // which stays open under the window
  function openDlg(h, k, el) {
    sync(h);
    const c = ownCars(h).find(x=>x.k === k);
    S.dlg = {k, key:'c' + k, name:c ? h.carText(c).name : '', el:el || null, pop:!!el?.closest?.('#pop-card')};
    h.render();
    h.find('#shc-dlg')?.focus?.({preventScroll:true});
    void makeCar(h, k);   // as Copy code in its row here: made and copied, or copied again when it was made before
  }
  // closed: the keyboard goes back to the Share button, the same one or the one drawn in its place
  function close(h) {
    const d = S.dlg;
    if (!d) return;
    S.dlg = null; h.render();
    const sel = `[data-action="shcShareCar"][data-k="${d.k}"]`, same = b => !!b?.isConnected && b.getAttribute?.('data-action') === 'shcShareCar' && b.getAttribute?.('data-k') === d.k;
    const back = same(d.el) ? d.el : h.find((d.pop ? '#pop-card ' : '#page-content ') + sel) || h.find(sel);
    back?.focus?.({preventScroll:true});
  }
  // the keys while it is open: Escape closes it, and no key goes to the page or the card under it
  function key(event, h) {
    if (!S.dlg) return false;
    if (event?.key === 'Escape') { event.preventDefault?.(); close(h); }
    return true;
  }
  function shut() { S.dlg = null; }   // another screen: app.js draws no window there

  // ---- work -------------------------------------------------------------------------------------------------------------
  const later = fn => { Promise.resolve().then(fn); };   // asked while the page draws: it runs after that draw
  const demo = () => window.SaveDemoShare;
  async function loadPicks(h) {
    S.picks = {loading:true};
    await null;
    try {
      const r = h.MOCK ? demo().picks() : await h.request('share_picks', {});
      S.picks = {list:(Array.isArray(r?.picks) ? r.picks : []).filter(p=>p && typeof p === 'object')};
    } catch (e) { S.picks = {error:errOf(e)}; }
    h.render();
  }
  async function read(h, file = null) {   // file: one the user opened (ui/share-parts.js), in place of the text in the box
    const text = file ? file.name || 'file' : S.text;
    if (!text.trim() || S.reading) return;
    if (S.busy === 'paste') endRun();   // an Add of the code that stood here is still waiting: it ends with that code
    S.reading = true; S.clip = ''; S.err = null; S.read = null; S.msgs.delete('paste'); h.render();
    try {
      const r = window.ShareParts?.takes(file || text) ? await window.ShareParts.read(h, file || text) : h.MOCK ? demo().read(text) : await h.request('share_read', {text});
      if (r?.kind === 'vehicle' || r?.kind === 'outfit' || window.ShareParts?.holds(r)) S.read = r; else S.err = errOf({code:'share_bad_code'});
    } catch (e) { S.err = errOf(e); }
    S.reading = false; h.render();
  }
  function clear() { S.text = ''; S.clip = ''; S.read = null; S.err = null; S.msgs.delete('paste'); if (S.busy === 'paste') endRun(); }
  // the Paste button: the clipboard, on this click only, into the box and read at once. A browser may not allow it (Astra XO's
  // window, the phone page, a "no" to its question): the page then says how to paste by hand, with the cursor in the box
  async function paste(h) {
    if (S.reading) return;
    let text;
    try { text = String(await h.readClip() ?? ''); } catch { S.clip = 'no'; h.render(); h.find('#shc-text')?.focus?.(); return; }
    if (S.reading) return;              // a Read pressed while the browser asked: that code stays
    if (!text.trim()) { S.clip = 'empty'; h.render(); return; }
    clear(); S.text = text.slice(0, MAX_TEXT);
    if (text.length > MAX_TEXT) { S.err = errOf({code:'share_too_long'}); h.render(); return; }
    await read(h);
  }
  // a car: into the phone list basket, the way a saved look gets there (app.js shareAddCar). These answers have their car, or
  // the one to take out, in Vehicles: the message has a button that goes there
  const IN_CARS = new Set(['already', 'picked', 'owned', 'garage', 'full', 'build']);
  async function addCar(h, key, r) {
    if (!r?.pick || S.busy) return;
    const run = S.run = {}; S.busy = key; S.msgs.delete(key); h.render();
    const sel = h.selected();   // the save this car goes to: another save picked while its car list loads gets nothing
    try { await h.loadCars(); } catch { /* its error shows as a why below */ }
    if (S.run !== run) return;   // ended while its car list loaded (endRun): it adds nothing and says nothing
    if (h.selected() !== sel) { S.msgs.set(key, {kind:'bad', text:h.t('shcWait')}); endRun(); h.render(); return; }
    const why = h.addCar(r.pick), own = why && typeof why === 'object' ? String(why.text || '') : '';   // own: a reason in the car list's words
    S.msgs.set(key, why ? {kind:why === 'already' ? 'ok' : 'bad', text:own || h.t('shcCarWhy_' + why) || h.tv('shcWhyOther', {code:why}), go:IN_CARS.has(why) ? 'cars' : ''}
      : {kind:'ok', text:h.tv('shcCarAdded', {name:r.game || r.name || r.id, button:h.t('generate')}), go:'cars'});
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
    const bad = (text, go = '') => { S.msgs.set(key, {kind:'bad', text, go}); endRun(); h.render(); };
    const kits = Array.isArray(r.target.kits) ? r.target.kits.map(k=>Array.isArray(k) ? [String(k[0]), String(k[1])] : []) : [];
    const given = String(r.target.label || '');
    if (h.lib) return bad(h.lib);   // a library save: Prepare sends no outfit of the Outfit editor for it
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
    const there = [...h.oedit[n]].find(([, x])=>same(x));
    if (there) { S.msgs.set(key, {kind:'ok', text:h.t('shcOeSame'), go:{who:n, slot:there[0]}}); endRun(); h.render(); return; }
    const worn = c.current?.slot, list = c.slots || [];
    // the place: the first one the Outfits page calls free (an outfit picked there keeps its place, one ticked Remove is free,
    // ten at most); while its list can't be read, the first empty one
    const at = await h.freePlace(n);
    if (S.run !== run) return;
    if (h.selected() !== sel || h.oeState() !== a) return bad(h.t('shcWait'));
    const k = list.findIndex(s=>s.slot !== worn && s.listed !== false && HEX8.test(String(s.slot)) && !h.oedit[n].has(s.slot) && (at === undefined ? !(s.kits || []).length : s.slot === at));
    if (k < 0) return bad(h.tv('shcOeFull', {who:name}), {who:n, slot:'', key});   // its button: the code's card in Outfits, where the outfit it replaces is picked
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
        if (h.putOutfit(n, s, next)) return bad(h.t('shcOeMoved'));   // an outfit picked in Outfits meanwhile needs this place
        S.msgs.set(key, {kind:'ok', text:h.tv('shcOeAdded', {who:name, n:posOf(list, s), button:h.t('generate')}) + (label !== given ? ' ' + h.tv('shcOeRenamed', {name:gname}) : ''), go:{who:n, slot:s.slot}});
      } else S.msgs.set(key, {kind:'bad', text:h.tv('shcOeNo', {why:Array.isArray(probs) ? [...new Set(probs.map(String))].join(', ').replace(/_/g, ' ') : '?'})});
    } catch (e) { if (S.run !== run) return; S.msgs.set(key, {kind:'bad', text:h.tv('shcOeNo', {why:names(r, e?.detail || e?.code || e)})}); }
    endRun(); h.render();
  }
  // a code that comes back is copied, with its message, only for the one who still waits for it: the small window of that
  // car, or the tab when no window asked for it and none is open. A window closed while its code was made waits for nothing:
  // the code stays in its row of the tab, and the clipboard and the messages are left alone, also when the window of another
  // car is open now (review 2026-12-12: else that late code went over the code the open window shows, with a second "Code
  // copied"). by: the key of the window that asked, '' the tab
  const wanted = (key, by) => S.dlg ? S.dlg.key === key : !by;
  // the code of an own car or outfit, made from the save as it is and copied. Asked again it is copied at once (a browser
  // that lets a page copy only right on a click takes it the second time)
  async function make(h, key, route, body) {
    const had = S.made.get(key);
    if (had?.busy) return;
    if (had?.code) { had.view = ''; h.render(); await copy(h, had.code, key); return; }
    S.made.set(key, {busy:true}); h.render();
    const sel = h.selected(), at = S.forSave, by = S.dlg?.key || '';   // the save this code is made from, which read of it, and who asked
    let m;
    try {
      const r = h.MOCK ? demo()[route === 'share_car_code' ? 'carCode' : 'outfitCode'](body) : await h.request(route, body);
      const code = typeof r?.code === 'string' ? r.code : '';
      m = code ? {code, short:typeof r.short === 'string' && r.short !== code ? r.short : '', view:'', no:Array.isArray(r.mayRefuse) ? r.mayRefuse : [],
        why:String(r.pickWhy || '').slice(0, 40), sg:String(r.saveGarage?.refused || '').slice(0, 40)} : {error:errOf({code:'share_unsupported'})};
    } catch (e) { m = {error:errOf(e)}; }
    // another save is open now, or this one was read again: a card with the same key must not get a code of the save before
    if (h.selected() !== sel || S.forSave !== at) return;
    S.made.set(key, m); h.render();
    if (m.code && wanted(key, by)) await copy(h, m.code, key);
  }
  // key: the row of a code made here. The message says in short what that row says
  async function copy(h, text, key = '') {
    const old = !!key && waits(h, key), some = !!key && !!limits(h, S.made.get(key));
    try { await h.copy(text); h.toast(h.t(old ? 'shcCopiedOld' : some ? 'shcCopiedSome' : 'shcCopied')); } catch { h.toast(h.t('shcCopyFail'), 'error'); }
  }
  const makeCar = (h, k) => make(h, 'c' + k, 'share_car_code', {slot:h.selected(), key:k});
  const makeOutfit = (h, n, slot) => make(h, `o${n}:${slot}`, 'share_outfit_code', {slot:h.selected(), who:WHO_KEY[n], outfit:slot});

  // ---- events -----------------------------------------------------------------------------------------------------------
  // the read answer a button belongs to: the pasted code, a ready build ('pick:<n>') or an outfit or car of an opened file
  function readOf(key) { const i = /^pick:(\d+)$/.exec(key); return key === 'paste' ? S.read : i ? S.picks?.list?.[Number(i[1])]?.read || null : window.ShareParts?.item(key, S.read) || null; }
  function action(name, el, h) {
    if (!name || !name.startsWith('shc')) return false;
    const n = Number(el?.dataset?.who) === 1 ? 1 : 0, slot = String(el?.dataset?.slot || ''), k = String(el?.dataset?.k || '');
    switch (name) {
      case 'shcOpen': h.open(); return true;
      case 'shcPaste': void paste(h); return true;
      case 'shcRead': void read(h); return true;
      case 'shcClearText': clear(); h.render(); return true;
      case 'shcPicksRetry': S.picks = null; void loadPicks(h); return true;
      case 'shcOeRetry': h.oeRetry(); h.render(); return true;
      case 'shcAll': S.all = true; h.render(); return true;
      case 'shcAddCar': case 'shcAddOutfit': {
        const key = String(el.dataset.key || ''), r = readOf(key), car = name === 'shcAddCar';
        if (r?.kind === (car ? 'vehicle' : 'outfit')) void (car ? addCar(h, key, r) : addOutfit(h, key, r));
        return true;
      }
      case 'shcCopyPick': { const p = S.picks?.list?.[Number(el.dataset.i)]; if (typeof p?.code === 'string' && p.code) void copy(h, p.code); return true; }
      case 'shcCopyShort': { const key = String(el.dataset.key || ''), m = S.made.get(key); if (m?.short) { m.view = 'short'; h.render(); void copy(h, m.short, key); } return true; }
      case 'shcMakeOutfit': if (HEX8.test(slot) || slot === WORN) void makeOutfit(h, n, slot); return true;
      case 'shcMakeCar': if (HEX8.test(k)) void makeCar(h, k); return true;
      // "Share" on a car in Vehicles or in the Garage page: its code in the small window, right there (a saved outfit: Outfits,
      // My wardrobe). Its Copy code copies it again as the row's Copy code here does; Close, a click beside it
      case 'shcShareCar': if (HEX8.test(k)) openDlg(h, k, el); return true;
      case 'shcDlgCopy': if (HEX8.test(k) && S.dlg?.k === k) void makeCar(h, k); return true;
      case 'shcDlgClose': close(h); return true;
      case 'shcGoCars': h.goCars(); return true;
      case 'shcGoOutfits': { const r = el?.dataset?.key ? readOf(String(el.dataset.key)) : null; if (r?.kind === 'outfit') void h.openOutfit(r); else h.goOutfits(n, HEX8.test(slot) ? slot : ''); return true; }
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
  function reset() { clear(); S.msgs.clear(); S.made.clear(); S.all = false; S.dlg = null; endRun(); S.picks = null; }
  const dlgCar = () => S.dlg?.k || '';   // the car of the small window that is open, '' when none is (ui/share-parts.js asks it)
  window.ShareCodes = Object.freeze({page, zone, action, input, reset, opened, dialog, key, shut, dlgCar, _state:S});
})();
