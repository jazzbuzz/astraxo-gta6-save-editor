'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// The Stats page itself (ui/stats-page.js), without a browser. engine/test_stats_page.py starts it and hands it the page of its
// small made-up save, edits, and what the engine says goes along with them; alone it takes the demo's page (ui/stats-demo.js).
//
//   node engine/test_stats_page.cjs
//
// 1 the words: ten languages, none missing, none left over      2 numbers as text and back, in both unit systems
// 3 what people type                                            4 what goes along: the same as in the engine
// 5 typing, Undo and Redo, Escape, what is sent                 6 the examples for empty runs
// 7 every page drawn in every language                          8 the rest of the stats and the search
// 9 the search bar each list has
const fs = require('fs'), path = require('path'), vm = require('vm');
const UI = path.join(__dirname, '..', 'ui'), file = name => fs.readFileSync(path.join(UI, name), 'utf8');
let ok = 0, bad = 0;
const check = (yes, what, more) => { if (yes) { ok++; return; } bad++; console.log('FAIL ' + what + (more === undefined ? '' : ': ' + JSON.stringify(more).slice(0, 600))); };

let given = {};
try { given = JSON.parse(fs.readFileSync(0, 'utf8') || '{}'); } catch { /* started by hand */ }

// ---- a window without a browser
const heard = {}, win = {addEventListener(name, f) { (heard[name] ||= []).push(f); }, innerHeight:900}, store = {};
const box = vm.createContext({window:win, document:{activeElement:null, body:{}, getElementById:()=>null}, localStorage:{getItem:k=>store[k] ?? null, setItem:(k, v)=>{ store[k] = v; }}, console, setTimeout, clearTimeout});
for (const name of ['i18n.js', 'locales.js', 'stats-page.locales.js', 'stats-demo.js', 'stats-page.js']) vm.runInContext(file(name), box, {filename:name});
const COPY = win.UI_COPY, LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'], page = given.page || win.SaveDemoStats.read;
const code = file('stats-page.js'), words = file('stats-page.locales.js'), app = file('app.js');

