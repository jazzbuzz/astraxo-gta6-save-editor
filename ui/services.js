'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2.1.23 The smart connection on the page (the owner, 2026-12-21: "fix the garlic and velocity properly ... very smart. If any
// error happens, it will fix itself. Don't let it go in a loop or get stuck ... Make it super so it can detect the key").
// GarlicSaves and Velocity do every save task together (engine/smart.py); here is what the user sees of it:
//   hero     on Connect, Pair and Download: what it is, the one choice (Automatic, Velocity, GarlicSaves), how both are doing
//   side     the same choice, small, in the left menu
//   line     while a task runs at both: what each one does now, a clock, and "Log in to GarlicSaves" when that would speed it up
//            (the task takes the key at once, no restart)
//   waiting  a download that is on this PC but not unlocked yet ("Unlock now", no PS5), or saves of the open one that are not
//   help     an error page of a save service: the way on (Automatic, the login)
// The state: velocity.mode, garlic {hasKey, login, trouble}, services (their public numbers), job.svc, unlockWait, notUnlocked.
// Its words: ui/services.locales.js; its looks: ui/services.css. h: what it gets of app.js (svHost).
window.Services = (() => {
  const MODES = ['auto', 'velocity', 'garlic'], NAMES = {velocity:'Velocity', garlic:'GarlicSaves'};
  const num = n => Number.isFinite(n) && n >= 0 ? n : null;
  const mode = h => { const v = h.state()?.velocity; return MODES.includes(v?.mode) ? v.mode : v?.onlyGarlic || v?.on !== true ? 'garlic' : 'auto'; };
  const label = (h, m) => m === 'auto' ? h.t('svAuto') : NAMES[m];
  const slow = h => { const g = h.state()?.garlic; return !!g && mode(h) !== 'garlic' && (!g.hasKey || g.trouble === 'refused'); };   // a login would speed it up
  // the words for the login that speeds it up: plainer when Velocity's line is very long (2026-12-21: 500 jobs for 10 PS5s)
  const VERY_BUSY = 150;
  const faster = (h, queued, full) => { const n = num(queued); return n !== null && n >= VERY_BUSY || full && n !== null ? h.tv('svBusy', {n}) : h.t('svFast'); };
  function picker(h, at) {
    const now = mode(h), off = h.off();
    return `<div class="sv-pick" role="group" aria-label="${h.esc(h.t('svTitle'))}">${MODES.map(m=>`<button type="button" class="sv-opt${m === now ? ' on' : ''}" id="sv-${at}-${m}" data-action="svMode" data-mode="${m}" aria-pressed="${m === now}" ${off ? 'disabled' : ''}><b>${h.esc(label(h, m))}</b>${m === 'auto' && at === 'hero' ? `<em>${h.esc(h.t('svBest'))}</em>` : ''}</button>`).join('')}</div>`;
  }
  const about = h => h.t({auto:'svAutoD', velocity:'svVelD', garlic:'svGarD'}[mode(h)]);
  const loginBtn = (h, cls = 'small-btn primary') => h.phone ? '' : h.button(h.t('svLogin'), 'svLogin', cls, h.dead());
  // the user's own login while he waits: the code to approve, else the button
  function login(h) {
    const l = h.state()?.garlic?.login || {};
    if (l.status === 'pending' && l.code && !l.approved) return `<p class="sv-code" role="status"><span class="dot"></span>${h.esc(h.tv('svCode', {code:l.code}))} ${h.phone ? '' : h.button(h.t('keyReopen'), 'svLogin', 'link-btn', h.dead())}</p>`;
    return loginBtn(h);
  }
  const trouble = h => { const k = h.state()?.garlic?.trouble; return mode(h) === 'garlic' ? '' : k === 'daily' ? h.t('svDaily') : k === 'refused' ? h.t('svRefused') : ''; };
  function hero(h) {
    const s = h.state();
    if (!s?.velocity || h.phone) return '';
    const now = mode(h), g = s.garlic || {}, info = s.services || {}, bad = trouble(h);
    const bits = list => list.filter(Boolean).map(x=>h.esc(x)).join(' · ');
    const row = (k, ok, text) => `<li class="sv-row${ok ? ' ok' : ''}${now !== 'auto' && now !== k ? ' out' : ''}" id="sv-row-${k}"><span class="dot" aria-hidden="true"></span><b>${NAMES[k]}</b>${k === 'velocity' ? `<em class="trial-chip">${h.esc(h.t('vtyTrial'))}</em>` : ''}<span>${text}</span></li>`;   // Trial: a save Velocity locked was not loaded on the owner's PS5 yet
    const G = info.garlic || {}, V = info.velocity || {}, n = num(G.workers), q = num(V.queued);
    const rows = row('garlic', !!g.hasKey && !g.trouble, bits([h.t(g.hasKey ? 'svIn' : 'svOut'), n === null ? '' : h.tv('svOnline', {n})]))
      + row('velocity', s.velocity.saves !== false, bits([h.t('svNoAcc'), q === null ? '' : h.tv('svLine', {n:q})]));
    const tip = bad ? `<p class="sv-tip warn" id="sv-tip">${h.icon('key')}<span>${h.esc(bad)}</span>${g.trouble === 'refused' ? login(h) : ''}</p>`
      : slow(h) ? `<p class="sv-tip${q !== null && q >= VERY_BUSY ? ' warn' : ''}" id="sv-tip">${h.icon('bolt')}<span>${h.esc(faster(h, q))}</span>${login(h)}</p>` : '';
    return `<section class="sv-hero ${now}" id="sv-hero" aria-labelledby="sv-title"><span class="sv-badge" aria-hidden="true">${h.icon('bolt')}</span><div class="sv-copy"><h2 id="sv-title">${h.esc(h.t('svTitle'))}</h2><p class="sv-lead">${h.esc(now === 'auto' ? h.t('svLead') : about(h))}</p><ul class="sv-rows">${rows}</ul></div>${picker(h, 'hero')}${tip}</section>`;
  }
  function side(h) {
    if (!h.state()?.velocity || h.phone) return '';
    return `<div class="sv-side" id="sv-side">${picker(h, 'side')}<small class="muted">${h.esc(trouble(h) || about(h))}</small></div>`;
  }
  const left = until => { const s = Math.max(0, Math.round((Number(until) || 0) - Date.now() / 1000)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
  const UNTIL = {limit:'svgLimit', closed:'svgClosed', full:'svvFull'};      // states with a countdown: asked again then
  const STEP = {send:'svvSend', queue:'svvQueue', work:'svvWork', get:'svvGet'};
  // [text, look] of what a service does now; look: 'go' (at work), 'wait' (cannot now), 'bad' (gave up)
  function garlicNow(h, g) {
    const j = h.state().job?.garlicJob;
    if (g.state === 'run') return [j && num(j.pos) && num(j.total) ? h.tv('svgPos', {n:j.pos, of:j.total}) : j && typeof j === 'object' ? h.gsStep(j) : h.t('gsSend'), 'go'];
    if (g.state === 'limit' || g.state === 'closed') return [h.tv(g.state === 'limit' ? 'svgLimit' : 'svgClosed', {t:left(g.until)}), 'wait'];
    return [h.t({nokey:'svgNoKey', daily:'svgDaily', refused:'svgRefused'}[g.state] || 'svgFailed'), g.state === 'failed' ? 'bad' : 'wait'];
  }
  function velocityNow(h, v) {
    if (v.state === 'full') return [h.tv('svvFull', {t:left(v.until)}), 'wait'];
    if (v.state === 'run') { const q = v.step === 'queue' ? num(v.queued) : null; return [h.t(STEP[v.step] || 'svvWork') + (q ? ` · ${h.tv('svLine', {n:q})}` : ''), 'go']; }
    return [h.t(v.state === 'closed' ? 'svvClosed' : 'svvFailed'), 'bad'];
  }
  function line(h) {
    const s = h.state(), j = s?.job?.svc;
    if (!h.running() || !j || typeof j !== 'object') return '';
    const rows = [];
    for (const [k, now] of [['garlic', garlicNow], ['velocity', velocityNow]]) {
      const x = j[k];
      if (!x || typeof x !== 'object' || x.state === 'done') continue;
      const [text, look] = now(h, x);
      rows.push(`<li class="sv-now ${look}" id="sv-now-${k}"><span class="sv-mark" aria-hidden="true"></span><b>${NAMES[k]}</b><span${x.until && UNTIL[x.state] ? ` id="sv-until-${k}" data-until="${Number(x.until) || 0}" data-key="${UNTIL[x.state]}"` : ''}>${h.esc(text)}</span></li>`);
    }
    const g = j.garlic?.state, busy = num(j.velocity?.queued) ?? num(s.services?.velocity?.queued);
    const quick = ['nokey', 'refused'].includes(g) ? `<div class="sv-faster">${h.icon('bolt')}<span>${h.esc(g === 'refused' ? h.t('svRefused') : faster(h, busy, j.velocity?.state === 'full'))}</span>${login(h)}</div>` : '';
    return `<div class="sv-line" id="sv-line"><div class="sv-line-top"><strong>${h.esc(h.t('svTitle'))}</strong><span class="chip">${h.icon('clock')}<span class="screen-reader">${h.esc(h.t('gsClock'))}</span><span id="sv-clock" class="mono">${h.elapsed(j.since)}</span></span></div><ul class="sv-nows" role="status">${rows.join('')}</ul>${quick}<p class="sv-note">${h.esc(h.t('svNormal'))}</p></div>`;
  }
  // once a second (app.js tick): the clock, and how long until GarlicSaves is asked again
  function tick(h) {
    const c = document.getElementById('sv-clock'), j = h.state()?.job?.svc;
    if (c && j) c.textContent = h.elapsed(j.since);
    for (const k of ['garlic','velocity']) { const u = document.getElementById('sv-until-' + k); if (u) u.textContent = h.tv(u.dataset.key, {t:left(u.dataset.until)}); }
  }
  const saveName = f => f === 'sdimg_sce_sdmemory' ? 'Autosave' : String(f).replace('sdimg_SAVEDATA', '');
  function waiting(h) {
    const s = h.state(), w = s?.unlockWait, m = s?.notUnlocked;
    if (h.running()) return '';
    if (w && num(w.count)) return `<section class="sv-wait" id="sv-wait" role="status">${h.icon('save')}<div><strong>${h.esc(h.t('svWaitT'))}${w.name ? ` <small>${h.esc(w.name)}</small>` : ''}</strong><p>${h.esc(h.tv('svWaitD', {n:w.count}))}</p></div>${h.button(h.t('svWaitGo'), 'svUnlock', 'primary', h.off())}</section>`;
    if (m?.later && Array.isArray(m.files) && m.files.length) return `<section class="sv-wait some" id="sv-later" role="status">${h.icon('save')}<div><p>${h.esc(h.tv('svLater', {n:m.files.length}))}</p></div>${h.button(h.t('svLaterGo'), 'svUnlock', 'small-btn', h.off())}</section>`;
    if (Array.isArray(m?.files) && m.files.length) return `<section class="sv-wait some" id="sv-miss" role="status">${h.icon('save')}<div><p>${h.esc(h.tv('svMiss', {names:m.files.map(saveName).join(', ')}))}</p></div>${h.button(h.t('svAgain'), 'svUnlock', 'small-btn', h.off())}</section>`;
    return '';
  }
  const MINE = ['unlock_failed', 'lock_failed', 'service_failed', 'garlic_busy', 'garlic_down', 'garlic_unreachable', 'velocity_unreachable', 'key_rejected', 'no_key', 'pair_failed'];
  function help(h, error) {
    if (h.phone || !h.state()?.velocity || !(MINE.includes(error?.code) || /^No PS5 transfer key:/.test(String(error?.detail || '')))) return '';
    if (mode(h) !== 'auto') return `<div class="sv-help" id="sv-help">${h.icon('bolt')}<span>${h.esc(h.t('svUseAutoD'))}</span>${h.button(h.t('svUseAuto'), 'svMode', 'small-btn primary', h.off(), 'data-mode="auto" id="sv-use-auto"')}</div>`;
    return slow(h) && !['no_key', 'key_rejected'].includes(error?.code) ? `<div class="sv-help" id="sv-help">${h.icon('bolt')}<span>${h.esc(h.t('svFast'))}</span>${login(h)}</div>` : '';
  }
  function action(name, el, h) {
    if (name === 'svMode') { if (MODES.includes(el?.dataset?.mode) && el.dataset.mode !== mode(h)) void h.perform('velocity', {mode:el.dataset.mode}); return true; }
    if (name === 'svUnlock') { void h.perform('unlock_again'); return true; }
    if (name === 'svLogin') { void h.login(); return true; }
    return false;
  }
  return {MODES, mode, hero, side, line, tick, waiting, help, action, slow};
})();
