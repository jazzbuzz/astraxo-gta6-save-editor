'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2.1.12 Choose your console (the owner, 2026-12-19: "when my tool opens, to open very nice, very like Galaxy style, PS5, Xbox.
// Choose your console like this ... very animated ... people can press save my preference ... they can switch to Xbox if they
// want ... a toggle down"). A full-window start screen over the page where Xbox can work: Windows, the engine's Xbox part, the
// PC page (never the phone page, never the left part of Astra XO's two-part layout; on Mac and Linux the engine has no Xbox
// part, so the page opens with the PS5 as ever).
// 2.1.13 the opening made cinematic (the owner: "cinematic, go all in for it, like cinema ... 3.5 ... not too long ... Galaxy
// style, and then it shows you [the cards]"): 3.4 s until everything is there, a click or any key skips it at once.
//   0.0-0.6 s  deep black; one point of light ignites with an anamorphic flare (a long horizontal streak); film grain, vignette
//   0.4-1.65   the camera flies forward: a star tunnel whose streaks speed up and ease out (near and far stars), the nebula
//              blooms in and turns slowly; a small camera shake as it settles
//   1.25-2.3   the AstraXO name forms: light particles fly out of the point into its letters, the letters come in with a
//              colour fringe that settles, a light sweep and a glow pulse; GTA VI SAVE EDITOR tracks in
//   2.35-3.4   the name moves up, "Choose your console" fades up, the PS5 and Xbox cards fly in from depth (blur to sharp)
//              one after the other with a light along their edge; then a slow galaxy that follows the mouse a little
// A click on a card (or Enter: the focused card, else the glowing one, the last choice) chooses that console the same way the
// left menu's PS5 / Xbox switch does (XboxFlow's xbPlat, through the host); the card's colour bursts out, the stars streak
// once more and the screen dissolves into the page (about 0.5 s).
// "Remember my choice" (off by default): next time no start screen, the editor opens with the saved console (axo.platform,
// which the left menu's switch keeps up to date). "Show the start screen" under that switch opens it again and turns Remember
// off. Its words: ui/consolepick.locales.js; its looks: ui/consolepick.css (text, cards, flare: CSS transforms, opacity and
// filters on one timeline). One canvas draws the stars and the particles: requestAnimationFrame, the pixel ratio capped,
// a capped number of stars and particles, paused while the window is hidden. Less movement wanted (prefers-reduced-motion):
// a 0.4 s fade, the stars standing still.
// Safe by design: it lives outside #app (app.js's redraws never touch it); it opens only when its words and its looks are
// there; any error closes it and gives the page back; without app.js a click still keeps the choice for the page.
(() => {
  const KEY = 'axo.platform', REM = 'axo.consolepick.remember', LANG_KEY = 'gta6-save-editor.language';
  const INTRO = 3400;                                  // ms: the opening; then everything is there
  const CARD_AT = {ps5:2900, xbox:3000};               // ms: a card has flown in far enough that a click (or Enter) on it is a choice
  const FORM = 1200, FORMED = 1950, FADED = 2350;      // ms: the particles leave the light, reach the letters, are gone
  const MAX_STARS = 600, MAX_PARTS = 900;
  const NAME = {ps5:'PS5', xbox:'Xbox'};
  const LAN = /^(10\.\d+|172\.(1[6-9]|2\d|3[01])|192\.168)\.\d+\.\d+$/;   // the phone page: this PC's home-network address (as app.js)
  const S = {el:null, open:false, shown:false, held:false, decided:false, t0:0, skip:false, calm:false, lang:'', host:null, plat0:'', picked:'', want:'', hover:'', focus:'', mx:0, my:0, pf:0};
  const get = k => { try { return window.localStorage?.getItem(k) ?? null; } catch { return null; } };
  const put = (k, v) => { try { window.localStorage?.setItem(k, v); } catch { /* a private window keeps nothing */ } };
  // 2.1.16 hotfix (a user: "Finds my PS5 then keeps going to this screen"): it came back on every load of the page (Astra XO
  // loading its parts again, the editor restarting, a reconnect). This app session's decision is kept in sessionStorage, which
  // Astra XO's two parts share and a reload keeps: once made, the screen never opens by itself again in this session
  const SEEN = 'axo.consolepick.seen';
  const seen = () => { try { return window.sessionStorage?.getItem(SEEN) === '1'; } catch { return false; } };
  const markSeen = () => { try { window.sessionStorage?.setItem(SEEN, '1'); } catch { /* no session storage: this page only */ } };
  const copy = () => window.UI_COPY || {};
  const lang = () => { const h = S.host?.lang?.(); if (h && copy()[h]) return h; const v = get(LANG_KEY); return v && Object.hasOwn(copy(), v) ? v : 'en'; };
  const t = k => String(copy()[lang()]?.[k] ?? copy().en?.[k] ?? '');
  const tv = (k, vars) => t(k).replace(/\{(\w+)\}/g, (m, n) => n in vars ? String(vars[n]) : m);
  const plat = () => { const p = window.XboxFlow?.state?.().plat; return p === 'xbox' || p === 'ps5' ? p : get(KEY) === 'xbox' ? 'xbox' : 'ps5'; };
  const setVar = (el, k, v) => el?.style?.setProperty?.(k, v);
  const ready = () => S.skip || S.calm || Date.now() - S.t0 >= INTRO;
  const arrived = p => ready() || Date.now() - S.t0 >= (CARD_AT[p] ?? INTRO);
  // 2026-12-25 (the owner: "real photo of PS5 and Xbox ... these are so fake"): each console as photographed (console-ps5.webp, console-xbox.webp; whose photos
  // they are: NOTICE.md) over its maker's own logo (ui/console-logos.js); the drawings below stand there only where those files are missing
  const PHOTO = p => window.ConsoleLogos?.[p] ? `<span class="cp-ic photo" aria-hidden="true"><img src="console-${p}.webp" alt="" draggable="false"></span>` : `<span class="cp-ic" aria-hidden="true">${ICON[p]}</span>`;
  const NAMED = (p, name) => window.ConsoleLogos?.[p] ? `<span class="cp-logo" aria-hidden="true">${window.ConsoleLogos[p]}</span><span class="cp-said">${name}</span>` : name;
  const ICON = {
    ps5:'<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" focusable="false"><path d="M22 9c6-3.4 14-3.4 20 0v45c-6 3.4-14 3.4-20 0Z"/><path d="M32 11v41"/><path d="M25 59h14"/></svg>',
    xbox:'<svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" focusable="false"><rect x="19" y="8" width="26" height="46" rx="4"/><circle cx="32" cy="17" r="5"/><path d="M25 47h4"/><path d="M25 59h14"/></svg>'
  };

  // ---- should it open by itself? early: before app.js, held out of sight; follow: the first state decides ----
  // early: Windows, the PC page, Remember off, not decided yet in this app session (the demo only with its Xbox, ?mock=1&xbox=1):
  // the screen is made but held (invisible, nothing runs, the page not blocked). The first state decides: it shows only on a
  // first start with nothing going on (2.1.16: never with a console found or connected, a save open, changes ready, a task
  // running, an error page, an Xbox account or saves open), else it goes without ever showing.
  function early(env = {}) {
    const ua = String(env.ua ?? window.navigator?.userAgent ?? ''), sp = new URLSearchParams(String(env.search ?? window.location?.search ?? ''));
    const host = String(env.hostname ?? window.location?.hostname ?? '');
    if (!/Windows NT/.test(ua) || /Mobile|Android|iPhone|iPad|Xbox/.test(ua)) return false;
    if (sp.get('phone') === '1' || LAN.test(host) || sp.get('part') === 'side') return false;
    if (sp.get('mock') === '1' && sp.get('xbox') !== '1') return false;
    if (env.seen ?? seen()) return false;
    return !(env.remembered ?? get(REM) === '1');
  }
  // the engine is already in the middle of something: a console, a save, a task, an error, an Xbox account (the demo always has
  // its PS5 and saves: there only the session counts)
  function busy(st) {
    const j = st.job || {}, x = st.xboxCloud || {};
    return !!(st.console || st.paired || st.hasSession || st.readyToUpload || j.status === 'running' || j.status === 'error' || x.connected || x.open || x.identity || x.batch);
  }
  function wanted(h) {
    const st = h.state();
    return !!st && !h.phone && h.part !== 'side' && get(REM) !== '1' && !seen() && !h.running() && (h.mock || !busy(st)) && !!window.XboxFlow?.can?.(st, h.phone);
  }
  // app.js calls this after every drawing of the page
  function follow(h) {
    S.host = h;
    try {
      if (!S.decided && h.state()) {
        S.decided = true;
        const ok = wanted(h);
        markSeen();                                    // decided for this app session, whatever it is
        if (ok && !S.el) mount();
        else if (ok && S.held) reveal();
        else if (!ok && S.open) close('', true);
      }
      if (S.open) {
        if (S.lang !== lang()) words();
        if (!S.picked && plat() !== S.plat0) close(plat(), false);   // switched in the left menu meanwhile (Astra XO's left part): that is the choice
      }
      if (S.want && (plat() === S.want || h.running())) S.want = '';
      else if (S.want && !h.pending()) { const p = S.want; S.want = ''; h.pick(p); if (plat() !== p) S.want = p; }   // the page was busy at the click: now
    } catch { drop(); }
  }

  // ---- the screen ----
  function card(p) {
    const x = p === 'xbox', def = S.plat0 === p, last = def && get(KEY) !== null;
    return `<div class="cp-slot cp-slot-${p}"><button type="button" class="cp-card cp-${p}${def ? ' is-def' : ''}" id="cp-${p}" data-plat="${p}" aria-labelledby="cp-${p}-n${x ? ' cp-xbox-chip' : ''}" aria-describedby="cp-${p}-d${last ? ` cp-${p}-last` : ''}">`
      + `<span class="cp-glow" aria-hidden="true"></span><span class="cp-shine" aria-hidden="true"></span>`
      + (x ? `<em class="trial-chip cp-chip" id="cp-xbox-chip" data-w="trialTag"></em>` : '') + (last ? `<span class="cp-last" id="cp-${p}-last" data-w="cpLast"></span>` : '')
      + `${PHOTO(p)}<span class="cp-name" id="cp-${p}-n">${x ? NAMED(p, 'Xbox') + '<small> Series X|S</small>' : NAMED(p, 'PS5')}</span>`
      + `<span class="cp-note" id="cp-${p}-d" data-w="${x ? 'cpXboxNote' : 'cpPs5Note'}"></span></button></div>`;
  }
  const WORD = cls => `<span class="${cls}"><span>Astra</span><span class="x">XO</span></span>`;   // a copy of the name over it (colour fringe, light sweep)
  const html = () => `<div class="cp-world" aria-hidden="true"><div class="cp-nebula"><i class="n1"></i><i class="n2"></i><i class="n3"></i><i class="n4"></i><i class="n5"></i></div><canvas class="cp-stars"></canvas></div>`
    + `<div class="cp-flood f-ps5" aria-hidden="true"></div><div class="cp-flood f-xbox" aria-hidden="true"></div>`
    + `<div class="cp-ignite" aria-hidden="true"><i class="cp-halo"></i><i class="cp-band"></i><i class="cp-streak"></i><i class="cp-ghost g1"></i><i class="cp-ghost g2"></i><i class="cp-core"></i></div><div class="cp-burst" aria-hidden="true"></div>`
    + `<div class="cp-stage"><div class="cp-brand" aria-hidden="true"><span class="cp-wm"><span class="wm-a">Astra</span><span class="wm-xo">XO</span>${WORD('cp-ca cp-ca-r')}${WORD('cp-ca cp-ca-b')}${WORD('cp-shine-t')}</span><span class="cp-brand-sub">GTA VI Save Editor</span></div>`
    + `<h1 class="cp-title" id="cp-title" tabindex="-1" data-w="cpTitle"></h1><p class="cp-sub" id="cp-sub" data-w="cpSub"></p>`
    + `<div class="cp-cards">${card('ps5')}${card('xbox')}</div>`
    + `<div class="cp-foot">`
    + (window.LiteMode ? `<label class="cp-remember cp-lite" for="cp-lite"><input type="checkbox" id="cp-lite"${window.LiteMode.on() ? ' checked' : ''}><span class="lite-ic" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor" focusable="false"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg></span><span class="lite-tx"><em data-w="liteAsk"></em><b data-w="liteName"></b><small data-w="liteNote"></small></span><i class="lite-knob" aria-hidden="true"></i></label>` : '')   // 2026-12-25 Lite mode (ui/lite.js), big: the owner: "very clear so people can see it"
    + `<label class="cp-remember" for="cp-remember"><input type="checkbox" id="cp-remember"><span><b data-w="cpRemember"></b><small data-w="cpRememberD"></small></span></label>`
    + `<p class="cp-hint" id="cp-hint" aria-hidden="true"></p></div></div><p class="cp-skiphint" aria-hidden="true" data-w="cpSkip"></p>`
    + `<div class="cp-grain" aria-hidden="true"></div><div class="cp-vignette" aria-hidden="true"></div>`;
  function words() {
    const el = S.el;
    if (!el) return;
    S.lang = lang();
    el.setAttribute('lang', window.UI_LANGUAGES?.[S.lang]?.locale || S.lang);
    for (const x of el.querySelectorAll('[data-w]')) x.textContent = t(x.getAttribute('data-w'));
    const hint = el.querySelector('#cp-hint');
    if (hint) hint.textContent = tv('cpEnter', {name:NAME[S.plat0] || 'PS5'});
  }
  function mount(held = false) {
    const d = window.document;
    if (!d?.body || typeof d.createElement !== 'function' || !copy().en?.cpTitle) return false;
    if (S.el) gone(S.el);
    try {
      S.calm = window.LiteMode?.on?.() || !!window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;
      S.plat0 = plat(); S.picked = ''; S.want = ''; S.hover = ''; S.focus = ''; S.skip = S.calm;
      const el = d.createElement('div');
      for (const [k, v] of Object.entries({id:'cp', class:'cp' + (S.calm ? ' cp-calm' : '') + (held ? ' cp-held' : ''), role:'dialog', 'aria-modal':'true', 'aria-labelledby':'cp-title', 'aria-describedby':'cp-sub', 'data-hot':''})) el.setAttribute(k, v);
      el.innerHTML = html();
      d.body.appendChild(el);
      if (typeof window.getComputedStyle === 'function' && window.getComputedStyle(el).position !== 'fixed') { el.remove(); return false; }   // its looks did not load: the page as ever
      S.el = el; S.open = true; S.held = held; S.t0 = Date.now();
      words();
      for (const [type, fn] of [['change', onLite], ['click', onClick], ['keydown', onKey], ['pointermove', onMove], ['pointerover', onOver], ['pointerleave', onOver], ['focusin', onFocus]]) el.addEventListener(type, fn);
      el.addEventListener('animationend', e => { if (e.target === el && !S.open) gone(el); });
      if (!held) reveal();
      return true;
    } catch { drop(); return false; }
  }
  // on screen now: the page under it closed to the keyboard, the opening starts (its CSS was held at its first moment)
  function reveal() {
    const el = S.el;
    if (!el) return;
    el.classList.remove('cp-held');
    S.held = false; S.shown = true; S.t0 = Date.now();
    markSeen();
    inert(true);
    measure();
    grain(el);
    el.cpSky = sky(el, S.calm, () => { if (S.el === el && !S.skip) S.t0 = Date.now(); });
    window.document.getElementById('cp-' + S.plat0)?.focus?.({preventScroll:true});
  }
  function inert(on) {
    const app = window.document.getElementById('app');
    if (app) app.inert = on;
    window.document.documentElement?.classList?.toggle('cp-on', on);
  }
  // the name forms in the middle of the window, then moves up to its place over the title: how far, for this window
  function measure() {
    const el = S.el, b = el?.querySelector('.cp-brand'), st = el?.querySelector('.cp-stage');
    if (S.calm || !b || typeof st?.getBoundingClientRect !== 'function') return;
    const y = st.getBoundingClientRect().top + b.offsetTop + b.offsetHeight / 2;
    if (Number.isFinite(y)) setVar(el, '--cp-drop', `${Math.round((window.innerHeight || 0) / 2 - y)}px`);
  }
  // film grain: one small tile of noise made here (no picture file), moved about by CSS while the opening runs
  function grain(el) {
    if (S.calm) return;
    const c = window.document.createElement('canvas'), g = c.getContext?.('2d');
    if (!g || typeof c.toDataURL !== 'function') return;
    c.width = c.height = 128;
    const img = g.createImageData(128, 128);
    for (let i = 0; i < img.data.length; i += 4) { const v = (Math.random() * 255) | 0; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; }
    g.putImageData(img, 0, 0);
    setVar(el.querySelector('.cp-grain'), '--cp-noise', `url(${c.toDataURL('image/png')})`);
  }
  function skipIntro() {
    if (ready() || !S.el) return;
    S.skip = true;
    S.el.classList.add('cp-skip');
    S.el.cpSky?.calm();
  }
  function pick(p) {
    if (!S.open || S.picked || !NAME[p]) return;
    S.picked = p;
    markSeen();
    put(REM, S.el.querySelector('#cp-remember')?.checked ? '1' : '0');
    const h = S.host;
    const go = () => {
      try {
        if (h) { if (plat() !== p) h.pick(p); if (plat() !== p) S.want = p; else put(KEY, p); }   // the same as the left menu's switch; kept as the last choice
        else put(KEY, p);                                                       // the page's script is not there (yet): the choice waits for it
      } catch { put(KEY, p); }
    };
    close(p, false);
    // the burst is on screen first; the page under it draws for the new console two frames later (its drawing takes a moment)
    const raf = window.requestAnimationFrame?.bind(window);
    if (raf && S.el?.cpSky) raf(() => raf(go)); else go();
  }
  // the screen goes: the chosen card's colour bursts out of it, the stars streak once more, the screen dissolves (about 0.5 s;
  // quiet: a short fade, nothing chosen here)
  function close(p, quiet) {
    const el = S.el;
    if (!el || !S.open) return;
    const held = S.held;                               // never shown (still held out of sight): it goes out of sight
    S.open = false; S.held = false;
    inert(false);
    el.setAttribute('aria-hidden', 'true');
    el.inert = true;
    if (p) {
      el.setAttribute('data-picked', p);
      const c = el.querySelector('#cp-' + p), r = c?.getBoundingClientRect?.();
      c?.classList.add('is-picked');
      if (r) { setVar(el, '--cp-bx', `${Math.round(r.left + r.width / 2)}px`); setVar(el, '--cp-by', `${Math.round(r.top + r.height / 2)}px`); }
    }
    el.classList.add(quiet ? 'cp-quiet' : 'cp-out');
    el.cpSky?.leave();
    if (typeof window.setTimeout === 'function') window.setTimeout(() => gone(el), 800);
    if (!held) window.document.getElementById('screen-title')?.focus?.({preventScroll:true});
  }
  function gone(el) {
    if (!el) return;
    try { el.cpSky?.stop(); } catch { /* the sky stops with the element */ }
    if (S.el === el) { S.el = null; if (S.open) { S.open = false; inert(false); } }
    el.remove?.();
  }
  function drop() { const el = S.el; S.open = false; try { inert(false); } catch { /* nothing more to give back */ } try { gone(el); } catch { /* gone already */ } S.el = null; }

  // 2026-12-25 Lite mode ticked here: the whole tool gets it at once, and this screen stands still too
  function onLite(e) {
    if (e.target?.id !== 'cp-lite' || !window.LiteMode || !S.el) return;
    window.LiteMode.set(!!e.target.checked);
    if (window.LiteMode.on()) { skipIntro(); S.calm = true; S.el.classList.add('cp-calm'); S.el.cpSky?.stop?.(); }
  }
  // ---- mouse, keys: during the opening a click or a key skips it; a card that is already there is chosen at once ----
  function onClick(e) {
    if (!S.open) return;
    const c = e.target?.closest?.('.cp-card');
    if (c) {
      const p = c.getAttribute('data-plat');
      if (arrived(p)) pick(p);
      else { e.preventDefault?.(); skipIntro(); }
      return;
    }
    if (!ready() && e.target?.closest?.('.cp-foot')) e.preventDefault?.();   // the tick is not there yet: no tick by a skipping click
    skipIntro();
  }
  function onKey(e) {
    if (!S.open) return;
    const k = String(e.key || '');
    const c = e.target?.closest?.('.cp-card'), on = c?.getAttribute('data-plat') || '';
    const want = k === 'Enter' && on ? on : S.plat0;                    // Enter: this card, or the glowing one; Escape: the glowing one
    if (!ready()) {
      if ((k === 'Enter' || k === 'Escape') && arrived(want)) { e.preventDefault?.(); pick(want); return; }
      skipIntro();
      if (k !== 'Tab') { e.preventDefault?.(); return; }
    }
    if (k === 'Enter' || k === 'Escape') { e.preventDefault?.(); pick(want); return; }
    if (/^Arrow(Left|Right|Up|Down)$/.test(k)) { e.preventDefault?.(); window.document.getElementById('cp-' + (on === 'ps5' ? 'xbox' : on ? 'ps5' : S.plat0))?.focus?.(); return; }
    if (k === 'Tab') {                                   // the keyboard stays in the screen: the two cards and the tick
      const list = [...S.el.querySelectorAll('.cp-card, #cp-remember, #cp-lite')], i = list.indexOf(window.document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault?.(); list.at(-1)?.focus?.(); }
      else if (!e.shiftKey && (i < 0 || i === list.length - 1)) { e.preventDefault?.(); list[0]?.focus?.(); }
    }
  }
  function onMove(e) {
    if (S.calm || !S.el) return;
    const w = window.innerWidth || 1, h = window.innerHeight || 1;
    S.mx = Math.max(-1, Math.min(1, (Number(e.clientX) / w) * 2 - 1)) || 0;
    S.my = Math.max(-1, Math.min(1, (Number(e.clientY) / h) * 2 - 1)) || 0;
    if (!S.pf && window.requestAnimationFrame) S.pf = window.requestAnimationFrame(() => { S.pf = 0; setVar(S.el, '--cp-mx', S.mx.toFixed(3)); setVar(S.el, '--cp-my', S.my.toFixed(3)); });
  }
  const hot = () => S.el?.setAttribute('data-hot', S.hover || S.focus || '');
  function onOver(e) { S.hover = e.type === 'pointerleave' ? '' : e.target?.closest?.('.cp-card')?.getAttribute('data-plat') || ''; hot(); }
  function onFocus(e) { S.focus = e.target?.closest?.('.cp-card')?.getAttribute('data-plat') || ''; hot(); }

  // ---- the sky: one canvas for the stars and the name's particles ----
  // Stars sit in a tunnel around the point of light (near ones big and fast, far ones small), a layer of still dust far away.
  // Speed (depth per second): still, the flight forward (eases in, peaks at 0.95 s, eases out by 1.65 s), then a slow drift;
  // once more when the screen goes. Particles: the name's letters drawn once on a small canvas, a capped number of points
  // read from it; each leaves the point of light on a curve into its letter and fades as the real letters come in.
  // Additive light, alpha in 21 steps per tint (no colour string per star), pixel ratio capped, paused while hidden.
  function sky(host, still, begin) {
    const cv = host.querySelector('canvas.cp-stars'), ctx = cv?.getContext?.('2d');
    const raf = window.requestAnimationFrame?.bind(window), caf = window.cancelAnimationFrame?.bind(window);
    if (!ctx || !raf) return null;
    const TINT = ['255,255,255', '255,214,236', '200,236,255', '255,226,180', '206,190,255', '255,46,136', '255,122,69', '255,180,94', '140,210,255'];
    const FILL = TINT.map(c => Array.from({length:21}, (_, i) => `rgba(${c},${(i / 20).toFixed(2)})`));
    const clock = () => window.performance?.now?.() ?? Date.now();
    const inCubic = x => x * x * x, outCubic = x => 1 - Math.pow(1 - x, 3);
    const at = (q, u) => { const e = outCubic(Math.max(0, Math.min(1, u))), i = 1 - e; return [i * i * q.sx + 2 * i * e * q.mx + e * e * q.tx, i * i * q.sy + 2 * i * e * q.my + e * e * q.ty]; };
    let w = 1, h = 1, list = [], dust = [], parts = [], id = 0, last = 0, t0 = clock(), out = 0, px = 0, py = 0, alive = true, skipped = false, started = false;
    const one = far => { const a = Math.random() * 6.283, r = 0.14 + Math.pow(Math.random(), 0.7) * 0.95;
      return {x:Math.cos(a) * r, y:Math.sin(a) * r, z:far ? 0.9 + Math.random() * 0.1 : 0.05 + Math.random() * 0.95, k:(Math.random() * 5) | 0, tw:Math.random() * 6.283, ts:0.6 + Math.random() * 1.8}; };
    function size() {
      w = Math.max(1, window.innerWidth || 1); h = Math.max(1, window.innerHeight || 1);
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5, Math.sqrt(3.5e6 / (w * h)));
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.round(Math.min(MAX_STARS, Math.max(220, w * h / 2600)));
      while (list.length < n) list.push(one(false));
      list.length = n;
      dust = Array.from({length:Math.round(Math.min(220, w * h / 7000))}, () => ({x:Math.random(), y:Math.random(), s:0.5 + Math.random() * 0.9, a:0.25 + Math.random() * 0.45, k:(Math.random() * 5) | 0, tw:Math.random() * 6.283, ts:0.4 + Math.random() * 1.2}));
    }
    const speed = s => {
      if (still) return 0;
      let v = s < 0.4 ? 0.012 : s < 0.95 ? 0.012 + 2.5 * inCubic((s - 0.4) / 0.55) : s < 1.65 ? 0.024 + 2.5 * (1 - outCubic((s - 0.95) / 0.7)) : 0.024;
      if (out) v += Math.min(1, (clock() - out) / 200) * 2.2;
      return v;
    };
    // the name's letters as points (where it forms: the middle of the window, a little bigger, as the CSS has it then)
    function letters() {
      const wm = host.querySelector('.cp-wm'), a = wm?.querySelector('.wm-a'), b = wm?.querySelector('.wm-xo');
      const ra = a?.getBoundingClientRect?.(), rb = b?.getBoundingClientRect?.();
      if (!ra || !rb || !ra.width || typeof window.getComputedStyle !== 'function') return;
      const cs = window.getComputedStyle(wm), scale = ra.height / Math.max(1, a.offsetHeight || ra.height), px2 = (parseFloat(cs.fontSize) || 50) * scale;
      const left = Math.floor(ra.left) - 4, top = Math.floor(Math.min(ra.top, rb.top)) - 4, W = Math.ceil(rb.right - left) + 8, H = Math.ceil(Math.max(ra.bottom, rb.bottom) - top) + 8;
      const c = window.document.createElement('canvas'), g = c.getContext?.('2d');
      if (!g || W < 8 || H < 8 || W * H > 1.2e6) return;
      c.width = W; c.height = H;
      g.font = `${cs.fontWeight} ${px2}px ${cs.fontFamily}`; g.textBaseline = 'middle'; g.fillStyle = '#fff';
      g.fillText('Astra', ra.left - left, (ra.top + ra.bottom) / 2 - top);
      g.fillText('XO', rb.left - left + 1 * scale, (rb.top + rb.bottom) / 2 - top);
      const data = g.getImageData(0, 0, W, H).data, pts = [], step = 2;
      for (let y = 0; y < H; y += step) for (let x = 0; x < W; x += step) if (data[(y * W + x) * 4 + 3] > 140) pts.push([x + left, y + top]);
      for (let i = pts.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0; [pts[i], pts[j]] = [pts[j], pts[i]]; }
      const cx = w / 2, cy = h / 2, xo = rb.left;
      parts = pts.slice(0, MAX_PARTS).map(([tx, ty]) => {    // out of the point of light, on a curve that bends into place
        const sx = cx + (Math.random() - 0.5) * 16, sy = cy + (Math.random() - 0.5) * 10;
        const mx = sx + (tx - sx) * 0.6 + (Math.random() - 0.5) * 180, my = sy + (ty - sy) * 0.6 + (Math.random() - 0.5) * 140;
        const k = tx < xo ? (Math.random() < 0.7 ? 0 : 1) : 5 + Math.min(2, Math.floor(((tx - xo) / Math.max(1, rb.width)) * 3));
        return {sx, sy, mx, my, tx, ty, d:Math.random() * 250, dur:420 + Math.random() * 180, k};
      });
    }
    function draw(dt) {
      const ms = clock() - t0, s = ms / 1000, v = speed(s), far = Math.max(w, h) * 0.5, trail = Math.min(0.55, v * 0.055);
      px += (S.mx - px) * 0.06; py += (S.my - py) * 0.06;
      const cx = w / 2 - px * 22, cy = h / 2 - py * 14;
      ctx.globalCompositeOperation = 'source-over';
      ctx.clearRect(0, 0, w, h);
      ctx.globalCompositeOperation = 'lighter';
      for (const d of dust) {                      // far away: barely moves, twinkles
        const a = d.a * (0.65 + 0.35 * Math.sin(s * d.ts + d.tw)) * Math.min(1, s / 0.5 + (skipped ? 1 : 0));
        ctx.fillStyle = FILL[d.k][Math.round(Math.min(1, a) * 20)];
        ctx.fillRect(d.x * w - px * 5, d.y * h - py * 4, d.s, d.s);
      }
      ctx.lineCap = 'round';
      for (const p of list) {                      // the tunnel: near stars stream past as long streaks
        p.z -= v * dt;
        if (p.z <= 0.04) Object.assign(p, one(true));
        const sx = cx + p.x / p.z * far, sy = cy + p.y / p.z * far;
        if (sx < -60 || sx > w + 60 || sy < -60 || sy > h + 60) { Object.assign(p, one(true)); continue; }
        const near = 1 - p.z, tw = v < 0.08 ? 0.7 + 0.3 * Math.sin(s * p.ts + p.tw) : 1;
        const a = Math.min(1, 0.12 + near * 1.2) * Math.min(1, near / 0.12) * tw * Math.min(1, s / 0.35 + (skipped ? 1 : 0)), r = 0.5 + near * near * 2.6;
        const style = FILL[p.k][Math.round(Math.min(1, a) * 20)], tz = p.z + trail, ox = cx + p.x / tz * far, oy = cy + p.y / tz * far;
        if (Math.abs(sx - ox) + Math.abs(sy - oy) > 1.6) { ctx.strokeStyle = style; ctx.lineWidth = r; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(sx, sy); ctx.stroke(); }
        else { ctx.fillStyle = style; ctx.fillRect(sx - r / 2, sy - r / 2, r, r); }
      }
      if (parts.length && !skipped && ms < FADED + 50) {   // the name's particles
        const fade = ms < FORMED ? 1 : Math.max(0, 1 - (ms - FORMED) / (FADED - FORMED));
        ctx.lineWidth = 1.4;
        for (const q of parts) {
          const u = Math.max(0, Math.min(1, (ms - FORM - q.d) / q.dur));
          if (u <= 0) continue;
          const [x, y] = at(q, u), a = Math.min(1, u * 4) * fade * (u < 1 ? 1 : 0.75 + 0.25 * Math.sin(ms / 70 + q.d));
          const style = FILL[q.k][Math.round(Math.min(1, a) * 20)];
          if (u < 1) { const [ox, oy] = at(q, u - 0.06); ctx.strokeStyle = style; ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(x, y); ctx.stroke(); }   // a short streak while it flies
          ctx.fillStyle = style; ctx.fillRect(x - 1, y - 1, 2, 2);
        }
        if (fade <= 0) parts = [];
      }
      ctx.globalCompositeOperation = 'source-over';
    }
    function frame() {
      id = 0;
      if (!alive) return;
      const now = clock(), dt = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
      last = now;
      if (!started) { started = true; if (!skipped) { t0 = now; begin?.(); } }   // the first frame: the CSS timeline starts now (the page's script may have held it)
      try { draw(dt); } catch { alive = false; return; }
      id = raf(frame);
    }
    const run = () => { if (alive && !id && !window.document.hidden) { last = 0; id = raf(frame); } };
    const vis = () => { if (window.document.hidden) { if (id) caf?.(id); id = 0; } else if (!still) run(); };
    const resize = () => { size(); if (still) draw(0); };
    size();
    if (!still) { try { letters(); } catch { parts = []; } }
    if (still) { skipped = true; draw(0); } else run();
    window.document.addEventListener?.('visibilitychange', vis);
    window.addEventListener?.('resize', resize, {passive:true});
    return {
      calm() { skipped = true; parts = []; t0 = Math.min(t0, clock() - 1700); },
      leave() { if (!still) out = clock(); },
      stop() { alive = false; if (id) caf?.(id); id = 0; window.document.removeEventListener?.('visibilitychange', vis); window.removeEventListener?.('resize', resize); }
    };
  }

  // ---- the left menu: "Show the start screen" under the PS5 / Xbox switch (where that switch is) ----
  function link(h) {
    if (!window.XboxFlow?.can?.(h.state(), h.phone) || !copy().en?.cpAgain) return '';
    const off = h.running() || h.pending();
    return `<button type="button" class="cp-again" id="cp-again" data-action="cpAgain" ${off ? 'disabled' : ''}>${h.icon ? h.icon('sparkle') : ''}<span>${h.esc(h.t('cpAgain'))}</span></button>`;
  }
  function action(a, el, h) {
    if (a !== 'cpAgain') return false;
    S.host = h;
    if (S.open || h.running() || h.pending()) return true;
    put(REM, '0');
    S.decided = true;
    mount();
    return true;
  }
  const state = () => ({open:S.open, shown:S.shown, ready:S.open && ready(), skip:S.skip, calm:S.calm, plat:S.plat0, picked:S.picked, remember:get(REM) === '1', lang:S.lang, intro:INTRO, cardAt:{...CARD_AT}});
  window.ConsolePick = Object.freeze({early, follow, link, action, state});
  if (early()) mount(true);
})();
