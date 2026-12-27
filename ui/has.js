// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-27 SMOOTH (the owner: "buttery smooth ... regardless of how many things there are in it"). A style rule like .main-card:has(.done-center) on the outermost parts of the
// page made the browser walk through all of the page, 5,000 to 7,000 parts, after every small change, three or four times a click. The same conditions are worked out here, once
// after each drawing (app.js paint, paintPart) and when something was opened or marked in between, and stand on the element as marks: data-has="h3 h7". The rules ask for the
// mark; :is([data-has~="h3"],._._) keeps the weight the old rule had. A new condition: a line here and its number in the rule (ui/selftest.smooth.cjs compares both).
(() => {
  const LIST = [
    [".lkb-stage.flat", ".lkb-facechip", "h1"],
    [".lkb-stagebox", "#xt-tip", "h2"],
    [".lkb-stage", ">.nlf-figtop", "h3"],
    [".sto.nle", ".nll-skin .lkb-skin", "h4"],
    [".sto.nle", ">.nlf-row2:not([hidden])", "h5"],
    [".sto.nle", ".nlf-tabs", "h6"],
    [".lkb-stage", "#nlf-sliders", "h7"],
    [".lkb-build", ">.nll-head", "h8"],
    [".oz", ">.oz-bar .who-j.on", "h9"],
    ["html", "#shc-dlg", "h10"],
    [".lkb-stagebox", ".lkg>.lkg-box:nth-child(12)", "h11"],
    [".oz", ">.oz-pane>.oz-make", "h12"],
    [".lkb-build", ".lkb-goodlist:not([hidden]),.lkb-clash,.lkb-late", "h13"],
    [".lkb-stage.flat", ">:is(.lkb-facebar,.lkb-facechip)", "h14"],
    [".app-shell", ".main-card .actions.toolbar", "h15"],
    [".sidebar", ".nav-item.active", "h16"],
    [".app-shell", ".nav-item.active", "h17"],
    [".content", "> .banner.info [data-action=\"closeView\"]", "h18"],
    [".content", "> .main-card > .card-head:only-child", "h19"],
    [".stepper", "+ .main-card", "h20"],
    [".stepper", "+ .main-card > .card-body.run-protect", "h21"],
    [".main-card[data-enter]", ".error-title", "h22"],
    [".main-card", "> .card-head:only-child", "h23"],
    [".main-card", "> .card-body > .status-orb.running:only-child", "h24"],
    [".main-card", ".status-orb.error-title", "h25"],
    [".app-shell", "#review[open]", "h26"],
    [".card-body", "> .key-card", "h27"],
    [".card-body", "> .btn.device-option", "h28"],
    [".card-body", "> .empty-visual", "h29"],
    [".main-card", "> .card-body.run-protect", "h30"],
    ["html", "#power-dialog", "h31"],
    [".main-card", ".done-center", "h32"],
    [".card-body", "> .done-center", "h33"],
    [".card-body", ".saves-line.blocked", "h34"],
    [".card-body", "> .mission-steps", "h35"],
    [".action-bar", "[data-action=\"patch\"]:not(:disabled)", "h36"],
    [".action-bar", ".review", "h37"],
    [".card-body", "> .btn.primary:only-child", "h38"],
    [".main-card", ".action-bar", "h39"],
    [".sidebar", ".doctor-card.active", "h40"],
    [".sidebar", ".comm-card.active", "h41"],
    [".sidebar", ".fr-card.active", "h42"],
    [".action-bar", ".review[open]", "h43"],
    ["html:not(.phone)", "aside.sidebar", "h44"],
    [".sidebar", ".ts-card.active", "h45"],
    [".app-shell", ".ts-top", "h46"]
  ];
  const doc = window.document, by = new Map(); for (const [who, what, mark] of LIST) by.set(who, [...(by.get(who) || []), [`:has(${what})`, mark]]);
  // what a condition can hang on: the parts that carry the marks (their own children) and every class, id and mark named in a condition
  const WHO = [...by.keys()].filter(x=>!x.startsWith('html')).join(','), NAMES = [...new Set(LIST.flatMap(([, what])=>what.match(/[.#][\w-]+/g) || []))].filter(x=>!['.main-card', '.card-body', '.card-head', '.btn', '.primary', '.active', '.actions', '.lkg', '.banner', '.info', '.running', '.step'].includes(x));
  const KEYS = [...NAMES, '[data-action="closeView"]', '[data-action="patch"]'].join(','), WORD = new RegExp('(^|\\s)(' + NAMES.filter(x=>x[0] === '.').map(x=>x.slice(1)).join('|') + ')(\\s|$)');
  const names = n => n.nodeType === 1 && (n.matches(KEYS) || !!n.firstElementChild && !!n.querySelector(KEYS));
  const counts = m => m.type === 'childList' ? m.target.nodeType === 1 && m.target.matches(WHO) || [...m.addedNodes].some(names) || [...m.removedNodes].some(names)
    : m.attributeName === 'class' ? m.oldValue !== m.target.getAttribute('class') && (WORD.test(m.oldValue || '') || m.target.matches(KEYS) || m.target.matches(WHO)) : m.target.matches(KEYS);
  let seen = null;
  function work() {
    for (const [who, L] of by) for (const el of who.startsWith('html') ? (doc.documentElement.matches(who) ? [doc.documentElement] : []) : doc.querySelectorAll(who)) {
      let m = ''; for (const [has, mark] of L) if (el.matches(has)) m += (m && ' ') + mark;
      const old = el.dataset.has || '', mine = new Set(L.map(x=>x[1])), rest = old.split(' ').filter(x=>x && !mine.has(x)).join(' '), all = rest && m ? rest + ' ' + m : rest || m;      // (an element of two kinds: .lkb-stage and .lkb-stage.flat)
      if (all !== old) { if (all) el.dataset.has = all; else delete el.dataset.has; } }
  }
  // after a drawing (app.js): only when something a condition names came, went or changed. Most drawings of a part change none of it
  const now = () => { if (!seen) { work(); return; } if (seen.takeRecords().some(counts)) work(); };
  if (typeof window.MutationObserver === 'function' && doc.documentElement?.nodeType === 1) {
    seen = new window.MutationObserver(L => { if (L.some(counts)) work(); });      // (changed in between, by a page of its own: before the next picture)
    seen.observe(doc.documentElement, {subtree:true, childList:true, attributes:true, attributeOldValue:true, attributeFilter:['open', 'hidden', 'disabled', 'class', 'id']});
  }
  window.PageHas = Object.freeze({now, work, LIST});
  work();
})();
