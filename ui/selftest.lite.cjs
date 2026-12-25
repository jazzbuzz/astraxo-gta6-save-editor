// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
'use strict';
// 2026-12-25 LITE MODE (ui/lite.js, ui/lite.css, ui/lite.locales.js; the owner: "a toggle ... for low-end PCs ... don't damage the tool ... They can
// choose ... the 3D dummies and sliders and also the outfits have to be normal"). ui/selftest.cjs calls it: liteChecks
//   off: nothing is another than before; on and off again: every rule of every style sheet is letter for letter what it was
//   the styles count only while it is on; its words are there in the ten languages; the 3D parts never hear of less movement from it
const fs = require('fs'), path = require('path'), vm = require('vm');
module.exports = function liteChecks({createHarness, check}) {
  const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8').replace(/\r\n/g, '\n'), bare = s => s.replace(/\/\*[\s\S]*?\*\//g, ''), J = x => JSON.stringify(x);

  // ---- where it is loaded: before every style (the first picture is right), its styles after all others, its words after the page's own
  const page = read('index.html'), at = s => page.indexOf(s), sheets = [...page.matchAll(/<link rel="stylesheet" href="([^"]+)">/g)].map(m=>m[1]);
  check(at('<script src="lite.js"></script>') > 0 && at('<script src="lite.js"></script>') < at('<link rel="stylesheet"') && !/defer src="lite\.js"/.test(page), 'Lite mode: its switch is read before the first style sheet, so nothing flashes');
  check(sheets.at(-1) === 'lite.css' && at('lite.locales.js') > at('"locales.js"') && at('lite.locales.js') < at('"app.js"'), 'Lite mode: its styles come last, its words after the page\'s own', sheets.slice(-2));

  // ---- a window for ui/lite.js: style sheets as the browser gives them (rules with a style, media rules with rules inside)
  const styleOf = o => { const v = new Map(Object.entries(o).map(([k, x])=>[k, /!important$/.test(x) ? [x.replace(/\s*!important$/, ''), 'important'] : [x, '']]));
    return {getPropertyValue:k=>v.get(k)?.[0] || '', getPropertyPriority:k=>v.get(k)?.[1] || '', setProperty:(k, x, p = '')=>{ v.set(k, [x, p]); }, say:()=>J([...v])}; };
  const rule = (sel, o) => ({selectorText:sel, style:styleOf(o), cssRules:[]}), media = (text, list) => ({media:{mediaText:text}, cssRules:list});
  const makeSheets = () => [{cssRules:[rule('.a', {'box-shadow':'0 0 0 2px cyan, 0 18px 40px -16px pink', color:'red'}), rule('.b', {'box-shadow':'0 12px 28px -10px pink !important'}), rule('.c', {filter:'drop-shadow(0 0 9px red)'}), rule('.d', {filter:'grayscale(1)', 'box-shadow':'inset 0 1px 0 #fff'}),
    media('(prefers-reduced-motion: reduce)', [rule('.e', {animation:'none'})]), media('(max-width: 700px)', [rule('.f', {'box-shadow':'0 0 30px red'}), media('(prefers-reduced-motion:reduce)', [rule('.g', {transition:'none'})])])]}, {get cssRules() { throw new Error('a sheet still on its way'); }}];
  const say = list => { const out = []; const go = l => { for (const r of l) { out.push(r.media ? '@' + r.media.mediaText : r.selectorText + r.style.say()); if (r.cssRules?.length) go(r.cssRules); } }; go(list[0].cssRules); return out; };
  const make = ({search = '', store = {}, broken = false, framed = true} = {}) => {
    const cls = new Set(), hear = {}, sent = [], list = makeSheets(), parent = {postMessage:(m, o)=>sent.push([m, o])}, asked = [];
    const w = {location:{search}, matchMedia:q=>{ asked.push(q); return {matches:false, media:q}; }, addEventListener:(k, f)=>{ (hear[k] ||= []).push(f); }, dispatchEvent:e=>{ for (const f of hear[e.type] || []) f(e); return true; },
      localStorage:broken ? {getItem() { throw new Error('no'); }, setItem() { throw new Error('no'); }} : {getItem:k=>store[k] ?? null, setItem:(k, v)=>{ store[k] = v; }}, CustomEvent:class { constructor(type, o = {}) { this.type = type; this.detail = o.detail; } },
      document:{documentElement:{classList:{toggle:(c, v)=>{ v ? cls.add(c) : cls.delete(c); return !!v; }, contains:c=>cls.has(c)}}, styleSheets:list}};
    w.window = w; w.parent = framed ? parent : w; w.self = w; const real = w.matchMedia; vm.runInNewContext(read('lite.js'), w);
    return {w, cls, sent, list, store, parent, real, tell:(k, e = {})=>{ for (const f of hear[k] || []) f({type:k, ...e}); }};
  };
  const before = say(makeSheets());
  { const p = make(); check(!p.w.LiteMode.on() && !p.cls.has('lite') && J(say(p.list)) === J(before) && !p.sent.length && !Object.keys(p.store).length, 'Lite mode, never touched: off, and nothing at all is another');
    p.tell('DOMContentLoaded'); p.tell('load'); check(J(say(p.list)) === J(before), 'Lite mode off: the page may finish loading, no rule is touched');
    let heard = []; p.w.addEventListener('lite-mode', e=>heard.push(e.detail.on)); p.w.LiteMode.set(true); const on = say(p.list);
    check(p.w.LiteMode.on() && p.cls.has('lite') && p.store['gta6-save-editor.lite'] === '1' && J(heard) === '[true]' && J(p.sent) === J([[{axo:'lite', on:true}, '*']]), 'Lite mode on: kept on this PC, said to the page and to the window around it', [p.store, heard, p.sent]);
    check(on[0].includes('0 0 0 2px cyan') && !on[0].includes('18px') && on[0].includes('red') && on[1].includes('none') && on[1].includes('important') && on[2].includes('none') && on[3] === before[3], 'Lite mode on: the soft glows are gone, the thin lines that show what is picked stay', on.slice(0, 4));
    check(on[4] === '@all' && on.includes('@(max-width: 700px)') && on.filter(x=>x === '@all').length === 2 && !on.some(x=>/f.*30px/.test(x)), 'Lite mode on: the rules for less movement count, also inside other rules; other media rules stay', on.slice(4));
    check(p.w.matchMedia === p.real && p.w.matchMedia('(prefers-reduced-motion: reduce)').matches === false, 'Lite mode on: the browser\'s own answer about movement is left alone (the 3D dummy, the sliders and the cars move as always)');
    p.w.LiteMode.set(true); check(heard.length === 1 && p.sent.length === 1, 'Lite mode: the same choice twice does nothing');
    p.w.LiteMode.set(false); check(!p.cls.has('lite') && p.store['gta6-save-editor.lite'] === '0' && J(say(p.list)) === J(before) && J(heard) === '[true,false]', 'Lite mode off again: every rule is letter for letter what it was', say(p.list).filter((x, i)=>x !== before[i]));
    for (let i = 0; i < 5; i++) { p.w.LiteMode.set(true); p.w.LiteMode.set(false); } check(J(say(p.list)) === J(before), 'Lite mode on and off five times: still the same'); }
  { const p = make({store:{'gta6-save-editor.lite':'1'}}); check(p.w.LiteMode.on() && p.cls.has('lite') && !p.sent.length, 'Lite mode kept from the last time: on before anything is drawn'); p.tell('load'); check(say(p.list)[4] === '@all', 'Lite mode kept: the sheets that come later follow'); }
  { const a = make({search:'?part=main&live=1&lite=1'}), b = make({search:'?part=side&lite=0', store:{'gta6-save-editor.lite':'1'}}), c = make({search:'?elite=1&lite=2'});
    check(a.w.LiteMode.on() && a.store['gta6-save-editor.lite'] === '1' && !b.w.LiteMode.on() && b.store['gta6-save-editor.lite'] === '0' && !c.w.LiteMode.on(), 'Lite mode: the choice of the window around the page counts (lite=1 or 0), nothing else in the address does'); }
  { const p = make(); p.tell('storage', {key:'other', newValue:'1'}); check(!p.w.LiteMode.on(), 'Lite mode: another part keeping something else changes nothing');
    p.tell('storage', {key:'gta6-save-editor.lite', newValue:'1'}); check(p.w.LiteMode.on() && !p.sent.length, 'Lite mode: the other part of the page switched it on, this one follows without telling it back'); }
  { const p = make(); p.tell('message', {source:{}, data:{axo:'lite', on:true}}); p.tell('message', {source:p.parent, data:{axo:'home'}}); p.tell('message', {source:p.parent, data:{axo:'lite', on:'yes'}}); p.tell('message', {source:p.parent}); check(!p.w.LiteMode.on(), 'Lite mode: only the window around the page can switch it, and only with yes or no');
    p.tell('message', {source:p.parent, data:{axo:'lite', on:true}}); check(p.w.LiteMode.on(), 'Lite mode: the window around the page switches it'); }
  { const p = make({broken:true}); p.w.LiteMode.set(true); check(p.w.LiteMode.on() && p.cls.has('lite'), 'Lite mode in a browser that keeps nothing: it works for this visit'); const q = make({framed:false}); q.w.LiteMode.set(true); check(q.w.LiteMode.on() && !q.sent.length, 'Lite mode in a browser tab of its own: no message to anyone'); }

  // ---- the styles: without the switch none of them counts, and each one the browser can read
  const css = bare(read('lite.css')), sels = []; for (const m of css.matchAll(/([^{}]+)\{[^{}]*\}/g)) for (const s of m[1].split(/,(?![^(]*\))/)) sels.push(s.trim());
  const OWN = /^(\.lite-(sw|ic|tx|st|knob|big)\b|(\.cp-foot )?\.cp-lite\b|\.lite-fig\b|\.lf\b|\.lf-)/, loose = sels.filter(s=>!/^html\.lite(?![\w-])/.test(s) && !OWN.test(s));
  check(sels.length > 40 && !loose.length, 'Lite mode: every rule starts with html.lite (only the switch itself and the flat figure stand alone)', loose.slice(0, 5));
  check(!/:is\([^)]*::/.test(css) && !/:not\([^)]*::/.test(css), 'Lite mode: no ::before inside :is(), which browsers leave out');
  const root = Object.fromEntries([...(/html\.lite\{([^}]*--surface[^}]*)\}/.exec(css)?.[1] || '').matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map(m=>[m[1], m[2].trim()])), all = bare(fs.readdirSync(__dirname).filter(f=>f.endsWith('.css') && f !== 'lite.css').map(read).join('\n'));
  const kind = v => /gradient\(|^url\(/.test(v) ? 'picture' : /^(#[0-9a-f]{3,8}|rgba?\([^)]*\)|transparent)$/i.test(v) ? 'colour' : /^-?[\d.]+m?s$/.test(v) ? 'time' : /^-?[\d.]+(px|em|rem|%)?$/.test(v) ? 'length' : 'shadow', odd = [];
  for (const [k, v] of Object.entries(root)) { const was = [...all.matchAll(new RegExp(k + '\\s*:\\s*([^;}]+)', 'g'))].map(m=>kind(m[1].trim())); if (!was.length || !was.includes(kind(v))) odd.push(`${k}: ${kind(v)}, was ${was[0]}`); }
  check(Object.keys(root).length > 30 && !odd.length, 'Lite mode: each colour, corner and shadow it changes is one the page has, of the same kind', odd.slice(0, 6));
  // what says "I am working" keeps moving
  const work = [...css.matchAll(/([^{}]+)\{[^{}]*animation-iteration-count:infinite!important[^{}]*\}/g)].map(m=>m[1]).join(' '); check(['.ad-spin', '.lkb-loading i', '.s3d-ring', '.b3-wait::before', '.status-orb.running::after', '.tl.active .tl-dot', '.ost-state::before', '.bar.indeterminate>span', '.prep-line>i'].every(s=>work.includes(s)), 'Lite mode: the signs of work (rings, dots, bars) still move');

  // ---- the scripts: the page's own parts ask for it, the 3D parts only for less work, never for less movement
  const asks = f => read(f).split('\n').filter(l=>/prefers-reduced-motion/.test(l) && !/^\s*(\/\/|@media)|@media/.test(l)), calm = ['app.js', 'garage-page.js', 'look-builder.js', 'money-page.js', 'popcard.js', 'studio.js', 'consolepick.js', 'galaxy.js'], left = calm.flatMap(f=>asks(f).filter(l=>!/LiteMode/.test(l)).map(l=>f + ': ' + l.trim().slice(0, 90)));
  check(!left.length, 'Lite mode: every part of the page that knows less movement asks for it', left); const heavy = ['stage3d.js', 'stage3d-breathe.js', 'car3d.js'].flatMap(f=>asks(f).filter(l=>/LiteMode/.test(l)).map(l=>f + ': ' + l.trim().slice(0, 90)));
  check(!heavy.length && !/LiteMode/.test(read('body3d/stage.js')) && !/LiteMode/.test(read('sg3d/viewer3d.js')) && /reduced: less\(\) \? true : null/.test(read('body-page.js')), 'Lite mode: the 3D dummy, the body sliders and the cars move as always', heavy);

  const pick = read('consolepick.js'); check(/\(window\.LiteMode \? `<label class="cp-remember cp-lite" for="cp-lite">/.test(pick) && /LiteMode\??\.set\(/.test(pick), 'Lite mode: the start screen has its tick, and only with ui/lite.js');
  check(pick.indexOf('class="cp-remember cp-lite"') < pick.indexOf('for="cp-remember"') && /liteAsk/.test(pick), 'Lite mode: on the start screen it stands first, right under the two consoles (the owner: "very clear so people can see it")');
  check(/w\.notes\.some\(n=>n\.v === '2\.5\.0'\) \? liteBig\(\) : ''\}<div class="wn-body">/.test(read('app.js')) && /if \(!L \|\| PHONE\) return ''; const on = L\.on\(\);/.test(read('app.js')), 'Lite mode: big at the top of What\'s new, for everyone who gets 2.5.0, and not on a phone');
  const main = read('app.js'), more = read('stage3d-more.js'), fig = read('stage3d.js'); check(/function loadOpenTab\(\) \{[^\n]*\n\s*if \(window\.LiteMode\?\.on\?\.\(\)/.test(main) && /!csLive\(\) \|\| window\.LiteMode\?\.on\?\.\(\)\) return; figPre/.test(main) && /enabled\(\) && !window\.LiteMode\?\.on\?\.\(\)\) ready\(\)/.test(more) && /if \(!enabled\(\) \|\| window\.LiteMode\?\.on\?\.\(\)\)/.test(fig),
    'Lite mode: the cars behind Custom Build, the greyed outfits and both figures are not loaded before somebody looks at them');

  // ---- the page: the switch in the left menu, in every language
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
  const h = createHarness(true, new Map(), false, '', false, [], ['lite.locales.js']), s = h.sandbox; let on = false, pressed = 0;
  h.language('en'); check(!h.root.querySelector('#lite-sw'), 'Lite mode: without ui/lite.js the left menu is as before');
  s.LiteMode = {on:()=>on, set:v=>{ on = v; pressed++; for (const f of h.winListeners['lite-mode'] || []) f({type:'lite-mode'}); }};
  for (const lang of LANGS) {
    h.language(lang); const words = s.UI_COPY[lang], sw = () => h.root.querySelector('#lite-sw'), deep = e => e ? e.textContent + ' ' + e.children.map(deep).join(' ') : '', text = () => deep(sw());
    check(typeof words.liteName === 'string' && words.liteName.length > 1 && words.liteName.length <= 22 && typeof words.liteNote === 'string' && words.liteNote.length > 8 && words.liteNote.length <= 80 && (lang === 'en' || words.liteNote !== s.UI_COPY.en.liteNote), `Lite mode (${lang}): its name and its line are there, short, and in that language`, [words.liteName, words.liteNote]);
    for (const [k, most] of [['liteAsk', 40], ['liteAskNote', 190], ['liteTurnOn', 40], ['liteTurnOff', 40], ['liteOn', 12], ['liteOff', 12]]) check(typeof words[k] === 'string' && words[k].length > 0 && words[k].length <= most && (lang === 'en' || words[k] !== s.UI_COPY.en[k] || k === 'liteOff'), `Lite mode (${lang}): ${k} is there, short, and in that language`, words[k]);
    check(text().includes(words.liteOff) && !text().includes(words.liteTurnOn), `Lite mode (${lang}): the switch says that it is off`, text());
    check(sw()?.tagName === 'BUTTON' && sw().getAttribute('aria-pressed') === 'false' && text().includes(words.liteName) && text().includes(words.liteNote), `Lite mode (${lang}): the switch stands in the left menu, off`, [!!sw(), sw()?.getAttribute('aria-pressed'), text()]);
    h.click('#lite-sw'); const was = pressed; check(on === true && was % 2 === 1 && sw()?.getAttribute('aria-pressed') === 'true', `Lite mode (${lang}): one press, it is on and says so`, [on, pressed]);
    h.click('#lite-sw'); check(on === false && pressed === was + 1 && sw()?.getAttribute('aria-pressed') === 'false', `Lite mode (${lang}): one more press, off`, [on, pressed]);
  }
};