let lang = 'en', opened = 'SARC0001', busy = false, across = 1022, answer = async () => JSON.parse(JSON.stringify(page));
const painted = {}, place = id => ({id, clientWidth:across, scrollWidth:0, getBoundingClientRect:()=>({left:0, top:0, width:across, bottom:40}), querySelector:()=>null, querySelectorAll:()=>[]});
const root = {querySelector:s=>/^#(stats|ecat-pane-stats|sp-(tools|groups|body|tip|hero))$/.test(s) ? place(s.slice(1)) : null, querySelectorAll:()=>[]};
const t = key => COPY[lang]?.[key] ?? COPY.en[key] ?? key, esc = v => String(v ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[c]);
const asked = [], make = () => win.StatsPage({esc, icon:(name, cls = '')=>`<svg class="ico ${cls}"><path d="M0 0"/></svg>`, t, tv:(key, vars = {})=>String(t(key)).replace(/\{(\w+)\}/g, (m, k)=>vars[k] ?? m), money:v=>Number(v).toLocaleString('en-US'),
  skeleton:n=>'<div></div>'.repeat(n), render() {}, request:async (what, body)=>{ asked.push([what, body]); return answer(body); }, blocked:()=>busy, root, MOCK:false, lang:()=>lang, file:()=>opened, paint:(id, html)=>{ painted[id] = html; }, bar() {}});
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// a box the keyboard is in
const input = k => ({tagName:'INPUT', type:'text', id:'sp-x-' + k, dataset:{k, i:'0', action:'spBox'}, value:'', disabled:false, selectionStart:0, selectionEnd:0, select() {}, focus() {}, blur() {}, closest:s=>s === '#stats' ? place('stats') : s === '.sp-c' ? place('c') : null, querySelectorAll:()=>[]});
const type = (SP, k, text, leave = true) => { const el = input(k); SP.enter(el); el.value = text; SP.input(el); if (leave) SP.leave(el); return el; };
const press = (SP, action, data = {}) => SP.click(action, {dataset:data, blur() {}});
// HTML: every tag closed where it was opened, every id once, nothing that is no text
function broken(html) {
  const out = [], open = [], ids = new Set();
  for (const m of html.matchAll(/<(\/?)([a-z][a-z0-9]*)((?:\s[^<>"]*(?:"[^"]*"[^<>"]*)*)?)(\/?)>/gi)) {
    const [, end, tag, attrs, self] = m;
    if (end) { if (open.at(-1) !== tag) { out.push(`</${tag}> closes ${open.at(-1)}`); break; } open.pop(); continue; }
    const id = /\sid="([^"]*)"/.exec(attrs)?.[1];
    if (id !== undefined) { if (ids.has(id) || !id) out.push('id twice: ' + id); ids.add(id); }
    if (!self && !['input', 'col', 'br', 'path', 'rect', 'circle'].includes(tag)) open.push(tag);
  }
  if (open.length) out.push('left open: ' + open.join(' '));
  const wrong = /undefined|NaN|\[object|\bnull\b|\{n\}|Infinity/.exec(html);
  if (wrong) out.push('says ' + html.slice(Math.max(0, wrong.index - 60), wrong.index + 40));
  return out;
}

(async () => {
  // ---- 1 the words
  const T = vm.runInNewContext('(' + /const TEXT = (\{[\s\S]*?\n  \});/.exec(words)[1] + ')'), W = vm.runInNewContext('(' + /const WORDS = (\{[\s\S]*?\n  \});/.exec(words)[1] + ')');
  const holes = s => (String(s).match(/\{\w+\}/g) || []).sort().join();
  for (const [name, list] of [['text', T], ['word', W]]) for (const [key, row] of Object.entries(list)) {
    check(row.length === 10 && row.every(s=>typeof s === 'string' && s && s === s.trim() && !/ {2}/.test(s)), `1: ${name} ${key} has ten languages`, row);
    check(row.every(s=>holes(s) === holes(row[0])), `1: ${name} ${key}: the same places for numbers in every language`, row);
    check(row.slice(1, 5).every((s, i)=>s !== row[0] || /^[\d\W]+$/.test(s) || s.length < 5 || key === 'sp' + i) || name === 'word', `1: ${name} ${key} is translated`, row);
    check(!/[<>]/.test(row.join('')), `1: ${name} ${key} holds no HTML`);
  }
  const used = new Set([...(code + app).matchAll(/['"`](sp[A-Z][A-Za-z0-9]*|spN_[a-z]+)['"`]/g)].map(m=>m[1])), acts = new Set([...code.matchAll(/^    (sp[A-Z][A-Za-z0-9]*)[(:]/gm)].map(m=>m[1]));
  check(Object.keys(T).every(k=>used.has(k)), '1: no text is left over', Object.keys(T).filter(k=>!used.has(k)));
  check([...used].every(k=>T[k] || acts.has(k) || k === 'spW'), '1: every text the page asks for is there', [...used].filter(k=>!T[k] && !acts.has(k) && k !== 'spW'));
  const sent = new Set(['overview', 'other', 'onmap']);
  for (const g of page.groups) { sent.add(g.id); for (const b of g.tables) { if (!b.n) sent.add(b.id); for (const c of b.cols) if (typeof c === 'string') c.split('.').forEach(p=>sent.add(p)); for (const r of b.rows) if (!r.n) sent.add(r.id); } }
  for (const c of ['l', 'j', 'v']) sent.delete(c);
  check([...sent].every(k=>W[k]), '1: every word of the engine has its name', [...sent].filter(k=>!W[k]));
  check(Object.keys(W).every(k=>sent.has(k)), '1: no word is left over', Object.keys(W).filter(k=>!sent.has(k)));
  const shared = ['cxUndo', 'cxFAll', 'cxM_bronze', 'cxM_silver', 'cxM_gold', 'catMore', 'clQx', 'reviewTrial', ...new Set(page.groups.flatMap(g=>g.tables.flatMap(b=>b.rows.map(r=>r.d))).filter(Boolean).map(d=>'cxT_' + d))];
  check(LANGS.every(l=>shared.every(k=>typeof COPY[l][k] === 'string' && COPY[l][k])), '1: the words it borrows are there in ten languages', shared.filter(k=>!LANGS.every(l=>COPY[l][k])));
  check(LANGS.every(l=>COPY[l].errors?.stats_refused && COPY[l].spW), '1: the refusal has its words');

  const SP = make(), X = SP._try;
  check(SP.pane().includes('role="status"') && SP.count() === 0 && SP.body() === null, '5: while it loads: a line that says so, nothing picked');
  await X.load();
  check(same(asked.at(-1), ['stats', {slot:'SARC0001'}]) && X.state().D && !X.state().error, '5: it asks for the open save', asked.at(-1));
  const fields = page.f.map(a=>X.field(a[0]));

  // ---- 2 numbers as text and back
  for (const [name, how] of [['imperial', 'imperial'], ['metric', 'metric']]) {
    press(SP, 'spUnits', {v:how});
    const lost = [], drift = [];
    for (const f of fields) for (const v of [f.v, f.ex ?? f.v, 0]) {
      const text = X.say(v, f), back = X.read(text, f), near = Math.max(.0051, Math.abs(v) * 1e-6) * ({mps:1, dist:1, far:1610, kg:1}[f.unit] || 1);
      if (back.bad || Math.abs(back.v - v) > (f.whole ? (f.unit === 'ms' && (v >= 3600000 || (f.long && v >= 60000)) ? 999 : 0) : near * 10)) lost.push([f.k, f.unit, v, text, back]);
      else if (X.say(back.v, f) !== text) drift.push([f.k, v, text, X.say(back.v, f)]);
    }
    check(!lost.length, `2: ${name}: what a box shows can be typed`, lost.slice(0, 5));
    check(!drift.length, `2: ${name}: typed again it is the same text`, drift.slice(0, 5));
  }
  check(store['axo.statUnits'] === 'metric', '2: the units are kept for the next time');

  // ---- 3 what people type
  const F = (unit, more = {}) => ({k:'x', unit, raw:false, whole:['ms', 'n', 'pts', 'money'].includes(unit), most:page.most[unit] ?? 999999999, cap:Infinity, v:0, ...more});
  const says = (unit, list) => { for (const [text, want] of list) { const got = X.read(text, F(unit)); check(typeof want === 'string' ? got.bad === want : got.v !== undefined && Math.abs(got.v - want) <= Math.abs(want) * 1e-6, `3: ${unit} "${text}"`, [got, want]); } };
  says('ms', [['1:23.456', 83456], ['83.456', 83456], ['83,4', 83400], ['8', 8000], ['0', 0], ['0:19:417', 19417], ['1.23.456', 83456], ['2:05:10', 7510000], ['2:05:10.5', 7510500], ['1:5', 65000], ['90:00', 5400000], ['2h 5m 10s', 7510000], ['1h', 3600000],
    ['45s', 45000], ['1m 2.5s', 62500], ['750 ms', 750], ['.5', 500], [' 1:02.003 ', 62003], ['１：２３．４５６', 83456], ['abc', 'spBadTime'], ['1:2:3:4', 'spBadTime'], ['1:234', 'spBadTime'], [':', 'spBadTime'], ['', 'blank'], ['  ', 'blank'], ['-3', 'spBadLow'], ['9999999:00', 'spBadMost']]);
  says('n', [['1234', 1234], ['1,234', 1234], ['1.234', 1234], ['1 234', 1234], ['1,234,567', 1234567], ['1.234.567', 1234567], ['12k', 12000], ['1.5k', 1500], ['2m', 2000000], ['１２３', 123], ['0', 0], ['12.0', 12], ['12,5', 'spBadWhole'], ['1,23', 'spBadWhole'], ['1,2,3', 'spBadNumber'], ['x', 'spBadNumber'],
    ['1e5', 'spBadNumber'], ['--1', 'spBadLow'], ['9999999999', 'spBadMost'], ['12 apples', 'spBadNumber'], ['.', 'spBadNumber'], ["1'234", 1234]]);
  says('money', [['$1,234', 1234], ['$ 50', 50], ['5k', 5000], ['1,000,000', 1000000], ['$-5', 'spBadNumber'], ['-$5', 'spBadLow']]);
  press(SP, 'spUnits', {v:'imperial'});
  says('mps', [['100', 44.704], ['100 mph', 44.704], ['100mph', 44.704], ['160.9344 km/h', 44.704], ['10 m/s', 10], ['12,5', 5.588], ['5 kg', 'spBadNumber'], ['1,234.5', 551.87085]]);
  says('dist', [['100', 30.48], ['100 ft', 30.48], ['30.48 m', 30.48], ['1 mi', 1609.344], ['2 km', 2000], ['0,5', .1524]]);
  says('far', [['2', 3218.688], ['2 mi', 3218.688], ['2 km', 2000], ['500 m', 500]]);
  says('kg', [['10', 4.5359237], ['10 kg', 10], ['10 lbs', 4.5359237]]);
  says('pct', [['50', 50], ['50%', 50], ['101', 'spBadMost'], ['33,3', 33.3]]);
  says('mps', [['36 kmh', 10], ['36 kph', 10], ['0 mph', 0]]);
  says('dist', [['100 feet', 30.48], ['2 miles', 3218.688], ['100 yd', 91.44], ['3 lb', 'spBadNumber']]);
  says('kg', [['10 lb', 4.5359237], ['500 g', .5], ['16 oz', .45359237]]);
  says('pts', [['12k', 12000], ['1.234k', 1234], ['1.234', 1234], ['1.5m', 1500000]]);
  says('num', [['2.5', 2.5], ['2,5', 2.5], ['2k', 2000]]);
  says('s', [['75', 75], ['1:15', 75], ['1h', 3600], ['0:00:09', 9], ['15.6', 16], ['2m 5s', 125], ['12 kg', 'spBadTime']]);
  const writes = (what, list) => { for (const [unit, v, text, more = {}] of list) check(X.say(v, F(unit, more)) === text && X.say(v, F(unit, more), false) === text.replace(/(?<=\d) ?[a-z%][a-z/]*( \?)?$| \?$/, ''), `3: ${what}: ${unit} ${v} is written ${text}`, [X.say(v, F(unit, more)), X.say(v, F(unit, more), false)]); };
  const always = [['pct', 82.758, '82.76%'], ['num', 2.25, '2.3'], ['money', 1234567, '$1,234,567'], ['n', 1234567, '1,234,567'], ['pts', 0, '0'], ['s', 75, '1:15'], ['mps', 44.704, '44.70 m/s ?', {raw:true}], ['dist', 30.48, '30.48 m ?', {raw:true}],
    ['far', 3218.688, '3,218.7 m ?', {raw:true}], ['kg', 4.5359237, '4.54 kg ?', {raw:true}], ['ms', 60000, '1:00', {long:true}], ['ms', 59999, '0:59.999', {long:true}]];
  check(X.say(60000, F('ms', {long:true}), true, true) === '1:00' && X.say(61001, F('ms', {long:true}), true, true) === '1:01.001', '3: a typed whole minute needs no thousandths');
  writes('imperial', [['mps', 44.704, '100.0 mph'], ['dist', 30.48, '100.0 ft'], ['far', 3218.688, '2.00 mi'], ['kg', 4.5359237, '10.0 lb'], ['mps', 0, '0 mph'], ...always]);
  check(X.read('30 m', F('dist', {raw:true})).v === 30 && X.read('30', F('dist', {raw:true})).v === 30 && X.read('30 ft', F('dist', {raw:true})).bad === 'spBadNumber', '3: a guessed unit takes no other unit');
  press(SP, 'spUnits', {v:'metric'});
  writes('metric', [['mps', 44.704, '160.9 km/h'], ['dist', 30.48, '30.48 m'], ['far', 3218.688, '3.22 km'], ['kg', 4.5359237, '4.54 kg'], ...always]);
  says('dist', [['0,123', .123], ['1,23.5', 'spBadNumber'], ['5.', 5], [',5', .5], ['1234,567', 1234.567], ['1,234', 1234], ['1.234', 1.234], ['12 345,6', 12345.6], ['1,234,56', 'spBadNumber']]);
  says('mps', [['36', 10], ['36 km/h', 10], ['100 mph', 44.704]]);
  says('dist', [['12.5', 12.5], ['1.234,5', 1234.5], ['41 ft', 12.4968]]);
  says('far', [['2', 2000], ['1.5 mi', 2414.016]]);
  check(X.say(44.704, F('mps', {raw:true})) === '44.70 m/s ?' && X.read('44.70 m/s ?', F('mps', {raw:true})).v === Math.fround(44.7), '3: a guessed unit is never converted, and says so', [X.say(44.704, F('mps', {raw:true})), X.read('44.70 m/s ?', F('mps', {raw:true}))]);
  check([[0, '0:00.000'], [19417, '0:19.417'], [83456, '1:23.456'], [3599999, '59:59.999'], [3600000, '1:00:00'], [7510000, '2:05:10']].every(([v, text])=>X.say(v, F('ms')) === text), '3: times as the page writes them');
  check(X.say(83456, F('ms', {long:true})) === '1:23' && X.say(83456, F('ms', {long:true}), true, true) === '1:23.456' && X.say(45250, F('ms', {long:true})) === '0:45.250' && X.say(75, F('s')) === '1:15' && X.say(3600, F('s')) === '1:00:00', '3: how long something took: whole seconds from a minute on, thousandths only when they are typed');
  press(SP, 'spUnits', {v:'imperial'});

  // ---- 4 what goes along
  (given.cases || []).forEach((edits, i)=>{
    SP.clear();
    for (const [k, v] of edits) X.state().P.set(k, {v:X.field(k).whole ? v : Math.fround(v), text:null});
    const got = Object.fromEntries(X.follow()), want = given.answers[i], wrong = [...new Set([...Object.keys(got), ...Object.keys(want)])].filter(k=>got[k] !== want[k]);
    check(!wrong.length, `4: case ${i + 1} (${edits.length} typed): the page and the engine agree`, wrong.slice(0, 4).map(k=>[k, 'page', got[k], 'engine', want[k]]));
  });
  if (given.cases) check(given.answers.filter(a=>Object.keys(a).length).length > given.cases.length - 3, '4: in nearly every case something goes along', given.answers.map(a=>Object.keys(a).length));
  SP.clear();

  // ---- 5 typing
  const [L, J, TOTAL] = ['.b3634b85', '.25350e5c', '.5b5eeffe'], pair = fields.find(f=>f.k.endsWith(TOTAL) && f.both === '+' && f.unit === 'n' && f.v > 50 && X.field(f.k.slice(0, 17) + L)?.v > 5), a = X.field(pair.k.slice(0, 17) + L), j = X.field(pair.k.slice(0, 17) + J);
  let el = type(SP, a.k, String(a.v + 7), false);
  check(SP.count() === 1 && same(SP.body(), {set:[{k:a.k, from:a.v, to:a.v + 7}]}), '5: a number typed is one change, with the number it replaces', SP.body());
  check(X.auto().get(pair.k) === pair.v + 7, '5: the Total goes along while you type', X.auto().get(pair.k));
  check(X.state().back.length === 0, '5: while you type it is no step of Undo yet');
  SP.leave(el);
  check(X.state().back.length === 1 && X.state().P.get(a.k).text === null, '5: the box left: one step, the number as the page writes it');
  press(SP, 'spBack');
  check(SP.count() === 0 && SP.body() === null && X.auto().size === 0 && X.state().next.length === 1, '5: Undo takes it back, with what went along');
  press(SP, 'spNext');
  check(same(SP.body(), {set:[{k:a.k, from:a.v, to:a.v + 7}]}) && X.auto().get(pair.k) === pair.v + 7, '5: Redo brings it again');
  type(SP, a.k, '');
  check(SP.count() === 0 && !X.state().P.size, '5: an emptied box goes back to the number of the save');
  type(SP, a.k, X.say(a.v, a));
  check(SP.count() === 0 && !X.state().P.size, '5: the same number typed again changes nothing');
  const changedN = () => Number(/data-v="changed"[^>]*>[^<]*<b>([\d,]+)<\/b>/.exec(SP.pane())?.[1]);
  el = type(SP, a.k, '', false);
  check(changedN() === 0, '5: an empty box, while you are in it, is no change'); SP.leave(el);
  type(SP, a.k, String(a.v + 7));
  check(t('spBadN').split('{n}')[0].length > 5 && !SP.review().includes(t('spBadN').split('{n}')[0]), '5: with right numbers only, Review does not speak of wrong ones', SP.review());
  type(SP, pair.k, 'nonsense');
  check(X.auto().get(pair.k) === pair.v + 7 && SP.count() === 1, '5: a wrong text in the Total does not hold it back', X.auto().get(pair.k));
  SP.clear();
  type(SP, a.k, 'nonsense');
  check(changedN() === 1, '5: a wrong text stands among the changed ones, so that it is found again', changedN());
  check(SP.count() === 0 && SP.body() === null && X.state().P.get(a.k).bad === 'spBadNumber' && SP.review().includes('1'), '5: a text that is no number is not sent, and Review says so', SP.review());
  type(SP, j.k, String(j.v + 1));
  check(same(SP.body(), {set:[{k:j.k, from:j.v, to:j.v + 1}]}), '5: ... and does not stop the others', SP.body());
  SP.clear();
  const copies = fields.filter(f=>f.twin && f.map !== null), right = copies.find(f=>f.map === f.v && f.v), other = copies.find(f=>f.map !== f.v);
  type(SP, right.k, X.say(right.v, right));
  check(SP.count() === 0 && !X.state().P.size, '5: a race whose map is right: the same number typed again changes nothing');
  type(SP, other.k, X.say(other.v, other));
  check(same(SP.body(), {set:[{k:other.k, from:other.v, to:other.v}]}), '5: ... one whose map says something else: it goes to the map too', SP.body());
  SP.clear(); press(SP, 'spGroup', {g:'times'});
  const marks = kind => (SP.pane().match(new RegExp(`class="sp-map ${kind}"`, 'g')) || []).length;
  check(marks('off') === copies.filter(f=>f.map !== f.v).length && marks('off') > 0 && marks('ok') === copies.filter(f=>f.map === f.v).length, '5: ... and the list marks it', [marks('off'), marks('ok'), copies.length]);
  SP.clear();
  type(SP, a.k, String(a.v + 7)); type(SP, pair.k, X.say(pair.v, pair));
  check(SP.count() === 2 && !X.auto().size && same(SP.body().set[1], {k:pair.k, from:pair.v, to:pair.v}), '5: the old Total typed again stays as it is, whatever goes along', SP.body());
  press(SP, 'spUndo', {k:a.k});
  check(SP.count() === 0 && !X.state().P.size, '5: ... until nothing would change it any more', [...X.state().P]);
  SP.clear();
  el = type(SP, a.k, '5', false);
  box.document.activeElement = el; SP.leave(el); el.value = '51'; SP.enter(el); SP.input(el); box.document.activeElement = null;
  check(X.state().P.get(a.k).text === '51' && X.state().at.was === undefined && !X.state().back.length, '5: another window and back: the box goes on where it was');
  let stopped = 0;
  const hit = (key, more = {}) => SP.key({key, target:el, preventDefault() { stopped++; }, ...more});
  check(hit('z', {ctrlKey:true}) === false && !stopped, '5: Ctrl+Z while a box is typed in is the box’s own');
  check(hit('Escape') === true && stopped === 1 && !X.state().P.size, '5: Escape: the number the box had');
  check(hit('a') === false && hit('5') === false && hit('Tab') === false && stopped === 1, '5: other keys are left alone');
  type(SP, a.k, String(a.v + 7));
  check(hit('z', {ctrlKey:true}) === true && SP.count() === 0 && hit('y', {ctrlKey:true}) === true && SP.count() === 1 && hit('Z', {ctrlKey:true, shiftKey:true}) === true && SP.count() === 1, '5: Ctrl+Z, Ctrl+Y and Ctrl+Shift+Z between the boxes', SP.count());
  const beside = (key, target = box.document.body) => { let no = 0; heard.keydown[0]({key, ctrlKey:true, target, preventDefault() { no++; }}); return no; };
  check(beside('z') === 1 && SP.count() === 0 && beside('y') === 1 && SP.count() === 1 && beside('z', el) === 0 && SP.count() === 1, '5: ... and after a click beside the boxes; what happens in the page is app.js’s to hand on', SP.count());
  check(!SP.input({tagName:'INPUT', dataset:{}, value:'1', closest:()=>null}) && !SP.leave({tagName:'INPUT', dataset:{money:'x'}}) && !SP.click('other', {dataset:{}}) && !SP.change({dataset:{}, tagName:'SELECT'}), '5: what belongs to other pages is not taken');
  SP.clear();
  const listed = id => X.tables().find(b=>b.id === id).rows, twins = listed('ranges').filter((r, i, q)=>q.some(z=>z !== r && z.n === r.n)).slice(0, 2), series = listed('races').find(r=>r.id === 'series');
  for (const r of twins) type(SP, r.c[0], X.field(r.c[0]).unit === 'ms' ? '0:41.5' : '4150');
  type(SP, series.c[0], '777');
  check(twins.length === 2 && twins[0].d !== twins[1].d && twins.every(r=>SP.review().includes(esc(`${r.n}, ${t('cxT_' + r.d)} (`))) && SP.review().includes(esc(`, ${series.s} (`)), '5: a name a list has more than once: Review says which one', SP.review());
  type(SP, a.k, String(a.v + 7)); check(SP.review().split(esc(X.say(a.v + 7, a))).length === 2 && !SP.review().includes(', undefined'), '5: ... the others stay as short as they are', SP.review());
  SP.clear();
  const off = fields.find(f=>f.twin && f.map !== null && f.map !== f.v);
  if (off) {
    press(SP, 'spMap', {k:off.k});
    check(same(SP.body(), {set:[{k:off.k, from:off.v, to:off.v}]}), '5: the number of the stats put on the map too: sent as it is', SP.body());
    press(SP, 'spBack');
  }
  check(!!off, '5: the page has a race whose map shows another number');
  busy = true; el = type(SP, a.k, '5');
  press(SP, 'spFill');
  check(SP.count() === 0, '5: nothing changes while a job runs'); busy = false; SP.clear();
  type(SP, a.k, String(a.v + 7)); opened = 'SARC0002';
  check(SP.count() === 0 && SP.body() === null && SP.review() === '', '5: another save open: nothing of this one is sent'); opened = 'SARC0001'; SP.clear();

  // ---- 6 the examples
  const gaps = fields.filter(f=>f.gap), empty = X.runs().filter(X.open).length;
  check(empty > 5 && X.runs().filter(q=>!q.gap).length > 5, '6: the save has runs with and without a number', [empty, X.runs().length]);
  press(SP, 'spFill');
  check(X.runs().filter(X.open).length === 0 && gaps.every(f=>(X.state().P.get(f.k)?.v ?? X.auto().get(f.k)) > 0 || !f.ex), '6: every finished run has a number now', gaps.filter(f=>!(X.state().P.get(f.k)?.v ?? X.auto().get(f.k))).slice(0, 5));
  check(X.state().back.length === 1 && SP.body().set.every(s=>s.to !== s.from) && fields.filter(f=>f.v && !f.gap).every(f=>!X.state().P.has(f.k)), '6: in one step, and only where nothing was');
  if (given.filled) check(same(Object.fromEntries(SP.body().set.map(s=>[s.k, s.to]).sort()), given.filled), '6: the same numbers as the engine’s own examples');
  type(SP, SP.body().set[0].k, X.say(X.field(SP.body().set[0].k).ex, X.field(SP.body().set[0].k)));
  check(X.state().back.length === 1, '6: an example typed again is still the example');
  press(SP, 'spUnfill');
  check(SP.count() === 0 && !X.state().P.size, '6: the examples can be taken out together');
  const run = X.runs().find(X.open), at = {t:run.r.tb.id, r:String(run.r.i)};
  press(SP, 'spFillR', at); check(!X.open(run) && SP.count() > 0, '6: one row'); press(SP, 'spUndoR', at); check(X.open(run) && SP.count() === 0, '6: ... and back');
  press(SP, 'spFillT', at); check(X.runs().filter(q=>q.r.tb === run.r.tb && X.open(q)).length === 0 && X.runs().some(X.open), '6: one table'); press(SP, 'spUndoT', at); check(SP.count() === 0, '6: ... and back');
  SP.change({dataset:{sp:'go'}, checked:true, tagName:'INPUT'});
  check(SP.count() === 0 && same(SP.body(), {fill:true}) && SP.review() !== '', '6: the switch alone is no change, but goes with the others', [SP.body(), SP.review()]);
  SP.clear(); check(SP.body() === null, '6: Undo all turns it off');

  // ---- 7 every page in every language
  const names = ['overview', ...page.groups.map(g=>g.id)], boxes = {};
  for (lang of LANGS) {
    const wrong = [];
    for (const g of names) {
      press(SP, 'spGroup', {g});
      const html = SP.pane(), errors = broken(html);
      if (errors.length) wrong.push([g, errors.slice(0, 3)]);
      const labels = [...html.matchAll(/<input type="text"[^>]*aria-label="([^"]*)"/g)].map(m=>m[1]);
      if (labels.some(s=>!s) || (g !== 'overview' && new Set(labels).size !== labels.length)) wrong.push([g, 'boxes with the same name', labels.find((s, i)=>!s || labels.indexOf(s) !== i)]);
      if ((boxes[g] ??= labels.length) !== labels.length) wrong.push([g, 'another number of boxes']);
    }
    press(SP, 'spFill'); press(SP, 'spShow', {v:'changed'});
    const html = SP.pane(), list = SP.review();
    if (broken(html).length || broken('<ul>' + list + '</ul>').length || !list.includes('<li>')) wrong.push(['changed', broken(html).slice(0, 3), broken('<ul>' + list + '</ul>').slice(0, 3)]);
    press(SP, 'spShow', {v:'empty'}); if (!SP.pane().includes(esc(t('spNoEmpty')))) wrong.push('nothing empty');
    press(SP, 'spBack'); press(SP, 'spShow', {v:'empty'}); if (broken(SP.pane()).length || !SP.pane().includes('nil')) wrong.push('the empty ones');
    check(!wrong.length, `7: ${lang}: every group, the empty and the changed ones`, wrong);
    SP.clear();
  }
  lang = 'en';
  check(Object.values(boxes).every(n=>n > 0), '7: every group has boxes', boxes);
  press(SP, 'spGroup', {g:'overview'}); check(boxes.overview === 12, '7: the overview has its twelve records', boxes.overview);
  const seen = new Set();
  for (const g of page.groups.map(q=>q.id)) {
    press(SP, 'spGroup', {g});
    for (let i = 0; i < 12; i++) { const at = [...SP.pane().matchAll(/data-action="spMore" data-t="([^"]*)"/g)].map(m=>m[1]); if (!at.length) break; at.forEach(b=>press(SP, 'spMore', {t:b})); }
    for (const m of SP.pane().matchAll(/<input type="text" id="sp-[a-z]+-([0-9a-f.]+)"/g)) seen.add(m[1]);
  }
  check(fields.every(f=>seen.has(f.k)), '7: every number of the page has its box ("Show more" to the end)', [fields.length, seen.size]);
  const sorted = page.groups.flatMap(g=>g.tables).find(b=>b.id === 'ranges');
  if (sorted) {
    press(SP, 'spGroup', {g:'ranges'});
    const col = () => [...SP.pane().matchAll(/<input type="text" id="sp-ranges-[^"]*" data-action="spBox" data-k="([^"]*)" data-i="0"/g)].map(m=>X.field(m[1]));
    press(SP, 'spSort', {t:'ranges', c:'0'}); const up = col(), n = up.findIndex(f=>f.unit !== 'ms' || !f.v), zero = up.findIndex(f=>!f.v);
    check(up.slice(0, n).every((f, i)=>!i || f.v >= up[i - 1].v) && up.slice(n, zero < 0 ? undefined : zero).every((f, i, q)=>f.unit === 'pts' && (!i || f.v <= q[i - 1].v)) && up.slice(zero).every(f=>!f.v), '7: sorted: the quickest time first, then the highest score, then the empty ones');
    press(SP, 'spSort', {t:'ranges', c:'0'}); press(SP, 'spSort', {t:'ranges', c:'0'});
    check(SP.pane().includes('sp-part'), '7: the third press puts the order back');
  }
  // a number too long for its box gets smaller (the box says how wide it is), and what is typed never changes how a list is laid out
  SP.clear(); press(SP, 'spGroup', {g:page.groups.find(g=>g.tables.some(b=>b.rows.some(r=>r.c.some(c=>c != null && page.f[c][0] === a.k)))).id});
  const cell = () => (new RegExp(`<span class="(sp-c [^"]*)" data-c="${a.k.replace('.', '\\.')}"([^>]*)>`).exec(SP.pane()) || []).slice(1), laid = () => (SP.pane().match(/<table class="[^"]*"/g) || []).join();
  type(SP, a.k, '7'); const small = cell(), plan = laid(); type(SP, a.k, '123456789'); const big = cell();
  check(small.length === 2 && !/fit|--w/.test(small.join()) && / fit$/.test(big[0]) && /style="--w:5\.69;--o:[\d.]+"/.test(big[1]), '7: a number too long for its box gets smaller', [small, big]);
  check(/ three"/.test(plan) && laid() === plan, '7: ... and three columns stay three', [plan, laid()]);
  SP.clear();
  // a long table with few columns takes the whole width, in halves side by side: row 1 left, row 2 right, row 3 left ..., so it only ever grows at its end; a narrow page has one
  const card = (g, b) => { press(SP, 'spGroup', {g}); const s = SP.pane().split('<section class="sp-card ').find(q=>q.includes(`id="sp-t-${b.id}"`)) || '';
    const parts = s.split('<table').slice(1).map(p=>p.split('<tr').slice(1).map(r=>[Number(/^ data-n="(\d+)"/.exec(r)?.[1] ?? -1), /data-k="([^"]+)" data-i="0"/.exec(r)?.[1]]).filter(r=>r[1]));
    return {way:s.split(/[ "]/)[0], tables:parts.length, heads:s.split('<thead').length - 1, across:parts.every((p, i)=>p.every(([n], j)=>parts.length < 2 ? n < 0 : n % parts.length === i && (!j || n > p[j - 1][0]))), ks:parts.length < 2 ? (parts[0] || []).map(r=>r[1]) : parts.flat().sort((a, b)=>a[0] - b[0]).map(r=>r[1])}; };
  const cut = page.groups.flatMap(g=>g.tables.map(b=>[g.id, b])).filter(([, b])=>b.id !== 'trials' && [2, 3].includes(b.cols.length) && b.rows.length > 22), column = b => b.rows.filter(r=>r.c[0] != null).map(r=>page.f[r.c[0]][0]);
  for (const [g, b] of cut) {
    const part = q => q.across && q.ks.length > 15 && same(q.ks, column(b).slice(0, q.ks.length)) && (q.ks.length === column(b).length || b.rows.length > 60);
    across = 1022; const two = card(g, b); check(two.way === 'halves' && two.tables === 2 && two.heads === 2 && part(two), `7: ${b.id}: two halves, each with its head, read across, every row once and in order`, {...two, ks:two.ks.length});
    across = 1600; const three = card(g, b); check(three.tables === 3 && three.heads === 3 && part(three), `7: ${b.id}: three parts on a very wide page`, {...three, ks:three.ks.length});
    across = 700; const one = card(g, b); check(['half', 'wide'].includes(one.way) && one.tables === 1 && same(one.ks, column(b).slice(0, one.ks.length)), `7: ${b.id}: one table on a narrow page`, one.tables); across = 1022;
    press(SP, 'spSort', {t:b.id, c:'0'}); const turned = card(g, b), v = turned.ks.map(k=>X.field(k).v); check(turned.across && v.length > 15 && v.every((q, i)=>!i || q <= v[i - 1]) && v[0] === Math.max(...column(b).map(k=>X.field(k).v)), `7: ${b.id}: sorted, read across too`, v); press(SP, 'spSort', {t:b.id, c:'0'}); press(SP, 'spSort', {t:b.id, c:'0'});
  }
  check(cut.length > 0, '7: the page has long tables');
  // a name from a save is text, never HTML
  const few = JSON.parse(JSON.stringify(page)), spot = k => few.f.find(x=>x[0] === k); spot(pair.k)[1] = 2; spot(a.k)[1] = 10;
  answer = async () => few; const Few = make(); await Few._try.load(); type(Few, a.k, '0');
  check(Few._try.auto().get(pair.k) === 0, '5: a sum never goes below 0', Few._try.auto().get(pair.k));
  const evil = make(), page2 = JSON.parse(JSON.stringify(page)); page2.groups.find(g=>g.id === 'ranges').tables[0].rows[0].n = '<img src=x onerror=alert(1)>'; page2.groups.find(g=>g.id === 'ranges').tables[0].rows[0].s = '"><script>';
  answer = async () => page2; await evil._try.load(); press(evil, 'spGroup', {g:'ranges'});
  check(!/<img|<script/.test(evil.pane()) && evil.pane().includes('&lt;img'), '7: names are shown as text'); answer = async () => JSON.parse(JSON.stringify(page));

  await X.load(); await X.load();
  check(X.tables().length === page.groups.flatMap(g=>g.tables).length && X.runs().length === new Set(X.runs().map(q=>q.ks.join())).size, '7: read again: every table still once', X.tables().length);

  // ---- 8 the rest, and the search
  const rest = win.SaveDemoStats.find;
  answer = async body => body.find === undefined ? JSON.parse(JSON.stringify(page)) : {total:rest.total, start:body.from, rows:body.from ? rest.rows.slice(0, 5).map((r, i)=>({...r, n:r.n + ' ' + i})) : rest.rows, f:rest.f};
  const later = () => new Promise(r=>setTimeout(r, 5));
  press(SP, 'spGroup', {g:'other'}); SP.pane(); await later();
  check(same(asked.at(-1), ['stats', {slot:'SARC0001', find:'', from:0}]) && SP.pane().includes(esc(rest.rows[0].n)) && !broken(SP.pane()).length, '8: everything else is asked for when it is opened', [asked.at(-1), broken(SP.pane())]);
  const one = rest.f[rest.rows[0].c.find(c=>c != null)], f1 = X.field(one[0]);
  type(SP, f1.k, X.say(f1.v ? 0 : 1, f1));
  check(SP.count() === 1 && SP.body().set[0].k === f1.k && SP.review().includes(esc(rest.rows[0].n)), '8: ... and can be changed like the others', [SP.body(), SP.review()]);
  press(SP, 'spMore', {t:'other'}); await later();
  check(same(asked.at(-1)[1], {slot:'SARC0001', find:'', from:rest.rows.length}) && SP.count() === 1, '8: Show more asks for the next ones');
  SP.clear();
  const find = q => X.hits(q).map(r=>r.tb.id + ':' + (r.n || r.id));
  check(find('highjump').length === 0 && find('highest stunt jump')[0] === 'records:highjump' && find('stunt jump').length > 3, '8: the search finds names', find('highest stunt jump'));
  check(find('combat headshots').some(s=>s === 'fight:headshots') && find('zzzz').length === 0, '8: ... and a group’s name with them');
  lang = 'de'; check(find(COPY.de.spW.headshots).some(s=>s === 'fight:headshots') && find('headshots').length > 0, '8: ... in the language of the page and in English'); lang = 'en';

  // ---- 9 the search bar each list has
  const Z = make(), Y = Z._try, plain = s => s.replace(/<[^>]*>/g, ''); await Y.load();
  const bar = (t, text) => ({tagName:'INPUT', type:'search', id:'sp-f-' + t, dataset:{sp:'f', t}, value:text, closest:s=>s === '#stats' ? place('stats') : null, focus() {}});
  const key9 = (el, key) => { let stopped = false; return Z.key({key, target:el, preventDefault() { stopped = true; }}) === true && stopped; };
  const list9 = t => { const s = (Z.pane().split('<section class="sp-card ').find(q=>q.includes(`id="sp-t-${t}"`)) || '').split('</section>')[0]; return {s, names:[...s.matchAll(/<span class="sp-n"><b>([\s\S]*?)<\/b>/g)].map(m=>m[1]), rows:s.split('data-i="0"').length - 1, typed:/ data-sp="f"[^>]* value="([^"]*)"/.exec(s)?.[1], hit:plain(/<span class="sp-hit"[^>]*>([\s\S]*?)<button/.exec(s)?.[1] || ''), fills:Number(/data-action="spFillT"[\s\S]*?<b[^>]*>([\d,]+)</.exec(s)?.[1] || 0)}; };
  const look9 = (t, text) => { const el = bar(t, text); check(Z.input(el) === true && key9(el, 'Enter'), '9: the search bar takes the letters and Enter'); return list9(t); };
  const has = [];
  for (const g of page.groups) { press(Z, 'spGroup', {g:g.id}); const html = Z.pane(); for (const b of g.tables) has.push([b.id, b.rows.length, html.includes(` id="sp-f-${b.id}"`)]); }
  check(has.every(([, n, yes])=>yes === n >= 8) && has.some(q=>q[2]) && has.some(q=>!q[2]), '9: every list with eight rows or more has one, a shorter one has none', has.filter(([, n, yes])=>yes !== n >= 8));
  press(Z, 'spGroup', {g:'ranges'});
  const run9 = Y.runs().filter(Y.open).find(q=>q.r.tb.id === 'ranges'), word9 = run9.r.n.split(' ')[0].toLowerCase(), all9 = run9.r.tb.rows, want9 = all9.filter(r=>r.n.toLowerCase().includes(word9)), runs9 = Y.runs().filter(q=>q.r.tb === run9.r.tb && Y.open(q)), here9 = runs9.filter(q=>want9.includes(q.r));
  let got9 = list9('ranges');
  check(got9.names.length === all9.length && !got9.hit && !got9.s.includes('<mark>') && got9.fills === runs9.length, '9: nothing typed: the whole list, nothing lit', [got9.names.length, all9.length, got9.hit, got9.fills, runs9.length]);
  got9 = look9('ranges', word9);
  check(want9.length < all9.length && same(got9.names.map(plain), want9.map(r=>esc(r.n))) && got9.hit === `${want9.length} / ${all9.length}` && got9.typed === word9 && !broken(got9.s.slice(got9.s.indexOf('>') + 1)).length, `9: "${word9}": only the ranges with that word, and how many of how many`, {...got9, s:broken(got9.s.slice(got9.s.indexOf('>') + 1))});
  check(got9.names.every(n=>/<mark>[^<]+<\/mark>/.test(n) && /<mark>([^<]+)</.exec(n)[1].toLowerCase() === word9), '9: the letters looked for are lit', got9.names.slice(0, 3));
  check(here9.length && here9.length < runs9.length && got9.fills === here9.length, '9: "Fill empty" counts only the rows the list shows', [got9.fills, here9.length, runs9.length]);
  press(Z, 'spFillT', {t:'ranges'}); check(!here9.some(Y.open) && runs9.filter(Y.open).length === runs9.length - here9.length && list9('ranges').fills === 0, '9: ... and fills only those', runs9.filter(Y.open).length);
  const other9 = runs9.find(q=>!here9.includes(q)), typed9 = Z.count(); type(Z, other9.ks[0], Y.say(Y.field(other9.ks[0]).ex, Y.field(other9.ks[0])));
  press(Z, 'spUndoT', {t:'ranges'}); check(Z.count() === 1 && typed9 > 1 && Z.body().set[0].k === other9.ks[0] && here9.every(Y.open), '9: its Undo leaves what the list does not show', Z.body());
  press(Z, 'spBack'); press(Z, 'spBack'); check(list9('ranges').typed === '' && list9('ranges').names.length === all9.length, '9: Undo of a number the list does not show: the whole list again, so it can be seen', list9('ranges').typed); Z.clear();
  const venue9 = all9.at(-1), two9 = `${t('cxT_' + venue9.d)} ${venue9.s.split(' ')[0]}`; got9 = look9('ranges', two9);
  check(same(got9.names.map(plain), all9.filter(r=>r.d === venue9.d && r.s.includes(venue9.s.split(' ')[0])).map(r=>esc(r.n))), `9: "${two9}": the difficulty and the place count too, in any order`, got9.names);
  lang = 'de'; got9 = look9('ranges', t('cxT_' + venue9.d)); check(got9.names.length === all9.filter(r=>r.d === venue9.d).length && look9('ranges', word9.toUpperCase()).names.length === want9.length, '9: ... in the language of the page, large or small letters', got9.hit); lang = 'en';
  press(Z, 'spSort', {t:'ranges', c:'2'}); got9 = look9('ranges', word9); const high9 = [...got9.s.matchAll(/data-k="([^"]+)" data-i="2"/g)].map(m=>Y.field(m[1]).v);
  check(got9.names.length === want9.length && high9.every((v, i)=>!i || v <= high9[i - 1]), '9: sorted and searched at once', high9); press(Z, 'spSort', {t:'ranges', c:'2'}); press(Z, 'spSort', {t:'ranges', c:'2'});
  got9 = look9('ranges', 'qqqq');
  check(!got9.rows && got9.hit === `0 / ${all9.length}` && got9.s.includes(esc(t('spNone'))) && got9.s.includes('data-action="spAll"') && got9.typed === 'qqqq' && !broken(got9.s.slice(got9.s.indexOf('>') + 1)).length, '9: nothing found: a line that says so, the bar stays', got9);
  press(Z, 'spAll', {t:'ranges'}); check(/id="sp-q" data-sp="q" value="qqqq"/.test(Z.pane()) && !Z.pane().includes('data-sp="f"'), '9: ... and a button that looks for it in all stats');
  press(Z, 'spGroup', {g:'ranges'}); check(list9('ranges').typed === '' && list9('ranges').names.length === all9.length, '9: another group and back: the whole list');
  const slow9 = bar('ranges', word9); Z.input(slow9); check(list9('ranges').typed === word9 && painted['sp-body'] !== undefined, '9: the letters stand there at once'); painted['sp-body'] = ''; await new Promise(r=>setTimeout(r, 110)); check(painted['sp-body'].includes('<mark>'), '9: without Enter the list follows by itself');
  check(key9(slow9, 'Escape') && slow9.value === '' && list9('ranges').names.length === all9.length && !Z.key({key:'Escape', target:slow9, preventDefault() {}}), '9: Escape: the whole list again; once more is not ours');
  const cut9 = b => { press(Z, 'spGroup', {g:b.gid}); return list9(b.id).s.includes('spMore'); }, long9 = Y.tables().find(b=>b.cols.length === 1 && cut9(b)) || Y.tables().find(cut9);
  if (long9) {
    cut9(long9); const few = list9(long9.id).names.length, before = ['a', 'e', 'o', 'n'].map(q=>[q, Y.hits(q, long9).length]).sort((a, b)=>b[1] - a[1])[0];
    got9 = look9(long9.id, before[0]); check(few < long9.rows.length && got9.hit === `${before[1]} / ${long9.rows.length}` && (got9.names.length === before[1] || got9.s.includes('data-action="spMore"')), '9: a long list: the count is of the whole list, not of the rows drawn', [few, got9.names.length, got9.hit]);
    for (let i = 0; i < 9 && list9(long9.id).s.includes('spMore'); i++) press(Z, 'spMore', {t:long9.id});
    check(list9(long9.id).names.length === before[1], '9: ... and "Show more" brings the rest of what was found', [list9(long9.id).names.length, before]);
  }
  check(!!long9 || !given.page, '9: the page has a list with "Show more"');
  answer = async () => page2; const evil9 = make(); await evil9._try.load(); press(evil9, 'spGroup', {g:'ranges'}); const el9 = bar('ranges', 'img'); evil9.input(el9); evil9.key({key:'Enter', target:el9, preventDefault() {}});
  check(!/<img|<script/.test(evil9.pane()) && evil9.pane().includes('&lt;<mark>img</mark> src=x'), '9: a lit name is still text, never HTML');
  let wait9 = null; answer = async body => { if (body.find) await new Promise(r=>{ wait9 = r; }); return body.find ? {total:3, start:0, rows:rest.rows.slice(0, 3), f:rest.f} : {total:rest.total, start:0, rows:rest.rows, f:rest.f}; };
  press(Z, 'spGroup', {g:'other'}); Z.pane(); await later(); const full9 = list9('other').names.length, say9 = bar('other', ' ' + rest.rows[0].n.split(/[ :]/)[0].toLowerCase()); Z.input(say9); key9(say9, 'Enter');
  check(same(asked.at(-1)[1], {slot:'SARC0001', find:say9.value.trim(), from:0}) && list9('other').names.length === full9 && /^wide seek old"/.test(list9('other').s), '9: "Everything else" asks for the words; the rows stay, paler, until the answer is there', [asked.at(-1), list9('other').s.slice(0, 60)]);
  wait9(); await later(); got9 = list9('other'); check(got9.names.length === 3 && got9.hit === `3 / ${page.others.toLocaleString('en-US')}` && got9.names[0].includes('<mark>') && /^wide seek"/.test(got9.s), '9: ... then what was found, with the count of all of them', got9);
  type(Z, Y.field(rest.f[rest.rows[0].c.find(c=>c != null)][0]).k, '7'); press(Z, 'spShow', {v:'changed'}); check(Z.pane().includes('id="sp-t-other"') && !Z.pane().includes('data-sp="f"'), '9: the few that were changed need none');

  answer = async () => { throw new Error('offline'); };
  SP.reset(); SP.pane(); await later();
  check(SP.pane().includes('data-action="spRetry"') && SP.count() === 0 && !broken(SP.pane()).length, '8: a save that cannot be read: a line and a button to try again');

  console.log(`${bad ? 'FAIL' : 'PASS'} the page: ${ok} passed, ${bad} failed`);
  process.exit(bad ? 1 : 0);
})().catch(e=>{ console.log('FAIL ' + (e?.stack || e)); process.exit(1); });
