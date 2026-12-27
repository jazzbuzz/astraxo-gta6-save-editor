'use strict';
// Xbox Series X|S cloud saves (Trial). Ported from Save Garage by NotHGM (GPL-3.0): its Xbox cloud flow by LotteWS (Save
// Garage pull request #120, GPL-3.0) and Noamb15's ASAV codec (MIT); these pages are the editor's own. Windows only: the
// engine uses the Xbox app's own sign-in on this PC. With Xbox chosen in the left menu, Connect and Download are this
// file's pages, Edit save is the editor's own page, and Upload is Send to Xbox. The PS5's pages stay exactly as they are.
// Engine: POST /api/xbox {action: app, signin, confirm, download, editor, folder, backup, upload, restore, leave} answers a
// job (or {opened} for app and folder); state.xboxCloud says the account, the download, its saves and the last send.
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
(() => {
  const KEY = 'axo.platform', ACK = 'axo.xbox.ack', BAN = 'axo.xbox.ban';
  // plat: the console chosen on this PC ('xbox' or 'ps5'); view: an Xbox page the user went back to ('connect', 'download');
  // chain: after Use this account or Download saves, the next steps run by themselves (download, then open the saves)
  const S = {plat:null, ack:null, ban:null, banTick:false, view:'', chain:'', seen:null, leaving:false, demo:null};
  const get = k => { try { return window.localStorage?.getItem(k) ?? null; } catch { return null; } };
  const put = (k, v) => { try { window.localStorage?.setItem(k, v); } catch { /* a private window keeps nothing */ } };
  // 2.1.12: the console is read from this PC's storage each time, not once. Astra XO shows this page twice (?part=side, its left
  // column, and ?part=main); the side part kept the console it had read first (PS5) after Xbox was chosen in the main part
  const plat = () => { const v = get(KEY); if (v === 'xbox' || v === 'ps5') S.plat = v; return S.plat ??= 'ps5'; };
  const acked = () => (S.ack ??= get(ACK) === '1');
  const banOk = () => (S.ban ??= get(BAN) === '1');      // the ban risk accepted once on this PC
  const X = st => (st && st.xboxCloud) || {};
  const can = (st, phone) => !phone && X(st).supported === true;       // Windows, the engine's Xbox part; never on the phone
  const on = (st, phone) => can(st, phone) && plat() === 'xbox';
  const sent = st => X(st).transfer?.status === 'verified';
  const isX = j => /^xbox-/.test(String(j?.kind || ''));
  const demoOn = () => /[?&]xbox=1(&|$)/.test(String(window.location?.search || ''));
  const chip = h => `<em class="trial-chip xb-chip">${h.esc(h.t('trialTag'))}</em>`;
  const pct = n => typeof n === 'number' && Number.isFinite(n) ? `${Math.round(n * 10) / 10}%` : '';
  const at = iso => { const n = Date.parse(String(iso || '')); return Number.isFinite(n) ? Math.floor(n / 1000) : 0; };
  const slotName = (h, slot) => { const m = /^SARC0*(\d+)$/.exec(String(slot || '')); return !m ? String(slot || '') : Number(m[1]) === 15 ? h.t('xbAuto') : h.tv('xbManual', {n:Number(m[1]) + 1}); };
  const changes = (h, s) => { const n = (s.changes || []).length; return n === 1 ? h.t('xbChangeOne') : n ? h.tv('xbChanges', {n}) : h.t('xbChanged'); };
  const line = (h, ic, key, cls = '') => `<p class="xb-line ${cls}">${h.icon(ic)}<span>${h.esc(h.t(key))}</span></p>`;
  // Save to PC (Trial, ui/pccopy.js): its button on Send to Xbox; and while a PC save is open (My saves, Open a PC save; axo.xbox.where)
  // the pages, steps, clicks (xbPc*) and ticks (xb-pc-*) are PcCopyFlow's; without pccopy.js or the engine's PC part all is as before
  const PC = () => window.PcCopyFlow;
  const pcOn = (st, phone) => on(st, phone) && !!PC()?.on?.(st, phone);

  // the engine (or, in the demo, mock.js SaveDemoXbox) gets one Xbox action
  function go(h, body) {
    if (h.mock) { const next = window.SaveDemoXbox?.act(h.state(), body); if (next) h.setState(next); return; }
    void h.perform('xbox', body);
  }

  // ---- the left menu: PS5 or Xbox, and the Xbox account in place of the PS5 ----
  // 2.1.13 (the owner: "more visible ... you can click right and left, and the button goes inside and outside, and it highlights the
  // one you click"): near the top of the left menu (app.js consoleSwitch), one track; a glowing thumb slides to the console chosen
  // (.xb-switch.is-ps5 / .is-xbox, xbox.css), that side lit in its colour (the start screen's PS5 blue, Xbox green), the other dim;
  // a press sinks the side in, it pops out on release. Left / Right choose too (key). The same xbPlat as before, the same state
  const PLAT_IC = {     // the start screen's own drawings (ui/consolepick.js), small
    ps5:'<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M22 9c6-3.4 14-3.4 20 0v45c-6 3.4-14 3.4-20 0Z"/><path d="M32 11v41"/><path d="M25 59h14"/></svg>',
    xbox:'<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" focusable="false"><rect x="19" y="8" width="26" height="46" rx="4"/><circle cx="32" cy="17" r="5"/><path d="M25 47h4"/><path d="M25 59h14"/></svg>'};
  function switcher(h) {
    const st = h.state();
    if (!can(st, h.phone)) return '';
    const x = plat() === 'xbox', off = h.running() || h.pending(), pc = x && pcOn(st, h.phone);     // a PC save is open (My saves, Open a PC save): neither console is lit
    const b = (id, label, more) => { const pick = !pc && (id === 'xbox') === x, logo = window.ConsoleLogos?.[id] || ''; return `<button type="button" class="xb-plat xb-plat-${id}${pick ? ' on' : ''}" id="xb-plat-${id}" data-action="xbPlat" data-plat="${id}" aria-pressed="${pick}" ${off ? 'disabled' : ''}><span class="xb-plat-ic${logo ? ' logo' : ''}" aria-hidden="true">${logo || PLAT_IC[id]}</span><span class="xb-plat-n${logo ? ' said' : ''}">${label}</span>${more}</button>`; };   // (2026-12-25 the maker's own logo, ui/console-logos.js; the name stays for the reader)
    return `<div class="side-group xb-side" role="group" aria-labelledby="xb-side-t"><div class="side-title" id="xb-side-t">${h.esc(h.t('xbConsole'))}</div>`
      + `<div class="xb-switch is-${x ? 'xbox' : 'ps5'}${pc ? ' is-pc' : ''}${off ? ' is-off' : ''}"><span class="xb-thumb" aria-hidden="true"></span>${b('ps5', 'PS5', '')}${b('xbox', 'Xbox', chip(h))}</div></div>`;
  }
  // the switch's keys (app.js keydown): Left / Home choose PS5, Right / End Xbox, as a click on that side (so Astra XO's left part
  // sends it to the main part as ever); the focus goes along. Enter and Space are the buttons' own click
  function key(event) {
    const k = String(event?.key || ''), b = event?.target?.closest?.('.xb-switch .xb-plat');
    if (!b || !/^(ArrowLeft|ArrowRight|Home|End)$/.test(k)) return false;
    event.preventDefault?.();
    const to = b.closest('.xb-switch')?.querySelector(`#xb-plat-${k === 'ArrowLeft' || k === 'Home' ? 'ps5' : 'xbox'}`);
    if (!to || to.disabled) return true;
    to.focus?.({preventScroll:true});
    if (to.getAttribute('aria-pressed') !== 'true') to.click?.();
    return true;
  }
  // the PS5's Connect page: one clear way to Xbox on top (the same choice as the left menu's switch)
  function offer(h) {
    if (!can(h.state(), h.phone) || plat() === 'xbox') return '';
    return `<section class="xb-offer" id="xb-offer" aria-labelledby="xb-offer-t"><span class="xb-offer-ic" aria-hidden="true">${h.icon('console')}</span><div><strong id="xb-offer-t">${h.esc(h.t('xbOfferT'))}</strong> ${chip(h)}<small>${h.esc(h.t('xbOfferD'))}</small></div>`
      + `${h.button(h.t('xbOfferGo') + ' →', 'xbPlat', 'small-btn', h.running() || h.pending(), 'data-plat="xbox" id="xb-offer-go"')}</section>`;
  }
  function card(h) {
    if (pcOn(h.state(), h.phone)) return PC().card(h);
    const c = X(h.state()), who = c.identity?.gamertag || '';
    return `<div class="side-group"><div class="side-title">${h.esc(h.t('device'))}</div><div class="side-card xb-card"><div class="console-row">${h.icon('console')}<div><strong>Xbox Series X|S</strong><small>${h.esc(who || h.t('xbNotSigned'))}</small></div></div><span class="chip ${c.connected ? 'ok' : ''}"><span class="dot"></span>${h.esc(h.t(c.connected ? 'xbConnected' : 'xbNotConnected'))}</span></div></div>`;
  }

  // ---- the pages: Connect (sign in, the account), Download (the saves, open them), Upload (Send to Xbox) ----
  function page(h) {
    if (pcOn(h.state(), h.phone)) return PC().page(h);
    const c = X(h.state());
    if (S.view === 'connect' || !c.connected) return connectPage(h);
    if (S.view === 'download' || !c.open) return downloadPage(h);
    return '';                         // the saves are open: the editor's own Edit page, then send()
  }
  function connectPage(h) {
    const c = X(h.state()), off = h.blocked(), games = c.games || [];
    // 2026-12-23 SMALL TABS (the owner: "Why don't you make them like very like in a small tabs? We can click them, they will show"): the two things to do
    // first stay, the two to know are a press away (ui/info-tabs.js)
    const say = L => L.map(k=>`<li>${h.esc(h.t(k))}</li>`).join(''), know = `<ul>${say(['xbB3', 'xbB4'])}</ul>`;
    const before = `<ul>${say(['xbB1', 'xbB2'])}</ul>${window.InfoTabs ? window.InfoTabs.html('xbox', [{k:'good', icon:h.icon('shield'), title:h.t('tsWarn'), body:know}], {label:h.t('tsWarn')}) : know}`;
    const ack = `<label class="checklist xb-ack"><input type="checkbox" id="xb-ack" ${acked() ? 'checked' : ''} ${off ? 'disabled' : ''}><span><strong>${h.esc(h.t('xbAck'))}</strong><small>${h.esc(h.t('xbTested'))}</small></span></label>`;
    const account = !c.identity ? '' : `<section class="xb-account" id="xb-account" aria-labelledby="xb-acc-t"><div class="xb-acc-row"><span class="xb-acc-ic" aria-hidden="true">${h.icon('user')}</span><div><small id="xb-acc-t">${h.esc(h.t('xbAccount'))}</small><strong>${h.esc(c.identity.gamertag || '—')}</strong></div></div>`
      + (games.length ? `<p class="muted small">${h.esc(h.t('xbAccountNote'))}</p><div class="actions">${h.button(h.t('xbUse') + ' →', 'xbConfirm', 'primary', off)}</div>` : line(h, 'alert', 'xbNoGame', 'xb-warn')) + `</section>`;
    return h.heading(h.t('xbConnectTitle'), h.t('xbConnectDesc'), 0) + `<div class="card-body xb-page"><div class="instruction xb-before"><strong>${h.esc(h.t('xbBefore'))}</strong>${before}</div>${ack}`
      + `<div class="actions">${h.button(h.t('xbOpenApp'), 'xbApp', 'ghost', off)}${h.button(h.t(c.identity ? 'xbSigninAgain' : 'xbSignin'), 'xbSignin', c.identity ? 'ghost' : 'primary', off || !acked(), acked() ? '' : 'aria-describedby="xb-ack-why"')}${acked() ? '' : `<span class="muted small" id="xb-ack-why">${h.esc(h.t('xbAckFirst'))}</span>`}</div>${account}${h.logs()}</div>`;
  }
  function downloadPage(h) {
    const st = h.state(), c = X(st), off = h.blocked(), saves = c.saves || [];
    const head = h.heading(h.t('xbDownloadTitle'), h.t('xbDownloadDesc'), 1);
    const who = `<p class="xb-line xb-who">${h.icon('user')}<span>${h.esc(h.tv('xbAs', {name:c.identity?.gamertag || 'Xbox'}))}</span></p>`;
    if (!c.batch) return head + `<div class="card-body xb-page">${who}${line(h, 'clock', 'xbCloseFirst', 'instruction')}<div class="actions">${h.button(h.t('xbDownload'), 'xbDownload', 'primary', off)}</div>${h.logs()}</div>`;
    const list = saves.length ? `<ul class="xb-saves" id="xb-saves">${saves.map(s=>`<li class="xb-save"><span class="xb-save-ic" aria-hidden="true">${h.icon('save')}</span><span class="xb-save-t"><b>${h.esc(s.title || s.slot)}</b><small>${h.esc([slotName(h, s.slot), pct(s.percent), at(s.savedAt) ? h.when(at(s.savedAt)) : ''].filter(Boolean).join(' · '))}</small></span></li>`).join('')}</ul>`
      : line(h, 'alert', 'xbNoSaves', 'xb-warn');
    const main = c.open ? h.button(h.t('xbBackEdit') + ' →', 'xbBackEdit', 'primary', off) : h.button(h.t('xbOpen') + ' →', 'xbOpen', 'primary', off || !saves.length);
    const key = !c.keys && saves.length && !c.open ? line(h, 'key', 'xbKeyNote', 'muted small xb-keynote') : '';
    const more = `<div class="actions xb-more">${h.button(h.t('xbDownloadAgain'), 'xbDownload', 'ghost small-btn', off)}${h.button(h.t('xbFolder'), 'xbFolder', 'ghost small-btn', off)}${h.button(h.t('xbCopy'), 'xbCopy', 'ghost small-btn', off)}</div>`;
    return head + `<div class="card-body xb-page">${who}${list}<div class="actions">${main}</div>${key}${more}${h.logs()}</div>`;
  }
  function send(h) {
    if (pcOn(h.state(), h.phone)) return PC().send(h);
    const st = h.state(), c = X(st), t = c.transfer, off = h.blocked(), done = sent(st), back = done && t.restore;
    const mods = (st.slots || []).filter(s=>s.modified);
    const head = h.heading(h.t(back ? 'xbBackTitle' : done ? 'xbSentTitle' : 'xbSendTitle'), h.t(back ? 'xbBackDesc' : done ? 'xbSentDesc' : 'xbSendDesc'), 3);
    const list = mods.length ? `<ul class="xb-saves xb-up" id="xb-up">${mods.map(s=>`<li class="xb-save"><span class="xb-save-ic" aria-hidden="true">${h.icon(done && !back ? 'check' : 'upload')}</span><span class="xb-save-t"><b>${h.esc(s.subtitle || s.file)}</b><small>${h.esc(changes(h, s))}</small></span></li>`).join('')}</ul>` : '';
    if (done) return head + `<div class="card-body xb-page"><div class="xb-done" role="status">${h.icon('check')}<strong>${h.esc(h.t(back ? 'xbBackDone' : 'xbSentDone'))}</strong></div>${back ? '' : list}`
      + `<div class="actions">${c.canRestore && !back ? h.button(h.t('xbRestore'), 'xbRestore', 'ghost', off) : ''}${h.button(h.t('xbDownloadAgain'), 'xbDownload', 'primary', off)}</div>${line(h, 'info', 'xbAgainWhy', 'muted small')}${h.logs()}</div>`;
    const ban = banOk() ? '' : `<label class="checklist xb-ban"><input type="checkbox" id="xb-ban" ${S.banTick ? 'checked' : ''} ${off ? 'disabled' : ''}><span><strong>${h.esc(h.t('xbBan'))}</strong><small>${h.esc(h.t('xbBanWhy'))}</small></span></label>`;
    return head + `<div class="card-body xb-page">${list}<div class="banner warn xb-close" role="alert">${h.icon('alert')}<span>${h.esc(h.t('xbWarnClose'))}</span></div>${ban}${line(h, 'shield', 'xbBackupNote', 'muted small')}`
      + `<div class="actions">${h.button('← ' + h.t('xbBackToEdit'), 'editAgain', 'ghost back-btn', off)}${h.button(h.t('xbUndo'), 'xbUndo', 'ghost', off)}${c.canRestore ? h.button(h.t('xbRestore'), 'xbRestore', 'ghost', off) : ''}${h.button(h.t('xbSend') + ' →', 'xbSend', 'primary', off || !(banOk() || S.banTick))}</div>${PC()?.lastStep?.(h) || ''}${h.logs()}</div>`;
  }
  // the edit page: whose saves these are, that nothing goes before Send to Xbox; Save Swap is the PS5's for now
  const editLine = h => pcOn(h.state(), h.phone) ? PC().editLine(h) : `<div class="banner info xb-editline" role="status">${h.icon('console')}<span><strong>${h.esc(h.tv('xbEditAs', {name:X(h.state()).identity?.gamertag || 'Xbox'}))}</strong> ${h.esc(h.t('xbEditStay'))}</span>${chip(h)}</div>`;
  const swapNote = h => line(h, 'info', 'xbSwapPs5', 'muted small xb-swapnote');
  // 2.1.12 View logs on the Xbox pages: its Copy log button (Xbox testers send us what the task did; app.js logText says what)
  const logCopy = h => h.button(h.t('xbCopyLog'), 'xbCopyLog', 'ghost small-btn xb-copylog', false, 'id="xb-copylog"');

  // ---- the steps of the left menu and the top: 0 Connect, 1 Download, 2 Edit save, 3 Upload ----
  function step(st) {
    if (pcOn(st, false)) return PC().step(st);
    const c = X(st), j = st?.job || {};
    if (j.status === 'running') return ({'xbox-signin':0, 'xbox-confirm':0, 'xbox-app':0, 'xbox-download':1, 'xbox-editor':1, 'xbox-backup':1, 'xbox-folder':1, 'xbox-upload':3, 'xbox-restore':3, 'xbox-undo':2, patch:2})[j.kind] ?? 2;
    if (!c.connected || S.view === 'connect') return 0;
    if (!c.open || S.view === 'download') return 1;
    return st.readyToUpload ? 3 : 2;
  }
  function canGo(st, i) {
    if (pcOn(st, false)) return PC().canGo(st, i);
    const c = X(st);
    if (i === 0) return true;                             // sign in again, or another account
    if (i === 1) return !!c.connected;
    if (i === 2) return !!c.open && !sent(st);            // after a send the cloud is newer: a new download first
    return i === 3 && !!c.open && !!st.readyToUpload;
  }
  function goStep(h, i) {
    if (pcOn(h.state(), h.phone)) { PC().goStep(h, i); return; }
    S.view = i === 0 ? 'connect' : i === 1 ? 'download' : '';
    h.toEdit(i === 2);
  }
  // "Next": one plain line for every Xbox state (null: no line)
  function coach(h) {
    if (pcOn(h.state(), h.phone)) return PC().coach(h);
    const st = h.state(), c = X(st), j = st.job || {}, t = k => h.t(k);
    if (h.running()) return ['clock', h.stage(j.stage) || t('xbWorking'), isX(j) ? t('xbCoachWait') : ''];
    if (!c.connected || S.view === 'connect') return c.identity ? ['user', t('xbCoachUseT'), t('xbCoachUse')] : ['console', t('xbCoachSigninT'), t('xbCoachSignin')];
    if (!c.open) return c.batch ? ['edit', t('xbCoachOpenT'), t('xbCoachOpen')] : ['download', t('xbCoachDownloadT'), t('xbCoachDownload')];
    if (S.view === 'download') return null;              // the saves are open: the page's own button leads back
    if (sent(st)) return ['check', t('xbCoachSentT'), t('xbCoachSent')];
    if (st.readyToUpload && !h.editAgain()) return ['upload', t('xbCoachSendT'), t('xbCoachSend')];
    return h.changeCount() ? ['edit', t('xbCoachReviewT'), t('xbCoachReview')] : ['bolt', t('xbCoachPickT'), t('xbCoachPick')];
  }
  // the error page's button: back to the Xbox page, or a new download where the cloud moved on
  const recovery = error => ['xbox_cloud_changed', 'xbox_download_again'].includes(error?.code) ? ['xbDownload', 'xbDownloadAgain'] : PC()?.recovery?.(error) || ['dismiss', 'xbBack'];

  // ---- clicks and ticks ----
  function setPlat(h, p) {
    if (!['xbox', 'ps5'].includes(p) || h.running() || h.pending()) return;
    if (p === 'xbox' && pcOn(h.state(), h.phone)) { PC().toCloud?.(h); return; }     // from an open PC save to the Xbox pages
    if (p === plat()) return;
    if (p === 'ps5' && X(h.state()).open) go(h, {action:'leave'});   // the PS5's own session comes back as it was (sent while Xbox is on)
    if (p === 'ps5') PC()?.away?.(h);                                // and the PC copy's saves are given back too
    S.plat = p; put(KEY, p); S.view = ''; S.chain = '';
    h.leaveViews();
    h.render();
  }
  function action(a, el, h) {
    if (!/^xb[A-Z]/.test(a)) return false;
    if (/^xbPc[A-Z]/.test(a)) return !!PC()?.action(a, el, h);       // PC copy (Trial): its own clicks, the choice among them
    if (a === 'xbPlat') { setPlat(h, el?.dataset?.plat); return true; }
    if (a === 'xbCopyLog') { void h.copyLog().then(ok=>h.toast(h.t(ok ? 'xbLogCopied' : 'xbLogNoCopy'), ok ? 'ok' : 'error')); return true; }   // during a task too
    if (h.running() || h.pending()) return true;
    const st = h.state(), c = X(st);
    if (a === 'xbApp') go(h, {action:'app'});
    else if (a === 'xbSignin') { if (acked()) { S.view = 'connect'; S.chain = ''; go(h, {action:'signin'}); } }
    else if (a === 'xbConfirm') { S.chain = 'open'; go(h, {action:'confirm', titleId:String(c.games?.[0]?.id || '')}); }
    else if (a === 'xbDownload') { const yes = () => { S.view = ''; S.chain = 'open'; go(h, {action:'download'}); };   // 2026-12-23 HOOK (APPTEXT #41): the page's own window
      if (!st.readyToUpload || sent(st)) yes(); else if (window.AskBox) window.AskBox.ask({text:h.t('xbDropAsk'), ok:h.t('askDlOk')}, yes); else if (window.confirm(h.t('xbDropAsk'))) yes(); }
    else if (a === 'xbOpen') { S.view = ''; go(h, {action:'editor', fetchKeys:true}); }
    else if (a === 'xbBackEdit') { S.view = ''; h.toEdit(false); }
    else if (a === 'xbFolder') go(h, {action:'folder', which:'download'});
    else if (a === 'xbCopy') go(h, {action:'backup'});
    else if (a === 'xbSend') { if (banOk() || S.banTick) { if (!banOk()) { S.ban = true; put(BAN, '1'); } go(h, {action:'upload', confirmed:true}); } }
    else if (a === 'xbRestore') { const yes = () => go(h, {action:'restore', confirmed:true});
      if (window.AskBox) window.AskBox.ask({text:h.t('xbRestoreAsk'), ok:h.t('askRestoreOk')}, yes); else if (window.confirm(h.t('xbRestoreAsk'))) yes(); }
    else if (a === 'xbUndo') { if (h.mock) { const next = window.SaveDemoXbox?.undo(st); if (next) h.setState(next); } else void h.perform('restore'); }   // the engine: xbox_undo
    else return false;
    return true;
  }
  function input(el, h) {
    if (/^xb-pc-/.test(el?.id || '')) return !!PC()?.input(el, h);   // PC copy (Trial): its ticks
    if (el?.id === 'xb-ack') { S.ack = !!el.checked; put(ACK, S.ack ? '1' : '0'); h.render(); return true; }
    if (el?.id === 'xb-ban') { S.banTick = !!el.checked; h.render(); return true; }
    return false;
  }
  // a state came: a finished Xbox task leads on (the chain), and a page on PS5 gives back Xbox saves the engine still holds
  function follow(h) {
    PC()?.follow?.(h);                 // PC copy (Trial): its own chain, and its saves given back off the PC copy
    const st = h.state(), j = st?.job;
    if (h.mock && demoOn()) S.demo = X(st);
    // 2.1.12 (a user's video: Open in the editor showed the Edit page for a moment, then the Download page, every time): Astra XO's
    // left column (?part=side) reads the state too, and with its old console (PS5) it gave the Xbox saves back as soon as they
    // opened. It only shows now; its clicks run in the main part, which leads on and gives Xbox saves back when PS5 is chosen
    if (h.side) return;
    if (st && !h.mock && !h.phone && (!on(st, h.phone) || pcOn(st, h.phone)) && X(st).open && j?.status !== 'running' && !S.leaving) {
      S.leaving = true;
      void Promise.resolve().then(()=>h.request('xbox', {action:'leave'})).catch(()=>{}).finally(()=>{ S.leaving = false; });
    }
    if (S.seen === null) { S.seen = j && j.status !== 'running' ? j.id : -1; return; }    // a task that ended before this page: old news
    if (!j || j.status === 'running' || j.id === S.seen || !(isX(j) || j.kind === 'patch')) return;
    S.seen = j.id;
    if (j.status !== 'done') { S.chain = ''; return; }    // the error page says why; nothing more starts
    const next = body => void Promise.resolve().then(()=>go(h, body));
    const c = X(st);
    if (j.kind === 'xbox-confirm') { S.view = ''; if (S.chain) next({action:'download'}); }
    else if (j.kind === 'xbox-download') { S.view = ''; if (S.chain && (c.saves || []).length) next({action:'editor', fetchKeys:true}); S.chain = ''; }
    else if (j.kind === 'xbox-editor') { S.view = ''; h.toEdit(false); h.toast(h.t('xbToastOpen')); }
    else if (j.kind === 'xbox-upload') h.toast(h.t('xbToastSent'));
    else if (j.kind === 'xbox-restore') h.toast(h.t('xbToastBack'));
    else if (j.kind === 'xbox-backup' && j.stage === 'xbox_backup_saved') h.toast(h.t('xbToastCopy'));
  }
  // the demo (?mock=1&xbox=1): every scene keeps the demo's Xbox cloud as it stands
  function scene(id, fixture) {
    PC()?.scene?.(id, fixture);       // and its PC copy
    if (!demoOn() || !fixture?.state) return;
    fixture.state.xboxCloud = JSON.parse(JSON.stringify(S.demo || window.SaveDemoXbox?.cloud() || {supported:true}));
  }
  const state = () => ({plat:plat(), ack:acked(), ban:banOk(), banTick:S.banTick, view:S.view, chain:S.chain});
  window.XboxFlow = Object.freeze({on, can, switcher, key, offer, card, page, send, editLine, swapNote, logCopy, step, canGo, goStep, coach, recovery, action, input, follow, scene, state});
})();
