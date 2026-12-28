'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Save to PC (Trial, 2026-12-27; the owner: "when people edit and finish, then they have an option to save it, so it will convert to PC.
// Don't make a section for PC only"). There is no PC section: a PS5 or an Xbox save is edited as ever, and "Save to PC" stands at the end,
// in the bar of Edit save and on the last step beside Send to PS5 and Send to Xbox. Changes not prepared yet are prepared first (app.js
// prepThen). Then one small page (putPage, app.js view pcsave): the save, the PC game folder it goes into (the one saved in last; others can
// be chosen), what it replaces there, Close the game first, and one button. After it (savedPage, view pcsaved): where to load it, Put back.
// The other way: My saves has "Open a PC save" beside "Open a save file". It lists the story saves of the PC game's folder (savesPage); one
// opened there is edited like the others and goes back to the PC (write) or to a PS5 (Save Swap, or as files when no PS5 download is here).
// While it is open ui/xbox.js hands its pages, steps, clicks and ticks here (kept as axo.xbox.where), because the PC game keeps its saves
// in the Xbox form: every Xbox gate of app.js (this PC's clock, no GarlicSaves key, no PSN parts) holds for it too, and neither console is
// lit in the left menu. A copy of all saves is made before every write, and the game must be closed.
// Engine (engine/pccopy.py): POST /api/pccopy {action}: scan, choose, forget and leave answer with state.pcCopy, folder with
// {opened}; open, write and putback start a task pccopy-<action>. The demo (?mock=1&xbox=1) answers with mock.js SaveDemoPc.
// No network, timer or picture of its own; its words: ui/pccopy.locales.js; its looks: ui/pccopy.css.
(() => {
  const WHERE = 'axo.xbox.where';
  // where: 'cloud' or 'pc'; view: a page asked for ('folder', 'saves'); done: 'write' after a Save (the done page), '' else;
  // wrote: the Save's results as they came; back: slots put back since; backing: the slot of the Put back under way;
  // pick: the ticked saves (null: the newest manual save), pickFor: the folder they belong to; picking: the folder window is open;
  // err: the last refused Save or Put back ({code, info}: info.path the folder written to, info.folder one to delete by hand)
  // (Save to PC) slot: the save on its way into the PC game ('' none), target: the PC game folder chosen (''), plan: what it replaces there (the
  // engine's ps5plan), turn: the last question for it; (a PC save for a PS5, as files)
  // tpl: the user's own PS5 save for its account files ('editor', 'none' or a path; '' the default), filesDone: its folder is made
  const S = {where:null, view:'', done:'', wrote:null, back:new Set(), backing:'', pick:null, pickFor:'', want:null, picking:false, err:null, seen:null, leaving:false, demo:null, any:'', anyDone:false,
    began:false, slot:'', target:'', plan:null, turn:0, tpl:'', filesDone:false, putToken:'', chain:null};
  const get = k => { try { return window.localStorage?.getItem(k) ?? null; } catch { return null; } };
  const put = (k, v) => { try { window.localStorage?.setItem(k, v); } catch { /* a private window keeps nothing */ } };
  // read from this PC's storage each time: Astra XO shows this page twice (?part=side and ?part=main), and they share it
  const where = () => { const v = get(WHERE); if (v === 'pc' || v === 'cloud') S.where = v; return S.where ??= 'cloud'; };
  const P = st => (st && st.pcCopy) || {};
  const can = (st, phone) => !phone && P(st).supported === true;        // Windows and the engine's PC part; never on the phone
  const on = (st, phone) => can(st, phone) && where() === 'pc';
  const live = (st, phone) => on(st, phone) && !!window.XboxFlow?.on?.(st, phone);   // and Xbox chosen in the left menu
  const isPc = j => /^pccopy-/.test(String(j?.kind || ''));
  const demoOn = () => /[?&]xbox=1(&|$)/.test(String(window.location?.search || ''));
  const chip = h => `<em class="trial-chip xb-chip">${h.esc(h.t('trialTag'))}</em>`;
  const pct = n => typeof n === 'number' && Number.isFinite(n) ? `${Math.round(n * 10) / 10}%` : '';
  const slotName = (h, slot) => { const m = /^SARC0*(\d+)$/.exec(String(slot || '')); return !m ? String(slot || '') : Number(m[1]) === 15 ? h.t('xbAuto') : h.tv('xbManual', {n:Number(m[1]) + 1}); };
  // the slot of a save open in the editor: engine/pccopy.py gives it as pcSlot (the Autosave opens as memory.dat)
  const pcSlot = s => s?.pcSlot || (/sce_sdmemory$/.test(String(s?.file || '')) ? 'SARC0015' : (/SARC\d{4}/.exec(String(s?.file || '')) || [''])[0]);
  const changes = (h, s) => { const n = (s.changes || []).length; return n === 1 ? h.t('xbChangeOne') : n ? h.tv('xbChanges', {n}) : h.t('xbChanged'); };
  const line = (h, ic, text, cls = '') => `<p class="xb-line ${cls}">${h.icon(ic)}<span>${h.esc(text)}</span></p>`;
  const errWords = (h, code) => h.t('errors')?.[code] || '';
  // the PC copies' own names, shown as a folder's label (engine/pcplaces.py's keys; a key not here shows as it is)
  const RUNNERS = {vodka:'VODKA', victory:'VIctory', 'victory-xmem':'VIctory-xmem', revictory:'ReVIctory', 'revictory-rdna3':'ReVictory-RDNA3', mandy:'Mandy', larp:'LarpCity',
    larpcity:'LarpCity', minixs:'MiniXS', justcity:'JustCity', darner:'Darner', leila:'Leila', revive:'ReVive', darlinglucia:'DarlingLucia', gimmzy:'Gimmzy', kelvaroq:'Kelvaroq',
    palmline:'Palmline', tequila:'TEQUILA', pengvin:'PengVIn', vehicleforge:'VehicleForge'};
  const label = f => [...new Set((f?.runners || []).filter(k => k && k !== 'other').map(k => RUNNERS[String(k).toLowerCase()] || String(k)))].join(' · ');
  const gone = p => !!p.chosen && p.writable === false && p.why === 'pc_no_folder' && !p.open;   // a picked folder that is not there any more
  const folderOf = st => { const p = P(st); return (p.folders || []).find(f => f.path === p.chosen) || (p.chosen ? {path:p.chosen, runners:[], how:'picked', game:p.game !== false} : null); };
  const tail = path => String(path || '').split(/[\\/]+/).filter(Boolean).slice(-2).join('\\');
  const SVG = d => `<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${d}</svg>`;
  const IC = {pc:SVG('<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8"/><path d="M12 16v4"/>'),
    cloud:SVG('<path d="M7 18h10a4 4 0 0 0 .6-7.96A6 6 0 0 0 6.2 9.2 4.4 4.4 0 0 0 7 18Z"/>')};

  // the engine (or, in the demo, mock.js SaveDemoPc) gets one action
  function go(h, body) {
    if (h.mock) { const next = window.SaveDemoPc?.act(h.state(), body); if (next) h.setState(next); return; }
    void h.perform('pccopy', body);
  }
  // the Xbox cloud's saves are given back first when the PC copy is chosen (the engine opens one kind of saves at a time)
  function cloudLeave(h) {
    if (h.mock) { const next = window.SaveDemoXbox?.act(h.state(), {action:'leave'}); if (next) h.setState(next); return; }
    void h.perform('xbox', {action:'leave'});
  }
  const ask = (h, text, ok, yes) => { if (window.AskBox) window.AskBox.ask({text, ok}, yes); else if (window.confirm?.(text)) yes(); };

  // ---- the saves ticked to open: one folder of saves (provider) at a time; at first the newest manual save that can be opened (the
  // game writes over the Autosave while it runs, and the edit page says to edit a normal save), the Autosave only when there is none ----
  const key = r => `${r.provider || ''}|${r.slot}`;
  function ticked(st) {
    const p = P(st), rows = (p.saves || []).filter(r => r.editable);
    if (S.want && same(S.want.folder, p.chosen)) {         // My saves' "Open a save file" pointed at this one
      const w = rows.find(r => r.slot === S.want.slot);
      S.want = null; S.pickFor = String(p.chosen || ''); S.pick = w ? new Set([key(w)]) : null;
    }
    if (S.pickFor !== String(p.chosen || '')) { S.pick = null; S.pickFor = String(p.chosen || ''); }   // another folder: its own ticks
    if (S.pick === null) { const best = [...rows].sort((a, b) => (a.slot === 'SARC0015') - (b.slot === 'SARC0015') || (Number(b.time) || 0) - (Number(a.time) || 0))[0]; return best ? [best] : []; }
    return rows.filter(r => S.pick.has(key(r)));
  }

  // the left menu: the PC copy in the PS5's place
  function card(h) {
    const p = P(h.state()), f = folderOf(h.state()), what = label(f) || (f ? tail(f.path) : '');
    return `<div class="side-group"><div class="side-title">${h.esc(h.t('device'))}</div><div class="side-card xb-card pcc-card"><div class="console-row">${IC.pc}<div><strong>${h.esc(h.t('pccPc'))} ${chip(h)}</strong>${what ? `<small>${h.esc(what)}</small>` : ''}</div></div>`
      + `<span class="chip ${p.chosen ? 'ok' : ''}"><span class="dot"></span>${h.esc(h.t(p.chosen ? 'pccFound' : 'pccNotFound'))}</span></div></div>`;
  }

  // ---- the pages: Your PC copy, Your saves, the editor (app.js), Save to your PC copy, Saved ----
  function page(h) {
    const p = P(h.state());
    if (S.view === 'files') return filesPage(h);
    if (S.view === 'folder' || !p.chosen || gone(p)) return folderPage(h);
    if (S.done && S.view !== 'saves') return savedPage(h);
    if (S.view === 'saves' || !p.open) return savesPage(h);
    return '';                         // the PC saves are open: the editor's own Edit page, then send()
  }
  const send = h => S.done ? savedPage(h) : savePage(h);
  // the game open or closed (engine: running true, false, or null when it can't tell)
  const gameLine = (h, p) => p.running === true ? line(h, 'alert', h.t('pccRunning'), 'xb-warn pcc-game') : p.running === false ? line(h, 'check', h.t('pccClosed'), 'muted small pcc-game')
    : line(h, 'info', h.t('pccRunningUnknown'), 'muted small pcc-game');
  const cant = (h, p) => p.writable === false && p.why && p.why !== 'pc_copy_only' && errWords(h, p.why) ? line(h, 'lock', errWords(h, p.why), 'muted small pcc-cant') : '';
  // the Save or Put back the engine refused last: its words, and where (the folder written to, or the one to delete by hand)
  function lastErr(h) {
    const e = S.err, i = e?.info || {}, hand = e?.code === 'pc_not_removed', at = hand ? i.folder : i.path;
    if (!e || !errWords(h, e.code)) return '';
    const inAlready = (e.inAlready || []).length ? `<small class="pcc-lasterr-in">${h.esc(h.tv('pccPsvAlready', {names:e.inAlready.map(s => slotName(h, s)).join(', ')}))}</small>` : '';   // a put that stopped half way
    return `<div class="banner warn pcc-lasterr" role="alert">${h.icon('alert')}<span>${h.esc(errWords(h, e.code))}${at ? `<small class="pcc-lasterr-at">${h.esc(h.t(hand ? 'pccHandDelete' : 'pccWhere'))} <code class="pcc-path">${h.esc(at)}</code></small>` : ''}${inAlready}</span></div>`;
  }
  function folderPage(h) {
    const st = h.state(), p = P(st), off = h.blocked() || S.picking, lost = gone(p);
    const list = [...(p.chosen && !(p.folders || []).some(f => f.path === p.chosen) ? [{path:p.chosen, runners:[], how:'picked', game:p.game !== false}] : []), ...(p.folders || [])];   // the chosen one, also when it is gone
    const head = h.heading(h.t('pccFolderTitle'), h.t('pccFolderDesc'), 0);
    const rows = list.map(f => { const used = f.path === p.chosen;
      return `<li class="xb-save pcc-folder${used ? ' on' : ''}"><span class="xb-save-ic" aria-hidden="true">${h.icon('folder')}</span><span class="xb-save-t"><b>${h.esc(label(f) || h.t('pccPc'))}${used ? ` <em class="pcc-tag">${h.esc(h.t('pccInUse'))}</em>` : ''}</b>`
        + `<code class="pcc-path">${h.esc(f.path)}</code><small>${h.esc([h.t(f.how === 'picked' ? 'pccHowPicked' : 'pccHowFound'), f.game === false && !(used && lost) ? h.t('pccCopyNote') : ''].filter(Boolean).join(' · '))}</small></span>`
        + (used ? '' : h.button(h.t('pccUse'), 'xbPcUse', 'ghost small-btn', off, `data-folder="${h.esc(f.path)}"`)) + `</li>`; }).join('');
    const found = list.length ? `<p class="pcc-sub" id="pcc-folders-t">${h.esc(h.t('pccFolders'))}</p><ul class="xb-saves pcc-folders" id="pcc-folders" aria-labelledby="pcc-folders-t">${rows}</ul>` : line(h, 'alert', h.t('pccNone'), 'xb-warn pcc-none');
    const main = p.chosen && !lost ? h.button(h.t('pccToSaves') + ' →', 'xbPcSaves', 'primary', off) : h.button(h.t('pccPick'), 'xbPcPick', 'primary', off);
    const more = `<div class="actions xb-more">${p.chosen && !lost ? h.button(h.t('pccPick'), 'xbPcPick', 'ghost small-btn', off) : ''}${h.button(h.t('pccScan'), 'xbPcScan', 'ghost small-btn', off)}`
      + `${list.some(f => f.how === 'picked') ? h.button(h.t('pccForget'), 'xbPcForget', 'ghost small-btn', off) : ''}</div>`;
    return head + `<div class="card-body xb-page pcc-page">${found}${cant(h, p)}${p.chosen && !lost ? gameLine(h, p) : ''}<div class="actions">${main}</div>${line(h, 'info', h.t('pccPickHint'), 'muted small pcc-hint')}${more}${h.logs()}</div>`;
  }
  // where the saves are: the folder's label (VODKA ...), its path, the Trial chip, and Change folder (not while saving into it)
  function at(h, p, off, change = true, path = p.chosen) {
    const f = folderOf(h.state());
    return `<div class="pcc-at">${IC.pc}<span class="pcc-at-t"><b>${h.esc(label(f) || h.t('pccPc'))} ${chip(h)}</b><code class="pcc-path">${h.esc(path || '')}</code></span>${change ? h.button(h.t('pccChange'), 'xbPcFolders', 'ghost small-btn', off) : ''}</div>`;
  }
  // one save: its tick, name, slot, %, time saved and version; why it can't be opened; a newer version the game may be writing
  function row(h, r, i, ticks, off) {
    const name = slotName(h, r.slot), meta = [name, pct(r.percent), Number(r.time) > 0 ? h.when(r.time) : '', r.version != null ? h.tv('pccVer', {n:r.version}) : ''].filter(Boolean).join(' · ');
    const own = /^pc_/.test(String(r.why || '')) ? errWords(h, r.why) : '';           // the engine's short reasons are shown as they are (small)
    const why = r.editable ? '' : `<small class="pcc-why">${h.icon('lock')}<span>${h.esc(own || h.t('pccCantOpen'))}${r.why ? ` <code>${h.esc(r.why)}</code>` : ''}</span></small>`;
    const torn = r.newerTorn ? `<small class="pcc-torn">${h.icon('alert')}<span>${h.esc(h.t('pccTorn'))}</span></small>` : '';
    const on = ticks.has(key(r));
    return `<li class="xb-save pcc-save${r.editable ? '' : ' off'}${on ? ' on' : ''}"><label class="pcc-tick"><input type="checkbox" id="xb-pc-slot-${i}" data-slot="${h.esc(r.slot)}" data-prov="${h.esc(r.provider || '')}" ${on ? 'checked' : ''} ${off || !r.editable ? 'disabled' : ''}>`
      + `<span class="xb-save-t"><b>${h.esc(r.title || name)}</b><small>${h.esc(meta)}</small>${why}${torn}</span></label></li>`;
  }
  function savesPage(h) {
    const st = h.state(), p = P(st), off = h.blocked(), rows = p.saves || [], ticks = new Set(ticked(st).map(key)), n = ticks.size;
    const head = h.heading(h.t('pccSavesTitle'), h.t('pccSavesDesc'), 1);
    const list = rows.length ? `<ul class="xb-saves pcc-saves" id="pcc-saves">${rows.map((r, i) => row(h, r, i, ticks, off)).join('')}</ul>` : line(h, 'alert', h.t('pccNoSaves'), 'xb-warn pcc-nosaves');
    const names = xs => (xs || []).map(s => slotName(h, s)).join(', ');
    const legacy = (p.legacy || []).length ? `<p class="xb-line xb-warn pcc-legacy">${h.icon('alert')}<span>${h.esc(h.t('pccLegacy'))} <small>${h.esc(names(p.legacy))}</small></span></p>` : '';
    const damaged = (p.damaged || []).length ? `<p class="xb-line xb-warn pcc-damaged">${h.icon('alert')}<span>${h.esc(h.t('pccDamaged'))} <small>${h.esc(names(p.damaged))}</small></span></p>` : '';
    const now = p.open ? `<p class="xb-line pcc-opennow">${h.icon('edit')}<span>${h.esc(h.t('pccOpenNow'))} <b>${h.esc(names(p.open.slots))}</b></span></p>` : '';
    const main = (p.open ? h.button(h.t('xbBackEdit') + ' →', 'xbPcEdit', 'primary', off) + h.button(h.t('pccOpen'), 'xbPcOpen', 'ghost', off || !n) : h.button(h.t('pccOpen') + ' →', 'xbPcOpen', 'primary', off || !n))
      + (!n && rows.some(r => r.editable) ? `<span class="muted small" id="pcc-tick-why">${h.esc(h.t('pccTickFirst'))}</span>` : '');
    const keyNote = !p.keys && n && !p.open ? line(h, 'key', h.t('xbKeyNote'), 'muted small xb-keynote') : '';
    const more = `<div class="actions xb-more">${h.button('← ' + h.t('msName'), 'xbPcMineBack', 'ghost small-btn', off)}${h.button(h.t('pccScan'), 'xbPcScan', 'ghost small-btn', off)}${h.button(h.t('pccGameFolder'), 'xbPcFolder', 'ghost small-btn', off, 'data-which="saves"')}</div>`;
    return head + `<div class="card-body xb-page pcc-page">${at(h, p, off)}${p.game === false && !gone(p) ? line(h, 'info', h.t('pccCopyNote'), 'muted small pcc-copy') : cant(h, p)}${now}${list}${legacy}${damaged}`
      + `<div class="actions">${main}</div>${keyNote}${more}${h.logs()}</div>`;
  }
  // the edit page: whose saves these are, that nothing goes before Save to my PC copy
  const editLine = h => { const lbl = label(folderOf(h.state()));
    return `<div class="banner info xb-editline pcc-editline" role="status">${IC.pc}<span><strong>${h.esc(h.t('pccEditAs'))}</strong>${lbl ? ` <em class="pcc-tag">${h.esc(lbl)}</em>` : ''} ${h.esc(h.t('pccEditStay'))}</span>${chip(h)}</div>`; };
  function savePage(h) {
    const st = h.state(), p = P(st), off = h.blocked(), mods = (st.slots || []).filter(s => s.modified);
    const head = h.heading(h.t('pccSaveTitle'), h.t('pccSaveDesc'), 3);
    const list = mods.length ? `<ul class="xb-saves xb-up" id="pcc-up">${mods.map(s => `<li class="xb-save"><span class="xb-save-ic" aria-hidden="true">${h.icon('save')}</span><span class="xb-save-t"><b>${h.esc(s.subtitle || slotName(h, pcSlot(s)) || s.file)}</b>`
      + `<small>${h.esc([slotName(h, pcSlot(s)), changes(h, s)].filter(Boolean).join(' · '))}</small></span></li>`).join('')}</ul>` : line(h, 'info', h.t('pccNothing'), 'muted pcc-nothing');
    // Save can't write here (a copy, an app package): why, in the engine's words; the game open: close it first
    const stop = p.writable === false ? `<div class="banner warn pcc-stop" role="alert">${h.icon('lock')}<span>${h.esc(errWords(h, p.why) || errWords(h, 'pc_write_failed'))}</span></div>` : '';
    const close = `<div class="banner warn xb-close pcc-close" role="alert">${h.icon('alert')}<span>${h.esc(h.t(p.running === true ? 'pccRunning' : p.running === false ? 'pccCloseFirst' : 'pccRunningUnknown'))}</span></div>`;
    const copy = line(h, 'shield', h.tv('pccBackupFirst', {folder:p.backups || '…'}), 'muted small pcc-backup');
    const shut = off || !mods.length || p.writable === false || p.running === true;
    return head + `<div class="card-body xb-page pcc-page">${p.chosen || p.open?.root ? at(h, p, off, false, p.open?.root || p.chosen) : ''}${lastErr(h)}${list}${stop}${close}${copy}`
      + `<div class="actions">${h.button('← ' + h.t('xbBackToEdit'), 'editAgain', 'ghost back-btn', off)}${h.button(h.t('xbUndo'), 'xbPcUndo', 'ghost', off)}${h.button(h.t('pccSave') + ' →', 'xbPcSave', 'primary', shut)}</div>`
      + `<div class="actions xb-more">${p.running === true ? h.button(h.t('pccScan'), 'xbPcScan', 'ghost small-btn', off) : ''}${p.open ? h.button(h.t('pccAnyBtn'), 'xbPcAnyOpen', 'ghost small-btn', off) + h.button(h.t('pccFilesBtn'), 'xbPcFiles', 'ghost small-btn', off) : ''}</div>`
      + `${h.logs()}</div>`;
  }
  // after a Save: each save's new version (and the one before), Put back for each, the copy kept first, the Load menu
  function donePage(h) {
    const st = h.state(), p = P(st), off = h.blocked(), res = (S.wrote || p.lastWrite || {}).results || [];
    const head = h.heading(h.t('pccDoneTitle'), h.t('pccDoneDesc'), 3);
    const rows = res.map(r => { const back = S.back.has(r.slot), name = slotName(h, r.slot);
      const ver = r.version == null ? '' : r.previous == null ? h.tv('pccVer', {n:r.version}) : h.tv('pccVerFromTo', {from:r.previous, to:r.version});
      const empty = r.fromPs5 && r.previous == null;      // a PS5 save into a slot that had none: Put back makes it empty again
      return `<li class="xb-save pcc-done-row${back ? ' back' : ''}"><span class="xb-save-ic" aria-hidden="true">${h.icon(back ? 'undo' : 'check')}</span><span class="xb-save-t"><b>${h.esc(r.title || name)}</b><small>${h.esc([name, ver].filter(Boolean).join(' · '))}</small>`
        + `${back ? `<small class="pcc-ok">${h.esc(h.t(empty ? 'pccIsEmpty' : 'pccIsBack'))}</small>` : ''}</span>${back ? '' : h.button(h.t('pccPutBack'), 'xbPcPutBack', 'ghost small-btn', off, `data-slot="${h.esc(r.slot)}"${empty ? ' data-empty="1"' : ''}`)}</li>`; }).join('');
    // a PS5 save keeps its own time, so the game's Continue may start a newer one (the line above says Load already: only why)
    const load = res.some(r => r.fromPs5 && !r.edited) ? line(h, 'info', h.t('pccPsvLoadWhy'), 'muted small pcc-loadnote') : '';
    const kept = [...new Set(res.map(r => r.backup).filter(Boolean))], where = kept.length ? kept : [p.backups].filter(Boolean);
    const copy = `<div class="pcc-kept">${line(h, 'shield', h.t('pccBackupAt'), 'muted small')}${where.map(b => `<code class="pcc-path">${h.esc(b)}</code>`).join('')}</div>`;
    const mine = live(st, h.phone);                       // a PC save was edited: its list and folder; else the PS5 or Xbox save is still open
    const lead = !mine ? h.button(h.t('xbBackEdit') + ' →', 'xbPcBackEdit', 'primary', off) : p.open ? h.button(h.t('xbBackEdit') + ' →', 'xbPcEdit', 'primary', off) : '';
    return head + `<div class="card-body xb-page pcc-page">${lastErr(h)}<div class="xb-done" role="status">${h.icon('check')}<strong>${h.esc(h.t('pccDoneLine'))}</strong>${chip(h)}</div>`
      + (rows ? `<ul class="xb-saves pcc-done" id="pcc-done">${rows}</ul>` : '') + load + copy
      + `<div class="actions">${mine ? h.button(h.t('pccToSaves'), 'xbPcSaves', p.open ? 'ghost' : 'primary', off) : ''}${lead}</div>`
      + `<div class="actions xb-more">${h.button(h.t('pccBackups'), 'xbPcFolder', 'ghost small-btn', off, 'data-which="backups"')}${mine ? h.button(h.t('pccGameFolder'), 'xbPcFolder', 'ghost small-btn', off, 'data-which="saves"') : ''}</div>${h.logs()}</div>`;
  }

  // ---- Save to PC: the page before it (app.js view pcsave), for the PS5 or Xbox save that is open ----
  // the PC game folders a save can go into (the engine: the one saved in last first); the one chosen here, else the first that can be written
  const targetOf = p => { const ts = (p.targets || []).filter(x => x.writable); return ts.find(x => x.path === S.target) || ts[0] || null; };
  const putRow = p => (p.ps5?.saves || []).find(r => r.slot === S.slot) || null;
  const planOf = p => { const t = targetOf(p), n = S.plan; return n?.token && t && n.folder === t.path && (n.rows || []).some(r => r.slot === S.slot) ? n : null; };
  function putPage(h) {
    const st = h.state(), p = P(st), off = h.blocked() || S.picking, r = putRow(p), any = S.any, tgt = any ? null : targetOf(p), plan = any ? null : planOf(p), ts = p.targets || [];
    const head = h.heading(h.t('pccBarToPc'), h.t(any ? 'pccAnyNote' : 'pccPutD'), 3), back = h.button('← ' + h.t('xbBackToEdit'), 'xbPcBackEdit', 'ghost back-btn', off);
    if (!r) return head + `<div class="card-body xb-page pcc-page pcc-put">${lastErr(h)}${line(h, 'alert', errWords(h, 'pc_ps5_none'), 'xb-warn')}<div class="actions">${back}</div>${h.logs()}</div>`;
    const name = slotName(h, r.slot), meta = [name, pct(r.percent), r.edited ? h.t('pccEdited') : ''].filter(Boolean).join(' · ');
    const save = `<ul class="xb-saves" id="pcc-put"><li class="xb-save on"><span class="xb-save-ic" aria-hidden="true">${h.icon('save')}</span><span class="xb-save-t"><b>${h.esc(r.title || name)} ${chip(h)}</b><small>${h.esc(meta)}</small></span></li></ul>`;
    // 2026-12-28 (Trial; a player: "save it to any folder we choose, and then we can transfer it across ourselves"): a folder that is not the game's own
    const own = any ? `<li class="xb-save pcc-folder on" id="pcc-any"><span class="xb-save-ic" aria-hidden="true">${h.icon('folder')}</span><span class="xb-save-t"><b>${h.esc(h.t('pccAnyRow'))} <em class="pcc-tag">${h.esc(h.t('pccInUse'))}</em></b>`
      + `<code class="pcc-path">${h.esc(any)}</code></span></li>` : '';
    const into = ts.length || own ? `<p class="pcc-sub" id="pcc-into-t">${h.esc(h.t(any ? 'pccWhere' : 'pccPsvInto'))}</p><ul class="xb-saves pcc-folders" id="pcc-into" aria-labelledby="pcc-into-t">${own}${ts.map(f => { const used = tgt && f.path === tgt.path;
      const m = [f.lastSaved > 0 ? h.tv('pccLastSaved', {when:h.when(f.lastSaved)}) : '', f.writable ? '' : errWords(h, f.why)].filter(Boolean).join(' · ');
      return `<li class="xb-save pcc-folder${used ? ' on' : ''}"><span class="xb-save-ic" aria-hidden="true">${h.icon('folder')}</span><span class="xb-save-t"><b>${h.esc(label(f) || h.t('pccPc'))}${used ? ` <em class="pcc-tag">${h.esc(h.t('pccInUse'))}</em>` : ''}</b>`
        + `<code class="pcc-path">${h.esc(f.path)}</code>${m ? `<small>${h.esc(m)}</small>` : ''}</span>${used || !f.writable ? '' : h.button(h.t('pccUse'), 'xbPcTarget', 'ghost small-btn', off, `data-folder="${h.esc(f.path)}"`)}</li>`; }).join('')}</ul>`
      : line(h, 'alert', h.t('pccPsvNoPlace'), 'xb-warn pcc-none');
    const does = (plan?.rows || []).filter(x => x.slot === S.slot).map(x => line(h, 'info', x.replaces ? h.tv('pccPlanReplace', {name, title:x.replaces.title || name, n:x.replaces.version}) : h.tv('pccPlanNew', {name}), 'pcc-does')).join('');
    const close = tgt ? `<div class="banner warn xb-close pcc-close" role="alert">${h.icon('alert')}<span>${h.esc(h.t(p.running === true ? 'pccRunning' : p.running === false ? 'pccPsvClose' : 'pccRunningUnknown'))}</span></div>` : '';
    const copy = tgt ? line(h, 'shield', h.tv('pccBackupFirst', {folder:p.backups || '…'}), 'muted small pcc-backup') : '';
    return head + `<div class="card-body xb-page pcc-page pcc-put">${lastErr(h)}${save}${into}${does}${close}${copy}`
      + `<div class="actions">${back}${any ? h.button(h.t('pccBarToPc') + ' →', 'xbPcPutAny', 'primary', off) : tgt ? h.button(h.t('pccBarToPc') + ' →', 'xbPcPut', 'primary', off || !plan || p.running === true) : h.button(h.t('pccPick'), 'xbPcPutPick', 'primary', off)}</div>`
      + `<div class="actions xb-more">${tgt || any ? h.button(h.t('pccPick'), 'xbPcPutPick', 'ghost small-btn', off) : ''}${h.button(h.t('pccScan'), 'xbPcPutScan', 'ghost small-btn', off)}</div>${line(h, 'info', h.t('pccAnyHint'), 'muted small pcc-anyhint')}`
      + `${!p.keys ? line(h, 'key', h.t('xbKeyNote'), 'muted small xb-keynote') : ''}${h.logs()}</div>`;
  }
  const savedPage = h => S.anyDone ? anyDonePage(h) : donePage(h);
  // 2026-12-28 the save is in the user's own folder: where, how it gets into the game, and that it is a backup
  function anyDonePage(h) {
    const st = h.state(), p = P(st), off = h.blocked(), last = p.lastPcFiles || {}, mine = live(st, h.phone), names = (last.slots || []).map(s => slotName(h, s.slot)).join(', ');
    const step = (n, words) => `<li><b aria-hidden="true">${n}</b><span>${h.esc(words)}</span></li>`;
    return h.heading(h.t('pccAnyDoneT'), h.t('pccAnyDoneD'), 3) + `<div class="card-body xb-page pcc-page pcc-anydone">${lastErr(h)}<div class="xb-done" role="status">${h.icon('check')}<strong>${h.esc([names, h.t('pccAnyDoneT')].filter(Boolean).join(': '))}</strong>${chip(h)}</div>`
      + `<code class="pcc-path" id="pcc-any-at">${h.esc(last.folder || '')}</code><ol class="pcc-how" id="pcc-how">${step(1, h.t('pccAnyClose'))}${step(2, h.t('pccAnyCopy'))}${step(3, h.tv('pccAnyLoad', {name:names || '…'}))}</ol>`
      + `<p class="xb-line muted small pcc-vodka">${h.icon('info')}<span>${h.esc(h.t('pccAnyVodka'))} <code class="pcc-path">%APPDATA%\\app.skuza.vodka\\data</code></span></p>${line(h, 'shield', h.tv('pccAnyBackup', {mine:h.t('msName'), open:h.t('pccMine')}), 'muted small pcc-anybackup')}`
      + `<div class="actions">${h.button(h.t('pccFilesOpen'), 'xbPcFolder', 'primary', off, 'data-which="pcfiles"')}${h.button(h.t('xbBackEdit') + ' →', mine ? 'xbPcEdit' : 'xbPcBackEdit', 'ghost', off)}</div>${h.logs()}</div>`;
  }
  // what the save would replace in the folder chosen: asked beside the page's own tasks (h.request, not h.perform: this runs while the page
  // still takes in the answer before it, and it would send nothing then). A refusal shows on this page
  async function planNow(h) {
    const p = P(h.state()), tgt = targetOf(p), turn = ++S.turn;
    S.plan = null;
    if (!putRow(p) || !tgt || S.any) { h.render(); return; }
    const body = {action:'ps5plan', token:p.ps5.token, folder:tgt.path, slots:[S.slot]};
    if (h.mock) { const next = window.SaveDemoPc?.act(h.state(), body); S.plan = P(next).plan || null; if (next) h.setState(next); h.render(); return; }
    try { const r = await h.request('pccopy', body); if (turn !== S.turn) return; S.plan = r?.plan || null; }
    catch (e) { if (turn !== S.turn) return; S.err = {code:String(e?.code || ''), info:e?.info && typeof e.info === 'object' ? e.info : null}; }
    h.render();
  }
  // Save to PC pressed: the save open is read (with its prepared changes), then its page
  function toPc(h) {
    const slot = slotFromFile(shownSlot(h));
    if (!slot || !canPut(h)) return;
    S.err = null; S.slot = slot; S.anyDone = false; S.chain = {kind:'toPc', slot};
    go(h, {action:'ps5source', from:xbLive(h) ? 'xbox' : 'editor'});
  }
  // Save for a PS5: which saves, the user's own PS5 save for its account files, then the folder; after it, where the files are
  const tplOf = p => S.tpl || (p.ps5Editor ? 'editor' : 'none');
  function filesPage(h) {
    const st = h.state(), p = P(st), off = h.blocked() || S.picking, head = h.heading(h.t('pccFilesTitle'), h.t('pccFilesDesc'), 3);
    const back = h.button('← ' + h.t('xbBack'), 'xbPcToSave', 'ghost small-btn', off);
    const lf = p.lastFiles;
    if (S.filesDone && lf?.folder) {
      const imp = lf.import ? line(h, 'check', h.tv('pccFilesImp', {folder:lf.title || ''}), 'pcc-files-imp') : line(h, 'info', h.t('pccFilesNoImp'), 'muted small pcc-files-imp');
      return head + `<div class="card-body xb-page pcc-page pcc-files">${lastErr(h)}<div class="xb-done" role="status">${h.icon('check')}<strong>${h.esc(h.t('pccFilesDoneT'))}</strong>${chip(h)}</div>`
        + `<code class="pcc-path" id="pcc-files-at">${h.esc(lf.folder)}</code>${line(h, 'check', h.t('pccFilesDec'), 'pcc-files-dec')}${imp}${line(h, 'info', h.t('pccFilesSwapHint'), 'muted small')}`
        + `<div class="actions">${h.button(h.t('pccFilesOpen'), 'xbPcFolder', 'primary', off, 'data-which="files"')}${h.button(h.t('pccFilesSwap'), 'xbPcFilesSwap', 'ghost', off)}</div>`
        + `<div class="actions xb-more">${back}</div>${h.logs()}</div>`;
    }
    const names = (p.open?.slots || []).map(s => slotName(h, s) + ((p.open?.changed || []).includes(s) ? ' (' + h.t('pccEdited') + ')' : ''));
    const tpl = tplOf(p), b = (id, words, more = '') => h.button(words, 'xbPcTpl', tpl === id || (id === 'pick' && !['editor', 'none'].includes(tpl)) ? 'primary small-btn' : 'ghost small-btn', off, `data-tpl="${id}"${more}`);
    const pickedTpl = !['editor', 'none'].includes(tpl) ? `<code class="pcc-path">${h.esc(tpl)}</code>` : '';
    return head + `<div class="card-body xb-page pcc-page pcc-files">${lastErr(h)}<p class="pcc-sub">${h.esc(h.t('pccFilesWhich'))} ${chip(h)}</p>${line(h, 'save', names.join(', ') || '…', 'pcc-files-which')}`
      + `<p class="pcc-sub" id="pcc-tpl-t">${h.esc(h.t('pccFilesAcc'))}</p><div class="actions" role="group" aria-labelledby="pcc-tpl-t">${p.ps5Editor ? b('editor', h.t('pccPsvEditor')) : ''}${b('pick', h.t('pccFilesAccPick'))}${b('none', h.t('pccFilesAccNone'))}</div>${pickedTpl}`
      + `${line(h, 'info', h.t('pccFilesWhy'), 'muted small pcc-hint')}<div class="actions">${h.button(h.t('pccFilesGo') + ' →', 'xbPcFilesGo', 'primary', off || !names.length)}</div>`
      + `${!p.keys ? line(h, 'key', h.t('xbKeyNote'), 'muted small xb-keynote') : ''}<div class="actions xb-more">${back}</div>${h.logs()}</div>`;
  }
  // the folder window of this PC (as Choose folder): its answer, or '' (the demo answers with mock.js)
  async function pickPath(h) {
    if (h.mock) return window.SaveDemoPc?.pick?.() || '';
    S.picking = true; h.render();
    let r = null;
    try { r = await h.request('pick_folder', {}); }
    catch (e) { h.toast(errWords(h, e?.code) || errWords(h, 'request_failed'), 'error'); }
    finally { S.picking = false; }
    h.render();
    return r?.path ? String(r.path) : '';
  }
  // Choose folder on Save to PC: the game's own folder is used as such, any other one simply gets the save (nothing is refused any more)
  async function putPick(h) {
    const path = await pickPath(h);
    if (!path) return;
    let r = null;
    try { r = h.mock ? window.SaveDemoPc?.place?.(path) : await h.request('pccopy', {action:'place', path}); } catch { r = null; }
    S.err = null; S.pick = null;
    if (!r?.game) { S.any = path; S.plan = null; h.render(); return; }
    S.any = ''; S.target = path;
    if (h.mock) { go(h, {action:'choose', folder:path}); void planNow(h); return; }
    await h.perform('pccopy', {action:'choose', folder:path});
    S.target = P(h.state()).chosen || path; void planNow(h);
  }
  // an open PC save (with its edits) into any folder: from its Save page
  async function anyOpen(h) {
    const dest = await pickPath(h);
    if (!dest) return;
    S.err = null; S.anyDone = false; go(h, {action:'pcfiles', source:'open', dest, fetchKeys:true});
  }
  async function filesGo(h) {
    const st = h.state(), p = P(st), dest = await pickPath(h);
    if (!dest) return;
    S.err = null; S.filesDone = false; go(h, {action:'ps5files', source:'open', dest, template:tplOf(p), fetchKeys:true});
  }

  // ---- the end of editing: the buttons of Edit save's bar, and the line on the last step (Send to PS5, Send to Xbox) ----
  const xbLive = h => !!window.XboxFlow?.on?.(h.state(), h.phone);
  const shownSlot = h => h.slot?.() || null;
  const slotFromFile = s => s?.pcSlot || (/sce_sdmemory$/.test(String(s?.file || '')) ? 'SARC0015' : (/SARC\d{4}/.exec(String(s?.file || '')) || [''])[0]);
  // a PS5 or an Xbox save is open (a PC save has its own way back)
  const canPut = h => { const st = h.state(); return can(st, h.phone) && !P(st).open && !!shownSlot(h) && (xbLive(h) ? st.xboxCloud?.open === true : st.hasSession === true); };
  function barButtons(h) {
    const st = h.state(), p = P(st), off = h.blocked();
    if (live(st, h.phone) && p.open && shownSlot(h))                 // a PC save open: back to the PC, or to a PS5
      return h.button(h.t('pccBarToPc'), 'xbPcBarSave', 'ghost small-btn pcc-bar', off || !(st.readyToUpload || h.changeCount())) + h.button(h.t('pccBarToPsv'), 'xbPcBarToPsv', 'ghost small-btn pcc-bar', off);
    return canPut(h) ? h.button(h.t('pccBarToPc'), 'xbPcBarToPc', 'ghost small-btn pcc-bar', off) : '';
  }
  const lastStep = h => canPut(h) ? `<div class="pcc-or" id="pcc-or"><span>${h.esc(h.t('pccOr'))}</span>${h.button(h.t('pccBarToPc'), 'xbPcBarToPc', 'ghost small-btn', h.blocked())}</div>` : '';
  async function swapAsk(h) {
    const slot = slotFromFile(shownSlot(h)), body = {action:'ps5swapplan', slot, fetchKeys:true};
    if (h.mock) { const next = window.SaveDemoPc?.act(h.state(), body); if (next) h.setState(next); } else await h.perform('pccopy', body);
    const sp = P(h.state()).swapPlan;
    if (!sp?.token || sp.slot !== slot) return;
    if (!sp.ps5) { S.view = 'files'; S.filesDone = false; h.leaveViews(); h.render(); return; }    // no PS5 download here: as files
    const text = [h.tv('pccSwapAsk', {name:slotName(h, slot)}), sp.mods?.length ? h.tv('pccSwapMods', {cars:sp.mods.join(', ')}) : ''].filter(Boolean).join('\n');
    ask(h, text, h.t('pccSwapOk'), () => { S.err = null; S.chain = {kind:'toPs5', slot}; go(h, {action:'ps5swap', token:sp.token, confirmed:true, fetchKeys:true}); });
  }
  // changes not prepared yet go along: they are prepared first (app.js; the demo and an older host go on at once)
  const prepared = (h, run) => h.prepThen ? void h.prepThen(run) : run();

  // ---- My saves: Open a PC save. The page before it (PS5 or Xbox) comes back when the PC saves are closed ----
  const WAS = 'axo.xbox.was';
  function mine(h) { if (where() !== 'pc') put(WAS, xbLive(h) ? 'xbox' : 'ps5'); h.plat?.('xbox'); setWhere(h, 'pc'); S.view = P(h.state()).open ? '' : 'saves'; h.leaveViews(); h.render(); }
  // "Open a save file" met a save of the PC game: its folder is chosen and its list opens, with that save ticked
  const same = (a, b) => !!a && String(a).toLowerCase() === String(b || '').toLowerCase();
  async function openAt(h, at) {
    if (!at?.folder || !can(h.state(), h.phone)) return false;
    // the folder first: the page looks for the folders anew when it opens, and another task beside that look would be dropped
    try { await h.request('pccopy', {action:'choose', folder:at.folder}); } catch { return false; }
    mine(h); S.view = 'saves'; S.want = at.slot ? {folder:at.folder, slot:at.slot} : null; h.render(); return true;
  }
  function mineBack(h) { const was = get(WAS) === 'xbox' ? 'xbox' : 'ps5'; setWhere(h, 'cloud'); if (was === 'ps5') h.plat?.('ps5'); h.toView?.('mysaves'); }

  // ---- the steps of the left menu and the top: 0 Your PC copy, 1 Your saves, 2 Edit save, 3 Save to your PC copy ----
  function step(st) {
    const p = P(st), j = st?.job || {};
    if (j.status === 'running') return ({'pccopy-open':1, 'pccopy-write':3, 'pccopy-putback':3, 'xbox-undo':2, patch:2, 'pccopy-ps5files':3, 'pccopy-ps5swap':3})[j.kind] ?? (S.done ? 3 : p.open ? 2 : 1);
    if (S.view === 'files') return 3;
    if (S.view === 'folder' || !p.chosen || gone(p)) return 0;
    if (S.done && S.view !== 'saves') return 3;
    if (S.view === 'saves' || !p.open) return 1;
    return st.readyToUpload ? 3 : 2;
  }
  function canGo(st, i) {
    const p = P(st);
    if (i === 0) return true;                             // the folder, or the Xbox cloud
    if (i === 1) return !!p.chosen && !gone(p);
    if (i === 2) return !!p.open;                         // after a Save too: the saved save is the one in the editor
    return i === 3 && (!!S.done || (!!p.open && !!st.readyToUpload));
  }
  function goStep(h, i) {
    S.view = i === 0 ? 'folder' : i === 1 ? 'saves' : '';
    S.filesDone = false;
    if (i === 2) S.done = '';
    h.toEdit(i === 2);
  }
  // "Next": one plain line for every state of the PC copy (null: no line)
  function coach(h) {
    const st = h.state(), p = P(st), j = st.job || {}, t = k => h.t(k);
    if (h.running()) return ['clock', h.stage(j.stage) || t('xbWorking'), isPc(j) ? t('xbCoachWait') : ''];
    if (S.view === 'files') return S.filesDone ? ['check', t('pccFilesDoneT'), t('pccCoachFilesDone')] : ['save', t('pccFilesTitle'), t('pccCoachFiles')];
    if (S.view === 'folder' || !p.chosen || gone(p)) return p.chosen && !gone(p) ? ['folder', t('pccCoachSavesT'), t('pccCoachSaves')] : ['folder', t('pccCoachFindT'), t('pccCoachFind')];
    if (S.done && S.view !== 'saves') return ['check', t('pccCoachDoneT'), t('pccCoachDone')];
    if (S.view === 'saves' || !p.open) return p.open ? null : ['edit', t('xbCoachOpenT'), t('pccCoachOpen')];
    if (st.readyToUpload && !h.editAgain()) return ['save', t('pccSaveTitle'), t('pccCoachSave')];
    return h.changeCount() ? ['edit', t('xbCoachReviewT'), t('xbCoachReview')] : ['bolt', t('xbCoachPickT'), t('xbCoachPick')];
  }
  // the error page's button: the saves again (looked at anew) where a save changed or does not read, the folder where it is the
  // wrong one, the Save page (or Saved, after a Put back) where Save can be pressed again once the game is closed or the disk has
  // room; null: back to the editor (ui/xbox.js)
  const SAVES_AGAIN = ['pc_changed', 'pc_no_save', 'pc_bad_slot', 'pc_damaged', 'pc_legacy', 'pc_unreadable', 'pc_not_open'], FOLDER_AGAIN = ['pc_no_folder', 'pc_copy_only'];
  const PS5_AGAIN = ['pc_ps5_none', 'pc_ps5_zip', 'pc_ps5_no_editor', 'pc_ps5_no_place', 'pc_ps5_no_plan'], FILES_AGAIN = ['pc_files_failed', 'pc_files_gone'], ANY_AGAIN = ['pc_folder_failed', 'pc_path_long'];
  const SAVE_AGAIN = ['pc_newer_there', 'pc_running', 'pc_running_unknown', 'pc_write_denied', 'pc_write_readonly', 'pc_write_locked', 'pc_disk_full', 'pc_write_failed', 'pc_verify_failed', 'pc_backup_failed',
    'pc_confirm_needed', 'pc_no_backup', 'pc_not_removed'];
  const recovery = error => { const c = error?.code;
    if (c === 'pc_save_here') return ['xbPcMine', 'pccMine'];
    if (S.slot && where() !== 'pc' && (PS5_AGAIN.includes(c) || SAVES_AGAIN.includes(c) || SAVE_AGAIN.includes(c) || FOLDER_AGAIN.includes(c) || ANY_AGAIN.includes(c))) return ['xbPcToPut', 'xbBack'];   // Save to PC from a PS5 or Xbox save: its page again
    if (S.view === 'files' || FILES_AGAIN.includes(c)) return ['xbPcFilesBack', 'xbBack'];
    return SAVES_AGAIN.includes(c) ? ['xbPcSaves', 'pccToSaves'] : FOLDER_AGAIN.includes(c) ? ['xbPcFolders', 'pccToFolder'] : SAVE_AGAIN.includes(c) || ANY_AGAIN.includes(c) ? ['xbPcToSave', 'xbBack'] : null; };

  // ---- clicks and ticks ----
  function setWhere(h, w) {
    if (!['pc', 'cloud'].includes(w) || w === where() || h.running()) return;   // the engine leaves no saves while a task runs (busy)
    const st = h.state();
    if (w === 'pc' && st?.xboxCloud?.open) cloudLeave(h);
    else if (w === 'cloud' && P(st).open) go(h, {action:'leave'});    // the PC saves are given back (the PS5's session comes back)
    if (w === 'pc') go(h, {action:'scan'});                    // the page opens: the folders are looked for anew
    S.where = w; put(WHERE, w); S.view = w === 'pc' ? 'folder' : ''; S.slot = ''; S.done = ''; S.wrote = null; S.back = new Set(); S.pick = null; S.err = null;   // the PC copy: its folder first
    h.leaveViews();
    h.render();
  }
  // PS5 chosen in the left menu (ui/xbox.js): the PC saves the engine holds are given back
  function away(h) {
    if (P(h.state()).open && !h.running()) go(h, {action:'leave'});      // never while a task runs (busy): ui/xbox.js does not switch then
    S.where = 'cloud'; put(WHERE, 'cloud'); S.view = ''; S.done = ''; S.err = null; S.slot = ''; S.want = null;
  }
  const toCloud = h => setWhere(h, 'cloud');                    // Xbox chosen there while a PC save is open
  // the folder window of this PC (engine /api/pick_folder, as Save Swap's Browse…), then the folder is chosen
  async function pick(h) {
    if (h.mock) { const f = window.SaveDemoPc?.pick?.(); if (f) { S.pick = null; go(h, {action:'choose', folder:f}); } return; }
    S.picking = true; h.render();
    let r = null;
    try { r = await h.request('pick_folder', {}); }
    catch (e) { h.toast(errWords(h, e?.code) || errWords(h, 'request_failed'), 'error'); }
    finally { S.picking = false; }
    if (r?.path) { S.pick = null; go(h, {action:'choose', folder:String(r.path)}); } else h.render();
  }
  function openTicked(h) {
    const st = h.state(), p = P(st), list = ticked(st), prov = list[0]?.provider || '';
    if (!list.length) return;
    const yes = () => { S.view = ''; go(h, {action:'open', provider:prov, slots:list.filter(r => (r.provider || '') === prov).map(r => r.slot), fetchKeys:true}); };
    if (p.open && (st.readyToUpload || h.changeCount())) ask(h, h.t('pccOpenAsk'), h.t('pccOpenOk'), yes); else yes();
  }
  function action(a, el, h) {
    if (!/^xbPc[A-Z]/.test(a)) return false;
    if (h.running() || h.pending() || S.picking) return true;
    const st = h.state(), d = el?.dataset || {}, again = d.action === 'recover';    // again: the error page's own button
    if (again) void h.perform('dismiss');
    if (a === 'xbPcFolders') { S.view = 'folder'; h.leaveViews(); h.render(); }
    else if (a === 'xbPcSaves') { S.view = 'saves'; h.leaveViews(); if (again) go(h, {action:'scan'}); else h.render(); }
    else if (a === 'xbPcScan') go(h, {action:'scan'});
    else if (a === 'xbPcPick') void pick(h);
    else if (a === 'xbPcUse') { if (d.folder) { S.pick = null; go(h, {action:'choose', folder:String(d.folder)}); } }
    else if (a === 'xbPcForget') { S.pick = null; go(h, {action:'forget'}); }
    else if (a === 'xbPcOpen') openTicked(h);
    else if (a === 'xbPcEdit') { S.view = ''; S.done = ''; h.toEdit(true); }
    else if (a === 'xbPcToSave') { S.view = ''; S.filesDone = false; h.toEdit(false); }   // the Save page again (Saved after a Put back)
    else if (a === 'xbPcFolder') go(h, {action:'folder', which:['backups', 'files', 'pcfiles'].includes(d.which) ? d.which : 'saves'});
    else if (a === 'xbPcUndo') { if (h.mock) { const next = window.SaveDemoPc?.undo(st); if (next) h.setState(next); } else void h.perform('restore'); }   // the engine: xbox_undo
    else if (a === 'xbPcSave') ask(h, h.t('pccSaveAsk'), h.t('pccSaveOk'), () => { S.err = null; go(h, {action:'write', confirmed:true}); });
    else if (a === 'xbPcMine') mine(h);
    else if (a === 'xbPcMineBack') mineBack(h);
    else if (a === 'xbPcBarToPc') prepared(h, () => toPc(h));
    else if (a === 'xbPcBarSave') prepared(h, () => { if (h.state()?.readyToUpload) ask(h, h.t('pccSaveAsk'), h.t('pccSaveOk'), () => { S.err = null; go(h, {action:'write', confirmed:true}); }); else h.toast(h.t('pccNothing'), 'error'); });
    else if (a === 'xbPcBarToPsv') prepared(h, () => { void swapAsk(h); });
    else if (a === 'xbPcBackEdit') { S.slot = ''; S.err = null; h.toEdit(true); }
    else if (a === 'xbPcToPut') { h.toView?.('pcsave'); void planNow(h); }                    // from the error page: its words stay on the page
    else if (a === 'xbPcTarget') { if (d.folder) { S.any = ''; S.target = String(d.folder); void planNow(h); } }
    else if (a === 'xbPcPutScan') { if (h.mock) void planNow(h); else void Promise.resolve(h.perform('pccopy', {action:'scan'})).then(() => planNow(h)); }
    else if (a === 'xbPcPutPick') void putPick(h);
    else if (a === 'xbPcPutAny') { const src = P(st).ps5; if (S.any && src?.token && S.slot) { S.err = null; S.chain = {kind:'toPc', slot:S.slot}; go(h, {action:'pcfiles', source:'ps5', token:src.token, slots:[S.slot], dest:S.any, fetchKeys:true}); } }
    else if (a === 'xbPcAnyOpen') prepared(h, () => { void anyOpen(h); });
    else if (a === 'xbPcPut') { const plan = planOf(P(st)); if (plan) { S.err = null; S.putToken = plan.token; S.chain = {kind:'toPc', slot:S.slot}; go(h, {action:'ps5put', token:plan.token, confirmed:true, fetchKeys:true}); } }
    else if (a === 'xbPcFiles') { S.view = 'files'; S.filesDone = false; S.err = null; h.leaveViews(); h.render(); }
    else if (a === 'xbPcFilesBack') { S.view = 'files'; S.filesDone = false; h.leaveViews(); h.render(); }
    else if (a === 'xbPcTpl') { if (d.tpl === 'pick') void pickPath(h).then(path => { if (path) { S.tpl = path; h.render(); } }); else { S.tpl = d.tpl === 'editor' ? 'editor' : 'none'; h.render(); } }
    else if (a === 'xbPcFilesGo') void filesGo(h);
    else if (a === 'xbPcFilesSwap') {           // My saves' Open a save file (the existing way to a PS5): the engine takes it only with the PC saves closed
      const at = P(st).lastFiles?.decrypted;
      const add = () => { if (h.mock) { h.toast(h.t('pccFilesSwapDone')); return; }
        void Promise.resolve(P(h.state()).open ? h.request('pccopy', {action:'leave'}) : null).then(() => h.perform('mysaves_file', {path:String(at)})).then(r => { if (r?.job != null) h.toast(h.t('pccFilesSwapDone')); }).catch(() => {}); };
      if (at) { if (P(st).open) ask(h, h.t('pccFilesSwapAsk'), h.t('pccFilesSwapOk'), add); else add(); }
    }
    else if (a === 'xbPcPutBack') { const slot = String(d.slot || ''); if (slot) ask(h, h.tv(d.empty ? 'pccEmptyAsk' : 'pccPutBackAsk', {name:slotName(h, slot)}), h.t('askRestoreOk'), () => { S.backing = slot; S.err = null; go(h, {action:'putback', slot, confirmed:true}); }); }
    else return false;
    return true;
  }
  function input(el, h) {
    if (!/^xb-pc-slot-/.test(String(el?.id || ''))) return false;
    const st = h.state(), d = el.dataset || {}, r = (P(st).saves || []).find(x => x.slot === d.slot && (x.provider || '') === (d.prov || ''));
    if (r?.editable) {
      const now = new Set(ticked(st).map(key));
      if (el.checked) { for (const k of [...now]) if (!k.startsWith((r.provider || '') + '|')) now.delete(k); now.add(key(r)); }   // one folder of saves at a time
      else now.delete(key(r));
      S.pick = now;
    }
    h.render();
    return true;
  }
  // a state came: a finished task of the PC copy leads on, and a page that is not on the PC copy gives back PC saves the engine holds
  function follow(h) {
    const st = h.state(), j = st?.job;
    if (h.mock && demoOn() && st?.pcCopy) S.demo = P(st);
    if (h.side) return;                // Astra XO's left part only shows; its clicks run in the main part
    if (st && !h.mock && !h.phone && !live(st, h.phone) && P(st).open && j?.status !== 'running' && !S.leaving) {
      S.leaving = true;
      void Promise.resolve().then(()=>h.request('pccopy', {action:'leave'})).catch(()=>{}).finally(()=>{ S.leaving = false; });
    }
    // the PC saves were open when the editor was closed: it starts with the console again, not with a list of PC saves
    if (!S.began && !h.mock && P(st).supported !== undefined) {
      S.began = true;
      if (where() === 'pc' && !P(st).open) { S.where = 'cloud'; put(WHERE, 'cloud'); if (get(WAS) !== 'xbox') h.plat?.('ps5'); else h.render(); }
    }
    if (S.seen === null) { S.seen = j && j.status !== 'running' ? j.id : -1; if (j?.status === 'done' && j.kind === 'pccopy-write') S.done = 'write'; return; }   // a Save that ended before this page: its done page
    if (!j || j.status === 'running' || j.id === S.seen) return;
    S.seen = j.id;
    if (!(isPc(j) || j.kind === 'patch' || j.kind === 'xbox-undo')) return;
    if (j.status !== 'done') { S.chain = null; if (/^pccopy-(write|putback|ps5put|ps5files|ps5source|ps5swap|pcfiles)$/.test(j.kind)) S.err = {code:String(j.error?.code || ''), info:j.error?.info && typeof j.error.info === 'object' ? j.error.info : null,
      inAlready:j.kind === 'pccopy-ps5put' ? ((P(st).lastWrite || {}).results || []).filter(r => r.fromPs5 && S.putToken && r.job === S.putToken).map(r => r.slot) : []}; S.backing = ''; return; }   // the error page says why; nothing more starts
    S.err = null;
    if (j.kind === 'pccopy-open') { S.view = ''; S.done = ''; S.wrote = null; S.back = new Set(); h.toEdit(false); h.toast(h.t('pccToastOpen')); }
    else if (j.kind === 'pccopy-write') { S.view = ''; S.anyDone = false; S.done = 'write'; S.wrote = P(st).lastWrite || null; S.back = new Set(); h.toast(h.t('pccDoneTitle')); }
    else if (j.kind === 'pccopy-ps5source') { S.chain = null; if (S.slot) { h.toView?.('pcsave'); void planNow(h); } }   // Save to PC: its page
    else if (j.kind === 'pccopy-pcfiles') { S.chain = null; S.anyDone = true; if (where() === 'pc') { S.view = ''; S.done = 'any'; h.toEdit(false); } else h.toView?.('pcsaved'); h.toast(h.t('pccAnyDoneT')); }
    else if (j.kind === 'pccopy-ps5put') { S.chain = null; S.anyDone = false; S.wrote = P(st).lastWrite || null; S.back = new Set(); h.toView?.('pcsaved'); h.toast(h.t('pccDoneTitle')); }
    else if (j.kind === 'pccopy-ps5swap') { const id = P(st).lastFiles?.swapId; S.chain = null; S.view = ''; h.plat?.('ps5'); if (id) h.swapPick?.(id); h.toast(h.t('pccSwapDone')); }
    else if (j.kind === 'pccopy-ps5files') { S.view = 'files'; S.filesDone = true; h.toast(h.t('pccFilesDoneT')); }
    else if (j.kind === 'pccopy-putback') { if (S.backing) S.back.add(S.backing); S.backing = ''; if (where() === 'pc') S.done ||= 'write'; h.toast(h.t('pccToastBack')); }
    else S.done = '';                                        // new edits prepared, or undone: the Save page again
  }
  // the demo (?mock=1&xbox=1): every scene keeps the demo's PC copy as it stands
  function scene(id, fixture) {
    if (!demoOn() || !fixture?.state) return;
    fixture.state.pcCopy = JSON.parse(JSON.stringify(S.demo || window.SaveDemoPc?.copy() || {supported:true}));
  }
  const state = () => ({where:where(), view:S.view, done:S.done, back:[...S.back], picking:S.picking, slot:S.slot, any:S.any});
  window.PcCopyFlow = Object.freeze({can, on, openAt, where, card, page, send, editLine, step, canGo, goStep, coach, recovery, action, input, follow, scene, away, toCloud, state, barButtons, lastStep, putPage, savedPage, icon:IC.pc});
})();
