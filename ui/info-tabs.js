'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-23 INFO TABS (the owner: "why I have to get all these texts ... and then I will see the characters ... Why don't you make them
// like very like in a small tabs? We can click them, they will show"). What a page has to explain stands in one row of small tabs, all of
// them closed: a press opens that text under the row, the next press or another tab closes it. One part for every page:
//   InfoTabs.html(id, [{k, icon, title, body, hot}], {label}) -> html ('' when there is nothing to show)
//     id     the row's own name on the page (letters, digits, -); k: the tab's own name in it
//     icon   the page's own icon(...) html; title: one or two words, plain text; body: html, made safe by the page
//     hot    something needs this text now: its tab opens by itself (once: closed by hand it stays closed) and has a dot
//     label  what the row is, for a screen reader (plain text)
//   InfoTabs.open(id, k), InfoTabs.shut(id), InfoTabs.now(id) -> the open tab's k, or ''
// No page has to handle a press (the one listener is here); what is open stays open when the page draws itself again. Style: ui/info-tabs.css
(() => {
  const ROWS = new Map();                                                          // id -> {k: the open tab ('': none), hot: the hot ones that opened already}
  const row = id => { if (!ROWS.has(id)) ROWS.set(id, {k: '', hot: new Set()}); return ROWS.get(id); };
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);
  function html(id, list, {label = ''} = {}) {
    const tabs = (list || []).filter(t => t && t.k && t.title && t.body);
    if (!tabs.length) return '';
    const s = row(id), hot = tabs.filter(t => t.hot).map(t => t.k), now = hot.find(k => !s.hot.has(k));
    s.hot = new Set(hot);                                                          // (one that needs nothing any more may open by itself again later)
    if (now) s.k = now;
    if (!tabs.some(t => t.k === s.k)) s.k = '';
    const at = 'it-' + esc(id);
    return `<div class="it" id="${at}" data-it="${esc(id)}"><div class="it-row"${label ? ` role="group" aria-label="${esc(label)}"` : ''}>`
      + tabs.map(t => `<button type="button" class="it-tab${t.k === s.k ? ' on' : ''}${t.hot ? ' hot' : ''}" id="${at}-${esc(t.k)}" data-info-tab="${esc(t.k)}" aria-expanded="${t.k === s.k}" aria-controls="${at}-${esc(t.k)}-p">${t.icon || ''}<span>${esc(t.title)}</span></button>`).join('') + '</div>'
      + tabs.map(t => `<div class="it-body" id="${at}-${esc(t.k)}-p" role="region" aria-labelledby="${at}-${esc(t.k)}"${t.k === s.k ? '' : ' hidden'}>${t.body}</div>`).join('') + '</div>';
  }
  function set(id, k) {                                                            // on the page at once, without drawing it again
    row(id).k = k;
    for (const box of document.querySelectorAll('[data-it]')) {
      if (box.dataset.it !== id) continue;
      for (const b of box.querySelectorAll('[data-info-tab]')) {
        const on = b.dataset.infoTab === k, body = document.getElementById(b.getAttribute('aria-controls'));
        b.classList.toggle('on', on); b.setAttribute('aria-expanded', String(on));
        if (body) body.hidden = !on;
      }
    }
  }
  function press(e) {
    const b = e.target?.closest?.('[data-info-tab]'), box = b?.closest('[data-it]');
    if (box) { const id = box.dataset.it, k = b.dataset.infoTab; set(id, row(id).k === k ? '' : k); }
  }
  function key(e) {                                                                // Esc in the row or its text closes it (and nothing behind it)
    const box = e.key === 'Escape' && !e.defaultPrevented ? e.target?.closest?.('[data-it]') : null, id = box?.dataset.it, k = id && row(id).k;
    if (!k) return;
    e.preventDefault(); e.stopPropagation(); set(id, '');
    document.getElementById('it-' + id + '-' + k)?.focus?.();
  }
  if (typeof document !== 'undefined' && document.addEventListener) { document.addEventListener('click', press); document.addEventListener('keydown', key, true); }
  window.InfoTabs = Object.freeze({html, open: (id, k) => set(id, String(k || '')), shut: id => set(id, ''), now: id => ROWS.get(id)?.k || ''});
})();
