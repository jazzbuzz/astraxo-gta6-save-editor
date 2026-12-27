'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// My saves (Trial, 2.1.8; users on Discord: "how can I edit again without having to download the save game again and again",
// the owner agreed). A download stays on this PC; this page lists it and opens it again with no download (engine/mysaves.py):
//   On this PC   every kept save (a download of one PS5 user): its newest save, who, when it came, when it was last edited,
//                from which PS5. Edit again (one big button), Send to my PS5, Keep as profile, Save to a file, Versions (Go back)
//   Profiles     saves kept under a name; Use in my save (Save Swap), Save to a file
//   Opened files saves from a file (this PC, a friend's saved file); Use in my save, Keep as profile
// Send to my PS5 asks one question first (2026-12-24, the owner: "straight to the point ... I think they're gonna get confused
// here"): did you play after this save? No: it goes up (engine skip: the user's own word that nothing newer is on the PS5, with
// one line saying what is lost otherwise). Yes: the new save is downloaded first. Not sure: Check my PS5 reads the PS5's save
// time; newer progress there is said plainly, and the user chooses: Download the new one first, or Send anyway (upload(): the
// Upload page of a copy from My saves). The check restarts the PS5 and the send does again: PS5 Data Transfer cannot do both in
// one session (engine/mysaves.py, ONE RESTART?), so the check page says that this is normal (2.1.10). The question is asked only
// when the engine says that this PC knows of nothing newer (canSkip); otherwise the check is the only way.
//
// This file draws and decides; app.js hands in its window (mysavesHost): t, tv, esc, icon, heading, render, blocked, state,
// job, view, when (a save's time, the PS5's clock), day (this PC's clock), near (the same, "today, 12:36 PM"), request (an
// answer), perform (a task of the editor), nav ('mysaves' | 'edit' | 'upload'), scenario (demo), swapPick (Save Swap with a save picked), leaveOk, toast,
// find, mock, phone. The engine sends ids, numbers and names; the words are in ui/mysaves.locales.js. All text from the
// engine or a save goes through esc(). No network of its own (the demo never asks the engine), no timer.
(() => {
  const S = {data:null, loading:false, error:null, at:0, ask:null, name:'', note:null, wait:null, glow:'', open:new Set(), more:false, demo:{work:null}, focus:'', unsure:''};   // unsure: the copy whose "Not sure? Check my PS5" is open
  const KINDS = {open:'mysaves_open', check:'mysaves_check', file:'mysaves_file'};
  const FRESH = 30 * 60;                           // s: a PS5 check counts this long (engine CHECK_FOR)
  const SHOWN = 6;                                 // kept saves shown before "Show all"
  const asErr = e => ({error:e?.error || e?.code || 'request_failed', detail:e?.detail || ''});
  const now = () => Math.floor(Date.now() / 1000);
  const word = (h, key, fallback = '') => { const v = h.t(key); return typeof v === 'string' && v ? v : fallback; };
  const D = () => S.data || {};
  const kept = () => D().kept || [];
  const chainOf = id => kept().find(k=>k.id === id) || null;
  const pct = n => typeof n === 'number' && Number.isFinite(n) ? `${Math.round(Math.min(100, Math.max(0, n)) * 10) / 10}%` : '';
  const slotName = (h, file) => { const m = String(file || '').match(/SARC0*(\d+)/i); return m ? h.tv('msManual', {n:Number(m[1]) + 1}) : h.t('msAuto'); };
  const saveName = (h, s) => (s && s.name) || slotName(h, s?.file);
  const who = (h, c) => c === 'lucia' ? h.t('msLucia') : c === 'jason' ? h.t('msJason') : '';
  const chip = h => `<em class="trial-chip ms-chip">${h.esc(h.t('trialTag'))}</em>`;
  const btn = (h, action, label, cls, extra = '', ic = '') => `<button type="button" class="btn ${cls}" data-action="${action}" ${extra}>${ic ? h.icon(ic) : ''}<span>${h.esc(label)}</span></button>`;
  const errLine = (h, e, retry) => e ? `<div class="ms-err" role="alert">${h.icon('alert')}<div><strong>${h.esc(e.error === 'mysaves_name' ? h.t('msNoName') : h.err(e.error) || h.t('msErrLoad'))}</strong>${e.detail && e.detail !== e.error ? `<small>${h.esc(e.detail)}</small>` : ''}</div>${retry ? btn(h, retry, h.t('msRetry'), 'small-btn', '', 'refresh') : ''}</div>` : '';

  // ---- the demo (ui/index.html?mock=1): fixed saves, nothing asked of the engine ---------------------------------------------
  function demo() {
    const H = 'DEMO00000001', H2 = 'DEMO00000002', T = 1797585180;
    const s = (file, name, saved, more = {}) => ({file, name, saved, edited:null, changed:false, ...more});
    return {here:H, open:null,
      kept:[
        {id:`${H}/20261218-101300`, latest:`${H}/20261218-110500-my`, host:H, ps5:'PS5 Living room', here:true, account:'VicePlayer', region:'NA / EU', downloaded:T, edited:T + 3420, sent:T + 1500, newest:true, newer:null, open:false, demo:'newer',
         main:s('sdimg_SAVEDATASARC0002', 'The End of the Road', T - 900, {progress:63.2, character:'lucia', edited:T + 3420}),
         saves:[s('sdimg_SAVEDATASARC0000', 'Hot Pursuit', T - 86400 * 3), s('sdimg_SAVEDATASARC0002', 'The End of the Road', T - 900, {edited:T + 3420, changed:true}), s('sdimg_sce_sdmemory', 'The End of the Road', T - 600)],
         versions:[{id:`${H}/20261218-101300`, kind:'download', made:T, edited:null, sent:null, kinds:[]}, {id:`${H}/20261218-103000-my`, kind:'edit', made:T + 1020, edited:T + 1200, sent:T + 1500, kinds:['cash','phonecars']},
                   {id:`${H}/20261218-110500-my`, kind:'edit', made:T + 3120, edited:T + 3420, sent:null, kinds:['skill']}]},
        {id:`${H}/20261210-201500`, latest:`${H}/20261210-201500`, host:H, ps5:'PS5 Living room', here:true, account:'SecondUser', region:'NA / EU', downloaded:T - 655080, edited:null, sent:null, newest:true, newer:null, open:false, demo:'same',
         main:s('sdimg_sce_sdmemory', 'Starting Over', T - 655860, {progress:12.5, character:'jason'}), saves:[s('sdimg_sce_sdmemory', 'Starting Over', T - 655860)],
         versions:[{id:`${H}/20261210-201500`, kind:'download', made:T - 655080, edited:null, sent:null, kinds:[]}]},
        {id:`${H2}/20261201-090000`, latest:`${H2}/20261201-090000`, host:H2, ps5:'PS5 Bedroom', here:false, account:'VicePlayer', region:'NA / EU', downloaded:T - 1473180, edited:null, sent:null, newest:true, newer:null, open:false,
         main:s('sdimg_SAVEDATASARC0001', 'Paradise Lost', T - 1474140, {progress:41, character:'lucia'}), saves:[s('sdimg_SAVEDATASARC0001', 'Paradise Lost', T - 1474140)],
         versions:[{id:`${H2}/20261201-090000`, kind:'download', made:T - 1473180, edited:null, sent:null, kinds:[]}]}],
      profiles:[{id:'2026-12-17 21-40 - 100% save', source:'d0000000000000a1', user:'100% save', label:'100% save', name:'The Last Job', file:'SARC0004', progress:100, character:'lucia', made:T - 45180, saved:T - 46000},
                {id:'2026-12-16 19-20 - Bella look', source:'d0000000000000a2', user:'Bella look', label:'Bella look', name:'Cold Feet', file:'SARC0001', progress:38.6, character:'lucia', made:T - 139980, saved:T - 140500}],
      files:[{id:'GTA VI - Big Heist - Rico-0a1b2c3d4e5f', source:'d0000000000000b1', user:'Folder: GTA VI - Big Heist - Rico 2026-12-16 18-02', label:'GTA VI - Big Heist - Rico 2026-12-16 18-02', name:'Big Heist', file:'SARC0001', who:'Rico', progress:71.4, kind:'folder', added:T - 144000, saved:T - 150000, character:'jason'}]};
  }

  // ---- loading ----------------------------------------------------------------------------------------------------------------
  async function load(h, force = false) {
    if (h.mock) { if (!S.data) { S.data = demo(); h.render(); } return; }
    if (S.loading || (!force && S.data && Date.now() - S.at < 15000)) return;
    S.loading = true; S.error = null; h.render();
    try { S.data = await h.request('mysaves', {}); S.at = Date.now(); }
    catch (e) { S.error = asErr(e); }
    S.loading = false; h.render();
  }
  // the list is asked for when a page needs it, never inside a redraw (the demo has its own at once)
  const later = h => { if (h.mock) { if (!S.data) S.data = demo(); return; } if (!S.data && !S.loading && !S.error) void Promise.resolve().then(()=>load(h)); };
  function open(h) { S.focus = 'title'; S.ask = null; S.note = null; if (h.mock) { if (!S.data) S.data = demo(); h.render(); return; } void load(h, true); }

  // ---- the working copy on the page (state.mySaves; the demo keeps its own) --------------------------------------------------
  function work(h) {
    if (h.mock) return S.demo.work;
    const m = h.state()?.mySaves;
    return m && m.work ? m : null;
  }
  const isWork = h => !!work(h);
  const fresh = c => !!c && typeof c.at === 'number' && now() - c.at < FRESH && now() - c.at >= -300;
  // the save the game's Continue loads of the copy on the page: the newest of its saves (the time the Load menu shows)
  function mainSlot(h) {
    const slots = (h.state()?.slots || []).filter(s=>!s.locked);
    const t = s => Number(s.menuSaved) || Number(s.gameSaved) || 0;
    return slots.reduce((m, s)=>!m || t(s) > t(m) ? s : m, null);
  }

  // ---- the left menu: a group of its own on top, so it is easy to find --------------------------------------------------------
  function nav(h, on, off) {
    if (h.mock) later(h);
    const n = h.mock || S.data ? kept().filter(k=>k.here).length : Number(h.state()?.mySavesHome?.n) || 0;
    return `<div class="side-group side-mysaves" role="group" aria-labelledby="side-t-mysaves"><div class="side-title" id="side-t-mysaves">${h.esc(h.t('msName'))}</div><div class="nav-list"><button type="button" class="nav-item ms-nav${on ? ' active' : ''}" id="nav-mysaves" data-action="openView" data-view="mysaves" ${off ? 'disabled' : ''}>${h.icon('save')}<span>${h.esc(h.t('msName'))}</span>${n ? `<span class="ms-count" aria-hidden="true">${n}</span>` : ''}<em class="ms-navtag">${h.esc(h.t('trialTag'))}</em></button></div></div>`;
  }

  // ---- the big card of the Download page: Edit a save you already downloaded. The engine says which one in its state
  // (state.mySavesHome), so this page asks nothing of its own there; the demo takes its first kept save.
  // 2.1.10 (the owner): under the Download button and always there; with no kept save yet it only opens My saves
  function homeCard(h) {
    let k = null;
    if (h.mock) { later(h); const mine = kept().filter(x=>x.here), x = mine[0]; if (x) k = {chain:x.id, name:saveName(h, x.main), more:[who(h, x.main?.character), pct(x.main?.progress), x.account], downloaded:x.downloaded, n:mine.length}; }
    else { const v = h.state()?.mySavesHome; if (v && v.chain) k = {chain:v.chain, name:v.name || slotName(h, v.file), more:[v.account], downloaded:v.downloaded, n:Number(v.n) || 1}; }
    if (!k) return `<section class="ms-home none" id="ms-home" aria-labelledby="ms-home-t"><span class="ms-home-ic" aria-hidden="true">${h.icon('save')}</span><div class="ms-home-t"><h2 id="ms-home-t">${h.esc(h.t('msHomeT'))} ${chip(h)}</h2><p class="ms-home-d">${h.esc(h.t('msHomeNone'))}</p></div><div class="ms-home-do">${btn(h, 'openView', h.t('msName'), 'ghost small-btn', `id="ms-home-all" data-view="mysaves"`, 'save')}</div></section>`;
    const off = h.blocked();
    const line = [k.name, ...k.more, h.tv('msDownloadedOn', {when:h.day(k.downloaded)})].filter(Boolean).join(' · ');
    return `<section class="ms-home" id="ms-home" aria-labelledby="ms-home-t"><span class="ms-home-ic" aria-hidden="true">${h.icon('save')}</span><div class="ms-home-t"><h2 id="ms-home-t">${h.esc(h.t('msHomeT'))} ${chip(h)}</h2><p class="ms-home-save">${h.esc(line)}</p><p class="ms-home-d">${h.esc(h.t('msHomeD'))}</p></div><div class="ms-home-do">${btn(h, 'msEdit', h.t('msEdit'), 'primary ms-big', `id="ms-home-edit" data-id="${h.esc(k.chain)}" ${off ? 'disabled' : ''}`, 'edit')}${btn(h, 'openView', h.tv('msAll', {n:k.n}), 'ghost small-btn', `id="ms-home-all" data-view="mysaves"`)}</div></section>`;
  }

  // ---- the edit page of a copy: one line on top ----------------------------------------------------------------------------------
  function editLine(h) {
    const w = work(h);
    if (!w) return '';
    if (h.state()?.uploaded) return `<div class="banner info ms-line sent" id="ms-line" role="status">${h.icon('check')}<span>${h.esc(h.t('msLineSent'))}</span>${btn(h, 'msEdit', h.t('msEdit'), 'small-btn', `data-id="${h.esc(w.chain)}" ${w.copy ? `data-ver="${h.esc(w.copy)}"` : ''} ${h.blocked() ? 'disabled' : ''}`, 'edit')}</div>`;
    return `<div class="banner info ms-line" id="ms-line" role="status">${h.icon('save')}<span><strong>${h.esc(h.t('msName'))}</strong> ${chip(h)} ${h.esc(h.t('msLineOpen'))}</span>${btn(h, 'openView', h.t('msName'), 'ghost small-btn', 'data-view="mysaves"')}</div>`;
  }

  // ---- the Upload page of a copy: one question first (never a silent overwrite) ------------------------------------------------
  function upload(h) {
    const w = work(h);
    if (!w) return null;
    const c = w.check;
    if (w.cleared) return {line:okLine(h, w)};
    if (c && c.verdict === 'newer' && fresh(c)) return {page:newerPage(h, w)};
    if (c && c.verdict === 'failed' && fresh(c)) return {page:failPage(h, w)};
    return mayAsk(h, w) && S.unsure !== w.copy ? {page:askPage(h, w), ask:true} : {page:checkPage(h, w)};
  }
  // the time this copy came from on the PS5's side: the engine's (state.mySaves.base, engine skip_base: the download's PS5
  // save time, or the last send of its kept save), else the check's, else the download's PS5 save time
  const baseOf = w => w.base || w.check?.base || w.saved0;
  // the moment the question is about, as the user lived it and by the clock of this page's device: when this save went up to the
  // PS5 last (sent), else when it was downloaded from it (got). The PS5 had nothing newer than this copy then. The time the PS5
  // saved at stands in only when the engine tells neither
  function moment(h, w) {
    const b = baseOf(w), sent = !!w.sent && w.sent === b;
    return {sent, when:h.near(sent ? w.sent : w.got || b) || ''};
  }
  // the question may be asked: only when the engine says yes (canSkip true: a time to ask for, and nothing this PC knows says that
  // the PS5 has newer progress), and with a moment to ask about
  const mayAsk = (h, w) => w.canSkip === true && !!w.copy && !!moment(h, w).when;
  function copyLine(h, w) {
    const m = mainSlot(h), when = moment(h, w).when || h.near(w.made);
    return `<p class="ms-copy" id="ms-copy">${h.icon('save')}<span>${h.esc(h.tv('msThisCopy', {name:(m && (m.menuTitle || m.subtitle)) || slotName(h, m?.file), when}))}</span></p>`;
  }
  const backEdit = h => btn(h, 'msBackEdit', h.t('msBackEdit'), 'ghost back-btn', h.blocked() ? 'disabled' : '', 'back');
  // 2026-12-24 (the owner: "people ... get confused here ... skip that check, I haven't played since, check my PS5. It's not very
  // straight to the point"): one question, two big answers that say what they do, one line for a wrong No, and a small way for who
  // does not know. No is Skip the check (2.1.10): the user's own word, /api/mysaves_skip; Yes is Download the new one first
  function askPage(h, w) {
    const m = moment(h, w), off = h.blocked() ? 'disabled' : '';
    const answer = (id, action, cls, ic, word, does, extra = '') => `<button type="button" class="btn ${cls} ms-answer" data-action="${action}" id="${id}" ${extra} ${off}>${h.icon(ic)}<span class="ms-answer-t"><b>${h.esc(word)}</b><small>${h.esc(does)}</small></span></button>`;
    return h.heading(h.t('msAskT'), h.tv(m.sent ? 'msAskSent' : 'msAskGot', {when:m.when}), 3) + `<div class="card-body ms-gate" id="ms-gate" data-step="ask"><div class="ms-answers" role="group" aria-labelledby="screen-title">${answer('ms-skip', 'msSkip', 'primary', 'upload', h.t('msAskNo'), h.t('msAskNoD'), 'aria-describedby="ms-skipnote"')}${answer('ms-getnew', 'msGetNew', 'ghost', 'download', h.t('msAskYes'), h.t('msAskYesD'))}</div><p class="ms-note warn" id="ms-skipnote">${h.icon('alert')}<span>${h.esc(h.t('msAskWarn'))}</span></p><div class="actions">${backEdit(h)}${btn(h, 'msUnsure', h.t('msAskUnsure'), 'ghost small-btn', `id="ms-unsure" ${off}`, 'console')}</div></div>`;
  }
  function checkPage(h, w) {
    const steps = ['msCheck1','msCheck2','msCheck3'].map((k, i)=>`<li><span class="ms-num" aria-hidden="true">0${i + 1}</span><span>${h.esc(h.t(k))}</span></li>`).join('');
    // 2.1.10 (a user: "I still have to restart the PS5"): the check's restart is normal, it downloads nothing, and the send
    // restarts the PS5 again. One restart for both cannot be (engine/mysaves.py, ONE RESTART?)
    const why = `<p class="ms-note" id="ms-why">${h.icon('info')}<span>${h.esc(h.t('msCheckWhy'))}</span></p>`;
    // from the question's "Not sure? Check my PS5": Back goes to the question. Else the check is the only way (canSkip not true: this
    // PC knows of newer progress on the PS5, or has no time to ask about; engine/mysaves.py), and Back goes to the edit page
    const back = mayAsk(h, w) ? btn(h, 'msAskBack', h.t('msAskBack'), 'ghost back-btn', `id="ms-askback" ${h.blocked() ? 'disabled' : ''}`, 'back') : backEdit(h);
    // 2.1.11: a copy edited with no PS5 (or another one): checking and sending need the PS5 it came from (engine: here)
    const away = w.here === false ? `<div class="banner warn ms-away" id="ms-away" role="status">${h.icon('console')}<span>${h.esc(h.t('msNeedHere'))}</span>${btn(h, 'needPs5Go', h.t('msConnect'), 'small-btn primary', '', 'console')}</div>` : '';
    return h.heading(h.t('msCheckT'), h.t('msCheckD'), 3) + `<div class="card-body ms-gate" id="ms-gate" data-step="check">${away}<ol class="ms-steps">${steps}</ol>${why}<div class="actions">${back}${btn(h, 'msCheck', h.t('msCheckGo'), 'primary', `id="ms-check" ${h.blocked() || w.here === false ? 'disabled' : ''}`, 'console')}</div></div>`;
  }
  function newerPage(h, w) {
    const c = w.check || {};
    return h.heading(h.t('msNewerT'), h.tv('msNewerCopy', {when:moment(h, w).when || '?'}), 3) + `<div class="card-body ms-gate" id="ms-gate" data-step="newer"><div class="ms-warn" role="alert">${h.icon('alert')}<div><strong>${h.esc(h.tv('msNewer', {when:h.near(c.ps5Saved) || '?'}))}</strong></div></div><div class="actions">${backEdit(h)}${btn(h, 'msAnyway', h.t('msAnyway'), 'ghost danger', `id="ms-anyway" ${h.blocked() ? 'disabled' : ''}`)}${btn(h, 'msGetNew', h.t('msGetNew'), 'primary', `id="ms-getnew" ${h.blocked() ? 'disabled' : ''}`, 'download')}</div></div>`;
  }
  function failPage(h, w) {
    return h.heading(h.t('msFailT'), h.tv('msFailD', {when:moment(h, w).when || h.near(w.made) || '?'}), 3) + `<div class="card-body ms-gate" id="ms-gate" data-step="failed">${copyLine(h, w)}<div class="actions">${backEdit(h)}${btn(h, 'msAnyway', h.t('msAnyway'), 'ghost danger', `id="ms-anyway" ${h.blocked() ? 'disabled' : ''}`)}${btn(h, 'msCheck', h.t('msRetry'), 'primary', `id="ms-check" ${h.blocked() ? 'disabled' : ''}`, 'refresh')}</div></div>`;
  }
  function okLine(h, w) {
    const c = w.check || {}, risky = w.anyway || w.skipped;     // 2.1.10: the check skipped by the user is said as plainly
    const text = w.skipped ? h.tv('msOkSkip', {when:moment(h, w).when || '?'}) : w.anyway ? h.t('msOkAnyway') : c.verdict === 'none' ? h.t('msOkNone') : h.tv('msOk', {when:h.near(c.ps5Saved) || '?'});
    return `<div class="banner ${risky ? 'warn' : 'info'} ms-ok" id="ms-ok" role="status">${h.icon(risky ? 'alert' : 'check')}<span>${h.esc(text)}</span></div>`;
  }

  // ---- the page ----------------------------------------------------------------------------------------------------------------
  // 2026-12-27 Open a PC save (Trial, ui/pccopy.js): the saves of the PC game on this PC, edited here like the others
  const pcBtn = h => window.PcCopyFlow?.can?.(h.state(), h.phone) ? `<button type="button" class="btn small-btn ms-openpc" id="ms-openpc" data-action="xbPcMine" ${h.blocked() ? 'disabled' : ''}>${window.PcCopyFlow.icon}<span>${h.esc(h.t('pccMine'))}</span></button>` : '';
  function page(h) {
    later(h);
    const head = `<header class="card-head ms-head"><div class="eyebrow ms-eyebrow">${h.icon('save')}<span>${h.esc(h.t('msName'))}</span>${chip(h)}</div><h1 id="screen-title" tabindex="-1">${h.esc(h.t('msName'))}</h1><p>${h.esc(h.t('msIntro'))}</p></header>`;
    const tools = `<div class="actions toolbar ms-tools"><button type="button" class="btn ghost back-btn" data-action="closeView">${h.esc(h.t('toolBack'))}</button>${h.phone ? '' : btn(h, 'msOpenFile', h.t('msOpenFile'), 'small-btn', `id="ms-openfile" ${h.blocked() ? 'disabled' : ''}`, 'folder')}${pcBtn(h)}</div>`;
    if (S.loading && !S.data) return `${head}<div class="card-body ms-page" id="ms-page">${tools}<p class="ms-quiet" role="status">${h.esc(h.t('msLoading'))}</p></div>`;
    if (S.error && !S.data) return `${head}<div class="card-body ms-page" id="ms-page">${tools}${errLine(h, S.error, 'msReload')}</div>`;
    const st = h.state() || {}, here = D().here || st.console?.hostId || null;
    const ps5 = !here ? `<p class="ms-note" id="ms-noPs5">${h.icon('info')}<span>${h.esc(h.t('msNoPs5'))}</span></p>` : '';
    const list = kept(), shown = S.more ? list : list.slice(0, SHOWN);
    const cards = list.length ? `<ul class="ms-list" id="ms-kept">${shown.map((k, i)=>card(h, k, i)).join('')}</ul>${list.length > shown.length ? `<div class="ms-more">${btn(h, 'msMore', h.tv('msAll', {n:list.length}), 'ghost small-btn', 'id="ms-more"', 'chevron')}</div>` : ''}`
      : `<div class="ms-empty" id="ms-none">${h.icon('download')}<div><strong>${h.esc(h.t('msNone'))}</strong></div>${btn(h, 'msGetSaves', h.t('msGetSaves'), 'primary small-btn', h.blocked() || !st.console || !st.paired ? 'disabled' : '', 'download')}</div>`;
    const sec = (id, ic, title, n, body) => `<section class="ms-sec${S.glow === id ? ' glow' : ''}" id="ms-sec-${id}" aria-labelledby="ms-h-${id}"><h2 id="ms-h-${id}">${h.icon(ic)}<span>${h.esc(title)}</span>${n ? `<em>${n}</em>` : ''}</h2>${body}</section>`;
    const profiles = D().profiles || [], files = D().files || [];
    const pList = profiles.length ? `<ul class="ms-mini">${profiles.map(p=>mini(h, p, 'profile')).join('')}</ul>` : `<p class="ms-quiet">${h.esc(h.t('msProfilesNone'))}</p>`;
    const fList = files.length ? `<ul class="ms-mini">${files.map(f=>mini(h, f, 'file')).join('')}</ul>` : `<p class="ms-quiet">${h.esc(h.t(h.phone ? 'msFilesNonePhone' : 'msFilesNone'))}</p>`;
    const busy = S.loading ? `<p class="ms-quiet" role="status">${h.esc(h.t('msLoading'))}</p>` : '';
    return `${head}<div class="card-body ms-page" id="ms-page">${tools}${ps5}${busy}${errLine(h, S.error && S.data ? S.error : null, 'msReload')}`
      + sec('kept', 'console', h.t('msOnPc'), list.length, cards) + sec('profiles', 'star', h.t('msProfiles'), profiles.length, pList) + sec('files', 'folder', h.t('msFiles'), files.length, fList) + '</div>';
  }
  function card(h, k, i) {
    const m = k.main || {}, off = h.blocked(), canPs5 = k.here, open = S.open.has(k.id), ask = S.ask && S.ask.chain === k.id ? S.ask : null;
    const sub = [who(h, m.character), pct(m.progress), m.file ? slotName(h, m.file) : '', k.region].filter(Boolean).join(' · ');
    const tags = `${k.open ? `<span class="ms-tag open">${h.esc(h.t('msOpenNow'))}</span>` : ''}${k.newest ? `<span class="ms-tag new">${h.esc(h.t('msNewest'))}</span>` : ''}`;
    const fact = (key, v) => `<div><dt>${h.esc(h.t(key))}</dt><dd>${h.esc(v)}</dd></div>`;
    const from = [k.ps5, k.account].filter(Boolean).join(' · ');
    const facts = `<dl class="ms-facts">${fact('msDownloaded', h.day(k.downloaded) || '—')}${fact('msEdited', k.edited ? h.day(k.edited) : h.t('msNotEdited'))}${from ? fact('msFrom', from) : ''}${k.sent ? fact('msSentAt', h.day(k.sent)) : ''}</dl>`;
    const why = !canPs5 ? `<p class="ms-note">${h.icon('info')}<span>${h.esc(h.t('msOtherPs5'))}</span></p>` : k.newer ? `<p class="ms-note warn">${h.icon('alert')}<span>${h.esc(h.tv('msNewerHere', {when:h.day(k.newer)}))}</span></p>` : '';
    // 2.1.11 (the owner: "edit your save without needing to download it from the PlayStation"): Edit again needs no PS5;
    // Send to my PS5 needs the PS5 the save came from (the engine refuses it otherwise: mysaves_ps5)
    const dis = off || !canPs5 ? 'disabled' : '', edDis = off ? 'disabled' : '';
    const v = (k.versions || []).length;
    const actions = `<div class="ms-do">${btn(h, 'msEdit', h.t('msEdit'), 'primary ms-big', `id="ms-edit-${i}" data-id="${h.esc(k.id)}" ${edDis}`, 'edit')}${btn(h, 'msSend', h.t('msSend'), 'ms-send', `id="ms-send-${i}" data-id="${h.esc(k.id)}" ${dis}`, 'upload')}${btn(h, 'msKeep', h.t('msKeep'), 'ghost small-btn', `id="ms-keep-${i}" data-id="${h.esc(k.id)}" ${off ? 'disabled' : ''}`, 'star')}${btn(h, 'msToFile', h.t('msToFile'), 'ghost small-btn', `id="ms-file-${i}" data-id="${h.esc(k.id)}" ${off ? 'disabled' : ''}`, 'share')}${btn(h, 'msVersions', h.tv('msVersions', {n:v}), 'ghost small-btn', `id="ms-vers-${i}" data-id="${h.esc(k.id)}" aria-expanded="${open}" aria-controls="ms-vlist-${i}"`, 'clock')}</div>`;
    const note = S.note && S.note.id === k.id ? noteBox(h) : '';
    return `<li class="ms-card${k.newest ? ' newest' : ''}${k.open ? ' open' : ''}${canPs5 ? '' : ' away'}" id="ms-c-${i}"><div class="ms-card-top"><span class="ms-face ${m.character || 'none'}" aria-hidden="true">${h.face(m.character === 'jason' ? 1 : m.character === 'lucia' ? 0 : -1) || h.icon('save')}</span><div class="ms-title"><b>${h.esc(saveName(h, m))}</b><small>${h.esc(sub)}</small></div><div class="ms-tags">${tags}</div></div>${facts}${why}${actions}${ask ? askBox(h, ask, k) : ''}${note}${open ? versions(h, k, i) : ''}</li>`;
  }
  function versions(h, k, i) {
    const off = h.blocked(), list = [...(k.versions || [])].reverse();      // 2.1.11: Go back needs no PS5 (it opens a copy to edit)
    const row = (v, n) => {
      const what = v.kind === 'download' ? h.t('msVerDl') : h.t('msVerEdit'), when = h.day(v.edited || v.made), latest = n === 0;
      const tags = `${v.sent ? `<span class="ms-tag sent">${h.esc(h.t('msVerSent'))} ${h.esc(h.day(v.sent))}</span>` : ''}${v.open ? `<span class="ms-tag open">${h.esc(h.t('msOpenNow'))}</span>` : ''}`;
      return `<li class="ms-ver${latest ? ' latest' : ''}"><span class="ms-dot" aria-hidden="true"></span><div class="ms-ver-t"><b>${h.esc(what)}</b><small>${h.esc(when)}${(v.kinds || []).length ? ' · ' + h.esc(kinds(h, v.kinds)) : ''}</small></div>${tags}${latest ? '' : btn(h, 'msBack', h.t('msBackBtn'), 'ghost small-btn', `data-id="${h.esc(v.id)}" ${off ? 'disabled' : ''}`, 'undo')}</li>`;
    };
    return `<ol class="ms-vers" id="ms-vlist-${i}" aria-label="${h.esc(h.tv('msVersions', {n:list.length}))}">${list.map(row).join('')}</ol>`;
  }
  const kinds = (h, list) => [...new Set(list.map(x=>h.kind(x)).filter(Boolean))].slice(0, 4).join(', ');
  function mini(h, x, kind) {
    const off = h.blocked(), ask = S.ask && S.ask.source === x.source ? S.ask : null;
    const sub = [kind === 'file' && x.who ? h.tv('msFromWho', {name:x.who}) : '', x.name !== x.label ? x.name : '', who(h, x.character), pct(x.progress)].filter(Boolean).join(' · ');
    const second = kind === 'profile' ? btn(h, 'msToFile', h.t('msToFile'), 'ghost small-btn', `data-source="${h.esc(x.source)}" ${off ? 'disabled' : ''}`, 'share')
      : btn(h, 'msKeep', h.t('msKeep'), 'ghost small-btn', `data-source="${h.esc(x.source)}" ${off ? 'disabled' : ''}`, 'star');
    const note = S.note && S.note.id === x.source ? noteBox(h) : '';
    const edit = btn(h, 'msEditFile', h.t('msEditFile'), 'small-btn primary', `data-source="${h.esc(x.source)}" ${off ? 'disabled' : ''}`, 'edit');   // 2.1.11: edit it, no PS5 needed
    return `<li class="ms-mini-row${S.glow === x.source ? ' glow' : ''}"><span class="ms-mini-ic" aria-hidden="true">${h.icon(kind === 'profile' ? 'star' : 'folder')}</span><div class="ms-title"><b>${h.esc(x.label || x.name)}</b><small>${h.esc(sub)}</small></div><div class="ms-do">${edit}${btn(h, 'msUse', h.t('msUse'), 'small-btn', `data-source="${h.esc(x.source)}" title="${h.esc(h.t('msUseHint'))}" ${off ? 'disabled' : ''}`, 'swap')}${second}</div>${ask ? askBox(h, ask, null) : ''}${note}</li>`;
  }
  // Keep as profile / Save to a file: which save (a kept save has several), and for a profile its name
  function askBox(h, a, k) {
    const which = k ? `<label class="ms-field"><span>${h.esc(h.t('msWhich'))}</span><select id="ms-slot">${(k.saves || []).map(s=>`<option value="${h.esc(s.file)}" ${s.file === a.slot ? 'selected' : ''}>${h.esc(`${saveName(h, s)} · ${slotName(h, s.file)}`)}</option>`).join('')}</select></label>` : '';
    const name = a.kind === 'keep' ? `<label class="ms-field"><span>${h.esc(h.t('msKeepName'))}</span><input id="ms-name" type="text" maxlength="40" autocomplete="off" spellcheck="false" placeholder="${h.esc(h.t('msKeepHint'))}" value="${h.esc(S.name)}"></label>` : '';
    const go = a.kind === 'keep' ? btn(h, 'msKeepGo', h.t('msKeepGo'), 'primary small-btn', `id="ms-keep-go" ${h.blocked() || a.busy ? 'disabled' : ''}`, 'check') : btn(h, 'msFileGo', h.t('msFileGo'), 'primary small-btn', `id="ms-file-go" ${h.blocked() || a.busy ? 'disabled' : ''}`, 'share');
    return `<div class="ms-ask" id="ms-ask" role="group" aria-label="${h.esc(h.t(a.kind === 'keep' ? 'msKeep' : 'msToFile'))}">${which}${name}<div class="ms-ask-do">${go}${btn(h, 'msCancel', h.t('msCancel'), 'ghost small-btn', 'id="ms-cancel"')}</div>${errLine(h, a.error, '')}</div>`;
  }
  function noteBox(h) {
    const n = S.note;
    return `<div class="ms-done" id="ms-done" role="status">${h.icon('check')}<div><strong>${h.esc(n.text)}</strong>${n.sub ? `<small>${h.esc(n.sub)}</small>` : ''}</div>${n.folder && !h.phone ? btn(h, 'msFolder', h.t('msFolder'), 'ghost small-btn', `data-which="${h.esc(n.folder)}"`, 'folder') : ''}</div>`;
  }

  // ---- after a redraw: the focus on the title once (a new view), or on the name box ----------------------------------------------
  function after(h) {
    if (!S.focus) return;
    const f = S.focus; S.focus = '';
    const el = h.find(f === 'title' ? '#screen-title' : '#' + f);
    el?.focus?.({preventScroll:f === 'title'});
  }

  // ---- a task of the editor that this page started: where the page goes when it is done ---------------------------------------
  function follow(h) {
    const w = S.wait, j = h.job();
    if (!w || !j || Number(j.id) <= Number(w.before) || j.kind !== (w.job || KINDS[w.kind]) || j.status === 'running') return '';
    S.wait = null; S.at = 0; if (!h.mock) S.data = null;
    if (j.status !== 'done') return '';
    if (w.kind === 'open') { h.fresh?.(); h.toast(h.t(w.back ? 'msBackDone' : w.mode === 'send' ? 'msReady' : 'msOpened')); return w.mode === 'send' ? 'upload' : 'edit'; }
    if (w.kind === 'check') return 'upload';
    if (w.kind === 'edit') { h.fresh?.(); return 'libedit'; }                  // 2.1.11: a save file or profile open in the library editor
    S.glow = 'files'; S.focus = 'ms-sec-files'; return 'mysaves';
  }
  async function run(h, kind, body, extra = {}) {
    if (h.blocked()) return;
    S.wait = {kind, before:Number(h.job()?.id) || 0, ...extra};
    await h.perform(KINDS[kind], body);
  }

  // ---- clicks -------------------------------------------------------------------------------------------------------------------
  function openCopy(h, el, mode, back = false) {
    const id = el?.dataset?.id || '', ver = el?.dataset?.ver || '';   // 2.1.11 review: ver, exactly the version just sent
    // 2026-12-23 (the owner, after his upload: "I press yes, nothing"): the page's own window answers later, its yes comes back here
    if (!id || h.blocked() || !h.leaveOk(()=>openCopy(h, {dataset:{id, ver}}, mode, back))) return;
    if (h.mock) {
      const chain = back || ver ? kept().find(k=>k.id === (ver || id) || (k.versions || []).some(v=>v.id === (ver || id))) : chainOf(id);
      h.scenario(mode === 'send' ? 'upload' : 'edit');
      S.demo.work = {work:true, chain:chain?.id || id, mode, made:now(), saved0:chain?.main?.saved || null, check:null, cleared:false, anyway:false, demo:chain?.demo || 'same',
        canSkip:true, base:chain?.sent || chain?.main?.saved || null, sent:chain?.sent || null, got:chain?.downloaded || null, copy:chain?.latest || id};   // 2.1.10: the demo may skip its check (no engine there)
      S.unsure = '';
      h.nav(mode === 'send' ? 'upload' : 'edit'); h.toast(h.t(back ? 'msBackDone' : mode === 'send' ? 'msReady' : 'msOpened')); h.render(); return;
    }
    void run(h, 'open', back || ver ? {version:ver || id, mode} : {chain:id, mode}, {mode, back});
  }
  function askFor(h, el, kind) {
    const id = el?.dataset?.id || '', source = el?.dataset?.source || '';
    if (source) S.ask = {kind, source};
    else { const k = chainOf(id); if (!k) return; S.ask = {kind, chain:k.id, version:k.latest, slot:k.main?.file || (k.saves || [])[0]?.file || ''}; }
    S.name = ''; S.note = null; S.focus = kind === 'keep' ? 'ms-name' : 'ms-slot';
    h.render();
  }
  async function keep(h, kind) {
    const a = S.ask;
    if (!a || a.busy || h.blocked()) return;
    const name = S.name.replace(/\s+/g, ' ').trim().slice(0, 40);
    if (kind === 'keep' && !name) { a.error = {error:'mysaves_name'}; S.focus = 'ms-name'; h.render(); return; }
    const body = a.source ? {source:a.source} : {version:a.version, slot:a.slot};
    const key = a.source || a.chain;
    if (h.mock) {
      S.ask = null; S.note = kind === 'keep' ? {id:key, text:h.tv('msKeptT', {name})} : {id:key, text:h.tv('msFileDone', {name:`GTA VI - ${saveName(h, chainOf(a.chain)?.main) || 'save'} 2026-12-18 12-40.zip`}), sub:h.t('msFileWhere'), folder:'shared'};
      if (kind === 'keep') D().profiles = [{id:'demo-' + name, source:'d00000000000demo', label:name, name:chainOf(a.chain)?.main?.name || '', progress:chainOf(a.chain)?.main?.progress, character:chainOf(a.chain)?.main?.character, made:now()}, ...(D().profiles || [])];
      h.render(); return;
    }
    a.busy = true; a.error = null; h.render();
    try {
      const r = await h.request(kind === 'keep' ? 'mysaves_profile' : 'mysaves_export', kind === 'keep' ? {...body, name} : body);
      S.ask = null;
      S.note = kind === 'keep' ? {id:key, text:h.tv('msKeptT', {name:r?.name || name}), folder:'profiles'} : {id:key, text:h.tv('msFileDone', {name:r?.name || ''}), sub:h.t('msFileWhere'), folder:'shared'};
      if (kind === 'keep') { S.at = 0; void load(h, true); }
    } catch (e) { if (S.ask) { S.ask.busy = false; S.ask.error = asErr(e); } }
    h.render();
  }
  async function openFile(h) {
    if (h.blocked() || h.phone) return;
    if (h.mock) { h.toast(h.t('msDemoFile')); return; }
    let r;
    try { r = await h.request('pick_folder', {}); } catch (e) { S.error = asErr(e); h.render(); return; }
    if (!r?.path) return;
    // 2026-12-27 (a user: "it doesn't seem to recognize saves" VODKA made): a save of the PC game opens in the PC's list
    if (window.PcCopyFlow?.can?.(h.state(), h.phone)) {
      let at = null;
      try { at = await h.request('pccopy', {action:'place', path:r.path}); } catch { /* the PS5's way says what it is */ }
      if (at?.folder && await h.pcAt?.(at)) return;
    }
    void run(h, 'file', {path:r.path});
  }
  function use(h, el) {
    const id = el?.dataset?.source || '';
    if (!id || h.blocked()) return;
    if (!h.state()?.hasSession) { S.note = {id, text:h.t('msOpenFirst')}; h.render(); return; }
    const x = [...(D().profiles || []), ...(D().files || [])].find(p=>p.source === id);
    h.swapPick(id, x?.user || ''); h.toast(h.tv('msPicked', {name:x?.label || x?.name || ''}));
  }
  async function check(h) {
    const w = work(h);
    if (!w || h.blocked()) return;
    if (h.mock) {     // the demo: the first kept save has newer progress on the PS5, the others do not
      const t = now(), newer = w.demo === 'newer';
      w.check = {at:t, verdict:newer ? 'newer' : 'same', ps5Saved:newer ? 1797590400 : 1797584280, base:w.saved0 || 1797584280};
      w.cleared = !newer; w.anyway = false; h.render(); return;
    }
    void run(h, 'check', {});
  }
  // 2.1.11: Edit on a save file or a profile: the library editor opens it (no PS5, no download); Prepare keeps a new copy
  async function editFile(h, el) {
    const id = el?.dataset?.source || '';
    if (!id || h.blocked() || !h.leaveOk(()=>{ void editFile(h, {dataset:{source:id}}); })) return;
    if (h.mock) { h.toast(h.t('msDemoEdit')); return; }
    const r = await h.perform('libedit_open', {source:id, from:'mysaves'});     // review: a new copy in every build (engine)
    const job = Number(r?.job && typeof r.job === 'object' ? r.job.id : r?.job);
    if (!Number.isInteger(job) || job < 1) return;      // review: refused, or nothing started: no wait left behind (a later Prepare is no Edit)
    S.wait = {kind:'edit', job:'patch', before:job - 1};
    const go = follow(h);                               // it may have ended already (the page read the state on the way)
    if (go) { h.nav(go); h.render(); }
  }
  async function anyway(h) {
    const w = work(h);
    if (!w || h.blocked()) return;
    if (h.mock) { w.anyway = true; w.cleared = true; h.render(); return; }
    await h.perform('mysaves_anyway', {});
  }
  // the question's No (2.1.10 Skip the check): the engine notes it (a check of its own, Send anyway given for it) and the Upload page
  // shows as ever
  async function skipCheck(h) {
    const w = work(h);
    if (!w || h.blocked() || w.canSkip !== true) return;
    if (h.mock) { w.check = {at:now(), verdict:'skipped', ps5Saved:null, base:baseOf(w) || null}; w.skipped = true; w.anyway = false; w.cleared = true; h.render(); return; }
    await h.perform('mysaves_skip', {copy:w.copy, base:w.base});     // the engine refuses when they are not this copy's now (mysaves_stale)
  }
  function action(a, el, h) {
    if (a === 'msEdit') { openCopy(h, el, 'edit'); return true; }
    if (a === 'msSend') { openCopy(h, el, 'send'); return true; }
    if (a === 'msBack') { openCopy(h, el, 'edit', true); return true; }
    if (a === 'msVersions') { const id = el?.dataset?.id || ''; if (S.open.has(id)) S.open.delete(id); else S.open.add(id); h.render(); return true; }
    if (a === 'msKeep') { askFor(h, el, 'keep'); return true; }
    if (a === 'msToFile') { askFor(h, el, 'file'); return true; }
    if (a === 'msCancel') { S.ask = null; h.render(); return true; }
    if (a === 'msKeepGo') { void keep(h, 'keep'); return true; }
    if (a === 'msFileGo') { void keep(h, 'file'); return true; }
    if (a === 'msFolder') { if (!h.mock && !h.phone) void h.request('mysaves_folder', {which:el?.dataset?.which || ''}).catch(e=>{ S.error = asErr(e); h.render(); }); return true; }
    if (a === 'msOpenFile') { void openFile(h); return true; }
    if (a === 'msUse') { use(h, el); return true; }
    if (a === 'msEditFile') { void editFile(h, el); return true; }
    if (a === 'msCheck') { void check(h); return true; }
    if (a === 'msAnyway') { void anyway(h); return true; }
    if (a === 'msSkip') { void skipCheck(h); return true; }
    if (a === 'msUnsure') { S.unsure = work(h)?.copy || ''; S.focus = 'title'; h.render(); return true; }   // the check's own page
    if (a === 'msAskBack') { S.unsure = ''; S.focus = 'title'; h.render(); return true; }
    if (a === 'msGetNew') { if (!h.blocked()) h.download(); return true; }
    if (a === 'msBackEdit') { h.nav('edit'); h.render(); return true; }
    if (a === 'msGetSaves') { if (!h.blocked()) h.download(); return true; }
    if (a === 'msMore') { S.more = true; h.render(); return true; }
    if (a === 'msReload') { S.error = null; void load(h, true); return true; }
    return false;
  }
  function input(el, h) {
    if (el.id === 'ms-name') { S.name = String(el.value || '').slice(0, 40); return true; }
    if (el.id === 'ms-slot') { if (S.ask) S.ask.slot = String(el.value || ''); return true; }
    return false;
  }
  // a demo scene: what My saves shows there (ui/mock.js has none of its own: every scene starts with no copy open)
  function scene(x) { S.demo.work = x && x.work ? {...x.work} : null; S.ask = null; S.note = null; }
  const state = () => ({data:!!S.data, loading:S.loading, ask:S.ask ? {...S.ask} : null, name:S.name, wait:S.wait ? {...S.wait} : null, open:[...S.open], more:S.more, work:S.demo.work ? {...S.demo.work} : null, note:S.note ? {...S.note} : null});
  const busy = () => S.loading;
  window.MySaves = Object.freeze({nav, page, homeCard, editLine, upload, open, after, follow, action, input, scene, state, busy, isWork, kinds:KINDS});
})();
