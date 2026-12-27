// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-11 The pop-out card (the owner: "when i click it will show full image, doesnt drag me up ... should show me on the
// spot! ... some nice card pop out i can see full and we can close it with x"). One card for the whole page: it grows out of
// the place that was clicked, the page behind it stays where it is, and the X, Escape or a click beside it closes it.
// The arrows (and the arrow keys) go to the next one. Outfits (ui/outfits.js) and Community cars (ui/community.js) fill it.
//
// A filler is {pop(h) -> null or {id, label, cls, pic, body, prev, next}, go(id, h), closed(h)}: pic and body are HTML that
// is escaped already, prev and next are ids or ''. app.js draws html(h) outside the scrolling page and hands in its host.
(() => {
  const P = {by:null, x:0, y:0, back:'', bye:0};
  const SHUT = '<div class="pop-layer" hidden></div>';
  const calm = () => !!window.LiteMode?.on?.() || typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion:reduce)').matches;

  function html(h) {
    const c = P.by ? P.by.pop(h) : null;
    if (!c) { P.by = null; return SHUT; }
    const nav = (id, dir) => id ? `<button type="button" class="pop-nav ${dir}" data-action="popGo" data-id="${h.esc(id)}" aria-label="${h.esc(h.t(dir === 'prev' ? 'popPrev' : 'popNext'))}">${h.icon('chevron')}</button>` : '';
    // the inner part carries the id of what it shows: another outfit is a new element, so it fades in
    return `<div class="pop-layer on${P.bye ? ' bye' : ''}" style="--px:${P.x}px;--py:${P.y}px"><div class="pop-wrap" data-action="popClose">`
      + `<section class="pop-card ${c.cls || ''}" id="pop-card" data-action="popStay" role="dialog" aria-modal="true" aria-label="${h.esc(c.label)}" tabindex="-1">`
      + `<button type="button" class="pop-x" data-action="popClose" aria-label="${h.esc(h.t('popClose'))}">${h.icon('x')}</button>`
      + `<div class="pop-in${c.pic ? '' : ' nopic'}" id="pop-in-${h.esc(String(c.id).replace(/[^a-z0-9_-]/gi, ''))}">${c.pic ? `<div class="pop-pic">${c.pic}</div>` : ''}<div class="pop-body" id="pop-body">${c.body}</div></div>`
      + `</section>${nav(c.prev, 'prev')}${nav(c.next, 'next')}</div></div>`;
  }
  const draw = h => { h.paint('pop-root', html(h)); hold(!!P.by); stay(); };
  // the button that was pressed can be gone or off after that: the keyboard stays in the card (Escape, the arrows)
  function stay() {
    const c = P.by && !P.bye ? document.getElementById('pop-card') : null, a = document.activeElement;
    if (c && (!a || a === document.body || a.disabled)) c.focus?.({preventScroll:true});
  }
  // el: what was clicked (the card grows out of it and the keyboard goes back to it); none: out of the middle
  function open(by, h, el = null) {
    const r = el?.closest?.('.bx-card')?.getBoundingClientRect?.() || el?.getBoundingClientRect?.();
    P.back = el ? el.id || '' : P.by ? P.back : '';   // a card that follows another (a code was read): back to what opened the first one
    P.by = by; P.bye = 0;
    P.x = r ? Math.round(r.left + r.width / 2) : Math.round((window.innerWidth || 0) / 2); P.y = r ? Math.round(r.top + r.height / 2) : Math.round((window.innerHeight || 0) / 2);
    draw(h);
    document.getElementById('pop-card')?.focus?.({preventScroll:true});
  }
  function shut(h) {
    const by = P.by; P.by = null; P.bye = 0;
    draw(h);
    by?.closed?.(h);
    if (P.back) document.getElementById(P.back)?.focus?.({preventScroll:true});
  }
  function close(h) {
    if (!P.by || P.bye) return;
    const layer = h.find('.pop-layer');
    if (!h.moves || calm() || !layer?.classList) { shut(h); return; }
    const run = P.bye = Date.now() || 1;
    layer.classList.add('bye');
    setTimeout(()=>{ if (P.bye === run) shut(h); }, 170);   // the way out is short; a card opened meanwhile stays
  }
  // the page behind takes no clicks and no Tab while a card is open (its place on the screen stays). The power dialog and a
  // car's code window (ui/share.js, 2026-12-12: it can stand over this card) keep the page asleep as app.js drew it
  function hold(on) { const c = document.getElementById('page-content'); if (c && 'inert' in c && !document.getElementById('power-dialog') && !document.getElementById('shc-dlg')) { if (window.PageBehind) window.PageBehind.set(on); else c.inert = on; } document.documentElement.classList?.toggle('pop-on', on); }
  const after = () => hold(!!P.by);   // a whole redraw takes the mark off again
  function action(name, el, h) {
    if (name === 'popStay') return true;
    if (name === 'popClose') { close(h); return true; }
    if (name === 'popGo') { P.by?.go?.(String(el.dataset.id || ''), h); draw(h); document.getElementById('pop-card')?.focus?.({preventScroll:true}); return true; }
    return false;
  }
  function key(event, h) {
    if (!P.by || P.bye) return false;
    if (event.key === 'Escape') { event.preventDefault?.(); close(h); return true; }
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target?.tagName || '');
    if (!typing && (event.key === 'ArrowLeft' || event.key === 'ArrowRight')) {
      const b = h.find(event.key === 'ArrowLeft' ? '.pop-nav.prev' : '.pop-nav.next');
      if (b) { event.preventDefault?.(); action('popGo', b, h); }
      return true;
    }
    return false;
  }
  const reset = () => { P.by = null; P.bye = 0; P.back = ''; };
  window.PopCard = Object.freeze({html, draw, open, close, action, key, after, reset, by:()=>P.by});
})();
