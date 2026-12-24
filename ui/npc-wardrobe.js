'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-23 Custom Build (Trial): the tab Wardrobe: My looks side by side, Save slots.
//   NpcWardrobe.tabs(h) -> [{id, name}]; NpcWardrobe.page(A, h, n, id) -> html ('looks' | 'slots'); action / input (ui/npc-editor.js hands every nlr... and
//   nl-r-... here), after(root, h), paint(h) (this page alone again). A is LookBuilder.api, h the Look builder's host (ui/app.js lbHost).
//   My looks: the looks kept in My looks (A.mine(): the one store of today; only the hearts are kept here), big, side by side; one line that can be
//     dragged, scrolled with the wheel and moved with the arrow keys; a press looks closer (the pieces, Put on, Rename, Copy code (our XO code), Delete).
//   Save slots: the outfit places of the open save (the Outfit editor's list, h.oeState) of both characters; Edit slot puts that outfit on the figure
//     (take 'clothes', the one way of every outfit); Apply to slot puts what the figure wears into that place: the Look builder's own "Save as an outfit"
//     (its check outfit_editor_check, then the Outfits page's put), only with this place in place of the first free one. Nothing is written before Prepare.
(() => {
  const WHO_KEY = ['lucia', 'jason'], HEX8 = /^[0-9a-f]{8}$/, BASE = '44e21c90', FAVS = 'axo.npcWardrobe.favs.v1', MOST_PIECES = 24;
  const S = {A:null, h:null, n:0, id:'looks', q:'', filt:'all', at:'', ren:'', renText:'', del:'', msg:null, slotWho:'all', busy:'', favs:null, drag:null};
  const api = () => S.A || window.LookBuilder?.api || null;
  const T = (h, k, v) => v ? h.tv(k, v) : h.t(k);
  const num = (h, v) => { try { return Number(v).toLocaleString(window.UI_LANGUAGES?.[h.lang?.()]?.locale || 'en'); } catch { return String(v); } };
  const favs = () => S.favs || (S.favs = new Set((()=>{ try { const v = JSON.parse(localStorage.getItem(FAVS) || '[]'); return Array.isArray(v) ? v.filter(x=>/^\d{1,16}$/.test(String(x))).map(String).slice(-200) : []; } catch { return []; } })()));
  const keepFavs = () => { try { localStorage.setItem(FAVS, JSON.stringify([...favs()])); } catch { /* full or off */ } };
  const whoWord = (h, n) => h.t(n ? 'nlMale' : 'nlFemale');
  const pcs = (h, k) => k === 1 ? h.t('nlrPiece1') : T(h, 'nlrPieces', {n:num(h, k)});
  const tabs = h => [{id:'looks', name:h.t('nlrLooks')}, {id:'slots', name:h.t('nlrSlots')}];

  // ---- My looks -----------------------------------------------------------------------------------------------------------------
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
  function looksList(A) {
    const q = norm(S.q).trim(), F = favs();
    return (A?.mine?.() || []).filter(x=>(S.filt === 'all' || (S.filt === 'fav' ? F.has(String(x.at)) : S.filt === 'f' ? x.who === 0 : x.who === 1)) && (!q || norm(x.name).includes(q)));
  }
  // the pieces of a kept look, by name (the studio's own names; the number when it does not know one)
  function pieces(A, h, x) {
    const L = x.look || {}, out = [], n = x.who === 1 ? 1 : 0;
    if (L.face && L.face !== 'npc') { const l = A.lookOf?.(h, n, L.face); if (l?.name) out.push(l.name); }
    if (L.face === 'npc' && L.npc?.name) out.push(String(L.npc.name));
    for (const k of (L.wear || []).slice(0, MOST_PIECES)) if (Array.isArray(k) && HEX8.test(k[0])) out.push(window.LookBuilder?.pieceName?.(n, k[0]) || k[0].toUpperCase());
    return out;
  }
  // a big picture of the look: its photo (taken when it was kept), else a calm figure in the character's colour with the face on it
  function lookPic(A, h, x, big) {
    const n = x.who === 1 ? 1 : 0, photo = A.minePicArt?.(x.at) || '';
    if (photo) return `<span class="nlr-photo">${photo}</span>`;
    let face = '';
    try { const l = x.look?.face && x.look.face !== 'npc' ? A.lookOf?.(h, n, x.look.face) : null; face = l && A.facePic ? A.facePic(h, n, l) : ''; } catch { face = ''; }
    return `<span class="nlr-shape${big ? ' big' : ''}" aria-hidden="true"><svg viewBox="0 0 60 120"><circle cx="30" cy="17" r="11"/><path d="M15 34c4-4 26-4 30 0l5 40-7 1-3-26-2 68h-8l-3-40-3 40h-8l-2-68-3 26-7-1z"/></svg>${face ? `<span class="nlr-face">${face}</span>` : ''}</span>`;
  }
  function lookCard(A, h, x, on) {
    const e = h.esc, n = x.who === 1 ? 1 : 0, fav = favs().has(String(x.at)), k = pieces(A, h, x).length;
    return `<div class="nlr-card${on ? ' on' : ''}" role="option" aria-selected="${on}" data-who="${WHO_KEY[n]}" id="nlr-look-${e(x.at)}">`
      + `<button type="button" class="nlr-pick" data-action="nlrPick" data-at="${e(x.at)}" aria-label="${e(x.name)}">${lookPic(A, h, x, false)}<strong>${e(x.name)}</strong><small><i class="nlr-who" data-who="${WHO_KEY[n]}">${e(whoWord(h, n))}</i> · ${e(pcs(h, k))}</small></button>`
      + `<button type="button" class="nlr-heart${fav ? ' on' : ''}" id="nlr-fav-${e(x.at)}" data-action="nlrFav" data-at="${e(x.at)}" aria-pressed="${fav}" aria-label="${e(h.t('nlrFav') + ': ' + x.name)}" title="${e(h.t('nlrFav'))}">${fav ? '♥' : '♡'}</button></div>`;
  }
  function closer(A, h, x) {
    const e = h.esc, n = x.who === 1 ? 1 : 0, P = pieces(A, h, x), off = h.blocked?.(), ren = S.ren === String(x.at), del = S.del === String(x.at);
    const name = ren ? `<label class="nlr-lab" for="nl-r-ren">${e(h.t('nlrNameLabel'))}</label><input type="text" id="nl-r-ren" class="text-input nlr-ren" maxlength="40" autocomplete="off" spellcheck="false" value="${e(S.renText)}">`
      : `<h4>${e(x.name)}</h4>`;
    const btns = ren ? `<button type="button" class="nlw-btn primary" id="nlr-ren-ok" data-action="nlrRenOk" data-at="${e(x.at)}">${e(h.t('nlrRenameOk'))}</button><button type="button" class="nlw-btn" id="nlr-ren-no" data-action="nlrRenNo">${e(h.t('nlrCancel'))}</button>`
      : `<button type="button" class="nlw-btn primary" id="nlr-use" data-action="nlrUse" data-at="${e(x.at)}"${off ? ' disabled' : ''}>${h.icon('check')}<span>${e(h.t('nlrUse'))}</span></button>`
        + `<button type="button" class="nlw-btn" id="nlr-ren" data-action="nlrRen" data-at="${e(x.at)}">${h.icon('edit')}<span>${e(h.t('nlrRename'))}</span></button>`
        + `<button type="button" class="nlw-btn" id="nlr-code" data-action="nlrCode" data-at="${e(x.at)}"${window.XOCodes ? '' : ' disabled'}>${h.icon('share')}<span>${e(h.t('nlrCode'))}</span></button>`
        + `<button type="button" class="nlw-btn${del ? ' danger' : ''}" id="nlr-del" data-action="nlrDel" data-at="${e(x.at)}">${h.icon('x')}<span>${e(h.t(del ? 'nlrDelAgain' : 'nlrDelete'))}</span></button>`;
    return `<section class="nlr-closer" id="nlr-closer" data-who="${WHO_KEY[n]}" aria-label="${e(x.name)}"><div class="nlr-big">${lookPic(A, h, x, true)}</div><div class="nlr-about">${name}`
      + `<p class="nlr-sub"><i class="nlr-who" data-who="${WHO_KEY[n]}">${e(whoWord(h, n))}</i> · ${e(pcs(h, P.length))}${x.worked ? ` · ${e(h.t('nlrWorked'))}` : ''}</p>`
      + (P.length ? `<ul class="nlr-list">${P.map(p=>`<li>${e(p)}</li>`).join('')}</ul>` : '') + `<div class="nlr-btns">${btns}</div></div></section>`;
  }
  function looksPage(A, h) {
    const e = h.esc, all = A.mine?.() || [], L = looksList(A), F = favs();
    if (!L.some(x=>String(x.at) === S.at)) S.at = L.length ? String(L[0].at) : '';
    const sel = L.find(x=>String(x.at) === S.at) || null;
    const chips = [['all', h.t('nlrAll'), all.length], ['fav', h.t('nlrFavs'), all.filter(x=>F.has(String(x.at))).length], ['f', h.t('nlFemale'), all.filter(x=>x.who === 0).length], ['m', h.t('nlMale'), all.filter(x=>x.who === 1).length]]
      .map(([id, name, k])=>`<button type="button" class="nlw-chip${S.filt === id ? ' on' : ''}" id="nlr-f-${id}" data-action="nlrFilt" data-id="${id}" aria-pressed="${S.filt === id}"${id === 'f' || id === 'm' ? ` data-who="${id === 'f' ? 'lucia' : 'jason'}"` : ''}><span>${e(name)}</span><small>${num(h, k)}</small></button>`).join('');
    const bar = `<div class="nlr-bar"><label class="nlw-find nlr-find">${h.icon('search')}<input type="search" id="nl-r-q" value="${e(S.q)}" placeholder="${e(h.t('nlrFind'))}" aria-label="${e(h.t('nlrFind'))}" autocomplete="off" spellcheck="false" maxlength="60"></label><div class="nlw-chips" role="group" aria-label="${e(h.t('nlrLooks'))}">${chips}</div></div>`;
    let body;
    if (!all.length) body = `<div class="nlr-empty"><p>${e(h.t('nlrNone'))}</p><button type="button" class="nlw-btn primary" id="nlr-editor" data-action="nlrEditor">${e(h.t('nlrOpenEditor'))}</button></div>`;
    else if (!L.length) body = `<div class="nlr-empty"><p>${e(h.t('nlrNoHit'))}</p><button type="button" class="nlw-btn" id="nlr-showall" data-action="nlrShowAll">${e(h.t('nlrShowAll'))}</button></div>`;
    else body = `<div class="nlr-strip" id="nlr-strip" role="listbox" tabindex="0" aria-label="${e(h.t('nlrLooks'))}" aria-activedescendant="nlr-look-${e(S.at)}">${L.map(x=>lookCard(A, h, x, String(x.at) === S.at)).join('')}</div>`
      + `<p class="nlr-hint">${e(h.t('nlrHint'))}</p>` + (sel ? closer(A, h, sel) : '');
    return bar + `<div id="nlr-body">${msgLine(h)}${body}</div>`;
  }
  const msgLine = h => S.msg ? `<p class="nlr-msg ${S.msg.kind === 'bad' ? 'bad' : 'ok'}" role="status">${h.esc(S.msg.text)}</p>` : '';

  // ---- Save slots ---------------------------------------------------------------------------------------------------------------
  function piecePic(A, h, n, k) {
    const id = String(k.id || '').toLowerCase(), x = A.C?.(h, n)?.map?.get(id);
    let pic = '';
    try { pic = x && x.t && x.v && A.wearPic ? A.wearPic(h, n, x.t, x.v) : ''; } catch { pic = ''; }
    if (!pic) pic = window.NpcData?.art?.(h, id, '', 'nlr-art') || '';
    return `<span class="nlr-pc" title="${h.esc(k.label || window.LookBuilder?.pieceName?.(n, id) || id.toUpperCase())}">${pic || `<span class="nlr-ph" aria-hidden="true">${h.icon('shirt')}</span>`}</span>`;
  }
  // the pieces of a place: what waits for Prepare there (the Outfits page's basket, h.oedit), else what the save holds
  const kitsOf = (s, ed) => ed?.kits ? ed.kits.filter(k=>Array.isArray(k) && HEX8.test(String(k[0]))).map(([id, state])=>({id:String(id), state:String(state || BASE)}))
    : (s?.kits || []).filter(k=>k && HEX8.test(String(k.id || '').toLowerCase()));
  function slotCard(A, h, n, s, no, c) {
    const e = h.esc, ed = h.oedit?.[n]?.get?.(s.slot) || null, edited = !!ed, K = kitsOf(s, ed), worn = c.current?.slot === s.slot, off = h.blocked?.() || !!S.busy;
    const name = K.length ? (!edited && s.labelName) || h.t('nlrOutfit') : h.t('nlrEmpty'), busy = S.busy === `${n}:${s.slot}`;
    const pics = K.length ? `<div class="nlr-pcs">${K.slice(0, K.length > 4 ? 3 : 4).map(k=>piecePic(A, h, n, k)).join('')}${K.length > 4 ? `<span class="nlr-pc more">+${K.length - 3}</span>` : ''}</div>` : `<div class="nlr-pcs none">${h.icon('hanger')}</div>`;
    return `<div class="nlr-slot${K.length ? '' : ' free'}${edited ? ' edited' : ''}" data-who="${WHO_KEY[n]}" id="nlr-slot-${n}-${e(s.slot)}"><div class="nlr-slothead"><b>${e(T(h, 'nlrSlot', {n:no}))}</b><i class="nlr-who" data-who="${WHO_KEY[n]}">${e(whoWord(h, n))}</i></div>`
      + pics + `<strong>${e(name)}</strong><small>${e(K.length ? pcs(h, K.length) : h.t('nlrFreeSub'))}${edited ? ` · ${e(h.t('nlrChanged'))}` : ''}</small>`
      + `<div class="nlr-btns"><button type="button" class="nlw-btn" id="nlr-edit-${n}-${e(s.slot)}" data-action="nlrEdit" data-who="${n}" data-slot="${e(s.slot)}" title="${e(h.t('nlrEditTip'))}"${!K.length || off ? ' disabled' : ''}>${h.icon('edit')}<span>${e(h.t('nlrEdit'))}</span></button>`
      + `<button type="button" class="nlw-btn primary" id="nlr-apply-${n}-${e(s.slot)}" data-action="nlrApply" data-who="${n}" data-slot="${e(s.slot)}" title="${e(h.t('nlrApplyTip'))}"${off || worn ? ' disabled' : ''}>${h.icon(busy ? 'clock' : 'check')}<span>${e(h.t(busy ? 'nlrApplying' : 'nlrApply'))}</span></button></div></div>`;
  }
  function slotsPage(A, h) {
    const e = h.esc, sel = h.selected?.();
    const chips = [['all', h.t('nlrAll')], ['f', h.t('nlFemale')], ['m', h.t('nlMale')]].map(([id, name])=>`<button type="button" class="nlw-chip${S.slotWho === id ? ' on' : ''}" id="nlr-w-${id}" data-action="nlrSlotWho" data-id="${id}" aria-pressed="${S.slotWho === id}"${id !== 'all' ? ` data-who="${id === 'f' ? 'lucia' : 'jason'}"` : ''}><span>${e(name)}</span></button>`).join('');
    const bar = `<div class="nlr-bar"><div class="nlw-chips" role="group" aria-label="${e(h.t('nlrSlots'))}">${chips}</div>${sel ? '' : `<button type="button" class="nlw-btn" id="nlr-load2" data-action="nlrLoad">${h.icon('folder')}<span>${e(h.t('nlrLoadSave'))}</span></button>`}</div>`;
    if (!sel) return bar + `<div id="nlr-body"><div class="nlr-empty"><p>${e(h.t('nlrNoSave'))}</p><button type="button" class="nlw-btn primary" id="nlr-load" data-action="nlrLoad">${e(h.t('nlrLoadSave'))}</button></div></div>`;
    const a = h.oeState?.();
    if (!a || a.loading || a.for !== sel) { if (!a?.loading) void Promise.resolve(h.oeLoad?.()).catch(()=>{}); return bar + `<div id="nlr-body">${window.NpcWindows?.ui?.busy ? window.NpcWindows.ui.busy(h) : `<p class="nlr-busy">${e(h.t('nlBusy'))}</p>`}</div>`; }
    if (a.error || !a.data) return bar + `<div id="nlr-body"><div class="nlr-empty"><p>${e(T(h, 'nlrReadNo', {why:String(a.error || '?').slice(0, 200)}))}</p></div></div>`;
    const who = S.slotWho === 'f' ? [0] : S.slotWho === 'm' ? [1] : [0, 1];
    const parts = who.map(n=>{
      const c = a.data.characters?.[n];
      if (!c) return '';
      if (c.problem) return `<section class="nlr-slots" data-who="${WHO_KEY[n]}"><h4>${e(whoWord(h, n))}</h4><p class="nlr-note">${e(h.t('nlrSlotNo'))}</p></section>`;
      const list = (c.slots || []).filter(s=>s.listed !== false && HEX8.test(String(s.slot)));
      return `<section class="nlr-slots" data-who="${WHO_KEY[n]}" aria-label="${e(whoWord(h, n))}"><h4>${h.face?.(n) || ''}<span>${e(whoWord(h, n))}</span><small>${e(T(h, 'nlrSlotsN', {n:num(h, list.length)}))}</small></h4><div class="nlr-slotgrid">${list.map((s, i)=>slotCard(A, h, n, s, i + 1, c)).join('')}</div></section>`;
    }).join('');
    const foot = `<div class="nlr-foot"><p>${e(h.t('nlrSafe'))}</p><div class="nlr-btns"><button type="button" class="nlw-btn primary" id="nlr-make" data-action="patch"${h.blocked?.() ? ' disabled' : ''}>${e(h.t('generate'))}</button><button type="button" class="nlw-btn" id="nlr-file" data-action="saveAsFile" title="${e(h.t('nlrFileTip'))}"${h.blocked?.() ? ' disabled' : ''}>${h.icon('save')}<span>${e(h.t('nlrFileBtn'))}</span></button></div></div>`;
    return bar + `<div id="nlr-body">${msgLine(h)}${parts}${foot}</div>`;
  }

  function page(A, h, n, id) {
    S.A = A || S.A; S.h = h; S.n = n === 1 ? 1 : 0; S.id = id === 'slots' ? 'slots' : 'looks';
    const X = api(); if (!X || !h) return '';
    let inner;
    try { inner = S.id === 'slots' ? slotsPage(X, h) : looksPage(X, h); } catch (err) { inner = `<p class="nlr-msg bad">${h.esc(String(err?.message || err).slice(0, 200))}</p>`; }
    return `<div class="nlr" id="nlr-page" data-page="${S.id}">${inner}</div>`;
  }
  // only this page again (the rest of the studio stays as it is); the field that had the keyboard keeps it, with its caret
  function paint(h) {
    const H = h || S.h; if (!H) return;
    const el = typeof document !== 'undefined' ? document.getElementById('nlr-page') : null;
    if (!el) { H.render?.(); return; }
    const f = document.activeElement, fid = f && el.contains(f) ? f.id : '', pos = fid && typeof f.selectionStart === 'number' ? [f.selectionStart, f.selectionEnd] : null;
    el.outerHTML = page(S.A, H, S.n, S.id);
    after(document, H);
    if (fid) { const g = document.getElementById(fid); g?.focus?.({preventScroll:true}); if (pos && g?.setSelectionRange) try { g.setSelectionRange(...pos); } catch { /* not a text field */ } }
  }
  const say = (kind, text) => { S.msg = text ? {kind, text} : null; };

  // ---- clicks -------------------------------------------------------------------------------------------------------------------
  const find = at => (api()?.mine?.() || []).find(x=>String(x.at) === String(at)) || null;
  async function editSlot(h, n, slot) {
    const LB = window.LookBuilder, a = h.oeState?.(), s = a?.data?.characters?.[n]?.slots?.find(y=>y.slot === slot); if (!LB?.take || !s || h.blocked?.()) return;
    const kits = kitsOf(s, h.oedit?.[n]?.get?.(slot)).slice(0, MOST_PIECES).map(k=>[String(k.id).toLowerCase(), HEX8.test(String(k.state || '')) ? String(k.state) : BASE]);
    if (!kits.length) return;
    S.busy = `${n}:${slot}`; S.msg = null; paint(h);
    let rows = null;
    try { const r = await h.npcCard?.(WHO_KEY[n], kits); rows = Array.isArray(r?.wears) ? r.wears : null; } catch { rows = null; }
    if (!rows) rows = kits.map(([id, state])=>({id, state, can:'npc'}));
    const name = s.labelName || h.t('nlrOutfit');
    let r; try { r = await LB.take({...h, stay:true}, n, 'clothes', {rows, name}); } catch (err) { r = {ok:false, why:String(err?.message || err)}; }
    S.busy = ''; say(r?.ok ? 'ok' : 'bad', r?.ok ? T(h, 'nlrEdited', {name, who:whoWord(h, n)}) : r?.why || h.t('nlrNoGo')); paint(h);
  }
  async function applySlot(h, n, slot) {
    const LB = window.LookBuilder, A = api(); if (!LB?.at?.saveOutfit || !A || h.blocked?.()) return;
    LB.side(n);
    if (A.S?.put?.[n]) A.S.put[n].slot = slot;      // the Look builder's "Save as an outfit", into this very place (its own check and the Outfits page's put)
    const H = {...h, freePlace:async ()=>slot};
    S.busy = `${n}:${slot}`; S.msg = null; paint(h);
    try { await LB.at.saveOutfit(H); } catch (err) { say('bad', String(err?.message || err)); }
    const m = A.S?.msg; S.busy = '';
    if (m && m.n === n && m.text) say(m.kind === 'ok' ? 'ok' : 'bad', m.text);
    paint(h);
  }
  function action(name, el, h, cs) {
    if (!/^nlr[A-Z]/.test(name || '')) return false;
    S.h = h; const d = el?.dataset || {}, A = api();
    switch (name) {
      case 'nlrFilt': S.filt = ['all', 'fav', 'f', 'm'].includes(d.id) ? d.id : 'all'; S.msg = null; paint(h); return true;
      case 'nlrShowAll': S.filt = 'all'; S.q = ''; paint(h); return true;
      case 'nlrPick': if (S.at !== String(d.at)) { S.at = String(d.at || ''); S.ren = ''; S.del = ''; S.msg = null; paint(h); scrollTo(); } return true;
      case 'nlrFav': { const k = String(d.at || ''), F = favs(); if (F.has(k)) F.delete(k); else F.add(k); keepFavs(); paint(h); document.getElementById('nlr-fav-' + k)?.focus?.({preventScroll:true}); return true; }
      case 'nlrUse': { const x = find(d.at), LB = window.LookBuilder; if (!x || !LB || h.blocked?.()) return true;
        LB.side(x.who === 1 ? 1 : 0); LB.action('lkbUse', {dataset:{at:String(x.at)}}, h); say('ok', T(h, 'nlrOn', {name:x.name})); paint(h); return true; }
      case 'nlrRen': { const x = find(d.at); if (!x) return true; S.ren = String(x.at); S.renText = x.name; S.del = ''; paint(h); const f = document.getElementById('nl-r-ren'); f?.focus?.(); f?.select?.(); return true; }
      case 'nlrRenNo': S.ren = ''; S.renText = ''; paint(h); return true;
      case 'nlrRenOk': { const x = find(d.at || S.ren); if (x && A?.S) { A.S.ren = x.at; A.S.renText = S.renText; window.LookBuilder?.action('lkbRenOk', {dataset:{at:String(x.at)}}, h); }   // (no field #lkb-ren there: its own rename reads renText)
        S.ren = ''; S.renText = ''; paint(h); document.getElementById('nlr-ren')?.focus?.({preventScroll:true}); return true; }
      case 'nlrCode': { const x = find(d.at); if (x) window.LookBuilder?.action('lkbMineCode', {dataset:{at:String(x.at)}}, h); return true; }   // our XO code (rule 14), copied and said by the Look builder
      case 'nlrDel': { const x = find(d.at); if (!x) return true;
        const gone = () => { window.LookBuilder?.action('lkbDel', {dataset:{at:String(x.at)}}, h); favs().delete(String(x.at)); keepFavs(); S.del = ''; say('ok', T(h, 'nlrDeleted', {name:x.name})); paint(h); };
        if (window.AskBox?.ask) { window.AskBox.ask({text:T(h, 'nlrDelAsk', {name:x.name}), ok:h.t('nlrDelete')}, gone, ()=>{}); return true; }
        if (S.del === String(x.at)) gone(); else { S.del = String(x.at); paint(h); } return true; }
      case 'nlrEditor': if (!(cs && window.Studio?.tab?.(cs, 'npc'))) h.open?.(); return true;   // the tab NPC Editor (ui/studio.js tab), else the Look builder
      case 'nlrSlotWho': S.slotWho = ['all', 'f', 'm'].includes(d.id) ? d.id : 'all'; S.msg = null; paint(h); return true;
      case 'nlrLoad': if (h.mySaves) h.mySaves(); else h.render?.(); return true;
      case 'nlrEdit': void editSlot(h, d.who === '1' ? 1 : 0, String(d.slot || '')); return true;
      case 'nlrApply': void applySlot(h, d.who === '1' ? 1 : 0, String(d.slot || '')); return true;
    }
    return false;
  }
  function input(el, h) {
    S.h = h;
    if (el.id === 'nl-r-q') { S.q = String(el.value || '').slice(0, 60); paint(h); return true; }
    if (el.id === 'nl-r-ren') { S.renText = String(el.value || '').slice(0, 40); return true; }
    return false;
  }
  function scrollTo() { const c = typeof document !== 'undefined' ? document.getElementById('nlr-look-' + S.at) : null; c?.scrollIntoView?.({block:'nearest', inline:'center', behavior:'smooth'}); }
  // the line of looks: the wheel moves it sideways, it can be dragged (a drag is no press), the arrow keys go to the next look
  function after(root, h) {
    if (typeof document === 'undefined') return;
    const strip = document.getElementById('nlr-strip');
    if (strip && !strip.dataset.nlrOn) {
      strip.dataset.nlrOn = '1';
      strip.addEventListener('wheel', ev=>{ if (Math.abs(ev.deltaY) <= Math.abs(ev.deltaX) || strip.scrollWidth <= strip.clientWidth) return; strip.scrollLeft += ev.deltaY; ev.preventDefault(); }, {passive:false});
      strip.addEventListener('pointerdown', ev=>{ if (ev.button !== 0 || ev.pointerType === 'touch') return; S.drag = {x:ev.clientX, left:strip.scrollLeft, moved:false}; });
      strip.addEventListener('pointermove', ev=>{ const g = S.drag; if (!g) return; const dx = ev.clientX - g.x; if (Math.abs(dx) > 6) { g.moved = true; strip.classList.add('drag'); } if (g.moved) strip.scrollLeft = g.left - dx; });
      const end = () => { strip.classList.remove('drag'); if (S.drag && !S.drag.moved) S.drag = null; };
      strip.addEventListener('pointerup', end); strip.addEventListener('pointerleave', end);
      strip.addEventListener('click', ev=>{ if (S.drag?.moved) { ev.stopPropagation(); ev.preventDefault(); } S.drag = null; }, true);
      strip.addEventListener('keydown', ev=>{
        if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight' && ev.key !== 'Home' && ev.key !== 'End') return;
        const L = looksList(api()), i = L.findIndex(x=>String(x.at) === S.at); if (!L.length) return;
        const j = ev.key === 'Home' ? 0 : ev.key === 'End' ? L.length - 1 : Math.max(0, Math.min(L.length - 1, i + (ev.key === 'ArrowRight' ? 1 : -1)));
        ev.preventDefault(); ev.stopPropagation(); if (j === i) return;
        S.at = String(L[j].at); S.ren = ''; S.del = ''; S.msg = null; paint(h || S.h); document.getElementById('nlr-strip')?.focus?.({preventScroll:true}); scrollTo();
      });
      const on = document.getElementById('nlr-look-' + S.at);
      if (on && strip.scrollWidth > strip.clientWidth && (on.offsetLeft < strip.scrollLeft || on.offsetLeft + on.offsetWidth > strip.scrollLeft + strip.clientWidth)) strip.scrollLeft = on.offsetLeft - (strip.clientWidth - on.offsetWidth) / 2;
    }
    const ren = document.getElementById('nl-r-ren');
    if (ren && !ren.dataset.nlrOn) {
      ren.dataset.nlrOn = '1';
      ren.addEventListener('keydown', ev=>{ if (ev.key === 'Enter') { ev.preventDefault(); action('nlrRenOk', {dataset:{at:S.ren}}, h || S.h); } else if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); action('nlrRenNo', {dataset:{}}, h || S.h); } });
    }
  }
  window.NpcWardrobe = Object.freeze({tabs, page, action, input, after, paint, _state:S});
})();
