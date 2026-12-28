// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-27 SMOOTH (the owner: "buttery smooth ... Things open very fast ... regardless of how many things there are in it"). Three helpers of the page, with their timers:
//   window.Smooth.drawer(render)   -> {soon(part), rest()}: what arrives from the engine is drawn together. Custom Build asks for eleven lists when it opens, and the whole page was
//        drawn again for each of them: 26 drawings in a second and a half, while the user clicks on. Now the first is drawn at the next picture, and what comes within the next moment
//        in one go (twice as long as a drawing takes here: a slow PC is not kept busy). part: draws only its own part of the page and says whether it could; without one the whole page
//   window.Smooth.reader({on, stamp, plan, after}) -> {soon(), take(action, body)}: the lists behind the pages are read ahead, one by one, while the user does nothing for a moment, so a page
//        that is opened for the first time has them at once. An answer read ahead is given out once, and only for the stamp (the save, its rows, the policy, the task) it was read for;
//        everything else goes to the engine as before. after(calm, pictures): once, when all lists were read (Custom Build is made ready beside the page)
//   window.Smooth.behind() -> {set(on), sync()}: the page behind an open window takes no click and no Tab (window.PageBehind)
//   window.Smooth.typing(): a letter typed into a search field stands there at once, and the list follows right after it
(() => {
  const now = () => performance.now();
  function drawer(render) {
    let t = 0, all = false, free = 0; const parts = new Set(), rest = () => { if (t) clearTimeout(t); t = 0; all = false; parts.clear(); };
    const go = () => { const whole = all, P = [...parts]; rest(); const t0 = now(); if (whole || P.map(f=>f()).includes(false)) render(); const t1 = now(); free = t1 + Math.min(400, Math.max(30, 2 * (t1 - t0))); };
    return {rest, soon(part = null) { if (part) parts.add(part); else all = true; if (!t) t = setTimeout(go, Math.max(16, free - now())); }};
  }

  // the pictures a page opens with, from its text: read into the browser's own store, four at a time (only the editor's own, pic/...)
  async function pictures(html, calm, most = 72) {
    const L = [...new Set([...String(html).matchAll(/(?:href|src)="(pic\/[\w./-]+)"/g)].map(m=>m[1]))].slice(0, most);
    for (let i = 0; i < L.length; i += 4) { await calm(); await Promise.all(L.slice(i, i + 4).map(u=>new Promise(ok=>{ const im = new Image(); im.onload = im.onerror = ()=>ok(); im.src = u; }))); }
    return L.length;
  }

  // the lists of the pages (they only read the save), and the asks that change something: after one of those nothing read before is given out
  const READS = new Set(['all_parts','all_customs','look_parts','outfit_studio','cosmetics','animals','barber','tattoos','all_people','all_outfits','all_pics','catalog','maskwheel','wardrobe_list','npcwear','pocket','completion','trophies','player','radio']);
  const CHANGES = /patch|restore|upload|download|swap|undo|open|save|folder|library|delete|remove|import|console|pair|user|test|mode/, ASKED = /^(state|ping|log|poll)/, TWICE = new Set(['outfit_studio']);      // (Custom Build and the Outfits page both read that one)
  function reader({on, stamp, plan, after}) {
    const kept = new Map(), asked = new Set(), used = new Set(), key = (action, body) => action + ' ' + JSON.stringify(body); let t = 0, busy = false, done = '', all = false, touched = 0;
    for (const e of ['pointerdown', 'keydown', 'wheel']) window.addEventListener(e, ()=>{ touched = Date.now(); }, {passive:true, capture:true});
    const read = async (action, body) => { try { const r = await fetch(`/api/${action}`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body), signal:AbortSignal.timeout(90000)}); return r.ok ? await r.text() : null; } catch { return null; } };
    const calm = () => new Promise(ok=>{ const f = () => { if (Date.now() - touched < 350) { setTimeout(f, 200); return; } if (typeof requestIdleCallback === 'function') requestIdleCallback(()=>ok(), {timeout:1500}); else setTimeout(ok, 60); }; f(); });
    async function go() {
      t = 0; if (busy || !on()) return; const mine = stamp(); busy = true; kept.clear(); asked.clear();
      try { for (const [action, body] of plan().filter(([a])=>!all || used.has(a))) {                  // (once for all the pages; for a changed save only what this user opens)
        await calm(); if (!on() || stamp() !== mine) return; const k = key(action, body); if (asked.has(k)) continue;
        const p = read(action, body); kept.set(k, {mine, p}); await p; }
        const first = !all; done = mine; all = true; if (first && after) await after(calm, pictures); } catch { /* it opens as before */ } finally { busy = false; }
    }
    function take(action, body) {      // -> null, or a promise of the answer (null: it could not be read ahead)
      if (!READS.has(action)) { if (kept.size && CHANGES.test(action) && !ASKED.test(action)) kept.clear(); return null; }
      const k = key(action, body), x = kept.get(k); asked.add(k); used.add(action); if (!x) return null;
      if (!TWICE.has(action) || x.given) kept.delete(k); x.given = true;
      return x.mine === stamp() ? x.p.then(s=>{ try { return s === null ? null : JSON.parse(s); } catch { return null; } }) : null;
    }
    return {take, soon() { if (!t && !busy && on() && done !== stamp()) t = setTimeout(go, 700); }, _state:() => ({kept:[...kept.keys()], asked:[...asked], done:!!done, busy})};
  }

  // The field's own event is held and sent on after the next picture, so every search of the page has it, and letters typed quickly are one drawing. Not while a word is being put
  // together (Chinese, Japanese ...); a field that is left, Enter and Escape bring it at once, so nothing typed is lost
  function typing() {
    let held = null; const send = () => { const el = held; held = null; if (el?.isConnected) el.dispatchEvent(new Event('input', {bubbles:true})); };
    window.addEventListener('input', ev=>{ const el = ev.target; if (!ev.isTrusted || ev.isComposing || el?.type !== 'search') return; ev.stopImmediatePropagation();
      if (held && held !== el) send(); if (!held) requestAnimationFrame(()=>setTimeout(send, 0)); held = el; }, true);
    for (const e of ['change', 'blur']) window.addEventListener(e, ev=>{ if (held && ev.target === held) send(); }, true);
    window.addEventListener('keydown', ev=>{ if (held && (ev.key === 'Enter' || ev.key === 'Escape')) send(); }, true);
  }
  // The browser's own "inert" styles every part of the page again: 35 ms when a window opens and as much when it closes. The same for the user without that: the window's cover takes
  // the mouse, aria-hidden keeps screen readers out, and the keyboard is sent back into the window. The page's mark is data-behind (app.js draws it, or set() does)
  const FOCUS = 'button:not(:disabled),[href],input:not(:disabled):not([type="hidden"]),select:not(:disabled),textarea:not(:disabled),summary,[tabindex]:not([tabindex="-1"])';
  function behind(doc = window.document) {
    const page = () => doc.getElementById('page-content'), on = () => !!page()?.hasAttribute('data-behind'); let last = null, was = false;
    const box = () => [...doc.querySelectorAll('[aria-modal="true"]')].filter(e=>e.getClientRects().length && !page()?.contains(e) && !e.closest('[inert]')).pop() || null;      // (the one on top is the last)
    // (any open window, marked or not: "Paste a code" let the Tab key walk out onto the page behind it)
    doc.addEventListener('focusin', ev=>{ const b = box(); if (!b) { last = null; return; } if (b.contains(ev.target)) { last = ev.target; if (on()) page().setAttribute('aria-hidden', 'true'); return; } if (!page()?.contains(ev.target)) return;
      (last?.isConnected && b.contains(last) ? last : b.querySelector(FOCUS) || b).focus?.({preventScroll:true}); }, true);
    // after a drawing, when the keyboard is in the window: what stands behind is not read out and does not move
    function sync() {
      const p = page(), now = on(); if (p) { if (now && !p.contains(doc.activeElement)) p.setAttribute('aria-hidden', 'true'); else p.removeAttribute('aria-hidden'); }
      if (now !== was || now) window.PageRest?.behind?.(now ? p : null); was = now;
    }
    return Object.freeze({sync, set(v) { const p = page(); if (p) { if (v) p.setAttribute('data-behind', ''); else p.removeAttribute('data-behind'); } sync(); }});
  }
  window.Smooth = Object.freeze({drawer, reader, typing, behind, READS});
})();
