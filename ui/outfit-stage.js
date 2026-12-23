// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-10 Outfit studio (Trial): the piece board. The chosen pieces' pictures by body place, in two columns around a
// centre the page fills (opts.center: the real 3D body's card there; the owner, 2026-12-10: "i want real lucia and jason
// body", so no drawn body any more). It is its own part with a small interface:
//
//   const st = OutfitStage.create({pic, esc, label, center, art})   pic(stem, piece) -> picture markup (the page's picBox), esc,
//                                 label(place), center(who, n) -> the centre column's markup (n: pieces in the look),
//                                 art(place) -> an icon for a piece without a picture and for an empty place (optional)
//   st.mount(el)                  draw into a DOM element (and redraw it on every change); st.dispose() lets it go
//   st.setLook(who, pieces)       who 'lucia' | 'jason'; pieces [{item, code, slot, place?, name?, pic?}]
//   st.setFocus(place)            soft highlight on the body place being edited ('' for none)
//   st.on(type, fn)               'loading' | 'ready' | 'failed' (this stage is ready at once: it draws no files)
//   st.html()                     the same drawing as markup, for the page's own string render (the page redraws often)
//
// Places: head, face, top, under, hands, legs, feet, extras (engine/outfit_studio.py PLACES); a piece without one goes to
// extras. Nothing here reads or writes a save.
(() => {
  const PLACES = ['head', 'face', 'top', 'under', 'hands', 'legs', 'feet', 'extras'];
  const LEFT = ['head', 'face', 'top', 'hands'], RIGHT = ['under', 'legs', 'feet', 'extras'];
  const NAMES = {head:'Head', face:'Face & neck', top:'Top', under:'Underwear', hands:'Hands & wrists', legs:'Legs', feet:'Feet', extras:'Extras'};
  const plain = s => String(s ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);

  function create(opts = {}) {
    const esc = opts.esc || plain, pic = opts.pic || (() => ''), label = opts.label || (p => NAMES[p] || p), center = opts.center || (() => ''), art = opts.art || (() => '');
    let who = 'lucia', pieces = [], focus = '', el = null, seen = new Set(), fresh = new Set();
    const handlers = {loading:[], ready:[], failed:[]};
    const emit = (type, x) => { for (const fn of handlers[type] || []) try { fn(x); } catch { /* a listener's own problem */ } };
    const placeOf = p => PLACES.includes(p?.place) ? p.place : 'extras';
    function call(p) {
      const list = pieces.filter(x=>placeOf(x) === p), on = focus === p;
      const thumbs = list.slice(0, 4).map(x=>`<span class="ost-thumb${fresh.has(x.item) ? ' ost-in' : ''}" title="${esc(x.name || x.item)}">${x.pic || x.shown ? pic(x.pic, x) : `<span class="ost-noimg" aria-hidden="true">${art(p) || esc((x.name || '?').trim().charAt(0).toUpperCase())}</span>`}</span>`).join('');
      const more = list.length > 4 ? `<span class="ost-more">+${list.length - 4}</span>` : '';
      const names = list.map(x=>x.name || x.item).join(', ');
      return `<div class="ost-call ost-at-${p}${on ? ' on' : ''}${list.length ? ' has' : ''}"><button type="button" class="ost-call-h" data-action="ostPlace" data-place="${p}" aria-pressed="${on}"><b>${esc(label(p))}</b><small>${list.length > 1 ? list.length : ''}</small></button>`
        + `<div class="ost-call-pics${list.length > 1 ? ' many' : ''}"${names ? ` title="${esc(names)}"` : ''}>${thumbs}${more}${list.length ? '' : `<span class="ost-empty-slot" aria-hidden="true">${art(p)}</span>`}</div></div>`;
    }
    const api = {
      kind: 'flat',
      places: PLACES.slice(),
      mount(target) { el = target || null; if (el) { el.innerHTML = api.html(); emit('ready', {kind:'flat'}); } return api; },
      dispose() { el = null; for (const k of Object.keys(handlers)) handlers[k] = []; },
      on(type, fn) { if (handlers[type] && typeof fn === 'function') handlers[type].push(fn); return api; },
      setLook(w, list) {
        who = w === 'jason' ? 'jason' : 'lucia';
        pieces = Array.isArray(list) ? list.filter(x=>x && typeof x.item === 'string') : [];
        const ids = new Set(pieces.map(x=>x.item));
        fresh = new Set([...ids].filter(id=>!seen.has(id)));   // pieces new since the last look: they fade in
        seen = ids;
        if (el) el.innerHTML = api.html();
        return api;
      },
      setFocus(p) { focus = PLACES.includes(p) ? p : ''; if (el) el.innerHTML = api.html(); return api; },
      html() {
        const out = `<div class="ost-stage ${who === 'jason' ? 'who-j' : 'who-l'}${focus ? ' focus-' + focus : ''}">`
          + `<div class="ost-col ost-left">${LEFT.map(call).join('')}</div>`
          + `<div class="ost-fig">${center(who, pieces.length)}<span class="ost-fig-n">${pieces.length ? esc(String(pieces.length)) : ''}</span></div>`
          + `<div class="ost-col ost-right">${RIGHT.map(call).join('')}</div></div>`;
        fresh = new Set();   // the fade plays once
        return out;
      },
    };
    return api;
  }
  window.OutfitStage = Object.freeze({create, PLACES:PLACES.slice(), NAMES:{...NAMES}});
})();
