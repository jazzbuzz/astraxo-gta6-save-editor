'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// Stats (Trial, 2026-12-23): every number the game keeps about the story, each in a box of its own to type in.
//   POST /api/stats {slot}               the page's groups, tables and numbers (engine/stats_page.py read), when the tab opens
//   POST /api/stats {slot, find, from}   the save's other stats by their English name (find)
// app.js gives its helpers (ctx), draws pane() in the category and sends body() as /api/patch's 'stats' (stats_page.apply).
// Typing draws only what changes: the box, the numbers that go along (follow() works out the same links as the engine's
// _follow) and the counts, so nothing jumps and the keyboard stays in the box. Words: ui/stats-page.locales.js. Looks:
// ui/stats-page.css, over the Completion page's (.cx in catalog.css).
window.StatsPage = ctx => {
  const {esc, icon, t, tv, money, root} = ctx;
  const x = (key, vars) => esc(tv(key, vars));
  const w = id => t('spW')?.[id] || '';
  const $ = sel => root.querySelector(sel), $$ = sel => [...root.querySelectorAll(sel)];

  // ---- one save's numbers
  const LUCIA = '.b3634b85', JASON = '.25350e5c', TOTAL = '.5b5eeffe';       // the end of a key: whose number it is
  const WHOLE = new Set(['ms', 's', 'n', 'pts', 'money']);
  const RUNS = new Set(['times', 'ranges', 'races', 'stunts']);              // times of a run: to the thousandth, however long
  const PIC = {overview:'star', times:'clock', ranges:'ammo', races:'car', stunts:'bolt', sports:'pulse', nature:'boat', driving:'bike',
    combat:'weapon', wanted:'siren', money:'money', life:'heart', other:'list'};
  // the overview's records: table, row, column
  const BEST = [['drive', 'speed', 'v'], ['records', 'farjump', 'v'], ['records', 'highjump', 'v'], ['records', 'mostflips', 'v'],
    ['fight', 'farkill', 't'], ['fight', 'killstreak', 't'], ['fight', 'headstreak', 't'], ['tricks', 'wheelie', 'longestdist'],
    ['records', 'skydive', 'v'], ['records', 'longfall', 'v'], ['basketball', 'farshot', 'v'], ['fish', 'all', 'heaviest']];
  const fresh = () => ({for:'', loading:false, error:'', D:null, P:new Map(), go:false, back:[], next:[], at:null});
  let S = fresh();                       // P: {key: {v: the new number (null: not understood), text: as typed, while it is typed, ex: an example, hold: the old number on purpose}}
  let F = new Map(), users = new Map(), where = new Map(), tables = [], runs = [], auto = new Map(), words = null;
  const more = {q:null, rows:[], total:0, loading:false, error:false, old:false, jump:false, run:0};      // the save's other stats (find); old: its rows are still those of the search before
  const KEEP = 'axo.statUnits';
  const ui = {g:'overview', q:'', show:'all', kept:null, met:null, n:{}, sort:{}, f:{}, low:0, head:{}, tip:null, cols:0, width:1022};      // f: what is typed in a list's own search bar; n: how many rows of a list are shown
  try { const v = localStorage.getItem(KEEP); if (v) ui.met = v === 'metric'; } catch { /* the language decides */ }
  const metric = () => ui.met ?? ctx.lang() !== 'en';

  function reset(next = fresh()) {                                           // another save, or this one read again
    S = next; F = new Map(); users = new Map(); where = new Map(); tables = []; runs = []; auto = new Map(); words = null;
    Object.assign(more, {q:null, rows:[], total:0, loading:false, error:false, old:false, jump:false}); more.run++;
    Object.assign(ui, {q:'', show:'all', kept:null, n:{}, sort:{}, f:{}, low:0, tip:null});
    return S;
  }
  function clear() { S.P = new Map(); S.go = false; S.back = []; S.next = []; S.at = null; auto = new Map(); ui.tip = null; }      // Undo all: the picks only

  const ask = body => ctx.MOCK ? demo(body) : ctx.request('stats', {slot:S.for, ...body});
  async function demo(body) {                                                // the demo has no engine: ui/stats-demo.js, loaded when it is needed
    if (!window.SaveDemoStats) await new Promise((ok, no)=>{ const s = document.createElement('script'); s.src = 'stats-demo.js'; s.onload = ok; s.onerror = ()=>no(new Error('demo')); document.head.append(s); });
    const {read, find} = window.SaveDemoStats;
    if (body.find === undefined) return JSON.parse(JSON.stringify(read));
    const say = body.find.toLowerCase().split(/\s+/).filter(Boolean), hit = find.rows.filter(r=>say.every(q=>r.n.toLowerCase().includes(q)));
    return {total:hit.length, start:body.from, rows:hit.slice(body.from, body.from + 60), f:find.f};
  }
  async function load() {
    const mine = reset(Object.assign(fresh(), {for:ctx.file(), loading:true}));
    if (!mine.for) { mine.loading = false; mine.error = 'no save'; return; }
    let D = null;
    try { D = await ask({}); if (!D?.groups) throw new Error('stats'); }
    catch (e) { mine.error = String(e?.message || e?.code || e || 'error'); }
    if (S !== mine) return;                                                  // an answer for a save that is not open any more
    mine.loading = false;
    if (D && !mine.error) take(D);
    ctx.render();
  }
  function learn(row, list) {                                                // a number as stats_page._fields sends it
    const [k, v, u, m = {}] = row, unit = u.replace('?', '');
    const f = {k, v, unit, raw:u !== unit, whole:WHOLE.has(unit), most:m.x ?? S.D.most[unit] ?? 999999999, cap:m.t ?? Infinity, ex:m.e, gap:!!m.g,
      twin:'map' in m, map:m.map ?? null, how:m.l?.[0] || '', of:(m.l || []).slice(1).map(i=>list[i][0]), both:m.p || ''};
    F.set(k, f);
    for (const s of f.of) { if (!users.has(s)) users.set(s, []); users.get(s).push(f); }
  }
  function take(D) {
    S.D = D;
    D.f.forEach(a=>learn(a, D.f));
    for (const g of D.groups) for (const b of g.tables) {
      const tb = {gid:g.id, id:b.id, n:b.n || '', cols:b.cols, keys:new Set()};
      tb.rows = b.rows.map((r, i)=>({...r, i, tb, c:r.c.map(n=>n == null ? null : D.f[n][0])}));
      tables.push(tb);
      for (const r of tb.rows) {
        for (const k of r.c) if (k) { tb.keys.add(k); if (!where.has(k)) where.set(k, []); where.get(k).push(r); F.get(k).long = !RUNS.has(where.get(k)[0].tb.gid); }
        const ks = r.c.filter(k=>k && F.get(k).ex !== undefined);
        for (const part of b.id === 'drones' ? ks.map(k=>[k]) : ks.length ? [ks] : [])
          if (F.get(part[0]).v > 0 || part.some(k=>F.get(k).gap)) runs.push({r, ks:part, gap:part.some(k=>F.get(k).gap)});
      }
    }
  }
  const same = (a, b, f) => f.whole ? a === b : Math.fround(a) === Math.fround(b);
  const fit = (v, f) => f.whole ? Math.round(v) : Math.fround(v);
  const val = k => S.P.get(k)?.v ?? auto.get(k) ?? F.get(k).v;
  const open = run => (F.get(run.ks[0]).gap ? [run.ks[0]] : run.ks).some(k=>F.get(k).gap && !val(k));      // done, and still no time or score

  // ---- what goes along: the engine's links (stats_page._follow), worked out while you type
  function follow(skip = '') {
    const want = new Map(), out = new Map();
    for (const [k, p] of S.P) if (p.v !== null && k !== skip) want.set(k, p.v);
    const get = k => want.get(k) ?? out.get(k) ?? F.get(k)?.v ?? 0, was = k => F.get(k)?.v ?? 0;
    for (let turn = 0; turn < 6 && want.size; turn++) {                      // a jump -> the record; tasks -> Lucia's total -> the game's
      const before = new Map(out), moved = [...want.keys(), ...before.keys()], todo = new Map();
      for (const k of moved) for (const f of users.get(k) || []) if (!want.has(f.k)) todo.set(f.k, [f, f.how, f.of]);
      for (const k of moved) {
        const who = k.slice(17), id = k.slice(0, 17), f = who === LUCIA || who === JASON ? F.get(id + TOTAL) : null;
        if (f?.both && !want.has(f.k) && !todo.has(f.k)) todo.set(f.k, [f, f.both, [id + LUCIA, id + JASON]]);
      }
      for (const [f, how, of] of todo.values()) {
        const now = of.map(get);
        const v = how === '+' ? Math.max(0, f.v + of.reduce((sum, k, i)=>sum + (now[i] - was(k)), 0)) : how === '^' ? Math.max(...now)
          : how === 'v' ? Math.min(...now.filter(Boolean)) : how === '#' ? now.filter(Boolean).length : now[1] ? Math.fround(Math.fround(Math.min(now[0], now[1]) / now[1]) * 100) : 0;
        out.set(f.k, fit(Math.min(Number.isFinite(v) ? v : 0, f.cap), f));
      }
      if (out.size === before.size && [...out].every(([k, v])=>before.get(k) === v)) break;
    }
    for (const [k, v] of out) if (same(v, F.get(k).v, F.get(k))) out.delete(k);
    return out;
  }
  const offMap = f => f.twin && f.map !== null && f.map !== f.v;             // the map shows another number than the stats
  const counts = (k, p) => p.v !== null && (!same(p.v, F.get(k).v, F.get(k)) || !!p.hold);
  const picked = () => [...S.P].filter(([k, p])=>counts(k, p));
  const badOnes = () => [...S.P.values()].filter(p=>p.bad && p.bad !== 'blank').length;
  const typedOnes = () => [...S.P].filter(([k, p])=>p.bad ? p.bad !== 'blank' : counts(k, p)).map(([k])=>k);      // changed by hand, with the wrong ones
  const count = () => S.for === ctx.file() ? picked().length : 0;
  function body() {
    const set = S.for === ctx.file() ? picked().map(([k, p])=>({k, from:F.get(k).v, to:p.v})) : [], fill = S.go && S.for === ctx.file();
    return set.length || fill ? {...(set.length ? {set} : {}), ...(fill ? {fill:true} : {})} : null;
  }

  // ---- numbers as text, and text as numbers. A guessed unit (raw) is never converted
  const UNITS = {mps:[['mph', 3600 / 1609.344, 1], ['km/h', 3.6, 1]], dist:[['ft', 1 / .3048, 1], ['m', 1, 2]], far:[['mi', 1 / 1609.344, 2], ['km', .001, 2]],
    kg:[['lb', 1 / .45359237, 1], ['kg', 1, 2]], pct:[['%', 1, 2], ['%', 1, 2]], num:[['', 1, 1], ['', 1, 1]]};
  const RAW = {mps:['m/s', 1, 2], dist:['m', 1, 2], far:['m', 1, 1], kg:['kg', 1, 2]};
  const LENGTH = {ft:.3048, feet:.3048, m:1, km:1000, mi:1609.344, miles:1609.344, yd:.9144}, THOUSANDS = {k:1e3, m:1e6};
  const TYPED = {mps:{mph:1609.344 / 3600, 'km/h':1 / 3.6, kmh:1 / 3.6, kph:1 / 3.6, 'm/s':1}, dist:LENGTH, far:LENGTH, kg:{kg:1, g:.001, lb:.45359237, lbs:.45359237, oz:.45359237 / 16},
    pct:{'%':1}, n:THOUSANDS, pts:THOUSANDS, money:THOUSANDS, num:THOUSANDS};
  const unitOf = f => (f.raw ? RAW[f.unit] : null) || UNITS[f.unit]?.[metric() ? 1 : 0] || ['', 1, 0];
  const NF = [0, 1, 2].map(d=>new Intl.NumberFormat('en-US', {minimumFractionDigits:d, maximumFractionDigits:d}));
  const two = n => String(n).padStart(2, '0');
  function clock(ms, short) {                                                // short: no thousandths
    const s = Math.floor(ms / 1000), h = Math.floor(s / 3600);
    return h ? `${h}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}` : `${Math.floor(s / 60)}:${two(s % 60)}${short ? '' : '.' + String(ms % 1000).padStart(3, '0')}`;
  }
  function say(v, f, unit = true, full = false) {                            // full: a number typed keeps its thousandths
    if (f.unit === 'ms') return clock(v, f.long && (v >= 60000 || !v) && !(full && v % 1000)) + (unit && f.raw ? ' ?' : '');
    if (f.unit === 's') return clock(v * 1000, true);
    if (f.unit === 'money') return '$' + NF[0].format(v);
    const [name, by, d] = unitOf(f), n = v * by;
    return (n ? NF[d].format(n) : '0') + (!unit || !name ? '' : name === '%' ? name : ' ' + name) + (unit && f.raw ? ' ?' : '');
  }
  function readTime(s) {                                                     // 1:23.456, 83.4, 2:05:10, 1:23:456, 2h 5m 10s, 750 ms -> milliseconds
    let m;
    s = s.replace(/\s+/g, '').replace(',', '.');
    if ((m = /^(\d+)ms$/.exec(s))) return Number(m[1]);
    if ((m = /^(?:(\d+)h)?(?:(\d+)m(?:in)?)?(?:(\d+(?:\.\d+)?)s(?:ec)?)?$/.exec(s))) return Math.round((Number(m[1] || 0) * 3600 + Number(m[2] || 0) * 60 + Number(m[3] || 0)) * 1000);
    if ((m = /^(\d+)[:.](\d\d)[:.](\d{3})$/.exec(s))) return (Number(m[1]) * 60 + Number(m[2])) * 1000 + Number(m[3]);
    if ((m = /^(?:(?:(\d+):(?=\d\d?:))?(\d+):(?=\d\d?(?:\.|$)))?(\d+(?:\.\d*)?|\.\d+)$/.exec(s))) return Math.round((Number(m[1] || 0) * 3600 + Number(m[2] || 0) * 60 + Number(m[3])) * 1000);
    return null;
  }
  function readNumber(s, whole) {                                            // 1,234.5 · 1.234,5 · 1 234,5 · 12,5: NaN when it is none of them
    s = s.replace(/[\s'’]/g, '');
    if (!/^[\d.,]*\d[\d.,]*$/.test(s)) return NaN;
    const at = Math.max(s.lastIndexOf('.'), s.lastIndexOf(','));
    if (at < 0) return Number(s);
    const mark = s[at], other = mark === '.' ? ',' : '.', head = s.slice(0, at), tail = s.slice(at + 1);
    const threes = (text, by) => new RegExp(`^\\d{1,3}(\\${by}\\d{3})*$`).test(text) && !/^0\d*\D/.test(text + by);
    if (head.includes(mark)) return threes(s, mark) ? Number(s.replaceAll(mark, '')) : NaN;             // 1,234,567
    if (head.includes(other)) return threes(head, other) && /^\d*$/.test(tail) ? Number(head.replaceAll(other, '') + '.' + tail) : NaN;
    if (threes(s, mark) && (mark === ',' || whole)) return Number(head + tail);                         // 1,234 as the page writes it
    return Number((head || '0') + '.' + (tail || '0'));
  }
  function read(text, f) {                                                   // {v} or {bad: the text that says why}; an empty box is the save's own number
    let s = String(text).normalize('NFKC').toLowerCase().replace(/\?\s*$/, '').trim(), v;
    if (!s) return {bad:'blank'};
    if (/^[-−–]/.test(s)) return {bad:'spBadLow'};
    if (f.unit === 'ms' || f.unit === 's') {
      v = readTime(s);
      if (v === null) return {bad:'spBadTime'};
      if (f.unit === 's') v = Math.round(v / 1000);
    } else {
      const m = /^\$?([\d.,\s'’]+)([a-z%/]*)$/.exec(s), by = !m ? 0 : !m[2] ? 1 / unitOf(f)[1] : f.raw ? m[2] === unitOf(f)[0] : TYPED[f.unit]?.[m[2]];
      v = by ? readNumber(m[1], f.whole && !m[2]) * by : NaN;
      if (Number.isNaN(v)) return {bad:'spBadNumber'};
      if (f.whole && Math.abs(v - Math.round(v)) > 1e-6) return {bad:'spBadWhole'};
    }
    v = fit(v, f);
    return v > f.most && !same(v, f.v, f) ? {bad:'spBadMost', n:say(f.most, f)} : {v};
  }

  // ---- names
  const WHO = {l:'Lucia', j:'Jason'};
  const colWord = c => WHO[c] || (c === 'v' ? '' : w(c));
  const colName = c => typeof c === 'object' ? c.n : c.split('.').map(colWord).filter(Boolean).join(', ');
  const rowName = r => r.n || w(r.id).replace('{n}', r.no ?? '');
  const tableName = tb => tb.n || w(tb.id);
  const boxName = (r, i) => [rowName(r), r.d && t('cxT_' + r.d), colName(r.tb.cols[i]), r.s, tableName(r.tb)].filter(Boolean).join(', ');      // what a screen reader says: the number's own name first
  const longName = tb => { const g = w(tb.gid), n = tableName(tb); return tb.gid === 'other' || g === n ? n : `${g}: ${n}`; };

  // ---- one box. It keeps its size in every state: the old number (or the example) slides in under the new one
  const bad = k => { const p = S.P.get(k); return !!p?.bad && p.bad !== 'blank'; };
  function look(k, unit) {
    const f = F.get(k), p = S.P.get(k), goes = !p && auto.has(k), old = say(f.v, f, unit), v = val(k);
    const wrong = bad(k), on = !!p && !p.bad && counts(k, p), empty = f.gap && !on && !wrong && !goes;
    const less = (on || goes) && f.v && !same(v, f.v, f) ? old : empty ? say(fit(Math.min(f.ex, f.most), f), f, unit) : '';                     // what stands under the number
    return {text:p?.text ?? say(v, f, unit, !!p), old, under:less, cls:(wrong ? 'bad' : on ? 'on' : goes ? 'goes' : empty ? 'nil' : v ? '' : 'zero') + (less ? ' two' : ''),
      was:on || goes ? tv('spWas', {n:old}) : '', act:p && p.bad !== 'blank' ? 'spUndo' : empty ? 'spFill1' : '', tip:p ? `${t('cxUndo')}: ${old}` : empty ? `${t('spFillR')}: ${say(f.ex, f)}` : ''};
  }
  // a long number gets smaller until its box holds it (.fit in the style sheet): how wide it and the one under it are, in ems
  const ems = s => Math.max(100, [...String(s)].reduce((n, c)=>n + (/[\d$]/.test(c) ? 57 : /[.,:\s]/.test(c) ? 28 : /[%mw]/i.test(c) ? 92 : c > '\u2e7f' ? 105 : 62), 0)) / 100;
  const snug = (text, small) => { const w = ems(text), o = ems(small); return w > 2.6 || o > 3 ? `--w:${w};--o:${o}` : ''; };
  function box(k, tid, i, name, unit) {
    const f = F.get(k), L = look(k, unit), size = snug(L.text, L.under);
    return `<span class="sp-c ${L.cls}${size ? ' fit' : ''}" data-c="${k}"${unit ? ' data-u="1"' : ''}${size ? ` style="${size}"` : ''}><input type="text" id="sp-${tid}-${k}" data-action="spBox" data-k="${k}" data-i="${i}" value="${esc(L.text)}" placeholder="${esc(L.old)}" ${f.unit === 'ms' || f.unit === 's' ? '' : 'inputmode="decimal"'} enterkeyhint="next" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="${esc(name)}"${L.was ? ` aria-description="${esc(L.was)}"` : ''}${bad(k) ? ' aria-invalid="true"' : ''} ${ctx.blocked() ? 'disabled' : ''}><small aria-hidden="true">${esc(L.under)}</small><button type="button" class="sp-do" data-action="${L.act}" data-k="${k}" tabindex="-1" title="${esc(L.tip)}" aria-label="${esc(L.tip)}" ${L.act && !ctx.blocked() ? '' : 'hidden'}>${icon(L.act === 'spFill1' ? 'plus' : 'undo')}</button></span>`;
  }
  function touch(k, force = false) {                                         // the boxes of one number, drawn again in place
    for (const b of $$(`#stats [data-c="${k}"]`)) {
      const L = look(k, b.dataset.u === '1'), el = b.querySelector('input'), small = b.querySelector('small'), act = b.querySelector('button');
      if (el.value !== L.text && (force || el !== document.activeElement)) el.value = L.text;
      for (const [name, text] of [['aria-invalid', bad(k) ? 'true' : ''], ['aria-description', L.was]]) if (text) el.setAttribute(name, text); else el.removeAttribute(name);
      if (L.under) small.textContent = L.under;                              // one that goes keeps its text while it fades
      const size = snug(el.value, small.textContent), cls = `sp-c ${L.cls}${size ? ' fit' : ''}`;
      if (b.className !== cls) b.className = cls;
      if ((b.getAttribute('style') || '') !== size) b.setAttribute('style', size);
      act.hidden = !L.act; act.dataset.action = L.act; act.title = L.tip; act.setAttribute('aria-label', L.tip);
      const pic = L.act === 'spFill1' ? 'plus' : 'undo';
      if (act.dataset.pic !== pic) { act.dataset.pic = pic; act.innerHTML = icon(pic); }
    }
    for (const r of where.get(k) || []) if (r.c.some(q=>q && F.get(q).gap) || r.tb.id === 'trials') put(`sp-s-${r.tb.id}-${r.i}`, under(r)), r.tb.id === 'trials' && put(`sp-m-${r.i}`, onMap(r));
  }
  const calm = () => window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches !== false;
  function play(el, frames, opts) { if (el?.animate && !calm()) el.animate(frames, {duration:260, easing:'cubic-bezier(.2,.8,.2,1)', ...opts}); }
  const flash = k => { for (const b of $$(`#stats [data-c="${k}"]`)) play(b, [{backgroundColor:'rgba(255,212,71,.34)'}, {backgroundColor:'rgba(255,212,71,.05)'}], {duration:620}); };

  // the line under a name: difficulty, "No time yet", its Fill and Undo
  function under(r) {
    const gaps = r.c.filter(k=>k && F.get(k).gap), left = gaps.some(k=>!val(k)), off = ctx.blocked() ? 'disabled' : '', at = `id="sp-r-${r.tb.id}-${r.i}" data-t="${r.tb.id}" data-r="${r.i}"`;
    const now = !gaps.length ? '' : left && gaps.every(k=>!val(k)) ? `<em>${x(F.get(gaps[0]).unit === 'ms' ? 'spNoRun' : 'spNoScore')}</em>` : '';
    return `<span class="sp-s" id="sp-s-${r.tb.id}-${r.i}">${r.d ? `<span>${x('cxT_' + r.d)}</span>` : ''}${now}${!gaps.length ? '' : left ? `<button type="button" data-action="spFillR" ${at} ${off}>${x('spFillR')}</button>` : `<button type="button" class="back" data-action="spUndoR" ${at} ${off}>${x('cxUndo')}</button>`}</span>`;
  }
  const MEDAL = ['', '', 'cxM_bronze', 'cxM_silver', 'cxM_gold'];
  function nameOf(r, of = '') {
    const mark = r.m !== undefined ? `<i class="sp-medal m${r.m}" ${r.m > 1 ? `role="img" aria-label="${x(MEDAL[r.m])}" title="${x(MEDAL[r.m])}"` : 'aria-hidden="true"'}></i>`
      : r.done !== undefined ? `<i class="sp-done${r.done ? ' yes' : ''}" aria-hidden="true">${r.done ? icon('check') : ''}</i>` : '';
    const stars = r.id === 'stars' ? `<span class="sp-stars" aria-hidden="true">${'★'.repeat(r.no)}<i>${'★'.repeat(6 - r.no)}</i></span><span class="sr-only">${esc(rowName(r))}</span>` : shine(rowName(r));
    return `<span class="sp-name">${mark}<span class="sp-n"><b>${stars}</b>${of ? `<small class="sp-of">${shine(of)}</small>` : ''}${r.d || r.c.some(k=>k && F.get(k).gap) ? under(r) : ''}</span></span>`;
  }
  // race challenges: what the map shows (its own copy), and the way to put the number there too
  function onMap(r) {
    const k = r.c.find(q=>q && F.get(q).twin), f = k && F.get(k), p = S.P.get(k), id = `id="sp-m-${r.i}"`;
    if (!f || f.map === null) return `<span class="sp-map no" ${id} title="${x('spMapNo')}">–</span>`;
    if (p && !p.bad && counts(k, p)) return `<span class="sp-map on" ${id} title="${x('spMapOn')}">${esc(say(p.v, f))}</span>`;
    if (!offMap(f)) return `<span class="sp-map ok" ${id} title="${esc(tv('spMap', {n:say(f.map, f)}))}">${icon('check')}<span class="sr-only">${esc(tv('spMap', {n:say(f.map, f)}))}</span></span>`;
    return `<span class="sp-map off" ${id}><span>${esc(say(f.map, f))}</span><button type="button" data-action="spMap" data-k="${k}" title="${x('spMapToo')}" aria-label="${x('spMapToo')}" ${ctx.blocked() ? 'disabled' : ''}>${icon('map')}</button></span>`;
  }

  // ---- tables. One column: a list; two or three: a card beside the next one; more: the whole width
  const SHOW = {wide:[50, 30], half:[26, 20], tiles:[45, 30], halves:[60, 40]};      // this many rows and no "Show more", else the first so many
  const lone = new Set(), split = new Set();                                 // a small table with none beside it takes the whole width; a long one does too, in halves that stand side by side
  const kind = tb => tb.gid === 'other' || tb.id === 'trials' || tb.cols.length > 3 ? 'wide' : split.has(tb.id) ? 'halves' : tb.cols.length === 1 && tb.rows.length > 14 ? 'tiles' : !lone.has(tb.id) ? 'half' : tb.cols.length === 1 ? 'tiles' : 'wide';
  const btn = (label, action, data = {}, cls = '', off = false) => `<button type="button" class="${cls}" data-action="${action}" ${Object.entries(data).map(([k, v])=>`data-${k}="${esc(v)}"`).join(' ')} ${off ? 'disabled' : ''}>${label}</button>`;
  const drawn = new Map();                                                   // the lists that stand on the page: [table, its rows here, long]
  const rowsOf = tb => sift(tb, drawn.get(tb.id)?.[1] || tb.rows);           // what a list shows (with "Show more"): its Fill and Undo mean these
  function acts(tb) {
    const rows = tb.keys ? new Set(rowsOf(tb)) : null, n = rows ? runs.filter(q=>rows.has(q.r) && open(q)).length : 0, m = rows ? typedOnes().filter(k=>where.get(k)?.some(r=>rows.has(r))).length : 0;
    const mini = (pic, key, n, action, cls) => n ? btn(`${icon(pic)}<span>${x(key, {n:money(n)})}</span><b aria-hidden="true">${money(n)}</b>`, action, {t:tb.id}, 'sp-mini' + cls, ctx.blocked()).replace('<button', `<button title="${x(key, {n:money(n)})}"`) : '';      // in a narrow card only the number stands beside the picture
    return `<span class="sp-acts" id="sp-a-${tb.id}">${mini('plus', 'spFillT', n, 'spFillT', '')}${mini('undo', 'spUndoT', m, 'spUndoT', ' back')}</span>`;
  }
  function ordered(tb, rows) {
    const s = ui.sort[tb.id]; if (!s) return rows;
    return [...rows].sort((a, b)=>(s.at.get(a.i) ?? 1e9) - (s.at.get(b.i) ?? 1e9));
  }
  // a list's own search bar. It stands in the list's head, which stays in sight while the list is scrolled (heads())
  const SEEK = 8;                                                            // so many rows and a list has one
  let ends = '';                                                             // the last list of the page: nothing comes after it, so it grows by itself while it is scrolled
  const asks = tb => (ui.f[tb.id] || '').trim();
  const sift = (tb, rows) => { if (tb.gid === 'other' || !asks(tb)) return rows; const hit = new Set(hits(asks(tb), tb)); return rows.filter(r=>hit.has(r)); };
  const finder = (id, data, text, hint, name, found = '') => `<div class="cx-search sp-find${found ? ' has' : ''}">${icon('search')}<input type="search" class="text-input" id="${id}" ${data} value="${esc(text)}" placeholder="${esc(hint)}" aria-label="${esc(name)}" maxlength="80" enterkeyhint="search" autocomplete="off" autocapitalize="off" spellcheck="false"><span class="sp-hit" role="status">${found}</span><button type="button" class="sp-x" data-action="spClear" data-for="${id}" tabindex="-1" title="${x('clQx')}" aria-label="${x('clQx')}">${icon('x')}</button></div>`;
  function card(tb, rows, long = false, from = 0) {                          // from: only the rows after so many (extend)
    drawn.set(tb.id, [tb, rows, long]);
    const way = kind(tb), [all, first] = SHOW[way], rest = tb.gid === 'other', page = !!ui.q.trim(), q = page ? '' : asks(tb), list = ordered(tb, sift(tb, rows)), total = tb.total ?? list.length, full = page ? total : tb.of ?? rows.length;
    const n = rest || list.length <= all ? list.length : Math.min(list.length, ui.n[tb.id] || first), left = total - n, find = !page && !tb.part && (full >= SEEK || !!q);
    const note = {trials:'spN_trials', ranges:'spN_ranges'}[tb.id], unsure = list.some(r=>r.c.some(k=>k && F.get(k).raw)), bad = rest && !tb.part && more.error;
    const say = find ? t('spFind') : '';
    lit = page || q ? fold(ui.q.trim() || q).split(/\s+/).filter(Boolean) : [];
    const what = list.length ? (tb.cols.length === 1 ? listOf : grid)(tb, list, from, n) : bad ? '' : rest && more.loading ? `<p class="cx-note" role="status">${x('spLoading')}</p>`
      : `<div class="sp-none"><p class="cx-note" role="status">${x('spNone')}</p>${find ? btn(`${icon('search')}<span>${x('spSearch')}</span>`, 'spAll', {t:tb.id}, 'sp-mini') : ''}</div>`;
    lit = [];
    const under = bad ? `<div class="cx-warn">${icon('alert')}<div><p>${x('spLoadBad')}</p>${btn(x('spRetry'), 'spSeek', {}, 'btn cx-btn quiet')}</div></div>`
      : left > 0 && list.length ? `<div class="sp-more"${rest || ends === tb.id || ui.n[tb.id] ? ' data-flow="1"' : ''}>${btn(`${x('catMore', {n:money(left)})}${icon('chevron')}`, 'spMore', {t:tb.id}, 'cx-see', rest && more.loading)}</div>` : '';
    return `<section class="sp-card ${way}${tb.cols.length > 5 ? ' many' : ''}${find ? ' seek' : ''}${rest && more.old ? ' old' : ''}" id="sp-t-${tb.id}" aria-labelledby="sp-h-${tb.id}"${find && ui.head[tb.id] ? ` style="${ui.head[tb.id]}"` : ''}><header><h4 id="sp-h-${tb.id}">${esc(long ? longName(tb) : tableName(tb))}</h4>${full > 1 ? `<small>${money(full)}</small>` : ''}${find ? finder('sp-f-' + tb.id, `data-sp="f" data-t="${tb.id}"`, ui.f[tb.id] || '', say, `${say}: ${tableName(tb)}`, q ? `<b>${money(total)}</b> / ${money(full)}` : '') : ''}${acts(tb)}</header>${note && !long ? `<p class="cx-note">${x(note)}</p>` : ''}
      ${what}${under}${unsure ? `<p class="cx-note sp-unsure">${x('spUnsure')}</p>` : ''}</section>`;
  }
  const listOf = (tb, list, from, n) => `<ul class="sp-list">${list.slice(from, n).map(r=>`<li>${nameOf(r)}${box(r.c[0], tb.id, 0, boxName(r, 0), true)}</li>`).join('')}</ul>`;
  function grid(tb, list, from, until) {
    const trials = tb.id === 'trials', cols = tb.cols, sort = ui.sort[tb.id], way = kind(tb), wide = way === 'wide', n = Math.max(1, ui.cols || 2);
    const room = wide ? ui.width - 38 : way === 'halves' ? (ui.width - 38 - 30 * (n - 1)) / n : (ui.width - 16 * (n - 1)) / n - 38, free = Math.floor((room - (wide ? 300 : 190)) / (cols.length + (trials ? 1 : 0))) - 8;      // what a column may take, the names have theirs
    const tight = room < (cols.length > 5 ? 980 : cols.length > 4 ? 700 : 0), per = tight ? 7.7 : 8.4, pad = tight ? 19 : 26;      // many columns on a laptop or a tablet: smaller boxes
    let long = 0;
    // the unit stands in the head when a whole column has the same one; a column is as wide as its longest number
    const meta = cols.map((c, i)=>{
      const fs = tb.rows.map(r=>r.c[i]).filter(Boolean).map(k=>F.get(k)), names = new Set(fs.map(f=>unitOf(f)[0] + (f.raw ? ' ?' : '')));
      const one = names.size === 1 ? [...names][0] : null, size = v => f => say(v(f), f, one === null).length, own = Math.max(4, ...fs.map(size(f=>f.v)), ...fs.filter(f=>f.gap).map(size(f=>f.ex)));
      const chars = Math.max(own, ...fs.filter(f=>val(f.k) !== f.v).map(size(f=>val(f.k))));
      long = Math.max(long, own);                                            // the save's own numbers: what is typed never changes how a list is laid out
      const word = Math.min(tight ? 92 : cols.length > 5 ? 100 : 120, Math.max(...(typeof c === 'string' && c.includes('.') ? colWord(c.split('.')[1]) : colName(c)).split(/[\s-]+/).map(s=>/[^\u0000-\u04ff]/.test(s) ? 4 : s.length)) * (tight ? 7.1 : 7.6) + (tight ? 10 : 20));     // the head's longest word stays whole
      return {unit:one || '', cell:one === null, w:Math.round(Math.max(Math.min(170, Math.max(tight ? 58 : 74, word, chars * per + pad)), Math.min(wide ? 150 : 124, free)))};
    });
    const pairs = cols.some(c=>typeof c === 'string' && c.includes('.')), first = c => typeof c === 'string' && c.includes('.') ? c.split('.')[0] : null;
    const head = (c, i, rowspan = 1) => { const on = sort?.c === i; return `<th scope="col" ${rowspan > 1 ? `rowspan="${rowspan}"` : ''} aria-sort="${on ? 'other' : 'none'}">${btn(`<span>${esc(typeof c === 'string' && c.includes('.') ? colWord(c.split('.')[1]) : colName(c))}</span>${meta[i].unit ? `<small>${esc(meta[i].unit)}</small>` : ''}${icon('chevron', 'sp-ar')}`, 'spSort', {t:tb.id, c:i}, on ? 'on' + (sort.turn < 0 ? ' up' : '') : '')}</th>`; };
    const mapHead = trials ? `<th scope="col"><span>${esc(w('onmap'))}</span></th>` : '';
    let top = '';
    if (pairs) for (let i = 0; i < cols.length;) { const g = first(cols[i]); let n = 1; while (g && first(cols[i + n]) === g) n++; top += g ? `<th scope="colgroup" colspan="${n}">${esc(w(g))}</th>` : head(cols[i], i, 2); i += n; }
    const heads = pairs ? `<tr><td rowspan="2"></td>${top}</tr><tr>${cols.map((c, i)=>first(c) ? head(c, i) : '').join('')}</tr>` : `<tr><td></td>${cols.map((c, i)=>head(c, i)).join('')}${mapHead}</tr>`;
    let part = from ? list[from - 1].s : null;
    const parts = way === 'halves' ? Math.min(n, until) : 1;                 // side by side they go on across, as the lists with one number do: so a list only ever grows at its end
    const lines = nth => list.slice(from, until).map((r, i)=>{
      if ((from + i) % parts !== nth) return '';
      const sub = !sort && r.s && r.s !== part ? `<tr class="sp-part"><th colspan="${cols.length + 1 + (trials ? 1 : 0)}" scope="colgroup">${shine(part = r.s)}</th></tr>` : '';
      const free = r.c.findIndex(Boolean);                                   // a name may use the empty places right after it
      return `${sub}<tr${parts > 1 ? ` data-n="${from + i}"` : ''}><th scope="row"${free > 0 ? ` colspan="${free + 1}"` : ''}>${nameOf(r, sort && r.s)}</th>${cols.map((c, i)=>i < free ? '' : r.c[i] ? `<td data-l="${esc(colName(c) + (meta[i].unit ? ` (${meta[i].unit})` : ''))}">${box(r.c[i], tb.id, i, boxName(r, i), meta[i].cell)}</td>` : '<td class="none"></td>').join('')}${trials ? `<td data-l="${esc(w('onmap'))}">${onMap(r)}</td>` : ''}</tr>`;
    }).join('');
    const table = nth => `<table class="sp-tb${pairs ? ' two' : ''}${tight ? ' tight' : ''}${cols.length === 3 && long < 11 ? ' three' : ''}"><colgroup><col>${meta.map(m=>`<col style="width:${m.w + 8}px">`).join('')}${trials ? '<col style="width:150px">' : ''}</colgroup><thead>${heads}</thead><tbody>${lines(nth)}</tbody></table>`;
    return way !== 'halves' ? table(0) : `<div class="sp-cols" style="--n:${n}">${Array.from({length:parts}, (_, i)=>table(i)).join('')}</div>`;
  }
  // the small cards stand side by side where the first of them is, each under the shortest column so far; the last five go where the page gets shortest and the columns end closest to each other
  function place(cards, last = true) {                                       // last: nothing more comes under them
    lone.clear(); split.clear();
    const cut = ([tb, rows], most) => ui.cols > 1 && kind(tb) === 'half' && tb.cols.length > 1 && rows.length > most && split.add(tb.id);
    for (const c of cards) cut(c, 22);
    const small = cards.filter(([tb])=>kind(tb) === 'half'), n = Math.min(Math.max(1, ui.cols || 2), small.length);
    if (small.length === 1 && !cut(small[0], 7)) lone.add(small[0][0].id);
    ends = last && cards.length && (n < 2 || !small.includes(cards.at(-1))) ? cards.at(-1)[0].id : '';
    const tall = ([tb, rows]) => 2.4 + (rows.length < SEEK ? 0 : .5) + (rows.length <= SHOW.half[0] ? rows.length : Math.min(rows.length, ui.n[tb.id] || SHOW.half[1]) + 1) + (tb.cols.length > 1 ? .9 : 0);
    const beside = () => {
      const size = small.map(tall), free = Math.max(0, size.length - 5), start = Array(n).fill(0), add = (hs, i, c) => hs.map((v, j)=>j === c ? v + size[i] : v);
      let hs = start, best = Infinity, to = [];
      for (let i = 0; i < free; i++) { to[i] = hs.indexOf(Math.min(...hs)); hs = add(hs, i, to[i]); }
      const go = (hs, way) => {
        if (way.length < size.length) return start.forEach((_, c)=>go(add(hs, way.length, c), [...way, c]));
        const bad = Math.max(...hs) * 100 - Math.min(...hs);
        if (bad < best - .001) { best = bad; to = way; }
      };
      go(hs, to);
      return `<div class="sp-cols" style="--n:${n}">${start.map((_, c)=>`<div>${small.filter((_, i)=>to[i] === c).map(q=>card(...q)).join('')}</div>`).join('')}</div>`;
    };
    return cards.map(c=>c === small[0] && n > 1 ? beside() : small.includes(c) && n > 1 ? '' : card(...c)).join('');
  }

  // ---- the parts of the page
  function tools() {
    const n = runs.filter(open).length, m = typedOnes().length, off = ctx.blocked(), met = metric();
    const seg = (v, label, on) => `<button type="button" data-action="spShow" data-v="${v}" aria-pressed="${on}">${label}</button>`;
    return `<div class="sp-tools" id="sp-tools">${finder('sp-q', 'data-sp="q"', ui.q, t('spSearch'), t('spSearch'))}
      <div class="cx-seg" role="group" aria-label="${x('spShow')}">${seg('all', x('cxFAll'), ui.show === 'all' && !ui.q)}${seg('empty', `${x('spEmpty')} <b>${money(n)}</b>`, ui.show === 'empty' && !ui.q)}${seg('changed', `${x('spChanged')} <b>${money(m)}</b>`, ui.show === 'changed' && !ui.q)}</div>
      <div class="cx-seg sp-units" role="group" aria-label="${x('spUnits')}">${[['imperial', 'mph · ft · lb', !met], ['metric', 'km/h · m · kg', met]].map(([v, l, on])=>`<button type="button" data-action="spUnits" data-v="${v}" aria-pressed="${on}">${l}</button>`).join('')}</div>
      <div class="sp-steps">${btn(icon('undo'), 'spBack', {}, 'sp-step', off || !S.back.length).replace('<button', `<button id="sp-back" title="${x('cxUndo')} (Ctrl+Z)" aria-label="${x('cxUndo')}"`)}${btn(icon('undo'), 'spNext', {}, 'sp-step next', off || !S.next.length).replace('<button', `<button id="sp-next" title="${x('spRedo')} (Ctrl+Y)" aria-label="${x('spRedo')}"`)}</div></div>`;
  }
  const groupIds = () => ['overview', ...S.D.groups.map(g=>g.id), ...(S.D.others ? ['other'] : [])];
  function chips() {
    const on = !ui.q && ui.show === 'all' ? ui.g : '', changed = {}, empty = {}, all = {};
    for (const k of typedOnes()) for (const g of new Set((where.get(k) || [{tb:{gid:'other'}}]).map(r=>r.tb.gid))) changed[g] = (changed[g] || 0) + 1;
    for (const q of runs) if (q.gap) { const g = q.r.tb.gid; all[g] = (all[g] || 0) + 1; if (open(q)) empty[g] = (empty[g] || 0) + 1; }
    return `<nav class="sp-groups" id="sp-groups" aria-label="${x('spGroups')}">${groupIds().map(g=>{ const c = changed[g], e = empty[g];
      return `<button type="button" id="sp-g-${g}" class="${g === on ? 'on' : ''}" data-action="spGroup" data-g="${g}" ${g === on ? 'aria-current="true"' : ''}>${icon(PIC[g] || 'list')}<span>${esc(w(g))}</span>${all[g] ? `<em class="${e ? '' : 'full'}" style="--d:${String(all[g]).length}" title="${x('spEmpty')}">${e ? money(e) : icon('check')}</em>` : ''}${c ? `<strong title="${x('spChanged')}">${money(c)}</strong>` : ''}</button>`; }).join('')}</nav>`;
  }
  function hero() {
    const all = runs.length, was = runs.filter(q=>!q.gap).length, left = runs.filter(open).length, now = all - left, ex = [...S.P.values()].filter(p=>p.ex).length, pct = n => all ? (n / all * 100).toFixed(2) : 0, off = ctx.blocked();
    return `<section class="cx-hero sp-hero" id="sp-hero"><div class="cx-hero-top"><div class="cx-nums"><div class="cx-num"><small>${x('spRuns')}</small><b>${money(was)}</b><em>${x('spOf', {n:money(all)})}</em></div><span class="cx-arrow" aria-hidden="true">→</span><div class="cx-num after${now !== was ? ' on' : ''}"><small>${x('spAfter')}</small><b>${money(now)}</b><em>${x('spOf', {n:money(all)})}</em></div></div>
      <div class="sp-why">${left ? `<b>${x('spEmptyN', {n:money(left)})}</b><p>${x('spWhy')}</p>` : `<b>${x('spFull')}</b>`}</div></div>
      <div class="cx-bar" aria-hidden="true"><i style="width:${pct(Math.min(was, now))}%"></i><i class="gain" style="width:${pct(Math.max(0, now - was))}%"></i></div>
      <div class="cx-hero-b">${left ? btn(x('spFill', {n:money(left)}), 'spFill', {}, 'btn cx-btn main', off) : ''}${ex ? btn(x('spUnfill', {n:money(ex)}), 'spUnfill', {}, 'btn cx-btn quiet', off) : ''}
      <label class="cx-check" for="sp-go"><input type="checkbox" id="sp-go" data-sp="go" ${S.go ? 'checked' : ''} ${off ? 'disabled' : ''}><span>${x('spGo')}<small>${x('spGoD')}</small></span></label></div></section>`;
  }
  function overview() {
    const tiles = BEST.map(([tid, id, col])=>{ const tb = tables.find(b=>b.id === tid), r = tb?.rows.find(q=>q.id === id), i = tb ? tb.cols.indexOf(col) : -1, k = r?.c[i];
      if (!k) return '';
      const name = id === 'all' ? `${tableName(tb)}: ${w(col)}` : col === 'v' || col === 't' ? rowName(r) : `${rowName(r)}: ${w(col)}`;
      return `<li><span class="sp-n"><b>${esc(name)}</b></span>${box(k, 'best', 0, name, true)}</li>`; }).join('');
    return `${hero()}${tiles ? `<section class="sp-card best" aria-labelledby="sp-h-best"><header><h4 id="sp-h-best">${esc(w('records'))}</h4></header><ul class="sp-best">${tiles}</ul></section>` : ''}
      <details class="cx-more" id="sp-help"><summary>${x('spHelp')}</summary><div>${['spH1', 'spH2', 'spH3', 'spH4', 'spH5'].map(k=>`<p>${x(k)}</p>`).join('')}</div></details>`;
  }
  const others = () => ({gid:'other', id:'other', n:'', cols:['l', 'j', 't'], rows:more.rows, total:more.total, of:S.D.others});
  function rest(q, title) {                                                  // "Everything else", and what a search finds there
    if (!S.D.others) return '';
    if (more.q !== q && !more.loading) void seek(q);
    if (!title) return card(others(), more.rows);                            // its own page: the search bar is always there
    if (more.loading && !more.rows.length) return `<p class="cx-note" role="status">${x('spLoading')}</p>`;
    return more.rows.length || more.error ? `<h3 class="sp-h">${x(title)}</h3>` + card(others(), more.rows) : '';
  }
  async function seek(q, add = false, on = false) {                          // on: from the keyboard, go on in the first new row. The rows of the search before stay until the new ones are there
    const run = ++more.run, had = add ? more.rows.length : 0;
    more.loading = true; more.error = false; more.old = !add;
    if (!add) more.q = q;
    let r = null;
    try { r = await ask({find:q, from:had}); } catch { /* said below, with a button */ }
    if (run !== more.run || !S.D) return;
    more.loading = more.old = false; more.error = !r?.rows;
    if (!add) { more.rows = []; more.total = 0; }
    if (r?.rows) {
      for (const a of r.f) if (!F.has(a[0])) learn(a, r.f);
      more.total = r.total;
      for (const a of r.rows) { const row = {n:a.n, i:more.rows.length, c:a.c.map(i=>i == null ? null : r.f[i][0])}; row.tb = others(); more.rows.push(row); }
    }
    if (ui.q.trim() || !$('#sp-t-other')) drawBody(); else if (add && !more.error) extend('other', had); else drawList('other');
    if (on || more.jump) { more.jump = false; goTo(newRow('other', had)); }
  }
  const fold = s => String(s).toLowerCase().normalize('NFKD').replace(/[\p{M}'’‘`´]/gu, '');
  let lit = [];                                                              // the words searched for, while a list is drawn
  function shine(text) {                                                     // a name with the letters that were searched for in <mark>
    if (!lit.length) return esc(text);
    const chars = [...String(text)], at = [], on = new Set();
    let low = '';
    chars.forEach((c, i)=>{ for (const f of fold(c)) { low += f; for (let j = 0; j < f.length; j++) at.push(i); } });
    for (const q of lit) for (let i = low.indexOf(q); i >= 0; i = low.indexOf(q, i + 1)) for (let j = i; j < i + q.length; j++) on.add(at[j]);
    let out = '', was = false;
    chars.forEach((c, i)=>{ const now = on.has(i); if (now !== was) out += now ? '<mark>' : '</mark>'; out += esc(c); was = now; });
    return out + (was ? '</mark>' : '');
  }
  function hits(q, tb = null) {                                              // rows whose own or table's name holds every word; with none of those the group's name counts too, then the columns'. tb: only in this list
    const lang = ctx.lang();
    if (words?.lang !== lang) {
      const en = window.UI_COPY?.en?.spW || {}, both = id => [w(id), en[id] || ''];
      words = {lang, rows:tables.flatMap(tb=>{ const cols = fold(tb.cols.flatMap(c=>typeof c === 'object' ? [c.n] : c.split('.').flatMap(p=>WHO[p] ? [WHO[p]] : both(p))).join(' '));
        const group = fold(both(tb.gid).join(' ')) + ' ';
        const list = fold([tb.n, ...both(tb.id)].filter(Boolean).join(' ')) + ' ';
        return tb.rows.map(r=>({r, cols, group, list, own:fold([r.n, ...(r.id ? both(r.id).map(s=>s.replace('{n}', r.no ?? '')) : []), r.s, r.d && t('cxT_' + r.d), r.d].filter(Boolean).join(' '))})); })};
    }
    const say = fold(q).split(/\s+/).filter(Boolean), rows = tb ? words.rows.filter(l=>l.r.tb === tb) : words.rows;
    for (const text of tb ? [l=>l.own, l=>l.list + l.own] : [l=>l.list + l.own, l=>l.group + l.list + l.own, l=>l.group + l.list + l.own + ' ' + l.cols]) {
      const out = rows.filter(l=>{ const s = text(l); return say.every(q=>s.includes(q)); });
      if (out.length) return out.map(l=>l.r);
    }
    return [];
  }
  const byTable = rows => { const m = new Map(); for (const r of rows) { if (!m.has(r.tb)) m.set(r.tb, []); m.get(r.tb).push(r); } return [...m].map(([tb, list])=>[tb, list, true]); };
  function changedRows() { return tables.flatMap(tb=>tb.rows.filter(r=>r.c.some(k=>k && (S.P.has(k) || auto.has(k))))); }
  function bodyHtml() {
    const q = ui.q.trim();
    drawn.clear(); ends = '';
    if (q) {
      const rows = hits(q), other = q.length > 1 ? rest(q, 'spMoreSave') : '', found = place(byTable(rows), !other), n = rows.length + (other ? more.total : 0);
      return `<p class="cx-note${n || other ? '' : ' cx-empty'}" role="status">${n || other ? x('spFoundN', {n:money(n)}) : x('spNone')}</p>${found}${other}`;
    }
    if (ui.show !== 'all') {
      const rows = ui.kept || [], own = ui.show === 'changed' ? more.rows.filter(r=>r.c.some(k=>k && (S.P.has(k) || auto.has(k)))) : [];
      return rows.length || own.length ? place(byTable(rows), !own.length) + (own.length ? card({...others(), rows:own, total:own.length, of:own.length, part:true}, own) : '') : `<p class="cx-note cx-empty">${x(ui.show === 'empty' ? 'spNoEmpty' : 'spNoChange')}</p>`;
    }
    if (ui.g === 'overview') return overview();
    if (ui.g === 'other') return `<p class="cx-note">${x('spN_other')}</p>${rest((ui.f.other || '').trim(), '')}`;
    const note = {money:'spN_money', wanted:'spN_wanted'}[ui.g];
    return (note ? `<p class="cx-note">${x(note)}</p>` : '') + place(tables.filter(tb=>tb.gid === ui.g).map(tb=>[tb, tb.rows]));
  }
  const bodyBox = () => `<div class="sp-body" id="sp-body"${ui.low ? ` style="min-height:${ui.low}px"` : ''}>${bodyHtml()}</div>`;
  const tipBox = () => { const T = ui.tip; return `<div id="sp-tip" class="sp-tip${T?.bad ? ' bad' : ''}${T?.up ? ' up' : ''}" role="status" ${T ? `style="left:${T.x}px;top:${T.y}px"` : 'hidden'}>${T ? esc(T.text) : ''}</div>`; };
  function pane() {
    const file = ctx.file();
    if (S.for !== file || (!S.D && !S.error)) { if (!S.loading || S.for !== file) void load(); return `<div class="cx sp" id="stats"><p class="cx-note" role="status">${x('spLoading')}</p>${ctx.skeleton(6)}</div>`; }
    if (!S.D) return `<div class="cx sp" id="stats"><div class="cx-warn">${icon('alert')}<div><p>${x('spLoadBad')}</p><p class="mono">${esc(S.error)}</p></div></div>${btn(x('spRetry'), 'spRetry', {}, 'btn cx-btn quiet')}</div>`;
    if (!groupIds().includes(ui.g)) ui.g = 'overview';
    measure();
    window.requestAnimationFrame?.(()=>{ heads(); flow(); });                // app.js has put it in the page by then
    return `<div class="cx sp" id="stats">${tools()}${chips()}${bodyBox()}${tipBox()}</div>`;
  }

  // ---- drawing again: one part, the list, or the page
  const put = (id, html) => { if (root.querySelector('#' + id)) ctx.paint(id, html); };
  const measure = () => { ui.width = $('#stats')?.clientWidth || ($('#ecat-pane-stats')?.clientWidth || 1060) - 38; ui.cols = ui.width >= 1500 ? 3 : ui.width >= 820 ? 2 : 1; };
  function marks() {                                                         // the counts, wherever they stand
    put('sp-tools', tools()); put('sp-groups', chips());
    if ($('#sp-hero')) put('sp-hero', hero());
    for (const el of $$('#stats .sp-acts')) { const tb = tables.find(b=>'sp-a-' + b.id === el.id); if (tb) put(el.id, acts(tb)); }
    heads(); ctx.bar();
  }
  function keepFocus(draw) {
    const el = document.activeElement, id = el?.id, sel = el?.tagName === 'INPUT' ? [el.selectionStart, el.selectionEnd] : null;
    draw();
    if (!id || document.activeElement?.id === id) return;
    const now = document.getElementById(id);
    now?.focus?.({preventScroll:true});
    if (sel && now?.setSelectionRange) try { now.setSelectionRange(...sel); } catch { /* not a text box */ }
  }
  const keys = el => !!el?.matches?.(':focus-visible');                      // pressed with the keyboard, not with the mouse or a finger
  const goTo = el => { if (el) { el.focus({preventScroll:true}); el.scrollIntoView({block:'nearest'}); } };
  const newRow = (tid, n) => ($(`#sp-t-${tid} tr[data-n="${n}"]`) || $$(`#sp-t-${tid} tbody tr:not(.sp-part), #sp-t-${tid} .sp-list li`)[n])?.querySelector('input');
  // a list's head stays in sight while the list is scrolled, and the columns' names stand right under it: how high it is then (--h),
  // and what of it may go under the rail (--y: in a narrow card the search bar has a line of its own, and only that line stays)
  function heads() {
    const all = $$('#sp-body .sp-card.seek').map(el=>{ const head = el.querySelector('header'), h = head?.offsetHeight, y = Math.max(0, (head?.querySelector('.sp-find')?.offsetTop || 0) - 9); return [el, h ? `--h:${h - y}px;--y:${y}px` : '']; });
    for (const [el, now] of all) if (now && el.getAttribute('style') !== now) { ui.head[el.id.slice(5)] = now; el.setAttribute('style', now); }
  }
  // a cut list grows while it is scrolled: the last one of the page by itself, another one once its "Show more" was pressed
  let eye = null;
  function flow() {
    eye?.disconnect();
    if (typeof window.IntersectionObserver !== 'function') return;
    eye ??= new window.IntersectionObserver(list=>{ for (const e of list) { const go = e.isIntersecting && e.target.querySelector('[data-t]'); if (go && !go.disabled) grow(go.dataset.t); } }, {rootMargin:'0px 0px 900px'});
    for (const el of $$('#sp-body .sp-more[data-flow]')) eye.observe(el);
  }
  function grow(tid, on = false) {                                           // on: from the keyboard, go on in the first new row
    if (tid === 'other') { if (!more.loading) { $('#sp-t-other .sp-more button')?.setAttribute('disabled', ''); void seek(more.q, true, on); } return; }
    const tb = drawn.get(tid)?.[0]; if (!tb) return;
    const had = ui.n[tid] || SHOW[kind(tb)][1]; ui.n[tid] = had + Math.min(120, Math.max(30, Math.round(240 / tb.cols.length)));
    extend(tid, had);
    if (on) goTo(newRow(tid, had));
  }
  function extend(tid, had) {                                                // only the new rows are drawn: nothing that stands there moves
    const c = tid === 'other' ? [others(), more.rows] : drawn.get(tid), el = $('#sp-t-' + tid), tpl = document.createElement?.('template');
    if (!c || !el || !tpl?.content) { drawBody(); return; }
    tpl.innerHTML = card(c[0], c[1], c[2], had);
    const from = tpl.content.querySelectorAll('tbody, .sp-list'), to = el.querySelectorAll('tbody, .sp-list'), btns = [el, tpl.content].map(q=>q.querySelector('.sp-more'));
    from.forEach((part, i)=>to[i]?.append(...part.childNodes));
    if (btns[1]) btns[0]?.replaceWith(btns[1]); else btns[0]?.remove();
    flow();
  }
  function drawList(tid) {                                                   // a list's own search: only this list is drawn again, and its head stays where it is on the screen
    const c = tid === 'other' ? [others(), more.rows] : drawn.get(tid), el = $('#sp-t-' + tid), body = $('#sp-body');
    if (!c || !el || !body) { drawBody(); return; }
    const top = () => el.getBoundingClientRect().top, line = parseFloat(window.getComputedStyle?.(el.querySelector('header'))?.top) || 0, want = Math.max(top(), line - 1), go = d => { if (Math.abs(d) >= 1) window.scrollBy?.({top:d, behavior:'instant'}); };
    ui.low = 0; body.removeAttribute('style');
    keepFocus(()=>put('sp-t-' + tid, card(...c)));
    heads(); go(top() - want);
    const short = top() - want;                                              // the page ends too early for it: a little room under the lists
    if (short >= 1) { ui.low = Math.ceil(body.offsetHeight + short); body.setAttribute('style', `min-height:${ui.low}px`); go(short); }
    for (const q of el.querySelectorAll('tbody, .sp-list')) play(q, [{opacity:.45}, {opacity:1}], {duration:170});
    flow();
  }
  function drawBody(enter = false) {
    keepFocus(()=>put('sp-body', bodyBox()));
    heads(); flow();
    if (enter) play($('#sp-body'), [{opacity:0, transform:'translateY(8px)'}, {opacity:1, transform:'none'}], {duration:220});
  }
  function view() {                                                          // another group or filter: its lists whole again
    Object.assign(ui, {tip:null, n:{}, f:{}, low:0}); put('sp-tip', tipBox()); drawBody(true); marks();
    const row = $('#sp-groups'), chip = row?.querySelector('.on');           // narrow: the row of groups scrolls, the open one goes to its middle
    if (chip && row.scrollWidth > row.clientWidth) row.scrollTo?.({left:chip.offsetLeft - (row.clientWidth - chip.offsetWidth) / 2, behavior:calm() ? 'auto' : 'smooth'});
  }
  function settle(k = '', shine = true) {                                    // after a number changed: what goes along follows, in place
    const was = auto; auto = follow();
    for (const q of new Set([...was.keys(), ...auto.keys()])) if (was.get(q) !== auto.get(q) && q !== k) { touch(q); if (shine) flash(q); }
    if (k) touch(k);
    marks();
  }
  function whole(before) {                                                   // many numbers at once: the whole list, the new ones light up one after the other
    auto = follow(); ui.tip = null;
    keepFocus(()=>{ put('sp-tip', tipBox()); put('sp-body', bodyBox()); marks(); });
    flow();
    let n = 0;
    for (const b of $$('#stats .sp-c')) { const k = b.dataset.c; if (before.get(k) !== val(k)) play(b, [{opacity:.25, transform:'translateY(5px)'}, {opacity:1, transform:'none'}], {delay:Math.min(n++ * 9, 420), fill:'backwards'}); }
  }
  const shot = () => { const m = new Map(); for (const b of $$('#stats .sp-c')) m.set(b.dataset.c, val(b.dataset.c)); return m; };
  function step(change) {                                                    // one step of Undo: change() edits S.P
    const before = shot(), old = new Map(S.P);
    change();
    if (old.size !== S.P.size || [...S.P].some(([k, p])=>old.get(k) !== p)) { S.back.push(old); if (S.back.length > 100) S.back.shift(); S.next = []; }
    tidy(); whole(before);
  }
  function tidy() { for (const [k, p] of S.P) if (p.hold && !offMap(F.get(k)) && !follow(k).has(k)) S.P.delete(k); }      // "keep the old number" is over once nothing would change it
  function travel(from, to) {
    if (!from.length) return;
    const before = shot(), old = S.P;
    to.push(old); S.P = from.pop(); S.at = null;
    const moved = [...new Set([...old.keys(), ...S.P.keys()])].filter(k=>old.get(k) !== S.P.get(k));
    if (moved.length && !moved.some(k=>before.has(k)) && ui.show === 'all' && !ui.q) {      // the number is on another page, or not in what a list shows: go there
      const r = where.get(moved[0])?.[0], g = r ? r.tb.gid : 'other';
      if (g !== ui.g) Object.assign(ui, {g, n:{}, f:{}, low:0});
      if (r) { delete ui.f[r.tb.id]; const at = ordered(r.tb, r.tb.rows).indexOf(r) + 5; if (at > (ui.n[r.tb.id] || SHOW.half[1])) ui.n[r.tb.id] = at; }
    }
    whole(before);
    const boxes = moved.map(k=>$(`#sp-body [data-c="${k}"]`)).filter(Boolean), seen = b => { const a = b.getBoundingClientRect(); return a.top > 110 && a.bottom < window.innerHeight - 80; };
    if (boxes.length && !boxes.some(seen)) boxes[0].scrollIntoView?.({block:'center', behavior:calm() ? 'auto' : 'smooth'});
  }

  // ---- fill and undo
  const sample = f => ({v:fit(Math.min(f.ex, f.most), f), text:null, ex:true});
  function fill(ks) {
    const list = ks.map(k=>F.get(k)).filter(f=>f.gap && !(S.P.get(f.k)?.v > 0));
    for (const f of list) if (!f.how) S.P.set(f.k, sample(f));
    const out = follow();                                                    // accuracy follows hits and shots, a best route its routes
    for (const f of list) if (f.how && !out.get(f.k)) S.P.set(f.k, sample(f));
  }
  const drop = ks => { for (const k of ks) S.P.delete(k); };
  const rowAt = d => tables.find(tb=>tb.id === d.t)?.rows[Number(d.r)], keysOf = r => r.c.filter(Boolean), tableAt = d => tables.find(tb=>tb.id === d.t);
  function sortBy(d) {
    const tb = d.t === 'other' ? others() : tableAt(d), c = Number(d.c), old = ui.sort[d.t];
    if (!tb) return;
    const race = /^(best|last|route)/i.test(String(tb.cols[c])), turn = old?.c !== c ? 1 : old.turn === 1 ? -1 : 0;       // the best comes first: the quickest time, the highest number; then the other way round; then as it was
    if (!turn) { delete ui.sort[d.t]; drawBody(); return; }
    const key = r => {                                                       // [times, then scores; nothing to compare last], how good
      const f = r.c[c] && F.get(r.c[c]), v = f ? val(f.k) : 0, time = race && f?.unit === 'ms';
      return !f || (race && !v) ? [2, 0] : [time ? 0 : 1, time ? -v : v];
    };
    const list = tb.rows.map(r=>[r, ...key(r)]).sort((a, b)=>a[1] - b[1] || (b[2] - a[2]) * turn || a[0].i - b[0].i);
    ui.sort[d.t] = {c, turn, at:new Map(list.map(([r], n)=>[r.i, n]))};
    drawBody();
  }
  const ACTS = {
    spGroup(d) { ui.g = d.g; ui.q = ''; ui.show = 'all'; view(); },
    spClear(d) { const el = document.getElementById(d.for); if (el) { el.value = ''; look4(el, true); el.focus?.({preventScroll:true}); } },
    spAll(d) {                                                               // not in this list: the same words in all stats
      ui.q = ui.f[d.t] || ''; view();
      const el = $('#sp-q'); el?.focus({preventScroll:true}); el?.scrollIntoView?.({block:'center', behavior:calm() ? 'auto' : 'smooth'});
    },
    spShow(d) {
      ui.show = d.v; ui.q = '';
      ui.kept = d.v === 'empty' ? tables.flatMap(tb=>tb.rows.filter(r=>r.c.some(k=>k && F.get(k).gap && !val(k)))) : d.v === 'changed' ? changedRows() : null;       // the list stays as it is while its boxes are typed in
      view();
    },
    spUnits(d) { ui.met = d.v === 'metric'; try { localStorage.setItem(KEEP, d.v); } catch { /* this page only */ } marks(); drawBody(); },
    spSort:sortBy,
    spMore(d, el) { grow(d.t, keys(el)); },
    spSeek() { if (more.rows.length && !more.loading) { void seek(more.q, true); return; } more.q = null; drawBody(); },
    spRetry() { reset(); ctx.render(); },
    spBox(d, el) { if (S.at?.el !== el) return; S.at.el = null; if (el.selectionStart === el.selectionEnd) el.select?.(); },           // the first click takes the whole number, the next one sets the cursor
    spFill() { step(()=>fill(runs.flatMap(q=>q.ks))); },
    spUnfill() { step(()=>drop([...S.P].filter(([, p])=>p.ex).map(([k])=>k))); },
    spFillT(d) { step(()=>fill(rowsOf(tableAt(d)).flatMap(keysOf))); },
    spUndoT(d) { step(()=>drop(rowsOf(tableAt(d)).flatMap(keysOf))); },
    spFillR(d) { step(()=>fill(keysOf(rowAt(d)))); },
    spUndoR(d) { step(()=>drop(keysOf(rowAt(d)))); },
    spFill1(d, el) { el.blur?.(); step(()=>S.P.set(d.k, sample(F.get(d.k)))); },
    spUndo(d, el) { el.blur?.(); step(()=>S.P.delete(d.k)); },
    spMap(d, el) { const on = keys(el); step(()=>S.P.set(d.k, {v:F.get(d.k).v, text:null, hold:true})); if (on) goTo($(`#sp-trials-${CSS.escape(d.k)}`)); },
    spBack() { travel(S.back, S.next); },
    spNext() { travel(S.next, S.back); },
  };
  const FREE = new Set(['spGroup', 'spClear', 'spAll', 'spShow', 'spUnits', 'spSort', 'spMore', 'spSeek', 'spRetry', 'spBox']);
  function click(action, el) {
    if (!Object.hasOwn(ACTS, action)) return false;
    if ((FREE.has(action) || !ctx.blocked()) && (S.D || action === 'spRetry')) ACTS[action](el.dataset, el);
    return true;
  }
  function change(el) {
    if (SEARCH.has(el.dataset?.sp) || el.dataset?.k) return !!el.closest?.('#stats');
    if (el.dataset?.sp !== 'go') return false;
    if (!ctx.blocked()) S.go = !!el.checked;
    marks();
    return true;
  }

  // ---- typing
  const mine = el => el?.tagName === 'INPUT' && !!el.dataset?.k && F.has(el.dataset.k);
  function tip(el) {
    const p = S.P.get(el.dataset.k), wrong = bad(el.dataset.k), text = wrong ? tv(p.bad, {n:p.n}) : !p && auto.has(el.dataset.k) ? t('spGoesD') : '';
    ui.tip = null;
    const host = text && $('#stats'), cell = el.closest?.('.sp-c');
    if (host && cell) {
      const a = host.getBoundingClientRect(), b = cell.getBoundingClientRect(), up = b.bottom + 90 > window.innerHeight - 70, half = Math.min(160, a.width / 2);
      ui.tip = {text, bad:wrong, up, x:Math.round(Math.max(half, Math.min(a.width - half, b.left - a.left + b.width / 2))), y:Math.round((up ? b.top : b.bottom) - a.top)};
    }
    put('sp-tip', tipBox());
  }
  function enter(el) {
    if (!mine(el) || el.disabled || (S.at?.box === el && S.at.k === el.dataset.k)) return;      // back from another window: go on where the cursor was
    S.at = {k:el.dataset.k, was:S.P.get(el.dataset.k), P:new Map(S.P), el, box:el};
    el.select?.(); tip(el);
  }
  function typed(el) {
    const k = el.dataset.k, f = F.get(k), got = read(el.value, f);
    if (got.bad) S.P.set(k, {v:null, bad:got.bad, n:got.n, text:el.value});
    else { const p = {v:got.v, text:el.value}; if (same(got.v, f.v, f) && (offMap(f) || follow(k).has(k))) p.hold = true; S.P.set(k, p); }
    settle(k); tip(el);
  }
  function commit(el) {                                                      // the box is left (or Enter): the number as the page writes it, one step of Undo
    const k = el.dataset.k, p = S.P.get(k), at = S.at?.k === k ? S.at : null;
    if (p && (p.bad === 'blank' || (!p.bad && !counts(k, p)))) S.P.delete(k);
    else if (p && !p.bad && p.text !== null) S.P.set(k, {...p, text:null});
    const now = S.P.get(k), was = at?.was;
    if (at && now !== was && !(now && was && now.v === was.v && !now.bad && !was.bad)) { S.back.push(at.P); if (S.back.length > 100) S.back.shift(); S.next = []; }
    else if (at && was && now) S.P.set(k, now.bad ? now : was);              // the same number typed again: still the example it was
    if (p && !S.P.has(k)) settle(k, false);
    touch(k, true);
    if (p) marks();
  }
  function leave(el) {
    if (!mine(el)) return false;
    if (document.activeElement === el) return true;                          // only the window was left (to look a time up), not the box
    commit(el); S.at = null;
    if (ui.tip) { ui.tip = null; put('sp-tip', tipBox()); }
    return true;
  }
  const SEARCH = new Set(['q', 'f']);                                        // the page's search (q), a list's own (f)
  function look4(el, now = false) {                                          // what is typed in a search bar; now: do not wait for the next letter
    const tid = el.dataset.sp === 'f' ? el.dataset.t : '', text = el.value.slice(0, 80);
    if (tid ? (ui.f[tid] || '') !== text : ui.q !== text) { if (tid) { ui.f[tid] = text; delete ui.n[tid]; } else { ui.q = text; Object.assign(ui, {n:{}, f:{}, low:0}); } look4.due = true; }
    clearTimeout(look4.wait);
    const go = () => { if (!look4.due) return; look4.due = false; if (!tid) { drawBody(); marks(); } else if (tid !== 'other') { drawList(tid); marks(); } else if (more.q !== text.trim() && !more.loading) { void seek(text.trim()); drawList(tid); } };
    if (now) go(); else look4.wait = setTimeout(go, tid && tid !== 'other' ? 70 : 160);
  }
  function input(el) {
    if (SEARCH.has(el.dataset?.sp)) { look4(el); return true; }
    if (!mine(el) || !el.closest?.('#stats')) return false;
    if (!ctx.blocked()) typed(el);
    return true;
  }
  function move(el, d, line) {                                               // Enter: the same column of the next row; line (arrow keys): the box right under or over it. After the last one the next card, over the first one the list's search bar
    const all = $$('#sp-body input[data-k]').filter(b=>!b.disabled), of = b => b.closest('.sp-card'), row = b => Number(b.closest('tr')?.dataset.n || 0), x = b => b.getBoundingClientRect?.().left || 0;
    const list = all.filter(b=>of(b) === of(el) && b.dataset.i === el.dataset.i && (!line || Math.abs(x(b) - x(el)) < 9)); if (!line) list.sort((a, b)=>row(a) - row(b));
    const to = list[list.indexOf(el) + d] || (d > 0 ? all.slice(all.indexOf(el)).find(b=>of(b) !== of(el)) : of(el)?.querySelector('.sp-find input') || all.slice(0, all.indexOf(el)).findLast(b=>of(b) !== of(el)));
    if (to) to.focus({preventScroll:SEARCH.has(to.dataset.sp)}); else { commit(el); S.at = null; enter(el); }      // the search bar stands in sight already
  }
  function key(e) {
    const el = e.target, k = String(e.key || '');
    if ((e.ctrlKey || e.metaKey) && !e.altKey && /^[zy]$/i.test(k) && S.D && $('#stats')) {
      const box = mine(el), text = /^(INPUT|TEXTAREA|SELECT)$/.test(el?.tagName || '') && el.type !== 'checkbox';
      if ((text && !box) || (box && S.at && S.P.get(el.dataset.k) !== S.at.was) || ctx.blocked()) return false;          // the box's own Undo while it is typed in
      e.preventDefault(); travel(...(k.toLowerCase() === 'y' || e.shiftKey ? [S.next, S.back] : [S.back, S.next]));
      if (box && mine(document.activeElement)) { touch(document.activeElement.dataset.k, true); enter(document.activeElement); }
      return true;
    }
    if (e.isComposing || e.altKey || e.ctrlKey || e.metaKey) return false;
    if (SEARCH.has(el?.dataset?.sp)) {                                       // Enter or down: into the first box found; Escape: the whole list again
      if (k === 'Escape' && el.value) { e.preventDefault(); el.value = ''; look4(el, true); return true; }
      if (k !== 'Enter' && k !== 'ArrowDown') return false;
      e.preventDefault(); look4(el, true);
      if (el.dataset.t === 'other' && more.loading) more.jump = true; else goTo($(`${el.dataset.t ? '#sp-t-' + el.dataset.t : '#sp-body'} input[data-k]`));
      return true;
    }
    if (!mine(el)) return false;
    if (k === 'Enter' || k === 'ArrowDown' || k === 'ArrowUp') { e.preventDefault(); move(el, k === 'ArrowUp' || (k === 'Enter' && e.shiftKey) ? -1 : 1, k !== 'Enter'); return true; }
    if ((k === 'ArrowLeft' || k === 'ArrowRight') && !e.shiftKey && el.selectionStart === el.selectionEnd && el.selectionStart === (k === 'ArrowLeft' ? 0 : el.value.length)) {
      const row = [...(el.closest('tr, li')?.querySelectorAll('input[data-k]') || [])], to = row[row.indexOf(el) + (k === 'ArrowLeft' ? -1 : 1)];
      if (to) { e.preventDefault(); to.focus(); }
      return !!to;
    }
    if (k !== 'Escape') return false;
    e.preventDefault();                                                      // Escape: the number the box had; once more: the save's own
    const id = el.dataset.k, at = S.at?.k === id ? S.at : null;
    if (at && S.P.get(id) !== at.was) { if (at.was) S.P.set(id, at.was); else S.P.delete(id); }
    else if (S.P.has(id)) S.P.delete(id);
    else { el.blur(); return true; }
    settle(id, false); touch(id, true); el.select?.(); tip(el);
    return true;
  }
  window.addEventListener?.('keydown', e=>{ if (e.target === document.body && !e.defaultPrevented) key(e); });      // after a click beside the boxes: Ctrl+Z still means the numbers (app.js hears only what happens inside its page)
  window.addEventListener?.('resize', ()=>{ clearTimeout(ui.wait); ui.wait = setTimeout(()=>{ if (!S.D || !$('#sp-body')) return; const old = ui.width; measure(); if (Math.abs(old - ui.width) > 24) drawBody(); }, 160); }, {passive:true});

  // ---- Review: one line per table
  function review() {
    if (S.for !== ctx.file() || !S.D) return '';
    const line = (name, items, n) => `<li><span>${x('spTab')}: ${esc(name)}${items ? ` <small>· ${items} <span class="trial">${x('reviewTrial')}</span></small>` : ''}</span><span class="mono"><b>${n}</b></span></li>`;
    const by = new Map();
    for (const [k, p] of picked()) {
      const r = where.get(k)?.[0] || more.rows.find(q=>q.c.includes(k)), name = r ? longName(r.tb) : w('other');
      if (!by.has(name)) by.set(name, []);
      by.get(name).push([r, k, p]);
    }
    const told = ([r, k, p]) => {
      const col = r && r.tb.cols.length > 1 ? colName(r.tb.cols[r.c.indexOf(k)]) : '';
      const which = r && r.tb.rows.some(q=>q !== r && rowName(q) === rowName(r)) ? (r.d ? t('cxT_' + r.d) : r.s) : '';      // a name the list has more than once: with its difficulty, or with what it stands under
      return esc(`${r ? rowName(r) : k}${which ? `, ${which}` : ''}${col ? ` (${col})` : ''} ${say(p.v, F.get(k), true, true)}`);
    };
    const out = [...by].map(([name, l])=>line(name, l.slice(0, 4).map(told).join(' · ') + (l.length > 4 ? ' ' + x('spAnd', {n:money(l.length - 4)}) : ''), money(l.length)));
    if (S.go) out.push(line(t('spGoR'), '', icon('check')));
    if (badOnes()) out.push(line(tv('spBadN', {n:money(badOnes())}), '', icon('alert')));
    return out.join('');
  }
  return {reset:()=>{ reset(); }, clear, count, body, review, pane, click, change, input, key, enter, leave,
    _try:{read, say, follow, state:()=>S, auto:()=>auto, field:k=>F.get(k), tables:()=>tables, runs:()=>runs, open, hits, load}};
};
