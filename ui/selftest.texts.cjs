// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-23 SMALL TABS (the owner: "why I have to get all these texts ... and then I will see the characters ... Why don't you make them like very
// like in a small tabs? We can click them, they will show"): what a page has to explain stands in small tabs (ui/info-tabs.js), on every page. Per
// page: the row is there and closed, no moved text stands openly on the page, a press shows it, the next press closes it, no text got lost, and a
// real warning stays in one short line outside of the tabs. All ten languages. ui/selftest.cjs calls it:
//   const textsChecks = () => require('./selftest.texts.cjs')({createHarness, check, withEditor});
module.exports = async function textsChecks({createHarness, check, withEditor}) {
  const flush = () => new Promise(r=>setImmediate(r)), settle = async (n = 10) => { for (let k = 0; k < n; k++) await flush(); };
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], norm = s => String(s).replace(/\s+/g, ' ').trim();
  const deep = el => el ? el.textContent + ' ' + el.children.map(deep).join(' ') : '', said = el => norm(deep(el));
  const inTab = el => { for (let p = el; p; p = p.parent) if (/(^| )it-body( |$)/.test(p.attrs?.class || '')) return true; return false; };
  // the words that stand on the page openly (not in the text of a small tab)
  const open = el => !el || /(^| )it-body( |$)/.test(el.attrs?.class || '') ? '' : el.textContent + ' ' + el.children.map(open).join(' ');
  const FILES = ['radio.locales.js', 'radio.js', 'ai-detect.js', 'player-page.js'], LATER = ['share.js', 'share-parts.js', 'careditor.locales.js', 'careditor.js'];
  const make = async () => { const h = withEditor(createHarness(true, new Map(), false, '&ch=1', false, [], FILES), LATER); h.doc.querySelectorAll ||= s => h.root.querySelectorAll(s); h.scenario('edit'); await settle(); return h; };
  // a page: how to reach it, its box, its row of tabs, per tab the words that moved there (a function: words of the page's own table), and the short
  // lines that must stay open
  const PAGES = [
    {name:'Body Sliders', go:'#cat-bodyed', box:'#bd-page', row:'body', tabs:{how:['bdIntro', 'bdEasyNote'], good:['bdN_load', 'bdN_model']}},
    {name:'AI Detection', go:'#cat-aidetect', box:'#ad-page', row:'ai', tabs:{how:['adIntro', 'adStep1'], photo:['adPrivate', 'adPasteHint']}},
    {name:'NPC clothes', go:'#cat-npcclothes', box:'#ecat-pane-npcclothes', row:'nw', tabs:{how:['nwHow1', 'nwHow2', 'nwHow3', 'nwHow4', 'nwHow5'], good:[]}},
    {name:'Share codes', go:'#nav-share', box:'#shc-page', row:'share', tabs:{how:['shcSub']}, shown:['shcZoneNote']},
    {name:'Share codes (your own)', go:'#nav-share', box:'#shc-page', row:'share-own', tabs:{good:['shcMakeIntro', 'shcMakeNow']}},
    {name:'Completion', go:'#cat-completion', box:'#ecat-pane-completion', row:'cx-hero', tabs:{how:['cxHow', 'cxHigher'], good:['cxSafe', 'cxTrophy']}, shown:['cxZTrophyS']},
    {name:'Radio', go:'#cat-radio', box:'#radio', row:'radio', words:'RADIO_COPY', tabs:{how:['lead', 'q', 'a'], good:['honest']}},
    {name:'Mission replay', go:'#nav-testing', box:'#ts-page', row:'testing', tabs:{how:['tsIntro', 'tsHow1', 'tsHow2', 'tsHow3']}},
    {name:'Car Editor', go:'#cat-careditor', box:'#ecat-pane-careditor', row:'careditor', words:'CAREDITOR_COPY', tabs:{can:['intro', 'i1', 'i2', 'i3', 'i4']}},
    // the Xbox's Connect page: the two things to do first stay open
    {name:'Xbox: Connect', xbox:true, at:'connect', go:'#xb-plat-xbox', box:'.xb-page', row:'xbox', tabs:{good:['xbB3', 'xbB4']}, shown:['xbB1', 'xbB2', 'xbAck']}
  ];
  const editor = await make(), xbox = createHarness(true, new Map(), false, '&xbox=1', false, [], ['xbox.locales.js', 'xbox.js']); xbox.doc.querySelectorAll ||= s => xbox.root.querySelectorAll(s); let h = editor;
  const Q = s => h.root.querySelector(s);
  const press = async id => { const b = h.doc.getElementById(id); for (const fn of h.doc.listeners.click || []) fn({target:b, preventDefault(){}, stopPropagation(){}}); await settle(2); };
  const lost = [];
  for (const P of PAGES) {
    h = P.xbox ? xbox : editor; h.language('en'); h.scenario(P.at || 'edit'); await settle(); const tab = Q(P.go);
    if (!tab) { check(false, `Small tabs: ${P.name} can be opened (${P.go})`); continue; }
    h.click(P.go); await settle(20);
    const at = 'it-' + P.row, keys = Object.keys(P.tabs), btn = k => h.doc.getElementById(at + '-' + k), body = k => h.doc.getElementById(at + '-' + k + '-p');
    check(Q(P.box) && h.doc.getElementById(at) && keys.every(k=>btn(k) && body(k)), `Small tabs: ${P.name}: its row with ${keys.join(', ')} is on the page`);
    check(keys.every(k=>btn(k)?.attrs['aria-expanded'] === 'false' && 'hidden' in (body(k)?.attrs || {})), `Small tabs: ${P.name}: all closed at first`);
    check(keys.every(k=>norm(deep(btn(k))).length && norm(deep(btn(k))).length < 26), `Small tabs: ${P.name}: one to four words on a tab`, keys.map(k=>said(btn(k))).join(' | '));
    for (const l of LANGS) { h.language(l); await settle(3);
      const W = P.words ? h.sandbox[P.words][l] : h.sandbox.UI_COPY[l], word = k => norm(typeof W[k] === 'object' ? W[k].other : W[k]).split(/\{\w+\}/).map(norm).filter(s=>s.length > 3), page = norm(open(Q(P.box)));
      for (const k of keys) for (const w of P.tabs[k]) for (const part of word(w)) { if (!said(body(k)).includes(part)) lost.push([l, P.name, k, w, 'not in its tab']); if (part.length > 18 && page.includes(part)) lost.push([l, P.name, k, w, 'still open on the page']); }
      for (const w of P.shown || []) if (!word(w).every(s=>page.includes(s)) || norm(W[w]).length > 100) lost.push([l, P.name, w, 'the short line that stays']); }
    h.language('en'); await settle(3); const k = keys[0];
    await press(at + '-' + k); const on = btn(k)?.attrs['aria-expanded'] === 'true' && !(body(k)?.hidden || 'hidden' in (body(k)?.attrs || {}) && body(k).hidden !== false);
    await press(at + '-' + k); const off = btn(k)?.attrs['aria-expanded'] === 'false';
    check(on && off, `Small tabs: ${P.name}: a press opens the text, the next press closes it`, JSON.stringify([on, off, btn(k)?.attrs, body(k)?.attrs, body(k)?.hidden]));
  }
  check(!lost.length, 'Small tabs: every moved text is in its tab and only there, the short warnings stay open, in 10 languages', lost.slice(0, 12).map(x=>x.join(' / ')).join('\n       '));

  console.log(`PASS: Small tabs for the texts of ${PAGES.length} pages: closed at first, a press opens and closes, nothing lost, short warnings stay, 10 languages.`);
};
