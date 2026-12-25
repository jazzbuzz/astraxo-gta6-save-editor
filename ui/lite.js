// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// LITE MODE (2026-12-25, the owner: "a light version for our tool ... a toggle ... for low-end PCs ... without animation ... still it looks good, but
// more classic"). One switch, off at first, kept in this browser. Off: nothing here does anything, the page is what it was.
// On: <html class="lite"> and
//   the look       ui/lite.css: plain surfaces, no scene behind the page, no glow, no blur, no animation
//   less movement  every part of the page has a calm way for people who turned animations off in Windows (prefers-reduced-motion). Lite mode takes that
//                  way: the scripts of the page ask LiteMode.on() too, and those rules of the styles count for everybody
//   3D             the owner: "the 3D dummies and sliders and also the outfits have to be normal ... Don't make them static". So the 3D parts never hear of
//                  less movement here; they only leave out what costs much and shows little (ui/stage3d.js, ui/car3d.js lowEnd: the closet around the
//                  figure is off at first, no mirror under the car, smaller shadows). Where 3D is off or can't be shown, the pictures of what is worn stand
//                  there (ui/look-builder.js flatFig)
// Loaded in <head> before the styles, so the first picture is right. The other part of the page (the left menu in the app) hears of a change by the
// 'storage' event, the app's own window by a message. window.LiteMode {on(), set(on)}; event 'lite-mode' on window.
(() => {
  const KEY = 'gta6-save-editor.lite', root = document.documentElement, RM = /prefers-reduced-motion\s*:\s*reduce/;
  const kept = () => { try { return window.localStorage.getItem(KEY) === '1'; } catch { return false; } };
  const keep = v => { try { window.localStorage.setItem(KEY, v ? '1' : '0'); } catch { /* a private window keeps nothing */ } };
  let on = false; const was = new Map(), lit = new Map();
  // a shadow without its glow: thin lines and rings (they show what is picked) stay, everything soft goes. '0 0 0 2px cyan, 0 18px 40px -16px pink' -> the first
  const parts = s => { const out = []; let deep = 0, from = 0; for (let i = 0; i < s.length; i++) { const c = s[i]; if (c === '(') deep++; else if (c === ')') deep--; else if (c === ',' && !deep) { out.push(s.slice(from, i)); from = i + 1; } } out.push(s.slice(from)); return out.map(x => x.trim()).filter(Boolean); };
  const thin = x => { if (/^var\(/.test(x)) return true; const n = x.replace(/\([^()]*\)/g, '').match(/-?\d*\.?\d+(?:px)?(?=\s|$)/g) || []; return Math.abs(parseFloat(n[2] || 0)) <= 4; };
  const noGlow = s => { const all = parts(s), left = all.filter(thin); return left.length === all.length ? s : left.join(', ') || 'none'; };
  // the rules for less movement count while Lite mode is on, and the glows are out of the others (1,180 rules have a shadow, 500 of them a wide, soft one).
  // When it goes off, every rule is what it was
  function rules() {
    const each = list => { for (const r of list || []) {
      if (r.media && RM.test(r.media.mediaText) && !was.has(r)) { was.set(r, r.media.mediaText); r.media.mediaText = 'all'; }
      const st = r.selectorText && r.style;
      if (st && !lit.has(r)) {
        const old = []; let v = st.getPropertyValue('box-shadow');
        if (v && v !== 'none') { const flat = noGlow(v); if (flat !== v) { old.push(['box-shadow', v, st.getPropertyPriority('box-shadow')]); st.setProperty('box-shadow', flat, st.getPropertyPriority('box-shadow')); } }
        v = st.getPropertyValue('filter');
        if (/drop-shadow\(/.test(v)) { old.push(['filter', v, st.getPropertyPriority('filter')]); st.setProperty('filter', 'none', st.getPropertyPriority('filter')); }
        if (old.length) lit.set(r, old);
      }
      if (r.cssRules && !(r.selectorText && !r.cssRules.length)) each(r.cssRules);
    } };
    if (!on) {
      for (const [r, text] of was) { try { r.media.mediaText = text; } catch { /* its sheet is gone */ } }
      for (const [r, old] of lit) for (const [k, v, p] of old) { try { r.style.setProperty(k, v, p); } catch { /* its sheet is gone */ } }
      was.clear(); lit.clear(); return;
    }
    for (const s of document.styleSheets) { try { each(s.cssRules); } catch { /* a sheet still on its way */ } }
  }
  function apply() {
    root.classList.toggle('lite', on);
    rules();
  }
  function set(v, quiet = false) {
    v = !!v; if (v === on) return; on = v;
    if (!quiet) keep(on);
    apply();
    try { if (!quiet && window.parent !== window) window.parent.postMessage({axo: 'lite', on}, '*'); } catch { /* no window around */ }
    window.dispatchEvent(new CustomEvent('lite-mode', {detail: {on}}));
  }
  // the app opens the page with its own choice (lite=1 or 0): that one counts
  const asked = /[?&]lite=([01])(?:&|$)/.exec(window.location.search); if (asked) keep(asked[1] === '1');
  on = kept(); if (on) apply();
  window.addEventListener('storage', e => { if (e.key === KEY) set(e.newValue === '1', true); });
  window.addEventListener('message', e => { if (window.parent !== window && e.source === window.parent && e.data && e.data.axo === 'lite' && typeof e.data.on === 'boolean') set(e.data.on); });
  for (const w of ['DOMContentLoaded', 'load']) window.addEventListener(w, () => { if (on) rules(); });      // the sheets that came after this file
  window.LiteMode = Object.freeze({on: () => on, set: v => set(v), rules, KEY});
})();
