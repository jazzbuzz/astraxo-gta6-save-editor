'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
//
// 2026-12-23 Custom Build, the NPC Editor (Trial): the frame of its windows (NPCs, Outfits, Tattoos, Wild ideas, Compare IDs ...). One window at a
// time, over the whole page (#nlw-root, ui/app.js draws it beside the share window); what is in it comes from the file that adds it:
//   NpcWindows.add(name, {title(A, h, n, arg) -> words, body(A, h, n, arg) -> html, head(A, h, n, arg) -> html beside the title, foot(...) -> html low in
//     the window, action(action, el, h, arg) -> true when it was its own, input(el, h, arg) -> true, key(event, h, arg) -> true, opened(h, arg), closed(h),
//     after(root, h, arg), wide: true (as wide as the page), side: true (a sheet on the right, the figure stays in sight), focus: '#css' (first field)})
//   NpcWindows.open(h, name, arg), close(h), isOpen(name?), arg(), set(arg), redraw(h)
//   NpcWindows.ui: the small parts all of them share (who, search, chips, grid, more, note, empty, busy), so they look alike
// A is LookBuilder.api (ui/look-builder.js), h the page's host, n the character shown (0 Lucia, 1 Jason). Things are put on only through A.take.
(() => {
  const S = {name:'', arg:null, from:'', focus:false, h:null, tops:new Map(), was:false}, W = new Map();
  const api = () => window.LookBuilder?.api || null, side = () => api()?.S?.n === 1 ? 1 : 0;
  const add = (name, page) => { W.set(name, page); return page; };
  const isOpen = name => !!S.name && (!name || S.name === name), page = () => W.get(S.name) || null;
  const active = () => typeof document !== 'undefined' ? document.activeElement : null;
  function redraw(h) { const H = h || S.h; if (H && !H.paint?.()) H.render?.(); }
  function open(h, name, arg = null) {
    const P = W.get(name); if (!P || !h) return false;
    if (!S.name) S.from = active()?.id || '';
    if (S.name && S.name !== name) page()?.closed?.(h);
    S.h = h; S.name = name; S.arg = arg; S.focus = true; S.turn = (S.turn || 0) + 1;      // (turn: 2026-12-24 which opening: a press that ends late never shuts a later one)
    P.opened?.(h, arg);
    if (h.find && !h.find('#lkb-app') && h.open) h.open(); else redraw(h);
    return true;
  }
  function close(h) {
    if (!S.name) return false;
    const P = page(), H = h || S.h, from = S.from; S.name = ''; S.arg = null; S.from = ''; P?.closed?.(H); redraw(H);
    if (from && typeof document !== 'undefined') document.getElementById(from)?.focus?.({preventScroll:true});
    return true;
  }
  const set = arg => { S.arg = arg; };
  function html(h) {
    const P = page(), A = api(); if (!P || !A) return '';
    S.h = h; const n = side(), e = h.esc, a = S.arg;
    return A.run(h, ()=>`<div class="nlw${P.wide ? ' wide' : ''}${P.side ? ' side' : ''}" data-win="${e(S.name)}" data-who="${A.WHO_KEY[n]}"><div class="nlw-scrim" data-action="nlwClose"></div><section class="nlw-box" id="nlw" role="dialog" aria-modal="true" aria-labelledby="nlw-h" tabindex="-1">`
      + `<header class="nlw-head"><h3 id="nlw-h">${e(P.title(A, h, n, a))}</h3>${P.head?.(A, h, n, a) || ''}<button type="button" class="nlw-x" id="nlw-x" data-action="nlwClose" aria-label="${e(h.t('close'))}">${h.icon('x')}</button></header>`
      + `<div class="nlw-body" id="nlw-body">${P.body(A, h, n, a)}</div>${P.foot ? `<footer class="nlw-foot">${P.foot(A, h, n, a) || ''}</footer>` : ''}</section></div>`);
  }
  function action(name, el, h) {
    S.h = h;
    if (name === 'nlwClose') return close(h);
    if (name === 'nlwOpen') return open(h, el.dataset.win, el.dataset.arg ?? null);
    if (name === 'nlwWho') { const k = Number(el.dataset.who); if ((k === 0 || k === 1) && k !== side()) api()?.action?.('lkbWho', {dataset:{who:String(k)}}, h); else redraw(h); return true; }
    const P = page(); if (P?.action?.(name, el, h, S.arg)) return true;
    for (const X of W.values()) if (X !== P && X.any?.(name, el, h)) return true;      // (a button of a window that also stands on the page)
    return false;
  }
  const input = (el, h) => { S.h = h; return !!page()?.input?.(el, h, S.arg); };
  function key(ev, h) {
    if (!S.name) return false;
    if (page()?.key?.(ev, h || S.h, S.arg)) return true;
    if (ev.key === 'Escape' && !ev.defaultPrevented) { ev.preventDefault?.(); close(h || S.h); return true; }
    return false;
  }
  // after each drawing: the keyboard is in the window, the list stands where it stood, the page under it takes no click
  function after(root, h) {
    if (typeof document === 'undefined') return;
    const box = document.getElementById('nlw'), pc = document.getElementById('page-content');
    if (window.PageBehind) { if (box || S.was) window.PageBehind.set(!!box); }                  // 2026-12-27 SMOOTH (ui/smooth.js behind)
    else if (pc && 'inert' in pc) { if (box) pc.inert = true; else if (S.was) pc.inert = false; }
    S.was = !!box; keys();
    if (!box) return;
    if (S.focus) { S.focus = false; (box.querySelector(page()?.focus || 'input[type="search"]') || box).focus?.({preventScroll:true}); }
    else if (!box.contains(active())) box.focus?.({preventScroll:true});
    page()?.after?.(box, h, S.arg);
  }
  let keyed = false;
  function keys() {
    if (keyed || !document.addEventListener) return; keyed = true;
    document.addEventListener('keydown', ev=>{
      if (!S.name || !S.h || document.getElementById('ask-box')) return;
      if (ev.key === 'Tab') {      // the keyboard stays in the window
        const box = document.getElementById('nlw'); if (!box) return;
        const L = [...box.querySelectorAll('button,input,select,textarea,a[href],[tabindex="0"]')].filter(x=>!x.disabled && x.offsetParent !== null); if (!L.length) return;
        const i = L.indexOf(document.activeElement); if (ev.shiftKey ? i <= 0 : i === L.length - 1) { ev.preventDefault(); L[ev.shiftKey ? L.length - 1 : 0].focus(); }
        return;
      }
      if (key(ev, S.h)) ev.stopPropagation?.();
    }, true);
  }

  // ---- the parts the windows share
  const num = (h, v) => { try { return Number(v).toLocaleString(window.UI_LANGUAGES?.[h.lang?.()]?.locale || 'en'); } catch { return String(v); } };
  const ui = {
    num,
    who:(h, n, act = 'nlwWho') => `<div class="nlw-segs" role="group" aria-label="${h.esc(h.t('csWho'))}">${[0, 1].map(k=>`<button type="button" class="nlw-seg${k === n ? ' on' : ''}" id="nlw-who-${k}" data-action="${act}" data-who="${k}" aria-pressed="${k === n}">${h.face(k)}<span>${h.esc(h.t(k ? 'nlMale' : 'nlFemale'))}</span></button>`).join('')}</div>`,
    search:(h, id, value, words) => `<label class="nlw-find">${h.icon('search')}<input type="search" id="${id}" value="${h.esc(value || '')}" placeholder="${h.esc(words)}" aria-label="${h.esc(words)}" autocomplete="off" spellcheck="false" maxlength="200"></label>`,
    // list: [{id, name, n?, on}]
    chips:(h, list, act, label = '') => `<div class="nlw-chips" role="group"${label ? ` aria-label="${h.esc(label)}"` : ''}>${list.map(c=>`<button type="button" class="nlw-chip${c.on ? ' on' : ''}" id="${act}-${h.esc(String(c.id).replace(/[^\w-]+/g, '_'))}" data-action="${act}" data-id="${h.esc(c.id)}" aria-pressed="${!!c.on}"><span>${h.esc(c.name)}</span>${c.n == null ? '' : `<small>${num(h, c.n)}</small>`}</button>`).join('')}</div>`,
    grid:(cards, cls = '') => `<div class="nlw-grid${cls ? ' ' + cls : ''}">${cards.join('')}</div>`,
    more:(h, act, shown, total) => shown < total ? `<div class="nlw-more"><button type="button" class="nlw-btn" id="${act}" data-action="${act}">${h.esc(h.t('nlMore'))}</button><small>${h.esc(h.tv('nlOf', {n:num(h, shown), all:num(h, total)}))}</small></div>` : '',
    note:(h, words, cls = '') => words ? `<p class="nlw-note${cls ? ' ' + cls : ''}">${h.esc(words)}</p>` : '',
    empty:(h, words) => `<p class="nlw-empty">${h.esc(words)}</p>`,
    busy:h => `<p class="nlw-busy" role="status"><span class="nlw-spin" aria-hidden="true"></span>${h.esc(h.t('nlBusy'))}</p>`,
    unproven:h => `<span class="nl-unproven" title="${h.esc(h.t('nlUnprovenTip'))}">${h.esc(h.t('nlUnproven'))}</span>`,
  };
  window.NpcWindows = Object.freeze({add, open, close, isOpen, arg:()=>S.arg, set, redraw, html, action, input, key, after, ui, _state:S, _pages:W});
})();
