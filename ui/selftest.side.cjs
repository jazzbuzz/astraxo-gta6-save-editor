// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these lines and every other credit in this file.
'use strict';
// Astra XO by JazzBuzz, GPL-3.0. 2026-12-23 (the owner's picture: "this one got corrupted"): the left menu inside Astra XO's own sidebar
// (?part=side, html.part-side) is about 250 px wide at every window size, so every rule for small windows applies to it. 2.2.0 had two such
// rules that were meant for a small window of the whole page: everything but the steps was hidden (My saves, Community, Save Doctor, Restore),
// and the steps stood two by two, one over the other. ui/selftest.cjs calls it: sideMenuChecks
const fs = require('fs'), path = require('path');
module.exports = function sideMenuChecks({check}) {
  const MENU = /\.sidebar\b|\.steps?\b|\.step-|\.side-|nav\.side|\.nav-item\b/, bad = [], own = [];
  let rules = 0;
  for (const f of fs.readdirSync(__dirname).filter(x=>x.endsWith('.css'))) {
    const css = fs.readFileSync(path.join(__dirname, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, m=>m.replace(/[^\n]/g, ' '));
    for (const m of css.matchAll(/@media([^{]*max-width:\s*(\d+)px[^{]*)\{/g)) {
      if (Number(m[2]) < 200) continue;
      let i = m.index + m[0].length, d = 1; const from = i;
      while (d && i < css.length) { if (css[i] === '{') d++; else if (css[i] === '}') d--; i++; }
      for (const r of css.slice(from, i - 1).matchAll(/([^{}]+)\{([^{}]*)\}/g)) for (const sel of r[1].split(/,(?![^(]*\))/).map(x=>x.trim())) {
        if (!MENU.test(sel) || !/^html/.test(sel)) continue;            // (a rule that does not start at html is weaker than the menu's own html.part-side ones)
        rules++;
        if (!/^html\.phone\b|:not\(\.part-side\)|^html:is\(\[lang/.test(sel)) bad.push(`${f}:${css.slice(0, m.index).split('\n').length} ${sel}`);
      }
    }
    for (const m of css.matchAll(/html\.part-side ([^{,]+)[^{]*\{([^}]*)\}/g)) own.push(m[1].trim() + '{' + m[2] + '}');
  }
  check(rules >= 10 && !bad.length, 'The left menu inside Astra XO: no rule for small windows of the whole page reaches it (about 250 px wide always): ' + (bad.join(' | ') || rules + ' rules looked at'));
  const has = (sel, re) => own.some(x=>x.startsWith(sel + '{') && re.test(x));
  check(has('.side-foot .top-actions', /flex-wrap:wrap/), 'The left menu inside Astra XO: Hide IP and Quit stay inside it (2.2.1: they wrap under the language)');
  check(has('.sidebar', /flex-direction:column/) && has('.steps', /grid-template-columns:none/) && has('.step', /grid-template-columns:auto minmax\(0,1fr\) 16px/), 'The left menu inside Astra XO: one column, one step a line');
  // ... and the page beside it (?part=main, 1118 px in the app's normal window): the first body slider's longer help line pushed the slider off the page in 2.2.0
  const body = fs.readFileSync(path.join(__dirname, 'body-page.css'), 'utf8');
  // (2026-12-24 a row is the name with its help line under it, the number box, and the slider under them: the name's column gives way, and no help line is cut anywhere)
  { const css = body.replace(/\/\*[\s\S]*?\*\//g, ''), cols = [...css.matchAll(/\.bd-(?:sl|line|easy)\{[^}]*?grid-template-columns:([^;}]*)/g)].map(m=>m[1]), help = [...css.matchAll(/([^{}]*\.bd-help[^{}]*)\{([^}]*)\}/g)];
    check(cols.length >= 3 && cols.every(c=>c.startsWith('minmax(0,1fr)')) && /\.bd-line\{[^}]*"range range range"/.test(css) && help.length && help.every(m=>!/nowrap|ellipsis/.test(m[2]) || /clip-path:inset\(50%\)/.test(m[2])),
      'Body Sliders inside Astra XO: a slider is never wider than its box, and every one shows its whole help line', cols.join(' | ')); }
};
