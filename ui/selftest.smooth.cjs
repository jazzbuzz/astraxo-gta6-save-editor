'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2026-12-27 SMOOTH (the owner: "buttery smooth ... regardless of how many things there are in it"): what keeps the page fast stays so. The style rules that made the browser style the
// whole page again after every small change do not come back (measured in the browser: 20 to 25 ms each time), every mark of ui/has.js is used and means what its rule asks for, and
// ui/smooth.js draws lists that arrive together once, reads the lists behind the pages ahead and never gives out an old one.
// ui/selftest.cjs calls it: const smoothChecks = () => require('./selftest.smooth.cjs')({check}); alone: node ui/selftest.smooth.cjs
const fs = require('fs'), path = require('path'), vm = require('vm'), read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');
// the conditions of ui/has.js, by their mark
const marks = () => { const box = vm.createContext({}); box.window = {document:{querySelectorAll:()=>[], documentElement:{matches:()=>false}}}; new vm.Script(read('has.js')).runInContext(box); return box.window.PageHas.LIST; };
// a style sheet as it reads with the conditions themselves in it: :is([data-has~="h11"],...) -> :has(.lkg>.lkg-box:nth-child(12)). The other tests' rules are looked for in this text
const spelled = css => { const by = new Map(marks().map(([, what, mark])=>[mark, what])); return css.replace(/:is\(\[data-has~="(h\d+)"\],[^()]*(?:\([^()]*\)[^()]*)*\)/g, (all, mark)=>`:has(${by.get(mark) ?? 'NO SUCH MARK ' + mark})`); };
module.exports = async ({check}) => {
  const LIST = marks(), files = fs.readdirSync(__dirname).filter(f=>f.endsWith('.css')), bare = s => s.replace(/\/\*[\s\S]*?\*\//g, '');
  const rules = files.flatMap(f=>[...bare(read(f)).matchAll(/([^{};]+)\{/g)].map(m=>[f, m[1].trim()]).filter(([, q])=>q && !/^@|^(from|to|[\d.]+%)/.test(q)));
  const split = q => { const out = []; let d = 0, s = ''; for (const c of q) { if (c === '(' || c === '[') d++; if (c === ')' || c === ']') d--; if (c === ',' && !d) { out.push(s.trim()); s = ''; } else s += c; } out.push(s.trim()); return out; };
  // 1. "any element beside any element" (.manifest>*+*): whatever came or went anywhere on the page, the browser styled all of it again
  const steps = q => { const out = []; let d = 0, s = '', at = ' '; for (let i = 0; i < q.length; i++) { const c = q[i]; if (c === '(' || c === '[') d++; if (c === ')' || c === ']') d--; if (!d && /[>+~ ]/.test(c)) { if (s) out.push([at, s]), s = '', at = ' '; if (c !== ' ') at = c; } else s += c; } if (s) out.push([at, s]); return out; };
  const wide = rules.flatMap(([f, q])=>split(q).filter(x=>steps(x).some(([at, s], i, L)=>/[+~]/.test(at) && [L[i - 1]?.[1] ?? '*', s].every(y=>/^(\*|:(not|where|is)\([^)]*\))+$/.test(y)))).map(x=>f + ': ' + x));
  check(rules.length > 5000 && !wide.length, 'Smooth: no style rule for "any element beside another": it makes the browser style the whole page again at every change', wide);
  // 2. :has() on the big outer parts: worked out by ui/has.js instead
  const outer = ['.app-shell', '.content', '.main-card', '.card-body', '.stepper', '.sidebar', '.action-bar', '.sto', '.sto-work', '.lkb', '.lkb-stagebox', '.lkb-stage', '.lkb-build', '.oz', 'html', 'body', '#app'];
  const owner = (q, i) => { let d = 0, s = ''; for (i--; i >= 0; i--) { const c = q[i]; if (c === ')' || c === ']') d++; if (c === '(' || c === '[') { if (!d) { if (/^:(not|is|where)$/.test(q.slice(0, i).match(/:[\w-]+$/)?.[0] || '')) { i -= q.slice(0, i).match(/:[\w-]+$/)[0].length; continue; } break; } d--; } if (!d && /[>+~ ,]/.test(c)) break; s = c + s; } return s; };      // (the element a :has() stands on)
  const walks = rules.flatMap(([f, q])=>[...q.matchAll(/:has\(/g)].map(m=>owner(q, m.index)).filter(s=>outer.some(o=>new RegExp('(^|[^\\w-])' + o.replace(/[.#]/, '\\$&') + '(?![\\w-])').test(s))).map(s=>`${f}: ${s} in ${q.slice(0, 140)}`));
  check(!walks.length, 'Smooth: no :has() on the outer parts of the page (a mark of ui/has.js stands for it)', walks);
  // 3. each mark: used, known, and on the kind of element its condition is worked out for
  const used = new Map(); for (const [f, q] of rules) for (const x of split(q)) for (const [, s] of steps(x)) for (const m of s.matchAll(/\[data-has~="(h\d+)"\]/g)) used.set(m[1], [...(used.get(m[1]) || []), [f, s]]);
  const names = LIST.map(x=>x[2]); check(new Set(names).size === names.length && names.every(n=>used.has(n)) && [...used.keys()].every(n=>names.includes(n)), 'Smooth: every mark of ui/has.js is used by a rule, and every rule asks for a mark that is there', {unused:names.filter(n=>!used.has(n)), unknown:[...used.keys()].filter(n=>!names.includes(n))});
  const parts = who => who.match(/[.#]?[\w-]+|\[[^\]]+\]/g), wrong = LIST.flatMap(([who, , n])=>(used.get(n) || []).filter(([, s])=>!parts(who).every(p=>s.includes(p))).map(([f, s])=>`${n} (${who}) in ${f}: ${s.slice(0, 120)}`));
  check(!wrong.length, 'Smooth: a mark is asked for on the kind of element it is worked out for', wrong);
  // 4. the figure's box in Custom Build is no item its grid measures (twice, with and without a height: 9 ms for every change)
  const npc = bare(read('npc-editor.css')); check(/\.sto\.nle \.sto-work\{position:relative\}/.test(npc) && /\.sto\.nle \.sto-figcol \.lkb-stagebox\{grid-area:fig;position:absolute;inset:0;/.test(npc) && /\.lkb-stagebox\{[^}]*container:lkbstage\/size/.test(bare(read('look-wear.css'))), 'Smooth: the figure’s box lies in its place of the grid and is not measured by it');
  // 5. the page loads both files before app.js
  const html = read('index.html'), at = f => html.indexOf(`<script defer src="${f}"></script>`); check(at('has.js') > 0 && at('smooth.js') > 0 && at('has.js') < at('app.js') && at('smooth.js') < at('app.js'), 'Smooth: the page loads has.js and smooth.js before app.js');

  // ui/smooth.js with a clock of its own
  const world = answer => {
    let now = 1000, id = 0, timers = []; const on = {}, asked = [], later = [];
    const box = vm.createContext({JSON, Math, Map, Set, Promise, Object, console, Date:{now:()=>now}, performance:{now:()=>now}, AbortSignal:{timeout:()=>null}, setTimeout:(f, ms = 0)=>{ timers.push({id:++id, at:now + ms, f}); return id; }, clearTimeout:x=>{ timers = timers.filter(t=>t.id !== x); },
      requestAnimationFrame:f=>later.push(f), requestIdleCallback:f=>{ timers.push({id:++id, at:now, f}); }, Event:class { constructor(type) { this.type = type; } }, fetch:async (u, o)=>{ asked.push(u.replace('/api/', '') + ' ' + o.body); const a = answer?.(u.replace('/api/', ''), JSON.parse(o.body)); return {ok:a !== undefined, text:async()=>JSON.stringify(a)}; }});
    box.window = box; box.addEventListener = (e, f)=>{ (on[e] ||= []).push(f); }; new vm.Script(read('smooth.js')).runInContext(box);
    const go = async ms => { const end = now + ms; for (let n = 0; n < 5000; n++) { for (let i = 0; i < 12; i++) await null; const t = timers.filter(x=>x.at <= end).sort((a, b)=>a.at - b.at)[0]; if (!t) break; timers = timers.filter(x=>x !== t); now = Math.max(now, t.at); t.f(); } now = end; };
    return {S:box.Smooth, go, asked, on, later, tick:ms=>{ now += ms; }, timers:()=>timers.length};
  };
  { const w = world(), log = []; let cost = 10; const D = w.S.drawer(()=>{ log.push('page'); w.tick(cost); }), part = () => { log.push('part'); w.tick(cost); return true; }, gone = () => false;
    D.soon(); D.soon(); D.soon(part); await w.go(15); const early = log.length; await w.go(2); check(early === 0 && log.join() === 'page', 'Smooth: three lists that come at once are one drawing, at the next picture', log);
    log.length = 0; for (let i = 0; i < 10; i++) { D.soon(); await w.go(8); } await w.go(200); check(log.length >= 2 && log.length <= 4, 'Smooth: ten lists within a tenth of a second are two to four drawings', log.length);
    log.length = 0; cost = 100; D.soon(); await w.go(20); for (let i = 0; i < 20; i++) { D.soon(); await w.go(30); } const slow = log.length; check(slow <= 4, 'Smooth: on a slow PC, where a drawing takes 100 ms, it draws less often', slow);
    await w.go(900); log.length = 0; cost = 5; D.soon(part); D.rest(); await w.go(500); check(!log.length, 'Smooth: a click that draws the page takes what waited with it'); D.soon(gone); await w.go(500); check(log.join() === 'page', 'Smooth: a part that is not on the page any more: the whole page is drawn', log); }
  { const rows = {all_parts:{n:1}, completion:{n:2}, outfit_studio:{n:3}, trophies:undefined}; let on = true, stamp = 'save1'; const w = world(a=>rows[a]), plan = () => [['all_parts', {adult:false}], ['completion', {slot:'A'}], ['outfit_studio', {slot:'A', who:0}], ['trophies', {slot:'A'}]], R = w.S.reader({on:()=>on, stamp:()=>stamp, plan});
    check(R.take('all_parts', {adult:false}) === null, 'Read ahead: nothing is there at the start: the page asks the engine as before'); R.soon(); R.soon(); await w.go(500); check(!w.asked.length, 'Read ahead: not in the first moment'); await w.go(5000);
    check(w.asked.join('|') === 'all_parts {"adult":false}|completion {"slot":"A"}|outfit_studio {"slot":"A","who":0}|trophies {"slot":"A"}', 'Read ahead: then one list after the other, each once', w.asked);
    const one = await R.take('completion', {slot:'A'}); check(one?.n === 2 && R.take('completion', {slot:'A'}) === null, 'Read ahead: an answer is given out once; the next time the engine is asked');
    check((await R.take('outfit_studio', {slot:'A', who:0}))?.n === 3 && (await R.take('outfit_studio', {slot:'A', who:0}))?.n === 3 && R.take('outfit_studio', {slot:'A', who:0}) === null, 'Read ahead: the pieces both Custom Build and Outfits show are given to both');
    check(R.take('all_parts', {adult:true}) === null && R.take('completion', {slot:'B'}) === null, 'Read ahead: another question (18+, another save) is never answered with it'); check((await R.take('trophies', {slot:'A'})) === null, 'Read ahead: a list that could not be read is asked for again by the page');
    stamp = 'save2'; check(R.take('all_parts', {adult:false}) === null, 'Read ahead: the save changed: what was read before is not given out');
    w.asked.length = 0; R.soon(); await w.go(5000); check(w.asked.length === 4, 'Read ahead: for the changed save the lists this user opened are read again', w.asked);
    R.take('patch', {slot:'A'}); check(R.take('completion', {slot:'A'}) === null, 'Read ahead: after Prepare changes nothing read before is given out');
    w.asked.length = 0; on = false; stamp = 'save3'; R.soon(); await w.go(5000); check(!w.asked.length, 'Read ahead: not while it is off (a task, another page, Lite mode)');
    on = true; R.soon(); await w.go(690); w.on.pointerdown[0](); await w.go(200); check(!w.asked.length, 'Read ahead: the user clicks: it waits'); await w.go(400); check(w.asked.length > 0, 'Read ahead: ... and goes on when he pauses'); }
  // the page behind an open window: the keyboard stays in the window, and what stands behind is not read out
  { const w = world(), mk = (id, more = {}) => ({id, attrs:{}, isConnected:true, getClientRects:()=>[1], closest:()=>null, contains(x) { return x === this || (this.kids || []).includes(x); }, hasAttribute(k) { return k in this.attrs; }, setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; }, querySelector() { return this.kids?.[0] || null; }, focus() { doc.activeElement = this; on.focusin({target:this}); }, ...more});
    const on = {}, a = mk('a'), b = mk('b'), x = mk('x'), y = mk('y'), page = mk('page-content', {kids:[a, b]}), win = mk('win', {kids:[x, y]}); let shown = false;
    const doc = {activeElement:a, getElementById:id=>id === 'page-content' ? page : null, querySelectorAll:()=>shown ? [win] : [], addEventListener:(e, f)=>{ on[e] = f; }}, H = w.S.behind(doc);
    b.focus(); check(doc.activeElement === b, 'Windows: with none open the keyboard goes where the user sends it'); shown = true; H.set(true); check('data-behind' in page.attrs && !('aria-hidden' in page.attrs), 'Windows: the page is marked; it is read out as long as the keyboard is still in it');
    y.focus(); check(page.attrs['aria-hidden'] === 'true' && doc.activeElement === y, 'Windows: the keyboard is in the window: the page behind is not read out any more'); a.focus(); check(doc.activeElement === y, 'Windows: the Tab key never walks out onto the page behind: it goes back to where it was');
    H.set(false); shown = false; a.focus(); check(doc.activeElement === a && !('data-behind' in page.attrs) && !('aria-hidden' in page.attrs), 'Windows: closed, the page is awake again');
    shown = true; b.focus(); check(doc.activeElement === x, 'Windows: a window that does not mark the page (Paste a code) keeps the keyboard as well'); }
  { const w = world(); w.S.typing(); const sent = [], mk = type => ({type, isConnected:true, dispatchEvent(e) { sent.push([this.type, e.type]); }}), a = mk('search'), b = mk('text'); let stopped = 0; const ev = (target, more = {}) => ({target, isTrusted:true, stopImmediatePropagation() { stopped++; }, ...more});
    w.on.input[0](ev(b)); check(!stopped, 'Search: only search fields are held'); w.on.input[0](ev(a)); w.on.input[0](ev(a)); w.on.input[0](ev(a)); check(stopped === 3 && !sent.length && w.later.length === 1, 'Search: three letters typed quickly are one search'); w.later[0](); await w.go(5); check(sent.length === 1, 'Search: ... right after the letter stands there', sent);
    w.on.input[0](ev(a, {isComposing:true})); check(stopped === 3, 'Search: a word that is being put together (Chinese, Japanese) is left alone'); w.on.input[0](ev(a)); w.on.keydown[0]({key:'Enter'}); check(sent.length === 2, 'Search: Enter brings it at once'); w.on.input[0](ev(a)); w.on.blur[0]({target:a}); check(sent.length === 3, 'Search: a field that is left at once loses nothing'); }
};
module.exports.spelled = spelled;
if (require.main === module) { let n = 0; module.exports({check:(ok, what, more)=>{ if (!ok) { console.error('FAIL', what, more ?? ''); process.exitCode = 1; } else n++; }}).then(()=>console.log(`PASS: smooth ${n} checks`)); }
